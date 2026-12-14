"""FFmpeg media utilities: probing, audio extraction, waveform peaks, demo video, and cut rendering."""

from __future__ import annotations

import json
import math
import re
import subprocess
import wave
from pathlib import Path

import numpy as np

from app.config import get_ffmpeg_exe, get_ffprobe_exe
from app.models import KeepSegment, MediaInfo


def _run_subprocess(cmd: list[str], check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=check,
    )


def probe_media(media_path: Path) -> MediaInfo:
    """Extract duration, resolution, fps, and audio info using ffprobe or ffmpeg stderr."""
    file_size = media_path.stat().st_size if media_path.exists() else 0
    ffprobe = get_ffprobe_exe()

    if ffprobe:
        try:
            proc = _run_subprocess(
                [
                    ffprobe,
                    "-v",
                    "quiet",
                    "-print_format",
                    "json",
                    "-show_format",
                    "-show_streams",
                    str(media_path),
                ],
                check=True,
            )
            data = json.loads(proc.stdout)
            duration = float(data.get("format", {}).get("duration", 0.0) or 0.0)
            width, height, fps = 1920, 1080, 30.0
            has_audio = False
            sample_rate = 16000
            for stream in data.get("streams", []):
                if stream.get("codec_type") == "video":
                    width = int(stream.get("width", width) or width)
                    height = int(stream.get("height", height) or height)
                    r_fps = stream.get("r_frame_rate", "30/1")
                    if "/" in r_fps:
                        num, den = r_fps.split("/", 1)
                        if float(den) > 0:
                            fps = round(float(num) / float(den), 3)
                elif stream.get("codec_type") == "audio":
                    has_audio = True
                    sample_rate = int(stream.get("sample_rate", 16000) or 16000)
            return MediaInfo(
                duration=round(duration, 3),
                width=width,
                height=height,
                fps=fps,
                has_audio=has_audio,
                sample_rate=sample_rate,
                file_size=file_size,
            )
        except Exception:
            pass

    # Fallback: parse `ffmpeg -i <file>` stderr (works with bundled imageio-ffmpeg)
    ffmpeg = get_ffmpeg_exe()
    proc = _run_subprocess([ffmpeg, "-hide_banner", "-i", str(media_path)], check=False)
    stderr = proc.stderr

    duration = 0.0
    m_dur = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", stderr)
    if m_dur:
        h, m, s = int(m_dur.group(1)), int(m_dur.group(2)), float(m_dur.group(3))
        duration = round(h * 3600 + m * 60 + s, 3)

    width, height = 1920, 1080
    m_res = re.search(r"Video:.*?,\s*(\d{2,5})x(\d{2,5})", stderr)
    if m_res:
        width, height = int(m_res.group(1)), int(m_res.group(2))

    fps = 30.0
    m_fps = re.search(r"(\d+(?:\.\d+)?)\s*fps", stderr)
    if m_fps:
        fps = round(float(m_fps.group(1)), 3)

    has_audio = "Audio:" in stderr
    sample_rate = 16000
    m_sr = re.search(r"Audio:.*?,\s*(\d+)\s*Hz", stderr)
    if m_sr:
        sample_rate = int(m_sr.group(1))

    return MediaInfo(
        duration=duration,
        width=width,
        height=height,
        fps=fps,
        has_audio=has_audio,
        sample_rate=sample_rate,
        file_size=file_size,
    )


def extract_audio_wav(media_path: Path, wav_path: Path, sample_rate: int = 16000) -> Path:
    """Extract 16kHz mono 16-bit PCM WAV for ASR and waveform analysis."""
    ffmpeg = get_ffmpeg_exe()
    wav_path.parent.mkdir(parents=True, exist_ok=True)
    _run_subprocess(
        [
            ffmpeg,
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(media_path),
            "-vn",
            "-ac",
            "1",
            "-ar",
            str(sample_rate),
            "-c:a",
            "pcm_s16le",
            str(wav_path),
        ],
        check=True,
    )
    return wav_path


