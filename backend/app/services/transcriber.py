"""Local speech-to-text transcription using faster-whisper with word-level timestamps."""

from __future__ import annotations

import importlib.util
import os
import re
from pathlib import Path

from app.models import TranscriptToken
from app.services.media import detect_audio_silences

_WHISPER_MODEL_CACHE: dict[tuple[str, str, str], object] = {}
_FUNASR_MODEL_CACHE: dict[str, object] = {}


def is_funasr_available() -> bool:
    """Check whether optional Alibaba FunASR / Paraformer package is installed."""
    return importlib.util.find_spec("funasr") is not None


def is_faster_whisper_available() -> bool:
    return importlib.util.find_spec("faster_whisper") is not None


def get_asr_capabilities() -> tuple[bool, dict[str, bool]]:
    device, _ = _detect_device()
    return device == "cuda", {
        "faster-whisper": is_faster_whisper_available(),
        "funasr": is_funasr_available(),
    }


def _detect_device() -> tuple[str, str]:
    """Select CUDA float16 when available, otherwise CPU int8."""
    pref = os.environ.get("CUTSCRIPT_DEVICE", "auto").lower()
    if pref == "cpu":
        return "cpu", "int8"

    try:
        import ctranslate2

        if ctranslate2.get_cuda_device_count() > 0:
            return "cuda", "float16"
    except Exception:
        pass

    return "cpu", "int8"


def _get_whisper_model(model_size: str):
    from faster_whisper import WhisperModel

    device, compute_type = _detect_device()
    key = (model_size, device, compute_type)
    if key not in _WHISPER_MODEL_CACHE:
        _WHISPER_MODEL_CACHE[key] = WhisperModel(
            model_size,
            device=device,
            compute_type=compute_type,
        )
    return _WHISPER_MODEL_CACHE[key]


def _split_cjk_or_word_tokens(text: str, start: float, end: float) -> list[tuple[str, float, float]]:
    """Split a Whisper segment or word chunk nicely if CJK characters were grouped together."""
    cleaned = text.strip()
    if not cleaned:
        return []

    # If the word is short or purely Latin/numeric, keep it intact
    if len(cleaned) <= 4 or not re.search(r"[\u4e00-\u9fff]", cleaned):
        return [(cleaned, round(start, 3), round(end, 3))]

    # Split longer Chinese phrases into readable 2-4 char chunks or punctuation boundaries
    pieces = [p.strip() for p in re.split(r"([，。！？、；：,.!?;:])", cleaned) if p.strip()]
    merged: list[str] = []
    for piece in pieces:
        if re.match(r"^[，。！？、；：,.!?;:]+$", piece) and merged:
            merged[-1] += piece
        else:
            merged.append(piece)

    total_chars = sum(len(p) for p in merged) or 1
    dur = max(0.04, end - start)
    cursor = start
    result: list[tuple[str, float, float]] = []
    for p in merged:
        w_dur = dur * (len(p) / total_chars)
        result.append((p, round(cursor, 3), round(cursor + w_dur, 3)))
        cursor += w_dur
    return result


def _get_funasr_model():
    from funasr import AutoModel

    device, _ = _detect_device()
    if device not in _FUNASR_MODEL_CACHE:
        _FUNASR_MODEL_CACHE[device] = AutoModel(
            model="paraformer-zh",
            vad_model="fsmn-vad",
            punc_model="ct-punc",
            device="cuda:0" if device == "cuda" else "cpu",
            disable_update=True,
        )
    return _FUNASR_MODEL_CACHE[device]


def _transcribe_with_funasr(
    wav_path: Path,
    duration: float,
) -> tuple[list[TranscriptToken], str, str]:
    """Run native Alibaba FunASR Paraformer for ultra-fast Chinese ASR with character timestamps."""
    model = _get_funasr_model()
    res = model.generate(input=str(wav_path), batch_size_s=300)
    if not res or not isinstance(res, list):
        raise RuntimeError("FunASR returned empty result")

    item = res[0]
    text = str(item.get("text", "")).strip()
    timestamps = item.get("timestamp") or []
    if not text:
        return [], "zh", "funasr (paraformer-zh)"

    # Split text into punctuation-bounded readable phrases aligned with Paraformer ms timestamps
    chars = [c for c in text if not c.isspace()]
    tokens: list[TranscriptToken] = []
    sent_id = 0
    tok_idx = 0

    if timestamps and len(timestamps) > 0:
        # Map non-punctuation characters to Paraformer timestamp entries
        buf = ""
        buf_start: float | None = None
        buf_end: float | None = None
        ts_cursor = 0

        for ch in chars:
            is_punc = bool(re.match(r"[，。！？、；：,.!?;:]", ch))
            if not is_punc and ts_cursor < len(timestamps):
                ts = timestamps[ts_cursor]
                ts_cursor += 1
                t0 = max(0.0, float(ts[0]) / 1000.0)
                t1 = min(duration, max(t0 + 0.02, float(ts[1]) / 1000.0))
                if buf_start is None:
                    buf_start = t0
                buf_end = t1
            buf += ch

            should_flush = is_punc or len(buf) >= 6
            if should_flush and buf.strip() and buf_start is not None and buf_end is not None:
                tokens.append(
                    TranscriptToken(
                        id=f"t_{tok_idx}",
                        text=buf.strip(),
                        start=round(buf_start, 3),
                        end=round(buf_end, 3),
                        kind="word",
                        confidence=0.98,
                        sentence_id=sent_id,
                    )
                )
                tok_idx += 1
                if ch in "。！？.!?":
                    sent_id += 1
                buf = ""
                buf_start = None
                buf_end = None

        if buf.strip() and buf_start is not None and buf_end is not None:
            tokens.append(
                TranscriptToken(
                    id=f"t_{tok_idx}",
                    text=buf.strip(),
                    start=round(buf_start, 3),
                    end=round(buf_end, 3),
                    kind="word",
                    confidence=0.98,
                    sentence_id=sent_id,
                )
            )
    else:
        for piece_text, p_start, p_end in _split_cjk_or_word_tokens(text, 0.0, duration):
            tokens.append(
                TranscriptToken(
                    id=f"t_{tok_idx}",
                    text=piece_text,
                    start=p_start,
                    end=p_end,
                    kind="word",
                    sentence_id=sent_id,
                )
            )
            tok_idx += 1

    return tokens, "zh", "funasr (paraformer-zh)"


