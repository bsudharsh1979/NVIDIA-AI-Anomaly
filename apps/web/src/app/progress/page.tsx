"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import Link from "next/link";

export default function ProgressPage() {
  const [p, setP] = useState<any>(null);
  const [cost, setCost] = useState<any>(null);
  const [integrity, setIntegrity] = useState<any>(null);
  useEffect(() => {
    api("/api/v1/progress").then(setP);
    api("/api/v1/cost").then(setCost);
    api("/api/v1/integrity").then(setIntegrity);
  }, []);
  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold">Progress</h1>
      <p className="text-sm text-mute">Attempts {p?.attempts ?? 0}. Heatmap is evidence-weighted (views count little).</p>
      <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
        {(p?.heatmap || []).map((h: any) => (
          <Link key={h.concept_id} href={`/concepts/${h.concept_id}`} className="p-2 rounded border border-line text-xs" style={{ background: `color-mix(in srgb, #76b900 ${h.score * 50}%, transparent)` }}>
            {h.concept_id}
            <div>{Math.round(h.score * 100)}%</div>
          </Link>
        ))}
      </div>
      <h2 className="font-medium">Content integrity</h2>
      <pre className="text-xs bg-panel border border-line p-3 rounded">{JSON.stringify(integrity, null, 2)}</pre>
      <h2 className="font-medium">Provider cost</h2>
      <pre className="text-xs bg-panel border border-line p-3 rounded">{JSON.stringify(cost, null, 2)}</pre>
    </div>
  );
}
