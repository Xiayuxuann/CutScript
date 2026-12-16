"""Generate CutScript's built-in realistic AI-voiced talking-head demo video & exact transcript.

Uses open-source `edge-tts` (neural voice zh-CN-YunxiNeural) + Pillow + FFmpeg to create a compact,
zero-copyright studio presentation demo with real human-sounding speech, realistic pauses,
filler words, and stumbled NG retakes.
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
OUTPUT_MP4 = ASSETS_DIR / "demo_talking_head.mp4"
OUTPUT_JSON = ASSETS_DIR / "demo_transcript.json"

VOICE = "zh-CN-YunxiNeural"
SAMPLE_RATE = 16000

# Script items: (text, sentence_id, pause_before_sec, rate, slide_index)
# Deliberately includes realistic pauses, Chinese fillers ("嗯", "就是说", "呃", "啊"),
# and two stumbled NG retakes so CutScript's 3-in-1 rough-cut engine shines!
DEMO_ITEMS: list[tuple[str, int, float, str, int]] = [
    # Sentence 0: Aborted NG Take 1 (stumbles and restarts!)
    ("大家好，", 0, 1.15, "+4%", 0),
    ("嗯", 0, 0.08, "-5%", 0),
    ("欢迎来到我的", 0, 0.06, "+4%", 0),
    ("频道，今天我们", 0, 0.06, "+2%", 0),
    ("不对重来。", 0, 0.14, "+8%", 0),
    # Long awkward pause before clean Take 2
    ("大家好，", 1, 1.45, "+4%", 0),
    ("欢迎来到我的", 1, 0.04, "+6%", 0),
    ("频道，今天我们来聊聊", 1, 0.04, "+6%", 0),
    ("如何用开源工具", 1, 0.05, "+5%", 0),
    ("十倍提升口播剪辑效率。", 1, 0.04, "+5%", 0),
    # Pause + Sentence 2 with natural filler words
    ("其实", 2, 1.35, "+5%", 1),
    ("就是说", 2, 0.08, "+0%", 1),
    ("平时录完半小时视频，", 2, 0.06, "+5%", 1),
    ("呃", 2, 0.10, "-5%", 1),
    ("光剪停顿和卡壳就要花一小时。", 2, 0.08, "+5%", 1),
    # Pause + Sentence 3: Aborted NG Take 2
    ("使用 CutScript 可以一键", 3, 1.25, "+5%", 2),
    ("啊", 3, 0.08, "-5%", 2),
    ("导出剪映和达芬奇...", 3, 0.08, "+2%", 2),
    # Quick restart -> Clean final take (Sentence 4)
    ("使用 CutScript 可以一键", 4, 0.50, "+6%", 2),
    ("删除废片并直接导出", 4, 0.04, "+6%", 2),
    ("达芬奇、Premiere 和成片！", 4, 0.04, "+6%", 2),
]

SLIDES = [
    {
        "tag": "SLIDE 01 · ROUGH CUT PAIN POINT",
        "title": "开源口播粗剪工作流",
        "subtitle": "把 80% 枯燥的废片清理交给本地 AI",
        "bullets": [
            "100% 本地 Whisper 词级时间戳转录",
            "自动定位长静音停顿 + 气口留白",
            "像改 Word 文档一样划掉废片",
        ],
    },
    {
        "tag": "SLIDE 02 · 3-IN-1 SMART ENGINE",
        "title": "静音 · 口癖 · NG 重录",
        "subtitle": "不只是音量切静音，更懂口播语义结构",
        "bullets": [
            "自动清理「嗯 / 啊 / 呃 / 就是说」等口头禅",
            "智能识别说错重录的 NG 废片，只留最佳一遍",
            "零渲染实时跳切预览，所见即所得",
        ],
    },
    {
        "tag": "SLIDE 03 · LOSSLESS NLE EXPORT",
        "title": "一键直出专业剪辑工程",
        "subtitle": "不重造剪辑软件，无缝衔接你的主力工具",
        "bullets": [
            "DaVinci Resolve / Final Cut Pro (.fcpxml)",
            "Adobe Premiere Pro (.edl) & 剪映草稿 (.json)",
            "防爆音淡化 MP4 + 自动重映射 SRT 字幕",
        ],
    },
]


def _load_font(bold: bool, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        [
            "C:/Windows/Fonts/msyhbd.ttc",
            "C:/Windows/Fonts/simhei.ttf",
            "/System/Library/Fonts/PingFang.ttc",
        ]
        if bold
        else [
            "C:/Windows/Fonts/msyh.ttc",
            "C:/Windows/Fonts/simsun.ttc",
            "/System/Library/Fonts/PingFang.ttc",
        ]
    )
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def _load_mono_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in (
        "C:/Windows/Fonts/consola.ttf",
        "C:/Windows/Fonts/CascadiaMono.ttf",
        "C:/Windows/Fonts/cour.ttf",
    ):
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def _trim_silence(pcm: np.ndarray, sr: int, threshold: float = 0.015, pad_ms: int = 28) -> np.ndarray:
    """Trim leading and trailing silence from an individual TTS clip."""
    if pcm.size == 0:
        return pcm
    abs_pcm = np.abs(pcm)
    active = np.where(abs_pcm > threshold)[0]
    if active.size == 0:
        return pcm
    pad = int(sr * pad_ms / 1000)
    i0 = max(0, int(active[0]) - pad)
    i1 = min(pcm.size, int(active[-1]) + pad)
    return pcm[i0:i1]


async def _synthesize_clip(text: str, rate: str, mp3_path: Path) -> None:
    proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("HTTP_PROXY")
    communicate = edge_tts.Communicate(text=text, voice=VOICE, rate=rate, proxy=proxy)
    await communicate.save(str(mp3_path))


def _decode_mp3_to_pcm(ffmpeg: str, mp3_path: Path, wav_path: Path) -> np.ndarray:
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


def _render_slide_backdrop(slide_idx: int, w: int = 1280, h: int = 720) -> Image.Image:
    """Render a crisp dark keynote + studio monitor backdrop for each slide."""
    img = Image.new("RGB", (w, h), (17, 18, 20))
    draw = ImageDraw.Draw(img)

    # Subtle top bar & studio border
    draw.rectangle([0, 0, w, 54], fill=(22, 23, 26))
    draw.line([(0, 54), (w, 54)], fill=(38, 41, 47), width=1)

    font_mono_sm = _load_mono_font(15)
    font_mono_xs = _load_mono_font(13)
    font_title = _load_font(True, 44)
    font_sub = _load_font(False, 21)
    font_bullet = _load_font(False, 20)
    font_tag = _load_mono_font(14)

    # Top header text
    draw.text((76, 18), "CAM A · 720P 24FPS · AI NEURAL VOICE", fill=(138, 143, 152), font=font_mono_sm)
    draw.text((w - 255, 18), "CUTSCRIPT DEMO DECK", fill=(110, 114, 124), font=font_mono_sm)

    # Left Keynote Slide Area
    slide = SLIDES[slide_idx]
    lx = 76
    draw.text((lx, 124), slide["tag"], fill=(232, 93, 42), font=font_tag)
    draw.text((lx, 160), slide["title"], fill=(244, 244, 245), font=font_title)
    draw.text((lx, 226), slide["subtitle"], fill=(161, 161, 170), font=font_sub)
    draw.line([(lx, 276), (720, 276)], fill=(40, 43, 50), width=1)

    by = 308
    for item in slide["bullets"]:
        draw.ellipse([lx, by + 9, lx + 8, by + 17], fill=(232, 93, 42))
        draw.text((lx + 24, by), item, fill=(220, 222, 228), font=font_bullet)
        by += 52

    # Right Studio Voice Monitor Card
    rx0, ry0, rx1, ry1 = 810, 118, 1210, 578
    draw.rounded_rectangle([rx0, ry0, rx1, ry1], radius=16, fill=(22, 23, 26), outline=(44, 47, 54), width=1)
    draw.text((rx0 + 26, ry0 + 24), "HOST AUDIO MONITOR", fill=(120, 124, 134), font=font_mono_xs)
    draw.text((rx0 + 26, ry0 + 48), "Yunxi · Neural Studio", fill=(236, 236, 238), font=_load_font(True, 20))
    draw.line([(rx0 + 24, ry0 + 88), (rx1 - 24, ry0 + 88)], fill=(38, 41, 47), width=1)

    # Viewfinder corner marks inside monitor card
    mx0, my0, mx1, my1 = rx0 + 28, ry0 + 112, rx1 - 28, ry1 - 92
    bc = (72, 76, 86)
    bl = 16
    draw.line([(mx0, my0), (mx0 + bl, my0)], fill=bc, width=2)
    draw.line([(mx0, my0), (mx0, my0 + bl)], fill=bc, width=2)
    draw.line([(mx1 - bl, my0), (mx1, my0)], fill=bc, width=2)
    draw.line([(mx1, my0), (mx1, my0 + bl)], fill=bc, width=2)
    draw.line([(mx0, my1), (mx0 + bl, my1)], fill=bc, width=2)
    draw.line([(mx0, my1 - bl), (mx0, my1)], fill=bc, width=2)
    draw.line([(mx1 - bl, my1), (mx1, my1)], fill=bc, width=2)
    draw.line([(mx1, my1 - bl), (mx1, my1)], fill=bc, width=2)

    draw.text((rx0 + 28, ry1 - 54), "48kHz PCM · LOCAL ASR READY", fill=(104, 108, 118), font=font_mono_xs)

    return img


async def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    ffmpeg = get_ffmpeg_exe()

    parts: list[np.ndarray] = []
    tokens_out: list[dict] = []
    slide_timeline: list[tuple[float, float, int]] = []
    cursor_samples = 0

    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp = Path(tmp_dir)
        for idx, (text, sent_id, pause_before, rate, slide_idx) in enumerate(DEMO_ITEMS):
            pause_samples = int(round(pause_before * SAMPLE_RATE))
            if pause_samples > 0:
                # Subtle natural room tone instead of digital zero
                room = np.random.normal(0.0, 0.0008, pause_samples).astype(np.float32)
                parts.append(room)
                cursor_samples += pause_samples

            mp3_p = tmp / f"clip_{idx:02d}.mp3"
            wav_p = tmp / f"clip_{idx:02d}.wav"
            await _synthesize_clip(text, rate, mp3_p)
            pcm = _trim_silence(_decode_mp3_to_pcm(ffmpeg, mp3_p, wav_p), SAMPLE_RATE)

            # Gentle 8ms edge ramp to avoid clicks
            ramp = min(int(SAMPLE_RATE * 0.008), pcm.size // 4)
            if ramp > 0:
                fade = np.linspace(0.0, 1.0, ramp, dtype=np.float32)
                pcm[:ramp] *= fade
                pcm[-ramp:] *= fade[::-1]

            start_sec = round(cursor_samples / SAMPLE_RATE, 3)
            parts.append(pcm)
            cursor_samples += pcm.size
            end_sec = round(cursor_samples / SAMPLE_RATE, 3)

            tokens_out.append(
                {
                    "id": f"t_{idx}",
                    "text": text,
                    "start": start_sec,
                    "end": end_sec,
                    "sentence_id": sent_id,
                }
            )
            slide_timeline.append((start_sec, end_sec, slide_idx))

        # Tail room tone (1.2s)
        tail_samples = int(1.2 * SAMPLE_RATE)
        parts.append(np.random.normal(0.0, 0.0008, tail_samples).astype(np.float32))
        cursor_samples += tail_samples

        full_audio = np.clip(np.concatenate(parts), -0.98, 0.98)
        total_duration = round(full_audio.size / SAMPLE_RATE, 3)

        full_wav = tmp / "demo_full.wav"
        with wave.open(str(full_wav), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(SAMPLE_RATE)
            wf.writeframes((full_audio * 32767.0).astype(np.int16).tobytes())

        # Pre-render the 3 crisp slide backdrops as numpy RGB arrays
        w, h, fps = 1280, 720, 24
        backdrops = [np.array(_render_slide_backdrop(i, w, h), dtype=np.uint8) for i in range(len(SLIDES))]

        n_frames = int(math.ceil(total_duration * fps))
        spf = max(1, SAMPLE_RATE // fps)
        frame_levels = np.zeros(n_frames, dtype=np.float32)
        for fi in range(n_frames):
            s0 = fi * spf
            s1 = min(full_audio.size, s0 + spf)
            if s1 > s0:
                frame_levels[fi] = float(np.sqrt(np.mean(full_audio[s0:s1] ** 2)))
        max_lvl = float(np.max(frame_levels)) or 1.0
        frame_levels = np.clip(frame_levels / max_lvl, 0.0, 1.0)

        # Smooth levels slightly for silky equalizer animation
        smoothed = np.convolve(frame_levels, np.array([0.2, 0.6, 0.2], dtype=np.float32), mode="same")

        # Precompute REC tally dot mask (top-left header bar) & studio circle inside right card
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        rec_mask = ((xx - 48) ** 2 + (yy - 27) ** 2) <= 49
        ring_cx, ring_cy = 1010.0, 358.0
        ring_dist = np.sqrt((xx - ring_cx) ** 2 + (yy - ring_cy) ** 2)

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

        n_bars = 19
        bar_w = 6
        bar_gap = 6
        total_bw = n_bars * bar_w + (n_bars - 1) * bar_gap
        start_x = int(ring_cx - total_bw // 2)
        center_y = int(ring_cy)

        for fi in range(n_frames):
            t_sec = fi / fps
            # Pick slide corresponding to current timestamp
            active_slide = 0
            for s_t, _, s_idx in slide_timeline:
                if t_sec >= s_t - 0.35:
                    active_slide = s_idx

            frame = backdrops[active_slide].copy()
            lvl = float(smoothed[fi])
            is_speaking = lvl > 0.08

            # Blinking REC tally dot
            if (fi // (fps // 2)) % 2 == 0:
                frame[rec_mask] = np.array([232, 93, 42], dtype=np.uint8)
            else:
                frame[rec_mask] = np.array([84, 38, 26], dtype=np.uint8)

            # Voice-reactive studio ring inside right card
            halo_r = 74.0 + lvl * 28.0
            halo_band = (ring_dist >= halo_r - 1.8) & (ring_dist <= halo_r + 1.8)
            frame[halo_band] = (
                np.array([232, 93, 42], dtype=np.uint8)
                if is_speaking
                else np.array([52, 56, 66], dtype=np.uint8)
            )

            # Equalizer bars driven by REAL neural voice amplitude
            for bi in range(n_bars):
                norm_pos = abs(bi - (n_bars - 1) / 2.0) / ((n_bars - 1) / 2.0)
                shape = max(0.18, 1.0 - norm_pos * 0.75)
                wave_mod = 0.65 + 0.35 * math.sin(fi * 0.55 + bi * 0.72)
                bh = int(4 + (lvl * 56.0 * shape * wave_mod))
                bx0 = start_x + bi * (bar_w + bar_gap)
                bx1 = bx0 + bar_w
                by0 = max(240, center_y - bh)
                by1 = min(475, center_y + bh)
                frame[by0:by1, bx0:bx1] = (
                    np.array([244, 244, 245], dtype=np.uint8)
                    if is_speaking
                    else np.array([68, 72, 82], dtype=np.uint8)
                )

            # Bottom progress bar
            prog_w = int((w - 152) * (fi / max(1, n_frames - 1)))
            frame[h - 38 : h - 35, 76 : w - 76] = np.array([36, 39, 46], dtype=np.uint8)
            if prog_w > 0:
                frame[h - 38 : h - 35, 76 : 76 + prog_w] = np.array([232, 93, 42], dtype=np.uint8)

            proc.stdin.write(frame.tobytes())

        proc.stdin.close()
        _, err = proc.communicate()
        if proc.returncode != 0:
            raise RuntimeError(f"FFmpeg encode failed: {err.decode('utf-8', 'replace')}")

    payload = {
        "voice": VOICE,
        "duration": total_duration,
        "tokens": tokens_out,
    }
    OUTPUT_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    size_kb = OUTPUT_MP4.stat().st_size / 1024
    print(f"Generated {OUTPUT_MP4} ({size_kb:.1f} KB, {total_duration:.2f}s) + {OUTPUT_JSON}")


if __name__ == "__main__":
    asyncio.run(main())
