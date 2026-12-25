# SRD 5.2 sheets, d20, and Action

## Decisions (user 2026-08-21)

- Heroes: level 1 Fighter / Wizard / Cleric, Standard Array by Class + background ASI.
- HUD: show both `d20+X vs AC Y` and the derived hit percent (the old “percent vs modifier” question).
- Shaman: no Shaman class in SRD 5.2. Goblin Warrior body, WIS 14, Druid cantrip Starry Wisp.
- Attack spends the Action; Speed is separate (6 squares from 30 ft). Diagonal cost still 1.5.

## Hitchance HUD

5e does not roll a percentile. The engine still publishes `hit_chance` as “how many d20 faces hit,” and the HUD prints the actual test so both readouts stay in sync with backend math.

## VFX gap

Fire Bolt and Starry Wisp share `mage_bolt`. Area/column spells need new playback kinds and sheets — see `PLAN.md` spell table.
