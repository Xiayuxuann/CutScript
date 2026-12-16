import { useCallback, useEffect, useRef, useState } from "react";
import {
  Pause,
  Play,
  SkipBack,
  SkipForward,
  Volume2,
  VolumeX,
} from "lucide-react";
import {
  formatTime,
  type KeepSegment,
  type MediaInfo,
  type TranscriptToken,
} from "../types/editor";

interface VideoPlayerProps {
  mediaUrl: string;
  mediaInfo: MediaInfo;
  keepSegments: KeepSegment[];
  tokens: TranscriptToken[];
  currentTime: number;
  seekTarget: { time: number; seq: number } | null;
  onTimeUpdate: (time: number) => void;
}

export function VideoPlayer({
  mediaUrl,
  mediaInfo,
  keepSegments,
  tokens,
  currentTime,
  seekTarget,
  onTimeUpdate,
}: VideoPlayerProps) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const [playing, setPlaying] = useState(false);
  const [skipCuts, setSkipCuts] = useState(true);
  const [muted, setMuted] = useState(false);
  const [speed, setSpeed] = useState(1);

  const [activeSpeedup, setActiveSpeedup] = useState<number | null>(null);

  const duration = mediaInfo.duration;

  useEffect(() => {
    if (seekTarget && videoRef.current) {
      videoRef.current.currentTime = seekTarget.time;
      onTimeUpdate(seekTarget.time);
    }
  }, [seekTarget, onTimeUpdate]);

  useEffect(() => {
    if (videoRef.current) {
      videoRef.current.playbackRate = speed;
      videoRef.current.muted = muted;
    }
  }, [speed, muted]);

  const togglePlay = useCallback(() => {
    const vid = videoRef.current;
    if (!vid) return;
    if (vid.paused) {
      if (skipCuts && keepSegments.length > 0) {
        const t = vid.currentTime;
        const inKeep = keepSegments.some((seg) => t >= seg.start && t <= seg.end);
        if (!inKeep) {
          const nextSeg = keepSegments.find((seg) => seg.start > t) ?? keepSegments[0];
          vid.currentTime = nextSeg.start;
        }
      }
      vid.play().catch(() => {});
      setPlaying(true);
    } else {
      vid.pause();
      setPlaying(false);
    }
  }, [keepSegments, skipCuts]);

  // Global Spacebar play/pause when not typing in an input
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      const tag = (e.target as HTMLElement | null)?.tagName;
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
      if (e.code === "Space") {
        e.preventDefault();
        togglePlay();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [togglePlay]);

  const handleTimeUpdate = () => {
    const vid = videoRef.current;
    if (!vid) return;
    const t = vid.currentTime;

    if (skipCuts && !vid.paused && keepSegments.length > 0) {
      const currentSeg = keepSegments.find(
        (seg) => t >= seg.start - 0.03 && t <= seg.end + 0.02
      );
      if (!currentSeg) {
        const nextSeg = keepSegments.find((seg) => seg.start > t);
        if (nextSeg) {
          vid.currentTime = nextSeg.start;
          onTimeUpdate(nextSeg.start);
          return;
        } else {
          vid.pause();
          setPlaying(false);
          setActiveSpeedup(null);
          vid.playbackRate = speed;
          vid.muted = muted;
          const lastEnd = keepSegments[keepSegments.length - 1].end;
          vid.currentTime = lastEnd;
          onTimeUpdate(lastEnd);
          return;
        }
      } else if (currentSeg.kind === "speedup" && currentSeg.speed > 1.05) {
        // Real-time fast-forward during silent screen-recording waits
        const targetRate = Math.min(8, currentSeg.speed);
        if (vid.playbackRate !== targetRate) vid.playbackRate = targetRate;
        if (!vid.muted) vid.muted = true;
        if (activeSpeedup !== targetRate) setActiveSpeedup(targetRate);
      } else {
        if (vid.playbackRate !== speed) vid.playbackRate = speed;
        if (vid.muted !== muted) vid.muted = muted;
        if (activeSpeedup !== null) setActiveSpeedup(null);
      }
    } else if (activeSpeedup !== null) {
      vid.playbackRate = speed;
      vid.muted = muted;
      setActiveSpeedup(null);
    }

    onTimeUpdate(t);
  };

  const jumpRelative = (delta: number) => {
    const vid = videoRef.current;
    if (!vid) return;
    const next = Math.max(0, Math.min(duration, vid.currentTime + delta));
    vid.currentTime = next;
    onTimeUpdate(next);
  };

  const activeSubtitle = (() => {
    const active = tokens.find(
      (tok) =>
        tok.kind !== "silence" &&
        !tok.deleted &&
        currentTime >= tok.start - 0.05 &&
        currentTime <= tok.end + 0.15
    );
    if (!active) return "";
    return tokens
      .filter(
        (tok) =>
          tok.sentence_id === active.sentence_id &&
          tok.kind !== "silence" &&
          !tok.deleted
      )
      .map((t) => t.text)
      .join("");
  })();

  const currentSegment = keepSegments.find(
    (seg) => currentTime >= seg.start && currentTime <= seg.end
  );
  const isInDeletedRegion = keepSegments.length > 0 && !currentSegment;
  const isSpeedupRegion = currentSegment?.kind === "speedup" && currentSegment.speed > 1.05;

  return (
    <div className="w-[340px] md:w-[400px] lg:w-[440px] xl:w-[500px] border-l border-white/[0.075] bg-[#16171A] flex flex-col shrink-0 select-none">
      {/* Monitor Toolbar */}
      <div className="h-10 px-4 border-b border-white/[0.075] flex items-center justify-between text-[11px]">
        <div className="flex items-center gap-2 text-zinc-400">
          <span className="font-semibold text-zinc-200">监看窗口</span>
          <span className="font-mono text-zinc-500">
            {mediaInfo.width}×{mediaInfo.height} · {Math.round(mediaInfo.fps)}fps
          </span>
        </div>

        <button
          onClick={() => setSkipCuts((v) => !v)}
          className={`inline-flex items-center gap-1.5 px-2 py-0.5 rounded text-[11px] font-medium border transition cursor-pointer ${
            skipCuts
              ? "bg-[#E85D2A]/12 border-[#E85D2A]/40 text-[#F3845B]"
              : "bg-[#111214] border-white/[0.08] text-zinc-400 hover:text-zinc-200"
          }`}
          title="开启后播放自动跳过所有被删减的静音/口癖/NG片段"
        >
          <span
            className={`w-1.5 h-1.5 rounded-full ${
              skipCuts ? "bg-[#E85D2A]" : "bg-zinc-600"
            }`}
          />
          跳切预览
        </button>
      </div>

      {/* Reference Monitor Stage */}
      <div className="flex-1 bg-[#0B0C0E] p-4 flex flex-col justify-center">
        <div className="relative rounded-lg overflow-hidden bg-black border border-white/[0.08] aspect-video">
          <video
            ref={videoRef}
            src={mediaUrl}
            onTimeUpdate={handleTimeUpdate}
            onPlay={() => setPlaying(true)}
            onPause={() => setPlaying(false)}
            onEnded={() => setPlaying(false)}
            onClick={togglePlay}
            className="w-full h-full object-contain cursor-pointer"
          />

          {isInDeletedRegion && (
            <div className="absolute top-2.5 left-2.5 px-2 py-0.5 rounded bg-[#E85D2A] text-white text-[10px] font-mono font-semibold tracking-wide">
              SKIPPED CUT
            </div>
          )}

          {(activeSpeedup !== null || isSpeedupRegion) && (
            <div className="absolute top-2.5 right-2.5 px-2 py-0.5 rounded bg-amber-400 text-[#111214] text-[10px] font-mono font-bold tracking-wide">
              FAST-FORWARD {(activeSpeedup ?? currentSegment?.speed ?? 4).toFixed(0)}x
            </div>
          )}

          {activeSubtitle && (
            <div className="absolute bottom-3 inset-x-4 flex justify-center pointer-events-none">
              <div className="px-3 py-1 rounded bg-black/78 text-[#F5F5F4] text-xs md:text-[13px] leading-snug font-medium text-center max-w-full">
                {activeSubtitle}
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Tactile NLE Transport Deck */}
      <div className="px-4 py-3 border-t border-white/[0.075] bg-[#16171A] flex items-center justify-between gap-2">
        <div className="font-mono tabular-nums text-xs">
          <span className="text-zinc-100 font-medium">{formatTime(currentTime)}</span>
          <span className="mx-1.5 text-zinc-600">/</span>
          <span className="text-zinc-500">{formatTime(duration)}</span>
        </div>

        <div className="flex items-center gap-1">
          <button
            onClick={() => jumpRelative(-3)}
            className="h-8 w-8 rounded-md flex items-center justify-center text-zinc-400 hover:text-zinc-100 hover:bg-white/[0.06] transition cursor-pointer"
            title="后退 3 秒"
          >
            <SkipBack className="w-4 h-4" />
          </button>

          <button
            onClick={togglePlay}
            className="h-8 w-10 rounded-md bg-[#F4F4F5] hover:bg-white text-[#111214] flex items-center justify-center transition cursor-pointer"
            title="播放 / 暂停 (Space)"
          >
            {playing ? (
              <Pause className="w-4 h-4 fill-current" />
            ) : (
              <Play className="w-4 h-4 fill-current ml-0.5" />
            )}
          </button>

          <button
            onClick={() => jumpRelative(3)}
            className="h-8 w-8 rounded-md flex items-center justify-center text-zinc-400 hover:text-zinc-100 hover:bg-white/[0.06] transition cursor-pointer"
            title="前进 3 秒"
          >
            <SkipForward className="w-4 h-4" />
          </button>
        </div>

        <div className="flex items-center gap-1">
          <button
            onClick={() => {
              const speeds = [1, 1.25, 1.5, 2];
              const idx = speeds.indexOf(speed);
              setSpeed(speeds[(idx + 1) % speeds.length]);
            }}
            className="h-7 px-2 rounded bg-[#111214] border border-white/[0.08] text-[11px] font-mono tabular-nums text-zinc-300 hover:text-white cursor-pointer"
            title="倍速切换"
          >
            {speed.toFixed(speed % 1 === 0 ? 1 : 2)}x
          </button>

          <button
            onClick={() => setMuted((m) => !m)}
            className="h-7 w-7 rounded flex items-center justify-center text-zinc-400 hover:text-zinc-100 hover:bg-white/[0.06] transition cursor-pointer"
            title={muted ? "取消静音" : "静音"}
          >
            {muted ? (
              <VolumeX className="w-3.5 h-3.5 text-[#E85D2A]" />
            ) : (
              <Volume2 className="w-3.5 h-3.5" />
            )}
          </button>
        </div>
      </div>
    </div>
  );
}
