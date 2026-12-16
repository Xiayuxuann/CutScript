"""End-to-end automated tests for CutScript analysis, timeline math, and multi-format exports."""

from __future__ import annotations

import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

# Ensure backend/ is importable
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.models import CutSettings, TranscriptToken
from app.services.analyzer import analyze_tokens
from app.services.diarizer import diarize_tokens
from app.services.exporter import (
    build_edl,
    build_fcpxml,
    build_jianying_draft,
    build_remapped_srt,
    export_project,
)
from app.services.project_store import create_demo_project, delete_project, project_dir
from app.services.transcriber import get_asr_capabilities


def test_smart_cut_detects_silence_fillers_and_retakes():
    raw = [
        # Bad take (sentence 0)
        TranscriptToken(id="w0", text="大家好", start=1.0, end=1.5, sentence_id=0),
        TranscriptToken(id="w1", text="嗯", start=1.55, end=1.8, sentence_id=0),
        TranscriptToken(id="w2", text="欢迎来到我的频道不对重来", start=1.85, end=3.2, sentence_id=0),
        # Silence 3.2 -> 4.6 (1.4s)
        # Clean take (sentence 1)
        TranscriptToken(id="w3", text="大家好", start=4.6, end=5.1, sentence_id=1),
        TranscriptToken(id="w4", text="欢迎来到我的频道今天讲剪辑", start=5.15, end=7.0, sentence_id=1),
        # Silence 7.0 -> 8.2 (1.2s)
        TranscriptToken(id="w5", text="就是说", start=8.2, end=8.6, sentence_id=2),
        TranscriptToken(id="w6", text="效率提升十倍", start=8.65, end=10.0, sentence_id=2),
    ]

    settings = CutSettings(
        remove_silence=True,
        silence_threshold_sec=0.6,
        remove_fillers=True,
        remove_retakes=True,
    )
    tokens, keep_segments, stats = analyze_tokens(raw, duration=11.0, settings=settings)

    # Retake sentence 0 must be deleted
    sent0 = [t for t in tokens if t.kind != "silence" and t.sentence_id == 0]
    assert all(t.deleted and t.delete_reason == "retake" for t in sent0)

    # Clean sentence 1 must be kept
    sent1 = [t for t in tokens if t.kind != "silence" and t.sentence_id == 1]
    assert all(not t.deleted for t in sent1)

    # Filler "就是说" must be deleted
    filler = next(t for t in tokens if t.text == "就是说")
    assert filler.deleted and filler.delete_reason == "filler"

    # Silence tokens must be inserted & deleted
    silences = [t for t in tokens if t.kind == "silence" and t.deleted]
    assert len(silences) >= 2

    # Keep segments must be strictly smaller than original duration
    assert len(keep_segments) >= 1
    assert stats.kept_duration < stats.original_duration
    assert stats.saved_percent > 30.0


def test_demo_project_and_all_export_formats(tmp_path):
    project = create_demo_project()
    try:
        assert project.stats.original_duration > 20.0
        assert project.stats.kept_duration < project.stats.original_duration
        assert project.stats.retake_cuts > 0
        assert project.stats.filler_cuts > 0
        assert project.stats.silence_cuts > 0
        assert len(project.waveform) == 240

        source_path = project_dir(project.id) / project.source_filename
        assert source_path.exists()

        # 1. SRT remapped subtitles
        srt_text = build_remapped_srt(project.tokens, project.keep_segments)
        assert "-->" in srt_text
        assert "不对重来" not in srt_text
        assert "十倍提升口播剪辑效率" in srt_text

        # 2. FCPXML 1.10 (DaVinci / Final Cut Pro)
        fcpxml_text = build_fcpxml(project, source_path)
        root = ET.fromstring(fcpxml_text.split("<!DOCTYPE fcpxml>\n", 1)[1])
        assert root.tag == "fcpxml"
        clips = root.findall(".//asset-clip")
        assert len(clips) == len(project.keep_segments)

        # 3. CMX 3600 EDL (Premiere Pro)
        edl_text = build_edl(project)
        assert "TITLE:" in edl_text
        assert "FROM CLIP NAME:" in edl_text

        # 4. Jianying / CapCut Draft JSON
        jy_data = json.loads(build_jianying_draft(project, source_path))
        assert len(jy_data["tracks"][0]["segments"]) == len(project.keep_segments)

        # 5. Real FFmpeg cut MP4 render
        mp4_path = export_project(
            project=project,
            source_path=source_path,
            export_dir=tmp_path,
            fmt="mp4",
            crossfade_ms=20,
            video_crf=26,
        )
        assert mp4_path.exists()
        assert mp4_path.stat().st_size > 10_000
    finally:
        delete_project(project.id)


