"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { api } from "@/lib/api";
import { EvidenceBadge } from "@/components/EvidenceBadge";

const TABS = ["CODE", "PLAIN ENGLISH", "LINE BY LINE", "WHY THIS EXISTS", "WHAT SHOULD HAPPEN", "HOW TO VERIFY", "COMMON FAILURE", "TRY MODIFYING"] as const;

export default function NotebookDetail() {
  const { id } = useParams<{ id: string }>();
  const [nb, setNb] = useState<any>(null);
  const [tab, setTab] = useState<(typeof TABS)[number]>("CODE");
  const [open, setOpen] = useState<number | null>(0);
  useEffect(() => {
    api<any>(`/api/v1/notebooks/${id}`).then(setNb);
  }, [id]);
  if (!nb) return <p className="text-mute">Loading notebook…</p>;
  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold">{nb.title}</h1>
      <section className="bg-panel border border-line rounded p-4 text-sm space-y-1">
        <div><strong>Purpose.</strong> {nb.overview?.purpose}</div>
        <div><strong>Why it matters.</strong> {nb.overview?.why}</div>
        <div><strong>Outcome.</strong> {nb.overview?.outcome}</div>
      </section>
      <div className="flex gap-2 overflow-x-auto text-xs">
        {(nb.cells || []).filter((c: any) => c.type === "markdown" && c.source.startsWith("#")).map((c: any) => (
          <span key={c.index} className="px-2 py-1 border border-line rounded whitespace-nowrap">
            {c.source.split("\n")[0].replace(/^#+\s/, "").slice(0, 40)}
          </span>
        ))}
      </div>
      <div className="space-y-3">
        {nb.cells.map((c: any) => (
          <article key={c.index} className="border border-line rounded-lg overflow-hidden">
            <button className="w-full text-left px-3 py-2 bg-panel flex justify-between" onClick={() => setOpen(open === c.index ? null : c.index)}>
              <span className="text-xs text-mute">
                cell {c.index} · {c.type} · exec {c.execution_count ?? "—"}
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
                {tab === "PLAIN ENGLISH" && <p className="text-sm">{c.pedagogy?.plain_english}</p>}
                {tab === "LINE BY LINE" && (
                  <ol className="text-xs space-y-1">
                    {(c.pedagogy?.line_by_line || []).map((ln: any) => (
                      <li key={ln.line}>
                        <code>{ln.code}</code> — {ln.note}
                      </li>
                    ))}
                  </ol>
                )}
                {tab === "WHY THIS EXISTS" && <p className="text-sm">{c.pedagogy?.why_this_exists}</p>}
                {tab === "WHAT SHOULD HAPPEN" && <p className="text-sm">{c.pedagogy?.what_should_happen}</p>}
                {tab === "HOW TO VERIFY" && <p className="text-sm">{c.pedagogy?.how_to_verify}</p>}
                {tab === "COMMON FAILURE" && <p className="text-sm">{c.pedagogy?.common_failure}</p>}
                {tab === "TRY MODIFYING" && <p className="text-sm">{c.pedagogy?.try_modifying}</p>}
                {c.outputs?.length > 0 && (
                  <div>
                    <EvidenceBadge type="EXPECTED_RESULT" />
                    <pre className="text-[11px] mt-1 opacity-80">{JSON.stringify(c.outputs).slice(0, 1500)}</pre>
                  </div>
                )}
                {c.pedagogy?.dangerous_commands && <p className="text-amber-200 text-xs">Shell/network commands blocked.</p>}
              </div>
            )}
          </article>
        ))}
      </div>
    </div>
  );
}