def transcribe_audio(
    wav_path: Path,
    duration: float,
    language: str = "auto",
    model_size: str | None = None,
    asr_backend: str = "faster-whisper",
) -> tuple[list[TranscriptToken], str, str]:
    """Transcribe WAV into word-level TranscriptTokens using faster-whisper or optional FunASR.

    Returns (tokens, detected_language, engine_label).
    """
    if asr_backend == "funasr" and is_funasr_available():
        try:
            return _transcribe_with_funasr(wav_path, duration)
        except Exception:
            # Cleanly fall back to faster-whisper if FunASR runtime fails
            pass

    chosen_model = model_size or os.environ.get("CUTSCRIPT_WHISPER_MODEL", "small")
    lang_arg = None if language in ("", "auto") else language

    try:
        model = _get_whisper_model(chosen_model)
        segments, info = model.transcribe(
            str(wav_path),
            language=lang_arg,
            beam_size=5,
            vad_filter=True,
            vad_parameters={"min_silence_duration_ms": 350},
            word_timestamps=True,
        )

        tokens: list[TranscriptToken] = []
        tok_idx = 0
        for sent_idx, seg in enumerate(segments):
            if seg.words:
                for w in seg.words:
                    for piece_text, p_start, p_end in _split_cjk_or_word_tokens(
                        w.word, float(w.start), float(w.end)
                    ):
                        tokens.append(
                            TranscriptToken(
                                id=f"t_{tok_idx}",
                                text=piece_text,
                                start=max(0.0, p_start),
                                end=min(duration, max(p_start + 0.02, p_end)),
                                kind="word",
                                confidence=round(float(getattr(w, "probability", 1.0)), 3),
                                sentence_id=sent_idx,
                            )
                        )
                        tok_idx += 1
            else:
                text = seg.text.strip()
                if text:
                    tokens.append(
                        TranscriptToken(
                            id=f"t_{tok_idx}",
                            text=text,
                            start=round(max(0.0, float(seg.start)), 3),
                            end=round(min(duration, float(seg.end)), 3),
                            kind="word",
                            confidence=1.0,
                            sentence_id=sent_idx,
                        )
                    )
                    tok_idx += 1

        detected_lang = getattr(info, "language", language or "auto") or "auto"
        return tokens, detected_lang, f"faster-whisper ({chosen_model})"

    except Exception as exc:
        # Graceful fallback: energy-based speech blocks so user can still cut silences offline
        silences = detect_audio_silences(wav_path, db_threshold=-35.0, min_silence_sec=0.45)
        tokens = _build_vad_fallback_tokens(duration, silences)
        return tokens, language or "auto", f"vad-only-fallback ({type(exc).__name__})"


def _build_vad_fallback_tokens(
    duration: float, silences: list[tuple[float, float]]
) -> list[TranscriptToken]:
    """Create speech block tokens from non-silent intervals when ASR is unavailable."""
    tokens: list[TranscriptToken] = []
    cursor = 0.0
    idx = 0
    for s_start, s_end in silences:
        if s_start - cursor >= 0.15:
            tokens.append(
                TranscriptToken(
                    id=f"t_{idx}",
                    text=f"[语音片段 {idx + 1}]",
                    start=round(cursor, 3),
                    end=round(s_start, 3),
                    kind="word",
                    sentence_id=idx,
                )
            )
            idx += 1
        cursor = max(cursor, s_end)

    if duration - cursor >= 0.15:
        tokens.append(
            TranscriptToken(
                id=f"t_{idx}",
                text=f"[语音片段 {idx + 1}]",
                start=round(cursor, 3),
                end=round(duration, 3),
                kind="word",
                sentence_id=idx,
            )
        )
    return tokens
