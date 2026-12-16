"""Generate a 2-speaker Chinese podcast demo MP4 + exact transcript for CutScript.

Uses two distinct open-source neural voices:
- SPEAKER_1 (Host):  zh-CN-YunxiNeural (Male)
- SPEAKER_2 (Guest): zh-CN-XiaoxiaoNeural (Female)
Renders a split-screen dual-cam podcast studio monitor that dynamically highlights
whichever speaker is talking!
"""

from __future__ import annotations

import asyncio
import json
import math
import os
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import edge_tts
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "backend"))

from app.config import get_ffmpeg_exe  # noqa: E402

ASSETS_DIR = ROOT_DIR / "backend" / "assets"
OUTPUT_MP4 = ASSETS_DIR / "demo_podcast.mp4"
OUTPUT_JSON = ASSETS_DIR / "demo_podcast_transcript.json"

SAMPLE_RATE = 16000
VOICES = {
    "SPEAKER_1": "zh-CN-YunxiNeural",
    "SPEAKER_2": "zh-CN-XiaoxiaoNeural",
}

# (text, sentence_id, speaker_id, pause_before_sec, rate)
PODCAST_ITEMS: list[tuple[str, int, str, float, str]] = [
    # Host intro (SPEAKER_1)
    ("欢迎收听本期开源技术播客，", 0, "SPEAKER_1", 1.00, "+5%"),
    ("今天请到了前端架构师林夏。", 0, "SPEAKER_1", 0.05, "+5%"),
    # Guest reply (SPEAKER_2) with realistic pause & filler
    ("哈喽大家好，", 1, "SPEAKER_2", 1.25, "+5%"),
    ("就是说", 1, "SPEAKER_2", 0.08, "+0%"),
    ("很高兴来聊本地 AI 剪辑工作流。", 1, "SPEAKER_2", 0.06, "+5%"),
    # Host asks question (stumbled NG take -> clean take)
    ("你平时剪双人播客，", 2, "SPEAKER_1", 1.20, "+5%"),
    ("不对重来。", 2, "SPEAKER_1", 0.12, "+8%"),
    ("你平时剪双人播客", 3, "SPEAKER_1", 0.90, "+5%"),
    ("最头疼的环节是什么？", 3, "SPEAKER_1", 0.05, "+5%"),
    # Guest answer (SPEAKER_2)
    ("呃", 4, "SPEAKER_2", 1.15, "-5%"),
    ("主要是两路人声互相串音，", 4, "SPEAKER_2", 0.08, "+5%"),
    ("还要一段段区分谁在说话并切掉废话。", 4, "SPEAKER_2", 0.06, "+5%"),
    # Host wrap-up (SPEAKER_1)
    ("现在用 CutScript 的声纹分离，", 5, "SPEAKER_1", 0.95, "+5%"),
    ("一键就能标出主持人和嘉宾轨道，", 5, "SPEAKER_1", 0.05, "+5%"),
    ("还能直接静音单人轨道导出播客！", 5, "SPEAKER_1", 0.05, "+5%"),
]


def _load_font(bold: bool, size: int):
    paths = (
        ["C:/Windows/Fonts/msyhbd.ttc", "C:/Windows/Fonts/simhei.ttf"]
        if bold
        else ["C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/simsun.ttc"]
    )
    for p in paths:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def _load_mono(size: int):
    for p in ("C:/Windows/Fonts/consola.ttf", "C:/Windows/Fonts/cour.ttf"):
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def _trim_silence(pcm: np.ndarray, sr: int, threshold: float = 0.015, pad_ms: int = 25) -> np.ndarray:
    if pcm.size == 0:
        return pcm
    active = np.where(np.abs(pcm) > threshold)[0]
    if active.size == 0:
        return pcm
    pad = int(sr * pad_ms / 1000)
    return pcm[max(0, int(active[0]) - pad) : min(pcm.size, int(active[-1]) + pad)]


async def _synth(text: str, voice: str, rate: str, mp3_path: Path) -> None:
    proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("HTTP_PROXY")
    comm = edge_tts.Communicate(text=text, voice=voice, rate=rate, proxy=proxy)
    await comm.save(str(mp3_path))


