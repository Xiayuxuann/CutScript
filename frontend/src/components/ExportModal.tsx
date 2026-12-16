import { useState } from "react";
import { Check, Download, Loader2, X } from "lucide-react";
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
  ext: string;
  title: string;
  desc: string;
}> = [
  {
    id: "mp4",
    ext: ".MP4",
    title: "渲染成片视频",
    desc: "FFmpeg 拼接保留片段，接缝自动加入防爆音淡入淡出。",
  },
  {
    id: "fcpxml",
    ext: ".FCPXML",
    title: "DaVinci Resolve / Final Cut Pro",
    desc: "无损时间轴工程（v1.10），保留原片画质与全部剪辑点。",
  },
  {
    id: "edl",
    ext: ".EDL",
    title: "Adobe Premiere Pro (CMX 3600)",
    desc: "标准非编时间码剪辑表，支持 Premiere / Avid。",
  },
  {
    id: "jianying",
    ext: ".JSON",
    title: "剪映 / CapCut 草稿蓝图",
    desc: "微秒级剪辑轨道数据，方便衔接国内剪映工作流。",
  },
  {
    id: "srt",
    ext: ".SRT",
    title: "同步重映射字幕",
    desc: "按删减后的精剪时间轴自动重排字幕时间戳。",
  },
];

