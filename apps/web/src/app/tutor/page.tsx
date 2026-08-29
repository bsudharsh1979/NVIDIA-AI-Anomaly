"use client";

import { useRef, useState } from "react";
import { api } from "@/lib/api";
import { EvidenceBadge } from "@/components/EvidenceBadge";

type Chat = {
  session_id: number;
  text: string;
  citations: { locator?: unknown; heading?: string }[];
  telemetry: Record<string, unknown>;
  evidence_type: string;
  provider_used: string;
  provider_fallback?: boolean;
};

export default function TutorPage() {
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState<{ role: string; content: string; extra?: Chat }[]>([]);
  const [sid, setSid] = useState<number | undefined>();
  const [busy, setBusy] = useState(false);
  const [showTel, setShowTel] = useState(false);
  const abort = useRef(false);

  async function send(text: string) {
    if (!text.trim()) return;
    abort.current = false;
    setBusy(true);
    setMessages((m) => [...m, { role: "user", content: text }]);
    setInput("");
    try {
      const r = await api<Chat>("/api/v1/tutor/chat", { method: "POST", body: JSON.stringify({ message: text, session_id: sid }) });
      if (abort.current) return;
      setSid(r.session_id);
      setMessages((m) => [...m, { role: "assistant", content: r.text, extra: r }]);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex flex-col h-[calc(100vh-6rem)]">
      <div className="flex items-center justify-between mb-3">
        <h1 className="text-2xl font-semibold">Tutor</h1>
        <div className="flex gap-2 text-xs">
          {["simpler", "deeper", "give analogy", "quiz me", "show source", "show digital twin", "let me teach it back"].map((c) => (
            <button key={c} className="border border-line rounded px-2 py-1" onClick={() => (c.includes("teach") ? (window.location.href = "/tutor/teachback") : send(c))}>
              {c}
            </button>
          ))}
        </div>
      </div>
      <div className="flex-1 overflow-auto space-y-4 pr-2">
        {messages.length === 0 && <p className="text-mute">Ask about KDD99, gpu_hist, reconstruction error, GAN loops, NSL-KDD… Course Mode stays inside the notebooks.</p>}
        {messages.map((m, i) => (
          <div key={i} className={m.role === "user" ? "text-right" : ""}>
            <div className={`inline-block max-w-[90%] rounded-lg px-3 py-2 text-sm whitespace-pre-wrap ${m.role === "user" ? "bg-nv/20" : "bg-panel border border-line"}`}>
              {m.content}
            </div>
            {m.extra && (
              <div className="mt-2 space-y-1 text-left">
                <EvidenceBadge type={m.extra.evidence_type} />
                {m.extra.provider_fallback && <span className="text-amber-200 text-xs ml-2">Fell back to demo — not silent.</span>}
                <details className="text-xs">
                  <summary className="cursor-pointer text-nv">View source</summary>
                  <ul className="mt-1 space-y-1">
                    {(m.extra.citations || []).map((c, j: number) => (
                      <li key={j} className="text-mute">
                        {JSON.stringify(c.locator)} — {c.heading}
                      </li>
                    ))}
                  </ul>
                </details>
                <button className="text-xs underline text-mute" onClick={() => setShowTel(!showTel)}>
                  How this answer was served
                </button>
                {showTel && m.extra.telemetry && (
                  <pre className="text-[11px] bg-panel border border-line p-2 rounded">{JSON.stringify(m.extra.telemetry, null, 2)}</pre>
                )}
              </div>
            )}
          </div>
        ))}
        {busy && <p className="text-mute text-sm">Thinking… <button onClick={() => { abort.current = true; setBusy(false); }}>Stop / interrupt</button></p>}
      </div>
      <form
        className="mt-3 flex gap-2"
        onSubmit={(e) => {
          e.preventDefault();
          send(input);
        }}
      >
        <input className="flex-1 bg-panel border border-line rounded px-3 py-2" value={input} onChange={(e) => setInput(e.target.value)} placeholder="Explain why accuracy lies…" aria-label="Tutor message" />
        <button className="bg-nv text-black px-4 rounded font-medium" disabled={busy}>
          Send
        </button>
      </form>
    </div>
  );
}