def compute_waveform_peaks(wav_path: Path, num_bars: int = 240) -> list[float]:
    """Compute normalized [0.0, 1.0] peak amplitudes across the audio file."""
    if not wav_path.exists():
        return [0.0] * num_bars

    with wave.open(str(wav_path), "rb") as wf:
        n_frames = wf.getnframes()
        if n_frames == 0:
            return [0.0] * num_bars
        raw = wf.readframes(n_frames)

    samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if samples.size == 0:
        return [0.0] * num_bars

    chunk_size = max(1, samples.size // num_bars)
    peaks: list[float] = []
    for i in range(num_bars):
        start = i * chunk_size
        end = min(samples.size, start + chunk_size)
        if start >= samples.size:
            peaks.append(0.0)
        else:
            chunk = samples[start:end]
            rms = float(np.sqrt(np.mean(chunk * chunk)))
            peak = float(np.max(np.abs(chunk)))
            val = min(1.0, (rms * 0.65 + peak * 0.35) * 1.8)
            peaks.append(round(val, 4))

    max_val = max(peaks) if peaks else 0.0
    if max_val > 0.01:
        peaks = [round(min(1.0, p / max_val), 4) for p in peaks]
    return peaks


def detect_audio_silences(
    wav_path: Path,
    db_threshold: float = -35.0,
    min_silence_sec: float = 0.5,
    window_ms: int = 20,
) -> list[tuple[float, float]]:
    """Detect silent spans in WAV using RMS dBFS windows."""
    if not wav_path.exists():
        return []

    with wave.open(str(wav_path), "rb") as wf:
        sr = wf.getframerate()
        n_frames = wf.getnframes()
        if n_frames == 0:
            return []
        raw = wf.readframes(n_frames)

    samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    win = max(1, int(sr * window_ms / 1000))
    n_wins = samples.size // win
    if n_wins == 0:
        return []

    trimmed = samples[: n_wins * win].reshape(n_wins, win)
    rms = np.sqrt(np.mean(trimmed * trimmed, axis=1) + 1e-12)
    db = 20.0 * np.log10(rms)
    is_silent = db < db_threshold

    silences: list[tuple[float, float]] = []
    start_idx: int | None = None
    for idx, silent in enumerate(is_silent):
        if silent and start_idx is None:
            start_idx = idx
        elif not silent and start_idx is not None:
            t0 = start_idx * window_ms / 1000.0
            t1 = idx * window_ms / 1000.0
            if (t1 - t0) >= min_silence_sec:
                silences.append((round(t0, 3), round(t1, 3)))
            start_idx = None

    if start_idx is not None:
        t0 = start_idx * window_ms / 1000.0
        t1 = n_wins * window_ms / 1000.0
        if (t1 - t0) >= min_silence_sec:
            silences.append((round(t0, 3), round(t1, 3)))

    return silences


def render_cut_video(
    source_path: Path,
    output_path: Path,
    keep_segments: list[KeepSegment],
    crossfade_ms: int = 20,
    crf: int = 20,
    has_audio: bool = True,
) -> Path:
    """Render a smoothly stitched MP4 containing only kept segments with anti-click audio fades."""
    if not keep_segments:
        raise ValueError("No kept segments to export.")

    ffmpeg = get_ffmpeg_exe()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    fade_sec = max(0.0, crossfade_ms / 1000.0)
    filter_parts: list[str] = []
    concat_inputs: list[str] = []

    for idx, seg in enumerate(keep_segments):
        start = max(0.0, seg.start)
        end = max(start + 0.04, seg.end)
        dur = end - start

        filter_parts.append(
            f"[0:v]trim=start={start:.4f}:end={end:.4f},setpts=PTS-STARTPTS[v{idx}]"
        )
        if has_audio:
            seg_fade = min(fade_sec, dur / 4.0)
            audio_chain = f"[0:a]atrim=start={start:.4f}:end={end:.4f},asetpts=PTS-STARTPTS"
            if seg_fade >= 0.004:
                fade_out_start = max(0.0, dur - seg_fade)
                audio_chain += (
                    f",afade=t=in:st=0:d={seg_fade:.4f}"
                    f",afade=t=out:st={fade_out_start:.4f}:d={seg_fade:.4f}"
                )
            audio_chain += f"[a{idx}]"
            filter_parts.append(audio_chain)
            concat_inputs.append(f"[v{idx}][a{idx}]")
        else:
            concat_inputs.append(f"[v{idx}]")

    n = len(keep_segments)
    if has_audio:
        filter_parts.append(f"{''.join(concat_inputs)}concat=n={n}:v=1:a=1[outv][outa]")
    else:
        filter_parts.append(f"{''.join(concat_inputs)}concat=n={n}:v=1:a=0[outv]")

    filter_complex = ";".join(filter_parts)

    cmd = [
        ffmpeg,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(source_path),
        "-filter_complex",
        filter_complex,
        "-map",
        "[outv]",
    ]
    if has_audio:
        cmd.extend(["-map", "[outa]", "-c:a", "aac", "-b:a", "192k"])

    cmd.extend(
        [
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            str(crf),
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(output_path),
        ]
    )

    _run_subprocess(cmd, check=True)
    return output_path


def generate_demo_video(output_path: Path, speech_windows: list[tuple[float, float]], duration: float) -> Path:
    """Generate a real synthetic demo MP4 with visual SMPTE-like animation and matching audio speech envelopes."""
    ffmpeg = get_ffmpeg_exe()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # First synthesize a 16kHz WAV that has pleasant voiced-like harmonics during speech windows
    # and near-silence during silent gaps so the waveform & playback feel genuinely alive.
    sr = 16000
    total_samples = int(duration * sr)
    t = np.arange(total_samples, dtype=np.float32) / sr
    audio = np.random.normal(0.0, 0.0015, total_samples).astype(np.float32)

    for idx, (s, e) in enumerate(speech_windows):
        i0 = max(0, int(s * sr))
        i1 = min(total_samples, int(e * sr))
        if i1 <= i0:
            continue
        seg_t = t[i0:i1] - s
        seg_len = max(0.05, e - s)
        # Gentle cadence modulation mimicking human speech syllables
        base_f = 155.0 + (idx % 5) * 18.0 + 16.0 * np.sin(2 * math.pi * 1.7 * seg_t)
        syllables = 0.55 + 0.45 * np.sin(2 * math.pi * 4.2 * seg_t)
        env = np.minimum(1.0, seg_t / 0.03) * np.minimum(1.0, (seg_len - seg_t) / 0.03)
        env = np.clip(env, 0.0, 1.0)
        voice = (
            0.22 * np.sin(2 * math.pi * base_f * seg_t)
            + 0.11 * np.sin(2 * math.pi * base_f * 2.0 * seg_t)
            + 0.06 * np.sin(2 * math.pi * base_f * 3.0 * seg_t)
        )
        audio[i0:i1] += (voice * syllables * env).astype(np.float32)

    audio = np.clip(audio, -0.95, 0.95)
    pcm = (audio * 32767.0).astype(np.int16)

    tmp_wav = output_path.with_suffix(".demo_tmp.wav")
    with wave.open(str(tmp_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())

    try:
        # Use FFmpeg testsrc2 + geq-free crisp studio gradient & moving bars (fast & portable without font path issues)
        vf = (
            "testsrc2=size=1280x720:rate=30:duration={dur},"
            "eq=brightness=-0.12:saturation=0.75:contrast=1.08"
        ).format(dur=duration)
        _run_subprocess(
            [
                ffmpeg,
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
                "-f",
                "lavfi",
                "-i",
                vf,
                "-i",
                str(tmp_wav),
                "-c:v",
                "libx264",
                "-preset",
                "ultrafast",
                "-crf",
                "26",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-b:a",
                "128k",
                "-shortest",
                "-movflags",
                "+faststart",
                str(output_path),
            ],
            check=True,
        )
    finally:
        if tmp_wav.exists():
            tmp_wav.unlink(missing_ok=True)

    return output_path
