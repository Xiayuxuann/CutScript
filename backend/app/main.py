"""FastAPI entrypoint for CutScript."""

from __future__ import annotations

import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import BASE_DIR, get_ffmpeg_exe
from app.models import (
    AnalyzeRequest,
    BulkTokenUpdateRequest,
    CapabilitiesResponse,
    CutSettings,
    DiarizeRequest,
    ExportRequest,
    ExportResponse,
    ProjectData,
    ProjectSummary,
    SpeakerUpdateRequest,
)
from app.services.analyzer import analyze_tokens, compute_timeline
from app.services.diarizer import build_speaker_profiles, diarize_tokens
from app.services.exporter import export_project
from app.services.media import compute_waveform_peaks, extract_audio_wav, probe_media
from app.services.project_store import (
    create_demo_project,
    delete_project,
    list_projects,
    load_project,
    project_dir,
    save_project,
)
from app.services.transcriber import get_asr_capabilities, transcribe_audio

app = FastAPI(
    title="CutScript API",
    description="Open-source local AI rough-cut video editor backend.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health_check() -> dict[str, str]:
    ffmpeg_ok = "ok"
    try:
        get_ffmpeg_exe()
    except Exception as exc:
        ffmpeg_ok = f"missing: {exc}"
    return {"status": "ok", "app": "CutScript", "ffmpeg": ffmpeg_ok}


@app.get("/api/capabilities", response_model=CapabilitiesResponse)
def get_capabilities() -> CapabilitiesResponse:
    ffmpeg_ok = True
    try:
        get_ffmpeg_exe()
    except Exception:
        ffmpeg_ok = False
    cuda_ok, backends = get_asr_capabilities()
    return CapabilitiesResponse(
        version="1.0.0",
        ffmpeg=ffmpeg_ok,
        cuda_available=cuda_ok,
        asr_backends=backends,
    )


@app.get("/api/projects", response_model=list[ProjectSummary])
def get_projects() -> list[ProjectSummary]:
    return list_projects()


@app.post("/api/projects/demo", response_model=ProjectData)
def post_demo_project(mode: str = "solo") -> ProjectData:
    return create_demo_project(mode=mode)


@app.post("/api/projects/upload", response_model=ProjectData)
async def upload_project(
    file: UploadFile = File(...),
    language: str = Form(default="auto"),
    model_size: str = Form(default="small"),
    asr_backend: str = Form(default="faster-whisper"),
    diarize: bool = Form(default=False),
) -> ProjectData:
    if not file.filename:
        raise HTTPException(status_code=400, detail="Missing filename.")

    pid = uuid.uuid4().hex[:10]
    pdir = project_dir(pid)
    pdir.mkdir(parents=True, exist_ok=True)

    safe_name = Path(file.filename).name
    source_path = pdir / safe_name
    with source_path.open("wb") as out:
        shutil.copyfileobj(file.file, out)

    try:
        media_info = probe_media(source_path)
        wav_path = pdir / "audio.wav"
        if media_info.has_audio:
            extract_audio_wav(source_path, wav_path)
            waveform = compute_waveform_peaks(wav_path, num_bars=240)
            raw_tokens, detected_lang, engine_label = transcribe_audio(
                wav_path=wav_path,
                duration=media_info.duration,
                language=language,
                model_size=model_size,
                asr_backend=asr_backend,
            )
        else:
            waveform = [0.0] * 240
            raw_tokens, detected_lang, engine_label = [], language, "no-audio"

        settings = CutSettings()
        analyzed_tokens, keep_segments, stats = analyze_tokens(
            raw_tokens,
            duration=media_info.duration,
            settings=settings,
            preserve_manual=False,
        )

        speakers = []
        if diarize and media_info.has_audio and wav_path.exists():
            analyzed_tokens, speakers = diarize_tokens(wav_path, analyzed_tokens)

        now = datetime.now(timezone.utc).isoformat()
        project = ProjectData(
            id=pid,
            name=Path(safe_name).stem,
            created_at=now,
            updated_at=now,
            status="ready",
            source_filename=safe_name,
            media_url=f"/api/projects/{pid}/media",
            language=detected_lang,
            asr_engine=engine_label,
            media_info=media_info,
            waveform=waveform,
            speakers=speakers,
            tokens=analyzed_tokens,
            settings=settings,
            keep_segments=keep_segments,
            stats=stats,
        )
        return save_project(project)
    except Exception as exc:
        shutil.rmtree(pdir, ignore_errors=True)
        raise HTTPException(status_code=500, detail=f"Failed to process media: {exc}") from exc


@app.get("/api/projects/{project_id}", response_model=ProjectData)
def get_project(project_id: str) -> ProjectData:
    proj = load_project(project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found.")
    return proj


@app.delete("/api/projects/{project_id}")
def remove_project(project_id: str) -> dict[str, bool]:
    deleted = delete_project(project_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Project not found.")
    return {"deleted": True}


@app.get("/api/projects/{project_id}/media")
def stream_media(project_id: str):
    proj = load_project(project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found.")
    media_path = project_dir(project_id) / proj.source_filename
    if not media_path.exists():
        raise HTTPException(status_code=404, detail="Source media file not found.")
    return FileResponse(media_path, filename=proj.source_filename)


@app.post("/api/projects/{project_id}/analyze", response_model=ProjectData)
def reanalyze_project(project_id: str, req: AnalyzeRequest) -> ProjectData:
    proj = load_project(project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found.")

    proj.settings = req.settings
    tokens, keep_segments, stats = analyze_tokens(
        proj.tokens,
        duration=proj.media_info.duration,
        settings=req.settings,
        preserve_manual=False,
    )
    proj.tokens = tokens
    proj.keep_segments = keep_segments
    proj.stats = stats
    if proj.speakers:
        proj.speakers = build_speaker_profiles(
            proj.tokens,
            existing_labels={s.id: s.label for s in proj.speakers},
            existing_muted={s.id: s.muted for s in proj.speakers},
        )
    return save_project(proj)


@app.post("/api/projects/{project_id}/diarize", response_model=ProjectData)
def diarize_project(project_id: str, req: DiarizeRequest) -> ProjectData:
    proj = load_project(project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found.")

    wav_path = project_dir(project_id) / "audio.wav"
    if not wav_path.exists():
        source_path = project_dir(project_id) / proj.source_filename
        if source_path.exists():
            extract_audio_wav(source_path, wav_path)

    existing_labels = {s.id: s.label for s in proj.speakers}
    tokens, speakers = diarize_tokens(
        wav_path=wav_path,
        tokens=proj.tokens,
        num_speakers=req.num_speakers,
        existing_labels=existing_labels,
    )
    proj.tokens = tokens
    proj.speakers = speakers
    return save_project(proj)


@app.patch("/api/projects/{project_id}/speakers", response_model=ProjectData)
def update_speakers(project_id: str, req: SpeakerUpdateRequest) -> ProjectData:
    proj = load_project(project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found.")

    labels_map = {s.id: s.label for s in proj.speakers}
    muted_map = {s.id: s.muted for s in proj.speakers}

    for item in req.speakers:
        if item.label is not None and item.label.strip():
            labels_map[item.id] = item.label.strip()
        if item.muted is not None:
            muted_map[item.id] = item.muted
            for tok in proj.tokens:
                if tok.kind != "silence" and tok.speaker == item.id:
                    if item.muted:
                        tok.deleted = True
                        tok.delete_reason = "manual"
                    elif tok.delete_reason == "manual":
                        tok.deleted = False
                        tok.delete_reason = None

    keep_segments, stats = compute_timeline(
        proj.tokens,
        duration=proj.media_info.duration,
        settings=proj.settings,
    )
    proj.keep_segments = keep_segments
    proj.stats = stats
    proj.speakers = build_speaker_profiles(
        proj.tokens,
        existing_labels=labels_map,
        existing_muted=muted_map,
    )
    return save_project(proj)


@app.patch("/api/projects/{project_id}/tokens", response_model=ProjectData)
def update_tokens(project_id: str, req: BulkTokenUpdateRequest) -> ProjectData:
    proj = load_project(project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found.")

    update_map = {item.id: item for item in req.updates}
    for tok in proj.tokens:
        if tok.id in update_map:
            upd = update_map[tok.id]
            tok.deleted = upd.deleted
            if upd.deleted:
                tok.delete_reason = upd.delete_reason or "manual"
            else:
                tok.delete_reason = None

    keep_segments, stats = compute_timeline(
        proj.tokens,
        duration=proj.media_info.duration,
        settings=proj.settings,
    )
    proj.keep_segments = keep_segments
    proj.stats = stats
    if proj.speakers:
        proj.speakers = build_speaker_profiles(
            proj.tokens,
            existing_labels={s.id: s.label for s in proj.speakers},
            existing_muted={s.id: s.muted for s in proj.speakers},
        )
    return save_project(proj)


@app.post("/api/projects/{project_id}/export", response_model=ExportResponse)
def export_project_endpoint(project_id: str, req: ExportRequest) -> ExportResponse:
    proj = load_project(project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found.")
    if not proj.keep_segments:
        raise HTTPException(status_code=400, detail="Nothing to export: all segments are deleted.")

    source_path = project_dir(project_id) / proj.source_filename
    if not source_path.exists():
        raise HTTPException(status_code=404, detail="Source media missing.")

    export_dir = project_dir(project_id) / "exports"
    try:
        out_path = export_project(
            project=proj,
            source_path=source_path,
            export_dir=export_dir,
            fmt=req.format,
            crossfade_ms=req.crossfade_ms,
            video_crf=req.video_crf,
            studio_denoise=req.studio_denoise,
            loudness_normalize=req.loudness_normalize,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Export failed: {exc}") from exc

    return ExportResponse(
        filename=out_path.name,
        download_url=f"/api/projects/{project_id}/exports/{out_path.name}",
        format=req.format,
        kept_duration=proj.stats.kept_duration,
        segment_count=len(proj.keep_segments),
    )


@app.get("/api/projects/{project_id}/exports/{filename}")
def download_export(project_id: str, filename: str):
    safe_name = Path(filename).name
    target = project_dir(project_id) / "exports" / safe_name
    if not target.exists():
        raise HTTPException(status_code=404, detail="Export file not found.")
    return FileResponse(target, filename=safe_name)


# Production / Docker mode: serve built frontend/dist when present
_FRONTEND_DIST = BASE_DIR / "frontend" / "dist"
if _FRONTEND_DIST.exists() and (_FRONTEND_DIST / "index.html").exists():
    app.mount("/", StaticFiles(directory=str(_FRONTEND_DIST), html=True), name="frontend")
