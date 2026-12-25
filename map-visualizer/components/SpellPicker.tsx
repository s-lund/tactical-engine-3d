"use client";

import { useState } from "react";
import type { SpellChoiceView, SpellSelection } from "@/lib/frame";

export function spellSelectionComplete(view: SpellChoiceView, choice: SpellSelection): boolean {
  return choice.cantrips.length === view.cantrip_count && choice.prepared.length === view.prepare_count
    && choice.spellbook.length === view.spellbook_count
    && (choice.savant?.length ?? 0) === (view.savant_count ?? 0)
    && (choice.land?.length ?? 0) === (view.land_options?.length ? 1 : 0)
    && (choice.warrior_cantrips?.length ?? 0) === (view.warrior_options?.length ? 2 : 0);
}

export function SpellPicker({ view, value, onChange, excludedIds = [] }: {
  view: SpellChoiceView; value: SpellSelection; onChange: (value: SpellSelection) => void;
  excludedIds?: string[];
}) {
  const excludedSet = new Set(excludedIds);
  const [tab, setTab] = useState<keyof SpellSelection>(
    view.warrior_options?.length && !(view.current?.warrior_cantrips?.length) ? "warrior_cantrips"
    : view.context === "level" && view.spellbook_count ? "spellbook"
    : view.context === "rest" ? "prepared" : view.cantrip_count ? "cantrips" : view.spellbook_count ? "spellbook" : "prepared");
  function toggle(field: keyof SpellSelection, id: string) {
    const values = value[field] ?? [];
    const picked = values.includes(id);
    const next = { ...value, [field]: picked ? values.filter((key) => key !== id) : [...values, id] };
    if ((field === "spellbook" || field === 'savant') && picked) next.prepared = next.prepared.filter((key) => key !== id);
    onChange(next);
  }
  function group(field: keyof SpellSelection, title: string, count: number) {
    if (!count) return null;
    const values = value[field] ?? [];
    const pool = view.options.filter((option) => field === 'savant' ? view.savant_options?.includes(option.id) && !value.spellbook.includes(option.id)
      : field === 'warrior_cantrips' ? view.warrior_options?.includes(option.id)
      : field === "cantrips" ? option.level === 0 && !view.warrior_options?.includes(option.id)
      : option.level > 0 && (field !== 'spellbook' || !value.savant?.includes(option.id))
        && (field !== 'prepared' || ![...(view.always_prepared ?? []), ...(view.land_spells?.[value.land?.[0] ?? ''] ?? []).map(spell => spell.id)].includes(option.id)));
    return <fieldset className="space-y-2" key={field}>
      <legend className="mb-2 font-semibold text-amber-100">{title} — {values.length}/{count}</legend>
      <div className="max-h-[45dvh] overflow-y-auto rounded border border-zinc-700 p-2">
        {pool.map((option) => {
          const checked = values.includes(option.id);
          const inMagicInitiate = !checked && excludedSet.has(option.id);
          const miConflict = checked && excludedSet.has(option.id);
          const outsideBook = field === "prepared" && view.spellbook_count > 0 && ![...value.spellbook, ...(value.savant ?? [])].includes(option.id);
          return <label key={option.id} className={`mb-2 flex items-start gap-2 rounded p-2 ${outsideBook || inMagicInitiate ? "opacity-50" : "hover:bg-zinc-800"}`}>
            <input type="checkbox" checked={checked} aria-label={`${title}: ${option.label}`}
              disabled={!view.editable_fields?.includes(field) || outsideBook || inMagicInitiate || (!checked && values.length >= count)}
              onChange={() => toggle(field, option.id)} className="mt-1" />
            <span><span className="text-zinc-100">{option.label}</span>
              {option.level > 0 && <span className="ml-2 text-xs text-zinc-400">Spell level {option.level}</span>}
              <span className="block text-xs text-zinc-400">{option.description}</span>
              {option.limitation && <span className="block text-xs text-amber-300">Currently unavailable in combat: {option.limitation}</span>}
              {inMagicInitiate && <span className="block text-xs text-amber-200">Already chosen via Magic Initiate.</span>}
              {miConflict && <span className="block text-xs text-amber-300">Conflicts with Magic Initiate — uncheck to replace.</span>}
              {outsideBook && <span className="block text-xs">Add to your spellbook first.</span>}
            </span>
          </label>;
        })}
      </div>
    </fieldset>;
  }
  return <div className="space-y-4 text-sm text-zinc-300">
    {!!view.always_prepared?.length && <p>Always prepared in addition to your choices: {view.always_prepared.map(id => id.replaceAll('_', ' ')).join(', ')}.</p>}
    {view.always_prepared_options?.filter(option => option.limitation).map(option =>
      <p key={option.id} className="text-xs text-amber-300">{option.label}: {option.limitation}</p>)}
    {!!view.land_options?.length && <label className="block">Circle of the Land
      <select aria-label="Circle of the Land" value={value.land?.[0] ?? ''} disabled={!view.editable_fields.includes('land')}
        onChange={event => onChange({...value, land: [event.target.value], prepared: value.prepared.filter(id => !view.land_spells?.[event.target.value]?.some(spell => spell.id === id))})} className="ml-3 rounded border border-zinc-600 bg-zinc-900 p-2">
        <option value="" disabled>Choose land</option>
        {view.land_options.map(land => <option key={land} value={land}>{land}</option>)}
      </select>
    </label>}
    {value.land?.[0] && <ul className="list-disc pl-5">{view.land_spells?.[value.land[0]]?.map(option =>
      <li key={option.id}>{option.label}{option.limitation && <span className="block text-xs text-amber-300">{option.limitation}</span>}</li>)}</ul>}
    {(view.cantrip_count > 0 || view.prepare_count > 0) && <p>{view.rules}</p>}
    {!view.cantrip_count && !view.prepare_count && <p>This class does not select spells.</p>}
    <div className="flex flex-wrap gap-2" role="group" aria-label="Spell lists">
      {([['cantrips', 'Cantrips', view.cantrip_count], ['spellbook', 'Spellbook', view.spellbook_count],
        ['prepared', 'Prepared spells', view.prepare_count], ['savant', 'Evocation Savant', view.savant_count ?? 0],
        ['warrior_cantrips', 'Fighting Style cantrips', view.warrior_options?.length ? 2 : 0]] as const).filter(([, , count]) => count > 0).map(([field, title, count]) =>
        <button type="button" key={field} aria-pressed={tab === field} onClick={() => setTab(field)}
          className={`rounded border px-3 py-2 ${tab === field ? 'border-amber-500 text-amber-100' : 'border-zinc-600'}`}>{title} {value[field]?.length ?? 0}/{count}</button>)}
    </div>
    {(view.cantrip_count > 0 || view.prepare_count > 0) && <p className="text-xs text-zinc-400">Uncheck a selected spell to replace it. Review each list before continuing.</p>}
    {view.context === "creation" && view.options.some((option) => option.limitation &&
      [...view.recommended.cantrips, ...view.recommended.prepared].includes(option.id)) &&
      <p className="text-xs text-amber-200">This class has fewer fully supported spells than required choices. Recommendations include unfinished spells after the supported ones; their limitations are listed below.</p>}
    {tab === "cantrips" && group("cantrips", "Cantrips", view.cantrip_count)}
    {tab === "spellbook" && group("spellbook", "Spellbook", view.spellbook_count)}
    {tab === "prepared" && group("prepared", "Prepared spells", view.prepare_count)}
    {tab === 'savant' && group('savant', 'Evocation Savant', view.savant_count ?? 0)}
    {tab === 'warrior_cantrips' && group('warrior_cantrips', 'Fighting Style cantrips', view.warrior_options?.length ? 2 : 0)}
    {(view.cantrip_count > 0 || view.prepare_count > 0) &&
      <button type="button" className="rounded border border-zinc-600 px-3 py-1" onClick={() => onChange(view.recommended)}>Use recommended choices</button>}
  </div>;
}
