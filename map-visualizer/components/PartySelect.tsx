"use client";

import { FrameButton, FrameShell } from "@/components/FrameShell";
import type { CharacterRecord } from "@/lib/frame";
import { CharacterSummary, characterLabel } from "@/components/CharacterSummary";

interface PartySelectProps {
  characters: CharacterRecord[];
  selectedIds: string[];
  busy: boolean;
  error: string | null;
  onBack: () => void;
  onToggle: (characterId: string) => void;
  onCreate: () => void;
  onStart: () => void;
  partyName?: string;
  onNameChange?: (name: string) => void;
  startLabel?: string;
}

export function PartySelect({
  characters,
  selectedIds,
  busy,
  error,
  onBack,
  onToggle,
  onCreate,
  onStart,
  partyName,
  onNameChange,
  startLabel = "Start",
}: PartySelectProps) {
  return (
    <FrameShell title="Party" onBack={onBack}>
      <p className="mb-3 text-sm text-zinc-400">
        Choose 1–4 heroes. Create a new character if the roster is empty.
      </p>
      {onNameChange && <label className="mb-4 block text-sm text-zinc-300">Party name
        <input value={partyName ?? ""} maxLength={80} onChange={(event) => onNameChange(event.target.value)}
          placeholder="The Wayfarers" className="mt-1 block w-full rounded border border-zinc-600 bg-zinc-900 px-3 py-2 text-zinc-100" />
        <span className="mt-2 block text-xs text-zinc-400">Your party keeps independent copies of these heroes. Starting coins are pooled; XP, equipment and supplies travel with this party.</span>
      </label>}
      {error ? <p className="mb-3 text-sm text-red-300">{error}</p> : null}
      <div className="flex flex-col gap-2">
        {characters.map((hero) => {
          const on = selectedIds.includes(hero.id);
          return (
            <div key={hero.id} className="space-y-1">
            <FrameButton
              disabled={busy}
              onClick={() => onToggle(hero.id)}
              primary={on}
            >
              {on ? "✓ " : ""}
              {hero.name}
              <span className="mt-1 block text-xs font-normal text-zinc-400">
                {characterLabel(hero.species_id)} {characterLabel(hero.class_id)} · {characterLabel(hero.background_id ?? "")} · {hero.hp}/{hero.hp_max} HP
              </span>
            </FrameButton>
            <details className="rounded border border-zinc-700 px-3 py-2 text-sm text-zinc-300"><summary className="cursor-pointer">Review {hero.name}</summary><div className="mt-3"><CharacterSummary hero={hero} /></div></details>
            </div>
          );
        })}
        <FrameButton onClick={onCreate}>Create character</FrameButton>
        <FrameButton
          onClick={onStart}
          disabled={busy || selectedIds.length === 0 || (!!onNameChange && !partyName?.trim())}
          primary
        >
          {startLabel}
        </FrameButton>
      </div>
    </FrameShell>
  );
}
