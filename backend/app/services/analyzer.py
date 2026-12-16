"""Smart Rough-Cut Analysis Engine: Silence, Filler Words, Retakes (NG takes), and Keep Segments."""

from __future__ import annotations

import difflib
import json
import re
from collections import defaultdict

import httpx

from app.config import DEFAULT_EN_FILLERS, DEFAULT_ZH_FILLERS
from app.models import (
    CutSettings,
    KeepSegment,
    ProjectStats,
    TranscriptToken,
)

_PUNCT_RE = re.compile(r"[\s，。！？、；：“”‘’（）()\[\]【】,.!?;:\"'~…\-—]+")


def _normalize_text(text: str) -> str:
    return _PUNCT_RE.sub("", text).lower()


def insert_silence_tokens(
    word_tokens: list[TranscriptToken],
    duration: float,
    min_gap_sec: float = 0.35,
) -> list[TranscriptToken]:
    """Interleave explicit silence tokens between speech tokens and at media edges."""
    clean_words = [
        t.model_copy(deep=True)
        for t in sorted(word_tokens, key=lambda x: (x.start, x.end))
        if t.kind != "silence"
    ]
    if not clean_words:
        if duration >= min_gap_sec:
            return [
                TranscriptToken(
                    id="sil_0",
                    text=f"[静音 {duration:.1f}s]",
                    start=0.0,
                    end=round(duration, 3),
                    kind="silence",
                    sentence_id=0,
                )
            ]
        return []

    merged: list[TranscriptToken] = []
    sil_idx = 0
    cursor = 0.0

    for tok in clean_words:
        gap = tok.start - cursor
        if gap >= min_gap_sec:
            merged.append(
                TranscriptToken(
                    id=f"sil_{sil_idx}",
                    text=f"[静音 {gap:.1f}s]",
                    start=round(cursor, 3),
                    end=round(tok.start, 3),
                    kind="silence",
                    sentence_id=tok.sentence_id,
                )
            )
            sil_idx += 1
        merged.append(tok)
        cursor = max(cursor, tok.end)

    tail_gap = duration - cursor
    if tail_gap >= min_gap_sec:
        last_sent = clean_words[-1].sentence_id
        merged.append(
            TranscriptToken(
                id=f"sil_{sil_idx}",
                text=f"[静音 {tail_gap:.1f}s]",
                start=round(cursor, 3),
                end=round(duration, 3),
                kind="silence",
                sentence_id=last_sent,
            )
        )

    return merged


def _build_filler_set(custom_fillers: list[str]) -> set[str]:
    fillers = set(DEFAULT_ZH_FILLERS) | set(DEFAULT_EN_FILLERS) | set(custom_fillers)
    return {_normalize_text(f) for f in fillers if _normalize_text(f)}


def _is_filler_token(token: TranscriptToken, filler_set: set[str]) -> bool:
    if token.kind == "silence":
        return False
    norm = _normalize_text(token.text)
    if not norm:
        return False
    if norm in filler_set:
        return True
    # Catch elongated Chinese fillers like "嗯嗯", "啊啊啊", "呃呃"
    if len(norm) >= 2 and len(set(norm)) == 1 and norm[0] in filler_set:
        return True
    return False


def _detect_retakes_heuristic(tokens: list[TranscriptToken]) -> dict[int, int]:
    """Identify aborted / repeated NG sentences using prefix & similarity matching.

    Returns mapping: {sentence_id_to_delete: retake_group_id}.
    """
    sentences: dict[int, list[TranscriptToken]] = defaultdict(list)
    for tok in tokens:
        if tok.kind != "silence":
            sentences[tok.sentence_id].append(tok)

    ordered_ids = sorted(sentences.keys())
    sent_texts: dict[int, str] = {}
    for sid in ordered_ids:
        raw = "".join(t.text for t in sentences[sid] if t.kind != "filler")
        sent_texts[sid] = _normalize_text(raw)

    retake_deletes: dict[int, int] = {}
    group_id = 1

    # Compare each sentence against the next 1..2 sentences to find repeated starts / bad takes
    for idx, sid in enumerate(ordered_ids):
        text_a = sent_texts[sid]
        if len(text_a) < 3:
            continue

        for offset in (1, 2):
            if idx + offset >= len(ordered_ids):
                break
            next_sid = ordered_ids[idx + offset]
            text_b = sent_texts[next_sid]
            if len(text_b) < 3:
                continue

            # Check shared prefix length (very strong signal for talking-head retakes!)
            min_len = min(len(text_a), len(text_b))
            prefix_len = 0
            while prefix_len < min_len and text_a[prefix_len] == text_b[prefix_len]:
                prefix_len += 1

            prefix_ratio = prefix_len / max(1, len(text_a))
            seq_ratio = difflib.SequenceMatcher(None, text_a, text_b).ratio()

            # Explicit self-correction markers in Chinese / English
            has_restart_cue = any(
                cue in text_a
                for cue in ("重来", "重说", "不对", "说错了", "再来一遍", "sorryletme", "scratchthat")
            )

            # A is likely a bad take if:
            # 1) A explicitly says "重来/不对/说错了"
            # 2) Strong shared prefix (>=4 chars and >=40% of A) and B is at least as complete as A
            # 3) High overall textual similarity (>=0.62) — speaker repeated the sentence for a better take
            is_retake = (
                has_restart_cue
                or (prefix_len >= 4 and prefix_ratio >= 0.40 and len(text_b) >= len(text_a) * 0.85)
                or (seq_ratio >= 0.62 and len(text_b) >= len(text_a) * 0.85)
            )

            if is_retake:
                assigned_group = retake_deletes.get(next_sid)
                if assigned_group is None:
                    assigned_group = group_id
                    group_id += 1
                retake_deletes[sid] = assigned_group
                break

    return retake_deletes


