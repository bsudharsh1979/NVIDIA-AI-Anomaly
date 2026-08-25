"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";

export default function ConceptsPage() {
  const [graph, setGraph] = useState<{ nodes: any[]; edges: any[] } | null>(null);
  useEffect(() => {
    api<any>("/api/v1/graph").then(setGraph);
  }, []);
  if (!graph) return <p className="text-mute">Loading concept map…</p>;
  const pos = new Map<string, { x: number; y: number }>();
  graph.nodes.forEach((n, i) => {
    const angle = (i / graph.nodes.length) * Math.PI * 2;
    pos.set(n.id, { x: 400 + Math.cos(angle) * 280, y: 300 + Math.sin(angle) * 220 });
  });
  return (
    <div>
      <h1 className="text-2xl font-semibold mb-2">Concept map</h1>
      <p className="text-mute text-sm mb-4">Select a concept for school / engineer / research explanations, sources, and the matching twin.</p>
      <svg viewBox="0 0 800 600" className="w-full h-[480px] bg-panel rounded-lg border border-line" role="img" aria-label="Concept graph">
        {graph.edges.map((e, i) => {
          const a = pos.get(e.source);
          const b = pos.get(e.target);
          if (!a || !b) return null;
          return <line key={i} x1={a.x} y1={a.y} x2={b.x} y2={b.y} stroke="#2a3128" />;
        })}
        {graph.nodes.map((n) => {
          const p = pos.get(n.id)!;
          return (
            <a key={n.id} href={`/concepts/${n.id}`}>
              <circle cx={p.x} cy={p.y} r="6" fill="#76b900" />
              <text x={p.x + 8} y={p.y + 4} fontSize="9" fill="#9aa394">
                {n.label}
              </text>
            </a>
          );
        })}
      </svg>
      <ul className="mt-4 columns-2 md:columns-3 text-sm">
        {graph.nodes.map((n) => (
          <li key={n.id} className="break-inside-avoid py-1">
            <Link className="hover:text-nv" href={`/concepts/${n.id}`}>
              {n.label}
            </Link>
          </li>
        ))}
      </ul>
    </div>
  );
}
