import { useState } from "react";
import { Loader2, RefreshCw, Users, Volume2, VolumeX } from "lucide-react";
import type { CutSettings, ProjectStats, SpeakerProfile } from "../types/editor";

interface SmartCutSidebarProps {
  settings: CutSettings;
  stats: ProjectStats;
  speakers: SpeakerProfile[];
  analyzing: boolean;
  diarizing: boolean;
  onApplySettings: (next: CutSettings) => void;
  onDiarize: (numSpeakers?: number) => void;
  onUpdateSpeaker: (id: string, patch: { label?: string; muted?: boolean }) => void;
}

function StudioSwitch({
  checked,
  onChange,
}: {
  checked: boolean;
  onChange: (val: boolean) => void;
}) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      onClick={() => onChange(!checked)}
      className={`relative inline-flex h-[18px] w-[32px] shrink-0 items-center rounded-full transition-colors cursor-pointer ${
        checked ? "bg-[#E85D2A]" : "bg-white/[0.12]"
      }`}
    >
      <span
        className={`inline-block h-3.5 w-3.5 rounded-full bg-white shadow transition-transform ${
          checked ? "translate-x-[16px]" : "translate-x-[2px]"
        }`}
      />
    </button>
  );
}

export function SmartCutSidebar({
  settings,
  stats,
  speakers,
  analyzing,
  diarizing,
  onApplySettings,
  onDiarize,
  onUpdateSpeaker,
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
    <aside className="w-[268px] border-r border-white/[0.075] bg-[#16171A] flex flex-col shrink-0 select-none">
      {/* Compact Inspector Header + Cut Breakdown */}
      <div className="px-4 py-3 border-b border-white/[0.075]">
        <div className="text-[11px] font-semibold text-zinc-400 uppercase tracking-wider mb-2.5">
          粗剪检查器
        </div>

        <div className="grid grid-cols-3 divide-x divide-white/[0.07] rounded-lg bg-[#111214] border border-white/[0.07] py-2">
          <div className="px-2 text-center">
            <div className="text-sm font-semibold font-mono tabular-nums text-zinc-100">
              {stats.silence_cuts}
            </div>
            <div className="mt-0.5 flex items-center justify-center gap-1 text-[10px] text-zinc-500">
              <span className="w-1.5 h-1.5 rounded-full bg-zinc-400" />
              静音
            </div>
          </div>
          <div className="px-2 text-center">
            <div className="text-sm font-semibold font-mono tabular-nums text-zinc-100">
              {stats.filler_cuts}
            </div>
            <div className="mt-0.5 flex items-center justify-center gap-1 text-[10px] text-zinc-500">
              <span className="w-1.5 h-1.5 rounded-full bg-amber-400" />
              口癖
            </div>
          </div>
          <div className="px-2 text-center">
            <div className="text-sm font-semibold font-mono tabular-nums text-zinc-100">
              {stats.retake_cuts}
            </div>
            <div className="mt-0.5 flex items-center justify-center gap-1 text-[10px] text-zinc-500">
              <span className="w-1.5 h-1.5 rounded-full bg-[#E85D2A]" />
              NG重录
            </div>
          </div>
        </div>
      </div>

      {/* Controls */}
      <div className="flex-1 overflow-y-auto px-4 py-4 space-y-5 text-xs">
        {/* Silence */}
        <section className="space-y-3">
          <div className="flex items-center justify-between">
            <span className="font-medium text-zinc-200">静音停顿切除</span>
            <StudioSwitch
              checked={draft.remove_silence}
              onChange={(v) => update("remove_silence", v)}
            />
          </div>

          {draft.remove_silence && (
            <div className="space-y-3 pt-0.5">
              <div className="space-y-1.5">
                <div className="flex items-center justify-between text-[11px]">
                  <span className="text-zinc-400">触发阈值</span>
                  <span className="font-mono tabular-nums text-zinc-200 bg-[#111214] px-1.5 py-0.5 rounded border border-white/[0.06]">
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
                  className="studio-slider"
                />
              </div>

              <div className="space-y-1.5">
                <div className="flex items-center justify-between text-[11px]">
                  <span className="text-zinc-400">前后气口留白</span>
                  <span className="font-mono tabular-nums text-zinc-200 bg-[#111214] px-1.5 py-0.5 rounded border border-white/[0.06]">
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
                  className="studio-slider"
                />
              </div>

              {/* Screen-Recording Mode: Fast-Forward Long Silent Waits */}
              <div className="pt-1 space-y-2.5">
                <div className="flex items-center justify-between px-2.5 py-2 rounded-md bg-[#111214] border border-white/[0.06]">
                  <div>
                    <div className="text-[11px] font-medium text-zinc-200">
                      录屏等待自动快进
                    </div>
                    <div className="text-[10px] text-zinc-500">
                      长静音不硬切，丝滑倍速快进
                    </div>
                  </div>
                  <StudioSwitch
                    checked={draft.speedup_long_silence}
                    onChange={(v) => update("speedup_long_silence", v)}
                  />
                </div>

                {draft.speedup_long_silence && (
                  <div className="space-y-2.5 p-2.5 rounded-md bg-[#111214] border border-white/[0.06]">
                    <div className="space-y-1">
                      <div className="flex justify-between text-[10px] text-zinc-400">
                        <span>快进倍速</span>
                        <span className="font-mono text-amber-300">
                          {draft.speedup_factor.toFixed(0)}x
                        </span>
                      </div>
                      <div className="grid grid-cols-4 gap-1">
                        {[2, 4, 6, 8].map((spd) => (
                          <button
                            key={spd}
                            type="button"
                            onClick={() => update("speedup_factor", spd)}
                            className={`h-6 rounded text-[11px] font-mono transition cursor-pointer ${
                              draft.speedup_factor === spd
                                ? "bg-[#E85D2A] text-white font-semibold"
                                : "bg-[#16171A] text-zinc-400 hover:text-zinc-200 border border-white/[0.07]"
                            }`}
                          >
                            {spd}x
                          </button>
                        ))}
                      </div>
                    </div>

                    <div className="space-y-1">
                      <div className="flex justify-between text-[10px] text-zinc-400">
                        <span>触发快进最短停顿</span>
                        <span className="font-mono tabular-nums text-zinc-200">
                          {draft.speedup_min_silence_sec.toFixed(1)}s
                        </span>
                      </div>
                      <input
                        type="range"
                        min={0.6}
                        max={4.0}
                        step={0.1}
                        value={draft.speedup_min_silence_sec}
                        onChange={(e) =>
                          update("speedup_min_silence_sec", Number(e.target.value))
                        }
                        className="studio-slider"
                      />
                    </div>
                  </div>
                )}
              </div>
            </div>
          )}
        </section>

        <div className="border-t border-white/[0.06]" />

        {/* Fillers */}
        <section className="space-y-2.5">
          <div className="flex items-center justify-between">
            <span className="font-medium text-zinc-200">口癖与语气词</span>
            <StudioSwitch
              checked={draft.remove_fillers}
              onChange={(v) => update("remove_fillers", v)}
            />
          </div>

          {draft.remove_fillers && (
            <div className="space-y-1.5">
              <p className="text-[11px] text-zinc-500 leading-relaxed">
                默认过滤 嗯/啊/呃/就是说/um/uh，可追加自定义词：
              </p>
              <input
                type="text"
                value={fillerInput}
                onChange={(e) => setFillerInput(e.target.value)}
                placeholder="例如：然后、对吧、那个"
                className="w-full h-8 rounded-md bg-[#111214] border border-white/[0.09] px-2.5 text-xs text-zinc-200 placeholder:text-zinc-600 focus:outline-none focus:border-white/30"
              />
            </div>
          )}
        </section>

        <div className="border-t border-white/[0.06]" />

        {/* Retakes */}
        <section className="space-y-3">
          <div className="flex items-center justify-between">
            <span className="font-medium text-zinc-200">重录 NG 片段检测</span>
            <StudioSwitch
              checked={draft.remove_retakes}
              onChange={(v) => update("remove_retakes", v)}
            />
          </div>

          {draft.remove_retakes && (
            <div className="space-y-2.5">
              <div className="flex items-center justify-between px-2.5 py-2 rounded-md bg-[#111214] border border-white/[0.06]">
                <span className="text-[11px] text-zinc-300">接入 LLM 语义增强</span>
                <StudioSwitch
                  checked={draft.use_llm_retake}
                  onChange={(v) => update("use_llm_retake", v)}
                />
              </div>

              {draft.use_llm_retake && (
                <div className="space-y-2 p-2.5 rounded-md bg-[#111214] border border-white/[0.06]">
                  <div>
                    <div className="text-[10px] text-zinc-500 mb-1">
                      OpenAI 兼容接口（支持 Ollama / DeepSeek）
                    </div>
                    <input
                      type="text"
                      value={draft.llm_base_url}
                      onChange={(e) => update("llm_base_url", e.target.value)}
                      className="w-full h-7 rounded bg-[#16171A] border border-white/[0.08] px-2 text-[11px] font-mono text-zinc-200 focus:outline-none focus:border-white/30"
                    />
                  </div>
                  <div>
                    <div className="text-[10px] text-zinc-500 mb-1">Model</div>
                    <input
                      type="text"
                      value={draft.llm_model}
                      onChange={(e) => update("llm_model", e.target.value)}
                      className="w-full h-7 rounded bg-[#16171A] border border-white/[0.08] px-2 text-[11px] font-mono text-zinc-200 focus:outline-none focus:border-white/30"
                    />
                  </div>
                  <div>
                    <div className="text-[10px] text-zinc-500 mb-1">API Key（本地可留空）</div>
                    <input
                      type="password"
                      value={draft.llm_api_key}
                      onChange={(e) => update("llm_api_key", e.target.value)}
                      placeholder="sk-..."
                      className="w-full h-7 rounded bg-[#16171A] border border-white/[0.08] px-2 text-[11px] font-mono text-zinc-200 focus:outline-none focus:border-white/30"
                    />
                  </div>
                </div>
              )}
            </div>
          )}
        </section>

        <div className="border-t border-white/[0.06]" />

        {/* Podcast Multi-Speaker Diarization Tracks */}
        <section className="space-y-2.5">
          <div className="flex items-center justify-between">
            <span className="font-medium text-zinc-200 flex items-center gap-1.5">
              <Users className="w-3.5 h-3.5 text-zinc-400" />
              说话人轨道
            </span>
            <button
              type="button"
              onClick={() => onDiarize()}
              disabled={diarizing}
              className="text-[10px] font-mono px-2 py-0.5 rounded bg-[#111214] hover:bg-[#1E2026] border border-white/[0.08] text-zinc-300 transition disabled:opacity-50 cursor-pointer"
            >
              {diarizing ? "分离中..." : speakers.length > 0 ? "重新分离" : "声纹分离"}
            </button>
          </div>

          {speakers.length > 0 ? (
            <div className="space-y-2">
              {speakers.map((spk) => (
                <div
                  key={spk.id}
                  className={`p-2 rounded-md bg-[#111214] border transition ${
                    spk.muted ? "border-white/[0.04] opacity-55" : "border-white/[0.07]"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-2 min-w-0 flex-1">
                      <span
                        className="w-2 h-2 rounded-full shrink-0"
                        style={{ backgroundColor: spk.color }}
                      />
                      <input
                        type="text"
                        defaultValue={spk.label}
                        onBlur={(e) => {
                          const val = e.target.value.trim();
                          if (val && val !== spk.label) {
                            onUpdateSpeaker(spk.id, { label: val });
                          }
                        }}
                        className="bg-transparent text-[11px] font-medium text-zinc-200 focus:outline-none focus:bg-[#16171A] rounded px-1 w-full truncate"
                        title="点击重命名说话人"
                      />
                    </div>

                    <span className="text-[10px] font-mono tabular-nums text-zinc-500 shrink-0">
                      {spk.talk_percent.toFixed(0)}%
                    </span>

                    <button
                      type="button"
                      onClick={() => onUpdateSpeaker(spk.id, { muted: !spk.muted })}
                      className={`p-1 rounded transition cursor-pointer ${
                        spk.muted
                          ? "text-[#E85D2A] bg-[#E85D2A]/15"
                          : "text-zinc-400 hover:text-zinc-100 hover:bg-white/[0.06]"
                      }`}
                      title={spk.muted ? "取消静音（恢复此人片段）" : "静音此人（切除全部片段）"}
                    >
                      {spk.muted ? (
                        <VolumeX className="w-3 h-3" />
                      ) : (
                        <Volume2 className="w-3 h-3" />
                      )}
                    </button>
                  </div>

                  {/* Talk-time ratio micro bar */}
                  <div className="mt-1.5 h-1 w-full rounded-full bg-white/[0.06] overflow-hidden">
                    <div
                      className="h-full rounded-full transition-all"
                      style={{
                        width: `${Math.max(4, spk.talk_percent)}%`,
                        backgroundColor: spk.color,
                      }}
                    />
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-[11px] text-zinc-500 leading-relaxed">
              播客或双人访谈素材可点右上角「声纹分离」，自动识别不同说话人并支持单人静音。
            </p>
          )}
        </section>
      </div>

      {/* Footer Apply Action */}
      <div className="p-3.5 border-t border-white/[0.075]">
        <button
          onClick={handleApply}
          disabled={analyzing}
          className="w-full h-8 inline-flex items-center justify-center gap-1.5 rounded-md bg-[#23262C] hover:bg-[#2B2F37] border border-white/[0.1] text-zinc-100 font-medium text-xs transition disabled:opacity-50 cursor-pointer"
        >
          {analyzing ? (
            <Loader2 className="w-3.5 h-3.5 animate-spin" />
          ) : (
            <RefreshCw className="w-3.5 h-3.5" />
          )}
          重新应用规则
        </button>
      </div>
    </aside>
  );
}
