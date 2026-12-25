# BM18 — exploration healing

Status: complete locally, 30 September 2026. Author and reviewer: Claude
(Opus 5.5), primary agent, with a same-agent review pass; no independent
reviewer or model is claimed. The exact-commit hosted Verify result is reported
in the publication handoff.

Scope ([BM16 §4](BM16_RECONCILIATION.md)): Healing Word, Cure Wounds and Potion
of Healing outside combat in district campaigns (Blackmarsh opening and
undercastle). Mill and Hollowbeck (`adventure/world.py`) are unchanged.

## Decisions (grill, answered by the user on 30 September 2026)

`tactical_skills` failed to connect, so the grill was asked in chat. The user
chose the recommended option each time:

1. **Time.** One round (6 seconds) per heal, matching the SRD Casting Time
   (Action / Bonus Action). The round passes after the healing applies, so it
   ticks death saves, light fuel and timed effects like any exploration time.
2. **Slots.** 1st-level slots only, as in combat. A caster with 2nd-level slots
   but no 1st-level slot is refused; upcasting stays an engine gap.
3. **Potions.** Any conscious hero may drink a potion or administer one from any
   party member's personal stash, including a downed hero's. Out of combat the
   party counts as within 5 feet. The stash used is the healer's own, then the
   target's, then party order.
4. **Sight for Healing Word.** The caster must not be Blinded and must have light
   or Darkvision: a bright or dim room, a lit light with a conscious bearer, or
   the caster's Darkvision. Cure Wounds (touch) and potions need no sight.
5. **Freeze.** `campaign_api_models.py` (v3 contract freeze) gains the `heal`
   intent and an optional Service `icon`. Recorded in the
   [BM18 release](candidate-contract-v3-bm18-release.json), which supersedes
   BM17's and adds only that path.

Already settled by SRD 5.2 (not grilled): a downed, living hero can be healed
and wakes (Playing the Game → Dropping to 0 Hit Points); a dead hero cannot; a
downed or incapacitated hero never heals; Chill Touch blocks healing; a heal at
full HP is refused before any spend.

## Ability contract

Sources: Spells → Healing Word, Cure Wounds; Equipment → Potion of Healing; Life
Domain → Disciple of Life; Playing the Game → Damage and Healing,
`rules/SRD_CC_v5.2.pdf`. Rows are `pdf` unless marked.

| Row | Healing Word | Cure Wounds | Potion of Healing |
| --- | --- | --- | --- |
| Identity | `healing_word`, spell, L1 (Bard, Cleric, Druid) | `cure_wounds`, spell, L1 (Bard, Cleric, Druid, Paladin, Ranger) | `potion_healing`, item |
| Access | Caster's prepared/granted list (existing `granted_ability_ids_for`) | Same | Any stash (user) |
| Cost | Bonus Action → 1 round of exploration time (user) | Action → 1 round (user) | Bonus Action → 1 round (user) |
| Slot | 1st-level; no upcast (user) | 1st-level; no upcast (user) | Consumes one vial |
| Range / sight | 60 ft, a creature you can see → light or Darkvision (user) | Touch | Drink, or administer within 5 ft (party together: user) |
| Effect | 2d4 + spellcasting modifier | 2d8 + spellcasting modifier | 2d4 + 2 |
| Life Domain | + (2 + slot level) = +3 | +3 | none (not a slotted spell) |
| Heal cap | `min(rolled, hp_max − max(hp, 0))`; temp HP untouched | same | same |
| Downed target | Wakes, death saves reset (`recover_consciousness`) | same | same |
| Refused before spend | Full HP, dead target, Chill Touch, downed/incapacitated healer, not ready, Raging, Wild Shape, no L1 slot, cannot see | same except sight | same, plus no potion in any stash |
| Concentration / duration | none / instantaneous | none / instantaneous | n/a |
| Art | Existing `healing_word` icon | Existing `cure_wounds` icon | Existing `potion_healing` icon |
| Playback | n/a: exploration has no battle map; the outcome is an interface line | n/a | n/a |

## What shipped

| Area | Delivery |
| --- | --- |
| Rules | [`adventure/district_healing.py`](../../../engine-backend/adventure/district_healing.py): `reason` (English refusal, checked before any spend), `heal` (spend, roll, cap, wake, then one round via `district_services.elapse`), `options` (rows for injured living targets and conscious healers), `potion_owner`, `can_see`. It reuses the combat dice split, `spellcasting_modifier`, `disciple_healing` and `format_heal_line`. |
| Transaction | `DistrictRuntime.heal` in `adventure/district.py`: one revision-checked commit through the existing optional-check path, because the round may raise a death-save Use/Skip decision. `Work.notes` carries the outcome line for that commit only and is never persisted. |
| API | `{"type": "heal", "hero", "ability", "target"}` on `POST /campaigns/{id}/intent` (`campaign_api_models.Heal`, dispatch in `campaign_api.py`). Unknown abilities fail validation (422); refusals return the English reason (400) without a commit. |
| Projection | `campaign_player.project` lists each heal as a Service with backend `enabled`, `reason` and `icon`; labels such as "Cure Wounds — Dawn heals Ada", "Healing Word — Dawn (self)", "Potion of Healing — Shade gives one to Ada". The commit's notes show the roll, e.g. "Dawn casts Cure Wounds on Ember: 2d8+2 = 4+6+2 = 12 rolled; 9 HP restored (9/9 HP). Ember regains consciousness." |
| Visualizer | `CampaignHUD` → Supplies & rest → **Healing**: rows grouped by target with HP ("· down" at 0 HP), the existing ability icon, and the backend reason under disabled rows. The client computes nothing. |

