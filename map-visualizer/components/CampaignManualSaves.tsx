"use client";

import { useState } from "react";
import { FrameButton, FrameShell } from "./FrameShell";
import type { CampaignManualSave } from "@/lib/campaign";

export function CampaignSaveGame({ busy, error, onBack, onSave }: {
  busy: boolean; error: string | null; onBack: () => void;
  onSave: (name: string) => Promise<boolean>;
}) {
  const [name, setName] = useState("");
  const [saved, setSaved] = useState<string | null>(null);
  async function submit() {
    if (busy || !name.trim()) return;
    setSaved(null);
    if (await onSave(name.trim())) setSaved(name.trim());
  }
  return <FrameShell title="Save game" onBack={busy ? undefined : onBack}>
    <p className="mb-4 text-sm text-zinc-400">Save this point in your Blackmarsh expedition, including combat. Autosaves will not overwrite it.</p>
    <form onSubmit={(event) => { event.preventDefault(); void submit(); }} className="space-y-3">
      <label className="block text-sm text-zinc-200" htmlFor="campaign-save-name">Save name</label>
      <input id="campaign-save-name" value={name} maxLength={80} disabled={busy}
        onChange={(event) => { setName(event.target.value); setSaved(null); }}
        className="w-full rounded border border-zinc-600 bg-zinc-950 px-3 py-2 text-zinc-100" />
      <FrameButton disabled={busy || !name.trim()} onClick={() => { void submit(); }} primary>{busy ? "Saving…" : "Save"}</FrameButton>
    </form>
    {error && <p role="alert" className="mt-3 text-sm text-red-300">{error}</p>}
    {saved && <p role="status" className="mt-3 text-sm text-emerald-300">Saved “{saved}”. Find it in Load game → Blackmarsh manual saves.</p>}
  </FrameShell>;
}

export function CampaignManualSaves({ rows, busy, onLoad, onLoadPrecombat }: {
  rows: CampaignManualSave[];
  busy: boolean;
  onLoad: (id: string) => void;
  onLoadPrecombat?: (id: string) => void;
}) {
  if (!rows.length) return null;
  return <section aria-label="Blackmarsh manual saves" className="mb-6 space-y-3">
    <h2 className="text-lg text-amber-100">Blackmarsh manual saves</h2>
    <p className="text-sm text-zinc-400">Loading opens a separate expedition at the saved point. This save and your other expeditions stay available.</p>
    {rows.map(row => {
      const hasMeta = Boolean(row.party_name || row.location || row.created_at);
      const canLoad = row.can_load !== false && !row.unavailable_reason;
      const canLoadPrecombat = Boolean(row.can_load_precombat && onLoadPrecombat);
      return <article key={row.id} className="rounded border border-amber-900 bg-stone-950 p-3">
        <h3 className="break-words font-semibold text-amber-100">{row.name}</h3>
        {row.unavailable_reason && <p role="alert" className="mt-1 text-sm text-amber-200">{row.unavailable_reason}</p>}
        {hasMeta && (!row.unavailable_reason || canLoadPrecombat) && <>
          <p className="my-2 text-sm text-stone-300">{row.party_name} · {row.location} · {row.mode === "combat" ? "Combat" : row.mode === "defeated" ? "Defeat" : "Exploration"}</p>
          <p className="mb-2 text-xs text-stone-400">{new Date(row.created_at).toLocaleString()}</p>
        </>}
        {canLoad && <FrameButton disabled={busy} onClick={() => onLoad(row.id)}>Load {row.name}</FrameButton>}
        {canLoadPrecombat && <div className="mt-2">
          <p className="mb-2 text-sm text-stone-300">Return to the moment before this fight. The original save stays available.</p>
          <FrameButton disabled={busy} onClick={() => onLoadPrecombat?.(row.id)}>Load before this fight</FrameButton>
        </div>}
      </article>;
    })}
  </section>;
}
