# Ranged combat and projectile playback (2026-08-16)

## Decision

Mage and goblin shaman shoot. Range is Chebyshev 6 (sandbox stand-in; later spell/weapon-dependent) plus part-visible LOS. Fighter/cleric/spear/club stay 1-hop melee. Hitchance is still the flat d100; cover (Battle Brothers vs XCOM) is an open PLAN item.

## LOS

`los.py` samples 5 points in the shooter tile and 5 in the target tile. A ray is blocked only if it hits the inner ~90% of an occluder cell, so a body on the edge of the line does not deny the shot. Occluders are occupied cells except the shooter, the target, and bushes. Trees and stones occlude. Empty occluder set is always visible.

The default oak north of the mage often blocks the first northbound volley. The mage may need to step aside before a shot this turn; leftover MP after a long detour can be 0.

## Playback

`CombatPlayback.delivery` is `melee` or `projectile`. Projectile specs are backend-owned (`origin`, `target`, `facing`, `miss_end`, `style` orb|missile, `asset`). The visualizer only interpolates. Miss overshoots one Chebyshev tile along the same vector (off-map allowed). HP still applies when the playback becomes current.

Orbs use a 4-frame 1024×256 strip, center pivot, chest-height Y, ignore camera yaw. Missile style is the same 8-dir `displayFrameIndex` as units; no archer sheet yet.

## Visualizer pitfall

`useLoader` for the orb sheet must live in its **own** `Suspense`. Sharing the unit billboard boundary blanks every figure while the projectile texture loads.

## AI

Shaman shoots if already in range+LOS. Otherwise `chase_to_shot` walks toward a tile that would have a legal shot, reserving attack cost when possible. Melee goblins still chase to adjacent.
