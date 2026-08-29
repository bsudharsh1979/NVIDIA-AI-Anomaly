"use client";

import { ProviderPicker } from "@/components/ProviderPicker";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";

export default function SettingsPage() {
  const [depth, setDepth] = useState("engineer");
  const [research, setResearch] = useState(false);
  const [setup, setSetup] = useState<any>(null);
  useEffect(() => {
    api<any>("/api/v1/providers/status").then((s) => {
      setDepth(s.selected.explanation_depth);
      setResearch(s.selected.research_mode);
    });
    api<any>("/api/setup").then(setSetup).catch(() => undefined);
  }, []);
  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold">Settings — which API?</h1>
      <ProviderPicker compact />
      <label className="flex gap-2 text-sm">
        <input
          type="checkbox"
          checked={research}
          onChange={async (e) => {
            setResearch(e.target.checked);
            const s = await api<any>("/api/v1/providers/status");
            await api("/api/v1/providers/configure", {
              method: "POST",
              body: JSON.stringify({ ...s.selected, research_mode: e.target.checked }),
            });
          }}
        />
        Research Mode (Perplexity, labeled EXTERNAL_RESEARCH)
      </label>
      <label className="text-sm block">
        Default explanation depth
        <select
          className="ml-2 bg-panel border border-line rounded"
          value={depth}
          onChange={async (e) => {
            setDepth(e.target.value);
            const s = await api<any>("/api/v1/providers/status");
            await api("/api/v1/providers/configure", {
              method: "POST",
              body: JSON.stringify({ ...s.selected, explanation_depth: e.target.value }),
            });
          }}
        >
          <option value="school">School</option>
          <option value="engineer">Engineer</option>
          <option value="research">Research</option>
        </select>
      </label>
      {setup && (
        <section className="border border-line rounded p-4 text-sm space-y-1">
          <h2 className="font-medium">Go-live checklist</h2>
          <p>{setup.disclaimer}</p>
          <ul className="text-xs text-mute">
            {Object.entries(setup.keys || {}).map(([k, v]) => (
              <li key={k}>
                {k}: {v ? "configured" : "not set (demo still works)"}
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}
