"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { api } from "@/lib/api";
import { EvidenceBadge } from "@/components/EvidenceBadge";

export default function ConceptDetail() {
  const { id } = useParams<{ id: string }>();
  const [c, setC] = useState<any>(null);
  const [depth, setDepth] = useState<"school" | "engineer" | "research">("engineer");
  const [note, setNote] = useState("");
  useEffect(() => {
    api<any>(`/api/v1/concepts/${id}`).then(setC);
  }, [id]);
  if (!c) return <p className="text-mute">Loading concept…</p>;
  return (
    <div className="space-y-5">
      <h1 className="text-2xl font-semibold">{c.name}</h1>
      <p className="text-mute">{c.summary}</p>
      <div className="flex gap-2">
        {(["school", "engineer", "research"] as const).map((d) => (
          <button key={d} className={`px-3 py-1 rounded text-sm ${depth === d ? "bg-nv text-black" : "border border-line"}`} onClick={() => setDepth(d)}>
            {d} mode
          </button>
        ))}
      </div>
      <article className="bg-panel border border-line rounded-lg p-4 leading-relaxed">{c[depth]}</article>
      {c.analogy && (
        <p className="text-sm text-mute">
          <strong>Analogy.</strong> {c.analogy}
        </p>
      )}
      <EvidenceBadge type="COURSE_SOURCE" />
      <div>
        <h2 className="font-medium text-sm mb-2">Sources</h2>
        <ul className="text-sm space-y-1">
          {(c.sources || []).map((s: any, i: number) => (
            <li key={i}>
              <Link className="text-nv" href="/sources">
                View source {s.file} {s.slide ? `slide ${s.slide}` : ""} {s.cell_index != null ? `cell ${s.cell_index}` : ""}
              </Link>
            </li>
          ))}
        </ul>
      </div>
      <div className="flex gap-3 text-sm">
        <Link href={`/twins/${c.twin_id}`} className="text-nv">
          Open twin {c.twin_id}
        </Link>
        <Link href={`/practice?concept=${c.id}`} className="text-nv">
          Quiz this concept
        </Link>
      </div>
      <p className="text-xs text-mute">Mastery {Math.round((c.mastery?.score || 0) * 100)}% · viewing content is not mastery.</p>
      <h2 className="font-medium">Common misconceptions</h2>
      <ul className="space-y-2">
        {(c.misconceptions || []).map((m: any) => (
          <li key={m.id} className="border border-line rounded p-3 text-sm">
            <div className="text-mute">{m.pair}</div>
            <div>Belief: {m.belief}</div>
            <div className="mt-1">Distinction: {m.distinction}</div>
          </li>
        ))}
      </ul>
      <form
        className="space-y-2"
        onSubmit={async (e) => {
          e.preventDefault();
          await api("/api/v1/notes", { method: "POST", body: JSON.stringify({ target: { concept: c.id }, body: note }) });
          setNote("");
        }}
      >
        <label className="text-sm block">
          Learner note
          <textarea className="w-full mt-1 bg-panel border border-line rounded p-2" value={note} onChange={(e) => setNote(e.target.value)} />
        </label>
        <button className="text-sm border border-line px-3 py-1 rounded">Save note</button>
        <Link className="text-sm text-nv ml-3" href="/tutor">
          Ask tutor about my note
        </Link>
      </form>
    </div>
  );
}
