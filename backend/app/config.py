"""Configuration and path helpers for CutScript."""

from __future__ import annotations

import os
import shutil
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = Path(os.environ.get("CUTSCRIPT_DATA_DIR", str(BASE_DIR / "data")))
PROJECTS_DIR = DATA_DIR / "projects"
PROJECTS_DIR.mkdir(parents=True, exist_ok=True)


def get_ffmpeg_exe() -> str:
    """Resolve an executable FFmpeg binary (system PATH or bundled imageio-ffmpeg)."""
    env_ffmpeg = os.environ.get("FFMPEG_PATH")
    if env_ffmpeg and Path(env_ffmpeg).exists():
        return env_ffmpeg

    system_ffmpeg = shutil.which("ffmpeg")
    if system_ffmpeg:
        return system_ffmpeg

    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception as exc:  # pragma: no cover
        raise RuntimeError(
            "FFmpeg not found. Install FFmpeg or `pip install imageio-ffmpeg`."
        ) from exc


def get_ffprobe_exe() -> str | None:
    """Resolve ffprobe if available on PATH."""
    env_ffprobe = os.environ.get("FFPROBE_PATH")
    if env_ffprobe and Path(env_ffprobe).exists():
        return env_ffprobe
    return shutil.which("ffprobe")


DEFAULT_ZH_FILLERS = [
    "嗯",
    "啊",
    "呃",
    "额",
    "哦",
    "哎",
    "就是说",
    "然后呢",
    "怎么说呢",
    "对吧",
    "那啥",
]

DEFAULT_EN_FILLERS = [
    "um",
    "uh",
    "uhh",
    "umm",
    "er",
    "erm",
    "ah",
    "hmm",
    "like",
    "you know",
    "basically",
    "actually",
]
