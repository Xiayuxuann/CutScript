"""Local JSON project persistence and built-in Demo project generator."""

from __future__ import annotations

import json
import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path

from app.config import BASE_DIR, PROJECTS_DIR
from app.models import CutSettings, ProjectData, ProjectSummary, TranscriptToken
from app.services.analyzer import analyze_tokens
from app.services.diarizer import build_speaker_profiles, diarize_tokens
from app.services.media import compute_waveform_peaks, extract_audio_wav, generate_demo_video, probe_media

DEMO_ASSETS_DIR = BASE_DIR / "backend" / "assets"
BUNDLED_DEMO_MP4 = DEMO_ASSETS_DIR / "demo_talking_head.mp4"
BUNDLED_DEMO_JSON = DEMO_ASSETS_DIR / "demo_transcript.json"
BUNDLED_PODCAST_MP4 = DEMO_ASSETS_DIR / "demo_podcast.mp4"
BUNDLED_PODCAST_JSON = DEMO_ASSETS_DIR / "demo_podcast_transcript.json"


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def project_dir(project_id: str) -> Path:
    return PROJECTS_DIR / project_id


def project_json_path(project_id: str) -> Path:
    return project_dir(project_id) / "project.json"


def save_project(project: ProjectData) -> ProjectData:
    project.updated_at = _now_iso()
    pdir = project_dir(project.id)
    pdir.mkdir(parents=True, exist_ok=True)
    project_json_path(project.id).write_text(
        project.model_dump_json(indent=2),
        encoding="utf-8",
    )
    return project


def load_project(project_id: str) -> ProjectData | None:
    path = project_json_path(project_id)
    if not path.exists():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    return ProjectData.model_validate(data)


def list_projects() -> list[ProjectSummary]:
    summaries: list[ProjectSummary] = []
    if not PROJECTS_DIR.exists():
        return summaries
    for child in PROJECTS_DIR.iterdir():
        pj = child / "project.json"
        if pj.exists():
            try:
                proj = ProjectData.model_validate_json(pj.read_text(encoding="utf-8"))
                summaries.append(
                    ProjectSummary(
                        id=proj.id,
                        name=proj.name,
                        created_at=proj.created_at,
                        status=proj.status,
                        original_duration=proj.stats.original_duration,
                        kept_duration=proj.stats.kept_duration,
                        saved_percent=proj.stats.saved_percent,
                    )
                )
            except Exception:
                continue
    summaries.sort(key=lambda item: item.created_at, reverse=True)
    return summaries


def delete_project(project_id: str) -> bool:
    pdir = project_dir(project_id)
    if pdir.exists():
        shutil.rmtree(pdir, ignore_errors=True)
        return True
    return False


