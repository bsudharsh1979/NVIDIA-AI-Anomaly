"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";

export default function LearnPage() {
  const [lessons, setLessons] = useState<any[]>([]);
  useEffect(() => {
    api<any[]>("/api/v1/lessons").then(setLessons);
  }, []);
  return (
    <div>
      <h1 className="text-2xl font-semibold mb-2">Active lessons</h1>
      <p className="text-mute text-sm mb-6">Each lesson: explain → visualize → predict → experiment → observe → explain back → diagnose → practice.</p>
      <div className="space-y-3">
        {lessons.map((l) => (
          <Link key={l.id} href={`/learn/${l.id}`} className="block rounded-lg border border-line bg-panel p-4 hover:border-nv">
            <div className="font-medium">{l.title}</div>
            <div className="text-xs text-mute mt-1">Twin {l.twin_id} · {l.notebook}</div>
          </Link>
        ))}
      </div>
    </div>
  );
}
