"use client";

import type { FlightMoveView, Unit } from '@/lib/types';

export function FlightMovement({ actor, moves, feet, height, disabled, onHeight, onMoveHere }: {
  actor: Unit; moves: FlightMoveView[]; feet: number; height: number | null;
  disabled: boolean; onHeight: (height: number | null) => void;
  onMoveHere: (move: FlightMoveView) => void;
}) {
  const heights = [...new Set(moves.map(move => move.height_feet))].sort((a, b) => a - b);
  const here = moves.find(move => move.x === actor.position.x && move.y === actor.position.y
    && move.height_feet === height);
  return <div className="flex flex-wrap items-center gap-2 text-xs text-sky-100" aria-label="Flight movement">
    <span>{actor.movement_mode === 'flight' ? 'Flying' : 'Standing'} at {feet} ft</span>
    <label className="flex items-center gap-2">Destination height
      <select aria-label="Destination height" value={height ?? ''} disabled={disabled}
        onChange={event => onHeight(event.target.value === '' ? null : Number(event.target.value))}
        className="rounded border border-sky-700 bg-zinc-950 px-2 py-1">
        <option value="">Choose a height</option>
        {heights.map(value => <option key={value} value={value}>{value} ft</option>)}
      </select>
    </label>
    {here && <button type="button" disabled={disabled} onClick={() => onMoveHere(here)}
      className="rounded border border-sky-700 px-2 py-1 disabled:opacity-50">
      {here.movement_mode === 'ground' ? 'Land here' : 'Move here'}
    </button>}
    {height != null && <span>Choose a highlighted tile.</span>}
  </div>;
}
