"use client";

import { FrameButton, FrameShell } from "@/components/FrameShell";
import type { SaveSummary } from "@/lib/frame";
import type { ReactNode } from "react";

interface LoadGameProps {
  saves: SaveSummary[];
  busy: boolean;
  error: string | null;
  onBack: () => void;
  onLoad: (saveId: string) => void;
  campaigns?: ReactNode;
}

export function LoadGame({
  saves,
  busy,
  error,
  onBack,
  onLoad,
  campaigns,
}: LoadGameProps) {
  return (
    <FrameShell title="Load game" onBack={onBack}>
      <p className="mb-4 text-sm text-zinc-400">Older adventures resume as independent party branches. Legacy saves are imported into a saved party, leaving their originals intact.</p>
      {error ? <p className="mb-3 text-sm text-red-300">{error}</p> : null}
      {campaigns}
      {saves.length === 0 ? (campaigns ? null : <p className="text-zinc-400">No saved games.</p>) : (
        <div className="flex flex-col gap-2">
          {saves.map((save) => (
            save.unavailable_reason ? (
              <div key={save.id} className="rounded border border-amber-900 bg-zinc-950 px-4 py-3 text-sm">
                <p className="break-all font-medium text-zinc-200">Unavailable save: {save.title}</p>
                <p className="mt-1 break-words text-amber-200">{save.unavailable_reason}</p>
                <p className="mt-1 text-xs text-zinc-400">Restore a known-good backup, or use the engine version that created this save.</p>
              </div>
            ) : (
            <FrameButton
              key={save.id}
              disabled={busy}
              onClick={() => onLoad(save.id)}
              primary
            >
              {save.title}
              {save.party_name && <span className="block text-xs text-amber-200">{save.party_name}</span>}
              <span className="mt-1 block text-xs font-normal text-zinc-400">
                {save.scenario_title}
                {save.party_names.length
                  ? ` · ${save.party_names.join(", ")}`
                  : ""}
                {save.updated_at ? ` · ${save.updated_at}` : ""}
              </span>
            </FrameButton>
            )
          ))}
        </div>
      )}
    </FrameShell>
  );
}
