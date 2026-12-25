# BM25c — botanical district contracts and asset briefs

**Reviewed `bm25c-g1-v1`, revised 3 October 2026; publication/G1 release pending.** Author: Codex worker
`/root/bm25b` under the coordinator's BM25c draft reservation. This draft uses
the separately reviewed [BM25b design](BOTANICAL_DESIGN.md), task commit
`a262def7e30a697924db7b0aee961dfb58e1fa76`, whose exact hosted gate passed
[Verify](https://github.com/s-lund/tactical-engine/actions/runs/37059076638).
Final BM25c branch/base, separate review and exact-commit
CI belong in [BM25c verification](BM25C_VERIFICATION.md) before release.
Separate source/contract reviewer: coordinator `/root`, accepted unaffected
G1-ID/WORLD/CREATURE/ANNEX/assets on 3 October, with the requested Attack p177 /
Unarmed Strike p190 citation correction applied. It is an authoring
specification, not a schema or currently implemented API.

Preserve [BM24's four decisions](BM24_RECONCILIATION.md#accepted-decisions).
Original source facts remain the single [0814 paragraph](intake/extracted/Blackmarsh_Ver_11.rtf.txt#L214).
All detailed identities, inhabitants, procedures, routes and rewards below are
reviewed additions. Historical BM19's literal-source undead selection is its
earlier slice; BM24/parallel execution explicitly author 0814's unspecified
occupants. No new source claim about named spiders/trees is made. Original
Blackmarsh credit/modifications and verbatim SRD attribution in BM25b apply.

## Scope, pins and release slices

Campaign `blackmarsh`; new package `blackmarsh_botanical`, version 1; catalog
`blackmarsh_botanical`; text prefix `bmb`; declared party size 4/entry level 4.
Runtime accepts existing party sizes 1–4 without manufacturing members or
redistributing old XP. Earned-level/player proof covers the BM23 quartet at
2,775 XP each and confirmed L4; other sizes/builds/XP do not inherit that claim.
Other builds retain XP and the actual advancement refusal from G0; any player
entry restriction must be explicitly reviewed with the registry owner.

Proposed pin set: `blackmarsh_opening@1`, `blackmarsh_undercastle@3`, accepted
`blackmarsh_undercastle_l2@1`, `blackmarsh_botanical@1`. Join only at a quiet
exploration checkpoint through the existing versioned join procedure. Do not
edit old pins, text, saved branch bytes or the retired undercastle resolution.
No package entry/default restores portable state. Joining adds only this
package's empty owned tables and declared disclosures.

Read-only import: from undercastle@3, `site.bm.castle`, `loc.bmu.gate` and
`actor.bmu.ilvaren`; from opening@1, `loc.bm.harbor` only if the final registry
requires it for the entry envelope. Primary new travel starts at the imported
gate, so no new town coordinate or duplicate Ilvaren actor is required. Import
existing gate label and verbatim speaker profile, prove transitively owned site
against actual composed pins. New actions/scenes append to gate choices without
hiding earlier menus or writing their quests/facts. No lower-works Thale reuse.

| Slice | Contract contents | Additional release dependency |
| --- | --- | --- |
| G1-ID | Stable package/site/location/actor/item/observation/reward identities below | Green BM25b/integrated base and separate source/design review. |
| G1-WORLD | Exact world actions, resource/time/retry/settlement/disclosure | Reviewed operation shapes with BM26b/BM29b owners; no metadata substitute. |
| G1-CREATURE | Exact two-family rules, arenas, webs, aftermath and consumer mapping | Creature owner plus shared footprint/movement/reaction review. |
| G1-ASSET-* | Individually named identities/scene/geometry briefs below | Relevant ID/scene slice accepted; no need to wait for unrelated spells. |
| G1-ANNEX | Offered one-time ground follow-up after full report and actual L5 confirmation | Released G0-FND advancement predicate and G1-ID/WORLD/CREATURE; independent of Fly. |
| G1-FLIGHT | Optional measured flight consumers, only when separately specified | Held for the user's Fly adaptation and released G0-D-FLY/BM28-D. No required route or annex admission depends on it. |

G0 draft `bm25a-g0-v1` proposes durable `Unit.class_level`, exact supported
class/subclass pairs and additive schema-5 `flight_altitude_feet`/`movement_mode`.
Coordinator separately reviewed unaffected FND/F/R/CS/L/D-FEAR/S. Their task
commit `dd803c965f686341b000d23a445793e2ae695868` passed
[Verify](https://github.com/s-lund/tactical-engine/actions/runs/37061085110);
combined integration evidence is required before release. Fly scope remains
held. Never infer confirmation from XP or flight
from a field's presence. `Grid.heights` uses actual feet for declared surfaces;
G0/BM28-D owns final clearance/landing/falling semantics. A released slice lists
its exact source/contract SHA and relevant resolved G0 version.

## Identity inventory

| Entity family | Exact IDs / ownership |
| --- | --- |
| Site | `site.bmb.dwellings`, source key `blackmarsh.hex.0814`. |
| Locations | `loc.bmb.apron`, `.fork`, `.herbarium`, `.glasshouse`, `.cistern`, `.court`, `.east_walk`, `.annex`. Glasshouse residence/court cottage remains belong to those outdoor-plot locations, so four survey observations genuinely include four dwellings. |
| Core encounters | `encounter.bmb.herbarium`, `.glasshouse`, `.court`; optional `.annex`. |
| Creature actors | `actor.bmb.spider_1`, `_2`; `actor.bmb.glass_tree_1`, `_2`; `actor.bmb.court_tree_1`, `_2`; `actor.bmb.annex_tree_1`, `_2`. Each is a unique instance, never respawned. |
| Exact creature bindings | `Giant Spider` → `giant_spider_natural`; `Awakened Tree` → `awakened_tree_natural`. New enemy stems follow `{species}_{loadout}` with loadout `natural`; source families' catalog/UnitKind/portrait/bindings agree. |
| Quests | `quest.bmb.survey`, `.ledger`, `.samples`, `.safety`, `.annex`; independent statuses/visibility below. |
| Observations | `observation.bmb.herbarium`, `.glasshouse`, `.cistern`, `.court`. No old observation is rewritten. |
| Ordinary knowledge facts | `fact.bmb.east_plan`, `fact.bmb.west_support`, `fact.bmb.research_method`, owned/read in the ordinary facts table. They are separate IDs from the campaign-fact row below, despite sharing a namespace prefix. |
| Campaign facts | `fact.bmb.admitted`, `.safe_access`, `.experiment_isolated`, `.annex_admitted`; this package is their only writer. |
| Existing-semantic boolean flags | `flag.bmb.samples_documented`, `.herbarium_alerted`, `.vents_closed`, `.drain_open`, `.frame_released`, `.annex_inspected`, `.annex_repaired`, `.offer_refused`. These store only the eight already reviewed boolean milestones/acknowledgment, not HP, repair history or web objects. |
| Items/sources | `item.bmb.ledger` / `source.bmb.ledger`; `item.bmb.sample_record` / `source.bmb.sample_record`; `item.bmb.cabinet_key` / `source.bmb.cabinet_key`. One transferable source each, reliable desk/shelf, return-to-source on leaving, consumption only on the declared delivery; key retained on use. |
| Documents | `document.bmb.ledger`, `.sample_record`, `.boundary`; acquired documents portable under actual source-owned availability, not globally readable before pickup/discovery. |
| Cache/object/span | `container.bmb.herbarium_cabinet`, `object.bmb.herbarium_cabinet`, `cache.bmb.herbarium_choice`, `span.bmb.west`; no essential record inside. |
| Supplies | Existing personal `iron_spikes`; new mundane personal `rope`, 1 gp/5 lb. `supply.bmb.rope` attaches to gate; no power/charge/refill or party-bag surrogate. |
| Reward claims | `reward.bmb.herbarium`, `.glasshouse`, `.court`, `.safe_access`, `.survey`, `.ledger`, `.samples`, `.safety`, `.annex`, `.annex_report`. All once per campaign instance. |

Quest states: survey `unavailable, offered, active, full, partial, abandoned`;
ledger/samples `unavailable, active, delivered`; safety
`unavailable, active, reported`; annex
`unavailable, offered, active, resolved, declined`. Survey terminals are
full/partial/abandoned; delivery/safety terminals are delivered/reported;
annex terminal resolved/declined. Refusal of the initial offer retains offered
with a separate acknowledgment flag; it is not abandonment. Leaving a dialogue
or withdrawing to town changes no quest status.

Initial new state: no admission/observations, all encounters unresolved, actors
alive, no rewards claimed, no sources consumed; annex unavailable. Map exterior
landmark is disclosed by the actual botanical offer. Inner locations become
known/visited only through route discovery/entry. Ledger/samples quests become
visible/active only on first item pickup. Safety becomes visible/active when the
root-court controls are inspected, without revealing annex. Annex name/route is
disclosed on its actual offer; no hidden annex drawing on core map.

## Graph, measured geometry and time

Every edge is bidirectional, fixed summarized on-foot travel. IDs below use
`route.bmb.` prefix; all costs are per direction and advance the real shared
clock, fuel and effects. The party has one persistent location.

| Route suffix | A → B | Rounds | Gate / authoring bounds |
| --- | --- | --- | --- |
| `town_apron` | imported gate → apron | 1,800 | admitted; roughly 7½-mile authored itinerary including bog footing, not exact map-center distance. No price/refill. |
| `apron_fork` | apron → fork | 50 | dry 10-foot-width, zero height difference. |
| `fork_herbarium` | fork → herbarium | 20 | dry level path; warning staging at house, no automatic unannounced fight. |
| `west_span` | fork → glasshouse | 20 | only after successful persistent repair. Gap5 feet; equal-height dry banks/run-up10 feet; mud below2 feet; ground landing not Difficult Terrain. |
| `fork_east` | fork → east walk | 200 | stable dry detour5-foot-width, no check/tool/spell. |
| `east_glasshouse` | east walk → glasshouse | 30 | stable level dry path, no broken-span requirement. |
| `glasshouse_cistern` | glasshouse → cistern | 30 | glasshouse encounter peaceful/combat resolved. |
| `cistern_court` | cistern → court | 20 | ordinary ground door; controls visible before court fight/agreement. |
| `court_east` | court → east walk | 80 | available both ways before/after core outcomes; no forced dead-end hazard. |
| `east_annex` | east walk → annex | 30 | annex admitted by accepted follow-up. Return never requires defeating annex or having an active quest. |

All route warnings/inspection/repair/re-preparation are accessible at fork or
glasshouse once normally reached. An invalid route cannot burn time/fuel or RNG.
Refusal/partial/withdrawal never removes admission or detour/return routes.

Scouting `action.bmb.scout_span`: selected eligible hero, geometric jumping
distance at least5 feet using declared running/standing choice and Thief's
printed Dex substitution, 20 rounds out-and-back. Learn `.west_support` only.
No party location change, interior visit/chart, split inventory, encounter start
or whole-party unlock. No extra Athletics roll on permitted equal-level jump.
Insufficient distance refuses atomically. Actual path bound is the printed
Long Jump; zero flight shortcut is assumed. Optional climbing is a separate
10-foot handhold gallery adjacent to a safe ground landing, not arbitrary roof
traversal or a gateway required by full completion.

## Exact world actions and missing-operation boundary

Existing typed flags/facts/quest/reward/source/check/light/time/conditional-rest
operations are reused. New operations below must be strict Pydantic variants
with actual transaction consumers and negative checks in the next candidate
version; current v5 cannot accept them as loose rows. Signature spellings are
proposed here and finalized with owners before G1-WORLD release.

| Operation | Preconditions / validation | Atomic result / time |
| --- | --- | --- |
| `purchase_personal_supply(supply, hero)` | At declared gate supply; eligible selected owner; exact supported mundane item/price/weight; enough owned party gp and personal capacity. No arbitrary item ID/string. | Charge1 gp and add1 personal Rope,5 lb in the same commit; zero travel time. Existing gold split/deduction authority. On failure, neither payment nor item movement. Repeat real purchases are allowed; no entry grant. |
| `scout_span(span, hero, jump_mode)` | Current endpoint; bounds above; accepted rules-derived Long Jump distance; no live combat/pending decision. | Elapse20 rounds and learn support fact; party location/visits unchanged. Repeat provides no XP or new source. |
| `attempt_repair(span, hero)` | Current endpoint; personally owned Rope+2 Iron Spikes; held blunt object; prepared attempt revision not already attempted; living/eligible hero. | DC10 Dex(Sleight of Hand) Rope knot through existing check/optional-feature resolver;100 rounds. Success consumes2 spikes from the same owner's stack, opens span, claims safe_access/repair2400. Rope retained. Failure consumes no supplies, records failed revision and requires real re-preparation. RNG/roll/history retained. |
| `prepare_repair_retry(span, hero)` | Failed prior prepared revision; not repaired; same endpoints; selected eligible supplies/blunt object; no pending check. | Inspect footing, move anchors and retension for100 rounds, increment persistent preparation revision once, then permit one new engineering attempt. This explicitly refines BM25b's initial once-per-party attempt: the Rope rule is not permanently impossible after one failure. No XP or material duplication. Repeated real failures require repeated real preparation/time; historical attempts remain keyed by revision. |
| `survey_detour` | At fork or east walk, living party, source route available. |100 rounds, learn east_plan and set safe_access, claim same safe_access/detour2400 event. Repair/detour variants mutually exclusive; later work can update access but not pay again. |
| `unlock_container(container, key_source, hero)` | Current herbarium; personal carried reliable key; cabinet locked; real light for10 rounds. | Elapse10; cabinet open; key retained; no roll/noise. New typed key consumer, not a false tool success/force-noise path. |
| `damage_authored_object(object, hero, attack)` | Eligible selected hero with suitable held melee weapon; authored cabinet AC15/HP10, no immunity except Poison/Psychic; selected actual attack profile; light through the authored action round. | Begin/continue actual shared Attack action and damage the real object; exact remaining-strike/one-round settlement below. Persistent HP. First real strike queues previewed noise against the existing unresolved spider encounter, starting it after that action round settles; never respawns resolved/dead spiders. Opening at HP0 is separate from collection. Frozen v2 no-roll force policy remains unchanged. |
| `free_retained_web(object, hero, attack)` | At actual retained web's encounter location; living conscious eligible hero (may itself be Restrained); actual object still exists; valid held-weapon/Unarmed Strike or supported object-targeting spell/components/resource/range. | Actual shared Attack or Magic action as appropriate, with bounded remaining strikes/one-round settlement below; spend once; destroy at HP0 and remove only its source-owned Restrained. Restrained attacks have Disadvantage; it does not prevent attacking one's reachable attached web. No timer, ability check, source-death shortcut or clear-all conditions. |
| `approach_retained_web(object, hero)` | Same aftermath location; living unrestrained movable hero; actual target record; backend full-footprint path from its stored position to a legal unoccupied adjacent attack endpoint. | Follow the actual selected ground/gallery path and charge `ceil(path_feet / effective_speed_feet)` real rounds, minimum1; move its stored origin only after normal validated movement. No path/cost if stale or blocked; no bound-hero teleport. This is bounded exploration movement within retained aftermath, not a second party location. |

Every operation validates again on confirm/Use. Rejected/stale/cancelled/missing
hero/tool/capacity/supply/light/choice does not advance state, RNG, time or spend.
Optional Tactical Mind/Sorcery/check decisions use existing replay signatures;
refresh/Skip cannot reroll or duplicate a transaction. New preparation revisions
are backend state, not frontend attempt counters. Personal Rope/spike operations
use owned `CharacterRecord.carried` stacks, not `consume_source` pretending a
quest source is a personal item. Scope is authored engineering, not universal
rope binding, bridge construction, dragging bodies or persistent party splitting.

### Shared authored attack-action round

Object/web damage calls the same reviewed attack/action consumer as creatures,
not an object-only "roll damage" effect or an unlimited zero-time world action.
Classify the **source action**, not the request transport: SRD Unarmed Strike
Grapple/Shove are Attack-action strikes even when current REST uses `CastAction`;
Magic spells are Magic actions. Objects cannot be Grappled/Shoved as creatures,
but the joint consumer must keep that classification correct for actual creature
strikes and Extra Attack. See Rules Glossary → Attack p177, Unarmed Strike p190 and
Fighter → Extra Attack in the pinned PDF; BM27-F/integrator own this joint hook.

One bounded authored action round grants the chosen eligible hero its ordinary
Action. Opening Attack spends that Action and opens the actual printed strike
budget: two for an eligible confirmed L5 Fighter, one otherwise unless another
released real feature changes it. First object/creature strike cannot silently
forfeit the second; a legal second strike may target another still-live web or
the same damaged cabinet through the same consumer. Each strike spends only one
remaining strike and rolls/spends once. Magic spends its actual Action, slot/
components and legal object damage once and does not open that weapon-strike
budget. No Extra Attack by casting transport/label or selecting a new hero.
Finish/Skip forfeits any remaining strikes; action-round settlement advances
the real shared clock exactly1 round, including fuel/effects. Two strikes in one
Attack action cost1 round total; two separately completed actions cost2.
Before a completed round no new Action, unrelated world action, travel/rest,
advancement or named-save checkpoint is allowed. The existing validated pending
action/replay transaction owns any in-progress strikes and staged HP/RNG/resource
results; refresh cannot reopen the Action or reroll. Checkpoint/restart follows
the existing quiet-boundary policy, committing the completed round atomically
and preserving damaged object/web HP thereafter. If shared pending transactions
cannot express this, the integrator must release that source-correct joint
extension before G1-WORLD consumers ship. No new ad-hoc world attack counter is
authorized. Noise/encounter entry occurs on action-round completion, so it cannot
discard a remaining strike or grant a second half-action by reinitializing combat.

### Typed durable state and schema-6 patch request

The four tables below are new fields on actual
[district State](../../../engine-backend/adventure/district_state.py), not values
hidden in boolean flags, quest strings, `attempts` dictionaries or frontend state.
All records use `ConfigDict(extra="forbid")`; every integer is strict (booleans
are rejected), with the stated bounds. Map keys must resolve against the pinned
package's declared object/span IDs or the generated stable monster-web ID. A
typed dictionary of these records is allowed; an arbitrary JSON dictionary is
not. Definition-only price, geometry, defenses and maximum HP stay in reviewed
IR/registry definitions and are validated at admission/load.

| New State field / record | Exact stored fields and invariants |
| --- | --- |
| `authored_spans: dict[str, AuthoredSpanState]` | For `span.bmb.west`: `phase: Literal['prepared','needs_preparation','repaired']`; `preparation_revision: int >= 0`; `attempts: list[RepairAttempt]`. Initial prepared/revision0/empty history. `RepairAttempt` stores `revision: int >= 0`, `roll: Roll` (the existing hero/d20/total/success result), and `ended_round: int >= 0`. Revisions are unique/increasing; an attempt must use the current prepared revision. Failure moves to needs_preparation; actual preparation increments once and returns prepared; success makes repaired terminal. No attempt after repaired; the last successful attempt is the only possible success. Reload cannot forget a failed revision or invent a new one. |
| `authored_objects: dict[str, AuthoredObjectState]` | For `object.bmb.herbarium_cabinet`: `hp: int >= 0`, bounded by declared10. Initialize10 when the package joins; never when revisiting/loading. Existing container status remains the single opening authority: key opens without changing HP, damage reaching0 opens atomically. HP does not reopen/duplicate taken contents. `ContainerState.opened_by` needs explicit additive literals `key`/`damage`; frozen v2 pick/force behavior is unchanged. |
| `monster_webs: dict[str, MonsterWebState]` | Key `web.bmb.<encounter-suffix>.<monotonic-sequence>`. `MonsterWebState` stores `owner_actor: str`, `encounter: str`, `location: str`, `target_hero: str`, `contact_cells: list[WebContactCell]`, `hp: int` in0..5, `created_round: int >= 0`, `destroyed_round: int >= 0 | None`. `WebContactCell` stores `x: int >= 0`, `y: int >= 0`, `height_feet: int >= 0`, all strict. Cells are unique/in bounds and initially equal the target's actual full occupied footprint at its support height. HP0 iff destroyed_round is present and >=created_round. Owner/encounter/location and target resolve against actual pins/party; owner may be dead. A live record links exactly one source-owned Restrained projection by its stable web ID. Destroyed records remain tombstones so restart cannot reuse an ID or recreate a web. |
| `web_aftermath_positions: dict[str, WebContactCell]` | Actual party hero IDs map to their last supported full-footprint origin/height at combat cleanup, including bound survivors. Nonempty iff live monster webs require retained aftermath, all of which must belong to the party's current encounter/location. Positions are not an extra party/resource owner; dimensions come from the actual durable Unit. Validate complete party membership, bounds/support/occupancy and contact agreement with each attached live web. Legitimate approach/forced movement updates these positions and attached contacts together. Clear only after all monster webs in that aftermath are destroyed; tombstones remain. |

The stable web sequence is derived from existing retained/tombstoned IDs in that
encounter, not a random ID or extra hidden counter. Creation, failed save,
object record and source-owned condition projection commit together. Destruction
commits HP0/timestamp plus removal of only that web's Restrained source. Use the
existing `Unit.status_sources` transport with a validated `monster_web` tag and
the stable web ID as its source; the typed State record owns its lifecycle.
Do not route this through `_add_status`'s spell lookup/duration default. The
creature owner's validated projection supplies the existing transport fields
(`spell='monster_web'`, stable `source`, enemy `side`, `conditions=['restrained']`,
`rounds=0`, `dc=13`), and generic status expiry explicitly delegates this tag to
the typed web lifecycle, as it already delegates HP-owned/grappled sources.
Zero is a projection sentinel, not an expiry timer; no concentration link.
Generic source aggregation must include stable web identity so concurrent
monster webs are preserved even when the common condition is merged. A forced movement of its still-bound
target updates the attached web's full contact cells in the same transaction;
ordinary movement remains blocked by Restrained. A dead spider does not remove
the record. Multiple webs/other restraints may coexist: destroying one does not
clear another or an Entangle/Web-spell source. Combat registry/aftermath projection
is rebuilt from these typed records, never from lost arena sprites.

G0-FND's campaign schema5/digest5 is closed. BM26b requests campaign **schema6**
and manual-save **digest6**, coordinated with BM26a/record owners, before any of
these new State fields ship. Explicit `record-v5-to-v6` adds exactly empty
authored_spans/authored_objects/monster_webs/web_aftermath_positions to current
and precombat snapshots;
earlier records migrate through each historical step first. Versioned botanical
join then initializes only its declared span/cabinet rows, without resetting
existing tables or adding Rope, spikes, XP, HP, resources, claims or elapsed time.
Schema5 input already containing any schema6 field is conflicting future data
and refused. Schema6 snapshots missing any new field or nested required key
fail recursive complete-snapshot validation; defaults may not repair damage.
Validate old manual digest versions1–5 against their original raw historical
shape **before** migration; preserve those definitions and bytes on rejection.
Record/store readable/current-version checks, digest dispatch, interrupted/precombat
recovery and named-load validation change together. Test exact old save migration,
idempotence, corrupt/dangling/duplicate web/revision refusals and restart of actual
failed-repair/damaged-cabinet/retained-web state. No package-free legacy save gains
a botanical object or changes old condition-cleanup behavior.

### Existing actions expressed exactly

- Offer/accept/refuse commission at imported gate are zero-time. Accept active
  survey and set admitted together. Refuse/leave pay nothing. Full report needs
  active survey+four observations; partial report active+one to three; abandonment
  active+zero. Partial/abandon confirmations preview finality. Source observations
  remain available after terminal survey states; no active-survey chart gate.
- Chart each dwelling:10 rounds first time, eligible living visual witness,
  required light, corresponding core scene resolved where guarded. Repeat
  charting refused without time/XP. Glasshouse/root observations include the
  residence/cottage remains, not only outdoor trees.
- Take ledger/key from visible herbarium desk with light; sample record from
  visible cistern shelf after documenting sample niches for100 rounds with light.
  Item weights: ledger1 lb, sample record1 lb, key0.1 lb. Sources qty1,
  transferable/return-to-source; carrier capacity checked. First pickup activates
  its delivery quest, later pickup does not reopen delivered quests.
- Read ledger/document research method:10 rounds with carried light while
  inspecting unrecovered room copy; once carried the portable document remains
  readable from existing document UI without a second reading-XP event. Method
  fact learned through explicit authored read action, never prose parsing.
- Herbarium peaceful isolation: inspect accessible outer shutters, then selected
  eligible hero Dexterity(Stealth) against DC14 (printed spider Passive
  Perception),20 rounds; once per actual still-unalerted scene. Success closes
  the occupied inner room without harm, resolves peaceful400. Failure marks
  alerted and starts the same two-spider fight after explicit risk confirmation;
  no peaceful payout. The gallery route uses the exact handhold links below to
  reach the same shutters/cache; ground approach remains available, without a
  missing-tool gate or free climb movement.
- Glasshouse boundary inspection10 rounds; agreement afterward20 rounds,
  no ability check or magic required. Resolve peaceful900; living trees remain
  alive. An explicit attack/hostile damage choice while this scene is unresolved starts actual combat with those actors. Resolved scenes do not advertise a new re-fight control.
  Harmless disguise/light/visible nondamaging casting does not fabricate social
  success, hostility or a witness subsystem. Common language access is explicit.
- Root controls inspection10 rounds activates safety quest. Reading research
  method and documenting samples permits tree agreement20 rounds, peaceful900.
  Combat alternative uses the same900 event. After either resolution, manual
  isolation consists of vents→drain shutter→test-frame release,30+30+40 rounds,
  three persistent ordered flags. Unsafe/out-of-order/repeat attempts refuse;
  no hidden toxic penalty or automatic companion spell. Final step records
  experiment_isolated; reporting at gate then pays safety2800/80 once.
- Deliver ledger/sample record at gate, zero-time: actual carried source removed,
  independent quest delivered and claim paid together. No generic consumable
  or already-delivered source can be handed in again.
- Annex offer after full survey and every actual party Unit confirmed L5 in
  accepted Champion/Draconic/Life/Thief pairs; reuse G0-FND
  `advancement_cap(unit) == 5`, rather than a second roster/subclass lookup.
  Actual units/records agree and
  required advancement selections committed. XP6500 alone is insufficient.
  Accept zero-time sets annex active/admitted; defer keeps offered; confirmed
  decline sets declined and preserves core rewards/access. No physical-key
  invention: admission explains the existing reserve entrance and reveals its
  separate route. Annex intervention20 rounds inspect+100 rounds repair follows
  its tree agreement/combat resolution. Encounter resolution immediately pays optional900/0 through `reward.bmb.annex` once. Completing the intervention and reporting transitions annex resolved and pays separate `reward.bmb.annex_report`0/40 once. No report XP or second scene claim exists; both stage identities are persistent and total900/40 stays outside core15000.

This fixes the annex staging to the existing automatic encounter-claim consumer rather than paying the same900 twice. It is a reviewed BM25c refinement of the initial one-row BM25b optional budget; no frozen import exists yet. Core encounters use existing
resolve-encounter's automatic claim exactly once and their combat callbacks may
not add a second explicit claim. Core partial/full arithmetic below is fixed.

Actual consumer hazard: current `district.py`'s `ResolveEncounter(peaceful)`
marks every member alive. Botanical resolution must preserve already recorded
dead/unconscious/departed actor outcomes and update only eligible living actors;
it cannot blindly reuse that reset or reopen a claimed reward. The current
scene/speaker view already suppresses non-alive actors. Each tree's text/profile
uses its actual unique actor ID; no departed guardian speaks through a living
portrait or is respawned to offer peace. This is an integration dependency,
not a change to frozen historical district behavior.

## Reward contract and paper invariants

| Event | Variant / party XP / gp | Exact completion |
| --- | --- | --- |
| herbarium | peaceful OR combat:400/0 | Two-spider scene resolved. |
| glasshouse | peaceful OR combat:900/0 | Two-tree plot resolved. |
| court | peaceful OR combat:900/0 | Two-tree court resolved. |
| safe_access | repair OR detour:2400/0 | Successful personal repair OR completed dry-circuit survey. |
| survey | full3200/160; partial800/40; abandoned0/0 | One terminal settlement; no top-up/reopen after partial/abandoned. |
| ledger | delivered2400/60 | Remove actual reliable ledger, transition delivery quest. |
| samples | delivered2000/60 | Remove actual sample record, transition delivery quest. |
| safety | reported2800/80 | Ordered isolation complete and reported. |
| annex | scene900/0; annex_report0/40 | Scene resolution then actual intervention report, distinct claims; total external to core15,000. |

Core full:400+900+900+2400+3200+2400+2000+2800=15,000 party XP and360 gp.
Scene2200 plus explicitly authored objective12800; BM23 quartet6525 XP each.
Partial survey maximum12600/240 gp if every independent objective completes;
example herbarium+detour+ledger+partial6000/100 gp. Abandoned survey maximum
11800/200 gp. No report, repaired route, peaceful/combat return or item delivery
can claim twice. Record chosen variant even when zero; save/restart/reload preserves
claims, actor outcomes, source ownership, object HP, attempt revisions and clock.

Cabinet contents: two actual Healing Potions collected optionally, no gold;
equipment-choice pool restricted to currently supported regional armor/weapons/
tools (final literal IDs validated against actual consumer): shortbow, longbow,
shortsword, leather, studded_leather, chain_shirt, thieves_tools. Exclude rapier
until its actual supported reward/price consumer is proven. Cache Perception
DC14 on first lit eligible inspection, persistent results, no retry needed
because contents/key/records are not essential; no useful choice means none.
The two-potion contents are one optional atomic group under the existing container policy; the separate equipment-choice source is independently collectable when its owner has capacity. Opening the cabinet does not require room for either optional source;
opening cannot silently fill bags. Living trees/spiders carry no recoverable
gear; natural poison, bark, roots and conjured effects are never loot.

Town offers old actual rest/potion/Dax/fuel services unchanged. Rope is an
explicit new optional consumer; diamond worth300+gp belongs to G0/BM28-L's
personal material service, not free botanical stock. No region pool or potion
charge replenishes on entry. Test representative personal capacity and any
caster/melee/ranged/mixed party claims actually declared, without extrapolating
the earned-quartet journey to every build.

## Exact rules, arenas and spider aftermath

Read entries from [rules/SRD_CC_v5.2.pdf](../../../rules/SRD_CC_v5.2.pdf), SHA-256
`cf18e1f88a360646940b6fada63fd1bd04c1c02581ca668a9115c2f4577bf8aa`:
Awakened Plants/Awakened Tree p257; Giant Spider pp350–351; Creature Size and
Space p16; Long Jump/Climbing/Falling; Rope/Spikes/Lock/Breaking Objects;
Long Rest/Short Rest; Experience Points and Combat Encounter Difficulty.
No live web rules/wiki or older-SRD memory replaces this PDF.

Awakened Tree exact block: Huge Plant Neutral, AC13, HP59(7d12+14), Speed20,
scores19/6/15/10/10/7, printed saves+4/−2/+2/+0/+0/−2, Initiative−2(8),
Fire vulnerability, Bludgeoning/Piercing resistance, Passive Perception10,
Common+Elvish (second language authored), CR2/450/PB2; Slam+6/reach10,
3d6+4 Bludgeoning. No invented poison immunity, charm immunity, multiattack,
root grapple, regeneration or loot. Exact printed sense/trait absence retained.

Giant Spider exact block: Large Beast Unaligned, AC14, HP26(4d10+4), ground/
Climb30, scores14/16/12/2/11/4, saves+2/+3/+1/−4/+0/−3, Initiative+3(13),
Perception+4/Stealth+7, Darkvision60/Passive14, no languages, CR1/200/PB2;
Spider Climb/Web Walker; Bite+5/reach5,1d8+3 Piercing+2d6 Poison.
Web: Action, recharge5–6, visible target60, DC13 Dex save; on failure Restrained
until actual web destroyed, not until spider death/turn/end-of-fight.
Web AC10/HP5, Fire vulnerable, Poison/Psychic immune; no fabricated escape check.

Arena proposed exact layouts, measured in five-foot squares with footprint
origins at minimum x/y and z=ground: herbarium15×15, spiders(3,3)/(9,3),
each2×2; other arenas21×21, trees(3,3)/(14,3), each3×3. Default attacking
fromS deployment reserves3×3 centered on southern edge and fits party before
Initiative. No actor overlaps/edge clipping or spawn in reserved zone.
Occupied cells, movement paths, ranges, areas and projectile/object targeting
come from backend footprints. Shared locked sprite-foot nudge uses the footprint
center; art never changes those cells. Reach measures nearest occupied edges,
not a Huge origin-to-origin shortcut. Floor is dry and level unless explicitly
declared; bog art does not introduce swimming or forced falls.

### Declared herbarium gallery and legal paths

Herbarium's raised gallery is exactly cells `x=1..12, y=0..2`, each with
`Grid.heights=10` feet. Ground is `x=0..14, y=3..14`, height0. Cells
`x in {0,13,14}, y=0..2` are solid boundary walls and blocked. No square exists
under the gallery in the playable grid: it is a single supported surface,
not two creatures stacked at the same x/y. The gallery's south face lies on
the boundary between rows2 and3. Two ordinary dry handhold strips, each10 feet
wide and10 feet high, are exactly columns3–4 and9–10 on that face. All other
gallery boundary edges are solid/no traversal link. Actual ceiling underside
is20 feet above ground across the entire room:10 feet of measured free space
above the gallery,20 above ground. No playable ceiling cells or roof route are
declared. Spider Climb's no-check difficult/ceiling trait remains printed and
tested by its owner; this scene consumes its Climb Speed on the declared wall
links and does not promise arbitrary ceiling occupancy.

| Link / actual full-footprint endpoints | Movement charge in either direction |
| --- | --- |
| For one-cell Small/Medium: ground `(x,3)` ↔ gallery `(x,2)`, for x3,4,9,10 only |5 feet horizontal ingress plus10 feet vertical climb:25 feet without a Climb Speed,15 feet with an actual Climb Speed (including confirmed Thief's Second-Story Work). |
| For the two-cell-square Large spider: ground origin `(3,3)` ↔ gallery origin `(3,1)`; likewise x9 |10 feet horizontal translation of the full footprint plus10 feet vertical climb:30 feet without a Climb Speed,20 feet with the spider's printed Climb30. |

At standing endpoints **every** occupied cell must be in bounds, unblocked,
unoccupied under normal ally/enemy rules, and at the same support height.
The spider at gallery origin(3,1) occupies(3,1),(4,1),(3,2),(4,2), all10 feet;
at ground(3,3) it occupies(3,3),(4,3),(3,4),(4,4), all0. An intermediate
origin(3,2) would straddle heights and is not a standing destination. The
explicit size-aware link handles that wall transition atomically with its
stated cost; it is not an ordinary free diagonal or a teleport. Link swept
columns must be free of another creature/object and the destination must still
be legal at confirm/playback. No shared collision bypass for `free=True`.
For this bounded gallery, only the listed one-/two-cell links are authored;
a Huge footprint has no handhold link. No roll on ordinary handholds, no
slippery failure/falling event, no check-free general roof access. Crossing
other ledge edges, stopping mid-wall, entering an unsupported footprint or
insufficient movement refuses without spending. Spider Climb does not remove
distance costs. Ordinary grid steps within either uniform-height surface retain
the existing5-foot orthogonal/diagonal cost and no clipped corner.

Party deployment is x6..8/y12..14; ground approach from it to both spiders,
desk/key, shutters and exit uses rows3..14 only and has no mandatory climb or
tool. This also supplies the living large spiders' legal ground route. Tree
arenas (glasshouse/court/annex) are wholly dry flat0-foot21×21 surfaces with no
ceiling or overhead blocker; declared open sky is geometry, not a Fly grant.
Every required route, agreement, repair and optional annex completion has a
ground path. Optional flight intents remain separately held for released G0.

Ground/gallery creature reach and ranged caps use a single backend height-aware
footprint distance: for any occupied-cell pair, compute the maximum of
`5*abs(dx)`, `5*abs(dy)` and `abs(support_feet_a-support_feet_b)`; choose the
minimum pair distance. This extends the existing equal-cost grid metric to
declared support heights and is an explicit reviewed grid adaptation, not a
claim that the creature's origin or painted head is its whole space. Actual
flight altitude, when separately released, adds to support height in that same
helper; no flight consumer is activated here. A ground hero immediately below
the10-foot gallery is outside Bite5 but within Slam10; Web60 also requires actual
sight/clear path. All strike/reaction/AI/ability previews and confirmed actions
must share the same distance/footprint calculation. Areas target a creature once
when an occupied cell at its actual support height lies in the real declared
spell volume, rather than damaging once per occupied tile or flattening all
heights; selected spell-shape consumers retain their own released G0 contracts.

Spider AI policy is original deterministic tactics: if Web available and a
visible unrestrained target is in range, use it; otherwise nearest reachable
hero for Bite; legal authored climb may shorten/avoid a path. Recharge checked
once at the printed start-of-turn stage. Policy is not a new monster rule.
Awakened Trees use Slam against nearest legal hero and move full-footprint paths;
no undocumented strongest-target targeting or lowered damage to protect party.

### Registered Web Walker contact

The runtime owner implements a typed transient `RegisteredWebSource` registry,
keyed by stable web ID, with `kind: Literal['monster_object','spell_area',
'authored_area']`, resolved owner/encounter/location, unique
`contact_cells: list[WebContactCell]`, and exact source-owned movement/status
restrictions. It is a derived view, not another durable timer/HP bag.

| Registered source | Actual adapter and contact boundary |
| --- | --- |
| Monster Web object | Registry ID is its schema6 monster_webs key; only live HP>0 records register. Contact cells are the target's actual full footprint/support height, updated on any legitimate forced movement. Ownership/seeing/firing the web does not itself mean the spider touches it. There is no fabricated area Difficult Terrain, fire-on-next-turn zone or escape-check mechanism. |
| Existing Web spell area | ID `web.spell.<AreaEffect.id>`, with its actual caster/effect identity. Map actual remaining area tiles to the declared floor support height and5-foot layered depth; only validated uniform-height floor-layer casts are available in these bounded scenes. Mixed-height/unsupported cube or wall/ceiling shapes refuse before spend until a real height-volume consumer is released; do not pretend the current2D tiles are a cube. Current source-owned concentration/expiry/burning removes the real affected cells and refreshes registry membership. This is a truthful bounded adapter, not a change to the printed spell's full source rule. Old flat scenes retain their actual floor-layer behavior. |
| Authored active web area | None in botanical version1. A future area would require a declared stable ID, actual contact cells/height and movement restrictions with a typed consumer. Painted decorative fibers never register. |

Contact is computed from all actual occupied creature cells plus support height,
including full Large/Huge footprints. A creature contacts a registered web iff
at least one occupied cell is in its current contact cells at a matching height;
spell floor layers additionally include the printed5-foot depth, with top
boundary excluded. For each source ID touched by a Web Walker, the backend
knows locations of all other creatures contacting **that same ID**, even when
normal visual discovery has not exposed them. Another nearby/discovered web,
same owner or same painted fiber supplies no awareness. Awareness is a sensory
fact for actual targeting/AI; it does not bypass a Web action's printed
"can see" requirement, clear path or range, and does not reveal the whole map to
the party. Membership refreshes after movement/forced movement, object damage,
area ignition/burning/expiry and state reconstruction.

At movement/check/status application, a Web Walker ignores only that registered
web's movement restrictions (including its Difficult Terrain and web-owned
Restrained); this does not erase visibility obscuring, fire damage, another
non-web restraint or ordinary collision/cost. Existing Web spell enter/start
save/restriction and move-splitting consumers must consult this registry, not
only the monster AI. The generic condition sync must preserve independent
source-owned effects when ignoring/releasing one source. Any **actual executable**
web restriction missing registration is an admission/validation error before
the encounter/action runs, with no silent fallback. Unknown decorative web art
is not executable state. Tests cover same ID/different ID, large partial contact,
height mismatch, source death, target forced movement, spell burning/expiry,
no awareness from ownership, and other simultaneous restraints. These exact
adapters resolve the source-contact contract; implementation evidence remains
the BM29 creature/shared-world gate.

When combat ends with a hero still bound, preserve the actual web object and
source in campaign aftermath rather than clearing it with arena targets. Capture
actual party origins/heights into web_aftermath_positions before durable_copy
normalizes old arena coordinates; use these exact positions for aftermath
targeting/path legality rather than the durable Unit's normalized(0,0) or a
made-up free adjacent spawn. Ordinary departure is refused while any intact
monster web binds a departing party member or retained body; death does not
silently destroy the binding or move its object to town. Short Rest/Long Rest/
advancement is refused while a living member remains bound. Real aftermath
attacks/Fire damage can destroy the web and free
the source. Free eligible allies can act and spend resources; failed attacks
retain HP/condition. If every living survivor is bound, retained actual combat
object actions must remain available, never replace them with a magic free-all
button or unintended terminal softlock. Confirm the own attack rules allow a
bound hero to attack its reachable web object; Restrained imposes printed attack
Disadvantage, not a prohibition. Spell fire can destroy it only via actual legal
object targeting/area rules. Defeat recovery/manual load remains the existing
campaign policy, with no victory claim. Restart retains web/object damage and
legitimate release; old adventures gain no new cleanup behavior accidentally.

## Rests, light, clocks and outcomes

Apron: real Short Rest, no Long Rest, only outside live combat/pending checks and
with no departing hero web-bound. Town: existing paid inn/free temple eight-hour
Long Rest and actual frequency wait/recovery. Keep HP/deaths, maximum reductions,
slots1/2/3, Sorcery Points/feature uses/Hit Dice, fuel, inventory/weights/gp,
advancement choices, claims, gate facts, trap/container/object/actor outcomes and
RNG/clock across combat/explore/restart/named-load boundaries.

Exteriors authored bright; herbarium/cistern interiors dark. Timed reads/charts/
sample tasks require active owned light from an eligible visual witness for the
whole action duration. Region travel elapses1800 rounds with real fuel/effects;
player can extinguish beforehand. No implicit day/night or plant-spread deadline.
Old Specter/Wight drain, death/escape/rest limits and accepted Sneak trigger stay.
Full/partial/refusal/abandon/temporary withdrawal/loss conclusions use actual
engine states; no narration manufactures an ending or future Arc choice.

## Individually releasable asset briefs

The two rich manifests match447 entries. Existing quartet, Ilvaren, gate/town,
region/castle, mundane icons and ordinary oak/birch/pine/hedge scenery are reuse.
None supplies the two exact creature families or this site's maps/scenes.
Asset work follows [asset-creation](../../../.agents/skills/asset-creation/SKILL.md);
the sole visualizer owner later handles both indexes/public bindings and map QA.
No raster is commissioned by this draft. New stems/kinds/consuming scenes must
be accepted before the corresponding asset worker starts.

| Brief / consuming IDs | One-line identity and state-safe deliverable |
| --- | --- |
| `G1-ASSET-TREE`, all six tree actors/three outdoor arenas; dialogue for glass/court guardians | Huge awakened marsh alder: broad weathered grey-brown trunk, root feet and irregular spreading branch arms, sparse muted green leaves, readable restrained bark face, no glow/equipment. Neutral intelligent plant, distinct from static oak. Kind/stem `awakened_tree_natural`; appearance grants no new rule. |
| `G1-ASSET-SPIDER`, herbarium encounter/two actors | Large eight-legged marsh spider, low broad dark-brown body, jointed hairy legs and sober eyes; no armor/human weapon/glow. Kind/stem `giant_spider_natural`. Poison is not smoke/aura; attack held pose is Bite/Web preparation, one directional pose rather than filmstrip. |
| `G1-ASSET-MAP`, site and eight locations | 1536×1024 painted schematic based only on standalone 0814 regional context: dry stone network, four dwelling remains, fork/detour/court/apron. Exterior base without hidden rooms/annex; backend-owned visited layers and labels. Preserve region5-mile/town40-foot/tactical5-foot distinctions; no invented lake shortcut. |
| `G1-ASSET-APRON`, apron/fork exploration | 1536×1024 outdoor painting: raised arrival stones, bog reeds, four distant roofs, worn span versus stable eastern circuit. No detailed interior, hidden cache/annex, permanent painted unearned repair or living named monster. |
| `G1-ASSET-HERBARIUM`, house exploration |1536×1024 desk/drawers/shutter arrangement and north gallery consistent with the exact10-foot support/20-foot ceiling/two handhold strips above; no playable roof route. Painted static web fibers have no undeclared terrain effect. Reliable ledger/key remain on desk only in matching state variant; prefer base without collectible close-up to avoid stale taken items. |
| `G1-ASSET-GLASS`, glasshouse residence/plot |1536×1024 ruined small residence beside outdoor bed/glazing/test frame, broad dry passage fitting actual Huge footprints. Environment base without six permanent guardians baked into it; alive/dead/resolved comes from real scene/sprites/text. |
| `G1-ASSET-CISTERN`, dwelling exploration |1536×1024 enclosed research home with mineral-stained cistern, sample niches, usable ground-level manual controls. Dark/lit filtering is backend-owned; no potion power or underwater route inferred from painted liquid. |
| `G1-ASSET-COURT`, cottage/court exploration |1536×1024 small cottage remains adjacent outdoor roots/test frames; ordered vents/drain/frame controls visible. No undiscovered annex entrance on public core background. |
| `G1-ASSET-ANNEX`, optional reserve exploration |1536×1024 outdoor reserve/drainage shutter and two-tree arena geography, route disclosed only by actual follow-up. No plant respawn/event animation or completed repair painted before its outcome. |

Both combatants require idle/attack/defend/hit **eight-direction** sheets,
2048×256 with eight256×256 cells; orderS,SW,W,NW,N,NE,E,SE; source black void,
muted painterly style, binary alpha after pipeline, top31/body210/foot gap15,
body centerednear128. Parent-approved optional downed sheets must be commissioned
explicitly or renderer fallback disclosed; this draft does not silently add a
fifth-pose art obligation. Portrait per kind384×512 painted3:4 bust, at
`assets/sprites/portraits/<kind>/<kind>_portrait.png`, roleportrait/HUD only.
Source sheets under `assets/sprites/enemies/<species>/natural/`; species catalog
and public binding later use exact kind/pose map. Tree combat sprite must not
reuse scenery2×2 as its mechanical Huge3×3. Portraits are never planted on grid.

Acceptance by BM31b: actual consuming scenes, four yaws, full footprints/centers,
idle/attack/defend/hit crops, party/dead state fallback, HUD bust and desktop
wrapping, source/public hashes and manifests; personally read PNGs and fix.
BM25d supplies distinct strong scene writing/profiles/knowledge/outcome variants
from [BM25b briefs](BOTANICAL_DESIGN.md#scene-briefs-and-asset-reuse); no final
prose, audio/translation or catalog/oracle fingerprint is created here.

## Release blockers and independent acceptance

Before G1: separately review the fixed annex scene/report split and shared
G0-FND advancement predicate; the exact climb links/footprint/reach/clearance,
registered Web Walker adapters, schema6/digest6 patch and proposed personal
supply/repair revision/key/object/retained-web operation types with their owners.
Ground annex and outdoor asset slices can release independently of held Fly;
no unspecified flight consumer releases with them. Each unsupported operation
fails admission loudly.
BM26b actual schema/loader/guide, BM29a exact creature reference resolution,
reviewed BM25d input/catalog and withheld oracle precede G2. No incomplete
table row or image can bypass the complete evaluated-input freeze.

Independent QA must derive and test core15000, partial12600/6000, abandon11800,
no duplicate alternative/repair/return/delivery, sources/capacity/retry/time/light,
exact tree/spider rules and control graph; true restart/named branches preserve
new state. Real earned BM23 → core report → ordinary four L5 confirmations →
offered annex → actual new-tool spending/rest/combat/use proves the player gate.
Unedited partial/loss branches, old saves, Mill/Hollowbeck and prior Blackmarsh
affected paths remain separate evidence. Printed XP difficulty labels do not
certify safety; preserve actual deaths and legacy Life Drain risks.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
