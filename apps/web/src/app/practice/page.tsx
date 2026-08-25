"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { EvidenceBadge } from "@/components/EvidenceBadge";

export default function PracticePage() {
  const [mode, setMode] = useState<"next" | "diagnostic">("diagnostic");
  const [q, setQ] = useState<any>(null);
  const [qs, setQs] = useState<any[]>([]);
  const [i, setI] = useState(0);
  const [choice, setChoice] = useState<number | null>(null);
  const [result, setResult] = useState<any>(null);

  useEffect(() => {
    if (mode === "diagnostic") {
      api<any>("/api/v1/practice/diagnostic").then((d) => {
        setQs(d.questions);
        setQ(d.questions[0]);
        setI(0);
        setResult(null);
      });
    } else {
      api<any>("/api/v1/practice/next").then((n) => {
        setQ(n);
        setResult(null);
      });
    }
  }, [mode]);

  async function submit() {
    if (choice == null || !q) return;
    const r = await api<any>("/api/v1/practice/attempt", { method: "POST", body: JSON.stringify({ question_id: q.id, response: choice }) });
    setResult(r);
  }

  function nextQ() {
    setResult(null);
    setChoice(null);
    if (mode === "diagnostic") {
      const n = i + 1;
      setI(n);
      setQ(qs[n] || null);
    } else {
      api<any>("/api/v1/practice/next").then(setQ);
    }
  }

  if (!q) return <p className="text-mute">No items. {mode === "diagnostic" ? "Diagnostic complete." : "Loading…"}</p>;

  return (
    <div className="space-y-4">
      <div className="flex gap-2">
        <button className={mode === "diagnostic" ? "bg-nv text-black px-3 py-1 rounded" : "border border-line px-3 py-1 rounded"} onClick={() => setMode("diagnostic")}>
          Diagnostic
        </button>
        <button className={mode === "next" ? "bg-nv text-black px-3 py-1 rounded" : "border border-line px-3 py-1 rounded"} onClick={() => setMode("next")}>
          Adaptive practice
        </button>
      </div>
      <p className="text-xs text-mute">
        {q.kind} · {q.level} · {q.concept_id}
      </p>
      <h1 className="text-xl font-medium">{q.stem}</h1>
      <div className="space-y-2">
        {(q.options || []).map((o: string, idx: number) => (
          <label key={idx} className="flex gap-2 items-start bg-panel border border-line rounded p-3">
            <input type="radio" name="opt" checked={choice === idx} onChange={() => setChoice(idx)} />
            <span>{o}</span>
          </label>
        ))}
      </div>
      {!result && (
        <button className="bg-nv text-black px-4 py-2 rounded" onClick={submit} disabled={choice == null}>
          Submit
        </button>
      )}
      {result && (
        <div className="space-y-3 border border-line rounded p-4">
          <p className={result.correct ? "text-nv" : "text-rose-300"}>{result.correct ? "Correct" : "Not yet"}</p>
          {result.why_wrong && (
            <div className="text-sm space-y-2">
              <h2 className="font-semibold">Why am I wrong?</h2>
              <p><strong>Your answer.</strong> {JSON.stringify(result.why_wrong.your_answer)}</p>
              <p><strong>What this suggests you believe.</strong> {result.why_wrong.what_this_suggests}</p>
              <p><strong>The missing distinction.</strong> {result.why_wrong.missing_distinction}</p>
              <p><strong>Source evidence.</strong> {JSON.stringify(result.why_wrong.source)}</p>
              <p><strong>Simple correction.</strong> {result.why_wrong.simple_correction}</p>
            </div>
          )}
          {result.explanation && <p className="text-sm">{result.explanation}</p>}
          <EvidenceBadge type="COURSE_SOURCE" />
          <button className="text-sm underline" onClick={nextQ}>
            Try again / next
          </button>
        </div>
      )}
    </div>
  );
}
