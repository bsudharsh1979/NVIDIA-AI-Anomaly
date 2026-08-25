"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { EvidenceBadge } from "@/components/EvidenceBadge";

type Home = {
  overall_mastery: number;
  weakest: { concept_id: string; score: number }[];
  strongest: { concept_id: string; score: number }[];
  reviews_due: number;
  misconception_count: number;
  assessment_readiness: number;
  resume: { summary: string; route: string } | null;
  today_plan: { minutes: number; title: string; href: string }[];
  questions: Record<string, string>;
};

export default function HomePage() {
  const [h, setH] = useState<Home | null>(null);
  const [err, setErr] = useState("");
  useEffect(() => {
    api<Home>("/api/v1/home").then(setH).catch((e) => setErr(String(e)));
  }, []);
  if (err) return <ErrorBox err={err} />;
  if (!h) return <p className="text-mute">Loading dashboard…</p>;
  return (
    <div className="space-y-8">
      <header>
        <p className="text-nv text-xs tracking-[0.25em] uppercase">NVIDIA DLI</p>
        <h1 className="text-3xl font-semibold mt-1">Anomaly Twin Academy</h1>
        <p className="text-mute mt-2 max-w-2xl">
          Learn network intrusion detection the way the course actually teaches it: XGBoost, autoencoders, GANs, then NSL-KDD.
          Loop: Learn → Predict → Experiment → Observe → Explain → Diagnose → Practice → Prove mastery.
        </p>
      </header>
      {h.resume && (
        <div className="rounded-lg border border-line bg-panel p-4">
          <div className="text-xs text-mute">Session resume</div>
          <p className="mt-1">{h.resume.summary}</p>
          <Link className="text-nv text-sm mt-2 inline-block" href={h.resume.route}>
            Continue
          </Link>
        </div>
      )}
      <section className="grid md:grid-cols-3 gap-3">
        <Stat label="What do I know?" value={`${Math.round(h.overall_mastery * 100)}% mastery`} />
        <Stat label="What am I forgetting?" value={`${h.reviews_due} reviews due`} href="/review" />
        <Stat label="What should I learn next?" value={h.questions.next} href="/learn" />
        <Stat label="Blocking misconception" value={h.questions.blocker} href="/practice" />
        <Stat label="Notebook to revisit" value={h.questions.notebook} href="/notebooks" />
        <Stat label="Twin to run" value={h.questions.twin} href="/twins" />
      </section>
      <section>
        <h2 className="font-semibold mb-3">Today&apos;s 30-minute plan</h2>
        <div className="grid md:grid-cols-3 gap-3">
          {h.today_plan.map((p) => (
            <Link key={p.href} href={p.href} className="rounded-lg border border-line bg-panel p-4 hover:border-nv">
              <div className="text-nv text-xs">{p.minutes} min</div>
              <div className="font-medium mt-1">{p.title}</div>
            </Link>
          ))}
        </div>
      </section>
      <section className="grid md:grid-cols-2 gap-4">
        <div className="rounded-lg border border-line bg-panel p-4">
          <h3 className="text-sm text-mute">Weakest concepts</h3>
          <ul className="mt-2 space-y-1">
            {h.weakest.length === 0 && <li className="text-mute text-sm">Take the diagnostic to seed the heatmap.</li>}
            {h.weakest.map((w) => (
              <li key={w.concept_id}>
                <Link href={`/concepts/${w.concept_id}`} className="hover:text-nv">
                  {w.concept_id} — {Math.round(w.score * 100)}%
                </Link>
              </li>
            ))}
          </ul>
        </div>
        <div className="rounded-lg border border-line bg-panel p-4">
          <h3 className="text-sm text-mute">Assessment readiness</h3>
          <p className="text-2xl mt-2">{Math.round(h.assessment_readiness * 100)}%</p>
          <p className="text-xs text-mute mt-2">Misconceptions tagged: {h.misconception_count}</p>
          <EvidenceBadge type="TUTOR_INTERPRETATION" />
        </div>
      </section>
    </div>
  );
}

function Stat({ label, value, href }: { label: string; value: string; href?: string }) {
  const inner = (
    <>
      <div className="text-xs text-mute">{label}</div>
      <div className="mt-2 font-medium">{value}</div>
    </>
  );
  const cls = "rounded-lg border border-line bg-panel p-4 block";
  return href ? (
    <Link href={href} className={cls + " hover:border-nv"}>
      {inner}
    </Link>
  ) : (
    <div className={cls}>{inner}</div>
  );
}

function ErrorBox({ err }: { err: string }) {
  return (
    <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 p-4 text-sm">
      <p className="font-medium">API unavailable</p>
      <p className="text-mute mt-1">{err}</p>
      <p className="mt-2 text-mute">Start the API: <code>cd services/api && uvicorn app.main:app --reload --port 8000</code></p>
    </div>
  );
}
