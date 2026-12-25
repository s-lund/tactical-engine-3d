# Lanis survey — scene, state and reward contracts, version 1

Authoring specification for BM04/BM05, not a schema accepted by today's loader.
The backend must implement these contracts or reject the package. Unknown fields
must not survive as silent metadata. Companion input: [OPENING.md](OPENING.md).

## Identity and ownership

- Campaign definition `blackmarsh`; opening package `blackmarsh_opening`, version 1.
  Each created campaign instance has its own durable identity. Resuming selects
  that identity; starting another instance is a distinct action, not a refill.
- Sites: `site.bm.castle` (0913) and `site.bm.lighthouse` (0712).
- Actors: `actor.bm.mara` (Mara Venn, temple clerk), `actor.bm.oren` (Oren Pell,
  inn steward), `actor.bm.tavin` (Tavin, spokesperson), `actor.bm.bera` (Bera,
  second scavenger). All four are original additions. Only the last two fight.
- Quests: `quest.bm.survey` and `quest.bm.supplies`. No shared global completed,
  failed or rewarded Boolean may decide both. Campaign continuation is separate.
- Portable party owns current HP, conditions, resources, equipment and hero XP.
  Campaign owns quests, discoveries, actor outcomes, uncollected sources and
  claimed event IDs. Site snapshots refer to those owners; never clone the bag.
- Reward currency is **gp**, using current portable currency units. No inherited
  five-gp entry purse, silver-labelled payout, legacy quest-acceptance XP or
  Hollowbeck prisoner state belongs in this campaign.
- One durable monotonic game clock includes local travel, actions, charter travel
  and rests. Each committed intent spends time once. No deadline or recurring
  world event is authored here. Real wall-clock elapsed time does not advance it.
- Dialogue, document reading, pickup, transfer and settlement spend no time in
  this bounded exploration contract. Listed inspections, clearance, movement,
  light controls and rest use their declared or existing engine costs.

## Location graph

Each listed edge is bidirectional. Local edge traversal costs one minute in
either direction, including stairs. Region travel costs one half-day each way.
There are no other movement edges, including through the lower rubble.

| From | To | Requirement | Site / presentation |
| --- | --- | --- | --- |
| `loc.bm.harbor` | `loc.bm.temple` | none | castle, ground |
| `loc.bm.harbor` | `loc.bm.inn` | none | castle, ground |
| `loc.bm.harbor` | `loc.bm.landing` | charter unlocked by survey acceptance; persists after settlement | region route `route.bm.charter` |
| `loc.bm.landing` | `loc.bm.tower` | approach resolved peacefully or by combat | lighthouse, ground |
| `loc.bm.tower` | `loc.bm.beacon` | none | lighthouse, upper room |
| `loc.bm.tower` | `loc.bm.lower` | none | lighthouse, lower vestibule |
| `loc.bm.lower` | `loc.bm.store` | rack cleared | lighthouse, lower store |

Town and exterior room ambient lighting is authored bright; lower vestibule dim;
store dark. This bounded presentation is not a simulated sun/weather system.
Map art must be valid for this declared lighting and its discovery state.
The source region's five-mile hexes and town's forty-foot hexes never become
tactical coordinates. The proposed charter is an abstract surveyed passage:
BM07 must verify its painted anchors against the original maps, avoiding 0909.

Initial visible map: town hub nodes and lighthouse exterior landmark only.
Inside nodes are revealed only by entering their room; an observed adjacent
door may have an unnamed affordance without publishing its hidden room contents.
Knowledge of the lighthouse's history does not reveal its lower layout. Separate
public exterior artwork from revealed interior art. No castle dungeon node.

## Quest state transitions and transactions

Survey status is exactly one of offered, active, full, partial, refused, abandoned.
Supplies status is exactly one of unavailable, offered, active, returned, declined.
Initial state: offered / unavailable; no observations; approach unresolved;
rack uncleared; no attempt records, loot, claimed rewards or unlocked charter.

