import { useCallback, useEffect, useState } from "react";
import {
  createDemoProject,
  deleteProject,
  diarizeProject,
  getProject,
  listProjects,
  reanalyzeProject,
  updateSpeakers,
  updateTokens,
  uploadVideoProject,
} from "./api/client";
import type { AsrBackend, CutSettings, ProjectData, ProjectSummary } from "./types/editor";
import { UploadLanding } from "./components/UploadLanding";
import { Header } from "./components/Header";
import { SmartCutSidebar } from "./components/SmartCutSidebar";
import { TranscriptEditor } from "./components/TranscriptEditor";
import { VideoPlayer } from "./components/VideoPlayer";
import { WaveformTimeline } from "./components/WaveformTimeline";
import { ExportModal } from "./components/ExportModal";

interface HistoryEntry {
  updates: Array<{ id: string; prevDeleted: boolean; nextDeleted: boolean }>;
}

export default function App() {
  const [projects, setProjects] = useState<ProjectSummary[]>([]);
  const [activeProject, setActiveProject] = useState<ProjectData | null>(null);
  const [loading, setLoading] = useState(false);
  const [loadingMessage, setLoadingMessage] = useState("");
  const [analyzing, setAnalyzing] = useState(false);
  const [diarizing, setDiarizing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [currentTime, setCurrentTime] = useState(0);
  const [seekTarget, setSeekTarget] = useState<{ time: number; seq: number } | null>(null);
  const [showExport, setShowExport] = useState(false);

  const [undoStack, setUndoStack] = useState<HistoryEntry[]>([]);
  const [redoStack, setRedoStack] = useState<HistoryEntry[]>([]);

  const refreshProjects = useCallback(async () => {
    try {
      const list = await listProjects();
      setProjects(list);
    } catch {
      // Backend might still be starting up
    }
  }, []);

  useEffect(() => {
    refreshProjects();
  }, [refreshProjects]);

  const handleOpenProject = async (id: string) => {
    setLoading(true);
    setLoadingMessage("正在加载项目...");
    setError(null);
    try {
      const proj = await getProject(id);
      setActiveProject(proj);
      setCurrentTime(0);
      setUndoStack([]);
      setRedoStack([]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "加载项目失败");
    } finally {
      setLoading(false);
    }
  };

  const handleCreateDemo = async (mode: "solo" | "podcast" = "solo") => {
    setLoading(true);
    setLoadingMessage(
      mode === "podcast"
        ? "正在加载双人播客声纹分离 Demo..."
        : "正在加载真实 AI 人声口播 Demo..."
    );
    setError(null);
    try {
      const proj = await createDemoProject(mode);
      setActiveProject(proj);
      setCurrentTime(0);
      setUndoStack([]);
      setRedoStack([]);
      refreshProjects();
    } catch (err) {
      setError(err instanceof Error ? err.message : "创建 Demo 失败，请确认后端已启动");
    } finally {
      setLoading(false);
    }
  };

  const handleUpload = async (
    file: File,
    language: string,
    modelSize: string,
    asrBackend: AsrBackend,
    diarize: boolean
  ) => {
    setLoading(true);
    const engineHint = asrBackend === "funasr" ? "FunASR Paraformer" : `Whisper (${modelSize})`;
    setLoadingMessage(`正在本地提取音频并使用 ${engineHint} 转录 ${file.name}...`);
    setError(null);
    try {
      const proj = await uploadVideoProject(file, language, modelSize, asrBackend, diarize);
      setActiveProject(proj);
      setCurrentTime(0);
      setUndoStack([]);
      setRedoStack([]);
      refreshProjects();
    } catch (err) {
      setError(err instanceof Error ? err.message : "上传与转录失败");
    } finally {
      setLoading(false);
    }
  };

  const handleDiarize = async (numSpeakers?: number) => {
    if (!activeProject) return;
    setDiarizing(true);
    try {
      const updated = await diarizeProject(activeProject.id, numSpeakers);
      setActiveProject(updated);
    } catch (err) {
      setError(err instanceof Error ? err.message : "声纹分离失败");
    } finally {
      setDiarizing(false);
    }
  };

  const handleUpdateSpeaker = async (
    id: string,
    patch: { label?: string; muted?: boolean }
  ) => {
    if (!activeProject) return;
    try {
      const updated = await updateSpeakers(activeProject.id, [{ id, ...patch }]);
      setActiveProject(updated);
    } catch (err) {
      setError(err instanceof Error ? err.message : "更新说话人失败");
    }
  };

  const handleDeleteProject = async (id: string) => {
    try {
      await deleteProject(id);
      setProjects((prev) => prev.filter((p) => p.id !== id));
    } catch {
      // ignore
    }
  };

  const handleSeek = useCallback((time: number) => {
    setCurrentTime(time);
    setSeekTarget((prev) => ({ time, seq: (prev?.seq ?? 0) + 1 }));
  }, []);

  const handleToggleTokens = useCallback(
    async (ids: string[], deleted: boolean) => {
      if (!activeProject || ids.length === 0) return;

      const historyUpdates = ids
        .map((id) => {
          const tok = activeProject.tokens.find((t) => t.id === id);
          if (!tok || tok.deleted === deleted) return null;
          return { id, prevDeleted: tok.deleted, nextDeleted: deleted };
        })
        .filter((x): x is NonNullable<typeof x> => x !== null);

      if (historyUpdates.length === 0) return;

      try {
        const updated = await updateTokens(
          activeProject.id,
          historyUpdates.map((u) => ({
            id: u.id,
            deleted: u.nextDeleted,
            delete_reason: u.nextDeleted ? "manual" : null,
          }))
        );
        setActiveProject(updated);
        setUndoStack((prev) => [...prev.slice(-30), { updates: historyUpdates }]);
        setRedoStack([]);
      } catch (err) {
        setError(err instanceof Error ? err.message : "更新失败");
      }
    },
    [activeProject]
  );

  const handleUndo = useCallback(async () => {
    if (!activeProject || undoStack.length === 0) return;
    const last = undoStack[undoStack.length - 1];
    try {
      const updated = await updateTokens(
        activeProject.id,
        last.updates.map((u) => ({
          id: u.id,
          deleted: u.prevDeleted,
          delete_reason: u.prevDeleted ? "manual" : null,
        }))
      );
      setActiveProject(updated);
      setUndoStack((prev) => prev.slice(0, -1));
      setRedoStack((prev) => [...prev, last]);
    } catch {
      // ignore
    }
  }, [activeProject, undoStack]);

  const handleRedo = useCallback(async () => {
    if (!activeProject || redoStack.length === 0) return;
    const next = redoStack[redoStack.length - 1];
    try {
      const updated = await updateTokens(
        activeProject.id,
        next.updates.map((u) => ({
          id: u.id,
          deleted: u.nextDeleted,
          delete_reason: u.nextDeleted ? "manual" : null,
        }))
      );
      setActiveProject(updated);
      setRedoStack((prev) => prev.slice(0, -1));
      setUndoStack((prev) => [...prev, next]);
    } catch {
      // ignore
    }
  }, [activeProject, redoStack]);

  // Keyboard shortcuts: Ctrl+Z / Ctrl+Y
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "z") {
        e.preventDefault();
        if (e.shiftKey) handleRedo();
        else handleUndo();
      } else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "y") {
        e.preventDefault();
        handleRedo();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [handleUndo, handleRedo]);

  const handleApplySettings = async (settings: CutSettings) => {
    if (!activeProject) return;
    setAnalyzing(true);
    try {
      const updated = await reanalyzeProject(activeProject.id, settings);
      setActiveProject(updated);
      setUndoStack([]);
      setRedoStack([]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "重新分析失败");
    } finally {
      setAnalyzing(false);
    }
  };

  if (!activeProject) {
    return (
      <UploadLanding
        projects={projects}
        loading={loading}
        loadingMessage={loadingMessage}
        error={error}
        onUpload={handleUpload}
        onCreateDemo={handleCreateDemo}
        onOpenProject={handleOpenProject}
        onDeleteProject={handleDeleteProject}
      />
    );
  }

  return (
    <div className="h-screen w-screen overflow-hidden flex flex-col bg-[#111214] text-[#ECECEE]">
      <Header
        project={activeProject}
        canUndo={undoStack.length > 0}
        canRedo={redoStack.length > 0}
        onBack={() => {
          setActiveProject(null);
          refreshProjects();
        }}
        onUndo={handleUndo}
        onRedo={handleRedo}
        onOpenExport={() => setShowExport(true)}
      />

      <div className="flex-1 flex min-h-0 overflow-hidden">
        <SmartCutSidebar
          key={activeProject.id}
          settings={activeProject.settings}
          stats={activeProject.stats}
          speakers={activeProject.speakers ?? []}
          analyzing={analyzing}
          diarizing={diarizing}
          onApplySettings={handleApplySettings}
          onDiarize={handleDiarize}
          onUpdateSpeaker={handleUpdateSpeaker}
        />

        <TranscriptEditor
          tokens={activeProject.tokens}
          speakers={activeProject.speakers ?? []}
          currentTime={currentTime}
          onSeek={handleSeek}
          onToggleTokens={handleToggleTokens}
        />

        <VideoPlayer
          mediaUrl={activeProject.media_url}
          mediaInfo={activeProject.media_info}
          keepSegments={activeProject.keep_segments}
          tokens={activeProject.tokens}
          currentTime={currentTime}
          seekTarget={seekTarget}
          onTimeUpdate={setCurrentTime}
        />
      </div>

      <WaveformTimeline
        waveform={activeProject.waveform}
        duration={activeProject.media_info.duration}
        keepSegments={activeProject.keep_segments}
        currentTime={currentTime}
        onSeek={handleSeek}
      />

      {showExport && (
        <ExportModal
          project={activeProject}
          onClose={() => setShowExport(false)}
        />
      )}
    </div>
  );
}
