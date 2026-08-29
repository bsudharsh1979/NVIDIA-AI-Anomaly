"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { EvidenceBadge } from "@/components/EvidenceBadge";

type Risk = {
  id: string;
  title: string;
  kind: string;
  leading_signal: string;
  spot_it_live: string;
  mitigation: string;
  example: string;
  twin: string;
  source?: { file?: string; cell_index?: number; slide?: number };
};

export default function RisksPage() {
  const [rows, setRows] = useState<Risk[]>([]);
  useEffect(() => {
    api<Risk[]>("/api/risks").then(setRows).catch(() => setRows([]));
  }, []);
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold">Risk radar</h1>
      <p className="text-mute text-sm">
        Curated technical, security, and business risks from this course. Each card deep-links a twin drill.
      </p>
      <EvidenceBadge type="COURSE_SOURCE" />
      <div className="grid md:grid-cols-2 gap-3">
        {rows.map((r) => (
          <article key={r.id} className="border border-line rounded-lg p-4 bg-panel space-y-2">
            <div className="text-xs text-nv uppercase">{r.kind}</div>
            <h2 className="font-medium">{r.title}</h2>
            <p className="text-sm">
              <strong>Leading signal.</strong> {r.leading_signal}
            </p>
            <p className="text-sm">
              <strong>Spot it live.</strong> {r.spot_it_live}
            </p>
            <p className="text-sm">
              <strong>Mitigation.</strong> {r.mitigation}
            </p>
            <p className="text-xs text-mute">Example: {r.example}</p>
            <Link className="text-nv text-sm" href={`/twins/${r.twin}`}>
              Open twin drill {r.twin}
            </Link>
          </article>
        ))}
      </div>
    </div>
  );
}
