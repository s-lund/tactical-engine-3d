# Level 6 spell closeout (TKT-116)

All 31 level 6 spells were compared with the class lists printed in Spell
Descriptions (`rules/SRD_CC_v5.2.pdf`), chosen in a real level 11 level-up, cast
from that selection, and reloaded. Warlocks choose theirs as Mystic Arcanum. The
class table had no differences. Rows marked implemented still hid wrong paths, as
at levels 4 and 5.

## Root causes

- **Truesight and feast benefits were loose condition strings.** Nothing owned
  them, so True Seeing cast in a fight and Heroes' Feast could leave traits behind
  or never grant them. `srd/spell_benefits.py` now derives granted traits from the
  running effect and records what it added, so a creature's own traits survive.
- **Heroes' Feast skipped the clock and stacked** (p. 140). It takes 10 minutes
  plus an hour, so it now advances 70 minutes through `_elapse`. It replaces an
  earlier feast and ends after 24 hours. The Blackmarsh district copy had the same
  faults and a false claim about Wisdom saves.
- **Freezing Sphere could not be held** (p. 134). The caster now fires it or keeps
  the globe for one minute. A held globe explodes where the caster stands.
- **Free casts paid for a slot in the district.** Mystic Arcanum and species casts
  spent a spell slot as well as their own use.
- **Previews disagreed with the cast.** Circle of Death previewed d6 instead of d8
  (p. 115), and Blade Barrier drew the wrong length.
- **Eyebite sleepers could not be woken** by a creature next to them (p. 129), and
  Irresistible Dance did not give attackers Advantage (p. 143).
- **Fabricate and Private Sanctum skipped the clock.** Using `_elapse` for Private
  Sanctum then expired yesterday's ward before its 365-day streak was read, so the
  earlier ward is now read first.
- **Internal ids reached the player** in Forbiddance, Guards and Wards and Instant
  Summons.

## What to keep

- A prompt added with `feature_choices.choose` answers "skip" for every creature
  that is not a player's. A spell whose skip cancels must choose for the computer,
  or computer casters silently never cast it.
- Reading `world.log` in a view gives older history only. The result of the last
  action is in `log_new`.
- `scripts/qa_spells_l6.py` casts every level 6 spell through the interface. Start
  `scripts/qa.py --serve`, then use `--attach --angle d3d11` with two workers.
  Six software-rendered browsers beside a test run crash each other.

## Recorded limits

- Chain Lightning leaps to the nearest three enemies. The player does not choose
  them, which matters only when more than three others are within 30 feet.
- Blade Barrier and Wall of Thorns offer fixed 60-foot lines or one ring size.
- A creature held by Freezing Sphere ice has no Athletics escape, and the held
  globe cannot be handed to another creature.
- Computer-controlled dancers do not spend an action to repeat the save.
- Combat casts keep the material-cost exemption (adaptation A4 in
  `docs/c5-l4-l6-spell-adaptations.md`).
