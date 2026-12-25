# Beneath Blackmarsh Castle — scene, state and reward contracts, version 2

Authoring specification for BM11–BM13. It is not a schema accepted by today's
loader. The backend must implement these contracts or reject the package, and
unknown fields must not survive as silent metadata. Companion input:
[UNDERCASTLE.md](UNDERCASTLE.md). Required engine work is listed in
[ENGINE_GAPS.md](ENGINE_GAPS.md#undercastle-bm10).

## Revision 2 clarifications (27 September 2026)

These reviewed rules supersede ambiguous wording below and in the unchanged
companion manuscript/catalog context. They were fixed before the fresh trial.
The reviewed player-facing text itself is unchanged.

- Package version is 2. `entry` is the joined campaign's `loc.bm.harbor`, declared
  through the opening extension surface. The gate is a district destination.
- The acquired recommendation is available anywhere through the document/journal
  view, including after save/reload. Before acquisition it is unavailable.
  Acquisition emits only `bmu.mara.recommendation`; the document text is read
  separately. Local reread choices use the same acquired document.
- On the first conversation with Mara after admission, display
  `bmu.mara.potions` once and persist that it was shown. No purchase is required.
  Later conversations still offer the potion service without repeating the line.
- First charting remains possible after partial reporting or abandonment because
  admission persists. Its prerequisites are the room, living-party, encounter,
  light and not-yet-charted rules only. Do not add an active-chart-quest gate to
  a chart action or its containing scene. The first lit chart of the pens still
  inspects the cache exactly once after either terminal outcome.
- Both searches remain repeatable after maximum discovery and after disarming or
  triggering. They still consume their normal minute, require light and retain
  best discovery. No armed-only or not-yet-found gate may hide or block them.
- Defacing the glyph, wedging the plate and disarming the needle require carried
  light for their whole minute, even after discovery. This is the user-approved
  continuing-light exploration policy; the underlying SRD values are unchanged.
- Needle-success copy is shown only after actual successful disarming. A failed
  attempt which triggers the needle leaves it inert and never emits
  `bmu.box.needle_disarmed`.
- Opening the strongbox and taking its contents are separate. Force/pick opening
  cannot fail because nobody can hold the potion. Contents remain optional;
  later collection through ordinary loot controls takes the 40 gp and potion
  together, at zero time, to the selected eligible hero (gp shared by the party).
  Collection requires the open box, light and sufficient capacity, and is once
  only and atomic. Any table total including 40 gp assumes collection occurred.
- Working papers are listed on the lit study desk from the first lit visit.
  Darkness must hide the available-source listing and found paragraph as well as
  the room picture. Once carried they remain in party inventory in darkness.
- Dax buys only eligible mundane item kinds in his declared stock table, subject
  to existing equipped, magic, price and zero-gp exclusions. Stock-only resale
  is an executable policy, not merely shop dialogue.
- Accept defeat covers all combat in this joined Blackmarsh campaign, including
  opening encounters, under the existing all-heroes-at-zero condition. It is
  opt-in campaign policy supplied by this package; earlier package identity and
  legacy Mill/Hollowbeck behavior are unchanged.
- On loyalist departure, emit `bmu.sefton.departing` once. The location changes
  its description to `bmu.chapel.after_departed`; do not repeat that description
  as an extra result message.

## Identity and ownership

- Campaign `blackmarsh`; package `blackmarsh_undercastle`, version 2. It joins
  an existing campaign alongside `blackmarsh_opening` (BM11). The opening
  package, its catalog and its frozen inputs stay unchanged.
- Sites: new `site.bm.undercastle` (establishment `blackmarsh.town.01`, within
  locale 0913). New town locations `loc.bmu.gate` and `loc.bmu.dax` extend the
  opening's `site.bm.castle`.
- **Cross-package extensions** (BM11 must support them without changing the
  opening's pinned identity):
  - edges from the opening's `loc.bm.harbor` to `loc.bmu.gate` and `loc.bmu.dax`;
  - two temple actions at the opening's `loc.bm.temple`
    (`action.bmu.request_recommendation`, `service.bmu.potions`);
  - read-only conditions on the opening's `quest.bm.survey` status.
- Actors (all original additions): `actor.bmu.ilvaren` (Warden Ilvaren Sael,
  Greywood elf), `actor.bmu.wenna` (Wenna Dax, shopkeeper), `actor.bmu.sefton`
  (Sefton Hale, loyalist leader), `actor.bmu.loyalist_1` and `_2`
  (non-speaking), `actor.bmu.skeleton_1`–`_4`, `actor.bmu.zombie_1`–`_2`,
  `actor.bmu.ghoul_1`–`_2`. It reuses the opening's `actor.bm.mara`; her speaker
  profile is copied verbatim into this catalog and must stay identical.
- Quests: `quest.bmu.chart` and `quest.bmu.papers`, each with its own status.
- Facts (campaign-owned, typed, never set by prose): `fact.bm.temple_recommendation`
  and `fact.bmu.admitted`.
- Portable party, campaign ownership, gp currency and the single game clock work
  exactly as in the opening [CONTRACTS.md](CONTRACTS.md). No entry refill.

## Location graph

Every edge is bidirectional and costs one minute in either direction. There are
no other movement edges. In particular, the sealed stair and the loyalists'
crawlway cannot be entered.

| From | To | Requirement | Site / light |
| --- | --- | --- | --- |
| `loc.bm.harbor` | `loc.bmu.gate` | none | castle, bright |
| `loc.bm.harbor` | `loc.bmu.dax` | none | castle, bright |
| `loc.bmu.gate` | `loc.bmu.stair` | `fact.bmu.admitted` | undercastle, dim |
| `loc.bmu.stair` | `loc.bmu.ossuary` | none | undercastle, dark |
| `loc.bmu.ossuary` | `loc.bmu.gallery` | ossuary encounter resolved | undercastle, dark |
| `loc.bmu.ossuary` | `loc.bmu.pens` | ossuary encounter resolved | undercastle, dark |
| `loc.bmu.ossuary` | `loc.bmu.chapel` | ossuary encounter resolved | undercastle, dim (loyalist candles; stays dim after they leave) |
| `loc.bmu.gallery` | `loc.bmu.study` | none; crossing fires the statue while it is armed | undercastle, dark |

Initially visible on the map: gate and Dax as town nodes. Undercastle rooms appear
only when entered. The public undercastle map shows the entrance stair only.
Darkness hides room pictures without carried light, as for the lighthouse store.
Arenas use the existing tactical grid. Arena darkness and obscurement are not
simulated in this increment. This is a declared adaptation: fights are resolved
as if lit by the party's carried light.

## Quest and fact transitions

Chart status is one of offered, active, full, partial, abandoned; it is
unavailable before admission is possible. Papers status is one of unavailable,
active, delivered. Initial state: no facts set; chart unavailable; papers
unavailable; nothing charted, resolved, searched, disarmed or collected.

| Intent | Preconditions | Atomic result | Time |
| --- | --- | --- | --- |
| request recommendation | at temple; survey full or partial; fact not set | set `fact.bm.temple_recommendation`; add document | 0 |
| (no recommendation) | at temple; survey refused or abandoned | dialogue only; no state change | 0 |
| buy potion | at temple; `fact.bmu.admitted`; party gp ≥ 40 | −40 gp; one Potion of Healing to the selected hero (capacity rules) | 0 |
| ask warden | at gate; no recommendation | refusal dialogue only | 0 |
| accept commission | at gate; recommendation; chart offered | chart active; papers active; set `fact.bmu.admitted` | 0 |
| chart room | at room; living party; room requirement met; light rule | add that room's observation | 1 minute first time |
| full report | at gate; chart active; six observations | full; 60 gp; claim `reward.bmu.chart` with 1,200 party XP | 0 |
| partial report | at gate; chart active; one to five observations; confirm | partial; 20 gp; same event with 400 party XP | 0 |
| abandon | at gate; chart active; zero observations; confirm | abandoned; nothing paid | 0 |
| deliver papers | at gate; papers active; papers actually carried | remove that item; delivered; 25 gp; claim `reward.bmu.papers` with 300 party XP | 0 |

Observations: `observation.bmu.stair`, `observation.bmu.ossuary`,
`observation.bmu.gallery`, `observation.bmu.study`, `observation.bmu.pens` and
`observation.bmu.chapel`. Chart becomes offered when the party first speaks to the warden holding the
recommendation. "Leave" never refuses. Terminal chart states never re-open.
Papers delivery is independent of the chart and may follow any chart state.

Room chart rules. The stair needs no light. The ossuary, pens and chapel require
their encounter to be resolved. Dark rooms need active carried light from an
eligible living hero, under the opening's light rules. Charting the gallery does
not require disarming the statue.

A rejected, cancelled, stale or repeated intent changes nothing: not the clock,
items, RNG, currency, XP, quests, facts or discoveries. Commit payment, item
movement, quest transition and event claim together.

## Encounters and exact rules

All three encounters use normal four-hero deployment on a 15×15 walkable grid,
`encounter=attacking`, `approach=S`, player zone x6–8 / y12–14, with no scenery,
cover or elevation. No encounter starts on arrival. Each needs a confirmed
attack, and pre-combat withdrawal is always available. Undead do not pursue.

| Encounter | Actors and positions (all facing south) | SRD XP (party) |
| --- | --- | --- |
| `encounter.bmu.ossuary` | Skeletons at (4,3), (6,3), (8,3), (10,3); Zombies at (5,6), (9,6) | 4×50 + 2×50 = 300 |
| `encounter.bmu.pens` | Ghouls at (5,4), (9,4) | 2×200 = 400 |
| `encounter.bmu.loyalists` | Sefton (Cultist Fanatic) at (7,2); Cultists at (5,4), (9,4) | 450 + 2×25 = 500 |

XP follows SRD 5.2 Monsters → Experience Points: defeating the monsters, or
otherwise neutralizing them, earns their XP. Each encounter has one reward event
(`reward.bmu.ossuary`, `reward.bmu.pens`,
`reward.bmu.loyalists`) claimed once on resolution. Letting
the loyalists leave resolves `encounter.bmu.loyalists` as "departed" and claims
the same event. Engine outcomes are recorded per actor.

**Stat fidelity.** Each creature uses its exact SRD 5.2 stat block (Monsters →
Skeleton, Zombie, Ghoul, Cultist, Cultist Fanatic; `rules/SRD_CC_v5.2.pdf`),
through the curated `srd_ref` names. Today's sheets are simplified. BM12 must
add at least:
- **Skeleton:** Shortbow, Bludgeoning Vulnerability, Poison immunity, Exhaustion
  and Poisoned immunity.
- **Zombie:** Undead Fortitude; Poison immunity.
- **Ghoul:** Multiattack (two Bites, 1d6+2 Piercing plus 1d6 Necrotic), and the
  Claw's DC 10 Constitution save against Paralyzed.
- **Cultist:** the Ritual Sickle's +1 Necrotic.
- **Cultist Fanatic:** the Pact Blade's +2d6 Necrotic; Spellcasting (Light,
  Thaumaturgy, Command 2/Day, Hold Person 1/Day, spell save DC 12); Spiritual
  Weapon 2/Day as a Bonus Action. Enemy use of the existing Command, Hold Person
  and Spiritual Weapon resolvers is required.

If a trait cannot be implemented, BM12 must stop and record a declared variant
with provenance, as for the opening bandits. It may not ship a silent
simplification. The Swarm of Rats is deliberately not used (swarm occupancy is
unsupported).

**Recoverable gear** (dead actors only): skeleton `[shortbow, shortsword]`;
cultist `[leather, sickle]`; fanatic `[leather, holy_symbol]`. Zombies and ghouls
carry nothing. Living or departed loyalists keep their gear.

## Traps and the strongbox

**`trap.bmu.statue`** — SRD 5.2 Gameplay Toolbox → Traps → Fire-Casting Statue.
It triggers on the gallery ↔ study edge in either direction while armed. Every
living hero makes a DC 15 Dexterity save: 2d10 Fire on a failure, half on a
success. It resets after every crossing (the SRD resets it each turn). This is a
declared exploration adaptation: the whole party crosses together, inside the
15-foot Cone.

- Search: 1 minute; needs light; repeatable. One Wisdom (Perception) roll per
  eligible living hero. The highest total ≥ 10 finds the glyph; ≥ 15 also finds
  the plate. Keep the best discovery across attempts.
- Deface the glyph: 1 minute; needs the glyph found and a carried slashing or
  piercing weapon, or Thieves' Tools. Disarms permanently.
- Wedge the plate: 1 minute; needs the plate found and a carried Iron Spikes
  bundle with at least one spike. Uses one spike. Disarms permanently.
- A crossing warning (`bmu.warning.statue_cross`) is shown only while the plate
  is found and still armed.

**`container.bmu.strongbox`** — iron, locked (SRD Lock: Thieves' Tools, DC 15
Dexterity (Sleight of Hand)), with **`trap.bmu.needle`** (SRD Poisoned Needle).
Contents: 40 gp and one `potion_of_healing`. The box needs light to interact.

- Search box: 1 minute; repeatable. DC 15 Wisdom (Perception) per eligible living
  hero. Success marks the needle found.
- Disarm needle: 1 minute; needle found; one selected hero carrying Thieves'
  Tools; DC 15 Dexterity (Sleight of Hand). Failure triggers the needle on that
  hero.
- Pick lock: 1 minute; repeatable; Thieves' Tools; DC 15 Dexterity (Sleight of
  Hand). If the needle is armed, it triggers on the picker first, whatever the
  check result.
