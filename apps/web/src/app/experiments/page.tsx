"use client";

import { useEffect, useState } from "react";
import { api, apiForm } from "@/lib/api";
import { EvidenceBadge } from "@/components/EvidenceBadge";

export default function ExperimentsPage() {
  const [rows, setRows] = useState<any[]>([]);
  const [cmp, setCmp] = useState<any>(null);
  const [a, setA] = useState<number | null>(null);
  const [b, setB] = useState<number | null>(null);

  async function refresh() {
    setRows(await api<any[]>("/api/v1/experiments"));
  }
  useEffect(() => {
    refresh();
  }, []);

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold">Experiments</h1>
      <p className="text-sm text-mute">Import JSON/CSV/Prometheus text. Raw payload is preserved. Parsed metrics are ACTUAL_RUN — never mixed with twin output.</p>
      <input
        type="file"
        aria-label="Import experiment"
        onChange={async (e) => {
          const f = e.target.files?.[0];
          if (!f) return;
          const fd = new FormData();
          fd.append("file", f);
          await apiForm("/api/v1/experiments/import", fd);
          refresh();
        }}
      />
      <ul className="space-y-2">
        {rows.map((r) => (
          <li key={r.id} className="bg-panel border border-line rounded p-3 text-sm flex justify-between gap-3">
            <div>
              <div className="font-medium">{r.name}</div>
              <pre className="text-[11px] text-mute">{JSON.stringify(r.metrics)}</pre>
            </div>
            <div className="space-y-1">
              <EvidenceBadge type={r.evidence_type} />
              <div className="flex gap-2 text-xs">
                <button onClick={() => setA(r.id)}>A</button>
                <button onClick={() => setB(r.id)}>B</button>
              </div>
            </div>
          </li>
        ))}
      </ul>
      <button
        className="bg-nv text-black px-3 py-1 rounded text-sm"
        disabled={!a || !b}
        onClick={async () => setCmp(await api("/api/v1/experiments/compare", { method: "POST", body: JSON.stringify({ a, b }) }))}
      >
        Compare A vs B
      </button>
      {cmp && (
        <div className="text-sm space-y-2">
          <h2 className="font-medium">Confounders</h2>
          <ul>{(cmp.confounders || []).length ? cmp.confounders.map((w: string) => <li key={w}>{w}</li>) : <li>None detected from metadata keys.</li>}</ul>
          <pre className="text-xs overflow-auto">{JSON.stringify(cmp.delta, null, 2)}</pre>
        </div>
      )}
    </div>
  );
}
