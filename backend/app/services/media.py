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
    studio_denoise: bool = False,
    loudness_normalize: bool = False,
) -> Path:
    """Render a smoothly stitched MP4 supporting anti-click fades, fast-forward waits, and studio audio mastering."""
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
        speed = max(1.0, float(getattr(seg, "speed", 1.0) or 1.0))

        if speed > 1.05:
            out_dur = max(0.05, dur / speed)
            filter_parts.append(
                f"[0:v]trim=start={start:.4f}:end={end:.4f},setpts=(PTS-STARTPTS)/{speed:.4f}[v{idx}]"
            )
            if has_audio:
                # Emit exact-length muted audio segment for crisp A/V sync during fast-forward waits
                a_end = start + out_dur
                filter_parts.append(
                    f"[0:a]atrim=start={start:.4f}:end={a_end:.4f},asetpts=PTS-STARTPTS,volume=0[a{idx}]"
                )
                concat_inputs.append(f"[v{idx}][a{idx}]")
            else:
                concat_inputs.append(f"[v{idx}]")
        else:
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
    audio_map = "[outa]"
    if has_audio:
        filter_parts.append(f"{''.join(concat_inputs)}concat=n={n}:v=1:a=1[raw_a_v][raw_a]")
        # Rename outputs cleanly: concat outputs video then audio
        filter_parts[-1] = f"{''.join(concat_inputs)}concat=n={n}:v=1:a=1[outv][raw_a]"

        master_chain: list[str] = []
        if studio_denoise:
            # Broadcast studio voice cleanup: rumble high-pass + FFT denoise + gentle vocal compressor
            master_chain.append(
                "highpass=f=85,afftdn=nf=-25:nt=w,acompressor=threshold=-18dB:ratio=3:attack=10:release=120:makeup=2"
            )
        if loudness_normalize:
            # Broadcast / YouTube / Bilibili standard loudness (-14 LUFS)
            master_chain.append("loudnorm=I=-14:TP=-1.5:LRA=11")

        if master_chain:
            filter_parts.append(f"[raw_a]{','.join(master_chain)}[outa]")
            audio_map = "[outa]"
        else:
            audio_map = "[raw_a]"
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
        cmd.extend(["-map", audio_map, "-c:a", "aac", "-b:a", "192k"])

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
        # Render a sleek minimalist studio camera/podcast monitor video (640x360 upscaled cleanly,
        # fast numpy generation -> pipe raw RGB24 to FFmpeg, zero garish test bars!).
        w, h, fps = 640, 360, 24
        n_frames = int(math.ceil(duration * fps))

        # Precompute subtle dark studio vignette background
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        cx, cy = w * 0.5, h * 0.46
        dist = np.sqrt(((xx - cx) / (w * 0.65)) ** 2 + ((yy - cy) / (h * 0.65)) ** 2)
        vig = np.clip(1.0 - dist * 0.52, 0.38, 1.0)
        base_frame = np.zeros((h, w, 3), dtype=np.uint8)
        base_frame[:, :, 0] = np.clip(22 * vig, 0, 255).astype(np.uint8)
        base_frame[:, :, 1] = np.clip(24 * vig, 0, 255).astype(np.uint8)
        base_frame[:, :, 2] = np.clip(28 * vig, 0, 255).astype(np.uint8)

        # Draw crisp studio camera viewfinder corner brackets (subtle muted slate)
        bracket_color = np.array([72, 78, 88], dtype=np.uint8)
        m, blen = 22, 18
        base_frame[m : m + 2, m : m + blen] = bracket_color
        base_frame[m : m + blen, m : m + 2] = bracket_color
        base_frame[m : m + 2, w - m - blen : w - m] = bracket_color
        base_frame[m : m + blen, w - m - 2 : w - m] = bracket_color
        base_frame[h - m - 2 : h - m, m : m + blen] = bracket_color
        base_frame[h - m - blen : h - m, m : m + 2] = bracket_color
        base_frame[h - m - 2 : h - m, w - m - blen : w - m] = bracket_color
        base_frame[h - m - blen : h - m, w - m - 2 : w - m] = bracket_color

        # Subtle center desk horizon line
        base_frame[int(h * 0.72), 40 : w - 40] = np.array([38, 41, 48], dtype=np.uint8)

        # Precompute circular mask for subtle speaking studio ring & REC tally dot
        ring_dist = np.sqrt((xx - cx) ** 2 + (yy - (h * 0.44)) ** 2)
        rec_mask = ((xx - 44) ** 2 + (yy - 40) ** 2) <= 25

        # Precompute per-frame audio RMS for voice-reactive equalizer bars
        spf = max(1, sr // fps)
        frame_levels = np.zeros(n_frames, dtype=np.float32)
        for fi in range(n_frames):
            s0 = fi * spf
            s1 = min(audio.size, s0 + spf)
            if s1 > s0:
                frame_levels[fi] = float(np.sqrt(np.mean(audio[s0:s1] ** 2)))
        max_lvl = float(np.max(frame_levels)) or 1.0
        frame_levels = np.clip(frame_levels / max_lvl, 0.0, 1.0)

        proc = subprocess.Popen(
            [
                ffmpeg,
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
                "-f",
                "rawvideo",
                "-vcodec",
                "rawvideo",
                "-pix_fmt",
                "rgb24",
                "-s",
                f"{w}x{h}",
                "-r",
                str(fps),
                "-i",
                "-",
                "-i",
                str(tmp_wav),
                "-vf",
                "scale=1280:720:flags=bicubic",
                "-c:v",
                "libx264",
                "-preset",
                "ultrafast",
                "-crf",
                "23",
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
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        assert proc.stdin is not None

        n_bars = 25
        bar_w = 6
        bar_gap = 6
        total_bw = n_bars * bar_w + (n_bars - 1) * bar_gap
        start_x = (w - total_bw) // 2
        center_y = int(h * 0.44)

        for fi in range(n_frames):
            frame = base_frame.copy()
            lvl = float(frame_levels[fi])
            is_speaking = lvl > 0.14

            # Subtle pulsing studio halo when speaking
            halo_r = 56.0 + lvl * 28.0
            halo_band = (ring_dist >= halo_r - 1.6) & (ring_dist <= halo_r + 1.6)
            if is_speaking:
                frame[halo_band] = np.array([235, 94, 48], dtype=np.uint8)
            else:
                frame[halo_band] = np.array([50, 54, 62], dtype=np.uint8)

            # REC tally dot (blinks calmly every second)
            if (fi // (fps // 2)) % 2 == 0:
                frame[rec_mask] = np.array([232, 74, 52], dtype=np.uint8)
            else:
                frame[rec_mask] = np.array([92, 36, 30], dtype=np.uint8)

            # Voice-reactive minimalist equalizer bars in center stage
            for bi in range(n_bars):
                norm_pos = abs(bi - (n_bars - 1) / 2.0) / ((n_bars - 1) / 2.0)
                shape = max(0.18, 1.0 - norm_pos * 0.78)
                wave_mod = 0.68 + 0.32 * math.sin(fi * 0.45 + bi * 0.65)
                bh = int(4 + (lvl * 48.0 * shape * wave_mod))
                bx0 = start_x + bi * (bar_w + bar_gap)
                bx1 = bx0 + bar_w
                by0 = max(40, center_y - bh)
                by1 = min(h - 60, center_y + bh)
                if is_speaking:
                    frame[by0:by1, bx0:bx1] = np.array([242, 240, 236], dtype=np.uint8)
                else:
                    frame[by0:by1, bx0:bx1] = np.array([62, 66, 74], dtype=np.uint8)

            # Bottom subtle progress hairline inside video frame
            prog_w = int((w - 80) * (fi / max(1, n_frames - 1)))
            frame[h - 32 : h - 30, 40 : w - 40] = np.array([42, 45, 52], dtype=np.uint8)
            if prog_w > 0:
                frame[h - 32 : h - 30, 40 : 40 + prog_w] = np.array([235, 94, 48], dtype=np.uint8)

            proc.stdin.write(frame.tobytes())

        proc.stdin.close()
        _, err = proc.communicate()
        if proc.returncode != 0:
            raise RuntimeError(f"FFmpeg demo generation failed: {err.decode('utf-8', 'replace')}")
    finally:
        if tmp_wav.exists():
            tmp_wav.unlink(missing_ok=True)

    return output_path