- Force open: 10 minutes; no roll; any living party. Does not trigger the needle.
  Its noise is previewed with `bmu.warning.force_box` only when the pens
  encounter is unresolved. On commit, the pens encounter starts in the study.
  Treat this as `encounter.bmu.pens` with the same actors and deployment.
- Needle effect: DC 11 Constitution save. On a failure, 1d10 Poison damage and
  the Poisoned condition for 1 hour (existing status duration). On a success,
  half damage only. Afterwards the needle is inert.
- The Dax-quality +1 applies to checks made with Dax Thieves' Tools.
- Forcing the box is an exploration abstraction of SRD Breaking Objects (iron
  AC 19, Small resilient 10 HP). No weapon attacks are simulated.

**`cache.bmu.pens`** — hidden. On the first lit charting of the pens, every
eligible living hero makes one Wisdom (Perception) check against DC 12. Rolls
persist, with no retry. The pool is `[chain_shirt, shield, healers_kit]`: select
at most one missing useful item, or none. It is unlocked and untrapped.

**`item.bmu.papers`** — "Atacyl's working papers": 2 lb, quest-only, no sale,
unreadable. It is visible on the lit study desk from its first lit visit, needs
no roll, and can be picked up while papers is active. Source ownership, overflow
and transfer follow the opening's supplies bundle.

