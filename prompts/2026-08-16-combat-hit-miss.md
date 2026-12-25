# Combat hit / miss / defend (2026-08-16)

Core prompt used to lock the slice:

- Battle Brothers readability, not the full BB sim: same attack pose on hit or miss; sound tells the difference; one defend pose for any miss; hit pose on a connect.
- One held 8-dir pose per action (attack / defend / hit), same 2048×256 cell contract as idle. Not filmstrips.
- Attack costs half of `movement_max` (2.5 with MP 5). Unmoved unit can strike twice. Leftover MP can walk (attacks of opportunity later). If more than half MP is spent, no attack.
- `strike_tiles` from the backend so the floor shows where you can walk and still swing.
- Existing roster ships with idle + procedural fallback; asset-creation skill always produces the three combat sheets for new combatants. Backfill (2026-08-16): compact planted combat poses; goblins `--target-height 168`; spear West attack and North hit had to be regenerated so the opaque bbox stayed in cell.
