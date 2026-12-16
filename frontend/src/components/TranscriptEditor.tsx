import { useMemo, useState } from "react";
import { RotateCcw, Scissors, Search } from "lucide-react";
import {
  formatTime,
  type SpeakerProfile,
  type TranscriptToken,
} from "../types/editor";

interface TranscriptEditorProps {
  tokens: TranscriptToken[];
  speakers: SpeakerProfile[];
  currentTime: number;
  onSeek: (time: number) => void;
  onToggleTokens: (ids: string[], deleted: boolean) => void;
}

interface SentenceGroup {
  sentenceId: number;
  start: number;
  speakerId: string | null;
  tokens: TranscriptToken[];
  isRetakeSentence: boolean;
  allDeleted: boolean;
}

export function TranscriptEditor({
  tokens,
  speakers,
  currentTime,
  onSeek,
  onToggleTokens,
}: TranscriptEditorProps) {
  const [search, setSearch] = useState("");
  const [hideDeleted, setHideDeleted] = useState(false);

  const speakerMap = useMemo(() => {
    const m = new Map<string, SpeakerProfile>();
    for (const s of speakers) m.set(s.id, s);
    return m;
  }, [speakers]);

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
        const speakerId = speech.find((t) => t.speaker)?.speaker ?? null;
        return {
          sentenceId,
          start: list[0]?.start ?? 0,
          speakerId,
          tokens: list,
          isRetakeSentence,
          allDeleted,
        };
      });
  }, [tokens]);

  const query = search.trim().toLowerCase();

  return (
    <div className="flex-1 flex flex-col min-w-0 bg-[#131417]">
      {/* Clean Document Sub-toolbar */}
      <div className="h-10 px-5 border-b border-white/[0.075] bg-[#16171A] flex items-center justify-between gap-3 shrink-0 select-none">
        {/* Segmented Filter */}
        <div className="flex items-center gap-3">
          <div className="inline-flex items-center rounded-md bg-[#111214] border border-white/[0.07] p-0.5 text-[11px]">
            <button
              onClick={() => setHideDeleted(false)}
              className={`px-2.5 py-0.5 rounded transition cursor-pointer ${
                !hideDeleted
                  ? "bg-[#23262C] text-zinc-100 font-medium"
                  : "text-zinc-500 hover:text-zinc-300"
              }`}
            >
              全部文稿
            </button>
            <button
              onClick={() => setHideDeleted(true)}
              className={`px-2.5 py-0.5 rounded transition cursor-pointer ${
                hideDeleted
                  ? "bg-[#23262C] text-zinc-100 font-medium"
                  : "text-zinc-500 hover:text-zinc-300"
              }`}
            >
              仅看保留
            </button>
          </div>

          <div className="hidden xl:flex items-center gap-3 text-[11px] text-zinc-500">
            <span className="inline-flex items-center gap-1.5">
              <span className="w-1.5 h-1.5 rounded-full bg-zinc-400" />
              静音
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="w-1.5 h-1.5 rounded-full bg-amber-400" />
              口癖
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="w-1.5 h-1.5 rounded-full bg-[#E85D2A]" />
              NG 重录
            </span>
          </div>
        </div>

        {/* Inline Search */}
        <div className="relative">
          <Search className="w-3.5 h-3.5 text-zinc-500 absolute left-2.5 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="查找文稿..."
            className="h-7 pl-7 pr-2.5 rounded-md bg-[#111214] border border-white/[0.08] text-xs text-zinc-200 placeholder:text-zinc-600 focus:outline-none focus:border-white/25 w-40 transition focus:w-52"
          />
        </div>
      </div>

      {/* Flowing Editorial Script Canvas (No boxy cards!) */}
      <div className="flex-1 overflow-y-auto px-6 py-6">
        <div className="max-w-[680px] mx-auto divide-y divide-white/[0.05]">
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
                className="group/row py-4 first:pt-1 flex items-start gap-4"
              >
                {/* Left Timecode Gutter */}
                <div className="w-14 pt-1 shrink-0 text-right select-none">
                  <button
                    onClick={() => onSeek(group.start)}
                    className="font-mono tabular-nums text-[11px] text-zinc-500 hover:text-zinc-200 transition cursor-pointer"
                    title="跳转到此句开头"
                  >
                    {formatTime(group.start)}
                  </button>
                </div>

                {/* Script Paragraph Content */}
                <div
                  className={`flex-1 min-w-0 ${
                    group.isRetakeSentence
                      ? "border-l-2 border-[#E85D2A]/60 pl-3.5"
                      : ""
                  }`}
                >
                  {(group.speakerId || group.isRetakeSentence) && (
                    <div className="mb-1 flex items-center gap-2.5 select-none">
                      {group.speakerId && (
                        <span className="inline-flex items-center gap-1.5 text-[11px] font-medium text-zinc-300">
                          <span
                            className="w-1.5 h-1.5 rounded-full"
                            style={{
                              backgroundColor:
                                speakerMap.get(group.speakerId)?.color ?? "#E85D2A",
                            }}
                          />
                          {speakerMap.get(group.speakerId)?.label ?? group.speakerId}
                        </span>
                      )}
                      {group.isRetakeSentence && (
                        <>
                          <span className="text-[10px] font-mono font-semibold uppercase tracking-wider text-[#E85D2A]">
                            NG RETAKE
                          </span>
                          <span className="text-[11px] text-zinc-500">
                            检测到后续重录，已自动划除
                          </span>
                        </>
                      )}
                    </div>
                  )}

                  <div className="flex flex-wrap items-baseline gap-y-1.5 leading-[1.95] text-[15.5px] tracking-[0.01em]">
                    {visibleTokens.map((tok) => {
                      const isActive =
                        currentTime >= tok.start && currentTime <= tok.end;
                      const isMatch = query && tok.text.toLowerCase().includes(query);

                      if (tok.kind === "silence") {
                        const durMatch = tok.text.match(/(\d+(?:\.\d+)?s)/);
                        const shortLabel = durMatch ? durMatch[1] : tok.text;
                        return (
                          <button
                            key={tok.id}
                            onClick={() => onToggleTokens([tok.id], !tok.deleted)}
                            onContextMenu={(e) => {
                              e.preventDefault();
                              onToggleTokens([tok.id], !tok.deleted);
                            }}
                            title="点击切换切除 / 保留此静音停顿"
                            className={`inline-flex items-center px-1.5 py-0 mx-1 rounded text-[10px] font-mono tabular-nums transition cursor-pointer select-none ${
                              tok.deleted
                                ? "bg-white/[0.03] text-zinc-500 line-through hover:text-zinc-300 hover:bg-white/[0.06]"
                                : "bg-white/[0.07] text-zinc-300 hover:bg-white/[0.12]"
                            } ${isActive ? "ring-1 ring-[#E85D2A] text-white" : ""}`}
                          >
                            ··· {shortLabel}
                          </button>
                        );
                      }

                      let style = "text-[#EAEAE8] hover:bg-white/[0.06]";
                      if (tok.deleted) {
                        if (tok.delete_reason === "filler") {
                          style =
                            "text-amber-300/60 line-through decoration-amber-400/75 hover:bg-amber-500/10";
                        } else if (tok.delete_reason === "retake") {
                          style =
                            "text-zinc-500 line-through decoration-[#E85D2A]/65 hover:text-zinc-300";
                        } else {
                          style =
                            "text-zinc-500 line-through decoration-zinc-500 hover:text-zinc-300";
                        }
                      } else if (tok.kind === "filler") {
                        style =
                          "text-amber-200 underline decoration-amber-400/60 underline-offset-4 hover:bg-amber-500/10";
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
                              ? `已划除（${tok.delete_reason}）· 双击或右键恢复`
                              : "单击跳转 · 双击或右键划除"
                          }
                          className={`px-0.5 rounded-[3px] transition select-none cursor-pointer ${style} ${
                            isActive
                              ? "bg-[#E85D2A]/20 text-white border-b-2 border-[#E85D2A] rounded-b-none"
                              : ""
                          } ${isMatch ? "bg-emerald-500/20 text-emerald-200" : ""}`}
                        >
                          {tok.text}
                        </span>
                      );
                    })}
                  </div>
                </div>

                {/* Quiet Hover Action */}
                <div className="w-14 pt-1 shrink-0 flex justify-end select-none">
                  <button
                    onClick={() =>
                      onToggleTokens(
                        group.tokens.map((t) => t.id),
                        !group.allDeleted
                      )
                    }
                    className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[11px] text-zinc-500 hover:text-zinc-100 hover:bg-white/[0.06] opacity-0 group-hover/row:opacity-100 transition cursor-pointer"
                    title={group.allDeleted ? "恢复整句" : "切除整句"}
                  >
                    {group.allDeleted ? (
                      <>
                        <RotateCcw className="w-3 h-3" />
                        恢复
                      </>
                    ) : (
                      <>
                        <Scissors className="w-3 h-3" />
                        切除
                      </>
                    )}
                  </button>
                </div>
              </div>
            );
          })}

          {tokens.length === 0 && (
            <div className="py-24 text-center text-zinc-500 text-xs">
              当前素材没有可编辑的语音文稿
            </div>
          )}
        </div>
      </div>

      {/* Subtle Keyboard Legend Footer */}
      <div className="h-7 px-5 border-t border-white/[0.06] bg-[#141518] flex items-center justify-between text-[10px] text-zinc-500 select-none shrink-0">
        <div className="flex items-center gap-4">
          <span>
            <kbd className="font-mono text-zinc-400">单击</kbd> 跳转播放
          </span>
          <span>
            <kbd className="font-mono text-zinc-400">双击 / 右键</kbd> 划除或恢复词段
          </span>
          <span>
            <kbd className="font-mono text-zinc-400">Space</kbd> 播放/暂停
          </span>
        </div>
        <span className="font-mono">Ctrl+Z 撤销</span>
      </div>
    </div>
  );
}