Trap XP: none (the SRD gives none). Checks and saves use existing resolvers
(Tactical Mind, Inspiration and similar optional decisions as usual). A
cancelled or stale trap intent changes nothing.

## Services

**Temple potions** — `service.bmu.potions`: needs `fact.bmu.admitted`. One
Potion of Healing (SRD: 2d4 + 2, Common) for 40 gp each, with unlimited stock.
It follows SRD 5.2 Equipment → Spellcasting Services / Magic Items pricing
(50 GP), adapted to the source's "good rates".

**Dax Brothers** — `shop.bmu.dax`, always open. Buy price is ceil(1.2 × SRD cost)
in whole gp. Stock is unlimited in this increment.

| Item | SRD cost | Dax price | Dax-quality +1 |
| --- | --- | --- | --- |
| Dagger | 2 GP | 3 gp | attack rolls |
| Mace | 5 GP | 6 gp | attack rolls |
| Spear | 1 GP | 2 gp | attack rolls |
| Shortsword | 10 GP | 12 gp | attack rolls |
| Scimitar | 25 GP | 30 gp | attack rolls |
| Longsword | 15 GP | 18 gp | attack rolls |
| Greatsword | 50 GP | 60 gp | attack rolls |
| Shortbow | 25 GP | 30 gp | attack rolls |
| Longbow | 50 GP | 60 gp | attack rolls |
| Leather Armor | 10 GP | 12 gp | none |
| Studded Leather Armor | 45 GP | 54 gp | none |
| Chain Shirt | 50 GP | 60 gp | none |
| Chain Mail | 75 GP | 90 gp | none |
| Shield | 10 GP | 12 gp | none |
| Thieves' Tools | 25 GP | 30 gp | ability checks using them |
| Healer's Kit | 5 GP | 6 gp | none (no roll) |
| Iron Spikes (bundle of 10) | 1 GP | 2 gp | none |
| Torches (pack of 5) | 5 CP | 1 gp | none |

