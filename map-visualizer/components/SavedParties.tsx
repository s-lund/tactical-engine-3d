"use client";

import { useState } from "react";
import { FrameButton, FrameShell } from "./FrameShell";
import { CharacterSummary, characterLabel } from "./CharacterSummary";
import type { SavedParty, ScenarioView } from "@/lib/frame";

function PartyCard({ party, scenarios, busy, onResume, onDepart, onRename }: {
  party: SavedParty; scenarios: ScenarioView[]; busy: boolean;
  onResume: (saveId: string) => void; onDepart: (party: SavedParty, scenario: string) => void;
  onRename: (party: SavedParty, name: string) => void;
}) {
  const [destination, setDestination] = useState("");
  const [name, setName] = useState(party.name);
  const gold = Math.floor(party.money_cp / 100);
  const silver = Math.floor((party.money_cp % 100) / 10);
  return <article className="rounded-lg border border-amber-900 bg-zinc-950 p-4">
    <h2 className="text-xl font-semibold text-amber-100">{party.name}</h2>
    <p className="mt-1 text-sm text-zinc-300">Shared purse: {gold} gp · {silver} sp · {party.money_cp % 10} cp</p>
    <div className="my-3 space-y-2">{party.members.map((hero) => <details key={hero.id} className="rounded border border-zinc-700 px-3 py-2 text-sm text-zinc-300">
      <summary className="cursor-pointer">{hero.name} · {characterLabel(hero.class_id)} · Level {hero.class_level ?? 1} · {hero.xp ?? 0} XP · {hero.hp}/{hero.hp_max} HP</summary>
      <div className="mt-3"><CharacterSummary hero={hero} showCoins={false} /></div>
    </details>)}</div>
    <p className="text-sm text-zinc-300">Shared supplies: {Object.entries(party.inventory).filter(([, count]) => count > 0).map(([id, count]) => `${party.item_names[id] ?? characterLabel(id)} ×${count}`).join(", ") || "None yet"}</p>
    {!!party.inventory["item.wand"] && <p className="mt-1 text-xs text-zinc-400">Wand charges remaining: {party.wand_charges}</p>}
    {party.adventure_history.length > 0 && <p className="mt-2 text-xs text-zinc-400">Adventures: {party.adventure_history.map((id) => scenarios.find((scenario) => scenario.id === id)?.title ?? characterLabel(id)).join(" → ")}</p>}
    <div className="mt-4 flex flex-col gap-2">
      {party.active_save_id && <FrameButton disabled={busy} primary onClick={() => onResume(party.active_save_id!)}>Resume {party.name}</FrameButton>}
      <label className="text-sm text-zinc-300">Next adventure for {party.name}
        <select className="mt-1 w-full rounded border border-zinc-600 bg-zinc-900 px-3 py-2" value={destination} onChange={(event) => setDestination(event.target.value)}>
          <option value="">Choose an adventure</option>
          {scenarios.filter((scenario) => scenario.kind === "adventure" && scenario.playable).map((scenario) => <option key={scenario.id} value={scenario.id}>{scenario.title}</option>)}
        </select>
      </label>
      <p className="text-xs text-zinc-400">{destination === "blackmarsh_opening"
        ? "Start a separate Blackmarsh expedition with a copy of this party. Resume it from Load game. HP and spent resources carry over; the original party stays saved."
        : "Carry XP, coins, gear and remaining resources. The previous adventure stays saved. Departure does not restore HP or spell slots."}</p>
      <FrameButton disabled={busy || !destination} onClick={() => onDepart(party, destination)}>Start adventure with {party.name}</FrameButton>
    </div>
    <details className="mt-3 text-sm text-zinc-400"><summary className="cursor-pointer">Rename party</summary>
      <label className="mt-2 block">New name for {party.name}<input maxLength={80} value={name} onChange={(event) => setName(event.target.value)} className="my-2 w-full rounded border border-zinc-600 bg-zinc-900 p-2 text-zinc-100" /></label>
      <FrameButton disabled={busy || !name.trim() || name === party.name} onClick={() => onRename(party, name)}>Save name</FrameButton>
    </details>
  </article>;
}

export function SavedParties({ parties, scenarios, busy, error, onBack, onCreate, onResume, onDepart, onRename }: {
  parties: SavedParty[]; scenarios: ScenarioView[]; busy: boolean; error: string | null;
  onBack: () => void; onCreate: () => void; onResume: (saveId: string) => void;
  onDepart: (party: SavedParty, scenario: string) => void; onRename: (party: SavedParty, name: string) => void;
}) {
  return <FrameShell title="Saved parties" onBack={onBack}>
    <p className="mb-4 text-sm text-zinc-400">Keep the same heroes and supplies across adventures. Loading an older adventure creates a separate party branch.</p>
    {error && <p role="alert" className="mb-3 text-red-300">{error}</p>}
    <div className="space-y-4">{parties.map((party) => <PartyCard key={`${party.id}:${party.name}`} party={party} scenarios={scenarios} busy={busy} onResume={onResume} onDepart={onDepart} onRename={onRename} />)}
      {!parties.length && <p className="text-zinc-400">No saved parties yet. Choose heroes and give their party a name.</p>}
      <FrameButton disabled={busy} primary onClick={onCreate}>Create a party</FrameButton>
    </div>
  </FrameShell>;
}
