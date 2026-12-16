"""Multi-format exporter: MP4, remapped SRT, FCPXML 1.10 (DaVinci/FCP), CMX 3600 EDL (Premiere), Jianying Draft."""

from __future__ import annotations

import json
import math
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import quote

from app.models import KeepSegment, ProjectData, TranscriptToken
from app.services.media import render_cut_video


def _format_srt_time(seconds: float) -> str:
    ms_total = max(0, int(round(seconds * 1000)))
    hours, rem = divmod(ms_total, 3_600_000)
    minutes, rem = divmod(rem, 60_000)
    secs, ms = divmod(rem, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{ms:03d}"


def _format_smpte(seconds: float, fps: float) -> str:
    fps_int = max(1, int(round(fps)))
    total_frames = max(0, int(round(seconds * fps_int)))
    frames = total_frames % fps_int
    total_secs = total_frames // fps_int
    secs = total_secs % 60
    total_mins = total_secs // 60
    mins = total_mins % 60
    hours = total_mins // 60
    return f"{hours:02d}:{mins:02d}:{secs:02d}:{frames:02d}"


def _rational_time(seconds: float, fps: float) -> str:
    """Convert seconds to frame-aligned FCPXML rational time (e.g. '120/30s')."""
    fps_int = max(1, int(round(fps)))
    frames = max(0, int(round(seconds * fps_int)))
    return f"{frames}/{fps_int}s"


def _map_source_time_to_cut_time(t: float, keep_segments: list[KeepSegment]) -> float | None:
    """Map an original source timestamp onto the compacted output timeline (accounting for speedup clips)."""
    acc = 0.0
    for seg in keep_segments:
        spd = max(1.0, float(getattr(seg, "speed", 1.0) or 1.0))
        if t < seg.start:
            return acc if (seg.start - t) <= 0.15 else None
        if seg.start <= t <= seg.end:
            return acc + (t - seg.start) / spd
        acc += (seg.end - seg.start) / spd
    return None


def build_remapped_srt(
    tokens: list[TranscriptToken],
    keep_segments: list[KeepSegment],
    max_chars_per_cue: int = 28,
    speaker_labels: dict[str, str] | None = None,
) -> str:
    """Generate SRT subtitles whose timestamps align precisely with the exported cut video."""
    kept_words = [t for t in tokens if not t.deleted and t.kind != "silence"]
    if not kept_words or not keep_segments:
        return ""

    distinct_speakers = {t.speaker for t in kept_words if t.speaker}
    include_speaker = len(distinct_speakers) > 1

    cues: list[tuple[float, float, str]] = []
    buf_text = ""
    buf_start: float | None = None
    buf_end: float | None = None
    buf_speaker: str | None = None
    last_sent_id: int | None = None

    def flush():
        nonlocal buf_text, buf_start, buf_end, buf_speaker
        if buf_text.strip() and buf_start is not None and buf_end is not None:
            prefix = ""
            if include_speaker and buf_speaker:
                lbl = (speaker_labels or {}).get(buf_speaker, buf_speaker)
                prefix = f"[{lbl}] "
            cues.append((buf_start, max(buf_start + 0.25, buf_end), prefix + buf_text.strip()))
        buf_text = ""
        buf_start = None
        buf_end = None
        buf_speaker = None

    for tok in kept_words:
        mapped_start = _map_source_time_to_cut_time(tok.start, keep_segments)
        mapped_end = _map_source_time_to_cut_time(tok.end, keep_segments)
        if mapped_start is None:
            continue
        if mapped_end is None or mapped_end <= mapped_start:
            mapped_end = mapped_start + max(0.12, tok.end - tok.start)

        sent_changed = last_sent_id is not None and tok.sentence_id != last_sent_id
        spk_changed = buf_speaker is not None and tok.speaker != buf_speaker
        time_jump = buf_end is not None and (mapped_start - buf_end) > 0.8
        too_long = len(buf_text) + len(tok.text) > max_chars_per_cue

        if buf_text and (sent_changed or spk_changed or time_jump or too_long):
            flush()

        if buf_start is None:
            buf_start = mapped_start
            buf_speaker = tok.speaker
        if buf_text and tok.text and buf_text[-1].isascii() and tok.text[0].isascii():
            buf_text += " " + tok.text
        else:
            buf_text += tok.text
        buf_end = mapped_end
        last_sent_id = tok.sentence_id

    flush()

    lines: list[str] = []
    for idx, (s, e, text) in enumerate(cues, start=1):
        lines.append(str(idx))
        lines.append(f"{_format_srt_time(s)} --> {_format_srt_time(e)}")
        lines.append(text)
        lines.append("")
    return "\n".join(lines)


def build_fcpxml(project: ProjectData, source_path: Path) -> str:
    """Build FCPXML 1.10 timeline compatible with DaVinci Resolve and Final Cut Pro."""
    fps = project.media_info.fps or 30.0
    fps_int = max(1, int(round(fps)))
    width = project.media_info.width or 1920
    height = project.media_info.height or 1080
    total_src_dur = _rational_time(project.media_info.duration, fps)
    kept_total = sum(
        (seg.end - seg.start) / max(1.0, float(getattr(seg, "speed", 1.0) or 1.0))
        for seg in project.keep_segments
    )

    fcpxml = ET.Element("fcpxml", version="1.10")
    resources = ET.SubElement(fcpxml, "resources")

    ET.SubElement(
        resources,
        "format",
        id="r1",
        name=f"FFVideoFormat{height}p{fps_int}",
        frameDuration=f"1/{fps_int}s",
        width=str(width),
        height=str(height),
    )

    # Encode local path cleanly as file:// URL
    posix_path = source_path.resolve().as_posix()
    file_url = "file:///" + quote(posix_path.lstrip("/"), safe="/:")

    asset = ET.SubElement(
        resources,
        "asset",
        id="r2",
        name=project.source_filename,
        start="0s",
        duration=total_src_dur,
        hasVideo="1",
        hasAudio="1" if project.media_info.has_audio else "0",
        format="r1",
    )
    ET.SubElement(asset, "media-rep", kind="original-media", src=file_url)

    library = ET.SubElement(fcpxml, "library")
    event = ET.SubElement(library, "event", name="CutScript Exports")
    proj_el = ET.SubElement(event, "project", name=f"{project.name} - Rough Cut")
    sequence = ET.SubElement(
        proj_el,
        "sequence",
        format="r1",
        duration=_rational_time(kept_total, fps),
        tcStart="0s",
        tcFormat="NDF",
    )
    spine = ET.SubElement(sequence, "spine")

    timeline_offset = 0.0
    for idx, seg in enumerate(project.keep_segments, start=1):
        spd = max(1.0, float(getattr(seg, "speed", 1.0) or 1.0))
        src_dur = max(1.0 / fps_int, seg.end - seg.start)
        out_dur = max(1.0 / fps_int, src_dur / spd)
        clip_name = f"Speedup {spd:g}x #{idx:02d}" if spd > 1.05 else f"Clip {idx:02d}"
        clip_el = ET.SubElement(
            spine,
            "asset-clip",
            ref="r2",
            name=clip_name,
            offset=_rational_time(timeline_offset, fps),
            start=_rational_time(seg.start, fps),
            duration=_rational_time(out_dur, fps),
            format="r1",
        )
        if spd > 1.05:
            tmap = ET.SubElement(clip_el, "timeMap")
            ET.SubElement(
                tmap,
                "timept",
                time="0s",
                value=_rational_time(seg.start, fps),
                interp="linear",
            )
            ET.SubElement(
                tmap,
                "timept",
                time=_rational_time(out_dur, fps),
                value=_rational_time(seg.end, fps),
                interp="linear",
            )
        timeline_offset += out_dur

    ET.indent(fcpxml, space="  ")
    return '<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE fcpxml>\n' + ET.tostring(
        fcpxml, encoding="unicode"
    )


def build_edl(project: ProjectData) -> str:
    """Build CMX 3600 EDL compatible with Adobe Premiere Pro, DaVinci Resolve, and Avid."""
    fps = project.media_info.fps or 30.0
    title = "".join(ch if ch.isalnum() or ch in (" ", "_", "-") else "_" for ch in project.name)[:48]
    lines = [
        f"TITLE: {title}",
        "FCM: NON-DROP FRAME",
        "",
    ]

    rec_cursor = 0.0
    for idx, seg in enumerate(project.keep_segments, start=1):
        dur = max(0.04, seg.end - seg.start)
        src_in = _format_smpte(seg.start, fps)
        src_out = _format_smpte(seg.end, fps)
        rec_in = _format_smpte(rec_cursor, fps)
        rec_out = _format_smpte(rec_cursor + dur, fps)
        track = "AA/V" if project.media_info.has_audio else "V   "
        lines.append(f"{idx:03d}  AX       {track}  C        {src_in} {src_out} {rec_in} {rec_out}")
        lines.append(f"* FROM CLIP NAME: {project.source_filename}")
        lines.append("")
        rec_cursor += dur

    return "\n".join(lines)


def build_jianying_draft(project: ProjectData, source_path: Path) -> str:
    """Build a Jianying / CapCut-compatible draft_content.json timeline blueprint."""
    material_id = str(uuid.uuid4()).upper()
    total_us = int(
        round(
            sum(
                (s.end - s.start) / max(1.0, float(getattr(s, "speed", 1.0) or 1.0))
                for s in project.keep_segments
            )
            * 1_000_000
        )
    )
    source_dur_us = int(round(project.media_info.duration * 1_000_000))

    segments = []
    cursor_us = 0
    for seg in project.keep_segments:
        spd = max(1.0, float(getattr(seg, "speed", 1.0) or 1.0))
        src_start_us = int(round(seg.start * 1_000_000))
        src_dur_us = max(40_000, int(round((seg.end - seg.start) * 1_000_000)))
        target_dur_us = max(40_000, int(round(src_dur_us / spd)))
        segments.append(
            {
                "id": str(uuid.uuid4()).upper(),
                "material_id": material_id,
                "source_timerange": {"start": src_start_us, "duration": src_dur_us},
                "target_timerange": {"start": cursor_us, "duration": target_dur_us},
                "speed": spd,
                "volume": 0.0 if spd > 1.05 else 1.0,
                "enable_adjust": True,
                "visible": True,
            }
        )
        cursor_us += target_dur_us

    draft = {
        "id": str(uuid.uuid4()).upper(),
        "name": f"{project.name} - CutScript",
        "version": 360000,
        "duration": total_us,
        "canvas_config": {
            "width": project.media_info.width or 1920,
            "height": project.media_info.height or 1080,
            "ratio": "original",
        },
        "fps": project.media_info.fps or 30.0,
        "materials": {
            "videos": [
                {
                    "id": material_id,
                    "material_name": project.source_filename,
                    "path": str(source_path.resolve()),
                    "duration": source_dur_us,
                    "width": project.media_info.width or 1920,
                    "height": project.media_info.height or 1080,
                    "type": "video",
                }
            ]
        },
        "tracks": [
            {
                "id": str(uuid.uuid4()).upper(),
                "type": "video",
                "segments": segments,
            }
        ],
    }
    return json.dumps(draft, ensure_ascii=False, indent=2)


def export_project(
    project: ProjectData,
    source_path: Path,
    export_dir: Path,
    fmt: str,
    crossfade_ms: int = 20,
    video_crf: int = 20,
    studio_denoise: bool = False,
    loudness_normalize: bool = False,
) -> Path:
    """Export the project into the requested format and return the output file path."""
    export_dir.mkdir(parents=True, exist_ok=True)
    safe_stem = "".join(
        ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in Path(project.source_filename).stem
    ).strip("_") or "cutscript_output"

    if fmt == "mp4":
        out_path = export_dir / f"{safe_stem}_cut.mp4"
        render_cut_video(
            source_path=source_path,
            output_path=out_path,
            keep_segments=project.keep_segments,
            crossfade_ms=crossfade_ms,
            crf=video_crf,
            has_audio=project.media_info.has_audio,
            studio_denoise=studio_denoise,
            loudness_normalize=loudness_normalize,
        )
        return out_path

    if fmt == "srt":
        out_path = export_dir / f"{safe_stem}_cut.srt"
        spk_map = {s.id: s.label for s in project.speakers}
        out_path.write_text(
            build_remapped_srt(project.tokens, project.keep_segments, speaker_labels=spk_map),
            encoding="utf-8",
        )
        return out_path

    if fmt == "fcpxml":
        out_path = export_dir / f"{safe_stem}_davinci_fcp.fcpxml"
        out_path.write_text(build_fcpxml(project, source_path), encoding="utf-8")
        return out_path

    if fmt == "edl":
        out_path = export_dir / f"{safe_stem}_premiere.edl"
        out_path.write_text(build_edl(project), encoding="utf-8")
        return out_path

    if fmt == "jianying":
        out_path = export_dir / f"{safe_stem}_jianying_draft.json"
        out_path.write_text(build_jianying_draft(project, source_path), encoding="utf-8")
        return out_path

    raise ValueError(f"Unsupported export format: {fmt}")
