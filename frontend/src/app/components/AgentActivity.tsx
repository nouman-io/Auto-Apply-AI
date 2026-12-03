"use client";

import { useEffect, useState } from "react";
import Image from "next/image";
import { TaskProgress } from "../task-api";

export default function AgentActivity({ progress, mode = "search" }: { progress: TaskProgress | null; mode?: "search" | "apply" }) {
  const [elapsed, setElapsed] = useState(0);
  useEffect(() => {
    const started = Date.now();
    const timer = setInterval(() => setElapsed(Math.floor((Date.now() - started) / 1000)), 1000);
    return () => clearInterval(timer);
  }, []);
  const steps = mode === "search"
    ? [{ phase: "profile", label: "Read your profile" }, { phase: "search", label: "Search job boards" }, { phase: "matching", label: "Rank your matches" }]
    : [{ phase: "checking", label: "Check documents" }, { phase: "opening", label: "Open application" }, { phase: "filling", label: "Prepare form" }, { phase: "verifying", label: "Verify result" }];
  const phase = progress?.phase === "preparing" ? "checking" : progress?.phase === "submitting" ? "filling" : progress?.phase;
  const current = phase === "complete" ? steps.length : steps.findIndex((step) => step.phase === phase);
  return (
    <div className="agent-activity mt-4 rounded-xl border border-sky-400/15 bg-sky-400/[0.025] p-4" aria-busy="true" data-testid="agent-activity">
      <div className="flex items-center gap-3">
        <div className="agent-orbit relative flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-sky-300/20 text-sky-200" aria-hidden="true"><Image src="/logo.png" alt="" width={24} height={24} className="rounded-md object-contain" /></div>
        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-2 text-sm font-medium text-zinc-100">
            <span className="agent-shimmer">{mode === "search" ? "Finding your next opportunity" : "Working on your application"}</span>
            <span className="agent-dots inline-flex gap-1" aria-hidden="true"><i /><i /><i /></span>
          </div>
          <p role="status" aria-live="polite" className="mt-1 text-xs text-zinc-400">{progress?.message || (mode === "search" ? "Getting your search ready…" : "Getting your application ready…")}</p>
        </div>
        <span className="shrink-0 font-mono text-[10px] text-zinc-500" aria-label={`${elapsed} seconds elapsed`}>{elapsed}s</span>
      </div>
      <ol className="mt-4 flex flex-wrap gap-x-4 gap-y-2 border-t border-white/[0.06] pt-3">
        {steps.map((step, index) => {
          const done = current > index;
          const active = phase === step.phase;
          return <li key={step.phase} className={`inline-flex items-center gap-1.5 text-[10px] ${active ? "text-sky-200" : done ? "text-emerald-300" : "text-zinc-500"}`}>
            <span aria-hidden="true">{done ? "✓" : active ? "◉" : "○"}</span>{step.label}
          </li>;
        })}
      </ol>
    </div>
  );
}