| Intent | Preconditions | Atomic result | Time |
| --- | --- | --- | --- |
| accept survey | survey offered | active; unlock charter; supplies offered | 0 |
| refuse survey | survey offered | refused; supplies stays unavailable; no charter | 0 |
| leave conversation | any dialogue | leave; no quest change | 0 |
| accept / decline supplies | supplies offered | active / declined independently of survey settlement | 0 |
| record exterior | living party at landing | add `observation.bm.exterior` | 1 minute first time |
| record beacon | living party at beacon | add `observation.bm.beacon` | 1 minute first time |
| record lower limit | living party at lower | add `observation.bm.lower` | 1 minute first time |
| agree with scavengers | living party at landing, approach unresolved | approach peaceful; persist both alive; open tower; claim encounter-resolution event | 0 |
| attack scavengers | same; confirmed preview | combat via normal deployment; no reward yet | normal engine combat time |
| combat resolved | engine has resolved declared encounter | persist per-actor outcomes; open tower; claim same encounter-resolution event | no extra time |
| full report | at temple, survey active, all three observations | full; 40 gp; claim full/partial shared survey settlement event with 1,200 party XP | 0 |
| partial report | at temple, survey active, one or two observations; confirm finality | partial; 15 gp; same settlement event with 400 party XP | 0 |
| abandon survey | at temple, survey active, zero observations; confirm | abandoned; no survey currency or XP | 0 |
| deliver supplies | at temple, supplies active, bundle actually carried | remove that instance; returned; 8 gp; 100 party XP | 0 |

Terminal survey states never re-open in this chapter. Full report replaces the
partial action once all observations exist. The supplies offer/active state
survives a later survey settlement. Refusing initially is distinct from accepting
and then abandoning. A return before settlement never selects an ending itself.
Each observation is independently inspectable; an already recorded observation
can be reread without time/XP or another state mutation.

Use durable event identities `reward.bm.survey`, `reward.bm.supplies` and
`reward.bm.approach`. A rejected, cancelled, stale or repeated intent changes
nothing: not the clock, items, RNG, currency, XP, quest state or discovery.
Commit payment, item consumption, quest transition and event claim together.
Reload/restart must not expose an intermediate state or re-award the event.

## Scene and text selection

Catalog `blackmarsh_opening` is the sole editable runtime-copy source. All
supported IR presentation fields must use `{text_id: bm.…}` references. The
following is the intended consumer mapping, not implemented selectors:

| Scene | Text and available choices |
| --- | --- |
| Harbor | `bm.harbor.description`; town exits always. `bm.choice.outbound` only after charter unlocked; return uses `bm.choice.return`. |
| Temple, survey offered | `bm.temple.description`, `bm.mara.offer`; accept/refuse/history/leave. Acceptance plays `bm.mara.accepted` once. History plays `bm.mara.history` and returns to current root without changing state. |
| Temple, survey active | Context comes from objective progress; full/partial/abandon actions are mutually exclusive according to observation count. History/leave remain. Supplies choices are independently appended. |
| Temple, full/partial | `bm.mara.repeat` on subsequent conversation; no survey acceptance/payment options. Supplies choices still derive from their own status. |
| Temple, refused/abandoned | Location/rest/history/leave remain; do not show the filed-report repeat line or reoffer the survey. Supplies stay unavailable after initial refusal. |
| Supplies offered/active/returned/declined | Offered: `bm.mara.supplies` and accept/decline/leave. Active: objective; deliver only with carried bundle. Returned/declined: no offer/delivery. `bm.mara.returned` is event-only after successful delivery. |
| Inn | `bm.inn.description`, `bm.oren.welcome`, read/leave. Reading opens `bm.document.survey_note`. Existing rest and ignition actions retain their actual backend labels. |
| Landing unresolved | `bm.landing.description`, `bm.tavin.first`; agree/attack/leave. Exterior inspection and return travel stay available. Attack opens `bm.warning.attack`; confirmation starts deployment. |
| Landing peaceful / combat resolved | Static landing paragraph plus `bm.landing.peaceful` / `bm.landing.combat_resolved`. Neither reopens encounter dialogue. `bm.tavin.agreement` occurs once on agreement. |
| Tower / beacon | `bm.tower.description` / `bm.beacon.description`; declared exits; beacon recording only here. |
| Lower, rack uncleared / cleared | `bm.lower.description` / `bm.lower.cleared`; lower observation on either variant. Unattempted rack offers investigate/clear; failed attempt offers clear only; cleared offers neither. |
| Store dark / lit | `bm.store.dark` / `bm.store.lit`; exit always. Lit inspection reveals `bm.supplies.found` if uncollected, plus `bm.cache.found` only on cache discovery. Neither line implies collection. After pickup, omit supplies presence. |
| Full / partial / abandoned / refused settlement | Corresponding `bm.mara.*` where present, then `bm.ending.*`, only on the committed transition. Partial/abandon use their `bm.warning.*` confirmation first. |

