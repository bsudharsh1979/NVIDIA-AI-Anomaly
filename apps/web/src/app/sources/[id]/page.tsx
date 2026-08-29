"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { api } from "@/lib/api";
import { EvidenceBadge } from "@/components/EvidenceBadge";

export default function SourceDetail() {
  const { id } = useParams<{ id: string }>();
  const [s, setS] = useState<any>(null);
  useEffect(() => {
    api<any>(`/api/v1/sources/${id}`).then(setS);
  }, [id]);
  if (!s) return <p className="text-mute">Loading source…</p>;
  return (
    <div>
      <h1 className="text-2xl font-semibold">{s.file}</h1>
      <p className="text-mute text-sm">{s.type}</p>
      <div className="mt-4 space-y-3">
        {s.spans.map((sp: any) => (
          <article key={sp.id} className="bg-panel border border-line rounded p-3">
            <div className="flex justify-between gap-2">
              <h2 className="font-medium text-sm">{sp.heading}</h2>
              <EvidenceBadge type={sp.evidence_type} />
            </div>
            <pre className="text-xs whitespace-pre-wrap mt-2 max-h-48 overflow-auto">{sp.text}</pre>
            <p className="text-[10px] text-mute mt-1">{JSON.stringify(sp.locator)}</p>
          </article>
        ))}
      </div>
    </div>
  );
}
