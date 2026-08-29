"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";

export default function NotebooksPage() {
  const [rows, setRows] = useState<any[]>([]);
  useEffect(() => {
    api<any[]>("/api/v1/notebooks").then(setRows);
  }, []);
  return (
    <div>
      <h1 className="text-2xl font-semibold mb-2">Notebook Studio</h1>
      <p className="text-mute text-sm mb-6">Every lab notebook is ingested. Code is never auto-executed. Stored outputs are EXPECTED_RESULT.</p>
      <div className="space-y-3">
        {rows.map((n) => (
          <Link key={n.id} href={`/notebooks/${n.id}`} className="block bg-panel border border-line rounded-lg p-4 hover:border-nv">
            <div className="font-medium">{n.title}</div>
            <div className="text-xs text-mute mt-1">{n.file} · {n.cells} cells</div>
            <p className="text-sm mt-2">{n.overview?.purpose}</p>
            <div className="text-nv text-xs mt-2">Open studio · lecture at ?walkthrough=1</div>
          </Link>
        ))}
      </div>
    </div>
  );
}
