"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { api } from "@/lib/api";
import { TwinStudio } from "@/components/TwinStudio";

export default function LessonPage() {
  const { id } = useParams<{ id: string }>();
  const [lesson, setLesson] = useState<any>(null);
  const [pred, setPred] = useState("");
  const [step, setStep] = useState("explain");
  useEffect(() => {
    api<any>(`/api/v1/lessons/${id}`).then((l) => {
      setLesson(l);
      setStep(l.progress?.step || "explain");
    });
  }, [id]);
  if (!lesson) return <p className="text-mute">Loading lesson…</p>;
  async function save(next: string, data: Record<string, unknown> = {}) {
    await api(`/api/v1/lessons/${id}/progress`, { method: "POST", body: JSON.stringify({ step: next, data }) });
    setStep(next);
  }
  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold">{lesson.title}</h1>
      <ol className="flex flex-wrap gap-2 text-xs">
        {["explain", "visualize", "predict", "experiment", "observe", "explain_back", "diagnose", "practice"].map((s) => (
          <li key={s} className={`px-2 py-1 rounded ${step === s ? "bg-nv text-black" : "bg-panel border border-line"}`}>
            {s}
          </li>
        ))}
      </ol>
      <section className="rounded-lg border border-line bg-panel p-4">
        <h2 className="font-medium">Explain</h2>
        <p className="text-sm text-mute mt-2">Open the concept pages first, then predict. The twin will not reveal metrics until you run it after a prediction.</p>
        <div className="flex flex-wrap gap-2 mt-3">
          {(lesson.concept_ids || []).map((c: string) => (
            <Link key={c} href={`/concepts/${c}`} className="text-nv text-sm">
              {c}
            </Link>
          ))}
        </div>
        <button className="mt-4 text-sm underline" onClick={() => save("visualize")}>
          Continue to visualize
        </button>
      </section>
      {(step !== "explain" || true) && (
        <>
          <label className="block text-sm">
            {lesson.predict_prompt}
            {lesson.predict_options ? (
              <div className="mt-2 space-y-1">
                {lesson.predict_options.map((o: string) => (
                  <label key={o} className="flex gap-2">
                    <input type="radio" name="p" onChange={() => setPred(o)} /> {o}
                  </label>
                ))}
              </div>
            ) : (
              <textarea className="w-full mt-2 bg-bg border border-line rounded p-2" value={pred} onChange={(e) => setPred(e.target.value)} />
            )}
          </label>
          <button
            className="text-sm bg-nv text-black px-3 py-1 rounded"
            onClick={() => save("experiment", { predicted: pred })}
          >
            Lock prediction
          </button>
          <TwinStudio id={lesson.twin_id} />
        </>
      )}
    </div>
  );
}
