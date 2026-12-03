"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { ALL_WORLD_COUNTRIES } from "../constants";
import { TaskProgress } from "../task-api";

export type SearchBasis = "resume" | "linkedin" | "both";

interface Props {
  hasResume: boolean;
  hasLinkedIn: boolean;
  countries: string[];
  searching: boolean;
  progress: TaskProgress | null;
  error: string | null;
  onClose: () => void;
  onSearch: (basis: SearchBasis, countries: string[]) => void;
}

export default function SearchBasisDialog({ hasResume, hasLinkedIn, countries, searching, error, onClose, onSearch }: Props) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [selectedCountries, setSelectedCountries] = useState(() => countries.map((country) => {
    const value = country.replace(/[\u{1F1E6}-\u{1F1FF}]/gu, "").trim();
    return /^[a-z]{2}$/i.test(value) ? new Intl.DisplayNames(["en"], { type: "region" }).of(value.toUpperCase()) || value : value;
  }));
  const [basis, setBasis] = useState<SearchBasis | null>(null);

  useEffect(() => {
    const node = dialog.current;
    node?.showModal();
    return () => node?.close();
  }, []);

  return (
    <dialog ref={dialog} aria-labelledby="search-basis-title" aria-describedby="search-basis-description"
      onCancel={(event) => { event.preventDefault(); if (!searching) onClose(); }}
      className="m-auto w-[calc(100%_-_2rem)] max-w-xl rounded-2xl border border-white/10 bg-[#12141b] p-6 text-zinc-200 backdrop:bg-black/70">
      <h2 id="search-basis-title" className="text-lg font-semibold text-white">Find your next role</h2>
      <p id="search-basis-description" className="mt-2 text-sm text-zinc-400">Choose your candidate source and countries. We’ll check current opportunities, filter them, and bring back a focused shortlist.</p>
      <fieldset hidden={searching} disabled={searching} className="mt-5 space-y-3">
        <legend className="sr-only">Search using</legend>
        {([
          { value: "resume", label: "My resume", available: hasResume, detail: "Use your uploaded skills, experience and projects.", href: "/profile", action: "Upload a resume first" },
          { value: "linkedin", label: "My LinkedIn profile", available: hasLinkedIn, detail: "Read your connected account’s headline and career information.", href: "/plugins?open=linkedin", action: "Connect LinkedIn first" },
          { value: "both", label: "Both · Resume + LinkedIn", available: hasResume && hasLinkedIn, detail: "Combine skills, experience and projects from both sources.", href: !hasResume ? "/profile" : "/plugins?open=linkedin", action: !hasResume ? "Upload a resume to use Both" : "Connect LinkedIn to use Both" },
        ] as const).map((option) => (
          <div key={option.value} className="rounded-xl border border-white/10 p-3">
            <label className={`flex items-start gap-3 ${option.available ? "cursor-pointer" : "opacity-50"}`}>
              <input type="radio" name="search-basis" value={option.value} checked={basis === option.value}
                disabled={!option.available} onChange={() => setBasis(option.value)} className="mt-1 accent-white" />
              <span><span className="block text-sm font-medium">{option.label}</span><span className="mt-1 block text-xs text-zinc-400">{option.detail}</span></span>
            </label>
            {!option.available && <Link href={option.href} className="mt-2 inline-block text-xs text-sky-300 underline">{option.action}</Link>}
          </div>
        ))}
      </fieldset>
      <div className="mt-5 border-t border-white/[0.07] pt-4">
        <div className="flex items-center justify-between"><span className="text-xs font-medium text-zinc-200">Where do you want to work?</span><span className="text-[10px] text-zinc-500">{selectedCountries.length} selected</span></div>
        <div className="mt-2 flex flex-wrap gap-1.5">{selectedCountries.map((country) => <button type="button" key={country} onClick={() => setSelectedCountries((previous) => previous.filter((item) => item !== country))} aria-label={`Remove ${country}`} className="rounded-md border border-white/10 bg-white/[0.04] px-2 py-1 text-[11px] text-zinc-300">{country} ×</button>)}</div>
        <details className="mt-2"><summary className="cursor-pointer text-xs text-sky-300">Choose countries</summary><div className="mt-2 grid max-h-36 grid-cols-2 gap-2 overflow-auto rounded-lg border border-white/10 p-3">{ALL_WORLD_COUNTRIES.map((country) => <label key={country} className="flex items-center gap-2 text-[11px] text-zinc-400"><input type="checkbox" checked={selectedCountries.includes(country)} onChange={() => setSelectedCountries((previous) => previous.includes(country) ? previous.filter((item) => item !== country) : [...previous, country])} />{country}</label>)}</div></details>
        {!selectedCountries.length && <p className="mt-2 text-xs text-amber-300">Choose at least one country. We won’t default to the US.</p>}
        <p className="mt-3 text-[11px] leading-relaxed text-zinc-500">Up to 20 matches · Minimum 30% estimated fit · Past 7 days when a posting date is available · Reported 100+ applicants excluded. Unknown dates/counts are labelled in results.</p>
      </div>
      {error && <p role="alert" className="mt-3 text-sm text-red-300">{error}</p>}
      <p role="status" className="mt-3 text-xs text-zinc-400">{searching ? "Reading your selected profile and finding jobs…" : "Your uploaded resume stays unchanged."}</p>
      <div className="mt-5 flex justify-end gap-2">
        <button type="button" disabled={searching} onClick={onClose} className="rounded-lg border border-white/10 px-4 py-2 text-sm disabled:opacity-40">Cancel</button>
        <button type="button" disabled={!basis || !selectedCountries.length || searching} onClick={() => basis && onSearch(basis, selectedCountries)}
          className="rounded-lg bg-white px-4 py-2 text-sm font-semibold text-black disabled:opacity-40">{searching ? "Searching…" : "Find matching jobs"}</button>
      </div>
    </dialog>
  );
}
