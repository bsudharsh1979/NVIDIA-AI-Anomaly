"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";

export default function SourcesPage() {
  const [rows, setRows] = useState<any[]>([]);
  useEffect(() => {
    api<any[]>("/api/v1/sources").then(setRows);
  }, []);
  return (
    <div>
      <h1 className="text-2xl font-semibold mb-4">Sources</h1>
      <ul className="space-y-2">
        {rows.map((s) => (
          <li key={s.id}>
            <Link className="text-nv" href={`/sources/${s.id}`}>
              {s.type}: {s.file}
            </Link>
          </li>
        ))}
      </ul>
    </div>
  );
}