export function ExportModal({ project, onClose }: ExportModalProps) {
  const [selected, setSelected] = useState<ExportFormat>("mp4");
  const [crossfadeMs, setCrossfadeMs] = useState(20);
  const [videoCrf, setVideoCrf] = useState(20);
  const [studioDenoise, setStudioDenoise] = useState(true);
  const [loudnessNormalize, setLoudnessNormalize] = useState(true);
  const [exporting, setExporting] = useState(false);
  const [result, setResult] = useState<ExportResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleExport = async () => {
    setExporting(true);
    setError(null);
    setResult(null);
    try {
      const res = await exportProjectFile(
        project.id,
        selected,
        crossfadeMs,
        videoCrf,
        studioDenoise,
        loudnessNormalize
      );
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "导出失败");
    } finally {
      setExporting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-[2px] flex items-center justify-center p-4">
      <div className="w-full max-w-lg rounded-xl bg-[#16171A] border border-white/[0.1] shadow-2xl overflow-hidden">
        {/* Header */}
        <div className="px-5 py-3.5 border-b border-white/[0.075] flex items-center justify-between">
          <div>
            <h2 className="text-sm font-semibold text-zinc-100">导出工程与成片</h2>
            <p className="text-[11px] font-mono tabular-nums text-zinc-500 mt-0.5">
              {project.keep_segments.length} CLIPS · OUT {formatTime(project.stats.kept_duration)} · SAVED {formatTime(project.stats.saved_duration)}
            </p>
          </div>
          <button
            onClick={onClose}
            className="h-7 w-7 rounded-md flex items-center justify-center text-zinc-400 hover:text-zinc-100 hover:bg-white/[0.06] cursor-pointer"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Body */}
        <div className="p-4 space-y-3 max-h-[75vh] overflow-y-auto">
          <div className="divide-y divide-white/[0.06] rounded-lg border border-white/[0.08] bg-[#111214] overflow-hidden">
            {FORMAT_OPTIONS.map((opt) => {
              const active = selected === opt.id;
              return (
                <button
                  key={opt.id}
                  onClick={() => {
                    setSelected(opt.id);
                    setResult(null);
                  }}
                  className={`w-full text-left px-3.5 py-3 flex items-center gap-3.5 transition cursor-pointer ${
                    active ? "bg-white/[0.055]" : "hover:bg-white/[0.025]"
                  }`}
                >
                  <span
                    className={`w-4 h-4 rounded-full border flex items-center justify-center shrink-0 ${
                      active
                        ? "border-[#E85D2A] bg-[#E85D2A]"
                        : "border-white/25 bg-transparent"
                    }`}
                  >
                    {active && <span className="w-1.5 h-1.5 rounded-full bg-white" />}
                  </span>

                  <div className="min-w-0 flex-1">
                    <div className="text-[13px] font-medium text-zinc-100">
                      {opt.title}
                    </div>
                    <p className="text-[11px] text-zinc-500 mt-0.5">{opt.desc}</p>
                  </div>

                  <span className="font-mono text-[10px] px-1.5 py-0.5 rounded bg-white/[0.05] border border-white/[0.07] text-zinc-400 shrink-0">
                    {opt.ext}
                  </span>
                </button>
              );
            })}
          </div>

          {selected === "mp4" && (
            <div className="space-y-3 p-3.5 rounded-lg bg-[#111214] border border-white/[0.07] text-[11px]">
              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-1.5">
                  <div className="flex justify-between text-zinc-400">
                    <span>接缝音频淡化</span>
                    <span className="font-mono tabular-nums text-zinc-200">{crossfadeMs}ms</span>
                  </div>
                  <input
                    type="range"
                    min={0}
                    max={60}
                    step={5}
                    value={crossfadeMs}
                    onChange={(e) => setCrossfadeMs(Number(e.target.value))}
                    className="studio-slider"
                  />
                </div>

                <div className="space-y-1.5">
                  <div className="flex justify-between text-zinc-400">
                    <span>编码质量 (CRF)</span>
                    <span className="font-mono tabular-nums text-zinc-200">{videoCrf}</span>
                  </div>
                  <input
                    type="range"
                    min={16}
                    max={28}
                    step={1}
                    value={videoCrf}
                    onChange={(e) => setVideoCrf(Number(e.target.value))}
                    className="studio-slider"
                  />
                </div>
              </div>

              <div className="border-t border-white/[0.06] pt-2.5 grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                <button
                  type="button"
                  onClick={() => setStudioDenoise((v) => !v)}
                  className={`flex items-center justify-between px-2.5 py-2 rounded-md border text-left transition cursor-pointer ${
                    studioDenoise
                      ? "bg-[#191B20] border-[#E85D2A]/45 text-zinc-100"
                      : "bg-[#16171A] border-white/[0.07] text-zinc-400"
                  }`}
                >
                  <div>
                    <div className="font-medium text-[11px]">录音棚人声降噪</div>
                    <div className="text-[10px] text-zinc-500">去底噪 + 人声压缩</div>
                  </div>
                  <span
                    className={`w-2 h-2 rounded-full ${
                      studioDenoise ? "bg-[#E85D2A]" : "bg-zinc-600"
                    }`}
                  />
                </button>

                <button
                  type="button"
                  onClick={() => setLoudnessNormalize((v) => !v)}
                  className={`flex items-center justify-between px-2.5 py-2 rounded-md border text-left transition cursor-pointer ${
                    loudnessNormalize
                      ? "bg-[#191B20] border-emerald-500/40 text-zinc-100"
                      : "bg-[#16171A] border-white/[0.07] text-zinc-400"
                  }`}
                >
                  <div>
                    <div className="font-medium text-[11px]">响度标准化 (-14 LUFS)</div>
                    <div className="text-[10px] text-zinc-500">B站 / YouTube 广播标准</div>
                  </div>
                  <span
                    className={`w-2 h-2 rounded-full ${
                      loudnessNormalize ? "bg-emerald-400" : "bg-zinc-600"
                    }`}
                  />
                </button>
              </div>
            </div>
          )}

          {error && (
            <div className="px-3.5 py-2.5 rounded-lg bg-red-500/10 border border-red-500/25 text-xs text-red-300">
              {error}
            </div>
          )}

          {result && (
            <div className="px-3.5 py-2.5 rounded-lg bg-emerald-500/10 border border-emerald-500/25 flex items-center justify-between gap-3">
              <div className="flex items-center gap-2 text-xs text-emerald-300 min-w-0">
                <Check className="w-4 h-4 shrink-0" />
                <span className="truncate font-mono">{result.filename}</span>
              </div>
              <a
                href={result.download_url}
                download={result.filename}
                className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded bg-emerald-500 hover:bg-emerald-400 text-[#0B0C0E] text-xs font-semibold shrink-0 transition"
              >
                <Download className="w-3 h-3" />
                下载
              </a>
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="px-4 py-3 border-t border-white/[0.075] flex items-center justify-end gap-2 bg-[#141518]">
          <button
            onClick={onClose}
            className="h-8 px-3.5 rounded-md text-xs text-zinc-400 hover:text-zinc-100 hover:bg-white/[0.06] cursor-pointer"
          >
            取消
          </button>
          <button
            onClick={handleExport}
            disabled={exporting}
            className="h-8 inline-flex items-center gap-1.5 px-4 rounded-md bg-[#F4F4F5] hover:bg-white text-[#111214] text-xs font-semibold disabled:opacity-50 transition cursor-pointer"
          >
            {exporting ? (
              <>
                <Loader2 className="w-3.5 h-3.5 animate-spin" />
                处理中...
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
