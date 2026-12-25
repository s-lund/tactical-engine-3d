"use client";

import { useRef, useState } from "react";
import type { LevelUpView, SpellSelection } from "@/lib/frame";
import { CharacterPortrait } from "./CharacterPortrait";
import type { UnitKind } from "@/lib/types";
import { useModalDialog } from "@/lib/useModalDialog";
import { SpellPicker, spellSelectionComplete } from "./SpellPicker";

const ORIGIN_MI_IDS = ["magic_initiate_origin_ability", "magic_initiate_origin_cantrips", "magic_initiate_origin_spell"] as const;

function formatChoiceOption(option: string): string {
  if (option.includes(" -> ")) {
    const [oldSpell, newSpell] = option.split(" -> ");
    return `${oldSpell.replaceAll("_", " ")} → ${newSpell.replaceAll("_", " ")}`;
  }
  return option.replaceAll("_", " ");
}

export function LevelUpPanel({ view, kind, busy, error, onClose, onConfirm }: {
  view: LevelUpView; kind: UnitKind; busy: boolean; error: string | null;
  onClose: () => void; onConfirm: (selection: SpellSelection | undefined, choices: Record<string, string[]>) => void;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [selection, setSelection] = useState(view.spells?.recommended);
  const [choices, setChoices] = useState<Record<string, string[]>>(() =>
    Object.fromEntries(
      (view.choices ?? [])
        .filter((group) => !(group.optional && group.recommended.length === 0))
        .map((group) => [group.id, group.recommended]),
    ),
  );
  const [step, setStep] = useState<"gains" | "choices">("gains");
  useModalDialog(dialog);
  const visibleGroups = (view.choices ?? []).filter((group) => !group.requires_option || choices.ability_score_improvement?.includes(group.requires_option));
  const miExcludedIds = visibleGroups
    .filter((group) => group.id.endsWith("_cantrips") || group.id.endsWith("_spell"))
    .flatMap((group) => choices[group.id] ?? []);
  const complete = (!view.spells || (!!selection && spellSelectionComplete(view.spells, selection)))
    && visibleGroups.every((group) => (group.optional && !choices[group.id]) || choices[group.id]?.length === group.count)
    && (view.target_level > view.current_level || visibleGroups.some((group) => !!choices[group.id]));
  const hasChoices = !!view.spells || (view.choices ?? []).length > 0;
  return <dialog ref={dialog} aria-label={`${view.target_level > view.current_level ? "Level up" : "Character choices for"} ${view.name}`}
    onCancel={(event) => { event.preventDefault(); if (!busy) onClose(); }}
    className="fixed inset-0 m-auto max-h-[90dvh] w-[calc(100%-2rem)] max-w-2xl overflow-y-auto rounded-xl border border-amber-700 bg-stone-950 p-6 text-stone-100 shadow-2xl backdrop:bg-black/75">
    <header className="mb-5 flex items-center gap-5">
      <div className="h-24 w-18 shrink-0 overflow-hidden rounded border border-amber-700"><CharacterPortrait kind={kind} name={view.name} /></div>
      <div><p className="text-xs uppercase tracking-widest text-amber-300">{view.ready ? view.target_level > view.current_level ? "Ready to advance" : "Available character choices" : "Character progression"}</p>
        <h2 className="mt-1 text-2xl font-semibold">{view.name}</h2>
        <p className="capitalize text-stone-300">{view.class_id} · Level {view.current_level}{view.ready && view.target_level > view.current_level ? ` → ${view.target_level}` : ""}</p>
        <p className="mt-1 text-xs text-stone-400">{view.xp} XP{view.next_level_xp !== null ? ` / ${view.next_level_xp} for the next level` : ""}</p>
      </div>
    </header>
    {error && <p role="alert" className="mb-4 rounded bg-red-950 p-3 text-red-200">{error}</p>}
    {view.ready && <nav aria-label="Level-up steps" className="mb-4 flex gap-2">
      <button onClick={() => setStep("gains")} aria-current={step === "gains" ? "step" : undefined} className="rounded border border-stone-600 px-3 py-2">1 · Review gains</button>
      {hasChoices && <button onClick={() => setStep("choices")} aria-current={step === "choices" ? "step" : undefined} className="rounded border border-stone-600 px-3 py-2">2 · Make choices</button>}
    </nav>}
    {step === "gains" ? <div className="space-y-3">
      {view.gains.map((gain) => <div key={gain} className="rounded border border-amber-900 bg-amber-950/25 px-4 py-3 text-amber-100">{gain}</div>)}
      {(view.limitations ?? []).map((limitation) => <p key={limitation} className="rounded border border-stone-700 p-3 text-sm text-stone-400">{limitation}</p>)}
      {view.ready && <p className="text-sm text-stone-400">Your gains apply together when you confirm. Spent resources stay spent; new capacity is added.</p>}
    </div> : <div className="space-y-5">
      {visibleGroups.map((group) => <fieldset key={group.id} className="rounded border border-stone-700 p-3">
        <legend className="px-2 text-amber-100">{group.label} · {choices[group.id]?.length ?? 0}/{group.count}</legend>
        {group.optional && <label className="mb-3 flex items-center gap-2 text-sm text-stone-300">
          <input type="checkbox" checked={!!choices[group.id]} onChange={(event) => setChoices((old) => {
            const next = { ...old };
            const linked = ORIGIN_MI_IDS.includes(group.id as (typeof ORIGIN_MI_IDS)[number])
              ? visibleGroups.filter((g) => ORIGIN_MI_IDS.includes(g.id as (typeof ORIGIN_MI_IDS)[number]))
              : [group];
            for (const target of linked) {
              if (event.target.checked) next[target.id] = target.recommended.length ? target.recommended : target.options.slice(0, target.count);
              else delete next[target.id];
            }
            return next;
          })} />Choose now (you can decide later)</label>}
        {(!group.optional || choices[group.id]) &&
        <div className="flex flex-wrap gap-3">{group.options.map((option) => <label key={option} className="flex items-center gap-2 capitalize">
          <input type={group.count === 1 ? "radio" : "checkbox"} name={group.id}
            checked={choices[group.id]?.includes(option) ?? false}
            disabled={group.count > 1 && !choices[group.id]?.includes(option) && (choices[group.id]?.length ?? 0) >= group.count}
            onChange={() => setChoices((old) => ({ ...old, [group.id]: group.count === 1 ? [option]
              : (old[group.id] ?? []).includes(option) ? old[group.id].filter((item) => item !== option) : [...(old[group.id] ?? []), option] }))} />
          {formatChoiceOption(option)}</label>)}</div>}
      </fieldset>)}
      {view.spells && selection && <SpellPicker view={view.spells} value={selection} excludedIds={miExcludedIds} onChange={setSelection} />}
    </div>}
    {view.reason && <p className="mt-4 text-sm text-amber-200">{view.reason}</p>}
    <footer className="sticky -bottom-6 mt-5 flex flex-wrap justify-end gap-3 border-t border-stone-800 bg-stone-950 py-4">
      <button disabled={busy} onClick={onClose} className="rounded border border-stone-600 px-4 py-2">{view.ready ? "Decide later" : "Close"}</button>
      {view.ready && step === "gains" && hasChoices ?
        <button onClick={() => setStep("choices")} className="rounded bg-amber-200 px-4 py-2 font-medium text-stone-950">Continue to choices</button> :
        view.ready && <button disabled={busy || !view.can_confirm || !complete} onClick={() => onConfirm(selection, Object.fromEntries(visibleGroups.filter((group) => choices[group.id]).map((group) => [group.id, choices[group.id]])))}
          className="rounded bg-amber-200 px-4 py-2 font-medium text-stone-950 disabled:opacity-40">{busy ? "Applying…" : view.target_level > view.current_level ? `Confirm level ${view.target_level}` : "Apply choices"}</button>}
    </footer>
  </dialog>;
}
