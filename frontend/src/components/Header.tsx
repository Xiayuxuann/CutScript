import {
  ChevronLeft,
  Download,
  Redo2,
  Scissors,
  Undo2,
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
    <header className="h-12 border-b border-white/[0.075] bg-[#16171A] px-3.5 flex items-center justify-between gap-4 shrink-0 select-none">
      {/* Left: Navigation & Project Identity */}
      <div className="flex items-center gap-2.5 min-w-0">
        <button
          onClick={onBack}
          className="h-7 w-7 rounded-md flex items-center justify-center text-zinc-400 hover:text-zinc-100 hover:bg-white/[0.06] transition cursor-pointer"
          title="返回项目列表"
        >
          <ChevronLeft className="w-4 h-4" />
        </button>

        <div className="flex items-center gap-2">
          <div className="w-6 h-6 rounded-[5px] bg-[#E85D2A] flex items-center justify-center">
            <Scissors className="w-3.5 h-3.5 text-white stroke-[2.2]" />
          </div>
          <span className="font-semibold tracking-tight text-[13px] text-zinc-200">
            CutScript
          </span>
        </div>

        <span className="text-zinc-700 text-xs">/</span>

        <h1 className="text-[13px] font-medium text-zinc-100 truncate max-w-[260px]">
          {project.name}
        </h1>

        <span className="hidden xl:inline-flex items-center px-1.5 py-0.5 rounded text-[10px] font-mono tracking-tight bg-white/[0.04] border border-white/[0.07] text-zinc-400">
          {project.asr_engine}
        </span>
      </div>

      {/* Center: Precision NLE Timecode Delta */}
      <div className="hidden md:flex items-center gap-3 px-3 py-1 rounded-md bg-[#111214] border border-white/[0.07] text-[11px] font-mono tabular-nums">
        <span className="text-zinc-500">
          RAW <span className="text-zinc-300">{formatTime(stats.original_duration)}</span>
        </span>
        <span className="text-zinc-700">→</span>
        <span className="text-zinc-500">
          CUT <span className="text-zinc-100 font-semibold">{formatTime(stats.kept_duration)}</span>
        </span>
        <span className="h-3 w-px bg-white/[0.08]" />
        <span className="text-emerald-400 font-medium">
          -{stats.saved_percent.toFixed(1)}%
        </span>
      </div>

      {/* Right: History & Export */}
      <div className="flex items-center gap-2">
        <div className="flex items-center rounded-md border border-white/[0.08] bg-[#111214] p-0.5">
          <button
            onClick={onUndo}
            disabled={!canUndo}
            className="h-6 w-7 rounded flex items-center justify-center text-zinc-400 hover:text-zinc-100 hover:bg-white/[0.06] disabled:opacity-25 disabled:pointer-events-none transition cursor-pointer"
            title="撤销 (Ctrl+Z)"
          >
            <Undo2 className="w-3.5 h-3.5" />
          </button>
          <div className="w-px h-3.5 bg-white/[0.07]" />
          <button
            onClick={onRedo}
            disabled={!canRedo}
            className="h-6 w-7 rounded flex items-center justify-center text-zinc-400 hover:text-zinc-100 hover:bg-white/[0.06] disabled:opacity-25 disabled:pointer-events-none transition cursor-pointer"
            title="重做 (Ctrl+Y)"
          >
            <Redo2 className="w-3.5 h-3.5" />
          </button>
        </div>

        <button
          onClick={onOpenExport}
          className="h-7 inline-flex items-center gap-1.5 px-3 rounded-md bg-[#F4F4F5] hover:bg-white text-[#111214] text-xs font-semibold transition cursor-pointer"
        >
          <Download className="w-3.5 h-3.5 stroke-[2.2]" />
          导出
        </button>
      </div>
    </header>
  );
}
