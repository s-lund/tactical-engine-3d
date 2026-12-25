# BM27-R — actual Rogue consumer preparation

Author: `/root/rogue_consumer_preparation`, 3 October 2026.
Separate mechanical and editorial reviewer: Root coordinator. Root reviewed the
retained strike, all damage-roll ordering, committed attack cost, typed halving,
personal kit/source-owned Poison and shared Reaction on review-v1. The final
review-v2 adds one spell-resume damage-type guard and its negative test.

This is a reviewed integration preparation, not completion of BM27-R or its
ordinary player acceptance. The published branch adds a real server mixin and
portable tests; it does not connect the mixin to the production `GameSession`.
The coordinator owns that connection and seven shared-file changes.

## Accepted inputs and scope

Accepted base: `d3738a71e6ebe6d0e835a5a5ebc53eb256f3995f`, exact-base
[Verify 37135609895](https://github.com/s-lund/tactical-engine/actions/runs/37135609895).
Branch: `codex/blackmarsh-rogue-consumer-preparation`. See the reviewed
[G0 contract](C5_L5_CONTRACTS.md#rogue-contracts),
[interfaces](C5_L5_INTERFACES.md), and full
[BM27-R integration checklist](BM27_R_VERIFICATION.md#precise-shared-patch-requests).

The canonical PDF is [rules/SRD_CC_v5.2.pdf](../../../rules/SRD_CC_v5.2.pdf),
SHA-256 `cf18e1f88a360646940b6fada63fd1bd04c1c02581ca668a9115c2f4577bf8aa`.
Read actual Rogue Features and Cunning Strike/Uncanny Dodge pages 62–63, Damage
and Healing pages 16–17, Round Down page 5, and Tools/Poisoner's Kit page 94.
The kit prerequisite is in the Rogue entry on page 63; the tool entry is page
94, not page 90. No tool crafting, purchase or proficiency mechanic is added.

The four [accepted BM24 decisions](BM24_RECONCILIATION.md#accepted-decisions)
remain: botanical dwellings next; the Champion/Draconic/Life/Thief quartet
reaches level five first; the continuing full route earns that level; connected
optional arcs. This preparation does not change route, rewards, level ceiling,
materials, accepted Sneak trigger, Fly or Fear adaptations. The independently
reviewed pure `srd/c5_rogue.py` and its tests remain byte-for-byte unchanged.

## Actual consumers and shared hook packet

[game_c5_rogue.py](../../../engine-backend/game_c5_rogue.py) contains Pydantic
retained-strike, rolled-attack and source-owned Poison records plus the real
`C5RogueMixin`. No new durable Unit field or global damage modifier is added.
[test_bm27_rogue_consumers.py](../../../engine-backend/tests/test_bm27_rogue_consumers.py)
stages exact existing shared source in isolated namespaces. It exercises real
Game action dispatch, real hit/damage/save/Reaction consumers and real FastAPI
`/game/action`/`/game/state` calls. It never substitutes a fake hit or damage
consumer. The controlled combat fixtures are diagnostic tests, not earned
characters or a player journey.

The ignored immutable review packet is
`tmp/rogue-consumer-v1/review-v2/`. Its `manifest.json` pins all reviewed inputs,
the two owned sources, original shared bytes, seven staged source copies and
the exact `shared-hooks.patch`. The preceding `review-v1` remains available as
review history. The tracked test contains the transforms, so hosted tests do
not depend on any ignored local packet.

| Shared file owned by coordinator | Precise connection |
| --- | --- |
| `srd/attack.py` | Optional retained weapon-damage profile on the actual hit; no base weapon dice before Shield/Cunning choice. |
| `bard_checks.py` | Preserve the deferred profile when actual Bard adjustments convert a miss into a hit. |
| `combat.py` | Forward the deferral through real attack/Bard/Mirror Image resolution. |
| `game.py` | Compose the mixin, defer qualifying weapon results, dispatch the retained strike, and pause the named spell-attack finisher before its one damage application. Spell resumption retains its original type and rolls. |
| `game_decisions.py` | Dispatch stable Cunning Strike/Dodge Use or Skip before the generic Skip handler. |
| `game_status.py` | Dispatch the exact Poison source before generic spell status lifetime logic. |
| `srd/effects.py` | Project Poison with its own CON/DC/duration and icon instead of asking the spell catalog for an absent spell. |

The new mixin relies on the accepted real `FeatureMoveAward` consumer already
in the base, including the current playback revalidation. No bare free-move
flag grants Withdraw. The test stages only the table's seven shared files;
their tracked production originals remain unchanged on this branch.

| Reviewed artifact | SHA-256 |
| --- | --- |
| Owned mixin | `4ec61474475731c93ab5dabcb0e9e954a5e3a4d4553caf95f13c56abb086a1f7` |
| Owned consumer tests | `469189fd70aa015e1ab253e26e5572627c6c3687e2615306759c83beaeadef27` |
| Shared review-v2 patch, 12,912 bytes | `38c6365bba3e062dd5c1f3e442cc57faf316757dca9bdd714f013e9a4cefbe22` |
| Canonical page extract | `35af2c547d5957e744f227949046d6e472957c709742a63e63a6f909432bb6d4` |

## Verified mechanics

Cunning Strike retains the actual hit, original defender facing, held weapon
profile and accepted Sneak check. Shield finishes first. One legal effect or
exactly one Skip is offered before any weapon, Sneak or rider damage die.
Selecting an effect removes one original Sneak d6 before critical doubling;
Skip retains every die. A Shield-converted miss costs no die or Sneak use.
Current actor/target identity, action or OA Reaction, life/incapacity, once-turn
Sneak use and personal kit are rechecked before committing. The attack's real
action/Light/Nick/OA cost commits once before the final Dodge pause.

Poison uses the attacking hero's actual positive-quantity physical
`poisoners_kit` in that hero's `ConsumableStock.characters[id].carried`; tool
proficiency, another hero, shared stock and stash do not count. It is not
consumed. After damage, a living target rolls the real CON save against
`8 + proficiency + DEX modifier`. Failure adds that Rogue's own ten-round
Poisoned source/DC. Target turn-end retry and source-isolated removal use real
saves; immunity and failure do not refund the sacrificed die. Trip uses the
same DC with real DEX save, current Large-or-smaller size and ordinary Prone.

Uncanny Dodge retains the final actual attack rolls and permitted rerolls,
including Cutting Words, Savage Attacker and typed monster riders, before HP
effects. It requires a seen attack-roll hit and the current living/conscious
defender's Reaction. Use revalidates the source object, observer sight and the
same Reaction used by Shield/OA; the completed attacker need not still be
alive. Use or Skip resumes exactly once without rerolling or spending the
attack again. Saves and automatic Magic Missile never offer it.

The G0-R reviewed damage inference aggregates equal types within this one
attack, halves each typed amount with round down, then applies resistance and
vulnerability. Fire 5 with vulnerability therefore takes 4; Fire 3 + Fire 3
with vulnerability takes 6. Distinct types stay separate. This is the explicitly
reviewed inference from Damage Types/modifier ordering and Round Down, not a
printed mixed-type SRD example. The single real `_hurt` receives final typed
components, so concentration, temporary HP, HP/death counters and Life Drain
run once. The log reports actual taken damage; playback retains original rolls.

Withdraw calls the actual source-owned feature move after the committed attack.
Its award is half current effective Speed, suppresses OA and spends no ordinary
movement or Bonus Action. Use and each playback beat revalidate start, Speed,
life/incapacity, route cost, full footprint, occupancy and discovery stops.
Skipping the awarded route keeps the sacrificed die paid. A later normal
attack receives no lingering Dodge reduction.

## Writing and verification evidence

Applied [ability-creation](../../../.agents/skills/ability-creation/SKILL.md),
[text-authoring](../../../.agents/skills/text-authoring/SKILL.md) and the
[writing guide](../../writing/guide.md). The preparation worker wrote the new
Python decision explanations and actual-taken-damage log, then separately
checked cost, timing, one-effect limit, retained rolls and lack of invented
toxin damage. Root is the independent continuity/editorial reviewer of those
lines. No independent writing model or screenshot inspection is claimed.
The existing Python message consumers have not migrated to text catalogs;
ordinary HUD wrapping and dedicated icons remain the visualizer owner's gate.

Final focused command:

```text
uv run --project engine-backend --locked --group qa pytest engine-backend/tests/test_bm27_rogue_consumers.py engine-backend/tests/test_bm27_rogue.py engine-backend/tests/test_sneak_attack.py engine-backend/tests/test_c2_shield.py engine-backend/tests/test_savage_attacker.py engine-backend/tests/test_bm27_fighter_integration.py -q
```

**140 passed in 6.96 seconds**, including **37 actual-consumer cases** and
maintained Rogue, Sneak, Shield, Savage Attacker and Fighter regressions.
Explicit final tests retain the dead attacker after a completed damage roll,
the Giant Spider's real `[(7, piercing), (0, force), (5, poison)]` components,
four odd/mixed half-before-traits cases, and source spell-type mutation while a
rolled Reaction choice remains open. Real HTTP refresh retains the same choice;
stale/duplicate action dispatch cannot replay damage/resources. Deepcopy tests
prove isolated pending-state replay, not a saved/loadable pending combat format.

Full `uv run --project engine-backend --locked --group qa python scripts/verify.py`
passed on 3 October 2026: **2,822 backend tests passed, 3 skipped in 613.51
seconds**, followed by every reviewed-text, strict schema, manifest/directional
coverage, generated-copy, **906/906 full image decode**, deterministic fixture,
source traceability/coverage, authoring/import freeze, capability/inventory,
adapter, fresh Next route types, strict TypeScript, zero-warning lint and
frontend assertion check. No `--browser` was used; no map/browser/service was
started. The full root log is `tmp/rogue-consumer-v1/root-verify.log`, SHA-256
`e827080e0f3f59b1e48aee62411dc749df940dd82b0c668451a2a506023054a5`.
The final focused log is `tmp/rogue-consumer-v1/focused-publication.log`, SHA-256
`f56e428cfb826940e0ce287a7e3c595b6c8efd941f615e7c22d39c24a358c208`.

Delivery review passed **11 local links, 3 anchors**, whitespace, all input and
reviewed source hashes, all seven original shared files unchanged, and the
exact five-new-file allowlist. No saved player data was opened or mutated;
root tests use their isolated data directory. Scoped commit/push and that
pushed commit's own hosted Verify remain pending at this documentation
revision. The exact final SHA/status/run URL will be supplied in the handoff;
no prior commit's green result certifies it. Hosted browser smoke also remains
distinct from personally read visuals or an earned BM32b player journey.

## Remaining integration and acceptance gates

1. Coordinator reviews/applies the seven shared hooks on the current integration
   revision, reconciles other C5 source changes, reruns these tests against the
   actual composed production Game, then verifies/pushes and checks that exact
   integrated SHA. The test recognizes a genuinely connected consumer and uses
   its real Game instead of staging the snapshot.
2. Separate L2 spell-attack consumers in `game_l2.py`—Scorching Ray, Spiritual
   Weapon and Acid Arrow—still need retained rolled Dodge continuation. This
   packet covers the shared named spell finisher and actual Fire Bolt, not every
   spell-attack resolver.
3. Poison expiry in quiet/rest/explore time, a missing/dead caster's clock and
   general source cleanup need actual runtime verification/integration. The
   ten-source-turn expiry and target end-turn save here cover individual combat.
4. Connect the accepted measured-height sight/clearance authority when integrating
   Fly and the botanical gallery; this packet uses existing planar observer sight.
   It makes no claim that remembered discovery implies current sight.
5. True restart, named manual load, old-save migrations, source lifetime across
   transitions, earned L5 and later real ordinary-player use remain the persistence
   and BM32b acceptance gates. Local TestClient/deepcopy is not that evidence.
6. The one visualizer worker supplies the dedicated icons and reads screenshots
   for Poison/Trip/Withdraw/Dodge Use/Skip, status inspection, refresh, mixed
   award queues and truthful rolls/actual taken damage in the normal HUD. No
   browser/map/service was used by this preparation worker.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
