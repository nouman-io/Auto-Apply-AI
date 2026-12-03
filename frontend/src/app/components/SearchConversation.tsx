"use client";

import { useEffect, useState } from "react";
import Image from "next/image";
import { TaskProgress } from "../task-api";

interface Props {
  basis: string;
  countries: string[];
  sources: string[];
  progress: TaskProgress | null;
  state: "running" | "completed" | "cancelled" | "error";
  message?: string;
  onStop: () => void;
  onDismiss: () => void;
}

const phases = ["profile", "search", "matching", "complete"];
const names: Record<string, string> = { profile: "Read candidate profile", search: "Check current opportunities", matching: "Rank relevant matches", complete: "Search ready" };

export default function SearchConversation({ basis, countries, sources, progress, state, message, onStop, onDismiss }: Props) {
  const [elapsed, setElapsed] = useState(0);
  useEffect(() => {
    if (state !== "running") return;
    const started = Date.now();
    const timer = setInterval(() => setElapsed(Math.floor((Date.now() - started) / 1000)), 1000);
    return () => clearInterval(timer);
  }, [state]);
  const index = state === "completed" ? 3 : phases.indexOf(progress?.phase || "profile");
  const events = (progress?.events || []).filter((event) => event.phase === "search" && event.message !== progress?.message).filter((event, eventIndex, list) => eventIndex === list.findIndex((other) => other.message === event.message)).slice(-4);
  return (
    <section className="search-conversation overflow-hidden rounded-2xl border border-white/[0.09] bg-[#101217]" aria-label="Job search activity" data-testid="search-conversation">
      <div className="flex items-start justify-between gap-3 border-b border-white/[0.06] px-5 py-4">
        <div className="flex items-start gap-3"><span className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-white/[0.07] text-[10px] font-semibold text-zinc-300">You</span>
          <div><p className="text-sm font-medium text-zinc-100">Find relevant roles using {basis === "both" ? "my resume and LinkedIn" : basis === "linkedin" ? "my LinkedIn profile" : "my resume"}</p><p className="mt-1.5 text-xs leading-relaxed text-zinc-400">{countries.join(" · ")} <span className="mx-1.5 text-zinc-600">/</span> Up to 20 matches</p></div>
        </div>
        {state === "running" ? <button type="button" onClick={onStop} className="shrink-0 rounded-lg border border-white/15 px-3 py-1.5 text-xs text-zinc-300 hover:bg-white/[0.07]">■ Stop search</button> : <button type="button" onClick={onDismiss} aria-label="Dismiss search activity" className="text-zinc-400">×</button>}
      </div>
      <div className="px-5 py-5 sm:px-6">
        <div className="flex gap-3.5"><div className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-white/[0.025] ${state === "running" ? "agent-orbit" : ""}`}><Image src="/logo.png" alt="AutoApply" width={28} height={28} /></div>
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-x-3 gap-y-1"><h2 className={`text-sm font-semibold ${state === "running" ? "agent-shimmer" : "text-zinc-100"}`}>{state === "running" ? "Searching for your next opportunity" : state === "completed" ? "Your search is ready" : state === "cancelled" ? "Search stopped" : "Search needs attention"}</h2><span className="font-mono text-[10px] text-zinc-500">{elapsed}s</span></div>
            <p role="status" aria-live="polite" className="mt-2 text-sm leading-relaxed text-zinc-400">{state === "running" ? progress?.message || "Preparing your candidate profile…" : message || (state === "cancelled" ? "You can change the filters and start a new search." : "Available matches appear below.")}</p>
            <div className="mt-4 flex flex-wrap gap-2">{sources.map((source) => <span key={source} className="rounded-md border border-white/[0.08] bg-white/[0.025] px-2 py-1 text-[10px] capitalize text-zinc-400">{source}</span>)}<span className="rounded-md border border-white/[0.08] px-2 py-1 text-[10px] text-zinc-500">7-day check · unknown dates labelled</span><span className="rounded-md border border-white/[0.08] px-2 py-1 text-[10px] text-zinc-500">Reported 100+ applicants excluded</span><span className="rounded-md border border-white/[0.08] px-2 py-1 text-[10px] text-zinc-500">30% minimum estimated fit</span></div>
            <details className="mt-5 border-t border-white/[0.06] pt-3" open={state === "running"}>
              <summary className="cursor-pointer text-xs text-zinc-500">Search activity</summary>
              <ol className="mt-3 space-y-2.5">{phases.slice(0, 3).map((phase, phaseIndex) => <li key={phase} className={`flex items-center gap-2 text-xs ${phaseIndex === index && state === "running" ? "text-zinc-200" : phaseIndex < index ? "text-emerald-300/80" : "text-zinc-600"}`}><span aria-hidden="true" className={phaseIndex === index && state === "running" ? "search-live-dot" : ""}>{phaseIndex < index ? "✓" : "·"}</span>{names[phase]}</li>)}</ol>
              {events.length > 0 && <div className="mt-4 space-y-1.5 border-l border-white/10 pl-3">{events.map((event, eventIndex) => <p key={`${eventIndex}-${event.message}`} className="text-[11px] leading-relaxed text-zinc-500">{event.message}</p>)}</div>}
            </details>
            {state === "running" && <div className="search-flow mt-5 h-px w-full overflow-hidden rounded bg-white/[0.05]" aria-hidden="true"><span /></div>}
          </div>
        </div>
      </div>
    </section>
  );
}
