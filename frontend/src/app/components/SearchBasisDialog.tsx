"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";

export type SearchBasis = "resume" | "linkedin";

interface Props {
  hasResume: boolean;
  hasLinkedIn: boolean;
  searching: boolean;
  error: string | null;
  onClose: () => void;
  onSearch: (basis: SearchBasis) => void;
}

export default function SearchBasisDialog({ hasResume, hasLinkedIn, searching, error, onClose, onSearch }: Props) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [basis, setBasis] = useState<SearchBasis | null>(null);

  useEffect(() => {
    const node = dialog.current;
    node?.showModal();
    return () => node?.close();
  }, []);

  return (
    <dialog ref={dialog} aria-labelledby="search-basis-title" aria-describedby="search-basis-description"
      onCancel={(event) => { event.preventDefault(); if (!searching) onClose(); }}
      className="m-auto w-[calc(100%_-_2rem)] max-w-md rounded-2xl border border-white/10 bg-[#12141b] p-6 text-zinc-200 backdrop:bg-black/70">
      <h2 id="search-basis-title" className="text-lg font-semibold text-white">What should guide your job search?</h2>
      <p id="search-basis-description" className="mt-2 text-sm text-zinc-400">Choose the profile to use for search keywords and match scores. We search your enabled job sources.</p>
      <fieldset disabled={searching} className="mt-5 space-y-3">
        <legend className="sr-only">Search using</legend>
        {([
          { value: "resume", label: "My resume", available: hasResume, detail: "Use your uploaded skills, experience and projects.", href: "/profile", action: "Upload a resume first" },
          { value: "linkedin", label: "My LinkedIn profile", available: hasLinkedIn, detail: "Read your connected account’s headline and career information.", href: "/plugins?open=linkedin", action: "Connect LinkedIn first" },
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
      {error && <p role="alert" className="mt-3 text-sm text-red-300">{error}</p>}
      <p role="status" className="mt-3 text-xs text-zinc-400">{searching ? "Reading your selected profile and finding jobs…" : "Your uploaded resume stays unchanged."}</p>
      <div className="mt-5 flex justify-end gap-2">
        <button type="button" disabled={searching} onClick={onClose} className="rounded-lg border border-white/10 px-4 py-2 text-sm disabled:opacity-40">Cancel</button>
        <button type="button" disabled={!basis || searching} onClick={() => basis && onSearch(basis)}
          className="rounded-lg bg-white px-4 py-2 text-sm font-semibold text-black disabled:opacity-40">{searching ? "Searching…" : "Find matching jobs"}</button>
      </div>
    </dialog>
  );
}
