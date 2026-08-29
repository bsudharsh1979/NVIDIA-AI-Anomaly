"use client";

import { useEffect, useState } from "react";
import { Shell } from "./Shell";
import { ProviderPicker } from "./ProviderPicker";

export function AppFrame({ children }: { children: React.ReactNode }) {
  const [gate, setGate] = useState(false);
  useEffect(() => {
    setGate(!localStorage.getItem("ata-api-chosen"));
  }, []);
  return (
    <Shell>
      {gate && (
        <div className="mb-8 rounded-xl border border-nv/40 bg-panel p-6">
          <ProviderPicker />
          <button
            className="mt-4 text-sm text-mute underline"
            onClick={() => {
              localStorage.setItem("ata-api-chosen", "1");
              setGate(false);
            }}
          >
            Continue with Demo
          </button>
        </div>
      )}
      {children}
    </Shell>
  );
}
