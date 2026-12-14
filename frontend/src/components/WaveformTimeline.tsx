import { useEffect, useRef } from "react";
import { formatTime, type KeepSegment } from "../types/editor";

interface WaveformTimelineProps {
  waveform: number[];
  duration: number;
  keepSegments: KeepSegment[];
  currentTime: number;
  onSeek: (time: number) => void;
}

export function WaveformTimeline({
  waveform,
  duration,
  keepSegments,
  currentTime,
  onSeek,
}: WaveformTimelineProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas || duration <= 0) return;

    const dpr = window.devicePixelRatio || 1;
    const rect = canvas.getBoundingClientRect();
    canvas.width = Math.max(1, Math.floor(rect.width * dpr));
    canvas.height = Math.max(1, Math.floor(rect.height * dpr));

    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.scale(dpr, dpr);

    const w = rect.width;
    const h = rect.height;
    ctx.clearRect(0, 0, w, h);

    // Background cut tint
    ctx.fillStyle = "rgba(244, 63, 94, 0.08)";
    ctx.fillRect(0, 0, w, h);

    // Kept segment highlights
    ctx.fillStyle = "rgba(16, 185, 129, 0.14)";
    for (const seg of keepSegments) {
      const x0 = (seg.start / duration) * w;
      const x1 = (seg.end / duration) * w;
      ctx.fillRect(x0, 0, Math.max(1, x1 - x0), h);
      // Top emerald cap
      ctx.fillStyle = "rgba(16, 185, 129, 0.7)";
      ctx.fillRect(x0, 0, Math.max(1, x1 - x0), 3);
      ctx.fillStyle = "rgba(16, 185, 129, 0.14)";
    }

    // Waveform bars
    const bars = waveform.length > 0 ? waveform : new Array(120).fill(0.15);
    const barW = w / bars.length;
    const midY = h / 2;

    for (let i = 0; i < bars.length; i++) {
      const t = ((i + 0.5) / bars.length) * duration;
      const kept = keepSegments.some((seg) => t >= seg.start && t <= seg.end);
      const amp = Math.max(0.06, bars[i]);
      const barH = amp * (h * 0.72);
      ctx.fillStyle = kept ? "rgba(167, 139, 250, 0.85)" : "rgba(113, 113, 122, 0.32)";
      ctx.fillRect(i * barW + 0.5, midY - barH / 2, Math.max(1, barW - 1.2), barH);
    }

    // Playhead line
    const playX = Math.max(0, Math.min(w, (currentTime / duration) * w));
    ctx.fillStyle = "#ffffff";
    ctx.fillRect(playX - 1, 0, 2, h);
  }, [waveform, duration, keepSegments, currentTime]);

  const handleClick = (e: React.MouseEvent<HTMLCanvasElement>) => {
    const rect = e.currentTarget.getBoundingClientRect();
    const ratio = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width));
    onSeek(ratio * duration);
  };

  return (
    <div className="h-24 overflow-hidden border-t border-zinc-800/80 bg-zinc-950 px-4 py-2.5 flex flex-col shrink-0">
      <div className="flex items-center justify-between text-[11px] text-zinc-500 mb-1.5 shrink-0">
        <div className="flex items-center gap-3">
          <span className="font-medium text-zinc-300">波形时间轴</span>
          <span className="inline-flex items-center gap-1">
            <span className="w-2 h-2 rounded-sm bg-emerald-500/70" />
            保留片段 ({keepSegments.length})
          </span>
          <span className="inline-flex items-center gap-1">
            <span className="w-2 h-2 rounded-sm bg-rose-500/40" />
            切除区间
          </span>
        </div>
        <span className="font-mono">{formatTime(currentTime)}</span>
      </div>

      <div className="relative w-full flex-1 min-h-0 overflow-hidden rounded-lg border border-zinc-800/90">
        <canvas
          ref={canvasRef}
          onClick={handleClick}
          className="absolute inset-0 w-full h-full block cursor-pointer"
        />
      </div>
    </div>
  );
}
