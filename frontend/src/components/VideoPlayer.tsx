import { useEffect, useRef, useState } from "react";
import {
  FastForward,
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
  type TranscriptToken,
} from "../types/editor";

interface VideoPlayerProps {
  mediaUrl: string;
  duration: number;
  keepSegments: KeepSegment[];
  tokens: TranscriptToken[];
  currentTime: number;
  seekTarget: { time: number; seq: number } | null;
  onTimeUpdate: (time: number) => void;
}

export function VideoPlayer({
  mediaUrl,
  duration,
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

  // External seek requests (from clicking a transcript word or waveform)
  useEffect(() => {
    if (seekTarget && videoRef.current) {
      videoRef.current.currentTime = seekTarget.time;
      onTimeUpdate(seekTarget.time);
    }
  }, [seekTarget, onTimeUpdate]);

  // Apply playback speed & mute
  useEffect(() => {
    if (videoRef.current) {
      videoRef.current.playbackRate = speed;
      videoRef.current.muted = muted;
    }
  }, [speed, muted]);

  // Real-time Virtual EDL Skip-Cut playback engine!
  const handleTimeUpdate = () => {
    const vid = videoRef.current;
    if (!vid) return;
    const t = vid.currentTime;

    if (skipCuts && !vid.paused && keepSegments.length > 0) {
      const inKeep = keepSegments.some((seg) => t >= seg.start - 0.03 && t <= seg.end + 0.02);
      if (!inKeep) {
        const nextSeg = keepSegments.find((seg) => seg.start > t);
        if (nextSeg) {
          vid.currentTime = nextSeg.start;
          onTimeUpdate(nextSeg.start);
          return;
        } else {
          vid.pause();
          setPlaying(false);
          const lastEnd = keepSegments[keepSegments.length - 1].end;
          vid.currentTime = lastEnd;
          onTimeUpdate(lastEnd);
          return;
        }
      }
    }

    onTimeUpdate(t);
  };

  const togglePlay = () => {
    const vid = videoRef.current;
    if (!vid) return;
    if (vid.paused) {
      // If starting from a cut region in skipCuts mode, jump to next keep segment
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
  };

  const jumpRelative = (delta: number) => {
    const vid = videoRef.current;
    if (!vid) return;
    const next = Math.max(0, Math.min(duration, vid.currentTime + delta));
    vid.currentTime = next;
    onTimeUpdate(next);
  };

  // Live active subtitle text at current playhead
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

  const isInDeletedRegion =
    keepSegments.length > 0 &&
    !keepSegments.some((seg) => currentTime >= seg.start && currentTime <= seg.end);

  return (
    <div className="w-[340px] md:w-[400px] lg:w-[440px] xl:w-[500px] border-l border-zinc-800/80 bg-zinc-950 flex flex-col shrink-0">
      <div className="px-4 py-3 border-b border-zinc-800/80 flex items-center justify-between text-xs">
        <span className="font-semibold text-zinc-200">实时跳切预览</span>

        <button
          onClick={() => setSkipCuts((v) => !v)}
          className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[11px] font-medium border transition cursor-pointer ${
            skipCuts
              ? "bg-emerald-500/15 border-emerald-500/35 text-emerald-300"
              : "bg-zinc-900 border-zinc-700 text-zinc-400"
          }`}
          title="开启后播放自动跳过所有被删除的静音/口癖/NG片段"
        >
          <FastForward className="w-3 h-3" />
          自动跳过废片：{skipCuts ? "开" : "关"}
        </button>
      </div>

      {/* Video Stage */}
      <div className="p-4 flex-1 flex flex-col justify-center">
        <div className="relative rounded-xl overflow-hidden bg-black border border-zinc-800 aspect-video shadow-2xl">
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

          {/* Status overlay badge */}
          {isInDeletedRegion && (
            <div className="absolute top-3 left-3 px-2.5 py-1 rounded-md bg-rose-600/90 text-white text-[11px] font-medium backdrop-blur">
              已标删片段（导出时移除）
            </div>
          )}

          {/* Live burnt-in preview caption */}
          {activeSubtitle && (
            <div className="absolute bottom-3 inset-x-4 flex justify-center pointer-events-none">
              <div className="px-3 py-1.5 rounded-lg bg-black/75 backdrop-blur text-white text-xs md:text-sm font-medium text-center shadow-lg max-w-full">
                {activeSubtitle}
              </div>
            </div>
          )}
        </div>

        {/* Transport Controls */}
        <div className="mt-4 flex items-center justify-between gap-2 px-1">
          <div className="font-mono text-xs text-zinc-400">
            <span className="text-zinc-100">{formatTime(currentTime)}</span>
            <span className="mx-1 text-zinc-600">/</span>
            <span>{formatTime(duration)}</span>
          </div>

          <div className="flex items-center gap-1.5">
            <button
              onClick={() => jumpRelative(-3)}
              className="p-2 rounded-lg text-zinc-400 hover:text-zinc-100 hover:bg-zinc-800 transition cursor-pointer"
              title="后退 3 秒"
            >
              <SkipBack className="w-4 h-4" />
            </button>

            <button
              onClick={togglePlay}
              className="w-10 h-10 rounded-full bg-violet-600 hover:bg-violet-500 text-white flex items-center justify-center shadow-lg shadow-violet-600/30 transition cursor-pointer"
              title="播放 / 暂停"
            >
              {playing ? (
                <Pause className="w-4 h-4" />
              ) : (
                <Play className="w-4 h-4 ml-0.5" />
              )}
            </button>

            <button
              onClick={() => jumpRelative(3)}
              className="p-2 rounded-lg text-zinc-400 hover:text-zinc-100 hover:bg-zinc-800 transition cursor-pointer"
              title="前进 3 秒"
            >
              <SkipForward className="w-4 h-4" />
            </button>
          </div>

          <div className="flex items-center gap-1.5">
            <button
              onClick={() => {
                const speeds = [1, 1.25, 1.5, 2];
                const idx = speeds.indexOf(speed);
                setSpeed(speeds[(idx + 1) % speeds.length]);
              }}
              className="px-2 py-1 rounded-md bg-zinc-900 border border-zinc-800 text-[11px] font-mono text-zinc-300 hover:text-white cursor-pointer"
              title="切换倍速"
            >
              {speed}x
            </button>

            <button
              onClick={() => setMuted((m) => !m)}
              className="p-1.5 rounded-lg text-zinc-400 hover:text-zinc-100 hover:bg-zinc-800 transition cursor-pointer"
            >
              {muted ? (
                <VolumeX className="w-4 h-4 text-rose-400" />
              ) : (
                <Volume2 className="w-4 h-4" />
              )}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
