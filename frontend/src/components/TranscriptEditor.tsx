import { useMemo, useState } from "react";
import {
  CheckCircle2,
  Eye,
  EyeOff,
  RotateCcw,
  Scissors,
  Search,
} from "lucide-react";
import { formatTime, type TranscriptToken } from "../types/editor";

interface TranscriptEditorProps {
  tokens: TranscriptToken[];
  currentTime: number;
  onSeek: (time: number) => void;
  onToggleTokens: (ids: string[], deleted: boolean) => void;
}

interface SentenceGroup {
  sentenceId: number;
  start: number;
  tokens: TranscriptToken[];
  isRetakeSentence: boolean;
  allDeleted: boolean;
}

export function TranscriptEditor({
  tokens,
  currentTime,
  onSeek,
  onToggleTokens,
}: TranscriptEditorProps) {
  const [search, setSearch] = useState("");
  const [hideDeleted, setHideDeleted] = useState(false);

  const groups = useMemo<SentenceGroup[]>(() => {
    const map = new Map<number, TranscriptToken[]>();
    for (const tok of tokens) {
      const list = map.get(tok.sentence_id) ?? [];
      list.push(tok);
      map.set(tok.sentence_id, list);
    }

    return Array.from(map.entries())
      .sort((a, b) => a[0] - b[0])
      .map(([sentenceId, list]) => {
        const speech = list.filter((t) => t.kind !== "silence");
        const isRetakeSentence =
          speech.length > 0 && speech.every((t) => t.delete_reason === "retake");
        const allDeleted = list.length > 0 && list.every((t) => t.deleted);
        return {
          sentenceId,
          start: list[0]?.start ?? 0,
          tokens: list,
          isRetakeSentence,
          allDeleted,
        };
      });
  }, [tokens]);

  const query = search.trim().toLowerCase();

  return (
    <div className="flex-1 flex flex-col min-w-0 bg-zinc-950/60">
      {/* Toolbar */}
      <div className="px-5 py-3 border-b border-zinc-800/80 flex flex-wrap items-center justify-between gap-3 shrink-0">
        <div className="flex items-center gap-3 text-xs">
          <span className="font-semibold text-zinc-200">文稿剪辑区</span>
          <div className="hidden sm:flex items-center gap-2 text-[11px] text-zinc-400">
            <span className="inline-flex items-center gap-1">
              <span className="w-2 h-2 rounded-full bg-sky-400" /> 静音
            </span>
            <span className="inline-flex items-center gap-1">
              <span className="w-2 h-2 rounded-full bg-amber-400" /> 口癖
            </span>
            <span className="inline-flex items-center gap-1">
              <span className="w-2 h-2 rounded-full bg-rose-400" /> NG 重录
            </span>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <div className="relative">
            <Search className="w-3.5 h-3.5 text-zinc-500 absolute left-2.5 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="搜索文稿关键词..."
              className="pl-8 pr-3 py-1.5 rounded-lg bg-zinc-900 border border-zinc-800 text-xs text-zinc-200 placeholder:text-zinc-500 focus:outline-none focus:border-violet-500 w-44"
            />
          </div>

          <button
            onClick={() => setHideDeleted((v) => !v)}
            className={`inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg border text-xs transition cursor-pointer ${
              hideDeleted
                ? "bg-violet-500/15 border-violet-500/40 text-violet-300"
                : "bg-zinc-900 border-zinc-800 text-zinc-400 hover:text-zinc-200"
            }`}
            title="隐藏/显示已切除的废片文字"
          >
            {hideDeleted ? <Eye className="w-3.5 h-3.5" /> : <EyeOff className="w-3.5 h-3.5" />}
            {hideDeleted ? "显示废片" : "隐藏废片"}
          </button>
        </div>
      </div>

      {/* Helper tip */}
      <div className="px-5 py-2 bg-zinc-900/40 border-b border-zinc-800/50 text-[11px] text-zinc-500 flex items-center justify-between">
        <span>
          操作提示：<strong className="text-zinc-300">单击文字</strong> 跳转播放，
          <strong className="text-zinc-300">双击 / 右键</strong> 划掉或恢复该片段，或直接点击段落右侧整句操作。
        </span>
      </div>

      {/* Document Body */}
      <div className="flex-1 overflow-y-auto px-5 py-5 space-y-4">
        {groups.map((group) => {
          const visibleTokens = hideDeleted
            ? group.tokens.filter((t) => !t.deleted)
            : group.tokens;

          if (visibleTokens.length === 0) return null;

          if (query) {
            const matches = visibleTokens.some((t) =>
              t.text.toLowerCase().includes(query)
            );
            if (!matches) return null;
          }

          return (
            <div
              key={group.sentenceId}
              className={`group/row rounded-xl border p-4 transition ${
                group.isRetakeSentence
                  ? "bg-rose-950/15 border-rose-500/20"
                  : group.allDeleted
                  ? "bg-zinc-900/25 border-zinc-800/40"
                  : "bg-zinc-900/45 border-zinc-800/80 hover:border-zinc-700/80"
              }`}
            >
              <div className="flex items-center justify-between gap-2 mb-2">
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => onSeek(group.start)}
                    className="font-mono text-[11px] text-zinc-500 hover:text-violet-400 transition cursor-pointer"
                  >
                    {formatTime(group.start)}
                  </button>

                  {group.isRetakeSentence && (
                    <span className="px-2 py-0.5 rounded-full text-[10px] font-medium bg-rose-500/15 text-rose-300 border border-rose-500/25">
                      AI 识别 · 重录 NG 废片
                    </span>
                  )}
                </div>

                {/* Sentence-level quick action */}
                <button
                  onClick={() =>
                    onToggleTokens(
                      group.tokens.map((t) => t.id),
                      !group.allDeleted
                    )
                  }
                  className="inline-flex items-center gap-1 px-2 py-1 rounded-md text-[11px] text-zinc-400 hover:text-zinc-100 hover:bg-zinc-800 opacity-70 group-hover/row:opacity-100 transition cursor-pointer"
                >
                  {group.allDeleted ? (
                    <>
                      <RotateCcw className="w-3 h-3 text-emerald-400" />
                      恢复整句
                    </>
                  ) : (
                    <>
                      <Scissors className="w-3 h-3 text-rose-400" />
                      切除整句
                    </>
                  )}
                </button>
              </div>

              {/* Token Stream */}
              <div className="flex flex-wrap items-baseline gap-y-2 gap-x-1 leading-7 text-[15px]">
                {visibleTokens.map((tok) => {
                  const isActive =
                    currentTime >= tok.start && currentTime <= tok.end;
                  const isMatch = query && tok.text.toLowerCase().includes(query);

                  if (tok.kind === "silence") {
                    return (
                      <button
                        key={tok.id}
                        onClick={() => onToggleTokens([tok.id], !tok.deleted)}
                        onContextMenu={(e) => {
                          e.preventDefault();
                          onToggleTokens([tok.id], !tok.deleted);
                        }}
                        title="点击切换切除/保留此静音段"
                        className={`inline-flex items-center px-2 py-0.5 mx-0.5 rounded-md text-[11px] font-mono transition cursor-pointer ${
                          tok.deleted
                            ? "bg-sky-500/10 text-sky-400/70 line-through border border-sky-500/20 hover:bg-sky-500/20"
                            : "bg-zinc-800 text-zinc-300 border border-zinc-700 hover:border-sky-500/50"
                        } ${isActive ? "ring-2 ring-violet-400" : ""}`}
                      >
                        {tok.text}
                      </button>
                    );
                  }

                  let style = "text-zinc-100 hover:bg-zinc-800/90";
                  if (tok.deleted) {
                    if (tok.delete_reason === "filler") {
                      style =
                        "text-amber-300/75 bg-amber-500/10 line-through decoration-amber-400/80 border border-amber-500/20";
                    } else if (tok.delete_reason === "retake") {
                      style =
                        "text-rose-300/70 line-through decoration-rose-400/80 hover:bg-rose-500/10";
                    } else {
                      style =
                        "text-zinc-500 line-through decoration-zinc-400 hover:bg-zinc-800/60";
                    }
                  } else if (tok.kind === "filler") {
                    style =
                      "text-amber-200 bg-amber-500/15 border border-amber-500/30";
                  }

                  return (
                    <span
                      key={tok.id}
                      onClick={() => onSeek(tok.start)}
                      onDoubleClick={() => onToggleTokens([tok.id], !tok.deleted)}
                      onContextMenu={(e) => {
                        e.preventDefault();
                        onToggleTokens([tok.id], !tok.deleted);
                      }}
                      title={
                        tok.deleted
                          ? `已切除（${tok.delete_reason}）· 双击或右键恢复`
                          : "单击跳转 · 双击或右键切除"
                      }
                      className={`px-1 py-0.5 rounded transition select-none cursor-pointer ${style} ${
                        isActive
                          ? "bg-violet-500/30 text-white ring-1 ring-violet-400"
                          : ""
                      } ${isMatch ? "ring-1 ring-emerald-400 bg-emerald-500/20" : ""}`}
                    >
                      {tok.text}
                    </span>
                  );
                })}
              </div>
            </div>
          );
        })}

        {tokens.length === 0 && (
          <div className="h-full flex flex-col items-center justify-center text-zinc-500 py-20">
            <CheckCircle2 className="w-8 h-8 mb-2 text-zinc-700" />
            <p className="text-sm">当前素材没有可编辑的语音片段</p>
          </div>
        )}
      </div>
    </div>
  );
}