Observation and rack result messages display after committed effects, with
`bm.obstacle.manual` reserved for manual clearance. Location/actor/site names,
quest titles/objectives and the bundle name use the corresponding `bm.name.*`,
`bm.quest.*`, `bm.objective.*` labels. Not every future target is currently a
supported text slot: route labels, state-selected descriptions and confirmation
messages need explicit typed consumers in BM05/BM07. Never hide selectors in
text context/delivery metadata or interpret that metadata at runtime.

## Checks and supplies

Rack contract `obstacle.bm.rack`: at lower vestibule, reachable from the floor,
not in combat; no tool, item, minimum Strength, climbing or height requirement.
Investigation: choose one eligible living hero, Intelligence (Investigation),
DC 10. One party attempt persisted as `attempt.bm.rack`; one minute success or
failure. Success clears rack. Failure changes no HP, condition or encounter.
Manual clearance: ten minutes, no roll, always clears rack, usable before or
after the failed check. Already cleared actions disappear. Cancellation before
commit spends nothing. There is no hidden trap or noise-triggered attack.

Store visual inspection takes one minute on its first successful execution and
requires active carried illumination from an eligible living hero under the
existing owned-light resolver. The light must cover that minute; insufficient
remaining fuel disables inspection without consuming a discovery attempt.
Repeated reading of already discovered information is free. Walking into darkness is
allowed; finding the bundle/cache by a visual action is not. Light fuel elapses
with actions/travel using existing rules. A stale inspection after extinguishing
or fuel exhaustion must reject without revealing anything. No spell is required.

On first lit inspection, reveal visible source `source.bm.supplies` containing
one `item.bm.repair_bundle`, named Temple repair bundle, weight 5 lb, quest-only,
no sale or combat use. Its source persists independently of quest acceptance.
Optional pickup requires supplies active; if declined, it remains in place and
is not a substitute currency reward. Never mark it delivered by discovery alone.
Allow existing ownership transfer/leave-at-source behavior; overflow never
destroys it. Delivery consumes the one source instance, not all similarly named
items. Re-entering or restoring site presentation never respawns it.

The separate `cache.bm.workbench` rolls Wisdom (Perception), DC 12, once for
each eligible living party member at first lit inspection. Any success reveals
it. Persist roll outcomes and cache contents. No retry revision is authored,
including after new light, travel, reload, levelling or another hero selection.
Regional `gear_pool`: `[studded_leather, shortbow, thieves_tools]`; existing
usefulness/eligibility rules select at most one missing useful item or none.
Pool selection freezes on discovery; changing equipment cannot reroll it.
The cache is unlocked and untrapped. Loot remains optional and capacity-aware.

## Encounter and exact rules boundary

`encounter.bm.scavengers`, at landing, contains Tavin and Bera once each.
Normal four-hero deployment; 15×15 walkable grid, `encounter=attacking`,
`approach=S`, player zone x6–8/y12–14. Tavin at (5,4), Bera at (9,4), both facing
south. No scenic blocking, cover, elevation, water traversal or bystanders in
this first arena. Harbor water remains outside traversable tiles.

