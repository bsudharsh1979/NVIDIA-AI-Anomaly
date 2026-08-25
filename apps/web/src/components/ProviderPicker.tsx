"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { EvidenceBadge } from "./EvidenceBadge";

type Status = {
  ask: string;
  selected: { tutor_provider: string; voice_provider: string; research_mode: boolean; explanation_depth: string };
  tutors: { id: string; status: string; detail: string }[];
  voices: { id: string; status: string; detail: string }[];
  research: { id: string; status: string; detail: string };
  omniverse: { id: string; status: string; detail: string };
};

export function ProviderPicker({ compact = false }: { compact?: boolean }) {
  const [s, setS] = useState<Status | null>(null);
  const [msg, setMsg] = useState("");

  async function load() {
    setS(await api<Status>("/api/v1/providers/status"));
  }
  useEffect(() => {
    load().catch((e) => setMsg(String(e)));
  }, []);

  async function choose(tutor_provider: string) {
    const res = await api<{ ok: boolean; warning?: string }>("/api/v1/providers/configure", {
      method: "POST",
      body: JSON.stringify({
        tutor_provider,
        voice_provider: s?.selected.voice_provider || "none",
        research_mode: s?.selected.research_mode || false,
        explanation_depth: s?.selected.explanation_depth || "engineer",
      }),
    });
    localStorage.setItem("ata-api-chosen", "1");
    setMsg(res.ok ? `Using ${tutor_provider}` : res.warning || "Saved with warning");
    await load();
  }

  if (!s) return <p className="text-mute text-sm">Loading provider status…</p>;

  return (
    <div className="space-y-4">
      {!compact && (
        <div>
          <h2 className="text-lg font-semibold">Which API do you want?</h2>
          <p className="text-sm text-mute mt-1">{s.ask} Demo works with zero keys. OpenAI and NVIDIA NIM are optional and never silent-fallback without a warning.</p>
        </div>
      )}
      <div className="grid md:grid-cols-3 gap-3">
        {s.tutors.map((t) => (
          <button
            key={t.id}
            onClick={() => choose(t.id)}
            className={`text-left rounded-lg border p-4 ${s.selected.tutor_provider === t.id ? "border-nv bg-nv/10" : "border-line bg-panel"}`}
          >
            <div className="font-medium capitalize">{t.id.replace("_", " ")}</div>
            <div className="text-xs text-mute mt-1">
              {t.status} — {t.detail}
            </div>
          </button>
        ))}
      </div>
      <div className="text-xs text-mute space-y-1">
        {s.voices.map((v) => (
          <div key={v.id}>
            Voice {v.id}: {v.status}
          </div>
        ))}
        <div>Perplexity: {s.research.status}</div>
        <div>Omniverse: {s.omniverse.status}</div>
      </div>
      {msg && <p className="text-sm text-nv">{msg}</p>}
      <EvidenceBadge type="COURSE_SOURCE" />
    </div>
  );
}
