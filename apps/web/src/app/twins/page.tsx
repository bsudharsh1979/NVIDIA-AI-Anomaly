"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { EvidenceBadge } from "@/components/EvidenceBadge";

export default function TwinsIndex() {
  const [rows, setRows] = useState<any[]>([]);
  useEffect(() => {
    api<any[]>("/api/v1/twins").then(setRows);
  }, []);
  return (
    <div>
      <h1 className="text-2xl font-semibold mb-2">Digital twins</h1>
      <p className="text-mute text-sm mb-4">Web twins share TwinStateEngine with the Omniverse bridge. All runs are simulations unless you import an ACTUAL_RUN.</p>
      <EvidenceBadge type="SIMULATED_RESULT" />
      <div className="grid md:grid-cols-2 gap-3 mt-4">
        {rows.map((t) => (
          <Link key={t.id} href={`/twins/${t.id}`} className="block bg-panel border border-line rounded-lg p-4 hover:border-nv">
            <div className="text-xs text-nv">{t.level}</div>
            <div className="font-medium mt-1">{t.title}</div>
          </Link>
        ))}
      </div>
    </div>
  );
}