def _detect_retakes_llm(
    tokens: list[TranscriptToken],
    settings: CutSettings,
) -> dict[int, int] | None:
    """Optional OpenAI-compatible LLM retake detector (works with Ollama, DeepSeek, OpenAI, etc.)."""
    sentences: dict[int, list[TranscriptToken]] = defaultdict(list)
    for tok in tokens:
        if tok.kind != "silence":
            sentences[tok.sentence_id].append(tok)

    ordered = [
        {"sentence_id": sid, "text": "".join(t.text for t in sentences[sid]).strip()}
        for sid in sorted(sentences.keys())
        if sentences[sid]
    ]
    if len(ordered) < 2:
        return {}

    prompt = (
        "You are a professional video rough-cut editor. Given numbered spoken sentences from a "
        "talking-head or tutorial recording, identify ONLY the aborted/mistaken/repeated bad-take "
        "(NG) sentence_ids that should be deleted because the speaker restarted or repeated the "
        "sentence better immediately afterward. Keep the final best take.\n"
        "Respond strictly with valid JSON: {\"delete_sentence_ids\": [int, ...]}.\n\n"
        f"Sentences:\n{json.dumps(ordered, ensure_ascii=False)}"
    )

    headers = {"Content-Type": "application/json"}
    if settings.llm_api_key:
        headers["Authorization"] = f"Bearer {settings.llm_api_key}"

    url = settings.llm_base_url.rstrip("/") + "/chat/completions"
    payload = {
        "model": settings.llm_model,
        "temperature": 0.0,
        "messages": [
            {"role": "system", "content": "Return JSON only."},
            {"role": "user", "content": prompt},
        ],
    }

    try:
        with httpx.Client(timeout=25.0) as client:
            resp = client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            content = resp.json()["choices"][0]["message"]["content"]
            match = re.search(r"\{.*\}", content, re.DOTALL)
            if not match:
                return None
            parsed = json.loads(match.group(0))
            ids = parsed.get("delete_sentence_ids", [])
            valid_ids = {s["sentence_id"] for s in ordered}
            return {
                int(sid): idx + 1
                for idx, sid in enumerate(ids)
                if isinstance(sid, int) and sid in valid_ids
            }
    except Exception:
        return None


def analyze_tokens(
    tokens: list[TranscriptToken],
    duration: float,
    settings: CutSettings,
    preserve_manual: bool = True,
) -> tuple[list[TranscriptToken], list[KeepSegment], ProjectStats]:
    """Run smart rough-cut analysis and compute keep_segments + stats."""
    # Track manual overrides if preserving them
    manual_overrides: dict[str, bool] = {}
    if preserve_manual:
        for tok in tokens:
            if tok.delete_reason == "manual":
                manual_overrides[tok.id] = tok.deleted

    # Re-interleave silences cleanly based on speech words
    speech_only = [t for t in tokens if t.kind != "silence"]
    if speech_only:
        working = insert_silence_tokens(
            speech_only,
            duration=duration,
            min_gap_sec=min(0.3, settings.silence_threshold_sec),
        )
    else:
        working = [t.model_copy(deep=True) for t in tokens]

    filler_set = _build_filler_set(settings.custom_fillers)

    # Step 1: Reset auto flags & classify fillers/silences
    for tok in working:
        tok.deleted = False
        tok.delete_reason = None
        tok.retake_group = None

        if tok.kind == "silence":
            gap_dur = tok.end - tok.start
            if settings.remove_silence and gap_dur >= settings.silence_threshold_sec:
                tok.deleted = True
                tok.delete_reason = "silence"
        else:
            if _is_filler_token(tok, filler_set):
                tok.kind = "filler"
                if settings.remove_fillers:
                    tok.deleted = True
                    tok.delete_reason = "filler"
            else:
                tok.kind = "word"

    # Step 2: Detect retakes / NG takes
    if settings.remove_retakes:
        retake_map: dict[int, int] | None = None
        if settings.use_llm_retake:
            retake_map = _detect_retakes_llm(working, settings)
        if retake_map is None:
            retake_map = _detect_retakes_heuristic(working)

        for tok in working:
            if tok.kind != "silence" and tok.sentence_id in retake_map:
                tok.retake_group = retake_map[tok.sentence_id]
                tok.deleted = True
                tok.delete_reason = "retake"

    # Step 3: Re-apply manual overrides
    for tok in working:
        if tok.id in manual_overrides:
            tok.deleted = manual_overrides[tok.id]
            tok.delete_reason = "manual" if tok.deleted else None

    keep_segments, stats = compute_timeline(working, duration, settings)
    return working, keep_segments, stats


