# Story-to-game reference

SKILL.md is the workflow. This file is the IR contract and runtime map.

## Source inventory

| Kind | How to treat |
| --- | --- |
| Fixture markdown with Part 1 + Part 2 | Load the runtime YAML for gameplay work. For parser evaluation, freeze the source-matched golden and withhold it until candidate generation ends. |
| Fixture with Part 1 only | Ingest to IR. Review before YAML lands in `fixtures/`. |
| Plain GM prose / script | Same as Part 1. |
| Openly licensed / user-owned PDF | Extract and inspect prose, tables, keyed maps and scans; record unresolved material, then ingest. Refuse unlicensed commercial books. |
| `rules/SRD_CC_v5.2.1.pdf` | Rules pin, not adventure input. |

Do not bleed mill “eleven crossings” into other fixtures. Do not add rooms that test nothing new unless the source requires them.

## IR node types

Mill (fixture 001) already uses: `adventure`, `quests`, `locations`, `actors`, `encounters`, `obstacles`, `containers`, `items`, `interactables`, `flags`, `asset_manifest`.

Hollowbeck (fixture 002) **NEW**: `sites`, `travel`, `clock`, `clues`, `gates`, quest `acquisition` / rescue objectives, `srd_ref` combatants (no transcribed stat blocks), services, escortable actors, `outcomes`.

Pydantic: [engine-backend/adventure/ir.py](../../../engine-backend/adventure/ir.py).
Preserve existing fixtures and intentional narrative metadata. New optional fields
need backward-compatible defaults; required executable operations need typed
validation and runtime consumers. Do not use extra-allow dictionaries to silently
accept unsupported behavior. W1/W2 in root PLAN.md track remaining strictness gaps.

## srd_ref

Catalog: [engine-backend/adventure/srd_ref.py](../../../engine-backend/adventure/srd_ref.py). Unknown name raises `UnresolvedSrdRef` with the string. Test a deliberate typo (Hollowbeck Part 5 check 2a).

Confirm names in the PDF, not wiki. Fixture 002 pins: Skeleton, Zombie, Ghoul, Specter, Swarm of Rats, Cultist, Cultist Fanatic, Potion of Healing, Wand of Magic Missiles.

## Runtime

`WorldSession(ir=load_ir(path))`. Existing fixture-specific hooks are legacy
behavior to preserve during integration, not the pattern for a new adventure.
Generic paths include travel, dialogue, flags, obstacles, containers and encounters;
verify the source's exact operation has a consumer. Implement reusable missing
operations and link W3 gaps rather than introducing new story-ID branches.

Clock: HUD shows **day count only** (`world.clock_day`). Thresholds are not painted.

Quest acquisition: do not treat the first quest as pre-accepted unless IR `acquisition` is missing (mill).

XP: portable individual XP and sequential advancement through supported character
levels; consult the current progression contract/code and pinned SRD Character
Advancement section. Audit earned levels across the whole route, not a diagnostic
starting level. Encounter/reward balance changes require their own source/party
review; do not generalize Vale's fixture difficulty to other adventures.

Grey sphere: no mechanical effect. Socket → English refusal.

## Assets

Manifest is **derived**. Honor `reuse_key`, `world_model: false`, `style.forbidden`. Hollowbeck undead are recently dead villagers in burial clothes, not armored warriors. Map-check every grid-visible commission.

Inventory existing indexed art before adding C-role commissions to the integration
plan. Record real consuming scenes and required poses/portraits; copied directions
and diagnostic-only previews are not completed adventure art.

## Catalog

Register in `SCENARIOS` and `GET /game/adventures`. Aliases: hyphens, case, leading `=`. Deep link `?adventure=<id>` still inits without the picker.
