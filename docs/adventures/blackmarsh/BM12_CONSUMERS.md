# BM12 — undercastle district consumers and the candidate v2 contract

Status: complete, 27 September 2026. Backend consumers, contract and procedure
freeze only. No player-facing UI (BM14/BM15), no art, no BM13 import and no
registration of the undercastle for player campaigns. Author and reviewer:
Claude (Opus 5.5) primary agent, with a separate same-agent review pass; no
independent reviewer is claimed.

## What shipped

| ENGINE_GAPS row (BM12) | Delivery |
| --- | --- |
| Locks and traps | Typed `traps` checked against a reviewed SRD registry (Gameplay Toolbox → Traps: Fire-Casting Statue p.199, Poisoned Needle p.200). Route triggers fire on every armed crossing in either direction, roll damage once for all targets, halve it (rounded down) on a save and apply the declared timed condition; the statue rearms, the needle goes inert. Repeatable Perception searches by every eligible living hero keep the best total and its tiers; a found tier turns the crossing into a confirmed intent. No-roll disarms by a carried slashing/piercing weapon or Thieves' Tools, or by consuming one iron spike; a tool-check disarm whose failure triggers the needle on that hero. |
| Strongbox | Equipment → Lock: DC 15 Dexterity (Sleight of Hand) with Thieves' Tools, applying Tool Proficiency (PB, Advantage with the skill) and Dax quality (+1). An armed needle triggers on the picker first. Forcing takes ten minutes with no roll; the engine previews its noise only while the pens fight is unresolved, takes the precombat checkpoint before the forcing commit, and then starts `encounter.bmu.pens` in the study. Contents (40 gp, one Potion of Healing) are granted once on opening; opening is refused if nobody can carry them. |
| Several encounters | Three encounters per site, `departed` resolution (actors leave with their gear), `noise_locations`, callbacks and salvage at a declared noise location. |
| Exact creatures | [srd/monsters.py](../../../engine-backend/srd/monsters.py): Skeleton, Zombie, Ghoul, Cultist and Cultist Fanatic copied from the stat blocks (AC, HP, speed, scores, SAVE column, skills, vulnerability/immunities, senses, gear, CR/XP, attacks). [game_monsters.py](../../../engine-backend/game_monsters.py): Shortsword/Shortbow choice, Undead Fortitude (DC 5 + damage; never Radiant or critical), Ghoul Multiattack (two Bites) and Claw (DC 10 Constitution or Paralyzed until the end of the target's next turn; not Undead or elves), necrotic riders (Bite 1d6, Ritual Sickle 1, Pact Blade 2d6; dice doubled on a critical hit), and the Fanatic's Command (2/Day), Hold Person (1/Day) and Spiritual Weapon (2/Day, Bonus Action) through the existing resolvers. Light and Thaumaturgy are in the block but have no simulated arena effect. |
| Shop and Dax quality | [srd/prices.py](../../../engine-backend/srd/prices.py) (Equipment tables): buy `ceil(1.2 × cost)`, sell `floor(cost ÷ 2)` in whole gp, with the contract's exclusions; bundles Iron Spikes ×10 (5 lb.) and torches ×5. `ItemStack.quality: dax` gives +1 to attack rolls with that weapon (main or off hand; equipped copies use Dax stacks first) and to checks with Dax Thieves' Tools; it sells at the base rate and survives transfers. Buy/sell intents with capacity, equipped/quest/magic refusals. |
| Temple potions | `services`: 40 gp for one Potion of Healing to a selected hero, gated by `fact.bmu.admitted`, stash and capacity rules. |
| Party-level condition | `party_level_below` (any living hero below level N) selects the level-1 warning. |
| Speaker profiles | Composition and root Verify (`scripts/text_assets.py`) require copied **character** profiles to stay identical across catalogs. Narrator profiles are per-work voice direction and may differ (Drowned Mill and Blackmarsh do). |
| Accept defeat | `accept_defeat` declared by the package; offered in that package's fights only while no party member has HP above 0 in the live arena; a confirmed intent restores the existing precombat checkpoint. Opening and legacy fights never offer it; death rules are unchanged. |
| Rest | v2 `long_rest_gp: null`: the warded stair allows a Short Rest only. |
| Contract and procedure | [Candidate v2 format](../../adventure-candidates-v2.md), exported [schema](../../adventure-candidates/v2.schema.json), [authoring guide revision 3](../../adventure-candidates/authoring-guide-v3.md), generated [opening extension surface](opening-extension-surface.json), [CLI](../../../scripts/adventure_candidates_v2.py), [contract freeze](candidate-contract-v2-freeze.json), [BM13 procedure](IMPORT_PROCEDURE_UNDERCASTLE.md) and its [freeze](imports/undercastle/procedure-freeze.json). Root Verify checks the schema export, the surface and both freezes. |
| Development fixture | [Hand-authored fixture](../../../engine-backend/adventure/fixtures/development/blackmarsh_undercastle.yaml), clearly labelled and **not one of the five BM13 imports**, now covers every contract element. |

Record schema 3 (`record-v2-to-v3`) adds trap/container state and item quality
explicitly; manual-save digest versions 1–3 keep older exploration saves
verifiable. Genuine BM11-engine payloads (`tests/fixtures/bm11_saves.json`) test
the migration; a record pinned to the BM11 version of the development fixture is
refused unchanged (package upgrades remain out of scope).

## Frozen-file constraint and legacy fights

The v1 contract freeze hashes `gear.py`, `srd/sheets.py`, `srd/equipment.py`
and `srd/checks.py`. They are byte-identical. Exact blocks, prices and extra
weights therefore live in new modules and apply only to units whose arena-only
`stat_block` is set by a v2 encounter. **Legacy review:** sandbox, Mill,
Hollowbeck and the Blackmarsh opening keep their sheets and outcomes; the full
backend suite (including every existing combat, fixture and journey regression)
passes unchanged, and a direct test confirms the sandbox Skeleton and Ghoul keep
their old sheets. The shared code changes (saves, damage, AI planning) are gated
on `stat_block`.

## Engine AI policy (not rules)

The SRD leaves tactics to the GM. Deterministic policy: Skeletons use the
Shortsword when they can reach melee this turn or a foe is within 5 feet, else the
Shortbow. Ghouls Claw a target the paralysis can affect until it is Paralyzed,
then Multiattack; a further Multiattack attack goes to another living adjacent
hero or is skipped. The Fanatic casts Hold Person when not concentrating and a
non-Paralyzed Humanoid hero is in range; otherwise Spiritual Weapon, then Pact
Blade in reach or Command (Grovel) at range. BM15 player journeys should revisit
this policy with real play.

## Evidence

New tests (85): routes (`test_undercastle_routes.py`, 15), devices and shop
(`test_undercastle_devices.py`, 18), creatures and real fights
(`test_undercastle_combat.py`, 26), persistence and negative validation
(`test_undercastle_persistence.py`, 22), REST API (`test_undercastle_api.py`, 4).
They cover every paper route in the contracts: recommendation (full/partial),
refusal/abandonment dialogue only, level-1 warning, admission, temple potions and
their refusals, charting light and fight rules, full/partial/abandon reports with
exact gp/XP, papers before or after the report, departure versus combat with
salvage, stair Short Rest only, statue crossing/search/warning/deface/wedge,
needle-first picking, found-needle disarm success and failure, Dax tool bonus,
noise preview and the fight in the study, quiet forcing, the full Dax price
table, buy/sell/exclusions/transfer, Accept defeat (and its refusals), revisits
without respawn, rejected/cancelled/stale intents with unchanged state and RNG,
a true subprocess restart with device state, schema-2 migration and refusals.

`win()` in the route tests is a labelled SYNTHETIC probe used only where a fight
is not the subject. Real seeded fights: the level-2 quartet won the pens (Claw
and its saves) and the chapel (Hold Person, Command, necrotic riders); the
ossuary is lost with the naive test driver (casters swing torches) and is
conceded with Accept defeat. This is not balance evidence (X2/BM15).

Local root Verify passed: **1,611 backend tests, 3 skipped** (1,526 before plus 85
new), 842/842 image decodes, every source/freeze/text/asset check (including the v2
schema export, the extension surface and both new freezes) and TypeScript/lint/frontend
assertions (`tmp/bm12-verify.log`). The first full run found four failures: two BM06
campaign tests exposed arena-only fields leaking into durable party state
([learning](../../../learnings/2026-09-27-arena-only-unit-fields.md)), and two BM11 test
mutations needed to follow the extended fixture. Hosted Verify for the first
publication failed one browser case on a latent QA timing race
([learning](../../../learnings/2026-09-27-qa-read-before-response.md)); after the fix,
local Verify with all eight browser cases passed. Hosted CI is recorded in the
[Blackmarsh plan](PLAN.md#delivery-and-resume-record).

## Retained limits

- The contract is frozen for BM13; any change needs a new version.
- Presentation (maps, scenes, portraits, shop and trap controls, Accept defeat
  button) is BM14/BM15; the backend projections exist (`view.shop`,
  `view.accept_defeat`, exit confirmations) but no UI paints them yet.
- Arena darkness is not simulated (declared adaptation).
- Package upgrades of a pinned package are refused with the save preserved.
- Combat and pending manual saves remain engine-version-bound.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
