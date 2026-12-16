import { useEffect, useRef, useState } from "react";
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
  const [hoverTime, setHoverTime] = useState<number | null>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas || duration <= 0) return;

    const dpr = window.devicePixelRatio || 1;
    const rect = canvas.getBoundingClientRect();
    if (rect.width <= 0 || rect.height <= 0) return;

    canvas.width = Math.max(1, Math.floor(rect.width * dpr));
    canvas.height = Math.max(1, Math.floor(rect.height * dpr));

    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.scale(dpr, dpr);

    const w = rect.width;
    const h = rect.height;
    const rulerH = 20;
    const trackY = rulerH;
    const trackH = h - rulerH;

    ctx.clearRect(0, 0, w, h);

    // 1. Timecode Ruler Band
    ctx.fillStyle = "#141518";
    ctx.fillRect(0, 0, w, rulerH);
    ctx.fillStyle = "rgba(255, 255, 255, 0.07)";
    ctx.fillRect(0, rulerH - 1, w, 1);

    // Compute clean major/minor tick interval based on duration
    const majorStep = duration <= 35 ? 5 : duration <= 120 ? 15 : 30;
    const minorStep = majorStep / 5;

    ctx.font = '10px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace';
    ctx.textBaseline = "top";

    for (let t = 0; t <= duration + 0.001; t += minorStep) {
      const x = Math.round((t / duration) * w) + 0.5;
      const isMajor = Math.abs(t % majorStep) < 0.01 || Math.abs((t % majorStep) - majorStep) < 0.01;
      ctx.strokeStyle = isMajor ? "rgba(255,255,255,0.25)" : "rgba(255,255,255,0.09)";
      ctx.beginPath();
      ctx.moveTo(x, isMajor ? rulerH - 8 : rulerH - 4);
      ctx.lineTo(x, rulerH);
      ctx.stroke();

      if (isMajor && x < w - 34) {
        const mins = Math.floor(t / 60);
        const secs = Math.floor(t % 60);
        const label = `${String(mins).padStart(2, "0")}:${String(secs).padStart(2, "0")}`;
        ctx.fillStyle = "rgba(161, 161, 170, 0.78)";
        ctx.fillText(label, x + 4, 3);
      }
    }

    // 2. Track Background (Cut regions look cleanly recessed)
    ctx.fillStyle = "#0F1012";
    ctx.fillRect(0, trackY, w, trackH);

    // 3. Kept Clip Blocks (Speech clips = emerald rail, Speedup clips = amber rail + badge)
    for (const seg of keepSegments) {
      const x0 = (seg.start / duration) * w;
      const x1 = (seg.end / duration) * w;
      const segW = Math.max(1.5, x1 - x0);
      const isSpeedup = seg.kind === "speedup" && seg.speed > 1.05;

      // Subtle elevated slate clip body
      ctx.fillStyle = isSpeedup ? "rgba(251, 191, 36, 0.11)" : "#1C1F25";
      ctx.fillRect(x0, trackY + 3, segW, trackH - 6);

      // Crisp clip boundary hairlines
      ctx.fillStyle = isSpeedup ? "rgba(251, 191, 36, 0.35)" : "rgba(255, 255, 255, 0.14)";
      ctx.fillRect(x0, trackY + 3, 1, trackH - 6);
      ctx.fillRect(x0 + segW - 1, trackY + 3, 1, trackH - 6);

      // Top clip rail
      ctx.fillStyle = isSpeedup ? "#FBBF24" : "#34D399";
      ctx.fillRect(x0, trackY + 3, segW, 2);

      // Speedup micro-label when segment is wide enough
      if (isSpeedup && segW >= 24) {
        ctx.fillStyle = "#FCD34D";
        ctx.font = 'bold 9px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace';
        ctx.fillText(`${Math.round(seg.speed)}x`, x0 + 4, trackY + 8);
      }
    }

    // 4. Center Zero-Line & Waveform Bars
    const midY = trackY + trackH / 2;
    ctx.fillStyle = "rgba(255, 255, 255, 0.05)";
    ctx.fillRect(0, midY, w, 1);

    const bars = waveform.length > 0 ? waveform : new Array(120).fill(0.15);
    const barW = w / bars.length;

    for (let i = 0; i < bars.length; i++) {
      const t = ((i + 0.5) / bars.length) * duration;
      const kept = keepSegments.some((seg) => t >= seg.start && t <= seg.end);
      const amp = Math.max(0.05, bars[i]);
      const barH = amp * (trackH * 0.68);
      ctx.fillStyle = kept ? "rgba(228, 228, 231, 0.82)" : "rgba(113, 113, 122, 0.22)";
      ctx.fillRect(i * barW + 0.5, midY - barH / 2, Math.max(1, barW - 1.2), barH);
    }

    // 5. Hover Scrub Guide
    if (hoverTime !== null) {
      const hx = Math.max(0, Math.min(w, (hoverTime / duration) * w));
      ctx.fillStyle = "rgba(255, 255, 255, 0.25)";
      ctx.fillRect(hx, 0, 1, h);
    }

    // 6. Signature NLE Signal-Orange Playhead Needle + Ruler Cap
    const playX = Math.max(0, Math.min(w, (currentTime / duration) * w));
    ctx.fillStyle = "#E85D2A";
    ctx.fillRect(playX - 0.75, 0, 1.5, h);

    // Downward playhead cap inside ruler
    ctx.beginPath();
    ctx.moveTo(playX - 5, 0);
    ctx.lineTo(playX + 5, 0);
    ctx.lineTo(playX + 5, 6);
    ctx.lineTo(playX, 12);
    ctx.lineTo(playX - 5, 6);
    ctx.closePath();
    ctx.fill();
  }, [waveform, duration, keepSegments, currentTime, hoverTime]);

  const timeFromEvent = (e: React.MouseEvent<HTMLCanvasElement>) => {
    const rect = e.currentTarget.getBoundingClientRect();
    const ratio = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width));
    return ratio * duration;
  };

  const speedupCount = keepSegments.filter((s) => s.kind === "speedup").length;
  const speechCount = keepSegments.length - speedupCount;

  return (
    <div className="h-28 overflow-hidden border-t border-white/[0.075] bg-[#16171A] flex flex-col shrink-0 select-none">
      {/* Slim Timeline Track Header */}
      <div className="h-6 px-3.5 border-b border-white/[0.06] flex items-center justify-between text-[10px] font-mono text-zinc-500 shrink-0">
        <div className="flex items-center gap-3">
          <span className="text-zinc-300 font-semibold tracking-wider uppercase">
            TIMELINE · A1
          </span>
          <span className="inline-flex items-center gap-1">
            <span className="w-2 h-0.5 bg-emerald-400" />
            {speechCount} CLIPS
          </span>
          {speedupCount > 0 && (
            <span className="inline-flex items-center gap-1 text-amber-300">
              <span className="w-2 h-0.5 bg-amber-400" />
              {speedupCount} FAST-FWD
            </span>
          )}
        </div>

        <div className="tabular-nums text-zinc-400">
          {hoverTime !== null ? `SCRUB ${formatTime(hoverTime)}` : formatTime(currentTime)}
        </div>
      </div>

      {/* Full-bleed Magnetic Canvas */}
      <div className="relative w-full flex-1 min-h-0 overflow-hidden">
        <canvas
          ref={canvasRef}
          onClick={(e) => onSeek(timeFromEvent(e))}
          onMouseMove={(e) => setHoverTime(timeFromEvent(e))}
          onMouseLeave={() => setHoverTime(null)}
          className="absolute inset-0 w-full h-full block cursor-crosshair"
        />
      </div>
    </div>
  );
}
