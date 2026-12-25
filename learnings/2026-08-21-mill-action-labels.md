# Mill explore action labels dumped IR via tokens

Date: 2026-08-21

## Player report

Mill Floor buttons read **Go stair_down to Grain Store** and **Go ladder to Mill Loft**. Schema, not English.

## Root cause

`WorldSession._available_actions` interpolated `exit_spec.via` into `WorldActionView.label` (`Go {via} to {dest.name}`). The visualizer only paints that string. Strongbox buttons similarly dumped `solution.method` (`key` / `force` / `pick`).

## Fix

Backend helper `_travel_label(via, dest_name)` maps via + IR location **name** to a short sentence. Action **ids** stay machine keys (`travel:loc.grain_store`). Unknown via falls back to `Go to {place}` and never inserts the token. Strongbox / solve / dialogue fallbacks also stay English.
