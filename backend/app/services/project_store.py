"""Local JSON project persistence and built-in Demo project generator."""

from __future__ import annotations

import json
import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path

from app.config import PROJECTS_DIR
from app.models import CutSettings, ProjectData, ProjectSummary, TranscriptToken
from app.services.analyzer import analyze_tokens
from app.services.media import compute_waveform_peaks, extract_audio_wav, generate_demo_video, probe_media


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


def create_demo_project() -> ProjectData:
    """Create a realistic interactive demo project with silences, fillers, and NG retakes."""
    pid = f"demo_{uuid.uuid4().hex[:8]}"
    pdir = project_dir(pid)
    pdir.mkdir(parents=True, exist_ok=True)

    # Realistic bilingual talking-head rough-cut scenario (26s raw -> ~13s crisp cut!)
    demo_script: list[tuple[str, float, float, int]] = [
        # Sentence 0: First aborted NG take (starts the intro, stumbles, restarts!)
        ("大家好，", 1.20, 1.80, 0),
        ("嗯", 1.85, 2.25, 0),
        ("欢迎来到我的", 2.30, 3.05, 0),
        ("频道，今天我们", 3.10, 3.90, 0),
        ("不对重来。", 4.00, 4.75, 0),
        # Silence gap 4.75 -> 6.20 (1.45s pause)
        # Sentence 1: Clean second take!
        ("大家好，", 6.20, 6.80, 1),
        ("欢迎来到我的", 6.85, 7.55, 1),
        ("频道，今天我们来聊聊", 7.60, 8.80, 1),
        ("如何用开源工具", 8.85, 9.75, 1),
        ("十倍提升口播剪辑效率。", 9.80, 11.20, 1),
        # Silence gap 11.20 -> 12.60 (1.40s pause)
        # Sentence 2: Contains filler words
        ("其实", 12.60, 13.05, 2),
        ("就是说", 13.10, 13.65, 2),
        ("平时录完半小时视频，", 13.70, 15.10, 2),
        ("呃", 15.20, 15.65, 2),
        ("光剪停顿和卡壳就要花一小时。", 15.70, 17.40, 2),
        # Silence gap 17.40 -> 18.70 (1.30s pause)
        # Sentence 3: Another NG bad take
        ("使用 CutScript 可以一键", 18.70, 20.00, 3),
        ("啊", 20.05, 20.45, 3),
        ("导出剪映和达芬奇...", 20.50, 21.65, 3),
        # Sentence 4: Clean final take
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
    video_filename = "cutscript_demo_talking_head.mp4"
    video_path = pdir / video_filename
    wav_path = pdir / "audio.wav"

    generate_demo_video(video_path, speech_windows=speech_windows, duration=total_duration)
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

    now = _now_iso()
    project = ProjectData(
        id=pid,
        name="演示项目 · 口播智能粗剪 Demo",
        created_at=now,
        updated_at=now,
        status="ready",
        source_filename=video_filename,
        media_url=f"/api/projects/{pid}/media",
        language="zh",
        asr_engine="built-in-demo",
        media_info=media_info,
        waveform=waveform,
        tokens=analyzed_tokens,
        settings=settings,
        keep_segments=keep_segments,
        stats=stats,
    )
    return save_project(project)
