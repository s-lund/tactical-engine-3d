# BM25a — shared level-five interfaces

Interface revision: `bm25a-g0-v1`, with additive `g0-fnd-v2` below; original base
`810f991f981831af879e77e3f38ea51b57c7561c`. Author: BM25a sub-agent.
Coordinator separately reviewed and accepted G0-FND/F/R/CS/L/D-FEAR/S on
2 October 2026; Fly consumer remains held. Companion [mechanics](C5_L5_CONTRACTS.md).
These are required implementation signatures and state, not existing APIs falsely
claimed live. Existing APIs named explicitly retain their public shapes unless
the table calls for an additive extension. No new plugin framework is required.

## Foundation release G0-FND

| State / signature | Owner and destination | Invariant / consumers |
| --- | --- | --- |
| `Unit.spell_slots_3: int = 0`, `spell_slots_3_max: int = 0`, nonnegative strict persisted values | BM26a, `models.py`; public UnitView projection where existing slots appear | Caster L5 natural max 2; other supported attained builds 0. Rank 1/2 values preserved. BM28 modules receive same Unit. |
| `CastAction.slot_level: Literal[1,2,3] | None` | BM26a backend model; BM31b sole frontend types/intent owner | Omitted rank keeps existing ability minimum/default; explicit paid rank must legal/available; old 1/2 intents unchanged. |
| `XP_TO_LEVEL[5] = 6500`; `level_for_xp(party_xp:int,party_size:int)->int` | BM26a `adventure/progression.py` | Reports earned cap 5, no six. Actual confirm cap is per accepted class/subclass, not XP helper shared by all builds. |
| `advancement_cap(unit:Unit)->int` (new helper) | BM26a progression/advancement | Returns 5 for exact quartet;4 for other currently supported builds. Checked by preview/commit/backfill, no sprite-only eligibility. |
| `preview(unit,earned_level,party_xp,party_size,can_confirm,*,level_cap:int|None=None)->LevelUpView` | BM26a `adventure/advancement.py`; additive G0-FND v2 | Sequential next-level, previous pending choices, revisioned gains, truthful unsupported reason. Optional caller cap intersects the actual supported build cap; the legacy World explicitly retains four. |
| `advance_level(unit:Unit,level:int)->None` | BM26a `adventure/resources.py` existing signature | Preserve spent amounts across ranks 1, 2, 3 and uses; add new capacity; retain Font excess, hit dice spent, damage/drain and owned picks. |
| `feature_capacity(unit:Unit)->dict[str,int]`, `recover(unit,fresh)->None`, `recover_short_rest(unit)->None` | BM26a `adventure/resources.py` existing signatures | Max/current SP 5 at L5; existing recovery remains. Long Rest removes excess and resets new Restoration marker; Short Rest **offers** optional Restoration through named consumer, never silently takes it. |
| `limits(kit,level,*,divine_order,primal_order)->tuple[int,int,int]` and `eligible/always_prepared/pending_view/apply_choices/grant_selection` | BM26a `srd/spell_access.py` existing signatures | Accepted casters support 5: prepared 9, cantrips 4/5 plus current order choice, rank 3 ordinary Fireball for Sorcerer; Life/Draconic mandatory pair always prepared. Existing legal lower picks preserved. |
| `CharacterRecord` build, `Party.units` durable resources, `_sync_record(state,unit)` | BM26a `models.py`, `district_progression.py` | Record build/XP and durable Unit resources retain their existing distinct authority; no duplicate mutable slot bag in record/frontend. Mirror new build fields deliberately. |
| `sorcerous_restoration_used: bool` (durable Unit field) | BM26a model/resources; BM27-CS optional rest consumer | Defaultsfalse in explicit migration; legal L5 use sets once; Long Rest clears; arena/durable copies and restart preserve. Bool separate from general feature-use capacity loop. |

