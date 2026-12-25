"use client";

import { useRef, useState } from "react";
import type { SpellChoiceView, SpellSelection } from "@/lib/frame";
import { useModalDialog } from "@/lib/useModalDialog";
import { SpellPicker, spellSelectionComplete } from "./SpellPicker";

export function SpellChoicesPanel({ view, busy, error, onConfirm }: {
  view: SpellChoiceView; busy: boolean; error: string | null;
  onConfirm: (choice: SpellSelection) => void;
}) {
  const [open, setOpen] = useState(true);
  const [choice, setChoice] = useState(view.recommended);
  const dialogRef = useRef<HTMLDialogElement>(null);
  useModalDialog(dialogRef, open);
  if (!open) return <button className="absolute right-4 top-16 z-50 rounded border border-amber-500 bg-zinc-950 px-4 py-2 text-amber-100"
    onClick={() => setOpen(true)}>Choose spells — {view.name}</button>;
  return <dialog ref={dialogRef} aria-label={`Spell choices for ${view.name}`}
      onCancel={(event) => { event.preventDefault(); if (!busy) setOpen(false); }}
      className="fixed inset-0 m-auto max-h-[90dvh] w-[calc(100%-2rem)] max-w-2xl overflow-y-auto rounded border border-amber-700 bg-zinc-950 p-5 text-zinc-100 backdrop:bg-black/70">
      <h2 className="mb-3 text-lg font-semibold">{view.name} — {view.warrior_options?.length && !(view.current?.warrior_cantrips?.length) ? "Choose Fighting Style cantrips" : view.context === "level" ? `Character level ${view.level}: spell choices` : "Prepare after resting"}</h2>
      {error && <p role="alert" className="mb-2 text-red-300">{error}</p>}
      <SpellPicker view={view} value={choice} onChange={setChoice} />
      <div className="mt-4 flex gap-3">
        <button disabled={busy || !spellSelectionComplete(view, choice)} onClick={() => onConfirm(choice)}
          className="rounded border border-amber-500 px-4 py-2 disabled:opacity-40">Confirm choices</button>
        <button disabled={busy} onClick={() => setOpen(false)} className="rounded border border-zinc-600 px-4 py-2">Cancel</button>
      </div>
  </dialog>;
}
