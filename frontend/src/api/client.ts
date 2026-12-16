import type {
  AsrBackend,
  CapabilitiesResponse,
  CutSettings,
  DeleteReason,
  ExportFormat,
  ExportResponse,
  ProjectData,
  ProjectSummary,
} from "../types/editor";

async function handleResponse<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const body = await res.json();
      detail = body.detail || detail;
    } catch {
      // ignore
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export async function getCapabilities(): Promise<CapabilitiesResponse> {
  const res = await fetch("/api/capabilities");
  return handleResponse<CapabilitiesResponse>(res);
}

export async function listProjects(): Promise<ProjectSummary[]> {
  const res = await fetch("/api/projects");
  return handleResponse<ProjectSummary[]>(res);
}

export async function getProject(projectId: string): Promise<ProjectData> {
  const res = await fetch(`/api/projects/${projectId}`);
  return handleResponse<ProjectData>(res);
}

export async function createDemoProject(mode: "solo" | "podcast" = "solo"): Promise<ProjectData> {
  const res = await fetch(`/api/projects/demo?mode=${mode}`, { method: "POST" });
  return handleResponse<ProjectData>(res);
}

export async function uploadVideoProject(
  file: File,
  language = "auto",
  modelSize = "small",
  asrBackend: AsrBackend = "faster-whisper",
  diarize = false
): Promise<ProjectData> {
  const form = new FormData();
  form.append("file", file);
  form.append("language", language);
  form.append("model_size", modelSize);
  form.append("asr_backend", asrBackend);
  form.append("diarize", String(diarize));
  const res = await fetch("/api/projects/upload", {
    method: "POST",
    body: form,
  });
  return handleResponse<ProjectData>(res);
}

export async function diarizeProject(
  projectId: string,
  numSpeakers?: number
): Promise<ProjectData> {
  const res = await fetch(`/api/projects/${projectId}/diarize`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ num_speakers: numSpeakers ?? null }),
  });
  return handleResponse<ProjectData>(res);
}

export async function updateSpeakers(
  projectId: string,
  speakers: Array<{ id: string; label?: string; muted?: boolean }>
): Promise<ProjectData> {
  const res = await fetch(`/api/projects/${projectId}/speakers`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ speakers }),
  });
  return handleResponse<ProjectData>(res);
}

export async function deleteProject(projectId: string): Promise<void> {
  const res = await fetch(`/api/projects/${projectId}`, { method: "DELETE" });
  await handleResponse<{ deleted: boolean }>(res);
}

export async function reanalyzeProject(
  projectId: string,
  settings: CutSettings
): Promise<ProjectData> {
  const res = await fetch(`/api/projects/${projectId}/analyze`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ settings }),
  });
  return handleResponse<ProjectData>(res);
}

export async function updateTokens(
  projectId: string,
  updates: Array<{ id: string; deleted: boolean; delete_reason?: DeleteReason | null }>
): Promise<ProjectData> {
  const res = await fetch(`/api/projects/${projectId}/tokens`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ updates }),
  });
  return handleResponse<ProjectData>(res);
}

export async function exportProjectFile(
  projectId: string,
  format: ExportFormat,
  crossfadeMs = 20,
  videoCrf = 20,
  studioDenoise = false,
  loudnessNormalize = false
): Promise<ExportResponse> {
  const res = await fetch(`/api/projects/${projectId}/export`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      format,
      crossfade_ms: crossfadeMs,
      video_crf: videoCrf,
      studio_denoise: studioDenoise,
      loudness_normalize: loudnessNormalize,
    }),
  });
  return handleResponse<ExportResponse>(res);
}