BM26a coordinates changes to exact helper names with integrator before consumer
implementation. A feature module may prepare against these signatures, but its
completion requires actual hooks and real Unit/persistence tests.

G0-FND v2 records the independently reviewed foundation publication
`9fec2417a29a27d7e6198f67af802362ebceb655`, whose exact
[Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/37103142954).
Campaign state/manual digests now use version five with explicit 4→5 migration;
legacy JSON SavedParty/SaveRecord use version two with explicit sparse-v1
normalization and recursively complete current Unit fields. CharacterRecord
retains version one. Unknown/corrupt current data refuses without rewriting.
The eight closed new Unit keys below are unchanged. Other G0 slices retain v1
unless separately versioned below;
Fly remains held. This records real foundation interfaces, not completed spell,
feature, visual or earned-player consumers.

The additive [G0-L v2 release](C5_LIFE_INTERFACES_V2.md) requires the explicit
server-checked `body_eligible` keyword and known supported death provenance for
`revivify_reason`; its original v1 signature below is historical. Other Life
helpers retain their existing signatures. This is a separately reviewed helper
contract, not a completed live cast or persistence gate.

The separately reviewed [G0-F v2 consumer release](BM27_FIGHTER_CONSUMER_PREPARATION.md)
records the actual `_offer_feature_move(actor, feature, *, paths=None) -> None`
signature and typed movement award, superseding the proposed v1 signature below.
Its publication `b545a5e53f92ab148859b32ed38ffd98b3d7656d` passed
[exact Verify](https://github.com/s-lund/tactical-engine/actions/runs/37107534334).
Engine intent and isolated diagnostic HUD/map checks are recorded there;
earned campaign and authored-object Attack consumers remain separate gates.

## Shared feature hooks

The following are exact proposed callable contracts. Feature authors implement
the pure rule/helper in their reserved module and return shared patch requests.
`AbilityDef`, `Unit`, `GameState`, `DecisionOption` and existing result types are
the current types; any new output record is a typed Pydantic model owned by its
module. All parameter validation occurs again at Use/confirm. The integrator may
rename a hook only by recording the affected interface revision first.

| Proposed signature | Owner / shared integration | Behavior and prerequisites |
| --- | --- | --- |
| `c5_fighter.attack_limit(unit: Unit) -> int` | BM27-F; integrator's weapon action admission | 2 for accepted Fighter 5, otherwise 1; applies own-turn Attack Action only. Shared budget remains typed server-only GameSession state, not durable Unit budget. |
| `c5_fighter.tactical_shift_distance(unit: Unit, speed_squares: float) -> float` | BM27-F; actual Second Wind finish/optional move | Half current effective Speed; zero if feature unavailable. Admission evaluates the whole action: full HP or blocked healing still permits activation when a legal beneficial Shift route exists; existing healing-only guards require shared correction. |
| `GameSession._offer_feature_move(unit: Unit, *, feature: str, budget: float, suppress_oa: bool) -> GameState` | Integrator shared decision/movement owner | Backend computes legal full-footprint paths and offers Use/Skip; revalidates living actor, effective Speed, path start/cost/footprints/occupancy on Use and every playback beat. Award distinct from normal movement, Champion and other awards; no client pathfinder. Current `game_playback._validate_queued_walk` immediately returnsTrue for `free=True`: required shared fix; free spending does not bypass legality. |
| `c5_rogue.strike_options(attacker: Unit, defender: Unit, *, sneak_dice: int, has_personal_kit: bool) -> list[DecisionOption]` | BM27-R; integrator after hit/before damage | None/Poison/Trip/Withdraw permitted only with eligible remaining Sneak dice and level. Trip size limit; personal kit actual ownership. AtL 5 choose one only. |
| `c5_rogue.strike_dice(sneak_dice: int, option_id: str) -> int` | BM27-R; shared retained attack continuation | Subtract 1 before rolling and before crit doubling; skip unchanged. Roll/hit/action committed once; refresh cannot reroll or change choice after damage. |
| `c5_rogue.strike_dc(attacker: Unit) -> int` | BM27-R; shared save hook | 8+PB+DEX; Poison CON and Trip DEX immediately after damage; Poison repeats end of the target’s  turn. |
| `c5_rogue.can_dodge(defender: Unit, attacker: Unit, *, hit: bool, visible: bool, attack_roll: bool) -> bool` | BM27-R; integrator Reaction/damage hook | Live eligible Rogue 5, available Reaction, seen attacker, actual attack hit. Defender sight uses shared observer, not remembered/discovered sprite. |
| `GameSession._offer_uncanny_dodge(defender: Unit, *, continuation: str, context: dict) -> GameState` | Integrator `game_reactions.py` | Copyable server-only completed-roll context, stable Use/Skip, one resume. Original attack/damage rolls retained. Use sets Reaction unavailable. Mitigation once before HP/tempHP/death/drain/concentration. |
| `c5_cleric.sear_dice(caster: Unit) -> int` | BM27-CS; integrator Turn Undead | max(1, WISmodifier) at Cleric 5, otherwise 0. Optional Sear before Turn resolves; shared one roll across all original failed saves. |
| `c5_sorcerer.restoration_max(unit: Unit) -> int` | BM27-CS; BM26a state/rest hook | min(2, missingSP) at L5 if unused; otherwise 0. Actual Use amount validated, never silent automatic recovery. |
| `c5_sorcerer.use_restoration(unit: Unit, amount: int) -> None` | BM27-CS; authored Short Rest transaction | Must be offered after completed rest; legal positive amount<=max; sets durable marker. Invalid/Skip no state change. |
| `c5_cantrips.damage_count(ability_id: str, character_level: int, base_count: int) -> int` | BM27-CS; integrator actual named attack/save/burst resolver | Named damaging cantrip upgrades, no blanket scaling of guidance, class-feature Divine Spark or leveled spells. Correct crit/explosion/casting-modifier behavior preserved. |
| `c5_cantrips.effective_definition(unit: Unit, ability: AbilityDef) -> AbilityDef` | BM27-CS; shared targeting/detail/resolve | Spare the Dying 30 ft at L5; source/id/art remains original. All projections and resolve use same effective definition. |

Reaction ordering retains actual attack: establish hit; resolve optional Shield;
if still hit establish Sneak eligibility and pre-damage Cunning Strike choice;
roll remaining damage and eligible reroll decisions; offer Uncanny Dodge;
apply shared damage/defenses and HP effects once; apply Cunning Strike rider;
offer immediate Withdraw and other independently triggered movement in a stable
queue. No hit or die cost on Shield-converted miss. Shared damage result can carry
multiple typed components; halving belongs to one attack's damage, not to every
later unrelated hit. Integration must test odd totals and mixed components against
the current defenses pipeline before declaring the Reaction accepted.

## Slot, material, time and spell hooks

| Proposed signature / state | Owner / integration | Invariant |
| --- | --- | --- |
| `SlotContext(paid_rank: Literal[1,2,3], effective_rank: int)` | Integrator shared ability/effect code; BM28 uses it | Effective rank may 4 for Twinned Fly with paid 3. Every consumer receives both; slot choice cannot silently charge effective 4 or slot 2. Existing `AbilityDef.paid_slot_level` is reused where correct. |
| `c5_selected_spells.font_cost(rank: int) -> int` | BM28-S / shared Font dispatch | Costs 1→2, 2→3, 3→5; minimum class levels 2/3/5. Convert gain equals paid rank, cappedSP. |
| `c5_selected_spells.fireball_dice(effective_rank: int) -> int` | BM28-S / shared area resolver | 8+(effective_rank−3), rank>=3 only; point sphere then real typed fire/save/half/objects; Metamagic adapted at actual consumers. |
| `c5_life_spells.mass_word_healing(caster: Unit, *, effective_rank: int, dice) -> int` | BM28-L / shared multi-target cast | 2d4 + (rank−3)d4 + casting modifier + qualifying Disciple 2+rank; one cast roll per common area-healing rule, per-recipient current-max cap. |
| `c5_life_spells.revivify_reason(caster: Unit, target: Unit, *, now_round: int, personal_diamond: bool, willing: bool) -> str | None` | BM28-L / shared corpse projection and transaction | Dead, known actual death within 10 rounds, currentmaximum>0, eligible body, no old-age death, actual personal material and spirit willingness. Unknown provenance refuses. No ordinary healing dead-target filter. |
| `c5_life_spells.revive(target: Unit) -> None` | BM28-L / shared atomic commit | Exactly 1HP; deadfalse; death counters/zeroHPsource reset; retain Prone/drops/unrelated ongoing effects/drain. No Disciple additive revival HP. |
| `GameSession._record_death(unit: Unit, *, cause: str) -> None` | Integrator death/drain/turn hooks; BM26a durable fields | First actual alive→dead transition stamps authoritative campaign-relative round once. Already dead/refresh/settle cannot move timestamp. All death paths, including maximum 0 and failed death save, covered. |
| `GameSession.campaign_round_origin: int` (server-only) | Integrator arena entry/time owner | Bound to `State.elapsed_rounds` at arena construction; effective now = origin + existing round progress. Existing `DistrictSession.combat` already advances round delta and final partial round; do not double tick. |
| `death_round: int | None`, `death_cause: Literal['unknown','combat','hp_max_zero','old_age']` (durable Unit) | BM26a schema 5, integrator fills transitions | Nonnegative actual stamp; unknown legacy None. Existing engine does not simulate aging/dismemberment: old-age/body-loss refusals are explicit known-data guards; no claim to a general corpse/aging simulator. |
| `revivify_consent` pending decision kind | Integrator shared optional choices, BM28-L | Attempt-specific spirit Accept/Refuse through existing DecideAction. Server-only context, no new durable consent choice. Known refusal/Cancel prevents legal confirmation/spending under existing guaranteed-no-op lock. Unknown NPC willingness cannot be fabricated. |
| `personal_material(hero_id: str, item_id: str, minimum_gp: int) -> ItemStack | None` | Integrator actual inventory service | Queries caster's accessible actual item, not party currency/proficiency/other stash. Material consumption+paid slot+revival in same campaign transaction; rollback/retry preserves item exactly once. |
| `c5_draconic_spells.fear_turn(game, unit: Unit, source: Unit) -> GameState` | BM28-D / integrator Initiative/endturn/sight hooks | Forced Dash/safest movement away, no move if nowhere; no LOS end-turn WIS retry. Frightened source tracked, turn consumed once, save not every playback settle. |
| `DroppedHeldItem(item_id: str, held_slot: Literal['main_hand','off_hand','shield','light'], position: Vec2 | None)` | BM26a Pydantic model; shared equipment/ownership consumer integrator | Represents one actual held item per declared slot, validates real owned item/quantity through inventory service. Unit owns item, optional position is arena-only. No independent inventory count or inferred focus possession. |
| `Unit.dropped_held_items: list[DroppedHeldItem] = []` | BM26a schema 5; integrator actual drop/retrieval | Durable retrieval obligations survive Fear expiry, rest and restart. Preserve legacy `dropped_weapon`/position obligation; new empty list never clears it. Normalize old arena position at boundary deliberately, not drop obligation. |
| `drop_held_items(unit: Unit) -> list[DroppedHeldItem]` | Integrator equipment/arena ownership; BM28-D requests | Actually represented main/off-hand weapon, held shield and lit torch; no carried inventory dump. Remove corresponding equipment effect, retain owned item/tile; no duplicate salvage. |
| `Unit.flight_altitude_feet: int = Field(default=0, strict=True, ge=0)` | BM26a schema 5; integrator measured movement/fall | Actual declared altitude, not decorative y-offset. Zero structural migration default, no automatic flight. |
| `Unit.movement_mode: Literal['ground','flight'] = 'ground'` | BM26a schema 5; integrator movement hook | Structural default ground; switch only through legal live Fly/mode intent. Shared source-owned Fly effect stores caster/duration/hover; no duplicate expiry timer. |

Dropped-held-item obligations and altitude are explicit typed fields. Inventory
is not stored in non-condition status-source dictionaries. A dropped item is
removed from the obligation only on real retrieval/ownership reconciliation,
never because Fear ended. Existing scalar dropped-weapon obligation stays
compatible. An item's actual quantity and stock owner remain inventory authority;
the drop record governs availability/location, without cloning the same item.

Weapon pickup can use the SRD Attack-action equip allowance before an attack;
ordinary first object interaction and additional Utilize interaction follow
Interacting with Things, rather than declaring every dropped object a free
automatic retrieval. Existing `retrieve_weapon` consumer is audited for this
specific extension. A shield's don/doff distinction follows its named equipment
entry. No new generic V/S/M or focus enforcement: unrepresented carried focus is
not automatically held. Focus/loose held props are a declared consumer gap, not
inferred possession; no affected botanical requirement may silently depend on it.

## Durable versus server-only closure

G0-FND schema 5 reserves the complete known new Unit key set:
`spell_slots_3`, `spell_slots_3_max`, `sorcerous_restoration_used`, `death_round`,
`death_cause`, `dropped_held_items`, `flight_altitude_feet`, `movement_mode`.
New Poison/Fear/Fly condition source metadata reuses actual status sources with
validated caster/save/duration/hover fields; inventory/altitude remain explicit
typed state. Their shape/cleanup and save tests are separately reviewed.
Attack budget, optional move awards, original-roll Reaction contexts, cast slot
choice and attempt-specific spirit consent stay typed server-only GameSession
state, restored only by the existing engine-bound replay or reset at arena entry.

No subsequent worker may add a new durable Unit/State key to a released schema 5
without an explicit schema increment/migration and affected old-digest tests.
Flight's exact status payload is held pending the accepted scope and must be
reviewed before its consumer starts. A typed-source-payload approach is a proposed
implementation representation, not permission to bypass strict persistence.
Dead heroes cannot gain current HP or revive through advancement: only maximum HP
and build changes occur if dead; living damage/drain remain preserved.

## Migration and freeze release

| Surface | Versioned release requirement | Owner |
| --- | --- | --- |
| Campaign records | New schema 5: explicit 4→5 migration introduces exactly the closed Unit key set above; recursively includes precombat snapshot. Existing complete old fields remain required. Idempotent, conflicting future fields refused, bytes preserved on error. | BM26a `adventure/campaign_state.py` |
| Manual saves | New digest version 5 hashes schema 5 state; verify old version 1–4 digest against historical shape **before** upgrading; never change old historical digest definition to new default-filled data. | BM26a `campaign_manual_saves.py` |
| Character/legacy JSON records | Explicit migration/default semantics for new build/death fields if their schemas gain them. Current schema 1 files remain readable, unknown future records refused/preserved; JSON transaction participant validation upgraded coherently. | BM26a `persist.py`, `storage_records.py`, models |
| Old deaths | Known dead records gain `death_round = None` (unknown); do not assign current clock. Living records also None. Refuse Revivify without a provable actual death time. | BM26a and shared death integration |
| Live combat/pending old save | Existing engine fingerprint remains binding; no generic replay migration claim. Quiet checkpoint/manual branch accepted; old combat replay refused truthfully under changed engine. | BM26a/integrator |
| Candidate contracts | Candidate v1–v5 limits, schema files, old raw imports and hashes remain untouched. BM26b creates next-version admission with entry-level 5 and strict actual reference/operation resolution. | BM26b |
| Release packet | Coordinator records reviewed slice version, exact doc SHA and integrated SHA with passed Verify. All G0 input hashes frozen for that worker packet; changed interface increments only affected slice and affected tests. | Integrator |

Foundation acceptance requires XP 6499/6500, supported/unsupported roster, pending
L4 choices, stale/duplicate confirm, PB/DC/HP/drain/Hit Dice, caster choices/counts,
spent/new/excess slots and SP, short/long rest, complete/damaged/old/future saves,
manual old digest and actual restart. New complete snapshots missing a field must
fail; silently defaulting them could refill spent resources. QA uses isolated
data/basetemp/ports and preserves BM23 source data.

Optional movement acceptance additionally changes actor state/Speed/position and
occupancy between offer, Use and later playback beats, including death,
Incapacitated, Grappled/Restrained and newly blocked full footprints. No stale
award or `free=True` path may move an ineligible actor or clip blocking geometry.
The shared playback owner supplies this fix before Tactical Shift/Withdraw
integration can pass; OA suppression and free resource cost remain distinct from
path legality.

At L5, Second Wind with full HP or blocked healing and a legal beneficial Shift
route restores 0 HP, spends its Bonus Action/use once and offers Shift. Skipping
that awarded move after activation does not refund the use. Whole-action refusal
applies when neither healing nor legal awarded movement can benefit. Existing
healing-only admission/resolver guards must be corrected by the shared owner;
downed/incapacitated actors still cannot activate it.

## File reservations and implementation handoff

| Owner | Exclusive implementation destinations | Shared patch request / dependency |
| --- | --- | --- |
| BM26a foundation | `engine-backend/{models,persist,storage_records,campaign_manual_saves}.py`; `adventure/{progression,resources,advancement,level_choices,district_progression,campaign_state}.py`; `srd/spell_access.py`; uniquely named foundation tests | Shared spell catalog metadata, kit grants and turn/death hooks go to integrator; reserve specific additional file before any change. |
| BM27-F | `engine-backend/srd/c5_fighter.py`, `tests/test_bm27_fighter.py` | Shared action budget/turn-reset/Second Wind/decision hooks integrator; foundation fields reviewed first. |
| BM27-R | `srd/c5_rogue.py`, `tests/test_bm27_rogue.py` | Shared damage continuation/decisions/Reaction/tool ownership integrator. |
| BM27-CS | `srd/c5_cleric.py`, `c5_sorcerer.py`, `c5_cantrips.py`; unique BM27-CS tests | Actual Turn Undead, rest option, effective definition/dice resolver hooks integrator; source-owned poison end-turn hooks shared. |
| BM28-L | `srd/c5_life_spells.py`, `tests/test_bm28_life_spells.py` | Shared dead target projection/diamond inventory/death time/atomic transaction integrator; no independent models/resources edits. |
| BM28-D | `srd/c5_draconic_spells.py`, unique BM28-D tests | Shared forced turn, held-item ownership, measured flight primitives integrator; Fly scope release required. |
| BM28-S | `srd/c5_selected_spells.py`, unique BM28-S tests | Shared catalogs, Metamagic, actual upcast dispatch and burning-object consumers integrator. |
| BM26b/BM29 | New versioned validator/candidate/guide and new exact botanical modules/tests | Stable G1 identities/operations; reference registration needed before G2. No edits historical evaluated freezes. |
| BM32a integrator | `game.py`, `game_reactions.py`, `game_decisions.py`, shared SRD catalogs/effects, composition/registry/clock dispatch, root/campaign plans and root asset index | Reviews small patch requests and owns shared dispatch. Record each interface/base revision. |
| BM31b visualizer | All `map-visualizer/`, public asset copies/index/types/controls; sole screenshot operator | Exact backend wire fields/art packet from others. Sync root index with integrator; personally read PNGs. |

These proposed module/test paths are not created by BM25a. Exact write allowlists
must be assigned at dispatch; all other files remain integrator-owned.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
