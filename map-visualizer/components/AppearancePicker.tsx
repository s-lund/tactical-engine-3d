"use client";

import { useEffect, useState } from 'react';
import { fetchAppearances } from '@/lib/api';
import type { CharacterDraft } from '@/lib/frame';
import type { UnitKind } from '@/lib/types';

export function AppearancePicker({ draft, suggested, onChange }: {
  draft: CharacterDraft; suggested?: UnitKind; onChange: (patch: Partial<CharacterDraft>) => void;
}) {
  const [rows, setRows] = useState<Awaited<ReturnType<typeof fetchAppearances>>>([]);
  const [error, setError] = useState('');
  const [retry, setRetry] = useState(0);
  useEffect(() => {
    let active = true;
    fetchAppearances().then((items) => { if (active) { setRows(items); setError(''); } })
      .catch(() => { if (active) setError('Could not load appearances. Your suggested art is still available.'); });
    return () => { active = false; };
  }, [retry]);
  const chosen = rows.find((row) => row.kind === (draft.appearance_kind ?? suggested));
  const prompt = `${draft.name || 'Hero'}, ${draft.lineage || draft.species_id} ${draft.class_id}. Describe hair, face, clothing, palette, and visible gear here. Preserve the game’s existing grimdark style.`;
  return <section aria-label="Character appearance" className="space-y-3 rounded border border-zinc-600 p-3">
    <h3 className="font-semibold text-amber-200">Appearance</h3>
    <label className="block">Indexed art
      <select value={draft.appearance_kind ?? ''} onChange={(e) => onChange({ appearance_kind: (e.target.value || null) as UnitKind | null })}>
        <option value="">Suggested for your species and class</option>
        {rows.map((row) => <option key={row.kind} value={row.kind}>{row.label}</option>)}
      </select>
    </label>
    {error && <p role="alert">{error} <button type="button" className="underline" onClick={() => setRetry((n) => n + 1)}>Retry</button></p>}
    {chosen && <div><div role="img" aria-label={`${chosen.label}, idle South preview`} className="h-40 w-40 rounded bg-black"
      style={{ backgroundImage: `url("${chosen.idle_url}")`, backgroundSize: '800% 100%', backgroundPosition: 'left center' }} />
      <p className="text-xs text-zinc-400">Idle South preview. Pictured gear does not change your equipped items or stats.</p></div>}
    <label className="flex items-center gap-2"><input type="checkbox" checked={draft.art_prompt != null}
      onChange={(e) => onChange({ art_prompt: e.target.checked ? prompt : undefined })} />Request custom art</label>
    {draft.art_prompt != null && <>
      <label className="block">Appearance request<textarea className="mt-1 w-full rounded border border-zinc-600 bg-zinc-900 p-2" rows={4} maxLength={4000}
        value={draft.art_prompt} onChange={(e) => onChange({ art_prompt: e.target.value })} /></label>
      <p className="text-xs text-zinc-300">Saved with your character. Ask the agent to create a South preview from this request. Approve it before the remaining directions, combat poses and portrait are generated. Your chosen indexed art stays active until the new set is checked and bound.</p>
    </>}
  </section>;
}