Torches are sold in packs of 5 at 1 gp because currency is gp-only. This is a
declared adaptation. Dax quality is an item property: it is non-magical, does
not overcome resistances, and does not stack. Existing equipment, capacity and
preset rules apply.

Selling: floor(SRD cost ÷ 2) in whole gp, for mundane equipment with an SRD
price in this table (including salvaged leather, shortswords and shortbows).
Items worth 0 gp by this rule (for example a Sickle, Spear, Iron Spikes or
torches), items without an SRD price (Holy Symbol), quest items, equipped items
and magic items (including potions) cannot be sold. Dax-quality items sell at the base
rate. Selling takes 0 minutes. (SRD 5.2 Equipment → Selling Equipment.)

## Scene and text selection

The `blackmarsh_undercastle` catalog is the only editable runtime-copy source
for this package. The opening catalog is unchanged.

| Scene | Text and choices |
| --- | --- |
| Temple, survey full/partial, no letter | `bmu.choice.request_recommendation` appended to the opening's temple choices; `bmu.mara.recommendation` on commit. |
| Temple, survey refused/abandoned | `bmu.choice.ask_further_work` → `bmu.mara.no_recommendation`, no state change. |
| Temple, admitted | `bmu.choice.buy_potion` (price in label) → `bmu.mara.potions` first time. |
| Harbor | Opening text plus exits `bmu.name.gate` and `bmu.name.dax`. |
| Dax | `bmu.dax.description`, `bmu.wenna.welcome`; buy/sell lists use item names and backend prices; `bmu.choice.ask_quality` → `bmu.wenna.quality`; `bmu.choice.ask_buyback` → `bmu.wenna.buyback`. |
| Gate, no letter | `bmu.gate.description`, `bmu.ilvaren.no_letter`; leave. |
| Gate, offered | `bmu.ilvaren.offer`; accept/leave. Accept shows `bmu.ilvaren.warning_novice` first when any living hero is below level 2, then `bmu.ilvaren.accepted`. |
| Gate, active | Objective-driven report options (full/partial/abandon, mutually exclusive by observation count), deliver papers when carried, descend, leave. |
| Gate, settled | `bmu.ilvaren.repeat`; papers delivery if still active. |
| Settlement | `bmu.ilvaren.full` / `.partial` / `.abandoned`, then `bmu.ilvaren.breach` if the chapel was charted, then `bmu.ending.*`. Papers: `bmu.ilvaren.papers`. |
| Stair | `bmu.stair.description`; rest; chart. |
| Ossuary | `bmu.ossuary.guarded` (attack/withdraw) or `bmu.ossuary.cleared`. |
| Gallery | `bmu.gallery.dark` or `bmu.gallery.lit`; search, deface, wedge and chart per state. |
| Study | `bmu.study.dark` or `bmu.study.lit`; `bmu.papers.found` while uncollected; box actions per state. |
| Pens | `bmu.pens.guarded` or `bmu.pens.cleared`; `bmu.cache.found` only on discovery. |
| Chapel | `bmu.chapel.occupied` + `bmu.sefton.first` (let them leave / attack / withdraw); then `bmu.chapel.after_departed` or `bmu.chapel.after_combat`. `bmu.sefton.departing` plays once on departure. |
| Combat, all heroes at 0 HP | `bmu.choice.accept_defeat` → `bmu.warning.accept_defeat` → existing defeat recovery. |

