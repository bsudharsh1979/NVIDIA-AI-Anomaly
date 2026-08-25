"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";

export default function ReviewPage() {
  const [data, setData] = useState<any>(null);
  useEffect(() => {
    api<any>("/api/v1/review/due").then(setData);
  }, []);
  if (!data) return <p className="text-mute">Loading reviews…</p>;
  return (
    <div>
      <h1 className="text-2xl font-semibold">Reviews due today</h1>
      <p className="text-mute text-sm mt-1">{data.count} cards · FSRS schedule from mistakes, weak concepts, teach-back gaps.</p>
      <ul className="mt-4 space-y-2">
        {data.due.map((c: any) => (
          <li key={c.id} className="bg-panel border border-line rounded p-3">
            <a href="/practice" className="hover:text-nv">
              {c.stem}
            </a>
          </li>
        ))}
        {data.due.length === 0 && <li className="text-mute">Nothing due. Practice or run a twin.</li>}
      </ul>
    </div>
  );
}
