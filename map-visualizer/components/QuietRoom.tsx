"use client";

import { useEffect, useRef, useState } from "react";
import { BattleScene } from "@/components/BattleScene";
import { CombatDecision } from "@/components/CombatDecision";
import { fetchQuietMovement } from "@/lib/api";
import type { CampaignIntent, CampaignView, QuietMoveAction, QuietMovementView, QuietMoveTarget } from "@/lib/campaign";
import { activePlayback, type MoveStop } from "@/lib/types";

const button = "rounded border border-stone-500 px-3 py-2 hover:bg-stone-800 disabled:opacity-40";

function movementLayer(target: QuietMoveTarget) {
  return target.kind === "flight" ? `Fly · ${target.height_feet} ft` : `Walk · ${target.support_feet} ft`;
}

export function QuietRoom({ campaign, initial, initialHero, initialAction, busy, error, rotationSteps, onIntent, onClose, onRotate }: {
  campaign: CampaignView;
  initial: QuietMovementView | null;
  initialHero?: string;
  initialAction?: string;
  busy: boolean;
  error: string | null;
  rotationSteps: number;
  onIntent: (intent: CampaignIntent) => void;
  onClose: () => void;
  onRotate: (steps: number) => void;
}) {
  const [hero, setHero] = useState(initial?.hero ?? initialHero ?? campaign.party[0]?.unit.id ?? "");
  const [layer, setLayer] = useState("");
  const [tile, setTile] = useState<{ x: number; y: number } | null>(null);
  const [preview, setPreview] = useState<{ key: string; view: QuietMovementView | null; error: string | null } | null>(null);
  const [confirmation, setConfirmation] = useState<{ key: string; text: string; intent: CampaignIntent } | null>(null);
  const requested = useRef<{ key: string; result: Promise<QuietMovementView | null> } | null>(null);
  const stopRef = useRef<MoveStop | null>(null);
  const submitted = useRef<string | null>(null);
  const { id, revision } = campaign;
  const needsPreview = !!hero && !initial?.pending && hero !== initial?.hero;
  const key = `${id}:${revision}:${hero}`;

  useEffect(() => {
    if (!needsPreview) return;
    let current = true;
    if (requested.current?.key !== key) {
      requested.current = { key, result: fetchQuietMovement(id, hero) };
    }
    requested.current.result.then(
      view => { if (current) setPreview({ key, view, error: null }); },
      err => { if (current) setPreview({ key, view: null,
        error: err instanceof Error ? err.message : "Could not open the room map." }); },
    );
    return () => { current = false; };
  }, [id, hero, key, needsPreview]);

  const currentPreview = preview?.key === key ? preview : null;
  const view = needsPreview ? currentPreview?.view : initial;
  const game = view?.game ?? initial?.game ?? null;
  const pending = view?.pending;
  const playback = activePlayback(game);
  const decision = game?.pending_decision;
  const layers = [...new Set(view?.destinations.map(row => movementLayer(row.target)))];
  const selectedLayer = layers.includes(layer) ? layer : layers[0];
  const destinations = view?.destinations.filter(row => movementLayer(row.target) === selectedLayer) ?? [];
  const destination = tile && destinations.find(row => row.target.x === tile.x && row.target.y === tile.y);
  const warning = confirmation?.key === key ? confirmation : null;
  const actions = new Map(campaign.view.actions.map(action => [action.id, action]));
  const attacks = (view?.object_attacks ?? []).filter(attack => actions.has(attack.action)
    && (!initialAction || attack.action === initialAction));

  function continueMove(action: QuietMoveAction, retry = false) {
    if (!pending || !game) return;
    const event = `${pending.transaction_id}:${pending.movement_revision}`;
    if (!retry && submitted.current === event) return;
    submitted.current = event;
    onIntent({ type: "quiet_move_continue", transaction_id: pending.transaction_id,
      movement_revision: pending.movement_revision, action,
      playback_id: playback?.id, playback_epoch: game.playback_epoch });
  }

  function settle(retry = false) {
    if (playback) continueMove({ type: playback.kind === "move" ? "settle_move" : "settle_combat" }, retry);
  }

  function cancel() {
    if (playback?.kind !== "move" || !playback.cancellable) return;
    const stop: MoveStop | undefined = stopRef.current?.playback_id === playback.id
      ? stopRef.current : playback.path[0] && { ...playback.path[0], height_feet: playback.altitudes_feet?.[0] };
    if (!stop) return;
    const { x, y } = stop;
    if (playback.height_cancel_required) {
      const height = stop.height_feet;
      if (height != null) continueMove({ type: "flight_cancel", stop: { kind: "flight", x, y, height_feet: height } }, !!error);
    } else continueMove({ type: "cancel_move", stop: { x, y } }, !!error);
  }

  if (!game) {
    return <main className="space-y-3 p-4 text-stone-100" aria-label="Room map">
      <button className={button} onClick={onClose}>Back to scene</button>
      {currentPreview?.error ? <p role="alert">{currentPreview.error}</p>
        : currentPreview ? <p role="status">The room map is unavailable.</p>
        : <p role="status">Loading destinations…</p>}
    </main>;
  }

  return <main className="relative h-dvh w-full overflow-hidden bg-zinc-950 text-stone-100">
    <div className="absolute inset-0">
      <BattleScene state={game} rotationSteps={rotationSteps} cancelStopRef={stopRef}
        movementTiles={destinations.map(row => row.target)} onPlaybackComplete={() => settle()}
        onTileClick={(x, y) => {
          if (!busy && !pending && !warning && destinations.some(row => row.target.x === x && row.target.y === y)) setTile({ x, y });
        }} />
    </div>
    <section aria-label="Room map" className="absolute left-3 right-3 top-3 z-20 max-w-lg space-y-2 rounded border border-stone-600 bg-stone-950/95 p-3 text-sm">
      <div className="flex flex-wrap items-center gap-2">
        <button className={button} disabled={busy || !!pending} onClick={onClose}>Back to scene</button>
        <button className={button} aria-label="Rotate left" onClick={() => onRotate((rotationSteps + 1) % 4)}>↶</button>
        <button className={button} aria-label="Rotate right" onClick={() => onRotate((rotationSteps + 3) % 4)}>↷</button>
        {playback?.kind === "move" && playback.cancellable && <button className={button} disabled={busy} onClick={cancel}>Stop moving</button>}
        {error && playback && <button className={button} disabled={busy} onClick={() => settle(true)}>Retry</button>}
      </div>
      {warning && !pending && <section className="space-y-2 border-t border-stone-700 pt-2" aria-label="Confirm attack">
        <p>{warning.text}</p>
        <div className="flex gap-2">
          <button className={button} disabled={busy} onClick={() => setConfirmation(null)}>Cancel</button>
          <button className={button} disabled={busy} onClick={() => {
            setConfirmation(null);
            onIntent(warning.intent);
          }}>Confirm attack</button>
        </div>
      </section>}
      {!pending && !warning && <div className="flex flex-wrap items-center gap-2">
        <select aria-label="Moving hero" className="rounded bg-stone-800 p-2" value={hero} disabled={busy}
          onChange={event => { setHero(event.target.value); setTile(null); }}>
          {(view?.heroes ?? initial?.heroes ?? []).map(id => <option key={id} value={id}>{campaign.party.find(row => row.unit.id === id)?.record.name ?? id}</option>)}
        </select>
        {layers.length > 0 && <select aria-label="Movement height" className="rounded bg-stone-800 p-2" value={selectedLayer} disabled={busy}
          onChange={event => { setLayer(event.target.value); setTile(null); }}>
          {layers.map(option => <option key={option}>{option}</option>)}
        </select>}
        {destination && <button className={button} disabled={busy}
          onClick={() => { setTile(null); onIntent({ type: "quiet_move_begin", hero, target: destination.target }); }}>
          Move · {destination.duration_rounds} {destination.duration_rounds === 1 ? "round" : "rounds"}
        </button>}
        {destination && destination.web_approaches?.map(approach => {
          const action = actions.get(approach.action);
          const targetName = game.units.find(unit => unit.id === approach.object_id)?.name;
          if (!action || !targetName) return null;
          return <button key={approach.object_id} className={button} disabled={busy}
            onClick={() => { setTile(null); onIntent({ type: "quiet_move_begin", hero,
              target: destination.target, web_approach: approach }); }}>
            {action.label.text} · {targetName}
          </button>;
        })}
        {attacks.map(attack => {
          const action = actions.get(attack.action);
          const target = game.units.find(unit => unit.id === attack.target);
          if (!action || !target) return null;
          const intent: CampaignIntent = { type: "object_round_begin", action: action.id,
            operation: attack.operation };
          return <button key={`${attack.action}:${attack.target}:${attack.operation.attack.kind}`}
            className={button} disabled={busy} onClick={() => {
              if (action.confirmation) setConfirmation({ key, text: action.confirmation.text,
                intent: { ...intent, confirmed: true } });
              else onIntent(intent);
            }}>{action.label.text} · {target.name} · {attack.label}</button>;
        })}
      </div>}
      {needsPreview && !currentPreview && <p role="status">Loading destinations…</p>}
      {(error || currentPreview?.error) && <p role="alert" className="text-red-300">{error || currentPreview?.error}</p>}
    </section>
    {pending && decision && <CombatDecision key={decision.id} state={game} decision={decision} busy={busy} error={error}
      onChoose={(option, allocations) => continueMove({ type: "decide", decision_id: decision.id, option_id: option, allocations }, !!error)} />}
  </main>;
}
