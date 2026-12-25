# BM26a — foundation verification and handoff

Worker: BM25a/BM26a sub-agent. Separate corrected source reviewer: BM25q.
Coordinator integration review/publication remain pending.
Initial draft authority: accepted runtime base `810f991` and reviewed G0 documents
`dd803c965f686341b000d23a445793e2ae695868` / `bm25a-g0-v1`.
Assigned publication branch: `codex/blackmarsh-bm26a`; base
`eb41608b400b0425721d98942a060ccad8a86afc`, whose
[Verify attempt two passed](https://github.com/s-lund/tactical-engine/actions/runs/37099671321/attempts/2).
The base delta from `dd803c9` contains only four reviewed documentation/ledger
files. Branch switch retained the separately reviewed executable tree unchanged.
Exact publication SHA/Verify are reported by the worker and integration ledger;
this evidence does not claim hosted success before that run completes.

## Implemented foundation scope

Actual district confirmation reaches L5 only for Champion Fighter, Draconic
Sorcerer, Life Cleric and Thief Rogue at individual 6,500 XP. Earlier L4 feat
and spell choices remain required; stale, duplicate, malformed and unsupported
reviews refuse atomically. Sequential earlier gains and existing inventory remain.
PB rises to three; already projected main/melee/offhand bonuses change once.
Cleric/Sorcerer natural slots become 4/3/2; preparation reaches nine ordinary
spells plus the separate Life/Draconic pair. Existing legal picks stay selected.
Fireball eligibility depends on its actual shared catalog/definition integration.

Advancement preserves spent slots/feature uses, Font-created excess slots,
damage/drain and spent Hit Dice. Dead HP remains unchanged, including an
inconsistent but valid positive-HP historical row. Fresh L4/L5 Fighter projection
has three Second Wind uses; durable advancement never refunds earlier uses.
Durable/arena copies
retain spent resources and held-item retrieval obligations while clearing old
arena item positions. Short Rest does not silently take Restoration; Long Rest
clears its marker and restores rank-three slots through the existing owner.

Schema-five Unit closure is exactly `spell_slots_3`, `spell_slots_3_max`,
`sorcerous_restoration_used`, `death_round`, `death_cause`, `dropped_held_items`,
`flight_altitude_feet`, `movement_mode`. Drops are typed actual item/held-slot
references; flight defaults are structural. The existing scalar drop remains.
Two G1 creature-kind literals add identity support without stat fields or live
registration. CastAction accepts strict integer paid ranks 1/2/3.

Campaign writes schema five with explicit 1→2→3→4→5 migration, ending in
`record-v4-to-v5`; current and precombat Unit bags gain exactly the new defaults.
Manual writes digest version five, retaining historical 1–4 shape checks and
engine-bound replay refusal. SavedParty/SaveRecord JSON writes schema two with
explicit 1→2 Unit-bag migration, retaining historical sparse-row compatibility;
CharacterRecord remains schema one. Current JSON2 Unit rows require every
serialized field recursively, including existing HP and nested position/drop
keys. Missing current keys/bags, conflicting legacy additions and future versions refuse;
reading never rewrites originals or stamps old deaths with current time.

## Ownership and interface adaptations

Initial implementation allowlist is recorded in the
[prompt](../../../prompts/2026-10-03-blackmarsh-bm26a.md). Actual changed core
paths are `models.py`, `storage_records.py`, `campaign_manual_saves.py`,
`adventure/{progression,resources,advancement,campaign_state,campaign_store}.py`
and `srd/{spell_access,feature_rules}.py`. No change to persist, level choices or record sync was
needed: those existing consumers already carry the unchanged build authority.

The coordinator explicitly extended ownership to `campaign_store.py` for the
schema guards; exactly one `world.py` caller; and
`tests/{test_bm20_persistence,test_campaign_districts,test_campaign_district_saves,test_undercastle_persistence}.py`
for schema/digest versions and explicit migration-chain expectations only.
Their genuine fixture bytes and old-digest/refusal checks remain unchanged.
`feature_rules.py` ownership extends only to the Draconic passive HP increment
guard; other shared predicates/consumers remain coordinator-owned.

Additive interface: `preview(..., *, level_cap: int | None = None)` intersects
an explicit caller limit with the actual supported build cap. The legacy World's
one call supplies four; the district uses its actual quartet cap. The coordinator
must update the affected G0-FND signature document before consumer release.

Freeze inventory: no historical/current Blackmarsh freeze names `world.py` or
`advancement.py`. `campaign_state.py` occurs in the historical candidate-contract
v3 inventory, whose bytes remain unchanged. No new BM30 runtime packet is
released. Later runtime freezes must pin the accepted new foundation revision.

## Actual checks

- Final focused BM26a: 93 passed, 44.39 seconds. The corrected suite includes
  recursively missing old JSON2 HP/nested keys, sparse JSON1 migration,
  fresh/spent Second Wind, actual dead-positive-HP advancement, direct Draconic
  passive projection and true JSON/campaign current+precombat process restarts.
- BM25q independently hash-pinned all 21 review inputs in a 1,022-file scratch;
  the same 93 focused checks passed in 52.46 seconds. Its former decisive probes
  all passed. Genuine retained BM23 quiet named revision 1,044 digest/load/fork
  migrates to schema five with the L4/2,775-XP quartet unchanged. Eight retained
  parties and two saves migrate JSON1→2 on read without rewrites; all sixteen
  immutable copied-source hashes remain unchanged. Original source was untouched.
  No remaining foundation blocker; full root/publication/integration gates remain.
- Corrected foundation plus the unchanged undercastle behavior suite: 114 passed,
  54.23 seconds, before the final additional campaign restart check.
- Focused BM26a: 75 passed, 42.83 seconds. Includes real sequential district
  confirmations, inventory/resource/PB behavior, transactional invalid L5
  reviews, each closed key in current/precombat and JSON bags, entire missing
  JSON bag, genuine BM15 migration/byte preservation, quiet old digest loading,
  engine-bound old combat refusal and a true JSON process restart.
- Affected advancement/resource/spell-access/store/manual/party regressions:
  first run 135 passed with one legacy cap projection failure. The exact caller
  fix passed its unchanged affected suite plus foundation advancement: 18 passed.
- Reassigned historical campaign migration suites: 53 passed, 67.04 seconds.
- First full root `scripts/verify.py`: 1,900 backend passed, three skipped,
  two failures in the later-reserved undercastle version/migration assertions.
  All later frontend, text, asset, capability, configuration and freeze checks
  passed. That draft run does not certify the corrected tree.
  Local isolated log: `tmp/bm26a/root-verify.log`.
- Separate reviewer BM25q independently ran the hash-pinned initial 75 tests
  and genuine preserved-copy legacy save/party migration probes, keeping all
  sixteen preserved source hashes unchanged. Its three reproduced findings
  drove the recursive JSON2 closure, fresh Second Wind and dead-HP fixes.
  Corrected-tree focused review is accepted as recorded above.
- Final full root `scripts/verify.py`: **passed**, exit zero. Backend: 1,920 passed,
  three skipped, 792.03 seconds. All later text/schema, asset/presentation,
  historical freeze, capability/inventory, configuration, TypeScript, zero-warning
  lint and frontend assertions passed. Log: `tmp/bm26a/root-verify-final.log`.
  No live services or original player data were used.
- Diff/link/whitespace: passed. Three owned Markdown files, one local link,
  zero anchor references and zero failures; `git diff --check` passed.
  Separate corrected source review is accepted; exact-SHA hosted Verify remains
  the publication gate and is reported with its actual result externally.

Text workflow: changed legacy Python limit/refusal messages use the writing
guide's clear control/consequence wording. Dedicated wording pass and subsequent
source/continuity pass were both performed by this same worker; no independent
writer/model or visual inspection is claimed. These dynamic Python messages
retain their existing consumer; ordinary HUD inspection belongs to the sole
visualizer worker before integrated player release.

## Remaining integration and acceptance

Shared spell catalog/definitions, paid-rank resolver dispatch, feature grants and
actual BM27/BM28 hooks are separate owners. Death transition stamps, material
ownership/spend, Fear drop/retrieval and measured Fly consumers are not delivered
by structural fields. Fly adaptation remains held. No active Restoration use is
invented by rest recovery. Frontend Unit/slot-three controls and G1 kind/assets
need the sole visualizer worker; dedicated visuals and normal earned-player,
runtime and persistence gates remain required on the combined revision.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
