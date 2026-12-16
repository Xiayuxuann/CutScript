"""Pydantic domain models for CutScript."""

from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field


TokenKind = Literal["word", "silence", "filler"]
DeleteReason = Literal["silence", "filler", "retake", "manual"]
SegmentKind = Literal["speech", "speedup"]
AsrBackend = Literal["faster-whisper", "funasr"]


class SpeakerProfile(BaseModel):
    id: str
    label: str
    color: str = "#E85D2A"
    muted: bool = False
    talk_seconds: float = 0.0
    talk_percent: float = 0.0


class MediaInfo(BaseModel):
    duration: float = 0.0
    width: int = 1920
    height: int = 1080
    fps: float = 30.0
    has_audio: bool = True
    sample_rate: int = 16000
    file_size: int = 0


class TranscriptToken(BaseModel):
    """Smallest editable unit in the document-style timeline."""

    id: str
    text: str
    start: float
    end: float
    kind: TokenKind = "word"
    confidence: float = 1.0
    sentence_id: int = 0
    speaker: str | None = None
    deleted: bool = False
    delete_reason: DeleteReason | None = None
    retake_group: int | None = None


class KeepSegment(BaseModel):
    """Contiguous kept media range after padding & merging (supports fast-forward speedup)."""

    start: float
    end: float
    speed: float = 1.0
    kind: SegmentKind = "speech"


class CutSettings(BaseModel):
    remove_silence: bool = True
    silence_threshold_sec: float = Field(default=0.6, ge=0.15, le=5.0)
    silence_db_threshold: float = Field(default=-35.0, ge=-60.0, le=-10.0)
    padding_sec: float = Field(default=0.12, ge=0.0, le=0.5)
    # Screen-recording mode: speed up long silent waits instead of hard-cutting them
    speedup_long_silence: bool = False
    speedup_min_silence_sec: float = Field(default=1.2, ge=0.5, le=10.0)
    speedup_factor: float = Field(default=4.0, ge=2.0, le=8.0)
    remove_fillers: bool = True
    custom_fillers: list[str] = Field(default_factory=list)
    remove_retakes: bool = True
    # Optional OpenAI-compatible LLM endpoint (works with Ollama, DeepSeek, OpenAI, etc.)
    use_llm_retake: bool = False
    llm_base_url: str = "http://localhost:11434/v1"
    llm_api_key: str = ""
    llm_model: str = "qwen2.5:7b"


class ProjectStats(BaseModel):
    original_duration: float = 0.0
    kept_duration: float = 0.0
    saved_duration: float = 0.0
    saved_percent: float = 0.0
    silence_cuts: int = 0
    speedup_segments: int = 0
    filler_cuts: int = 0
    retake_cuts: int = 0
    manual_cuts: int = 0


class ProjectData(BaseModel):
    id: str
    name: str
    created_at: str
    updated_at: str
    status: Literal["ready", "transcribing", "error"] = "ready"
    error_message: str | None = None
    source_filename: str
    media_url: str
    language: str = "auto"
    asr_engine: str = "faster-whisper"
    media_info: MediaInfo = Field(default_factory=MediaInfo)
    waveform: list[float] = Field(default_factory=list)
    speakers: list[SpeakerProfile] = Field(default_factory=list)
    tokens: list[TranscriptToken] = Field(default_factory=list)
    settings: CutSettings = Field(default_factory=CutSettings)
    keep_segments: list[KeepSegment] = Field(default_factory=list)
    stats: ProjectStats = Field(default_factory=ProjectStats)


class DiarizeRequest(BaseModel):
    num_speakers: int | None = Field(default=None, ge=1, le=6)


class SpeakerUpdateItem(BaseModel):
    id: str
    label: str | None = None
    muted: bool | None = None


class SpeakerUpdateRequest(BaseModel):
    speakers: list[SpeakerUpdateItem]


class CapabilitiesResponse(BaseModel):
    version: str
    ffmpeg: bool
    cuda_available: bool
    asr_backends: dict[str, bool]


class ProjectSummary(BaseModel):
    id: str
    name: str
    created_at: str
    status: str
    original_duration: float
    kept_duration: float
    saved_percent: float


class TokenUpdateItem(BaseModel):
    id: str
    deleted: bool
    delete_reason: DeleteReason | None = None


class BulkTokenUpdateRequest(BaseModel):
    updates: list[TokenUpdateItem]


class AnalyzeRequest(BaseModel):
    settings: CutSettings


class ExportRequest(BaseModel):
    format: Literal["mp4", "srt", "fcpxml", "edl", "jianying"] = "mp4"
    crossfade_ms: int = Field(default=20, ge=0, le=100)
    video_crf: int = Field(default=20, ge=14, le=32)
    studio_denoise: bool = False
    loudness_normalize: bool = False


class ExportResponse(BaseModel):
    filename: str
    download_url: str
    format: str
    kept_duration: float
    segment_count: int