def test_screen_recording_speedup_and_studio_audio_mastering(tmp_path):
    project = create_demo_project()
    try:
        settings = CutSettings(
            remove_silence=True,
            silence_threshold_sec=0.6,
            speedup_long_silence=True,
            speedup_min_silence_sec=1.0,
            speedup_factor=4.0,
            remove_fillers=True,
            remove_retakes=True,
        )
        tokens, keep_segments, stats = analyze_tokens(
            project.tokens,
            duration=project.media_info.duration,
            settings=settings,
            preserve_manual=False,
        )
        project.tokens = tokens
        project.keep_segments = keep_segments
        project.settings = settings
        project.stats = stats

        # Verify fast-forward segments were created for long silent waits
        speedup_segs = [s for s in keep_segments if s.kind == "speedup"]
        assert len(speedup_segs) >= 2
        assert stats.speedup_segments == len(speedup_segs)
        assert all(s.speed == 4.0 for s in speedup_segs)

        source_path = project_dir(project.id) / project.source_filename

        # Verify FCPXML emits <timeMap> speed nodes for fast-forward clips
        fcpxml_text = build_fcpxml(project, source_path)
        assert "<timeMap>" in fcpxml_text

        # Verify Jianying JSON emits 4.0x speed + muted volume for speedup clips
        jy_data = json.loads(build_jianying_draft(project, source_path))
        jy_speeds = [seg["speed"] for seg in jy_data["tracks"][0]["segments"]]
        assert 4.0 in jy_speeds

        # Verify real FFmpeg renders fast-forward + studio denoise + -14 LUFS loudnorm MP4
        mastered_mp4 = export_project(
            project=project,
            source_path=source_path,
            export_dir=tmp_path,
            fmt="mp4",
            crossfade_ms=20,
            video_crf=26,
            studio_denoise=True,
            loudness_normalize=True,
        )
        assert mastered_mp4.exists()
        assert mastered_mp4.stat().st_size > 10_000
    finally:
        delete_project(project.id)


def test_podcast_speaker_diarization_and_capabilities():
    # 1. Verify ASR capability detection (faster-whisper + optional funasr)
    _, backends = get_asr_capabilities()
    assert backends["faster-whisper"] is True
    assert "funasr" in backends

    # 2. Verify 2-speaker neural podcast demo & offline acoustic speaker diarization
    project = create_demo_project(mode="podcast")
    try:
        assert len(project.speakers) == 2
        wav_path = project_dir(project.id) / "audio.wav"
        assert wav_path.exists()

        # Strip speaker metadata and run acoustic diarization from scratch on real male+female WAV
        stripped = [t.model_copy(update={"speaker": None}) for t in project.tokens]
        diarized_tokens, profiles = diarize_tokens(wav_path, stripped, num_speakers=2)
        assert len(profiles) == 2

        # Verify sentences 0 (male host) and 1 (female guest) were separated into different speakers
        spk_s0 = next(t.speaker for t in diarized_tokens if t.kind != "silence" and t.sentence_id == 0)
        spk_s1 = next(t.speaker for t in diarized_tokens if t.kind != "silence" and t.sentence_id == 1)
        assert spk_s0 is not None and spk_s1 is not None
        assert spk_s0 != spk_s1

        # Verify speaker-labeled SRT export for multi-speaker podcasts
        spk_map = {s.id: s.label for s in project.speakers}
        srt_text = build_remapped_srt(
            project.tokens, project.keep_segments, speaker_labels=spk_map
        )
        assert "[主持人]" in srt_text
        assert "[嘉宾 · 林夏]" in srt_text
    finally:
        delete_project(project.id)
