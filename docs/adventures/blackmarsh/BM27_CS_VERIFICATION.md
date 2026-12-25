# BM27-CS — prepared Cleric, Sorcerer and cantrip helpers

Author: BM25q/BM27-CS sub-agent, 3 October 2026. Coordinator `/root` separately read
all three modules, both tests, the full checklist and exact source entries,
copied the actual corrected foundation and hash-pinned packet to independent
scratch, and passed all 80 focused tests in 1.10 seconds. Source/code review was
accepted on 3 October 2026 at the exact hashes below. Publication branch is
`codex/blackmarsh-bm27-cs`, assigned exact independently reviewed foundation
`9fec2417a29a27d7e6198f67af802362ebceb655`, whose
[Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/37103142954).
The worker independently confirmed that run's exact SHA/completed/success.
Full branch root verification passed as recorded below; exact-commit hosted
Verify remains pending at this evidence revision.
These helpers do not implement live Sear Undead, a Sorcerous
Restoration rest control or effective cantrip resolution.

## Source, ownership and batch

Read the named [PDF](../../../rules/SRD_CC_v5.2.pdf),
[G0-CS contract](C5_L5_CONTRACTS.md#cleric-and-sorcerer-feature-contracts),
[cantrip ledger](C5_L5_CONTRACTS.md#cantrip-upgrade-ledger),
[shared interfaces](C5_L5_INTERFACES.md#shared-feature-hooks),
[parallel ownership](PARALLEL_PLAN.md#file-ownership-and-integration),
[PLAN](../../../PLAN.md) and the
[ability-creation skill](../../../.agents/skills/ability-creation/SKILL.md), its
full property checklist and batch/access instructions. The named pin is
`rules/SRD_CC_v5.2.pdf`, SHA-256
`cf18e1f88a360646940b6fada63fd1bd04c1c02581ca668a9115c2f4577bf8aa`.
Fresh source reads: Cleric: Sear Undead p37; Sorcerer Features p65;
Sorcerous Restoration p66; Rules Glossary: Short Rest p187; each named cantrip
entry in the ledger below. No live webpage or another SRD replaces this pin.

Reviewed G0 author raw hashes are mechanics
`6810ec52392d71f96a0f47184a28a0940fd98dadb9324bf4fad318b9716c4775`
and interfaces `57495acf1a407f9c9c12a4e46e593f867f9941db55cc9d625ee6ab317457397d`.
Planning base `eb41608b400b0425721d98942a060ccad8a86afc` has the same text with
CRLF: raw mechanics `87dd772de06ecf7942820e0630b4243c279f43772984247e79e7c5a80991a8a6`,
interfaces `51fae29c802a32f8dd90f4e82d1b7700517b28307ad2a98564cb301a32e93974`.
Normalized LF hashes are respectively
`5e9b9e13208b8c3f4be8ed6864e21cb741b36c6f6074b83b218a958ca253a65a` and
`3abb9aa852eb53ec92f6804dc0419c8fd7ac5e5837665c2c53a84f03b34e4a52`.

Exclusive draft code is `srd/c5_cleric.py`, `c5_sorcerer.py`, `c5_cantrips.py`
and two unique `tests/test_bm27_cs_*.py` files. The actual BM26a Unit,
resource-copy/rest and complete-record interfaces were separately reviewed and
copied to a unique ignored test tree. No shared models, resource implementation,
catalog, resolver, REST, persistence, frontend, saved data or services are edited.
No abilities, progression, spell selections or higher-level access are granted.
The four accepted BM24 decisions remain fixed; Fireball remains the user's
ordinary Sorcerer selection choice, retaining lower selections. Fly is pending.

Publication uses the green worker foundation directly, not the coordinator's
pending combined integration revision. Its
[BM26a evidence](BM26A_VERIFICATION.md#ownership-and-interface-adaptations)
records reviewed additive G0-FND v2 facts: actual
`preview(..., *, level_cap: int | None = None)` intersects an explicit caller
cap with the supported build, and the retained legacy World caller passes four;
current JSON2 requires every serialized Unit field recursively, including
existing HP/nested position/drop fields, while only explicit JSON1 migration
normalizes historical sparse rows without rewriting originals. Schema5 closes
exactly eight new fields; no CS durable addition is made. Versioned shared
signature documentation is integrator-owned before consumer release. Fighter,
Rogue and Life source/tests are excluded from this branch; their published or
ignored packets and exact CI identities remain separately preserved.

| Slice | Source contract | Pure helper | Access / shared consumer | Art / runtime / earned evidence |
| --- | --- | --- | --- | --- |
| Sear Undead | G0-CS v1; reread p37 | Wisdom d8 count prepared | Actual Turn activation, original saves, common roll and damage pending | Optional dedicated icon / ordinary undead opportunity pending |
| Sorcerous Restoration | G0-CS v1; reread p65–66/p187 | Missing-SP cap and atomic chosen recovery prepared | Foundation marker reviewed; actual revisioned completed-rest option pending | Rest icon / actual repeat-rest and restart journey pending |
| Eight damaging cantrips | Named entries below | Original die count prepared | Actual owned/selectable resolver and detail consumers pending | Existing art reused; actual roll/rider screenshots pending |
| Spare the Dying | p163 | Immutable effective range/detail prepared | Admission, projection and resolution must share it; pending | Existing icon/impact; actual 30-ft targeting pending |
| Utility / unsupported cantrips | Existing G0 limitations | No blanket scaling or grants | Existing selections and limitations retained | No newly executable utility claim |

## Feature property checklist

Every row is filled; `n/a` identifies a source-inapplicable property. Source tags
are `pdf`, `user` or `common-sense`, as required by ability-creation.

| Property | Sear Undead | Sorcerous Restoration | Source |
| --- | --- | --- | --- |
| Name / section / level / kind | Sear Undead; Cleric p37; class feature, Cleric 5 | Sorcerous Restoration; Sorcerer p66; class feature, Sorcerer 5 | `pdf`, named pin |
| Id / label / prepared-known / class access | `sear_undead`; Sear Undead; triggered, n/a spell preparation; canonical Life Cleric minimum 5 | `sorcerous_restoration`; Sorcerous Restoration; rest option, n/a spell preparation; canonical Draconic Sorcerer minimum 5 | name/level `pdf`; id `common-sense`; accepted builds `user` BM24 |
| Reuse key | Existing `turn_undead` burst and Radiant impact; dedicated option icon pending | Dedicated rest icon pending; no projectile sheet | `common-sense` G0 |
| Cost / slot / when consumed / uses | Same Turn Magic Action and Channel use once; no additional action/slot/use; optional Sear decision | No combat action/slot; once between Long Rests; chosen legal positive amount commits once; Skip/full/invalid spends no use | `pdf`; atomic optional decision `common-sense` G0 |
| Concentration / duration / ritual / V-S-M | No concentration; instant damage; n/a ritual/components, class feature; original Turn duration unchanged | No concentration; instant recovery; n/a ritual/components, class feature | `pdf` |
| Shape / origin / range / radius / max | Same chosen Undead as this Turn within 30 ft of caster; n/a separate radius/count limit | Self after completed Short Rest; n/a area/radius/range/LOS | `pdf`; existing chosen-target transport `common-sense` |
| LOS / effect / targets / friendly fire | Existing legal Turn recipients, all permitted sides and caster only if actually Undead; actual sight/cover; each once | Actual resting hero, alive with at least 1 HP; n/a other creature targets/friendly fire | `pdf`; shared observer/target validation `common-sense` |
| Preview / cancel | One backend Use/Skip at actual Turn activation; Skip continues unchanged Turn, no separate cast | Backend amount 1..legal maximum in current completed-rest window; preview/Skip changes no points or marker | `common-sense` reviewed G0 |
| Resolution / save / DC / success | One common max(1,WISmod)d8 Radiant roll; damage only original Turn WIS failures; original real Cleric spell DC; save success no Sear | Auto chosen recovery; n/a dice, save, DC or damage | `pdf` |
| Critical / damage / type / upcast | No critical or upcast; common Radiant amount, typed defenses separately each target | n/a critical/damage/type/upcast; min(floor(Sorcerer level/2), missing natural SP), at L5 up to 2 capped 5 | `pdf` |
| Healing cap / temp HP / wrong cure | n/a, damage not cure/healing/temp HP | SP recovery, no HP/healing/temp HP/cure/revival | `pdf` |
| Conditions / forced move / terrain | Existing Turn Frightened/Incapacitated remain independent; this damage alone does not end this Turn; no new condition/forced move/terrain | No condition/forced move/terrain | `pdf` |
| Defense / cover / immune / full | Radiant resistance/vulnerability/immunity apply once; fear immunity does not negate failed-save Sear/Incapacitated; full HP irrelevant | Full/excess SP or missing represented SP entry offers no recovery/use; n/a cover/typed defenses/condition immunity | `pdf`; missing-resource refusal `common-sense` |
| Downed / dead / incapacity | Legal living conscious caster; living chosen Undead only; dead/zero-HP target excluded by reviewed Turn contract | Eligible completed Short Rest requires actual alive >=1 HP; no invented Action/Bonus/Reaction/Incapacitated condition requirement | `pdf` Short Rest p187; bounded guards `common-sense` G0 |
| Partial / overlapping / own area | Failed and successful saves remain separate; one roll, not independent target rolls; ordinary later damage still ends its Turn effect; unrelated sources survive | n/a area/overlap; repeated Short Rest does not reset marker; Long Rest resets | `pdf`; source isolation `common-sense` |
| Ally / enemy / scenery / empty / footprint | Undead recipient once even multi-tile; non-Undead/scenery/empty no target; no foe-only filter | Self only, no footprint or ally/scenery target | `pdf`; backend full-footprint recipient list `common-sense` |
| Ranged melee / current concentration | No attack, so no ranged-melee disadvantage; original concentration not replaced by Sear | No attack/concentration; recovery does not create or clear concentration | `pdf`; existing authored-rest consequences separate `common-sense` |
| Adventure tags / AI | Tags do not imply Undead type or immunity; no new autonomous AI consumer | Actual rest profile/window required; no free world-time or automatic recovery; no AI consumer | `common-sense` bounded scope |
| Icon / travel / impact / persist / pose | Dedicated optional icon pending; original Turn pose/burst plus Radiant impact; original Turn condition indicators, no new projectile/persistent area | Dedicated rest-option icon pending; n/a travel/impact/persist/attack pose, no battlefield effect | `common-sense` G0 |
| Demo / REST / persistence | No new demo/protocol/durable field here; actual optional existing decision continuation pending | No new protocol/durable field here; BM26a actual closed marker/copies/schema required; actual revisioned rest consumer pending | `common-sense` ownership |

`sear_dice(Unit)` uses the canonical class/subclass classifier, honoring explicit
kit over sprite and current legacy empty-kit behavior, with minimum feature
level. It does not recheck the last already-spent Channel use or Action. It
returns a count only, and does not infer Undead targets, successful saves or
apply damage. The shared owner must retain the original activation and save
facts and roll once.

`restoration_max(Unit)` uses the represented integer SP entry and actual
`sorcerous_restoration_used` closed field. Natural SP maximum is Sorcerer level
(Features p65); at accepted L5 the recovery cap is two. Missing/invalid SP is
not evidence of spending. Dead/zero-HP, unsupported, below-five, full/excess-SP
or used heroes return zero. It does not invent an incapacity or action gate for
a completed Short Rest benefit. `use_restoration(Unit, amount)` accepts only a
strict positive integer within the current cap, changes only SP and the marker,
and refuses atomically otherwise. Caller must prove the actual completed rest
and current revisioned window; a call alone does not supply that evidence.

## Named cantrip property ledger

All nine entries retain their actual source class list/owned selection, existing
id/name/kind (`cantrip`, level 0), Action, slot 0, unlimited rest uses, no ritual,
V/S, instantaneous duration and no concentration. No spell selection is gained
by the helper. Their existing art/reuse key remains their id. Full inherited
targeting/cancellation/defense/interaction/art rows in the reviewed
[G0 ledger](C5_L5_CONTRACTS.md#cantrip-upgrade-ledger) apply to every entry;
the rows below enumerate every differing result. IDs/art/REST transport are
`common-sense`; source mechanics are `pdf`. No new component adaptation.

| Cantrip / exact entry | L5 targeting / resolution | Unique interaction / shared consumer |
| --- | --- | --- |
| Acid Splash p107 | Point 60 ft, 5-ft sphere, every creature; DEX none on success, 2d6 Acid | One roll/recipient footprint once, caster/allies allowed, total cover/actual DEX cover; `game_status._resolve_area_spell` |
| Chill Touch p115 | Touch creature, melee spell attack, 2d10 Necrotic | Hit blocks healing until end of caster's next turn; miss no rider, no ranged-melee; `game_status._resolve_c2_spell` |
| Fire Bolt p132 | Creature/object 120 ft, ranged spell attack, 2d10 Fire | Normal ranged-melee/cover; unworn/uncarried ignition only in actual authored context, no inferred world fire; `game._resolve_ability` |
| Poison Spray p153 | Creature 30 ft, ranged spell attack, 2d12 Poison | Attack rather than old-edition CON save, no implicit Poisoned; `game_status._resolve_c2_spell` |
| Ray of Frost p157 | Creature 60 ft, ranged spell attack, 2d8 Cold | Speed -10 ft until caster's next turn starts, floor zero, no rider on miss; `game_status._resolve_c2_spell` |
| Sacred Flame p159 | Seen creature 60 ft, DEX none on success, 2d8 Radiant | Ignore half/three-quarters cover benefit; no ranged-melee/critical; `game._resolve_sacred_flame` |
| Shocking Grasp p162 | Touch creature, melee spell attack, 2d8 Lightning | No OA until target's next turn starts, not all Reactions; no rider on miss; `game._resolve_ability` |
| Sorcerous Burst p163 | Creature/object 120 ft, ranged spell attack, 2d8 chosen Acid/Cold/Fire/Lightning/Poison/Psychic/Thunder | Any original or eligible extra 8 can add a die; one shared extra cap at casting modifier; critical original dice doubled, no universal type/rider; `_resolve_sorcerous_burst` / `_finish_sorcerous_burst` |
| Spare the Dying p163 | Creature 30 ft at L5; automatic Stable at 0 HP and not dead | No damage/healing/revival/critical/slot; already Stable/nonzero HP/dead whole-no-op refuses; admission/projection/resolution use the same effective range |

Damaging attacks use original increased count before critical doubling; modifiers
remain once. Saves never critical. Typed defenses apply once, conditions are
source-owned, successful saves/misses preserve their existing legal feature
interactions, and no cantrip clears unrelated concentration. Multi-tile creatures
are one recipient; scenery/empty are valid only where the named entry permits
an object/area. Full HP is irrelevant to damage; immunity affects its damage,
not access; wrong cure is n/a, these are not cure abilities. Spare explicitly
distinguishes downed from dead. No tags create conditions or ownership. Existing
icons/travel/contact/column/impact and condition indicators are reused; no new
demo or AI behavior is implemented by these helpers.

`damage_count(id, character_level, base_count)` adds the printed character-level
upgrade steps only to those eight named original die counts. Caller supplies an
unscaled original count, never an already critical/upgraded count. Utility,
class-feature, leveled and unknown ids retain their original count. The source's
11/17 arithmetic is tested as metadata; it grants no progression beyond five.
`effective_definition(Unit, AbilityDef)` derives Spare range from original 15 ft,
returns an immutable replacement, retains id/cost/art/target properties and is
idempotent. It does not mutate the global catalog or the Unit. Existing spell
ownership is checked by the shared caller. Other definitions are unchanged.

Utility selections (`guidance`, `light`, `dancing_lights`, `mage_hand`) retain
their reviewed executable/context limitations, with no L5 numeric upgrade.
`mending`, `resistance`, `elementalism`, `message`, `minor_illusion`, `true_strike`
are not newly executable/selectable here. No claim of a complete class catalog.

## Shared patch requests from actual audit

Audit date 3 October 2026; locators refer to accepted planning base `eb41608`.
The shared owner must reread them on its integration revision.

1. At actual Turn activation (`game_l2._resolve_turn_undead:713`), offer Sear
   Use/Skip before its common optional roll. Retain one selected activation,
   legal recipient set and original WIS save facts. Spend the existing Turn
   Action/Channel once; never turn Sear into a separate cast. Roll
   `sear_dice(caster)` once and apply the same result only to original failures,
   including a fear-immune creature if its save failed. A save success gets no
   Sear. Revalidate current legal actor/recipients without rerolling a committed
   save/activation. Current recipient loop omits a `dead` guard for positive-HP
   malformed/runtime dead records; shared actual legality must reject them.
2. `_hurt` (`game.py:3176`, Turn ending at `:3205`) currently ends the Turn source
   on positive damage. Deliberately protect only this activation's own Sear
   damage from ending its Turn effect. Preserve ordinary later damage ending
   Turn and independently owned conditions; no broad no-damage-trigger flag
   may suppress concentration, Sleep waking, temp HP, death or other effects.
   Apply Radiant defenses/temp HP/HP/death/concentration once per recipient.
   Existing `frightened_of`/timed representation needs source-aware integration,
   not blind reapplication after damage. Test failed/saved/fear-immune/non-Undead,
   mixed defenses, death, later damage and independent overlapping sources.
3. Authored Short Rest `district_services.rest:181` already advances one hour,
   retains actual alive >=1-HP participants and opens `short_rest_heroes`;
   `_resting_hero:251` revalidates eligibility. Integrate Restoration as an
   optional chosen amount in this existing window, through a strict backend
   intent and `DistrictSession._transaction` revision/atomicity (`district.py:288`,
   rest methods `:714–744`). No additional time, cost or combat action; no
   automatic `recover_short_rest` recovery/marker reset. Preview/Skip/full-SP
   retains SP and marker; Use rechecks window, real hero, marker, maximum and
   integer amount then commits SP+marker once. `finish_rest`, unrelated actions,
   stale/duplicate/closed-window choices must refuse without mutation.
4. BM26a owns durable marker/schema/copies/Long Rest reset. Retain the marker
   through arena transfer, repeated completed Short Rests, named save/load and
   process restart. Real authored Long Rest resets marker and natural capacities,
   ending Font excess through its existing behavior. Test 0/1/2 chosen SP,
   insufficient missing points, repeated/rest-window races, actual current and
   precombat complete saves and old-record migration; do not infer a missing
   legacy marker inside this helper. No claim of true process restart from the
   same-process JsonStore reconstruction test below.
5. Feed original increased counts into every actual damage consumer, prior to
   critical doubling: Fire Bolt `_resolve_ability` (`game.py:3307`), Shocking
   Grasp `:3325`; C2 attacks (`game_status._resolve_c2_spell:28`) for Chill Touch,
   Poison Spray and Ray of Frost; Acid Splash area (`game_status.py:99`);
   Sacred Flame (`game.py:3715`); Burst (`:4201`). Use actual owned character
   level, no sprite-derived grants or blanket scaling of spells/features.
   Keep legitimate Potent Cantrip success/miss branches using the same original
   count; actual attack/save/reroll logs and backend detail must match rolls.
6. Burst `_finish_sorcerous_burst:4234` currently tests only `faces[-1] == 8`.
   At L5, first-of-two 8 followed by non-8 must still trigger its additional die;
   critical original dice also participate. Every qualifying 8 opens its next
   extra roll within one casting-modifier maximum across this attack, including
   further extra 8s. Preserve actual chosen allowed type and Empowered reroll
   facts in the retained attack; current hardcoded Fire is not a full source
   implementation. Test [8,1], [1,8], [8,8], chained 8s, cap zero/reached,
   critical, miss/no explosion, optional permitted rerolls and mixed type
   defenses. No independent cap per original die or unrelated-attack carryover.
7. Spare catalog currently fixes 15 ft (`srd/c2_catalog.py:38`). Reuse one
   `effective_definition` for backend legal target projection, detail, admission
   and actual resolution, including 30-ft L5 boundary, total cover, target HP,
   dead and Stable guards. No frontend range math, heal or revival. Keep all
   other effective spell-rank/ownership changes in their reviewed shared scope.
8. Sole visualizer owner renders/restores dedicated Sear/Restoration controls,
   existing cantrip art and real effective counts/range. Read screenshots of
   ordinary Turn Use/Skip, actual rest choices, damage/critical/Burst outcomes
   and 30-ft Spare targeting. Real runtime, current/precombat named load,
   process restart and earned quartet L5 tool-use acceptance remain required;
   seeded ordinary-UI Sear evidence needs an Undead opportunity and is separate
   from an earned botanical Plant annex. No oracle file is a worker input.

## Local verification and writing

An isolated copy of the separately reviewed corrected BM26a foundation supplies
actual Unit, canonical classifier, resources and JsonStore; 1,022 copied files
and the 21 reviewed foundation files were hash checked. Five CS draft files
were then copied by hash into unique ignored scratch. Two meaningful focused
suites passed: **80 tests in 0.85 seconds**. Coverage includes actual canonical
kit override/minimum level/life guards, Wisdom minimum, post-spend Sear count,
actual represented SP/once marker, partial atomic use, wrong/invalid/full/Skip,
existing Short/Long Rest resource behavior, arena/durable copies, same-process
JSON reconstruction, all eight cantrip counts, precritical arithmetic,
unchanged unrelated ids, immutable/idempotent actual AbilityDef range/detail and
no ownership grants. These are helper/foundation checks, not actual Turn,
authored-rest decision, Burst, targeting or true process-restart acceptance.

On the assigned CS-only publication branch, focused tests passed **80 in 0.80
seconds**. Full `uv run --project engine-backend --locked python scripts/verify.py`
then passed: **2,000 backend tests, 3 skipped in 862.95 seconds**, plus every
reviewed-text, strict schema, asset/894-image decode, fixture, source coverage/
freeze, capability, adapter, fresh Next types, strict TypeScript, zero-warning
lint and frontend assertion check. No `--browser` or local service was used.
Exact five reviewed code/test hashes remain unchanged. The isolated root log is
`tmp/bm25q/bm27-cs-publication-verify.log`, SHA-256
`3c9c9fe8f118ba5816f438c313e7bfbb90c0b69d6d23c455b35a9b9ed20a5558`.
Final link/anchor/whitespace review passed; all16 immutable BM23 source/copy
file sizes/hashes were rechecked unchanged without opening SQLite. Commit/push
and exact-commit hosted Verify still gate publication acceptance; real shared
consumer/runtime/visual/persistence/earned gates remain pending.

Draft code/test SHA-256:

| File | SHA-256 |
| --- | --- |
| `srd/c5_cleric.py` | `46b5da1413f115fdb27c1403ec02a5b5cb3051ba480620f4fc6b918b65cd1267` |
| `srd/c5_sorcerer.py` | `12bd35ead00b8bb663ace4b2047fdff8798b6e9c9475a043884491a2f1f5b7da` |
| `srd/c5_cantrips.py` | `ad8473ae8a00a7d353dbb77206677daba36ed08772340d6f208650bdd2c68df4` |
| `tests/test_bm27_cs_features.py` | `de34042075e15fffc23cdb987ee6f06de723c6ed9c31f31d33de7068a80ea45d` |
| `tests/test_bm27_cs_cantrips.py` | `92b2a05f888d9665c1568d1202d153ec0f815c11329b515b6de2e3d14722ec68` |

Applied [text-authoring](../../../.agents/skills/text-authoring/SKILL.md) and the
[writing guide](../../../docs/writing/guide.md) to Spare's effective description.
The BM25q writing pass retains the source's distinction: "30 ft. Stabilize a
creature at 0 HP that is not dead." A separate same-agent continuity/editorial
pass checked range, zero healing, zero revival and idempotent regenerated text.
No independent writer or editorial model is claimed. Coordinator separately
reviewed Spare's wording/source and immutable effective definition; HUD
wrapping/consumer migration remain pending. No new lore or rule.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
