# The Lower Works — scene, state and reward contracts, version 1

Authoring specification for BM20–BM21. It is not a schema accepted by today's
loader. The backend must implement these contracts or reject the package, and
unknown fields must not survive as silent metadata. Companion input:
[UNDERCASTLE_L2.md](UNDERCASTLE_L2.md). Required engine work is listed in
[ENGINE_GAPS.md](ENGINE_GAPS.md#undercastle-level-two-bm19). Where a rule below
repeats a level-one rule, the level-one wording in
[UNDERCASTLE_CONTRACTS_V2.md](UNDERCASTLE_CONTRACTS_V2.md) (revision 2
clarifications included) applies unless this document says otherwise.

## Identity and ownership

- Campaign `blackmarsh`; package `blackmarsh_undercastle_l2`, version 1. It joins
  an existing campaign after `blackmarsh_opening` and `blackmarsh_undercastle@3`.
  Both earlier packages, their catalogs, supplements and frozen inputs stay
  unchanged. Text prefix `bmu2`.
- Site: new `site.bmu2.lower` ("The lower works", establishment
  `blackmarsh.town.01`, within locale 0913), below `site.bm.undercastle`.
- Actors (all original additions): `actor.bmu2.thale` (Castellan Voryn Thale,
  Wight, speaking), `actor.bmu2.skeleton_1`–`_6`, `actor.bmu2.zombie_1`–`_10`,
  `actor.bmu2.ghoul_1`–`_5`, `actor.bmu2.specter_1`–`_3`. It reuses
  `actor.bmu.ilvaren` (speaker profile copied verbatim; it must stay identical).
- Quests: `quest.bmu2.chart`, `quest.bmu2.ledger`, `quest.bmu2.notes`, each with its
  own status.
- Facts (campaign-owned, typed, never set by prose): `fact.bmu2.admitted`.
- Portable party, campaign ownership, gp currency and the single game clock work
  as in the opening and level one. No entry refill.

## Cross-package extensions

The package extends `blackmarsh_undercastle@3` only. It needs these typed
extension points; items marked **new** are not expressible in candidate contract
v4 and are BM20 work (see ENGINE_GAPS.md):

| Extension | Target | Use |
| --- | --- | --- |
| Route endpoint | `loc.bmu.chapel` | Route `route.bmu2.chapel_descent` to `loc.bmu2.descent`, requirement `fact.bmu2.admitted`. |
| Actions and scene | `loc.bmu.gate` | Ask about the seal, accept, reports, deliveries (below). Speaker `actor.bmu.ilvaren` (imported actor). |
| Quest status read | `quest.bmu.chart` | Offer condition: status `full` or `partial`. |
| **new:** observation read | `observation.bmu.chapel` | Offer condition: the chapel has been charted. v2–v4 import quests and facts but not another package's observations or flags. |
| **unproven:** chained extension | `blackmarsh_undercastle@3` | A district that extends a joined district (not the opening). `composition._check_extension` already accepts any earlier pinned package, and BM17 runs upgrades before joins, but no package has yet extended a district. BM20 proves composition order, the join after an @2 → @3 upgrade, and refusal while a campaign is still on @2. |
| **new:** imported description variant | `loc.bmu.chapel` | While `fact.bmu2.admitted` holds, the chapel's description is `bmu2.chapel.unsealed`, replacing whichever level-one text would show. The level-one texts say the ward-stone is "unbroken", which is false once the elves break it. The override may read only this package's own state. |

Level one's other state (statue, strongbox, pens, papers) is not read or written.

## Location graph

Every edge is bidirectional and costs one minute in either direction. There are
no other movement edges. The workroom's blocked stair cannot be entered.

| From | To | Requirement | Site / light |
| --- | --- | --- | --- |
| `loc.bmu.chapel` | `loc.bmu2.descent` | `fact.bmu2.admitted` | lower works, dim (sentries' hooded lamp) |
| `loc.bmu2.descent` | `loc.bmu2.hall` | none | lower works, dark |
| `loc.bmu2.hall` | `loc.bmu2.archive` | hall encounter resolved; crossing fires the darts while armed | lower works, dark |
| `loc.bmu2.hall` | `loc.bmu2.ring` | hall encounter resolved | lower works, dark |
| `loc.bmu2.hall` | `loc.bmu2.cistern` | hall encounter resolved | lower works, dark |
| `loc.bmu2.cistern` | `loc.bmu2.castellan` | cistern encounter resolved | lower works, dark |
| `loc.bmu2.castellan` | `loc.bmu2.workroom` | castellan encounter resolved | lower works, dark |

Map disclosure: the public lower-works map shows the broken stair only. Rooms
appear only when entered. Darkness hides room pictures without carried light, as
on level one. Encounter rooms show their guarded or cleared description whatever
the light (the level-one pens rule); the archive, binding room and workroom show
their contents only with light. Arena darkness is not simulated: fights resolve
as if lit by the party's carried light (the level-one adaptation).

## Quest and fact transitions

Chart status is one of unavailable, offered, active, full, partial, abandoned.
Ledger and notes statuses are each one of unavailable, active, delivered. Each
becomes active on the first pickup of its item, never earlier, so the journal
never names an undiscovered document. Initial state: fact unset; all three quests
unavailable; nothing charted, resolved, searched, disarmed, opened or collected.

| Intent | Preconditions | Atomic result | Time |
| --- | --- | --- | --- |
| ask about the seal | at gate; `quest.bmu.chart` full or partial; `observation.bmu.chapel` charted; chart unavailable | chart offered; dialogue `bmu2.ilvaren.offer` | 0 |
| accept commission | at gate; chart offered | chart active; set `fact.bmu2.admitted` | 0 |
| chart room | at room; living party; room requirement met; light rule | add that room's observation | 1 minute first time |
| take ledger | at archive; `fact.bmu2.admitted`; light; ledger on the stand; selected hero's capacity | item to that hero; ledger active if unavailable | 0 |
| take notes | at binding room; `fact.bmu2.admitted`; light; `encounter.bmu2.ring` resolved; notes in the ring; capacity | item to that hero; notes active if unavailable | 0 |
| full report | at gate; chart active; seven observations | full; 120 gp; claim `reward.bmu2.chart` with 2,700 party XP | 0 |
| partial report | at gate; chart active; one to six observations; confirm | partial; 40 gp; same event with 800 party XP | 0 |
| abandon | at gate; chart active; zero observations; confirm | abandoned; nothing paid | 0 |
| deliver ledger | at gate; ledger active; ledger actually carried | remove that item; delivered; 40 gp; claim `reward.bmu2.ledger` with 600 party XP | 0 |
| deliver notes | at gate; notes active; notes actually carried | remove that item; delivered; 40 gp; claim `reward.bmu2.notes` with 600 party XP | 0 |

No offer exists after level one's commission was abandoned, or while the chapel
is uncharted. Level one's own gate choices are unchanged. "Leave" never refuses.
Terminal chart states never re-open. Each delivery is independent of the chart
and of the other delivery, and may follow any chart state.

Observations: `observation.bmu2.descent`, `observation.bmu2.hall`,
`observation.bmu2.archive`, `observation.bmu2.ring`, `observation.bmu2.cistern`,
`observation.bmu2.castellan`, `observation.bmu2.workroom`.

Room chart rules. The descent needs no light. The hall, cistern and castellan's
hall require their encounter to be resolved. The workroom requires the castellan
encounter resolved (implied by reaching it). The binding room does **not**
require its encounter to be resolved. Every room except the descent needs active
carried light from an eligible living hero, under the opening's light rules.
Charting the archive does not require disarming the darts.

A rejected, cancelled, stale or repeated intent changes nothing: not the clock,
items, RNG, currency, XP, quests, facts or discoveries. Commit payment, item
movement, quest transition and event claim together.

## Encounters and exact rules

All four encounters use normal four-hero deployment on a 15×15 walkable grid,
`encounter=attacking`, `approach=S`, player zone x6–8 / y12–14, with no scenery,
cover, water or elevation. No encounter starts on arrival. Each needs a confirmed
attack, and pre-combat withdrawal is always available. Undead do not pursue.
The binding room's attack is offered only with active carried light.

| Encounter | Actors and positions (all facing south) | SRD XP (party) |
| --- | --- | --- |
| `encounter.bmu2.hall` | Skeletons at (3,3), (5,3), (7,3), (9,3), (11,3), (7,1); Zombies at (4,6), (6,6), (8,6), (10,6) | 6×50 + 4×50 = 500 |
| `encounter.bmu2.cistern` | Ghouls at (4,4), (7,3), (10,4); Zombies at (5,6), (9,6) | 3×200 + 2×50 = 700 |
| `encounter.bmu2.ring` | Specters at (6,5), (8,5), (7,3) | 3×200 = 600 |
| `encounter.bmu2.castellan` | Castellan Voryn Thale (Wight) at (7,2); Ghouls at (5,4), (9,4); Zombies at (4,6), (6,6), (8,6), (10,6) | 700 + 2×200 + 4×50 = 1,300 |

Actor assignment: hall skeletons `_1`–`_6` and zombies `_1`–`_4`; cistern ghouls
`_1`–`_3` and zombies `_5`–`_6`; ring specters `_1`–`_3`; castellan ghouls `_4`–`_5`
and zombies `_7`–`_10`.

XP follows SRD 5.2 Monsters → Experience Points: defeating the monsters, or
otherwise neutralizing them, earns their XP. Each encounter has one reward event
(`reward.bmu2.hall`, `reward.bmu2.cistern`, `reward.bmu2.ring`,
`reward.bmu2.castellan`) claimed once on resolution. No encounter has a peaceful
or departed resolution. Leaving the binding room's specters alone earns nothing.

**Stat fidelity.** Each creature uses its exact SRD 5.2 stat block (Monsters →
Skeleton, Zombie, Ghoul, Specter, Wight; `rules/SRD_CC_v5.2.pdf`), through the
curated `srd_ref` names. Skeleton, Zombie and Ghoul are already exact (BM12,
`engine-backend/srd/monsters.py`). BM20 must add at least:

- **Specter** (CR 1, 200 XP): AC 12, HP 22 (5d8), Speed 30 ft., Fly 50 ft.
  (hover); resistances Acid, Bludgeoning, Cold, Fire, Lightning, Piercing,
  Slashing, Thunder; immunities Necrotic, Poison and the Charmed, Exhaustion,
  Grappled, Paralyzed, Petrified, Poisoned, Prone, Restrained and Unconscious
  conditions; Darkvision 60 ft. **Incorporeal Movement** (moves through creatures
  and objects as Difficult Terrain; 1d10 Force if it ends its turn inside an
  object). **Life Drain**: +4, reach 5 ft., 2d6 Necrotic, and the target's Hit
  Point maximum decreases by the damage taken. Sunlight Sensitivity has no
  effect underground and needs no consumer here.
- **Wight** (CR 3, 700 XP): AC 14, HP 82 (11d8 + 33), Speed 30 ft.; Perception +3,
  Stealth +4; resistance Necrotic; immunities Poison, Exhaustion, Poisoned;
  Darkvision 60 ft.; Gear Studded Leather Armor. **Multiattack**: two attacks with
  Necrotic Sword or Necrotic Bow in any combination; it can replace one attack
  with Life Drain. **Necrotic Sword** +4, reach 5 ft., 1d8 + 2 Slashing plus 1d8
  Necrotic. **Necrotic Bow** +4, range 150/600 ft., 1d8 + 2 Piercing plus 1d8
  Necrotic. **Life Drain**: DC 13 Constitution save, one creature within 5 ft.;
  on a failure 1d8 + 2 Necrotic and the Hit Point maximum decreases by the damage
  taken. Sunlight Sensitivity: as the specter.
- **Hit Point maximum reduction** (Rules Glossary; Playing the Game → Hit Point
  Maximum of 0; Resting → Long Rest): stored per hero as a persistent resource.
  It survives the fight, exploration, Short Rests, save/load and restart. Healing
  cannot exceed the reduced maximum. A Long Rest restores it. A creature whose Hit
  Point maximum reaches 0 dies.

**Declared adaptations** (no silent simplification):

- **Flight on a flat arena.** Arenas have no elevation. The specter's Fly 50 ft.
  (hover) is used as its movement on the ground grid. It cannot fall or be
  knocked Prone (it is immune). This is a declared adaptation, like arena
  darkness.
- **Objects.** Arenas have no objects, so the specter's Force damage for ending a
  turn inside an object never applies. Moving through creatures as Difficult
  Terrain does apply.
- **Wight's zombies.** The SRD Life Drain lets a Humanoid slain by it rise 24 hours
  later as a Zombie under the wight's control. This is not simulated: campaign
  time does not run a 24-hour consequence for fallen heroes, and there is no
  corpse model. A hero killed by it is dead under the existing death rules.

If any other trait cannot be implemented, BM20 must stop and record a declared
variant with provenance. It may not ship a silent simplification.

**Recoverable gear** (dead actors only): skeleton `[shortbow, shortsword]`;
wight `[studded_leather]`. Zombies, ghouls and specters carry nothing.

**Accept defeat** is offered in all four fights under level one's campaign-scope
rule (all heroes at 0 HP), with the existing precombat checkpoint recovery. BM20
must confirm that `@3`'s campaign scope covers a package joined after it, or
declare the scope again here.

## The dart passage

**`trap.bmu2.darts`** — SRD 5.2 Gameplay Toolbox → Traps → Poisoned Darts
(deadly trap, levels 1–4). It sits on the hall ↔ archive route and triggers on
each crossing in either direction while armed. Access is `route_ends`: search and
both disarms are offered at the hall and at the archive.

- **Effect.** Every living hero crossing makes a DC 13 Dexterity save. Roll the
  number of darts (1d3) and the damage per dart (1d6 Poison) once per firing, and
  apply them to every hero who fails. A success takes no damage (the SRD gives no
  half damage for this trap). No condition.
- **Reset and exhaustion.** It resets after each firing until it has fired three
  times (the SRD: "resets ... if it has activated fewer than three times"). The
  firing count is persistent. After the third firing it is inert and every later
  crossing is safe. Exploration adaptation: the whole party crosses together, in
  the darts' path, as one activation.
- **Search.** 1 minute; needs light; repeatable. One Wisdom (Perception) roll per
  eligible living hero. The highest total ≥ 15 finds both the holes and the
  plate. The SRD has two separate Search actions at DC 15 (walls, then floor); one
  search with one threshold is a declared merge because the DCs are equal. Keep
  the best discovery across attempts.
- **Wedge the plate.** 1 minute; needs the plate found, light and a carried Iron
  Spikes bundle with at least one spike. Uses one spike. Disarms permanently.
- **Plug the holes.** 10 minutes (authored time; the SRD gives none); needs the
  holes found and light. No roll and no item: the SRD allows wax, cloth or
  detritus. Disarms permanently.
- **Crossing warning** `bmu2.warning.darts_cross` is shown, and the crossing
  requires confirmation, only while the plate is found and the trap is armed.
- XP: none (the SRD gives none).

**Both-side review** (story-to-game interaction review; BM16 finding). The
archive is a dead end. With `route_ends`, a party that crossed unsearched can
search and disarm from the archive, so a second firing is never forced. A party
whose only light-bearer drops on the first crossing is dark in the archive until
another conscious hero lights a light (the BM17 finding); that is correct and
reviewed. A noise-started cistern fight in the archive (below) does not change
the trap. At most three firings can ever happen, so the passage can never
strand a party permanently. The binding room and the workroom are also dead ends
but have no hazard on their edge.

## Containers

**`container.bmu2.coffer`** — archive; iron; SRD Lock (Thieves' Tools, DC 15
Dexterity (Sleight of Hand)); no trap; needs light to interact.

- Pick lock: 1 minute; repeatable; one selected hero carrying Thieves' Tools.
- Force open: 10 minutes; no roll; any living party. Its noise is previewed with
  `bmu2.warning.force_coffer` only while `encounter.bmu2.cistern` is unresolved.
  On commit, that encounter starts in the archive (`noise_locations` includes
  `loc.bmu2.archive`) with the same actors and deployment. The precombat
  checkpoint precedes the forcing commit.
- Contents (taken by the ordinary collect intent, once, atomically): 90 gp and
  one `potion_of_healing`.

**`container.bmu2.chest`** — workroom; iron-bound; SRD Lock as above; no trap;
needs light. Pick lock as above. Force open: 10 minutes, no roll, **no noise
consequence**. Contents: 160 gp and two `potion_of_healing`.

The Dax-quality +1 applies to checks made with Dax Thieves' Tools. Forcing is an
exploration abstraction of SRD Breaking Objects, as on level one.

## Documents for the warden

| Item | Location | Visible | Pick up | Weight |
| --- | --- | --- | --- | --- |
| `item.bmu2.ledger` "Ciphered ledger" | archive reading stand | from the first lit visit | once admitted, with light (starts the ledger request) | 2 lb |
| `item.bmu2.notes` "Binding notes" | inside the ring, binding room | from the first lit visit | once admitted, with light, **and** `encounter.bmu2.ring` resolved (starts the notes request) | 1 lb |

Both are quest-only, unreadable, not for sale. Source ownership, overflow and
transfer follow level one's papers. Activating a delivery request on pickup is
**new** (level one's papers request started at admission); BM20 either adds a
typed "activate on pickup" transition or records why an equivalent v4 form
(for example an `on_pickup` quest transition in the pickup action's effects)
suffices. Darkness hides the source listing and the
found paragraph. Once carried they remain in party inventory in darkness.

## Rest

- `loc.bmu2.hall`: Short Rest only, and only while `encounter.bmu2.hall` is
  resolved (**new**: a conditional rest; v2–v4 rest profiles are unconditional).
  No Long Rest.
- `loc.bmu2.descent` and every other level-two room: no rest.
- Level one's warded stair keeps its Short Rest. Long Rests remain in town.

## Scene and text selection

The `blackmarsh_undercastle_l2` catalog is the only editable runtime-copy source
for this package. Earlier catalogs and supplements are unchanged.

| Scene | Text and choices |
| --- | --- |
| Gate, offer condition met, chart unavailable | `bmu2.choice.ask_seal` appended to the gate's choices → `bmu2.ilvaren.offer`. |
| Gate, chart offered | `bmu2.choice.accept_commission` / leave. Accept shows `bmu2.ilvaren.warning_novice` first when any living hero is below level 3, then `bmu2.ilvaren.accepted`. |
| Gate, chart active | Report options (full/partial/abandon, mutually exclusive by observation count), deliver ledger/notes when carried, leave. |
| Gate, chart settled | `bmu2.ilvaren.repeat` via `bmu2.choice.ask_lower`; deliveries while still active. |
| Settlement | `bmu2.ilvaren.full` / `.partial` / `.abandoned`, then `bmu2.ilvaren.rubble` if the workroom was charted, then `bmu2.ending.*`. Deliveries: `bmu2.ilvaren.ledger`, `bmu2.ilvaren.notes`. |
| Chapel, admitted | Description `bmu2.chapel.unsealed`; exit `bmu2.name.descent`. |
| Descent | `bmu2.descent.description`; chart. |
| Hall | `bmu2.hall.guarded` (attack/withdraw) or `bmu2.hall.cleared`; Short Rest and chart after resolution. |
| Archive | `bmu2.archive.dark` or `bmu2.archive.lit`; `bmu2.ledger.found` while uncollected; coffer, dart and chart actions per state. |
| Hall, dart actions | Search/wedge/plug with the hall-side labels, per trap state. |
| Binding room | `bmu2.ring.dark`, `bmu2.ring.bound` or `bmu2.ring.cleared`; `bmu2.notes.found` while uncollected (lit); attack (lit only), chart, take notes. |
| Cistern | `bmu2.cistern.guarded` or `bmu2.cistern.cleared`. |
| Castellan's hall | `bmu2.castellan.guarded` + `bmu2.thale.challenge` on the first arrival only (greeting); attack/withdraw; then `bmu2.castellan.cleared`. |
| Workroom | `bmu2.workroom.dark` or `bmu2.workroom.lit`; chest and chart actions. |

Result messages display after committed effects. Never put selectors in text
context or delivery metadata.

## Reward and progression review

Intended quartet entering at 1,025 XP each (level one's full route from 350), or
1,000 (from 325). Level 4 needs 2,700 each (SRD 5.2 Character Creation → Level
Advancement). Party XP is split with the existing shared-event splitter.

| Route | Party XP | Each (from 1,025) | Party gp (excluding sales) |
| --- | --- | --- | --- |
| Full chart, all four fights, both writings | 500 + 700 + 600 + 1,300 + 2,700 + 600 + 600 = 7,000 | +1,750 → 2,775, level 4 | +120 +80 +90 +160 = +450 |
| Full chart, binding room left alone (no notes) | 7,000 − 600 − 600 = 5,800 | +1,450 → 2,475 | +410 |
| Full chart, all fights, no writings | 5,800 | 2,475 | +370 |
| Partial: descent and hall only | 500 + 800 = 1,300 | +325 → 1,350 | +40 |
| Partial: all but castellan and workroom, both writings | 500 + 700 + 600 + 800 + 1,200 = 3,800 | +950 → 1,975 | +40 +80 +90 = +210 |
| Admitted, abandoned without charting | 0 | 1,025 | 0 |

From 1,000 the full route reaches 2,750 (level 4). A party that leaves the
binding room and settles first can still fight it and deliver the notes later;
the full total is the same in any order. A party entering with a level-2 hero
(for example 800 XP) reaches 2,550 on the full route: level 3, not 4, hence the
warning. Level 4 is available through normal advancement only, with no
assignment and no cap change.

XP shares: combat 3,100 (44%); chart and writings 3,900 (56%). Level one's split
was 1,200 / 1,500 (44% / 56%).

Money: a full-route quartet gains 450 gp, three Potions of Healing and optional
sales: six skeletons' shortbows (12 gp each) and shortswords (5 gp each), and the
wight's studded leather (22 gp), 124 gp in all. Uses: temple potions (40 gp),
Dax upgrades (for example chain mail at 90 gp or a +1 longbow at 60 gp), torches
and spikes. Inn Long Rest 1 gp, temple rest free.

Encounter difficulty (SRD 5.2 Combat Encounter Difficulty, level-3 party of four:
Low 600, Moderate 900, High 1,600). Hall 500 is below Low (a guard, like level
one's ossuary). Cistern 700 is Low, with Paralyzed risk. Binding room 600 is Low,
but most weapon and elemental damage is halved and each hit lowers a Hit Point
maximum until a Long Rest. Castellan 1,300 is between Moderate and High. A level-2
party of four (Low 400, Moderate 600, High 800) finds the castellan above High,
hence the warning. The Poisoned Darts are deadly for levels 1–4: 1d3 × 1d6
Poison on a failed DC 13 save, at most three firings. Level-3 heroes in BM15
had 24–28 HP.

Rules consulted: Monsters (Skeleton, Zombie, Ghoul, Specter, Wight, Wraith for
the deferral; Experience Points by Challenge Rating); Gameplay Toolbox → Traps
(Poisoned Darts, and the other level 1–4 traps compared) and Combat Encounter
Difficulty; Equipment → Adventuring Gear (Lock, Iron Spikes), Armor (Studded
Leather), Selling Equipment; Magic Items → Potion of Healing; Rules Glossary →
Breaking Objects; Playing the Game → Hit Point Maximum of 0; Resting → Long Rest;
Character Creation → Level Advancement. All are in `rules/SRD_CC_v5.2.pdf`.
Authored values: report and writing rewards, room times, the 10-minute plug, the
coffer and chest contents, and the positions.

## Recovery and acceptance

Before each deployment, persist a whole precombat checkpoint, including the
fight started by forcing the coffer (checkpoint before the forcing commit).
Defeat and Accept defeat restore that checkpoint's campaign, party (including any
Hit Point maximum reductions already present), clock and RNG. Legacy
Mill/Hollowbeck behaviour is unchanged.

Normal UI journeys, restart, manual saves across districts and desktop
presentation are BM23 evidence, not established by this document.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
