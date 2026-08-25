"use client";

import { useState } from "react";
import { api } from "@/lib/api";

export default function TeachbackPage() {
  const [cid, setCid] = useState("xgboost");
  const [text, setText] = useState("");
  const [out, setOut] = useState<any>(null);
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold">Teach it back</h1>
      <input className="bg-panel border border-line rounded px-2 py-1" value={cid} onChange={(e) => setCid(e.target.value)} aria-label="Concept id" />
      <textarea className="w-full bg-panel border border-line rounded p-2" rows={8} value={text} onChange={(e) => setText(e.target.value)} placeholder="Let me explain disaggregated serving… (wrong course) or let me explain XGBoost boosting…" />
      <button
        className="bg-nv text-black px-4 py-2 rounded"
        onClick={async () => setOut(await api("/api/v1/tutor/teachback", { method: "POST", body: JSON.stringify({ concept_id: cid, transcript: text }) }))}
      >
        Analyze
      </button>
      {out && (
        <div className="text-sm space-y-2">
          <p>Score {out.score}</p>
          <p>Correct: {(out.correct || []).join(", ")}</p>
          <p>Missing: {(out.missing || []).join(", ")}</p>
          <p>Suggested: {out.suggested}</p>
        </div>
      )}
    </div>
  );
}