def _decode(ffmpeg: str, mp3_path: Path, wav_path: Path) -> np.ndarray:
    subprocess.run(
        [
            ffmpeg,
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(mp3_path),
            "-ac",
            "1",
            "-ar",
            str(SAMPLE_RATE),
            "-c:a",
            "pcm_s16le",
            str(wav_path),
        ],
        check=True,
    )
    with wave.open(str(wav_path), "rb") as wf:
        raw = wf.readframes(wf.getnframes())
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0


def _render_podcast_backdrop(active_speaker: str | None, w: int = 1280, h: int = 720) -> Image.Image:
    """Render dual-camera split-screen podcast studio desk highlighting the active speaker."""
    img = Image.new("RGB", (w, h), (16, 17, 20))
    draw = ImageDraw.Draw(img)

    # Top bar
    draw.rectangle([0, 0, w, 52], fill=(22, 23, 26))
    draw.line([(0, 52), (w, 52)], fill=(38, 41, 47), width=1)
    f_mono = _load_mono(14)
    f_title = _load_font(True, 26)
    f_sub = _load_font(False, 16)

    draw.text((68, 17), "MULTITRACK PODCAST · 2-SPEAKER DIARIZATION", fill=(140, 145, 155), font=f_mono)
    draw.text((w - 230, 17), "CUTSCRIPT v1.0 STUDIO", fill=(104, 108, 118), font=f_mono)

    cards = [
        ("SPEAKER_1", 56, 100, 616, 612, "CAM A · 主持人 (Yunxi)", "Host · Track 1", (232, 93, 42)),
        ("SPEAKER_2", 664, 100, 1224, 612, "CAM B · 嘉宾林夏 (Xiaoxiao)", "Guest · Track 2", (56, 189, 248)),
    ]

    for spk_id, x0, y0, x1, y1, title, sub, accent in cards:
        is_active = active_speaker == spk_id
        border = accent if is_active else (42, 45, 52)
        bg = (24, 26, 31) if is_active else (20, 21, 24)
        draw.rounded_rectangle([x0, y0, x1, y1], radius=16, fill=bg, outline=border, width=2 if is_active else 1)

        # Header inside cam card
        draw.ellipse([x0 + 24, y0 + 26, x0 + 36, y0 + 38], fill=accent if is_active else (64, 68, 78))
        draw.text((x0 + 48, y0 + 21), "ON AIR" if is_active else "STANDBY", fill=accent if is_active else (96, 100, 110), font=f_mono)
        draw.text((x0 + 24, y0 + 58), title, fill=(244, 244, 245) if is_active else (140, 144, 154), font=f_title)
        draw.text((x0 + 24, y0 + 96), sub, fill=(130, 134, 144), font=f_sub)
        draw.line([(x0 + 24, y0 + 132), (x1 - 24, y0 + 132)], fill=(38, 41, 48), width=1)

    return img


