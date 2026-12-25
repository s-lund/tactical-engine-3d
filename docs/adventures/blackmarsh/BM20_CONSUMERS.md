# BM20 — level-two consumers and candidate contract v5

Status: complete locally, 1 October 2026. Backend consumers, contract v5 and a
development fixture only: no BM21 import, no presentation (BM22), no player
registration and no journeys (BM23). Author and reviewer: Claude (Opus 5.5),
primary agent, with a separate same-agent review pass; no independent reviewer
or model is claimed. The exact-commit hosted Verify result is reported in the
publication handoff.

## Decisions (grill, answered by the user on 1 October 2026)

`tactical_skills` failed to connect, so four questions were asked in chat. The
user chose the recommended option each time:

1. **Frozen files.** A recorded BM20 release of the v3 freeze, a new candidate
   contract v5 with its own module, validator, schema and freeze, and the exact
   Specter/Wight in a new SRD module. The v1–v4 contract and validator files and
   `srd/monsters.py` stay byte-identical.
2. **Life Drain amount** (the SRD says only "the damage taken"): the damage after
   resistance or immunity, including any part absorbed by Temporary Hit Points,
   not capped at the target's remaining Hit Points.
3. **Undead AI** (engine policy, not rules): the Wight moves into reach when it
   can and uses Necrotic Sword then Life Drain on that hero, otherwise two
   Necrotic Bow attacks (never from within 5 feet of a hero); the Specter moves
   through creatures to the nearest hero and uses Life Drain.
4. **Drain display:** backend only until BM22. The reduced maximum appears
   wherever a maximum already appears; views expose `hp_max_reduction`.

## What shipped

| Area | Delivery |
| --- | --- |
| Contract v5 | [Format](../../adventure-candidates-v5.md), [schema](../../adventure-candidates/v5.schema.json), [CLI](../../../scripts/adventure_candidates_v5.py). Read-only imported facts; imported locations in a site the dependency imports; imported quest givers; imported description variants (own state only); conditional rests; the Poisoned Darts registry entry (rolled dart count, no damage on a success, `rearm_until` 3 with an exhausted message, no-item disarm); exact Specter and Wight references. Validation = the frozen v4 validator on a projection that neutralizes each v5 construct with a weaker stand-in, plus v5 checks for every neutralized construct; composition proves fact and site imports. |
| Darts runtime | `district_devices.trigger`: the dart count and each dart's 1d6 are rolled once per firing for every failing hero; a success takes nothing; the third firing makes it inert and `travel` adds `bmu2.darts.empty`. `disarm`: the no-item method. Statue/needle numbers and RNG use are unchanged. |
| Descriptions and rests | `DistrictSession.description` puts an extender's variants before the owner's; `DistrictSession.rest_profile` applies `rest.requires` to the rest intent and the player projection. |
| Specter | [srd/monsters_v5.py](../../../engine-backend/srd/monsters_v5.py): AC 12, 22 HP, Fly 50 ft. as ground movement (declared), eight resistances, Necrotic/Poison and nine condition immunities. Incorporeal Movement: other creatures are Difficult Terrain and never block (`GameSession._move_layers`). Life Drain +4, 2d6 Necrotic, lowers the maximum. |
| Wight | AC 14, 82 HP, printed Initiative +4 (`game_initiative`; every BM12 block prints its Dex modifier, so their initiative is unchanged), Necrotic resistance, Poison/Exhaustion/Poisoned immunity, Multiattack events that each name their action (`PendingCombat.block_attack`), Necrotic Sword and Bow riders, DC 13 Constitution Life Drain (`game_monsters._resolve_save_drain`), studded leather salvage. Backend kind `wight`; the visualizer's kind union and sheets gain it with the BM19a art in BM22 (no substitute art), and level two is not registered for players before then. No zombie rising (declared). |
| Hit Point maximum | [srd/drain.py](../../../engine-backend/srd/drain.py): `hp_max` stays the current maximum, so every healing cap honours a reduction; `hp_max_reduction` lives on units and character records, synced at every district commit and in the aftermath; a maximum of 0 kills; a Long Rest (`resources.recover`) restores it; advancement raises the normal maximum and keeps the reduction. |
| Persistence | Record schema 4 (`record-v3-to-v4`) adds the field to every stored hero; manual-save digest version 4 keeps versions 1–3 verifiable. Genuine BM15-engine saves load unchanged until their next commit. |
| Fixture | [Hand-authored development fixture](../../../engine-backend/adventure/fixtures/development/blackmarsh_undercastle_l2.yaml) from an [emitter](../../../engine-backend/adventure/fixtures/development/_emit_blackmarsh_undercastle_l2.py), with reviewed [bindings](../../../engine-backend/adventure/fixtures/development/blackmarsh_undercastle_l2.bindings.json). It is not a BM21 import, is never registered for players and was written without the withheld oracle. |
| Freezes | [Contract v5 freeze](candidate-contract-v5-freeze.json) and the [BM20 release](candidate-contract-v3-bm20-release.json) of the v3 freeze. Every BM20 runtime change is in a file the BM17/BM18 releases already name, so the BM20 release repeats that list with this milestone's approval and reason. |

## Gaps closed beyond the BM19 list

- **The gate's site.** The castle gate is `@3`'s location inside the opening's
  site; the frozen per-extension rule could not import it. v5 accepts a site the
  dependency imports itself, proved at composition.
- **Observations are facts.** BM19 described `observation.bmu.chapel` as a flag;
  it is a fact, so v5 imports facts.
