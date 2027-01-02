"use client";

import type { EquipmentRow, LootSource } from '@/lib/equipment';

const slots = ['head', 'neck', 'cloak', 'armor', 'hands', 'belt', 'boots', 'ring_left', 'ring_right'];
const label = (s: string) => s.replaceAll('_', ' ');
const button = 'rounded border border-zinc-600 px-2 py-1 text-xs disabled:opacity-40';

export function EquipmentPanel({ rows, loot, busy, onAction }: {
  rows: EquipmentRow[]; loot: LootSource[]; busy: boolean; onAction: (id: string) => void;
}) {
  return <details className="max-sm:ml-20 rounded border border-zinc-600 bg-zinc-950/95 p-3 text-sm text-zinc-100">
    <summary className="cursor-pointer">Equipment & loot{loot.length ? ` · ${loot.length} source(s)` : ''}</summary>
    {loot.map(source => <section key={source.id} className="mt-3 border-t border-zinc-700 pt-2">
      <h3>{source.label}</h3>
      <p className="text-xs text-zinc-400">Optional pickup. Items too heavy remain here.</p>
      <button className={button} disabled={busy || !rows.some(r => r.can_manage)} onClick={() => onAction(`gear:loot:${source.id}:*`)}>Collect what we can carry</button>
      {source.items.map(i => <div key={i.id} className="mt-1 flex items-center justify-between gap-2">
        <span>{i.name} ×{i.qty} · {i.weight} lb each</span>
        <button className={button} disabled={busy || !rows.some(r => r.can_manage)} onClick={() => onAction(`gear:loot:${source.id}:${i.id}`)}>Take</button>
      </div>)}
    </section>)}
    {!rows.length && <p className="mt-2">Create a saved party to manage personal equipment.</p>}
    {rows.map(row => <details key={row.id} className="mt-3 border-t border-zinc-700 pt-2">
      <summary className="cursor-pointer">{row.name} · {(Math.round(row.weight * 10) / 10).toFixed(1)} / {row.capacity} lb</summary>
      {row.armor_class !== undefined && <p className="mt-1 text-xs text-amber-200">AC {row.armor_class} · {row.attack_name}</p>}
      {!!row.armor_warnings?.length && <ul className="mt-1 space-y-0.5 rounded border border-amber-700/70 bg-amber-950/60 px-2 py-1 text-xs text-amber-200">
        {row.armor_warnings.map((warning, idx) => <li key={idx}>{warning}</li>)}
      </ul>}
      {row.armor_timing_note && <p className="mt-1 text-[11px] text-zinc-400">{row.armor_timing_note}</p>}
      <div className="mt-2 grid grid-cols-2 gap-2">
        {slots.map(slot => <label key={slot} className="capitalize">{label(slot)}
          <select aria-label={`${row.name} ${label(slot)}`} className="block w-full rounded bg-zinc-800 p-1 text-xs" disabled={busy || !row.can_manage}
            value={String(row.equipped[slot] ?? '-')}
            onChange={e => onAction(`gear:equip:${row.id}:${slot}:${e.target.value}`)}>
            <option value="-">Empty</option>{row.options[slot]?.map(o => <option key={o.id} value={o.id}>{o.name}</option>)}
          </select>
        </label>)}
      </div>
      {row.equipped.weapon_sets.map((set, index) => <section key={index} className="mt-3 rounded border border-zinc-700 p-2">
        <div className="flex justify-between"><span>Weapon set {index + 1}{row.equipped.active_set === index ? ' · Active' : ''}</span>
          {row.equipped.active_set !== index && <button disabled={busy || !row.can_switch} className={button}
            onClick={() => onAction(`gear:switch:${row.id}:${index}`)}>Switch</button>}</div>
        {(['main_hand', 'off_hand'] as const).map(hand => <label key={hand} className="mt-1 block capitalize">{label(hand)}
          <select aria-label={`${row.name} set ${index+1} ${label(hand)}`} className="ml-2 max-w-full rounded bg-zinc-800 p-1 text-xs"
            disabled={busy || !row.can_manage} value={set[hand] ?? '-'} onChange={e => onAction(`gear:equip:${row.id}:${hand}:${e.target.value}:${index}`)}>
            <option value="-">Empty</option>{row.options[hand]?.map(o => <option key={o.id} value={o.id}>{o.name}</option>)}
          </select>
        </label>)}
      </section>)}
      <p className="mt-1 text-xs text-zinc-400">{row.switch_note}</p>
      {!!row.cargo?.length && <p className="mt-2 text-xs text-zinc-400">Shared supplies carried: {row.cargo.join(', ')}</p>}
      <details className="mt-2"><summary className="cursor-pointer">Carried items</summary>
        {row.carried.map((item, index) => <div key={`${item.id}-${index}`} className="mt-2 border-t border-zinc-800 pt-1">
          <p>{item.name} ×{item.qty} · {item.weight * item.qty} lb</p>
          <button disabled={busy || !row.can_manage} className={button} onClick={() => onAction(`gear:drop:${row.id}:${item.id}`)}>Leave one here</button>
          <select aria-label={`Transfer ${item.name} from ${row.name}`} value="" disabled={busy || !row.can_manage} className="ml-1 max-w-full bg-zinc-800 text-xs"
            onChange={e => onAction(`gear:transfer:${row.id}:${item.id}:${e.target.value}`)}>
            <option value="">Give one to…</option>{rows.filter(r => r.id !== row.id).map(r => <option key={r.id} value={r.id}>{r.name}</option>)}
          </select>
        </div>)}
      </details>
    </details>)}
  </details>;
}