Result messages display after committed effects. Never put selectors in text
context or delivery metadata.

## Reward and progression review

Intended quartet entering at 350 XP each (full survey plus supplies), or 325
(full survey only). Party XP is split with the existing shared-event splitter.

| Route | Party XP | Each (from 350) | Party gp (excluding sales) |
| --- | --- | --- | --- |
| Full chart, all three fights, papers | 300 + 400 + 500 + 1,200 + 300 = 2,700 | +675 → 1,025, level 3 | +60 +25 +40 = +125 |
| Same, loyalists let go | 2,700 | 1,025, level 3 | +125 |
| Full chart without papers | 2,400 | +600 → 950, level 3 | +100 (+40 box) |
| Partial: stair and ossuary only | 300 + 400 = 700 | +175 → 525 | +20 |
| Admitted, abandoned without charting | 0 | 350 | 0 |

From 325 the full route reaches exactly level 3 (1,000). A level-1 party from a
partial report (125 each) reaches level 2 (800) on the full route. Level 3 is
available through normal advancement only, with no assignment and no cap change.

Money: a full-route quartet arrives with about 95 gp and gains about 125 gp plus
optional sales (four salvaged shortswords sell for 5 gp each). Uses: potions
(40 gp), Dax upgrades (for example a +1 longsword at 18 gp, or a chain shirt at
60 gp), torches and spikes. Inn Long Rest is still 1 gp and the temple rest free.

