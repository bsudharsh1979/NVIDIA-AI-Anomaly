"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { api } from "@/lib/api";
import { EvidenceBadge } from "@/components/EvidenceBadge";
import { WalkthroughPlayer } from "@/components/WalkthroughPlayer";

const TABS = ["CODE", "PLAIN", "WHY", "BUSINESS IMPACT", "SHOULD", "VERIFY", "FAILURE"] as const;

export default function NotebookDetail() {
  const { id } = useParams<{ id: string }>();
  const [nb, setNb] = useState<any>(null);
  const [tab, setTab] = useState<(typeof TABS)[number]>("CODE");
  const [open, setOpen] = useState<number | null>(0);
  const [range, setRange] = useState<{ start: number | null; end: number | null }>({ start: null, end: null });
  const [showWalk, setShowWalk] = useState(false);
  const [err, setErr] = useState("");

  useEffect(() => {
    api<any>(`/api/notebooks/${encodeURIComponent(id)}`)
      .then(setNb)
      .catch((e) => setErr(String(e)));
  }, [id]);

  useEffect(() => {
    if (typeof window !== "undefined" && new URLSearchParams(window.location.search).get("walkthrough") === "1") {
      setShowWalk(true);
    }
  }, []);

  if (err) {
    return (
      <div className="rounded border border-amber-400/40 p-4 text-sm">
        <p className="font-medium">Unknown notebook</p>
        <p className="text-mute mt-1">{err}</p>
        <p className="text-mute mt-2">Ids are sha1(path). Old integer bookmarks go stale after a container restart. Open /notebooks or use the file name.</p>
      </div>
    );
  }
  if (!nb) return <p className="text-mute">Loading notebook…</p>;
  return (
    <div className="space-y-6 pb-48">
      <h1 className="text-2xl font-semibold">{nb.title}</h1>
      <section className="bg-panel border border-line rounded p-4 text-sm space-y-1">
        <div>
          <strong>Purpose.</strong> {nb.overview?.purpose}
        </div>
        <div>
          <strong>Why it matters.</strong> {nb.overview?.why}
        </div>
        <div>
          <strong>Outcome.</strong> {nb.overview?.outcome}
        </div>
        <button className="mt-2 text-xs bg-nv text-black px-3 py-1 rounded" onClick={() => setShowWalk((v) => !v)}>
          {showWalk ? "Close lecture" : "Play audio lecture"}
        </button>
      </section>
      <div className="bg-amber-500/10 border border-amber-500/40 text-amber-100 text-xs px-3 py-2 rounded">
        NEVER EXECUTE — notebook code is data. Stored outputs are EXPECTED_RESULT, not a live run.
      </div>
      <div className="space-y-3">
        {(nb.cells || []).map((c: any) => {
          const narrating = range.start != null && range.end != null && c.index >= range.start && c.index <= range.end;
          return (
            <article
              key={c.index}
              className={`border rounded-lg overflow-hidden ${narrating ? "border-nv ring-1 ring-nv" : "border-line"}`}
            >
              <button className="w-full text-left px-3 py-2 bg-panel flex justify-between" onClick={() => setOpen(open === c.index ? null : c.index)}>
                <span className="text-xs text-mute">
                  cell {c.index} · {c.type} · exec {c.execution_count ?? "—"}
                  {narrating ? " · narrating this stage" : ""}
                </span>
                <span className="text-nv text-xs">source</span>
              </button>
              {open === c.index && (
                <div className="p-3 space-y-2">
                  <div className="flex flex-wrap gap-1">
                    {TABS.map((t) => (
                      <button key={t} className={`text-[10px] px-2 py-1 rounded ${tab === t ? "bg-nv text-black" : "border border-line"}`} onClick={() => setTab(t)}>
                        {t}
                      </button>
                    ))}
                  </div>
                  {tab === "CODE" && <pre className="text-xs overflow-auto bg-black/40 p-2 rounded whitespace-pre-wrap">{c.source}</pre>}
                  {tab === "PLAIN" && <p className="text-sm">{c.insight?.plain || c.pedagogy?.plain_english}</p>}
                  {tab === "WHY" && <p className="text-sm">{c.insight?.why || c.pedagogy?.why_this_exists}</p>}
                  {tab === "BUSINESS IMPACT" && <p className="text-sm">{c.insight?.business || c.pedagogy?.business_impact}</p>}
                  {tab === "SHOULD" && <p className="text-sm">{c.insight?.should || c.pedagogy?.what_should_happen}</p>}
                  {tab === "VERIFY" && <p className="text-sm">{c.insight?.verify || c.pedagogy?.how_to_verify}</p>}
                  {tab === "FAILURE" && <p className="text-sm">{c.insight?.failure || c.pedagogy?.common_failure}</p>}
                  {c.outputs?.length > 0 && (
                    <div>
                      <EvidenceBadge type="EXPECTED_RESULT" />
                      <pre className="text-[11px] mt-1 opacity-80">{JSON.stringify(c.outputs).slice(0, 1500)}</pre>
                    </div>
                  )}
                  {(c.pedagogy?.dangerous_commands || c.never_execute) && (
                    <p className="text-amber-200 text-xs">Shell/network/training commands blocked — never_execute.</p>
                  )}
                </div>
              )}
            </article>
          );
        })}
      </div>
      {showWalk && (
        <WalkthroughPlayer
          notebookId={String(id)}
          onRange={(start, end) => setRange({ start, end })}
        />
      )}
    </div>
  );
}
