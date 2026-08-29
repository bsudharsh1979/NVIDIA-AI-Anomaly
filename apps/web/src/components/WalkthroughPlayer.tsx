"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { api } from "@/lib/api";

type Step = {
  kind: string;
  title: string;
  text: string;
  spoken: string;
  cell_start?: number | null;
  cell_end?: number | null;
  stage_crux?: string;
  chars: number;
};

type Walkthrough = {
  id: string;
  title: string;
  depth: string;
  steps: Step[];
  n_stages: number;
};

const DEPTH_KEY = "ata-walkthrough-depth";

export function WalkthroughPlayer({
  notebookId,
  onRange,
}: {
  notebookId: string;
  onRange?: (start: number | null, end: number | null) => void;
}) {
  const [depth, setDepth] = useState<"simple" | "expert">("simple");
  const [data, setData] = useState<Walkthrough | null>(null);
  const [idx, setIdx] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState(1);
  const [err, setErr] = useState("");
  const [unavailable, setUnavailable] = useState(false);
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const cacheRef = useRef<Record<string, string>>({});
  const instantRef = useRef<number[]>([]);
  const utterRef = useRef<SpeechSynthesisUtterance | null>(null);

  useEffect(() => {
    const stored = localStorage.getItem(DEPTH_KEY);
    if (stored === "expert" || stored === "simple") setDepth(stored);
  }, []);

  useEffect(() => {
    localStorage.setItem(DEPTH_KEY, depth);
    cacheRef.current = {};
    setData(null);
    setIdx(0);
    setPlaying(false);
    api<Walkthrough>(`/api/notebooks/${encodeURIComponent(notebookId)}/walkthrough?depth=${depth}`)
      .then(setData)
      .catch((e) => setErr(String(e)));
  }, [notebookId, depth]);

  const step = data?.steps[idx];
  const durations = useMemo(() => (data?.steps || []).map((s) => Math.max(4, Math.round(s.chars / (14 * speed)))), [data, speed]);

  useEffect(() => {
    if (!step) return;
    onRange?.(step.cell_start ?? null, step.cell_end ?? null);
  }, [step, onRange]);

  const stopAudio = useCallback(() => {
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current.src = "";
    }
    if (typeof window !== "undefined" && window.speechSynthesis) {
      window.speechSynthesis.cancel();
    }
    utterRef.current = null;
  }, []);

  const finishStep = useCallback(
    (elapsedMs: number) => {
      instantRef.current = [...instantRef.current, elapsedMs].slice(-2);
      if (instantRef.current.length === 2 && instantRef.current.every((t) => t < 400)) {
        setUnavailable(true);
        setPlaying(false);
        stopAudio();
        return;
      }
      setIdx((i) => {
        const next = i + 1;
        if (data && next >= data.steps.length) {
          setPlaying(false);
          return i;
        }
        return next;
      });
    },
    [data, stopAudio],
  );

  const speakBrowser = useCallback(
    (text: string) => {
      if (!window.speechSynthesis) {
        setUnavailable(true);
        setPlaying(false);
        return;
      }
      const t0 = performance.now();
      const u = new SpeechSynthesisUtterance(text);
      u.rate = speed;
      u.onend = () => finishStep(performance.now() - t0);
      u.onerror = () => finishStep(0);
      utterRef.current = u;
      window.speechSynthesis.speak(u);
    },
    [finishStep, speed],
  );

  const playStep = useCallback(
    async (s: Step) => {
      stopAudio();
      const key = `${depth}:${idx}:${s.spoken}`;
      try {
        let url = cacheRef.current[key];
        if (!url) {
          const res = await api<{ audio_b64?: string | null; mime?: string }>(`/api/voice/tts`, {
            method: "POST",
            body: JSON.stringify({ text: s.spoken, provider: "auto", clip: false }),
          });
          if (res.audio_b64) {
            url = `data:${res.mime || "audio/mpeg"};base64,${res.audio_b64}`;
            cacheRef.current[key] = url;
          }
        }
        if (url) {
          const t0 = performance.now();
          const a = new Audio(url);
          a.playbackRate = speed;
          audioRef.current = a;
          a.onended = () => finishStep(performance.now() - t0);
          a.onerror = () => speakBrowser(s.spoken);
          await a.play();
          return;
        }
        speakBrowser(s.spoken);
      } catch {
        speakBrowser(s.spoken);
      }
    },
    [depth, finishStep, idx, speakBrowser, speed, stopAudio],
  );

  useEffect(() => {
    if (!playing || !step || unavailable) return;
    playStep(step);
    return () => stopAudio();
  }, [playing, step, playStep, stopAudio, unavailable]);

  if (err) return <p className="text-rose-300 text-sm">{err}</p>;
  if (!data) return <p className="text-mute text-sm">Loading lecture…</p>;

  return (
    <div className="sticky bottom-0 z-20 border-t border-line bg-panel/95 backdrop-blur p-3 space-y-2">
      <div className="flex flex-wrap items-center gap-2">
        <strong className="text-sm">Audio lecture</strong>
        <span className="text-xs text-mute">{data.title}</span>
        <button
          className={`text-xs px-2 py-1 rounded ${depth === "simple" ? "bg-nv text-black" : "border border-line"}`}
          onClick={() => setDepth("simple")}
        >
          SIMPLE
        </button>
        <button
          className={`text-xs px-2 py-1 rounded ${depth === "expert" ? "bg-nv text-black" : "border border-line"}`}
          onClick={() => setDepth("expert")}
        >
          EXPERT
        </button>
      </div>
      <p className="text-sm">
        <span className="text-nv text-xs uppercase">{step?.kind}</span> {step?.title}
      </p>
      <p className="text-xs text-mute line-clamp-3">{step?.text}</p>
      {unavailable && <p className="text-amber-200 text-xs">audio unavailable — step through manually</p>}
      <div className="flex flex-wrap gap-2 text-xs">
        <button className="border border-line px-2 py-1 rounded" onClick={() => setPlaying((p) => !p)}>
          {playing ? "Pause" : "Play"}
        </button>
        <button className="border border-line px-2 py-1 rounded" onClick={() => setIdx((i) => Math.max(0, i - 1))}>
          Prev
        </button>
        <button
          className="border border-line px-2 py-1 rounded"
          onClick={() => setIdx((i) => Math.min(data.steps.length - 1, i + 1))}
        >
          Next
        </button>
        <label>
          Speed{" "}
          <select className="bg-panel border border-line rounded" value={speed} onChange={(e) => setSpeed(Number(e.target.value))}>
            {[0.75, 1, 1.25, 1.5].map((s) => (
              <option key={s} value={s}>
                {s}x
              </option>
            ))}
          </select>
        </label>
      </div>
      <ol className="flex gap-1 overflow-x-auto text-[10px]">
        {data.steps.map((s, i) => (
          <li key={`${s.kind}-${s.title}-${i}`}>
            <button
              className={`whitespace-nowrap px-2 py-1 rounded border ${i === idx ? "border-nv text-nv" : "border-line"}`}
              onClick={() => setIdx(i)}
            >
              {s.title.slice(0, 22)} · {durations[i]}s
            </button>
          </li>
        ))}
      </ol>
    </div>
  );
}