Use the existing **adapted Shortsword Bandit loadout** `bandit_short_sword` for
both: AC 12, HP 11, speed 30 feet, Shortsword +3, 1d6+1 piercing; leather armor
and one shortsword each, no ranged weapon. This is an explicit loadout adaptation
of SRD 5.2 Monsters → Bandits → Bandit, PDF page 258, and Equipment → Weapons.
The PDF Bandit has a Scimitar and Light Crossbow; today's shortsword-only sheet
is **not** an exact `srd_ref: Bandit`. Preserve the difference in candidate data.
BM05 must provide a validated variant reference/provenance path. Do not alias
Bandit to this loadout or invent a resolver success to pass validation.

Each actor's recoverable gear is exactly `[leather, shortsword]`, subject to
matching catalog identifiers during typed package implementation. If the
catalog spells an ID differently, record the mapping; do not change loadout.
Only actual dead actors yield it; living resolved actors keep their equipment.
Neither owns the repair bundle or hidden cache. No pockets/key theft, surrender
trigger, morale roll or combat escape is added. Existing combat resolution and
death/nonlethal behavior determine aftermath; pre-combat withdrawal is guaranteed.

Resolution XP is an **authored 100 party XP** once, peaceful or combat, not a
claim that two PDF Bandits have 100 base XP (their printed total is 50).
The same event owns both outcomes; do not add normal defeat XP on top. Killing
after an agreement is unavailable in this bounded interaction contract.

## Reward and rest review

| Earned route | Party XP | Each of four fresh heroes | Party gp |
| --- | --- | --- | --- |
| Full survey, peaceful or combat approach, no supplies | 100 + 1,200 = 1,300 | 325; level two available | 40 |
| Same with delivered supplies | 1,400 | 350 | 48 |
| Exterior-only partial, no encounter resolution | 400 | 100; remains level one | 15 |
| Partial after approach resolution | 500 | 125 | 15 |
| Partial after approach plus delivered supplies | 600 | 150 | 23 |
| Initial refusal, or abandonment before any observation/approach | 0 | 0 | 0 |

Acceptance, reading, repeated dialogue, ordinary travel and hidden-cache
discovery grant zero XP. Manual rack clearance and check success yield identical
rewards: the advantage of success is nine saved minutes. Campaign XP is credited
to the portable heroes once using the current shared-event splitter, including
its remainder for other party sizes; only the quartet's balance is reviewed.
Do not grant a level by assignment, auto-select advancement or change the cap.

Survey money is substantial relative to 1-gp party lodging. Temple rest at 0 gp
provides the no-money fallback. Both sites permit the existing Short Rest and
Long Rest actions with their normal eligibility, duration and recovery rules.
Short Rest is free; Long Rest is 1 gp at inn, 0 gp at temple, minimum eight hours
plus existing waiting restrictions. No automatic recovery on travel or entry.
No lighthouse rest, shop inventory or sale service is claimed. The optional
equipment pool fits local mundane stock: armor may help Rogue, shortbow a
trained hero missing range, tools a party missing tools; no useful fit yields
none. Sorcerer/Cleric receive progression and shared funds, not useless magic.

Rules consulted: Playing the Game → Ability Checks/Difficulty Class and Skills;
Character Creation → Level Advancement; Equipment → Weapons/Adventuring Gear;
Monsters → Bandits; Rules Glossary → Short Rest/Long Rest, all in
`rules/SRD_CC_v5.2.pdf`. Check DCs, route time, bundle weight, fees and bonus XP
are authored values; this milestone implements no new rule resolver.

## Recovery and future acceptance

Before deployment, persist a consistent exploration checkpoint at the landing
with unresolved approach and current observations/resources/clock. On defeat,
explicit recovery restores that checkpoint's whole campaign and party state,
including RNG/attempt history and unclaimed reward events. Never combine a
pre-combat site with a post-combat bag. No in-world resurrection is narrated.
Normal UI saving/loading and a real isolated backend restart are BM08 evidence,
not established by this document. Preserve old independent Mill/Hollowbeck saves.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