## Evidence

**Backend** ([tests](../../../engine-backend/tests/test_bm18_exploration_healing.py), 16):
exact Cure Wounds and Healing Word results, slot and one-round spend; the heal
cap; Disciple of Life on slotted spells only; refusals with an unchanged state
(no slot, full HP, downed healer, dead target); 2nd-level slots do not upcast;
Healing Word sight (dark/dim, Darkvision, lit torch, Blinded); a potion from a
downed hero's stash wakes that hero and is spent once; own stash first and
self-drinking; the projection lists only injured living targets and conscious
healers, and nothing in combat; a campaign heal commits once, rejects a stale
replay without a second spend, and survives `PlayerCampaignSession.resume` from
the store; a refused campaign heal keeps the revision; the API dispatches and
validates the intent; the BM18 freeze release supersedes BM17 and adds only the
intent model. The BM17 release test now checks the tree against the latest release.

**Normal UI** (Playwright MCP, disposable `qa.py --serve --seed-data` services on
3048/8048 with a copy of the BM17 recorded saves; ordinary clicks only;
screenshots `tmp/visual-checks/bm18-*.png`, read after capture):

- Load game → "BM15 stranded in the study" (no rest profile; dark; Ember, the
  torch-bearer, down; HP 5/0/3/3). Supplies & rest → Healing listed Ada, Ember
  (0 / 9 HP · down), Dawn and Shade. Healing Word was disabled with "Dawn cannot
  see well enough here to cast Healing Word."; Cure Wounds was enabled.
- "Cure Wounds — Dawn heals Ember": 9/9 HP, Ember conscious, the outcome line
  above in Just now. Ember's torch counted again, so the study's description,
  its actions and Healing Word became available.
- "Healing Word — Dawn heals Ada": 12/12 HP, "2d4+2 = 4+1+2 = 7 HP". Dawn's
  1st-level slots were then spent and every spell row showed "No 1st-level slots
  remaining." Checked at 1366×768 and 1920×1080.
- The self label was then changed from "Dawn heals Dawn" to "Dawn (self)"; the
  change is covered by pytest, not by this UI run.
- No potion was in this save; potion use is covered by pytest only.

## Findings and retained limits

- **Prone after waking.** A hero who woke outside combat kept Prone into the
  next encounter. This already happened for a stable hero regaining 1 HP;
  healing made it more common. Resolved 30 September 2026: a conscious hero
  stands at exploration boundaries; see [ENGINE_GAPS.md](ENGINE_GAPS.md).
- Upcasting (combat and exploration) stays unimplemented.
- Healing during an open Short Rest closes the Hit Point Dice window, like every
  other non-rest action.
- Other healing (Lay on Hands, Second Wind, Prayer of Healing, Goodberry) stays
  combat-only or unimplemented outside combat.

## Player-facing text

New interface copy (labels, refusal reasons, the Healing heading and note, the
outcome line) follows the [writing guide](../../writing/guide.md): short,
mechanical and without implied effects. Writer and editorial reviewer: Claude
(Opus 5.5), same agent. These are Python/UI strings, not catalog prose.

## Verification

Local root Verify (`uv run --project engine-backend --locked --group qa python
scripts/verify.py`, log `tmp/bm18-verify.log`) passed: **1,703 backend tests,
3 skipped** (16 new), 864/864 image decodes, every authoring freeze (v3 with its
BM18 release; all others unchanged), import procedure freezes, TypeScript,
zero-warning lint and frontend assertions. The final change (the outcome line
captured before the round elapses) landed after that run's backend suite and
was re-checked with the BM18 tests (16 passed). The eight legacy browser
regressions (`--browser`) were not run locally.

Hosted Verify for `14eb00f` ([run 36668236918](https://github.com/s-lund/tactical-engine/actions/runs/36668236918))
**failed on both attempts**, each time in the legacy "Adventure wand bearer browser
regression" (`qa.py --case f2-rewards`): the Skip click timed out on a disabled,
then detached, decision button. The retained report shows the game itself was
correct: exactly two Initiative-swap Skips sent, the last response with no pending
decision, and Shade's turn in the failure screenshot. The test clicked by name
while the previous decision's panel was still mounted and busy. `scripts/qa_f2_case.py`
now clicks Skip only in the panel showing the backend's current decision, once
enabled, and waits for the panels to close (three local passes). The follow-up
commit's hosted result is reported in the handoff.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
