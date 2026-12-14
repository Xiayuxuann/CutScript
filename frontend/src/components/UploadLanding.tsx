import { useRef, useState } from "react";
import {
  FileVideo,
  Film,
  Loader2,
  PlayCircle,
  Scissors,
  Sparkles,
  Trash2,
  UploadCloud,
  Wand2,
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
    <div className="min-h-screen bg-zinc-950 text-zinc-100 flex flex-col">
      {/* Subtle radial glow */}
      <div className="fixed inset-0 pointer-events-none bg-[radial-gradient(ellipse_at_top,_rgba(124,58,237,0.14),_transparent_55%)]" />

      <div className="relative max-w-5xl w-full mx-auto px-6 py-12 flex-1 flex flex-col">
        {/* Hero */}
        <div className="flex flex-col items-center text-center mb-10">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-violet-500/10 border border-violet-500/25 text-violet-300 text-xs font-medium mb-4">
            <Sparkles className="w-3.5 h-3.5" />
            100% 本地离线 · 开源免费 · 像改 Word 一样剪口播
          </div>

          <div className="flex items-center gap-3 mb-3">
            <div className="w-11 h-11 rounded-2xl bg-gradient-to-br from-violet-500 to-indigo-600 flex items-center justify-center shadow-xl shadow-violet-600/30">
              <Scissors className="w-6 h-6 text-white" />
            </div>
            <h1 className="text-4xl font-bold tracking-tight bg-gradient-to-r from-white to-zinc-400 bg-clip-text text-transparent">
              CutScript
            </h1>
          </div>

          <p className="text-zinc-400 max-w-2xl text-sm md:text-base leading-relaxed">
            拖入你的口播、录屏或播客素材，AI 自动切除
            <span className="text-zinc-200 font-medium"> 长静音、嗯啊口癖、说错重录的 NG 片段</span>
            ，一键导出无损 MP4、对齐字幕，或直出{" "}
            <span className="text-violet-300">DaVinci / Premiere / 剪映</span> 时间轴工程。
          </p>
        </div>

        {/* Upload Dropzone */}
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
          className={`relative rounded-2xl border-2 border-dashed p-10 transition-all text-center ${
            dragging
              ? "border-violet-400 bg-violet-500/10 scale-[1.01]"
              : "border-zinc-800 bg-zinc-900/40 hover:border-zinc-700"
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
            <div className="py-6 flex flex-col items-center gap-3">
              <Loader2 className="w-10 h-10 text-violet-400 animate-spin" />
              <p className="text-sm font-medium text-zinc-200">{loadingMessage}</p>
              <p className="text-xs text-zinc-500">
                首次使用 Whisper 模型时会自动下载权重到本地缓存，之后全程秒开离线运行
              </p>
            </div>
          ) : (
            <>
              <div className="w-14 h-14 mx-auto mb-4 rounded-2xl bg-zinc-800/80 border border-zinc-700/60 flex items-center justify-center">
                <UploadCloud className="w-7 h-7 text-violet-400" />
              </div>

              <h2 className="text-lg font-semibold text-zinc-100 mb-1">
                拖拽视频或音频到这里开始智能粗剪
              </h2>
              <p className="text-xs text-zinc-500 mb-6">
                支持 MP4 · MOV · MKV · WEBM · WAV · MP3（全程本地处理，不上传任何服务器）
              </p>

              {/* ASR Options */}
              <div className="flex flex-wrap items-center justify-center gap-3 mb-6 text-xs">
                <label className="flex items-center gap-2 bg-zinc-900 border border-zinc-800 rounded-lg px-3 py-1.5 text-zinc-300">
                  <span className="text-zinc-500">语言</span>
                  <select
                    value={language}
                    onChange={(e) => setLanguage(e.target.value)}
                    className="bg-transparent text-zinc-100 focus:outline-none cursor-pointer"
                  >
                    <option value="auto" className="bg-zinc-900">自动检测</option>
                    <option value="zh" className="bg-zinc-900">中文 (zh)</option>
                    <option value="en" className="bg-zinc-900">English (en)</option>
                    <option value="ja" className="bg-zinc-900">日本語 (ja)</option>
                  </select>
                </label>

                <label className="flex items-center gap-2 bg-zinc-900 border border-zinc-800 rounded-lg px-3 py-1.5 text-zinc-300">
                  <span className="text-zinc-500">Whisper 模型</span>
                  <select
                    value={modelSize}
                    onChange={(e) => setModelSize(e.target.value)}
                    className="bg-transparent text-zinc-100 focus:outline-none cursor-pointer"
                  >
                    <option value="tiny" className="bg-zinc-900">tiny（极速）</option>
                    <option value="base" className="bg-zinc-900">base（轻快）</option>
                    <option value="small" className="bg-zinc-900">small（推荐平衡）</option>
                    <option value="medium" className="bg-zinc-900">medium（高精度）</option>
                    <option value="large-v3" className="bg-zinc-900">large-v3（旗舰）</option>
                  </select>
                </label>
              </div>

              <div className="flex flex-wrap items-center justify-center gap-3">
                <button
                  onClick={() => inputRef.current?.click()}
                  className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-violet-600 hover:bg-violet-500 text-white text-sm font-medium shadow-lg shadow-violet-600/25 transition cursor-pointer"
                >
                  <FileVideo className="w-4 h-4" />
                  选择本地素材文件
                </button>

                <button
                  onClick={onCreateDemo}
                  className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-zinc-800/90 hover:bg-zinc-700 border border-zinc-700 text-zinc-100 text-sm font-medium transition cursor-pointer"
                >
                  <Wand2 className="w-4 h-4 text-amber-400" />
                  体验内置口播 Demo（3 秒上手）
                </button>
              </div>
            </>
          )}

          {error && (
            <div className="mt-5 px-4 py-2.5 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs">
              {error}
            </div>
          )}
        </div>

        {/* Feature Highlights */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mt-8">
          <div className="rounded-xl bg-zinc-900/50 border border-zinc-800/80 p-4">
            <div className="text-xs font-semibold text-violet-300 mb-1">01 · 三合一废片清除</div>
            <p className="text-xs text-zinc-400 leading-relaxed">
              同时识别长静音、中英文口癖词，以及口播时最头疼的“说错重录 NG 片段”，一键保留最佳一遍。
            </p>
          </div>
          <div className="rounded-xl bg-zinc-900/50 border border-zinc-800/80 p-4">
            <div className="text-xs font-semibold text-emerald-300 mb-1">02 · 零渲染实时跳切预览</div>
            <p className="text-xs text-zinc-400 leading-relaxed">
              像编辑文档一样点击或划掉文字，播放器自动瞬移跳过删减段落，秒听剪完后的节奏。
            </p>
          </div>
          <div className="rounded-xl bg-zinc-900/50 border border-zinc-800/80 p-4">
            <div className="text-xs font-semibold text-amber-300 mb-1">03 · 无损导出专业工程</div>
            <p className="text-xs text-zinc-400 leading-relaxed">
              支持带防爆音淡化的 MP4 + 精准对齐 SRT，或一键导出 DaVinci FCPXML、Premiere EDL 与剪映草稿。
            </p>
          </div>
        </div>

        {/* Recent Projects */}
        {projects.length > 0 && (
          <div className="mt-10">
            <div className="flex items-center justify-between mb-3">
              <h3 className="text-sm font-semibold text-zinc-300 flex items-center gap-2">
                <Film className="w-4 h-4 text-zinc-500" />
                最近项目 ({projects.length})
              </h3>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {projects.map((p) => (
                <div
                  key={p.id}
                  onClick={() => onOpenProject(p.id)}
                  className="group rounded-xl bg-zinc-900/60 hover:bg-zinc-900 border border-zinc-800 hover:border-violet-500/40 p-4 flex items-center justify-between gap-3 transition cursor-pointer"
                >
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <PlayCircle className="w-4 h-4 text-violet-400 shrink-0" />
                      <span className="text-sm font-medium text-zinc-100 truncate">
                        {p.name}
                      </span>
                    </div>
                    <div className="text-xs text-zinc-500 mt-1.5 flex items-center gap-2">
                      <span>
                        {formatTime(p.original_duration)} → {formatTime(p.kept_duration)}
                      </span>
                      <span className="px-1.5 py-0.5 rounded bg-emerald-500/10 text-emerald-400">
                        -{p.saved_percent.toFixed(1)}%
                      </span>
                    </div>
                  </div>
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      onDeleteProject(p.id);
                    }}
                    className="p-2 rounded-lg text-zinc-500 hover:text-rose-400 hover:bg-rose-500/10 opacity-0 group-hover:opacity-100 transition cursor-pointer"
                    title="删除项目"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
