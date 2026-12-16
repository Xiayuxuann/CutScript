"""Offline multi-speaker diarization engine (stereo L/R channel + acoustic pitch/MFCC clustering)."""

from __future__ import annotations

import math
import wave
from collections import defaultdict
from pathlib import Path

import numpy as np

from app.models import SpeakerProfile, TranscriptToken

SPEAKER_PALETTE = [
    "#E85D2A",  # Studio Signal Orange
    "#38BDF8",  # Crisp Sky
    "#34D399",  # Muted Emerald
    "#FBBF24",  # Warm Amber
]


def _mel_filterbank(sr: int, n_fft: int, n_mels: int = 26, fmin: float = 70.0, fmax: float = 7600.0) -> np.ndarray:
    """Construct a triangular Mel filterbank matrix of shape (n_mels, n_fft // 2 + 1)."""
    def hz_to_mel(hz: float) -> float:
        return 2595.0 * math.log10(1.0 + hz / 700.0)

    def mel_to_hz(mel: float) -> float:
        return 700.0 * (10.0 ** (mel / 2595.0) - 1.0)

    mel_pts = np.linspace(hz_to_mel(fmin), hz_to_mel(min(fmax, sr / 2.0)), n_mels + 2)
    hz_pts = np.array([mel_to_hz(float(m)) for m in mel_pts], dtype=np.float32)
    bins = np.floor((n_fft + 1) * hz_pts / sr).astype(int)

    fb = np.zeros((n_mels, n_fft // 2 + 1), dtype=np.float32)
    for m in range(1, n_mels + 1):
        left, center, right = bins[m - 1], bins[m], bins[m + 1]
        if center > left:
            for k in range(left, center):
                fb[m - 1, k] = (k - left) / float(center - left)
        if right > center:
            for k in range(center, right):
                fb[m - 1, k] = (right - k) / float(right - center)
    return fb


def _extract_utterance_embedding(samples: np.ndarray, sr: int) -> np.ndarray | None:
    """Extract a speaker voiceprint vector (12-dim MFCCs + pitch-band ratio) in pure NumPy."""
    if samples.size < int(sr * 0.18):
        return None

    # Pre-emphasis boosts vocal tract formant clarity
    emphasized = np.append(samples[0], samples[1:] - 0.97 * samples[:-1]).astype(np.float32)

    frame_len = int(sr * 0.025)
    hop = int(sr * 0.010)
    n_fft = 512
    n_mels = 26
    n_mfcc = 13

    window = np.hanning(frame_len).astype(np.float32)
    mel_fb = _mel_filterbank(sr, n_fft, n_mels=n_mels)
    freqs = np.fft.rfftfreq(n_fft, d=1.0 / sr)
    low_mask = (freqs >= 80.0) & (freqs < 200.0)
    mid_mask = (freqs >= 200.0) & (freqs < 420.0)

    # Precompute DCT-II matrix for MFCCs (skip c0 volume coefficient -> keep c1..c12)
    k_idx = np.arange(n_mfcc)[:, None]
    n_idx = np.arange(n_mels)[None, :]
    dct = np.cos(math.pi * k_idx * (n_idx + 0.5) / n_mels).astype(np.float32)

    # Compute RMS threshold to keep only voiced/active frames
    frame_starts = list(range(0, max(1, emphasized.size - frame_len), hop))
    rms_list = [
        float(np.sqrt(np.mean(samples[s : s + frame_len] ** 2)))
        for s in frame_starts
        if s + frame_len <= samples.size
    ]
    if not rms_list:
        return None
    rms_thresh = max(0.012, float(np.percentile(rms_list, 40)) * 0.6)

    mfcc_frames: list[np.ndarray] = []
    f0_ratios: list[float] = []

    for s, rms in zip(frame_starts, rms_list):
        if rms < rms_thresh:
            continue
        seg = emphasized[s : s + frame_len] * window
        power = (np.abs(np.fft.rfft(seg, n=n_fft)) ** 2) / n_fft
        mel_e = np.dot(mel_fb, power) + 1e-10
        log_mel = np.log(mel_e)
        mfcc = np.dot(dct, log_mel)[1:]  # 12 timbre cepstrals (volume-invariant)
        mfcc_frames.append(mfcc)

        raw_seg = samples[s : s + frame_len] * window
        raw_pow = np.abs(np.fft.rfft(raw_seg, n=n_fft)) ** 2
        low_e = float(np.mean(raw_pow[low_mask])) + 1e-10
        mid_e = float(np.mean(raw_pow[mid_mask])) + 1e-10
        f0_ratios.append(math.log10(mid_e / low_e))

    if not mfcc_frames:
        return None

    mean_mfcc = np.mean(np.stack(mfcc_frames, axis=0), axis=0)
    median_pitch_ratio = float(np.median(f0_ratios)) if f0_ratios else 0.0

    feat = np.concatenate(
        [
            np.array([median_pitch_ratio * 2.0], dtype=np.float32),
            mean_mfcc.astype(np.float32),
        ]
    )
    return feat


def _kmeans_cluster(X: np.ndarray, k: int, max_iter: int = 25) -> tuple[np.ndarray, float]:
    """Deterministic k-means clustering returning (labels, inertia)."""
    n = X.shape[0]
    if n <= k:
        return np.arange(n, dtype=int) % k, 0.0

    # Deterministic initialization: pick furthest points from mean & each other
    mean_vec = np.mean(X, axis=0)
    first = int(np.argmax(np.sum((X - mean_vec) ** 2, axis=1)))
    centers = [X[first].copy()]
    for _ in range(1, k):
        dists = np.min(
            np.stack([np.sum((X - c) ** 2, axis=1) for c in centers], axis=1),
            axis=1,
        )
        centers.append(X[int(np.argmax(dists))].copy())
    C = np.stack(centers, axis=0)

    labels = np.zeros(n, dtype=int)
    for _ in range(max_iter):
        dists = np.stack([np.sum((X - C[j]) ** 2, axis=1) for j in range(k)], axis=1)
        new_labels = np.argmin(dists, axis=1)
        if np.array_equal(new_labels, labels):
            break
        labels = new_labels
        for j in range(k):
            members = X[labels == j]
            if members.size > 0:
                C[j] = np.mean(members, axis=0)

    inertia = float(sum(np.sum((X[labels == j] - C[j]) ** 2) for j in range(k)))
    return labels, inertia


def _silhouette_score_simple(X: np.ndarray, labels: np.ndarray) -> float:
    """Compute mean silhouette score for cluster quality check without sklearn."""
    n = X.shape[0]
    unique = np.unique(labels)
    if unique.size < 2 or n <= unique.size:
        return 0.0
    dists = np.sqrt(
        np.maximum(0.0, np.sum((X[:, None, :] - X[None, :, :]) ** 2, axis=2))
    )
    scores = []
    for i in range(n):
        same = (labels == labels[i]) & (np.arange(n) != i)
        a_i = float(np.mean(dists[i, same])) if np.any(same) else 0.0
        b_vals = [
            float(np.mean(dists[i, labels == lbl]))
            for lbl in unique
            if lbl != labels[i] and np.any(labels == lbl)
        ]
        b_i = min(b_vals) if b_vals else 0.0
        denom = max(a_i, b_i)
        scores.append((b_i - a_i) / denom if denom > 1e-8 else 0.0)
    return float(np.mean(scores))


def diarize_tokens(
    wav_path: Path,
    tokens: list[TranscriptToken],
    num_speakers: int | None = None,
    existing_labels: dict[str, str] | None = None,
) -> tuple[list[TranscriptToken], list[SpeakerProfile]]:
    """Assign speaker IDs to sentence groups using acoustic timbre/pitch clustering."""
    updated = [t.model_copy(deep=True) for t in tokens]
    sentences: dict[int, list[TranscriptToken]] = defaultdict(list)
    for tok in updated:
        if tok.kind != "silence":
            sentences[tok.sentence_id].append(tok)

    ordered_sids = sorted(sentences.keys())
    if not ordered_sids or not wav_path.exists():
        return updated, []

    with wave.open(str(wav_path), "rb") as wf:
        sr = wf.getframerate()
        n_channels = wf.getnchannels()
        raw = wf.readframes(wf.getnframes())

    pcm = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if n_channels > 1:
        pcm = pcm.reshape(-1, n_channels).mean(axis=1)

    embeddings: list[np.ndarray] = []
    valid_sids: list[int] = []
    for sid in ordered_sids:
        s_start = min(t.start for t in sentences[sid])
        s_end = max(t.end for t in sentences[sid])
        i0 = max(0, int(s_start * sr))
        i1 = min(pcm.size, int(s_end * sr))
        emb = _extract_utterance_embedding(pcm[i0:i1], sr)
        if emb is not None:
            embeddings.append(emb)
            valid_sids.append(sid)

    sid_to_speaker: dict[int, str] = {}
    if len(embeddings) >= 2:
        X = np.stack(embeddings, axis=0)
        # Standardize features while preserving strong F0 weight
        std = np.std(X, axis=0)
        std[std < 1e-5] = 1.0
        X_norm = (X - np.mean(X, axis=0)) / std
        X_norm[:, 0] *= 1.8  # Emphasize vocal pitch difference

        if num_speakers is not None and num_speakers >= 1:
            chosen_k = min(num_speakers, len(embeddings))
            labels, _ = _kmeans_cluster(X_norm, chosen_k)
        else:
            # Automatically decide between 1 speaker vs 2..3 speakers via silhouette separation
            best_k = 1
            best_score = 0.28  # Require meaningful voice separation to split speakers
            best_labels = np.zeros(len(embeddings), dtype=int)
            for k in range(2, min(4, len(embeddings) + 1)):
                lbls, _ = _kmeans_cluster(X_norm, k)
                if np.unique(lbls).size < k:
                    continue
                score = _silhouette_score_simple(X_norm, lbls)
                if score > best_score:
                    best_score = score
                    best_k = k
                    best_labels = lbls
            labels = best_labels if best_k > 1 else np.zeros(len(embeddings), dtype=int)

        # Normalize speaker numbering by order of first appearance
        remapped: dict[int, str] = {}
        next_num = 1
        for sid, raw_lbl in zip(valid_sids, labels):
            lbl_int = int(raw_lbl)
            if lbl_int not in remapped:
                remapped[lbl_int] = f"SPEAKER_{next_num}"
                next_num += 1
            sid_to_speaker[sid] = remapped[lbl_int]
    else:
        for sid in ordered_sids:
            sid_to_speaker[sid] = "SPEAKER_1"

    # Fill any short/skipped utterances with nearest neighbor speaker
    last_spk = "SPEAKER_1"
    for sid in ordered_sids:
        spk = sid_to_speaker.get(sid, last_spk)
        sid_to_speaker[sid] = spk
        last_spk = spk
        for tok in sentences[sid]:
            tok.speaker = spk

    profiles = build_speaker_profiles(updated, existing_labels=existing_labels)
    return updated, profiles


def build_speaker_profiles(
    tokens: list[TranscriptToken],
    existing_labels: dict[str, str] | None = None,
    existing_muted: dict[str, bool] | None = None,
) -> list[SpeakerProfile]:
    """Compute speaker talk-time profiles from tokens."""
    talk_sec: dict[str, float] = defaultdict(float)
    order: list[str] = []
    for tok in tokens:
        if tok.kind == "silence" or not tok.speaker:
            continue
        if tok.speaker not in order:
            order.append(tok.speaker)
        if not tok.deleted:
            talk_sec[tok.speaker] += max(0.0, tok.end - tok.start)

    total = sum(talk_sec.values()) or 1.0
    profiles: list[SpeakerProfile] = []
    for idx, spk_id in enumerate(order):
        sec = round(talk_sec.get(spk_id, 0.0), 2)
        default_label = f"说话人 {idx + 1}"
        label = (existing_labels or {}).get(spk_id, default_label)
        muted = (existing_muted or {}).get(spk_id, False)
        profiles.append(
            SpeakerProfile(
                id=spk_id,
                label=label,
                color=SPEAKER_PALETTE[idx % len(SPEAKER_PALETTE)],
                muted=muted,
                talk_seconds=sec,
                talk_percent=round((sec / total) * 100.0, 1) if total > 0 else 0.0,
            )
        )
    return profiles
