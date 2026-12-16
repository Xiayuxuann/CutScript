export type TokenKind = "word" | "silence" | "filler";
export type DeleteReason = "silence" | "filler" | "retake" | "manual";
export type SegmentKind = "speech" | "speedup";
export type AsrBackend = "faster-whisper" | "funasr";

export interface SpeakerProfile {
  id: string;
  label: string;
  color: string;
  muted: boolean;
  talk_seconds: number;
  talk_percent: number;
}

export interface CapabilitiesResponse {
  version: string;
  ffmpeg: boolean;
  cuda_available: boolean;
  asr_backends: Record<string, boolean>;
}

export interface MediaInfo {
  duration: number;
  width: number;
  height: number;
  fps: number;
  has_audio: boolean;
  sample_rate: number;
  file_size: number;
}

export interface TranscriptToken {
  id: string;
  text: string;
  start: number;
  end: number;
  kind: TokenKind;
  confidence: number;
  sentence_id: number;
  speaker?: string | null;
  deleted: boolean;
  delete_reason: DeleteReason | null;
  retake_group: number | null;
}

export interface KeepSegment {
  start: number;
  end: number;
  speed: number;
  kind: SegmentKind;
}

export interface CutSettings {
  remove_silence: boolean;
  silence_threshold_sec: number;
  silence_db_threshold: number;
  padding_sec: number;
  speedup_long_silence: boolean;
  speedup_min_silence_sec: number;
  speedup_factor: number;
  remove_fillers: boolean;
  custom_fillers: string[];
  remove_retakes: boolean;
  use_llm_retake: boolean;
  llm_base_url: string;
  llm_api_key: string;
  llm_model: string;
}

export interface ProjectStats {
  original_duration: number;
  kept_duration: number;
  saved_duration: number;
  saved_percent: number;
  silence_cuts: number;
  speedup_segments: number;
  filler_cuts: number;
  retake_cuts: number;
  manual_cuts: number;
}

export interface ProjectData {
  id: string;
  name: string;
  created_at: string;
  updated_at: string;
  status: "ready" | "transcribing" | "error";
  error_message?: string | null;
  source_filename: string;
  media_url: string;
  language: string;
  asr_engine: string;
  media_info: MediaInfo;
  waveform: number[];
  speakers: SpeakerProfile[];
  tokens: TranscriptToken[];
  settings: CutSettings;
  keep_segments: KeepSegment[];
  stats: ProjectStats;
}

export interface ProjectSummary {
  id: string;
  name: string;
  created_at: string;
  status: string;
  original_duration: number;
  kept_duration: number;
  saved_percent: number;
}

export type ExportFormat = "mp4" | "srt" | "fcpxml" | "edl" | "jianying";

export interface ExportResponse {
  filename: string;
  download_url: string;
  format: ExportFormat;
  kept_duration: number;
  segment_count: number;
}

export function formatTime(sec: number): string {
  const s = Math.max(0, sec);
  const mins = Math.floor(s / 60);
  const rem = s % 60;
  const whole = Math.floor(rem);
  const tenths = Math.floor((rem - whole) * 10);
  return `${String(mins).padStart(2, "0")}:${String(whole).padStart(2, "0")}.${tenths}`;
}
