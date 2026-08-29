"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import { TwinStudio } from "@/components/TwinStudio";
import { EvidenceBadge } from "@/components/EvidenceBadge";

export default function AssessmentPage() {
  const [arch, setArch] = useState("xgboost+autoencoder");
  const [defense, setDefense] = useState("");
  const [grade, setGrade] = useState<any>(null);
  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold">Assessment arena</h1>
      <p className="text-sm text-mute">
        Based on Lab_04 / Assessment.ipynb: NSL-KDD, GPU multi-class XGBoost, autoencoder thresholding. Do not just pick a winner — defend it. Gates in the notebook are XGB &gt;95% and AE &gt;90% accuracy on that split, which is COURSE_SOURCE, not a law of nature.
      </p>
      <ol className="list-decimal ml-5 text-sm space-y-1">
        <li>Understand the workload (NSL-KDD vs KDD99).</li>
        <li>Form a hypothesis (labels vs rarity vs Gaussian-ish features).</li>
        <li>Choose architecture.</li>
        <li>Run the assessment twin (simulation).</li>
        <li>Import real results if you have them.</li>
        <li>Defend the recommendation.</li>
      </ol>
      <div className="flex flex-wrap gap-2">
        {["xgboost", "autoencoder", "gan", "xgboost+autoencoder"].map((a) => (
          <button key={a} className={`px-3 py-1 rounded text-sm ${arch === a ? "bg-nv text-black" : "border border-line"}`} onClick={() => setArch(a)}>
            {a}
          </button>
        ))}
      </div>
      <TwinStudio id="assessment-arena" />
      <label className="block text-sm">
        Defense
        <textarea className="w-full mt-1 bg-panel border border-line rounded p-2" rows={6} value={defense} onChange={(e) => setDefense(e.target.value)} placeholder="NSL-KDD duplicate removal, imbalance, why GPU XGB multi-class plus AE reconstruction threshold…" />
      </label>
      <button
        className="bg-nv text-black px-4 py-2 rounded"
        onClick={async () => setGrade(await api("/api/v1/assessment/submit", { method: "POST", body: JSON.stringify({ architecture: arch, defense }) }))}
      >
        Grade reasoning
      </button>
      {grade && (
        <div className="bg-panel border border-line rounded p-4 text-sm space-y-1">
          <EvidenceBadge type={grade.evidence_type} />
          <div>Reasoning score {grade.reasoning_score}</div>
          <div>{grade.note}</div>
        </div>
      )}
    </div>
  );
}