def compute_timeline(
    tokens: list[TranscriptToken],
    duration: float,
    settings: CutSettings,
) -> tuple[list[KeepSegment], ProjectStats]:
    """Convert non-deleted tokens into padded, merged KeepSegments (plus optional fast-forward silences)."""
    pad = settings.padding_sec
    raw_ranges: list[tuple[float, float]] = []

    silence_cuts = 0
    filler_cuts = 0
    retake_cuts = 0
    manual_cuts = 0

    for tok in tokens:
        if tok.deleted:
            if tok.delete_reason == "silence":
                silence_cuts += 1
            elif tok.delete_reason == "filler":
                filler_cuts += 1
            elif tok.delete_reason == "retake":
                retake_cuts += 1
            elif tok.delete_reason == "manual":
                manual_cuts += 1
            continue

        if tok.kind == "silence":
            raw_ranges.append((max(0.0, tok.start), min(duration, tok.end)))
        else:
            s = max(0.0, tok.start - pad)
            e = min(duration, tok.end + pad)
            if e > s:
                raw_ranges.append((s, e))

    raw_ranges.sort(key=lambda r: (r[0], r[1]))

    # Merge overlapping or nearly-touching (< 0.08s) speech segments
    speech_segments: list[KeepSegment] = []
    for s, e in raw_ranges:
        if not speech_segments:
            speech_segments.append(
                KeepSegment(start=round(s, 3), end=round(e, 3), speed=1.0, kind="speech")
            )
            continue
        prev = speech_segments[-1]
        if s <= prev.end + 0.08:
            prev.end = round(max(prev.end, e), 3)
        else:
            speech_segments.append(
                KeepSegment(start=round(s, 3), end=round(e, 3), speed=1.0, kind="speech")
            )

    # Screen-recording mode: turn long deleted silences into smooth fast-forward clips
    speedup_segments: list[KeepSegment] = []
    if settings.speedup_long_silence and settings.speedup_factor > 1.0:
        for tok in tokens:
            if tok.kind == "silence" and tok.deleted and tok.delete_reason == "silence":
                if (tok.end - tok.start) < settings.speedup_min_silence_sec:
                    continue
                # Subtract any overlap with padded speech segments
                sub_start = max(0.0, tok.start)
                sub_end = min(duration, tok.end)
                for sp in speech_segments:
                    if sp.end <= sub_start or sp.start >= sub_end:
                        continue
                    if sp.start <= sub_start < sp.end:
                        sub_start = sp.end
                    if sp.start < sub_end <= sp.end:
                        sub_end = sp.start
                if (sub_end - sub_start) >= max(0.35, settings.speedup_min_silence_sec * 0.5):
                    speedup_segments.append(
                        KeepSegment(
                            start=round(sub_start, 3),
                            end=round(sub_end, 3),
                            speed=round(settings.speedup_factor, 2),
                            kind="speedup",
                        )
                    )

    merged = sorted(speech_segments + speedup_segments, key=lambda seg: (seg.start, seg.end))

    kept_duration = round(
        sum((seg.end - seg.start) / max(1.0, seg.speed) for seg in merged), 3
    )
    orig_duration = round(max(duration, kept_duration), 3)
    saved_duration = round(max(0.0, orig_duration - kept_duration), 3)
    saved_percent = round((saved_duration / orig_duration * 100.0), 1) if orig_duration > 0 else 0.0

    stats = ProjectStats(
        original_duration=orig_duration,
        kept_duration=kept_duration,
        saved_duration=saved_duration,
        saved_percent=saved_percent,
        silence_cuts=silence_cuts,
        speedup_segments=len(speedup_segments),
        filler_cuts=filler_cuts,
        retake_cuts=retake_cuts,
        manual_cuts=manual_cuts,
    )
    return merged, stats