def create_demo_project(mode: str = "solo") -> ProjectData:
    """Create a realistic interactive demo project ('solo' talking-head or 'podcast' 2-speaker)."""
    is_podcast = mode == "podcast"
    pid = f"demo_{'pod_' if is_podcast else ''}{uuid.uuid4().hex[:8]}"
    pdir = project_dir(pid)
    pdir.mkdir(parents=True, exist_ok=True)

    video_filename = (
        "cutscript_demo_podcast.mp4" if is_podcast else "cutscript_demo_talking_head.mp4"
    )
    video_path = pdir / video_filename
    wav_path = pdir / "audio.wav"
    speaker_labels_hint: dict[str, str] = {}

    if is_podcast and BUNDLED_PODCAST_MP4.exists() and BUNDLED_PODCAST_JSON.exists():
        shutil.copy2(BUNDLED_PODCAST_MP4, video_path)
        meta = json.loads(BUNDLED_PODCAST_JSON.read_text(encoding="utf-8"))
        raw_tokens = [
            TranscriptToken(
                id=item["id"],
                text=item["text"],
                start=float(item["start"]),
                end=float(item["end"]),
                kind="word",
                sentence_id=int(item["sentence_id"]),
                speaker=item.get("speaker"),
            )
            for item in meta.get("tokens", [])
        ]
        total_duration = float(meta.get("duration", 32.0))
        speaker_labels_hint = meta.get("speaker_labels", {})
        asr_label = "demo-podcast (2-Speaker Neural)"
        project_title = "演示项目 · 双人播客声纹分离 Demo"
    elif BUNDLED_DEMO_MP4.exists() and BUNDLED_DEMO_JSON.exists():
        shutil.copy2(BUNDLED_DEMO_MP4, video_path)
        meta = json.loads(BUNDLED_DEMO_JSON.read_text(encoding="utf-8"))
        raw_tokens = [
            TranscriptToken(
                id=item["id"],
                text=item["text"],
                start=float(item["start"]),
                end=float(item["end"]),
                kind="word",
                sentence_id=int(item["sentence_id"]),
            )
            for item in meta.get("tokens", [])
        ]
        total_duration = float(meta.get("duration", 27.6))
        asr_label = f"demo-neural ({meta.get('voice', 'zh-CN-YunxiNeural')})"
        project_title = "演示项目 · 口播智能粗剪 Demo"
    else:
        demo_script: list[tuple[str, float, float, int]] = [
            ("大家好，", 1.20, 1.80, 0),
            ("嗯", 1.85, 2.25, 0),
            ("欢迎来到我的", 2.30, 3.05, 0),
            ("频道，今天我们", 3.10, 3.90, 0),
            ("不对重来。", 4.00, 4.75, 0),
            ("大家好，", 6.20, 6.80, 1),
            ("欢迎来到我的", 6.85, 7.55, 1),
            ("频道，今天我们来聊聊", 7.60, 8.80, 1),
            ("如何用开源工具", 8.85, 9.75, 1),
            ("十倍提升口播剪辑效率。", 9.80, 11.20, 1),
            ("其实", 12.60, 13.05, 2),
            ("就是说", 13.10, 13.65, 2),
            ("平时录完半小时视频，", 13.70, 15.10, 2),
            ("呃", 15.20, 15.65, 2),
            ("光剪停顿和卡壳就要花一小时。", 15.70, 17.40, 2),
            ("使用 CutScript 可以一键", 18.70, 20.00, 3),
            ("啊", 20.05, 20.45, 3),
            ("导出剪映和达芬奇...", 20.50, 21.65, 3),
            ("使用 CutScript 可以一键", 22.10, 23.35, 4),
            ("删除废片并直接导出", 23.40, 24.65, 4),
            ("达芬奇、Premiere 和成片！", 24.70, 26.20, 4),
        ]
        total_duration = 27.6
        raw_tokens = [
            TranscriptToken(
                id=f"t_{i}",
                text=text,
                start=s,
                end=e,
                kind="word",
                sentence_id=sid,
            )
            for i, (text, s, e, sid) in enumerate(demo_script)
        ]
        speech_windows = [(s, e) for _, s, e, _ in demo_script]
        generate_demo_video(video_path, speech_windows=speech_windows, duration=total_duration)
        asr_label = "built-in-demo"
        project_title = "演示项目 · 口播智能粗剪 Demo"

    extract_audio_wav(video_path, wav_path)
    media_info = probe_media(video_path)
    waveform = compute_waveform_peaks(wav_path, num_bars=240)

    settings = CutSettings()
    analyzed_tokens, keep_segments, stats = analyze_tokens(
        raw_tokens,
        duration=media_info.duration or total_duration,
        settings=settings,
        preserve_manual=False,
    )

    if is_podcast:
        # Run real acoustic diarization or build profiles from speaker metadata
        if any(t.speaker for t in analyzed_tokens):
            speakers = build_speaker_profiles(
                analyzed_tokens, existing_labels=speaker_labels_hint
            )
        else:
            analyzed_tokens, speakers = diarize_tokens(
                wav_path, analyzed_tokens, num_speakers=2, existing_labels=speaker_labels_hint
            )
    else:
        speakers = []

    now = _now_iso()
    project = ProjectData(
        id=pid,
        name=project_title,
        created_at=now,
        updated_at=now,
        status="ready",
        source_filename=video_filename,
        media_url=f"/api/projects/{pid}/media",
        language="zh",
        asr_engine=asr_label,
        media_info=media_info,
        waveform=waveform,
        speakers=speakers,
        tokens=analyzed_tokens,
        settings=settings,
        keep_segments=keep_segments,
        stats=stats,
    )
    return save_project(project)
