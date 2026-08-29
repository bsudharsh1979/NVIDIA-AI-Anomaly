"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";

const NAV = [
  ["Home", "/"],
  ["Learn", "/learn"],
  ["Tutor", "/tutor"],
  ["Concept Map", "/concepts"],
  ["Notebooks", "/notebooks"],
  ["Digital Twins", "/twins"],
  ["Risks", "/risks"],
  ["Experiments", "/experiments"],
  ["Practice", "/practice"],
  ["Review", "/review"],
  ["Assessment", "/assessment"],
  ["Progress", "/progress"],
  ["Sources", "/sources"],
];

export function Shell({ children }: { children: React.ReactNode }) {
  const path = usePathname();
  const [theme, setTheme] = useState<"dark" | "light">("dark");

  useEffect(() => {
    const stored = localStorage.getItem("ata-theme") as "dark" | "light" | null;
    if (stored) setTheme(stored);
  }, []);

  useEffect(() => {
    document.documentElement.classList.toggle("dark", theme === "dark");
    document.documentElement.classList.toggle("light", theme === "light");
    localStorage.setItem("ata-theme", theme);
  }, [theme]);

  return (
    <div className="min-h-screen flex">
      <aside className="w-52 shrink-0 border-r border-line bg-panel hidden md:flex flex-col">
        <div className="px-4 py-5">
          <div className="text-[11px] uppercase tracking-[0.2em] text-nv">Anomaly Twin</div>
          <div className="font-semibold text-sm mt-1">Academy</div>
        </div>
        <nav className="flex-1 px-2 space-y-0.5" aria-label="Main">
          {NAV.map(([label, href]) => {
            const active = href === "/" ? path === "/" : path.startsWith(href);
            return (
              <Link
                key={href}
                href={href}
                className={`block rounded px-3 py-2 text-sm ${active ? "bg-nv/15 text-nv" : "text-mute hover:bg-white/5 hover:text-fg"}`}
              >
                {label}
              </Link>
            );
          })}
        </nav>
        <div className="p-3 text-xs text-mute space-y-2">
          <Link href="/settings" className="block hover:text-nv">
            APIs & providers
          </Link>
          <button
            className="text-left w-full hover:text-nv"
            onClick={() => setTheme(theme === "dark" ? "light" : "dark")}
          >
            {theme === "dark" ? "Light mode" : "Dark mode"}
          </button>
        </div>
      </aside>
      <div className="flex-1 min-w-0 flex flex-col">
        <header className="md:hidden flex overflow-x-auto gap-2 px-3 py-2 border-b border-line">
          {NAV.map(([label, href]) => (
            <Link key={href} href={href} className="whitespace-nowrap text-xs px-2 py-1 rounded bg-panel">
              {label}
            </Link>
          ))}
        </header>
        <main className="flex-1 p-4 md:p-8 max-w-6xl w-full mx-auto">{children}</main>
        <footer className="px-4 md:px-8 pb-6 text-[11px] text-mute max-w-6xl w-full mx-auto">
          Not affiliated with or endorsed by NVIDIA. Course notebooks and slides in course-materials/ are bring-your-own
          personal-use DLI content. App explanations are written in our own words.
        </footer>
      </div>
    </div>
  );
}
