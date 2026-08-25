const STYLES: Record<string, string> = {
  COURSE_SOURCE: "bg-sky-500/20 text-sky-300 border-sky-500/40",
  EXPECTED_RESULT: "bg-amber-500/20 text-amber-200 border-amber-500/40",
  SIMULATED_RESULT: "bg-violet-500/20 text-violet-300 border-violet-500/40",
  ACTUAL_RUN: "bg-emerald-500/20 text-emerald-300 border-emerald-500/40",
  TUTOR_INTERPRETATION: "bg-zinc-500/20 text-zinc-300 border-zinc-500/40",
  EXTERNAL_RESEARCH: "bg-rose-500/20 text-rose-300 border-rose-500/40",
};

const LABELS: Record<string, string> = {
  COURSE_SOURCE: "🔵 NVIDIA COURSE SOURCE",
  EXPECTED_RESULT: "🟡 EXPECTED RESULT",
  SIMULATED_RESULT: "🟣 SIMULATION",
  ACTUAL_RUN: "🟢 ACTUAL RUN",
  TUTOR_INTERPRETATION: "⚪ TUTOR INTERPRETATION",
  EXTERNAL_RESEARCH: "🔴 EXTERNAL RESEARCH",
};

export function EvidenceBadge({ type }: { type?: string | null }) {
  if (!type) return null;
  return (
    <span className={`inline-flex items-center text-[10px] font-semibold tracking-wide px-2 py-0.5 rounded border ${STYLES[type] || STYLES.TUTOR_INTERPRETATION}`}>
      {LABELS[type] || type}
    </span>
  );
}
