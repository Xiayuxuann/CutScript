import { useState } from "react";
import {
  CheckCircle2,
  Clapperboard,
  Download,
  FileCode2,
  FileText,
  Film,
  Loader2,
  X,
} from "lucide-react";
import {
  formatTime,
  type ExportFormat,
  type ExportResponse,
  type ProjectData,
} from "../types/editor";
import { exportProjectFile } from "../api/client";

interface ExportModalProps {
  project: ProjectData;
  onClose: () => void;
}

const FORMAT_OPTIONS: Array<{
  id: ExportFormat;
  title: string;
  badge: string;
  desc: string;
  icon: typeof Film;
}> = [
  {
    id: "mp4",
    title: "成片视频 (MP4)",
    badge: "直接发布",
    desc: "FFmpeg 拼接保留片段，自动添加防爆音音频淡入淡出。",
    icon: Film,
  },
  {
    id: "fcpxml",
    title: "DaVinci / Final Cut Pro (FCPXML 1.10)",
    badge: "无损精剪推荐",
    desc: "保留原画质时间轴与所有剪辑点，导入达芬奇/FCP 直接二次精剪。",
    icon: Clapperboard,
  },
  {
    id: "edl",
    title: "Premiere Pro (CMX 3600 EDL)",
    badge: "通用 NLE",
    desc: "标准非编时间码剪辑表，支持 Premiere / Avid 等专业软件。",
    icon: FileCode2,
  },
  {
    id: "jianying",
    title: "剪映 / CapCut 草稿工程 (JSON)",
    badge: "国内剪辑",
    desc: "生成微秒级时间轴草稿蓝图，方便对接剪映工作流。",
    icon: Clapperboard,
  },
  {
    id: "srt",
    title: "重映射同步字幕 (SRT)",
    badge: "自动对齐",
    desc: "时间戳自动按删减后的新时间轴重新映射，直接挂载成片。",
    icon: FileText,
  },
];

export function ExportModal({ project, onClose }: ExportModalProps) {
  const [selected, setSelected] = useState<ExportFormat>("mp4");
  const [crossfadeMs, setCrossfadeMs] = useState(20);
  const [videoCrf, setVideoCrf] = useState(20);
  const [exporting, setExporting] = useState(false);
  const [result, setResult] = useState<ExportResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleExport = async () => {
    setExporting(true);
    setError(null);
    setResult(null);
    try {
      const res = await exportProjectFile(project.id, selected, crossfadeMs, videoCrf);
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "导出失败");
    } finally {
      setExporting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4">
      <div className="w-full max-w-xl rounded-2xl bg-zinc-950 border border-zinc-800 shadow-2xl overflow-hidden">
        {/* Header */}
        <div className="px-5 py-4 border-b border-zinc-800 flex items-center justify-between">
          <div>
            <h2 className="text-base font-semibold text-zinc-100">
              导出精剪成果
            </h2>
            <p className="text-xs text-zinc-500 mt-0.5">
              保留 {project.keep_segments.length} 个片段 · 输出时长{" "}
              <span className="text-emerald-400 font-medium">
                {formatTime(project.stats.kept_duration)}
              </span>
              （已为你节省 {formatTime(project.stats.saved_duration)}）
            </p>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg text-zinc-400 hover:text-zinc-100 hover:bg-zinc-800 cursor-pointer"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Body */}
        <div className="p-5 space-y-4 max-h-[75vh] overflow-y-auto">
          <div className="space-y-2">
            {FORMAT_OPTIONS.map((opt) => {
              const Icon = opt.icon;
              const active = selected === opt.id;
              return (
                <button
                  key={opt.id}
                  onClick={() => {
                    setSelected(opt.id);
                    setResult(null);
                  }}
                  className={`w-full text-left p-3.5 rounded-xl border transition flex items-start gap-3 cursor-pointer ${
                    active
                      ? "bg-violet-500/10 border-violet-500/60"
                      : "bg-zinc-900/50 border-zinc-800 hover:border-zinc-700"
                  }`}
                >
                  <div
                    className={`p-2 rounded-lg shrink-0 ${
                      active
                        ? "bg-violet-500/20 text-violet-300"
                        : "bg-zinc-800 text-zinc-400"
                    }`}
                  >
                    <Icon className="w-4 h-4" />
                  </div>
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center gap-2">
                      <span className="text-sm font-medium text-zinc-100">
                        {opt.title}
                      </span>
                      <span className="px-1.5 py-0.5 rounded text-[10px] bg-zinc-800 text-zinc-300">
                        {opt.badge}
                      </span>
                    </div>
                    <p className="text-xs text-zinc-400 mt-1">{opt.desc}</p>
                  </div>
                </button>
              );
            })}
          </div>

          {/* MP4 Advanced Settings */}
          {selected === "mp4" && (
            <div className="grid grid-cols-2 gap-4 p-3.5 rounded-xl bg-zinc-900/60 border border-zinc-800 text-xs">
              <div>
                <div className="flex justify-between text-zinc-400 mb-1">
                  <span>接缝音频淡化 (防爆音)</span>
                  <span className="text-zinc-200 font-mono">{crossfadeMs}ms</span>
                </div>
                <input
                  type="range"
                  min={0}
                  max={60}
                  step={5}
                  value={crossfadeMs}
                  onChange={(e) => setCrossfadeMs(Number(e.target.value))}
                  className="w-full accent-violet-500 cursor-pointer"
                />
              </div>

              <div>
                <div className="flex justify-between text-zinc-400 mb-1">
                  <span>画质 CRF（越小越清晰）</span>
                  <span className="text-zinc-200 font-mono">{videoCrf}</span>
                </div>
                <input
                  type="range"
                  min={16}
                  max={28}
                  step={1}
                  value={videoCrf}
                  onChange={(e) => setVideoCrf(Number(e.target.value))}
                  className="w-full accent-violet-500 cursor-pointer"
                />
              </div>
            </div>
          )}

          {error && (
            <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/30 text-xs text-rose-300">
              {error}
            </div>
          )}

          {result && (
            <div className="p-3.5 rounded-xl bg-emerald-500/10 border border-emerald-500/30 flex items-center justify-between gap-3">
              <div className="flex items-center gap-2 text-xs text-emerald-300 min-w-0">
                <CheckCircle2 className="w-4 h-4 shrink-0" />
                <span className="truncate font-medium">已生成：{result.filename}</span>
              </div>
              <a
                href={result.download_url}
                download={result.filename}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-medium shrink-0 transition"
              >
                <Download className="w-3.5 h-3.5" />
                下载文件
              </a>
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="px-5 py-3.5 border-t border-zinc-800 flex items-center justify-end gap-2">
          <button
            onClick={onClose}
            className="px-4 py-2 rounded-lg text-xs text-zinc-400 hover:text-zinc-100 hover:bg-zinc-800 cursor-pointer"
          >
            关闭
          </button>
          <button
            onClick={handleExport}
            disabled={exporting}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-violet-600 hover:bg-violet-500 text-white text-xs font-medium disabled:opacity-50 transition cursor-pointer"
          >
            {exporting ? (
              <>
                <Loader2 className="w-3.5 h-3.5 animate-spin" />
                正在生成...
              </>
            ) : (
              <>
                <Download className="w-3.5 h-3.5" />
                开始导出
              </>
            )}
          </button>
        </div>
      </div>
    </div>
  );
}
