"use client";

import { useEffect, useMemo, useState } from "react";
import { api } from "@/lib/api";
import { EvidenceBadge } from "./EvidenceBadge";

type TwinMeta = {
  id: string;
  title: string;
  presets: Record<string, number | string | boolean>;
  evidence_type: string;
  predict_prompt?: string;
  teaching_points?: string[];
  suggestions?: { id: string; title: string; params: Record<string, number | string | boolean> }[];
};
type State = { scenario: string; evidence_type: string; notes: string; metrics: Record<string, number>; series: Record<string, number[]>; labels: Record<string, unknown>; warnings: string[] };

export function TwinStudio({ id }: { id: string }) {
  const [meta, setMeta] = useState<TwinMeta | null>(null);
  const [params, setParams] = useState<Record<string, number | string | boolean>>({});
  const [pred, setPred] = useState("");
  const [locked, setLocked] = useState(true);
  const [state, setState] = useState<State | null>(null);
  const [err, setErr] = useState("");

  useEffect(() => {
    api<TwinMeta[]>("/api/v1/twins").then((list) => {
      const m = list.find((t) => t.id === id);
      if (!m) return;
      setMeta(m);
      setParams({ ...m.presets });
      setState(null);
      setLocked(true);
    });
  }, [id]);

  async function run() {
    try {
      const s = await api<State>(`/api/v1/twins/${id}/run`, {
        method: "POST",
        body: JSON.stringify({ params, predicted: pred || null }),
      });
      setState(s);
      setLocked(false);
    } catch (e) {
      setErr(String(e));
    }
  }

  const bars = useMemo(() => Object.entries(state?.metrics || {}).slice(0, 12), [state]);

  if (!meta) return <p className="text-mute">Loading twin…</p>;
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center gap-3">
        <h1 className="text-2xl font-semibold">{meta.title}</h1>
        <EvidenceBadge type="SIMULATED_RESULT" />
      </div>
      <p className="text-sm text-mute">Predict before you run. Outcomes stay simulations — never actual KDD99 measurements.</p>
      {meta.predict_prompt && <p className="text-sm">{meta.predict_prompt}</p>}
      {!!meta.teaching_points?.length && (
        <ul className="text-xs text-mute list-disc pl-5">
          {meta.teaching_points.map((t) => (
            <li key={t}>{t}</li>
          ))}
        </ul>
      )}
      {!!meta.suggestions?.length && (
        <div className="flex flex-wrap gap-2">
          {meta.suggestions.map((s) => (
            <button
              key={s.id}
              className="text-xs border border-line px-2 py-1 rounded hover:border-nv"
              onClick={() => {
                setParams({ ...s.params });
                setState(null);
                setLocked(true);
              }}
            >
              {s.title}
            </button>
          ))}
        </div>
      )}
      <label className="block text-sm">
        Your prediction
        <textarea className="mt-1 w-full bg-panel border border-line rounded p-2" rows={2} value={pred} onChange={(e) => setPred(e.target.value)} placeholder="What happens if you change this knob?" />
      </label>
      <div className="grid md:grid-cols-2 gap-3">
        {Object.entries(params).map(([k, v]) => (
          <label key={k} className="text-sm">
            {k}
            {typeof v === "boolean" ? (
              <input className="ml-2" type="checkbox" checked={Boolean(v)} onChange={(e) => setParams({ ...params, [k]: e.target.checked })} />
            ) : typeof v === "number" ? (
              <input
                className="w-full accent-[#76b900]"
                type="range"
                min={rangeFor(k).min}
                max={rangeFor(k).max}
                step={rangeFor(k).step}
                value={Number(v)}
                onChange={(e) => setParams({ ...params, [k]: Number(e.target.value) })}
              />
            ) : (
              <input className="w-full bg-panel border border-line rounded px-2 py-1" value={String(v)} onChange={(e) => setParams({ ...params, [k]: e.target.value })} />
            )}
            <div className="text-xs text-mute">{String(params[k])}</div>
          </label>
        ))}
      </div>
      <button className="bg-nv text-black font-medium px-4 py-2 rounded disabled:opacity-40" onClick={run} disabled={!pred.trim()}>
        {pred.trim() ? "Run simulation" : "Predict first"}
      </button>
      {id === "incident-soc" && state?.labels?.ground_truth === "WITHHELD" && (
        <p className="text-amber-200 text-sm">Ground truth withheld until you commit a diagnosis (set committed=true and a diagnosis id).</p>
      )}
      {err && <p className="text-rose-300 text-sm">{err}</p>}
      <TwinDiagram id={id} params={params} state={state} />
      {state && !locked && (
        <div className="space-y-3">
          <p className="text-sm">{state.notes}</p>
          {state.warnings.map((w) => (
            <p key={w} className="text-amber-200 text-sm">
              {w}
            </p>
          ))}
          <div className="grid md:grid-cols-3 gap-2">
            {bars.map(([k, v]) => (
              <div key={k} className="bg-panel border border-line rounded p-3">
                <div className="text-[11px] text-mute">{k}</div>
                <div className="font-mono">{typeof v === "number" ? v.toFixed(4).replace(/\.?0+$/, "") : v}</div>
                <div className="h-1 mt-2 bg-line rounded">
                  <div className="h-1 bg-nv rounded" style={{ width: `${Math.min(100, Math.abs(v) * (Math.abs(v) <= 1 ? 100 : 1))}%` }} />
                </div>
              </div>
            ))}
          </div>
          {state.series && Object.keys(state.series).length > 0 && (
            <svg viewBox="0 0 320 80" className="w-full h-24" role="img" aria-label="Series chart">
              {Object.entries(state.series).map(([name, arr], i) => {
                const max = Math.max(...arr, 1e-6);
                const pts = arr.map((y, x) => `${(x / Math.max(1, arr.length - 1)) * 320},${80 - (y / max) * 70}`).join(" ");
                return <polyline key={name} fill="none" stroke={i ? "#76b900" : "#7dd3fc"} strokeWidth="2" points={pts} />;
              })}
            </svg>
          )}
        </div>
      )}
    </div>
  );
}