async def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    ffmpeg = get_ffmpeg_exe()

    parts: list[np.ndarray] = []
    tokens_out: list[dict] = []
    speaker_spans: list[tuple[float, float, str]] = []
    cursor = 0

    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp = Path(tmp_dir)
        for idx, (text, sent_id, spk_id, pause_before, rate) in enumerate(PODCAST_ITEMS):
            p_samples = int(round(pause_before * SAMPLE_RATE))
            if p_samples > 0:
                parts.append(np.random.normal(0.0, 0.0008, p_samples).astype(np.float32))
                cursor += p_samples

            mp3_p = tmp / f"p_{idx:02d}.mp3"
            wav_p = tmp / f"p_{idx:02d}.wav"
            await _synth(text, VOICES[spk_id], rate, mp3_p)
            pcm = _trim_silence(_decode(ffmpeg, mp3_p, wav_p), SAMPLE_RATE)

            ramp = min(int(SAMPLE_RATE * 0.008), pcm.size // 4)
            if ramp > 0:
                fade = np.linspace(0.0, 1.0, ramp, dtype=np.float32)
                pcm[:ramp] *= fade
                pcm[-ramp:] *= fade[::-1]

            s_sec = round(cursor / SAMPLE_RATE, 3)
            parts.append(pcm)
            cursor += pcm.size
            e_sec = round(cursor / SAMPLE_RATE, 3)

            tokens_out.append(
                {
                    "id": f"t_{idx}",
                    "text": text,
                    "start": s_sec,
                    "end": e_sec,
                    "sentence_id": sent_id,
                    "speaker": spk_id,
                }
            )
            speaker_spans.append((s_sec, e_sec, spk_id))

        parts.append(np.random.normal(0.0, 0.0008, int(1.0 * SAMPLE_RATE)).astype(np.float32))
        full_audio = np.clip(np.concatenate(parts), -0.98, 0.98)
        total_duration = round(full_audio.size / SAMPLE_RATE, 3)

        full_wav = tmp / "podcast_full.wav"
        with wave.open(str(full_wav), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(SAMPLE_RATE)
            wf.writeframes((full_audio * 32767.0).astype(np.int16).tobytes())

        w, h, fps = 1280, 720, 24
        backdrops = {
            None: np.array(_render_podcast_backdrop(None, w, h), dtype=np.uint8),
            "SPEAKER_1": np.array(_render_podcast_backdrop("SPEAKER_1", w, h), dtype=np.uint8),
            "SPEAKER_2": np.array(_render_podcast_backdrop("SPEAKER_2", w, h), dtype=np.uint8),
        }

        n_frames = int(math.ceil(total_duration * fps))
        spf = max(1, SAMPLE_RATE // fps)
        levels = np.zeros(n_frames, dtype=np.float32)
        for fi in range(n_frames):
            s0 = fi * spf
            s1 = min(full_audio.size, s0 + spf)
            if s1 > s0:
                levels[fi] = float(np.sqrt(np.mean(full_audio[s0:s1] ** 2)))
        levels = np.clip(levels / (float(np.max(levels)) or 1.0), 0.0, 1.0)
        smoothed = np.convolve(levels, np.array([0.2, 0.6, 0.2], dtype=np.float32), mode="same")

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
                str(full_wav),
                "-c:v",
                "libx264",
                "-preset",
                "medium",
                "-crf",
                "25",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-b:a",
                "128k",
                "-shortest",
                "-movflags",
                "+faststart",
                str(OUTPUT_MP4),
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        assert proc.stdin is not None

        n_bars = 21
        bar_w, bar_gap = 7, 6
        total_bw = n_bars * bar_w + (n_bars - 1) * bar_gap

        for fi in range(n_frames):
            t_sec = fi / fps
            active_spk = None
            for s0, s1, spk in speaker_spans:
                if s0 - 0.08 <= t_sec <= s1 + 0.08:
                    active_spk = spk
                    break

            frame = backdrops[active_spk].copy()
            lvl = float(smoothed[fi])

            # Draw voice equalizer in both camera cards (only active speaker pulses strongly!)
            for spk_id, cx, accent in [
                ("SPEAKER_1", 336, np.array([232, 93, 42], dtype=np.uint8)),
                ("SPEAKER_2", 944, np.array([56, 189, 248], dtype=np.uint8)),
            ]:
                is_act = active_spk == spk_id and lvl > 0.06
                start_x = cx - total_bw // 2
                cy = 405
                for bi in range(n_bars):
                    norm = abs(bi - (n_bars - 1) / 2.0) / ((n_bars - 1) / 2.0)
                    shape = max(0.18, 1.0 - norm * 0.72)
                    mod = 0.65 + 0.35 * math.sin(fi * 0.55 + bi * 0.7)
                    bh = int(4 + (lvl * 68.0 * shape * mod)) if is_act else 4
                    bx0 = start_x + bi * (bar_w + bar_gap)
                    frame[cy - bh : cy + bh, bx0 : bx0 + bar_w] = (
                        accent if is_act else np.array([58, 62, 72], dtype=np.uint8)
                    )

            proc.stdin.write(frame.tobytes())

        proc.stdin.close()
        _, err = proc.communicate()
        if proc.returncode != 0:
            raise RuntimeError(f"FFmpeg encode failed: {err.decode('utf-8', 'replace')}")

    payload = {
        "duration": total_duration,
        "speaker_labels": {"SPEAKER_1": "主持人", "SPEAKER_2": "嘉宾 · 林夏"},
        "tokens": tokens_out,
    }
    OUTPUT_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Generated {OUTPUT_MP4} ({OUTPUT_MP4.stat().st_size / 1024:.1f} KB, {total_duration:.2f}s)")


if __name__ == "__main__":
    asyncio.run(main())
