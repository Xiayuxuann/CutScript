import {
  ArrowLeft,
  Download,
  Scissors,
  Sparkles,
  Undo2,
  Redo2,
  Clock,
} from "lucide-react";
import { formatTime, type ProjectData } from "../types/editor";

interface HeaderProps {
  project: ProjectData;
  canUndo: boolean;
  canRedo: boolean;
  onBack: () => void;
  onUndo: () => void;
  onRedo: () => void;
  onOpenExport: () => void;
}

export function Header({
  project,
  canUndo,
  canRedo,
  onBack,
  onUndo,
  onRedo,
  onOpenExport,
}: HeaderProps) {
  const { stats } = project;

  return (
    <header className="h-14 border-b border-zinc-800/80 bg-zinc-950/90 backdrop-blur px-4 flex items-center justify-between gap-4 shrink-0">
      <div className="flex items-center gap-3 min-w-0">
        <button
          onClick={onBack}
          className="p-1.5 rounded-lg text-zinc-400 hover:text-zinc-100 hover:bg-zinc-800/80 transition cursor-pointer"
          title="返回项目列表"
        >
          <ArrowLeft className="w-4 h-4" />
        </button>

        <div className="flex items-center gap-2">
          <div className="w-7 h-7 rounded-lg bg-gradient-to-br from-violet-500 to-indigo-600 flex items-center justify-center shadow-lg shadow-violet-500/20">
            <Scissors className="w-4 h-4 text-white" />
          </div>
          <span className="font-semibold tracking-tight text-sm text-zinc-100">
            CutScript
          </span>
        </div>

        <span className="text-zinc-700">/</span>

        <h1 className="text-sm font-medium text-zinc-200 truncate max-w-[260px]">
          {project.name}
        </h1>

        <span className="hidden md:inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] bg-zinc-900 border border-zinc-800 text-zinc-400">
          <Sparkles className="w-3 h-3 text-violet-400" />
          {project.asr_engine}
        </span>
      </div>

      {/* Live Rough-Cut Savings Pill */}
      <div className="hidden lg:flex items-center gap-3 px-3.5 py-1.5 rounded-full bg-zinc-900/90 border border-zinc-800 text-xs">
        <div className="flex items-center gap-1.5 text-zinc-400">
          <Clock className="w-3.5 h-3.5 text-zinc-500" />
          <span>原片 {formatTime(stats.original_duration)}</span>
        </div>
        <span className="text-zinc-600">→</span>
        <span className="font-semibold text-emerald-400">
          精简后 {formatTime(stats.kept_duration)}
        </span>
        <span className="px-2 py-0.5 rounded-full bg-emerald-500/15 text-emerald-300 font-medium">
          省时 {stats.saved_percent.toFixed(1)}%
        </span>
      </div>

      {/* Right actions */}
      <div className="flex items-center gap-2">
        <div className="flex items-center rounded-lg border border-zinc-800 bg-zinc-900/60 p-0.5">
          <button
            onClick={onUndo}
            disabled={!canUndo}
            className="p-1.5 rounded-md text-zinc-400 hover:text-zinc-100 hover:bg-zinc-800 disabled:opacity-30 disabled:pointer-events-none transition cursor-pointer"
            title="撤销 (Ctrl+Z)"
          >
            <Undo2 className="w-3.5 h-3.5" />
          </button>
          <button
            onClick={onRedo}
            disabled={!canRedo}
            className="p-1.5 rounded-md text-zinc-400 hover:text-zinc-100 hover:bg-zinc-800 disabled:opacity-30 disabled:pointer-events-none transition cursor-pointer"
            title="重做 (Ctrl+Y)"
          >
            <Redo2 className="w-3.5 h-3.5" />
          </button>
        </div>

        <button
          onClick={onOpenExport}
          className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg bg-violet-600 hover:bg-violet-500 text-white text-xs font-medium shadow-lg shadow-violet-600/25 transition cursor-pointer"
        >
          <Download className="w-3.5 h-3.5" />
          导出成片 / 工程
        </button>
      </div>
    </header>
  );
}