Encounter difficulty (SRD 5.2 Combat Encounter Difficulty, level-2 party of
four: Low 400, Moderate 600, High 800). Ossuary 300 is below Low. Pens 400 is
Low, but with Paralyzed risk. Loyalists 500 is Low–Moderate, and spell-heavy.
Traps: statue deadly (levels 1–4) but clued and disarmable; needle a nuisance.
Level-1 parties face the same fights at a higher budget ratio (Low 200, Moderate
300): the ossuary is Moderate and the loyalists above High, hence the warning.

Rules consulted: Monsters (the five stat blocks; Experience Points by Challenge
Rating); Gameplay Toolbox → Traps (Fire-Casting Statue, Poisoned Needle) and
Combat Encounter Difficulty; Equipment → Weapons, Armor, Tools (Thieves' Tools),
Adventuring Gear (Lock, Iron Spikes, Torch), Selling Equipment, Spellcasting
Services; Magic Items → Potion of Healing; Rules Glossary → Breaking Objects;
Character Creation → Level Advancement. All are in `rules/SRD_CC_v5.2.pdf`.
Authored values: DC 12 cache, 40 gp potion rate, report and papers rewards, room
times, the torch pack, and the Dax quality property.

## Recovery and acceptance

Before each deployment, persist a whole precombat checkpoint. That includes a
fight started by forcing the strongbox, where the checkpoint is taken before the
forcing commit. Defeat and Accept defeat restore that checkpoint's campaign,
party, clock and RNG. Accept defeat is offered only in Blackmarsh campaign
combat, and only when no party member has HP above 0. Legacy Mill/Hollowbeck
behaviour is unchanged.

Normal UI journeys, restart, manual saves across districts and desktop
presentation are BM15 evidence, not established by this document.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
