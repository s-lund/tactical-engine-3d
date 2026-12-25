# Ranged combat and projectiles (2026-08-16)

Implement ranged combat for mage and goblin shaman.

- Range: Chebyshev 6 (sandbox stand-in; later spell/weapon-dependent). Does not wrap around obstacles.
- LOS: part of the target tile visible from the shooter. Combatant units occlude unless a sample ray peeks around them. Bushes do not occlude. Trees and stones do.
- Cost/hitchance: same as melee (half max MP, flat d100). Cover (Battle Brothers vs XCOM) is an open PLAN question — do not implement now.
- Miss: defender plays defend when the shot reaches their tile; projectile overshoots one Chebyshev tile along the same world-XZ vector.
- Playback: backend-owned `delivery` melee|projectile plus `ProjectileSpec` (origin, target, facing, miss_end, style orb|missile). Visualizer interpolates only.
- v1 art: pulsing omnidirectional mage_bolt orb (4 frames). Missile 8-dir contract for later arrows.
- Shaman AI: shoot if in range+LOS; else walk toward a shooting tile. Other goblins stay melee.
- Do not invent frontend range/LOS. Keep the unit foot-pivot lock; projectiles may lift on world Y.