function rangeFor(k: string) {
  if (k.includes("rate") || k.includes("recall") || k.includes("fpr") || k.includes("dropout") || k.includes("purity") || k.includes("accuracy") || k.includes("separation"))
    return { min: 0, max: 1, step: 0.01 };
  if (k.includes("epoch") || k.includes("rounds")) return { min: 1, max: 50, step: 1 };
  if (k.includes("depth") || k.includes("latent") || k.includes("k")) return { min: 1, max: 16, step: 1 };
  if (k.includes("n_")) return { min: 100, max: 20000, step: 100 };
  if (k.includes("learning")) return { min: 0.00001, max: 0.2, step: 0.00001 };
  if (k.includes("threshold") || k.includes("mse")) return { min: 0, max: 0.2, step: 0.001 };
  if (k.includes("percentile")) return { min: 0.5, max: 20, step: 0.5 };
  return { min: 0, max: 100, step: 1 };
}

function TwinDiagram({ id, params, state }: { id: string; params: Record<string, unknown>; state: State | null }) {
  if (id === "autoencoder") {
    return (
      <svg viewBox="0 0 520 140" className="w-full h-36" role="img" aria-label="Autoencoder bottleneck">
        <rect x="10" y="30" width="80" height="80" fill="#1e3a2f" stroke="#76b900" />
        <text x="50" y="75" fill="#eceee8" fontSize="11" textAnchor="middle">x</text>
        <rect x="220" y="55" width="40" height="30" fill="#4c1d95" stroke="#c4b5fd" />
        <text x="240" y="74" fill="#eceee8" fontSize="10" textAnchor="middle">z</text>
        <rect x="430" y="30" width="80" height="80" fill="#1e3a2f" stroke="#76b900" />
        <text x="470" y="75" fill="#eceee8" fontSize="11" textAnchor="middle">x̂</text>
        <line x1="90" y1="70" x2="220" y2="70" stroke="#76b900" />
        <line x1="260" y1="70" x2="430" y2="70" stroke="#76b900" />
        <text x="260" y="20" fill="#9aa394" fontSize="11">
          latent_dim={String(params.latent_dim)} · MSE gap {state ? (state.metrics.mse_anomaly_mean - state.metrics.mse_normal_mean).toFixed(3) : "?"}
        </text>
      </svg>
    );
  }
  if (id === "gan-training" || id === "gan-detector") {
    return (
      <svg viewBox="0 0 520 140" className="w-full h-36" role="img" aria-label="GAN two-player">
        <rect x="40" y="40" width="140" height="60" fill="#1e293b" stroke="#7dd3fc" />
        <text x="110" y="75" textAnchor="middle" fill="#eceee8" fontSize="12">Generator G</text>
        <rect x="340" y="40" width="140" height="60" fill="#3f1d2e" stroke="#fb7185" />
        <text x="410" y="75" textAnchor="middle" fill="#eceee8" fontSize="12">Discriminator D</text>
        <polygon points="190,70 330,70 320,64 330,70 320,76" fill="#76b900" />
      </svg>
    );
  }
  if (id === "class-imbalance" || id === "threshold-roc") {
    const acc = state?.metrics.accuracy ?? 0;
    const rec = state?.metrics.recall ?? state?.metrics.tpr ?? 0;
    return (
      <svg viewBox="0 0 520 140" className="w-full h-36" role="img" aria-label="Accuracy versus recall bars">
        <rect x="40" y={120 - acc * 100} width="80" height={acc * 100} fill="#76b900" />
        <text x="80" y="134" textAnchor="middle" fontSize="11" fill="#9aa394">accuracy</text>
        <rect x="180" y={120 - rec * 100} width="80" height={rec * 100} fill="#fb7185" />
        <text x="220" y="134" textAnchor="middle" fontSize="11" fill="#9aa394">recall/TPR</text>
      </svg>
    );
  }
  if (id === "feature-pipeline") {
    return (
      <div className="flex flex-wrap gap-2 text-sm">
        {["basic", "content", "traffic"].map((g) => (
          <span key={g} className="px-3 py-2 rounded border border-line bg-panel">
            {g} features
          </span>
        ))}
        <span className="px-3 py-2 rounded border border-nv text-nv">one-hot / scale</span>
        <span className="px-3 py-2 rounded border border-line bg-panel">model matrix</span>
      </div>
    );
  }
  return (
    <div className="rounded border border-line bg-panel p-4 text-sm text-mute">
      Architecture schematic for <code>{id}</code>. Every control maps to TwinStateEngine — the same JSON the Omniverse bridge would consume.
    </div>
  );
}