- **Ghoul Claw crash (BM12).** A Paralyzed hero's `block_claw` status crashed
  the combat view; `srd/effects.py` now shows it as its condition
  ([learning](../../../learnings/2026-10-01-stat-block-status-view.md)).

## Evidence

**Backend** (new tests: contract 40, routes 24, creatures 17, persistence 9):

- Contract: the fixture's projection passes the frozen v4 validator; 27
  mutations are refused (darts numbers, count, success rule, reset, thresholds,
  disarm kinds, condition, adaptation, trigger kind, v5 options on another trap,
  text kinds, placement, mirrors, imported-fact writes and unknown facts,
  duplicate or colliding imports, descriptions on own locations or reading the
  owner's state or light, rest conditions reading light, unknown givers, creature
  gear) plus an unknown creature. Composition refuses level two without `@3`,
  before it, on the retired `@2`, with an unknown imported fact or site, with a
  second campaign concession, or with a colliding description identity.
- Routes (every BM19 paper route): no offer after abandonment or before the
  chapel is charted (the offer appears once it is charted after settling);
  leaving keeps the offer; the novice warning; the unsealed chapel and its exit;
  the descent charted without light; withdrawal; the hall's exits, Short Rest
  (refused before, Long Rest never) and skeleton salvage; three unsearched
  firings then the empty tubes; search and wedge from the hall; cross, search and
  plug from the archive; darkness; the coffer picked or forced with the noise
  fight in the archive, or quietly after the cistern; the chest; the castellan's
  one-time challenge and studded leather; the binding room's light rule and
  notes; the ledger request on first pickup surviving a return to its stand;
  partial, full (7,000 party XP, 1,025 → 2,775 each, level 4 offered, +450 gp)
  and abandoned settlements; deliveries after any chart state; rejected and stale
  intents change nothing; `@3`'s concession covers level-two fights.
- Creatures: both blocks against the PDF; printed saves and Initiative;
  resistances and immunities; Incorporeal Movement through a ring of heroes (an
  ordinary creature stays boxed in); drain including Temporary HP, after
  resistance and uncapped; death at a maximum of 0; the Wight's plans, Life
  Drain save and reach; riders; the sandbox specter unchanged. Real seeded
  fights: a won binding-room fight whose drains persist on units and records; a
  lost castellan fight using Necrotic Sword and Life Drain, conceded under `@3`'s
  scope with exact state and RNG restored; a defeat that restores an earlier
  drain with the checkpoint.
- Persistence and chain: every genuine BM15 autosave migrates to schema 4 with
  no reductions and is not rewritten by reading; a schema-3 payload that already
  has the field is refused; level two cannot join a campaign still on `@2` (row
  unchanged); through the player API, Resume upgrades a BM15 save to `@3` and
  then joins level two, and a manual save keeps all three pins through load; a
  real drain survives store resume and a true subprocess restart; healing and
  Hit Point Dice stop at the reduced maximum; advancement while drained; a town
  Long Rest restores the maximum.

## Findings and retained limits

- **Life Drain is very lethal under the rules.** A hero whose current Hit Points
  equal their reduced maximum dies, not falls unconscious, when a Life Drain hit
  drops them (Playing the Game → Hit Point Maximum of 0). With the naive test
  driver, nine of twelve seeded binding-room fights were won but most lost one or
  two heroes; three ended with every hero down. The driver never uses Radiant or
  Force damage, so this is not balance evidence, but BM19's "Low" rating for the
  binding room should be revisited in BM21/BM23 review.
- The naive driver can stall when two diagonal neighbours have both corner
  squares filled by bodies (the engine's corner rule); seeded tests use seeds
  that resolve.
- Darts saves and damage are reported through the existing Hit Point loss line,
  not per-hero save text.
- Presentation (descriptions' art variant, drain marker, wight sprite) is BM22;
  registration and journeys are BM23; the BM21 import is next.
- Upcasting remains open.

## Player-facing text

New interface lines, written to the [writing guide](../../writing/guide.md) and
reviewed in a separate same-agent pass: the combat log lines "Life Drain:
<hero>'s Hit Point maximum drops by N to M until a Long Rest." (with "and dies"
at 0), "<hero> fails/succeeds on a Constitution save against Life Drain…", and
the effect label for a stat-block rider (for example "Paralyzed" with "Claw:
until the end of this creature's next turn."). No catalog text changed.

## Verification

Local root Verify (`uv run --project engine-backend --locked --group qa python scripts/verify.py`, log `tmp/bm20-verify.log`) passed: **1,807 backend tests, 3 skipped** (90 new), 882/882 image decodes, the v5 schema export and fixture validation, every authoring freeze (v3 with its BM20 release, the new v5 freeze, all earlier ones unchanged), import procedure freezes, text/asset/source checks, agent adapters, TypeScript, zero-warning lint and frontend assertions. The suite now needs about 11 minutes on this machine, so Verify's per-step cap rose from 10 to 20 minutes (hosted ran the previous suite in about 6). The eight browser cases (`--browser`) were not run locally; hosted Verify runs them. The exact-commit hosted result is reported in the publication handoff.

Rules: Monsters → Specter, Wight; Gameplay Toolbox → Traps → Poisoned Darts;
Playing the Game → Dropping to 0 Hit Points, Healing; Rules Glossary → Long
Rest, Temporary Hit Points; `rules/SRD_CC_v5.2.pdf`. Source credit: Blackmarsh
text and cartography by Robert S. Conley (CC BY 4.0); see
[SOURCE_REVIEW.md](SOURCE_REVIEW.md). Rules attribution: [NOTICE](../../../NOTICE).

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
