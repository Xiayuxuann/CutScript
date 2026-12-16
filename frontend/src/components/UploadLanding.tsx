import { useRef, useState } from "react";
import {
  ArrowUpRight,
  Clock,
  FileVideo,
  FolderOpen,
  Loader2,
  Play,
  Scissors,
  Trash2,
  Upload,
} from "lucide-react";
import { formatTime, type ProjectSummary } from "../types/editor";

interface UploadLandingProps {
  projects: ProjectSummary[];
  loading: boolean;
  loadingMessage: string;
  error: string | null;
  onUpload: (file: File, language: string, modelSize: string) => void;
  onCreateDemo: () => void;
  onOpenProject: (id: string) => void;
  onDeleteProject: (id: string) => void;
}

export function UploadLanding({
  projects,
  loading,
  loadingMessage,
  error,
  onUpload,
  onCreateDemo,
  onOpenProject,
  onDeleteProject,
}: UploadLandingProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);
  const [language, setLanguage] = useState("auto");
  const [modelSize, setModelSize] = useState("small");

  const handleFile = (file?: File) => {
    if (!file || loading) return;
    onUpload(file, language, modelSize);
  };

  return (
    <div className="min-h-screen bg-[#111214] text-[#ECECEE] flex flex-col">
      {/* Desktop App Titlebar */}
      <header className="h-12 border-b border-white/[0.075] bg-[#16171A] px-5 flex items-center justify-between shrink-0 select-none">
        <div className="flex items-center gap-2.5">
          <div className="w-6 h-6 rounded-[5px] bg-[#E85D2A] flex items-center justify-center">
            <Scissors className="w-3.5 h-3.5 text-white stroke-[2.2]" />
          </div>
          <span className="font-semibold tracking-tight text-sm text-zinc-100">
            CutScript
          </span>
          <span className="text-[11px] font-mono text-zinc-500 ml-1">
            v0.2.0 · Local Studio
          </span>
        </div>

        <div className="flex items-center gap-4 text-[11px] text-zinc-500 font-mono">
          <span>Whisper ASR</span>
          <span>·</span>
          <span>FFmpeg</span>
          <span>·</span>
          <span>FCPXML / EDL / CapCut</span>
        </div>
      </header>

      {/* Main Workspace Launcher */}
      <main className="flex-1 max-w-6xl w-full mx-auto px-6 py-10 grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
        {/* Left: Import & New Session */}
        <section className="lg:col-span-7 flex flex-col gap-5">
          <div>
            <h1 className="text-xl font-semibold tracking-tight text-zinc-100">
              新建粗剪工程
            </h1>
            <p className="text-xs text-zinc-400 mt-1">
              本地转录生成逐字稿，自动清理静音、口癖与重录 NG 片段，无损衔接专业剪辑软件。
            </p>
          </div>

          {/* Drop Area */}
          <div
            onDragOver={(e) => {
              e.preventDefault();
              setDragging(true);
            }}
            onDragLeave={() => setDragging(false)}
            onDrop={(e) => {
              e.preventDefault();
              setDragging(false);
              handleFile(e.dataTransfer.files?.[0]);
            }}
            className={`rounded-xl border border-dashed p-8 transition ${
              dragging
                ? "border-[#E85D2A] bg-[#E85D2A]/[0.06]"
                : "border-white/[0.14] bg-[#16171A] hover:border-white/[0.24]"
            }`}
          >
            <input
              ref={inputRef}
              type="file"
              accept="video/*,audio/*"
              className="hidden"
              onChange={(e) => handleFile(e.target.files?.[0])}
            />

            {loading ? (
              <div className="py-10 flex flex-col items-center gap-3 text-center">
                <Loader2 className="w-7 h-7 text-[#E85D2A] animate-spin" />
                <p className="text-sm font-medium text-zinc-200">{loadingMessage}</p>
                <p className="text-xs text-zinc-500">
                  全部计算均在本地完成，原始素材不会离开你的电脑
                </p>
              </div>
            ) : (
              <div className="flex flex-col items-center text-center py-4">
                <div className="w-11 h-11 rounded-lg bg-[#1C1E22] border border-white/[0.08] flex items-center justify-center mb-4">
                  <Upload className="w-5 h-5 text-zinc-300" />
                </div>

                <p className="text-sm font-medium text-zinc-100">
                  拖放视频或音频素材至此处
                </p>
                <p className="text-xs text-zinc-500 mt-1 font-mono">
                  MP4 · MOV · MKV · WEBM · WAV · MP3
                </p>

                <div className="flex flex-wrap items-center justify-center gap-2.5 mt-6">
                  <button
                    onClick={() => inputRef.current?.click()}
                    className="h-9 inline-flex items-center gap-2 px-4 rounded-lg bg-[#F4F4F5] hover:bg-white text-[#111214] text-xs font-semibold transition cursor-pointer"
                  >
                    <FolderOpen className="w-3.5 h-3.5" />
                    选择本地文件
                  </button>

                  <button
                    onClick={onCreateDemo}
                    className="h-9 inline-flex items-center gap-2 px-4 rounded-lg bg-[#1C1E22] hover:bg-[#24272D] border border-white/[0.1] text-zinc-200 text-xs font-medium transition cursor-pointer"
                  >
                    <Play className="w-3.5 h-3.5 text-[#E85D2A]" />
                    载入内置口播 Demo
                  </button>
                </div>
              </div>
            )}

            {error && (
              <div className="mt-5 px-3.5 py-2.5 rounded-lg bg-red-500/10 border border-red-500/25 text-red-300 text-xs">
                {error}
              </div>
            )}
          </div>

          {/* Compact Engine Configuration Bar */}
          <div className="rounded-xl bg-[#16171A] border border-white/[0.075] p-4 grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
            <label className="flex flex-col gap-1.5">
              <span className="text-[11px] font-medium text-zinc-400">识别语言</span>
              <select
                value={language}
                onChange={(e) => setLanguage(e.target.value)}
                className="h-8 rounded-md bg-[#111214] border border-white/[0.09] px-2.5 text-zinc-200 focus:outline-none focus:border-white/30 cursor-pointer"
              >
                <option value="auto">自动检测 (Auto)</option>
                <option value="zh">中文 (Chinese)</option>
                <option value="en">English</option>
                <option value="ja">日本語 (Japanese)</option>
              </select>
            </label>

            <label className="flex flex-col gap-1.5">
              <span className="text-[11px] font-medium text-zinc-400">本地 Whisper 模型</span>
              <select
                value={modelSize}
                onChange={(e) => setModelSize(e.target.value)}
                className="h-8 rounded-md bg-[#111214] border border-white/[0.09] px-2.5 text-zinc-200 focus:outline-none focus:border-white/30 cursor-pointer"
              >
                <option value="tiny">tiny — 极速预览</option>
                <option value="base">base — 轻量均衡</option>
                <option value="small">small — 推荐默认</option>
                <option value="medium">medium — 高精度中文</option>
                <option value="large-v3">large-v3 — 最高精度</option>
              </select>
            </label>
          </div>
        </section>

        {/* Right: Recent Workspace Projects */}
        <section className="lg:col-span-5 flex flex-col gap-4">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-zinc-200">
              最近工程
            </h2>
            <span className="text-[11px] font-mono text-zinc-500">
              {projects.length} 个本地项目
            </span>
          </div>

          <div className="rounded-xl bg-[#16171A] border border-white/[0.075] overflow-hidden divide-y divide-white/[0.06]">
            {projects.length === 0 ? (
              <div className="px-5 py-14 text-center">
                <FileVideo className="w-6 h-6 text-zinc-600 mx-auto mb-2.5" />
                <p className="text-xs text-zinc-400">暂无历史工程</p>
                <p className="text-[11px] text-zinc-600 mt-1">
                  导入素材或点击左侧「载入内置口播 Demo」立即体验
                </p>
              </div>
            ) : (
              projects.map((p) => (
                <div
                  key={p.id}
                  onClick={() => onOpenProject(p.id)}
                  className="group px-4 py-3.5 hover:bg-white/[0.03] flex items-center justify-between gap-3 transition cursor-pointer"
                >
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center gap-2">
                      <span className="text-[13px] font-medium text-zinc-100 truncate">
                        {p.name}
                      </span>
                      <ArrowUpRight className="w-3.5 h-3.5 text-zinc-600 group-hover:text-zinc-300 shrink-0 transition" />
                    </div>
                    <div className="mt-1.5 flex items-center gap-2.5 text-[11px] font-mono tabular-nums text-zinc-500">
                      <span className="inline-flex items-center gap-1">
                        <Clock className="w-3 h-3" />
                        {formatTime(p.original_duration)} → {formatTime(p.kept_duration)}
                      </span>
                      <span className="text-emerald-400/90">
                        -{p.saved_percent.toFixed(1)}%
                      </span>
                    </div>
                  </div>

                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      onDeleteProject(p.id);
                    }}
                    className="h-7 w-7 rounded-md flex items-center justify-center text-zinc-600 hover:text-red-400 hover:bg-red-500/10 opacity-0 group-hover:opacity-100 transition cursor-pointer"
                    title="删除工程"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              ))
            )}
          </div>
        </section>
      </main>
    </div>
  );
}
