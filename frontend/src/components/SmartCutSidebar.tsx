import { useState } from "react";
import {
  Bot,
  Loader2,
  MessageSquareOff,
  RefreshCw,
  Repeat2,
  SlidersHorizontal,
  VolumeX,
} from "lucide-react";
import type { CutSettings, ProjectStats } from "../types/editor";

interface SmartCutSidebarProps {
  settings: CutSettings;
  stats: ProjectStats;
  analyzing: boolean;
  onApplySettings: (next: CutSettings) => void;
}

export function SmartCutSidebar({
  settings,
  stats,
  analyzing,
  onApplySettings,
}: SmartCutSidebarProps) {
  const [draft, setDraft] = useState<CutSettings>(settings);
  const [fillerInput, setFillerInput] = useState(settings.custom_fillers.join("、"));

  const update = <K extends keyof CutSettings>(key: K, val: CutSettings[K]) => {
    setDraft((prev) => ({ ...prev, [key]: val }));
  };

  const handleApply = () => {
    const custom = fillerInput
      .split(/[,，、\s]+/)
      .map((s) => s.trim())
      .filter(Boolean);
    onApplySettings({ ...draft, custom_fillers: custom });
  };

  return (
    <aside className="w-72 border-r border-zinc-800/80 bg-zinc-950 flex flex-col shrink-0 overflow-y-auto">
      <div className="p-4 border-b border-zinc-800/80">
        <div className="flex items-center gap-2 text-xs font-semibold text-zinc-200 uppercase tracking-wider mb-3">
          <SlidersHorizontal className="w-3.5 h-3.5 text-violet-400" />
          一键智能粗剪规则
        </div>

        {/* Summary Badges */}
        <div className="grid grid-cols-3 gap-2 text-center">
          <div className="rounded-lg bg-zinc-900 border border-zinc-800 p-2">
            <div className="text-base font-bold text-sky-400">{stats.silence_cuts}</div>
            <div className="text-[10px] text-zinc-500">静音切除</div>
          </div>
          <div className="rounded-lg bg-zinc-900 border border-zinc-800 p-2">
            <div className="text-base font-bold text-amber-400">{stats.filler_cuts}</div>
            <div className="text-[10px] text-zinc-500">口癖清理</div>
          </div>
          <div className="rounded-lg bg-zinc-900 border border-zinc-800 p-2">
            <div className="text-base font-bold text-rose-400">{stats.retake_cuts}</div>
            <div className="text-[10px] text-zinc-500">NG 重录</div>
          </div>
        </div>
      </div>

      <div className="p-4 space-y-5 flex-1 text-xs">
        {/* Silence Cut */}
        <section className="space-y-3">
          <label className="flex items-center justify-between cursor-pointer">
            <span className="flex items-center gap-2 font-medium text-zinc-200">
              <VolumeX className="w-4 h-4 text-sky-400" />
              切除长静音停顿
            </span>
            <input
              type="checkbox"
              checked={draft.remove_silence}
              onChange={(e) => update("remove_silence", e.target.checked)}
              className="accent-violet-500 w-4 h-4 cursor-pointer"
            />
          </label>

          {draft.remove_silence && (
            <div className="pl-1 space-y-3 text-zinc-400">
              <div>
                <div className="flex justify-between mb-1">
                  <span>最短静音阈值</span>
                  <span className="text-zinc-200 font-mono">
                    {draft.silence_threshold_sec.toFixed(2)}s
                  </span>
                </div>
                <input
                  type="range"
                  min={0.25}
                  max={2.0}
                  step={0.05}
                  value={draft.silence_threshold_sec}
                  onChange={(e) => update("silence_threshold_sec", Number(e.target.value))}
                  className="w-full accent-violet-500 cursor-pointer"
                />
              </div>

              <div>
                <div className="flex justify-between mb-1">
                  <span>气口留白 (Padding)</span>
                  <span className="text-zinc-200 font-mono">
                    {Math.round(draft.padding_sec * 1000)}ms
                  </span>
                </div>
                <input
                  type="range"
                  min={0}
                  max={0.35}
                  step={0.02}
                  value={draft.padding_sec}
                  onChange={(e) => update("padding_sec", Number(e.target.value))}
                  className="w-full accent-violet-500 cursor-pointer"
                />
              </div>
            </div>
          )}
        </section>

        <div className="border-t border-zinc-800/70" />

        {/* Filler Words */}
        <section className="space-y-2.5">
          <label className="flex items-center justify-between cursor-pointer">
            <span className="flex items-center gap-2 font-medium text-zinc-200">
              <MessageSquareOff className="w-4 h-4 text-amber-400" />
              清理口癖 / 语气词
            </span>
            <input
              type="checkbox"
              checked={draft.remove_fillers}
              onChange={(e) => update("remove_fillers", e.target.checked)}
              className="accent-violet-500 w-4 h-4 cursor-pointer"
            />
          </label>

          {draft.remove_fillers && (
            <div className="space-y-1.5">
              <p className="text-[11px] text-zinc-500">
                内置中英文（嗯/啊/呃/就是说/um/uh），可追加自定义口头禅：
              </p>
              <input
                type="text"
                value={fillerInput}
                onChange={(e) => setFillerInput(e.target.value)}
                placeholder="例如：然后、对吧、那个"
                className="w-full rounded-lg bg-zinc-900 border border-zinc-800 px-2.5 py-1.5 text-zinc-200 placeholder:text-zinc-600 focus:outline-none focus:border-violet-500"
              />
            </div>
          )}
        </section>

        <div className="border-t border-zinc-800/70" />

        {/* Retake / NG Detection */}
        <section className="space-y-3">
          <label className="flex items-center justify-between cursor-pointer">
            <span className="flex items-center gap-2 font-medium text-zinc-200">
              <Repeat2 className="w-4 h-4 text-rose-400" />
              识别重录 NG 废片
            </span>
            <input
              type="checkbox"
              checked={draft.remove_retakes}
              onChange={(e) => update("remove_retakes", e.target.checked)}
              className="accent-violet-500 w-4 h-4 cursor-pointer"
            />
          </label>

          {draft.remove_retakes && (
            <div className="space-y-2.5">
              <label className="flex items-center justify-between p-2 rounded-lg bg-zinc-900/70 border border-zinc-800 cursor-pointer">
                <span className="flex items-center gap-1.5 text-zinc-300">
                  <Bot className="w-3.5 h-3.5 text-violet-400" />
                  启用 LLM 深度语义判别
                </span>
                <input
                  type="checkbox"
                  checked={draft.use_llm_retake}
                  onChange={(e) => update("use_llm_retake", e.target.checked)}
                  className="accent-violet-500 cursor-pointer"
                />
              </label>

              {draft.use_llm_retake && (
                <div className="space-y-2 p-2.5 rounded-lg bg-zinc-900/50 border border-zinc-800/80">
                  <div>
                    <div className="text-[10px] text-zinc-500 mb-1">
                      Base URL（兼容 Ollama / DeepSeek / OpenAI）
                    </div>
                    <input
                      type="text"
                      value={draft.llm_base_url}
                      onChange={(e) => update("llm_base_url", e.target.value)}
                      className="w-full rounded bg-zinc-950 border border-zinc-800 px-2 py-1 text-[11px] text-zinc-200 focus:outline-none focus:border-violet-500"
                    />
                  </div>
                  <div>
                    <div className="text-[10px] text-zinc-500 mb-1">Model 名称</div>
                    <input
                      type="text"
                      value={draft.llm_model}
                      onChange={(e) => update("llm_model", e.target.value)}
                      className="w-full rounded bg-zinc-950 border border-zinc-800 px-2 py-1 text-[11px] text-zinc-200 focus:outline-none focus:border-violet-500"
                    />
                  </div>
                  <div>
                    <div className="text-[10px] text-zinc-500 mb-1">API Key（本地 Ollama 可留空）</div>
                    <input
                      type="password"
                      value={draft.llm_api_key}
                      onChange={(e) => update("llm_api_key", e.target.value)}
                      placeholder="sk-..."
                      className="w-full rounded bg-zinc-950 border border-zinc-800 px-2 py-1 text-[11px] text-zinc-200 focus:outline-none focus:border-violet-500"
                    />
                  </div>
                </div>
              )}
            </div>
          )}
        </section>
      </div>

      {/* Apply Button */}
      <div className="p-4 border-t border-zinc-800/80">
        <button
          onClick={handleApply}
          disabled={analyzing}
          className="w-full inline-flex items-center justify-center gap-2 py-2.5 rounded-xl bg-zinc-100 hover:bg-white text-zinc-950 font-semibold text-xs transition disabled:opacity-50 cursor-pointer"
        >
          {analyzing ? (
            <Loader2 className="w-3.5 h-3.5 animate-spin" />
          ) : (
            <RefreshCw className="w-3.5 h-3.5" />
          )}
          重新运行智能粗剪
        </button>
      </div>
    </aside>
  );
}
