# BM21 independent source-fidelity review: run 01

Fresh-context review of the raw candidate `run-01/candidate.yaml` for
`blackmarsh_undercastle_l2@1`. This is a paper review of authored content
against the packet and the oracle. It runs nothing and proves no execution,
composition or player journey. It is independent in the sense of a fresh
context that did not see the primary evaluation. It is **not** a review by a
different model family.

## Reviewer identity, settings and scope

- Model: Claude Opus 5.5, model ID `claude-opus-5-5`, as stated in my system
  context. This is the same model family as the generator named in the
  generation report.
- Harness: a Claude Code subagent launched by the parent agent with this review
  task. I launched no further agents. Sampling settings (temperature, token
  limits, reasoning effort) are not exposed to me, and I do not report values I
  cannot see. Date in context: 2026-10-01.
- Context injected by the harness before any tool call, not read by me with a
  tool: the project `CLAUDE.md` / `AGENTS.md`, a two-line memory index, and a
  git status snapshot naming changed and untracked paths and five commit
  subjects. None contained oracle, evaluation, fixture or implementation
  content. I did not open any path it named except those below.

### Inputs actually read (all in full)

1. `docs/adventures/blackmarsh/imports/undercastle-l2/packet/manifest.json`
2. The fifteen packet copies listed by the manifest, under `packet/`:
   `UNDERCASTLE_L2.md`, `UNDERCASTLE_L2_CONTRACTS.md`,
   `content/text/blackmarsh_undercastle_l2.yaml`, `v5.schema.json`, format
   documents v2–v5, authoring guides 2–5, both extension surfaces and
   `IMPORT_PROCEDURE_UNDERCASTLE_L2.md`.
3. The oracle `docs/adventures/blackmarsh/undercastle-l2-expectations.json`.
4. `run-01/candidate.yaml` (3,193 lines) and `run-01/generation-report.md`.

The catalog and the schema were read through a read-only Python indexer run in
my scratchpad. It touched only those files: it listed catalog assets (ID, kind,
text, context), extracted the schema definitions I needed, and indexed the
candidate's IDs, scene membership and labels. I also grepped those files and
computed LF SHA-256 digests.

- All fifteen packet copies match the manifest digests.
- The candidate's LF SHA-256 is `d9e9144c…0c6e0`, the value the generation report
  records. The report's is `1822ca8f…c82aa`, and the oracle's is `5835305a…cf3`.

I did not read the implementation, tests, the development fixture, earlier
imports or reviews, the primary evaluation, mapping or validation output, route
or fight results, or any other file in `imports/undercastle-l2`. I did not
follow provenance links. I ran no validator, test or CLI.

### Limitations

- I cannot see the level-one package or catalog. So I cannot verify three
  things: that `actor.bmu.ilvaren`'s copied speaker profile is identical to the
  owner's, that level one's own gate "Leave" choice does not share visible text
  with `bmu2.choice.leave`, or how level one's papers handle ownership and
  overflow. Composition, not this review, proves the first.
- The packet does not define the runtime meaning of some schema fields
  (`RewardEvent.quest`, `consumes_source`, `RewardVariant.quest_status`,
  `Quest.required_success`, and greeting firing on arrival). I judge them only
  against the field names and descriptions in the schema.
- Engine and presentation behaviour is out of scope: Life Drain, Accept defeat,
  checkpoints, light, capacity and the journal. Where an oracle case depends on
  it, I mark it as an engine or later-presentation guarantee, not as satisfied.

## Method

Every oracle inventory member, the seven edges, the fixed values, the sixteen
forbidden inferences and all 33 cases were mapped to candidate YAML paths. Then
each complete guard, effect list, ordered result message, scene condition and
callback was read against the manuscript, the contracts, the catalog context
lines and the v2–v5 format rules. Text IDs were checked for existence and slot
kind (guides 2 and 3):

- All 107 catalog assets are used.
- No candidate text ID falls outside the catalog, except the two imported
  location names. Those are permitted only as route labels, and that is how the
  candidate uses them.

## Inventory, edges and fixed values

**Inventory:** all members are present with the oracle's IDs.

| Oracle member | Candidate path |
| --- | --- |
| campaign / package / version / extends | `campaign`, `id`, `package_version: 1`, `extends[0]` = `blackmarsh_undercastle@3` |
| `site.bmu2.lower` | `sites[0]` (`source_key: blackmarsh.town.01`) |
| seven locations | `locations[0..6]` |
| `loc.bmu.gate`, `loc.bmu.chapel` | `extends[0].locations` (gate with site `site.bm.castle`, which the dependency imports, as v5 allows) |
| `quest.bmu.chart`, `observation.bmu.chapel` | `extends[0].quests[0].states: [full, partial]`, `extends[0].facts` |
| 26 actors | `extends[0].actors` (Ilvaren) + `actors[0..24]` |
| three quests | `quests[0..2]` |
| fact | `campaign_facts[0]` |
| seven observations | `facts[0..6]` |
| four encounters | `encounters[0..3]` |
| trap | `traps[0]` |
| containers | `containers[0..1]` |
| items | `items[0..1]` |
| seven reward events | `rewards[0..6]` |

Every import ID is published in `undercastle-extension-surface.json`. Nothing
writes an imported quest or fact. The only fact write is
`actions[action.bmu2.accept].resolution.result.effects[1]` (`set_campaign_fact`
on the own fact).

**Edges:** all seven match. Each is `bidirectional: true` with
`duration_rounds: 10` (one minute; the schema's `ConditionOnFailure`
description gives `600 = 1 hour`).

| Edge | Candidate route | Gate |
| --- | --- | --- |
| chapel ↔ descent | `route.bmu2.chapel_descent`, `kind: passage` | `campaign_fact fact.bmu2.admitted true` |
| descent ↔ hall | `route.bmu2.descent_hall` | `always` |
| hall ↔ archive | `route.bmu2.hall_archive` | `encounter.bmu2.hall combat`; it is the darts' `trigger.route` |
| hall ↔ ring | `route.bmu2.hall_ring` | hall `combat` |
| hall ↔ cistern | `route.bmu2.hall_cistern` | hall `combat` |
| cistern ↔ castellan | `route.bmu2.cistern_castellan` | cistern `combat` |
| castellan ↔ workroom | `route.bmu2.castellan_workroom` | castellan `combat` |

No route leads into the rubble stair. Since no encounter has a peaceful or
departed path, `combat` is the only resolved state.

**Fixed values:** all machine-comparable values match.

- **Rewards:** encounter XP 500, 700, 600 and 1,300. Chart full 120 gp / 2,700
  XP, partial 40 / 800, abandon with no event. Ledger and notes 40 / 600 each.
  Full route: 7,000 party XP and 450 gp.
- **Encounters:** 15×15 grid, `deployment: attacking`, `approach: S`,
  `trigger: explicit_confirmed_action`. Every position and actor assignment is
  identical to the contracts' table, all facing `S`. The `srd_ref`s are
  Skeleton, Zombie, Ghoul, Specter and Wight only.
- **Recoverable gear:** skeleton `[shortbow, shortsword]`, Thale
  `[studded_leather]`, all others `[]`.
- **Darts** (`traps[0]`): `Poisoned Darts` with DC 13 Dexterity;
  `damage.count` 1d3 and 1d6 poison; `on_success: no_damage`; `condition: null`;
  `reset: rearm_until` with `max_triggers: 3`; `exhausted_message`
  `bmu2.darts.empty`; tiers `holes` and `plate` at 15; `requires_light: true`.
  Disarms are `wedge` (`consume_item iron_spikes ×1`, needs `plate`) and `plug`
  (`no_item`, needs `holes`). It has `warning.tier: plate`,
  `access: route_ends`, `targets: all_living_heroes`, and a nonempty
  `adaptation`.
- **Action times:** search and wedge take 10 rounds, plug 100, and the chart
  actions 10 with `once: true`.
- **Coffer and chest:** both use the SRD Lock (`thieves_tools`, DC 15
  `sleight_of_hand`), `trap: null`, `requires_light: true`, a no-roll force of
  100 rounds and `contents_policy: take_action`.
  - The coffer's noise starts `encounter.bmu2.cistern`, with the cistern's
    `noise_locations: [loc.bmu2.archive]`. Its contents are 90 gp and one
    potion.
  - The chest has `noise: null` and contains 160 gp and two potions.
- **Light:** the descent is `dim`; the other six rooms are `dark`.
- **Rest:** only `loc.bmu2.hall.rest`: Short Rest, `long_rest_gp: null`,
  `requires` hall `combat`.
- **Novice warning:** `party_level_below level: 3`. The schema says this is true
  when *any living hero* is below the level, so a dead hero does not count, as
  BM-L2-06 requires.
- **Concession and items:** no `accept_defeat` (the v5 document says level two
  relies on `@3`'s campaign scope). No entry currency or refill field exists or
  is used. The items weigh 2 lb and 1 lb, with `sale_value_gp: 0` and no
  `documents`.

## Findings

### Source violations

**None material.** I found no unsupported behaviour, invented player prose,
price or statistic, and no forbidden inference.

- Every player-facing string is a catalog reference in a permitted slot.
- The authoring-metadata strings stay within the contracts' numbers and
  declared adaptations:
  - `reward_review`;
  - `traps[0].adaptation`;
  - `containers[*].force.adaptation`.
- Prices are left to the engine. Creature statistics are only `srd_ref` names.

### Added guards and entities, judged source-consistent

1. **Hall-side dart actions also require the hall resolved.** See the `requires`
   of `action.bmu2.search_darts_hall`, `wedge_darts_hall` and
   `plug_darts_hall`. The contracts offer search and disarm "at the hall and at
   the archive". They also give the guarded hall attack/withdraw only (catalog
   `bmu2.hall.guarded` context, oracle BM-L2-09), and the trap's route is closed
   until then. So the extra guard removes no reachable source path.
2. **Wedge and plug require `trap_armed: true`.** This is supported by the
   label contexts ("plate found, trap armed") and by BM-L2-14 ("the hall side
   then offers no disarm"). Search has no trap-state guard, matching "repeatable
   in every trap state" and guide 4.
3. **Withdraw in the binding room requires light.**
   `action.bmu2.withdraw_ring.requires`. In the dark the room offers nothing
   (`bmu2.ring.dark` context), and physical retreat is the return route. No
   pre-combat state exists in the dark, because the attack itself needs light.
4. **Workroom charting repeats the castellan guard.**
   `action.bmu2.chart_workroom.requires`. The contracts say it is implied by
   reaching the room. The repetition is redundant, not restrictive.
5. **Format-required entities.** These are format plumbing; none carries rules or
   prose.
   - `asset.bmu2.lower_map` (`Site.map_asset` is required; evidence is the map
     disclosure rule).
   - `flag.bmu2.thale_challenged`: a greeting `seen_flag`, used nowhere else.
   - `source.bmu2.ledger` and `source.bmu2.notes`.
   - The two-action pickup pattern prescribed by the v5 document.
   - The `combat` reward variants.
   - `description.bmu2.chapel_unsealed`.

### Schema or format omissions

**None material.**

- `locations[*].map_reveal` is omitted, but the schema field is
  `const: on_visit` with that default. The report's assumption 6 ("with
  `map_reveal: on_visit`") is therefore true by default, not by an authored
  field. This is a report-precision nit only.
- Every required top-level and per-entity field I checked is present.

### Evaluator or format ambiguities

These need the primary evaluation or the validator to settle. None is a source
violation.

- **A1. Combat callbacks share the attack labels.** Each callback has the same
  label as its attack action at the same location; see
  `action.bmu2.{hall,cistern,ring,castellan}_resolved.label`.
  - Guide 2 requires a label and says it does not make the callback
    player-selectable. The callbacks are in no scene, as required.
  - The procedure's evaluator rule says that "a label that is not offered falls
    back to the candidate's own declared actions with that label". After
    resolution, an attempted "Attack the guards…" could therefore resolve to two
    declared actions: the attack, and a `requires: always` callback.
  - Whether the engine refuses a player-triggered `combat_resolved` action
    decides the rejection checks. Flagged for reconciliation.
- **A2. Reward-event linkage fields alongside explicit effects.**
  - `rewards[reward.bmu2.chart].quest` and the variants' `quest_status`.
  - `rewards[reward.bmu2.ledger|notes].consumes_source`, plus the explicit
    `consume_source` and `transition_quest` effects in
    `action.bmu2.deliver_*` and `report_*`.
  - The packet does not say whether these fields are declarative cross-checks
    or operations. If they are operations, the transition or consumption is
    doubled.
  - The generator reported this (assumption 10). It is a validator question.
- **A3. Greeting timing.**
  - The schema's `Greeting` description says "once on entering an eligible
    speaker scene". The v3 document says "on the first conversation".
  - `scene.bmu2.castellan_guarded.greeting` is the right construct for "first
    arrival only". Whether arrival without a talk intent fires it is a consumer
    question (BM-L2-25). The generator reported this (gap 12).
- **A4. Novice warning after commit.**
  - `action.bmu2.accept.resolution.result.messages` emits `warning_novice` and
    then `accepted`, after the commit.
  - The confirmation slot accepts only `message` kind, and this line is
    `dialogue`. So "first" holds as message order, not as a pre-commit prompt.
  - The source makes the warning advice only, so no state differs, and
    BM-L2-06's ordered output is met. Reported (gap 11).
- **A5. Contents text appears twice right after opening.**
  - `bmu2.coffer.contents` and `bmu2.chest.contents` appear as result messages
    of the pick and force actions, and as paragraphs of
    `scene.bmu2.coffer_contents` and `scene.bmu2.chest_contents`.
  - Both follow the catalog context, so this is a presentation duplication for
    BM22, not a rule change. Reported (assumption 16).
- **A6. Smaller undefined fields.**
  - Package `title` reuses the site label `bmu2.name.lower_site`; the catalog
    has no package-title asset.
  - `entry: loc.bmu.gate` (imported) and `required_success` values are not
    defined by the packet.
  - `entry_level: 3` and `party_size: 4` are advisory only; no admission guard
    reads them.
  - All were reported and none contradicts the sources.
- **A7. Copied evidence anchor.**
  - The `take_*_again` evidence anchors paraphrase a level-one rule ("left items
    return to their source") from a document outside the packet.
  - They are labelled `adapted`, and the schema fixes
    `leave_policy: return_to_source` anyway, so the anchor has no behavioural
    effect. The generator reported the missing level-one contract (gap 13).

### Engine or later-presentation guarantees

The candidate cannot express these. They are owned by BM20 runtime or BM22/BM23
presentation and are not proven here. The generator reported each one.

- **Creatures and drain:** Life Drain Hit Point maximum reduction, its
  persistence, the Long Rest restore, death at 0, and the exact Specter and
  Wight blocks. Also the declared creature adaptations: flight on a flat arena,
  no arena objects, and no zombie rising.
- **Combat framing:** arena darkness, no pursuit, and specters inert outside the
  ring.
- **Devices:** the noise preview, and the checkpoint before forcing. The
  Iron-Spikes and Thieves' Tools possession checks are only intrinsic refusals,
  because no carried-item condition exists in the union. So in BM-L2-15 a
  "Wedge unavailable" choice may still be displayed and then be rejected.
- **Light, capacity and delivery:** the opening's light rules, carrying
  capacity, and "actually carried" at delivery beyond
  `source_state carried`.
- **Journal:** request titles hidden until pickup. The quest state is
  represented correctly as `unavailable` until the first pickup.
- **Recovery and composition:** Accept defeat under `@3`'s campaign scope;
  chained composition and the join after an `@2`→`@3` upgrade; one-click
  withdrawal with movement; nothing respawning.

## Case review (33)

"Met" means the candidate's authored guards, effects and messages express the
case; it says nothing about execution.

| Case | Candidate evidence | Review |
| --- | --- | --- |
| 01 | `scene.bmu2.gate_offer.requires` and `action.bmu2.ask_seal.requires` need `quest.bmu.chart` full/partial and the chapel fact. The `imported_descriptions` variant needs the admitted fact, and so does `route.bmu2.chapel_descent.requires`. | Met |
| 02 | `ask_seal`: 0 rounds, `transition_quest unavailable→offered`, message `bmu2.ilvaren.offer`, no reward | Met; level-one immutability is composition |
| 03 | Same guard accepts `partial` with `observation.bmu.chapel` | Met |
| 04 | `abandoned` not in the guard; chapel fact required | Met |
| 05 | `accept`: `offered→active`, `set_campaign_fact`; requests stay `unavailable`; chapel variant; route gate; 0 rounds | Met |
| 06 | `party_level_below 3` (any living hero) message before `accepted`; no refusing guard | Met (after commit; A4) |
| 07 | `leave_offered`: `dismiss`, no effects; offered persists | Met |
| 08 | `loc.bmu2.descent.lighting: dim`; `chart_descent.requires: always`, 10 rounds, once; no `rest` | Met |
| 09 | Hall `guarded` variant needs no light; `scene.bmu2.hall_guarded` = attack (confirmed `bmu2.warning.attack_hall`) + withdraw; exits gated on `combat`; `start_encounter` only by the player | Met |
| 10 | 500 XP event; skeleton gear only; exits open; rest `requires combat`, `long_rest_gp: null`; cleared fallback | Met; respawn is engine |
| 11 | Route trigger; no warning until `plate` found; save, count, damage and `no_damage` declared; `rearm_until` | Met (dice resolution is engine) |
| 12 | `max_triggers: 3`, `exhausted_message: bmu2.darts.empty` | Met |
| 13 | `search_darts_hall`: light, 10 rounds, messages selected by `trap_found plate`; warning tier `plate` | Met |
| 14 | `search_darts_archive` and `wedge_darts_archive` at the archive (v5 direct route-end actions); `trap_armed true` hides hall disarms afterwards | Met |
| 15 | `plug_*`: 100 rounds, `no_item`, needs `holes`; search unguarded by state | Met; "wedge unavailable" is an intrinsic refusal |
| 16 | Archive dark fallback; `scene.bmu2.archive` and `scene.bmu2.archive_ledger` need light; source `visible_when` light | Met |
| 17 | `take_ledger_first`: 0 rounds, `take_source` + `unavailable→active`; `deliver_ledger`: consume, delivered, 40/600, `bmu2.ilvaren.ledger`; no chart guard | Met (A2) |
| 18 | `force_coffer` has no authored confirmation; noise → cistern; `noise_locations` archive; one callback resolves the single encounter | Met; checkpoint ordering is engine |
| 19 | `pick_coffer`: light, closed, 10 rounds, repeatable; `take_action` 90 gp + 1 potion | Met; collect is engine |
| 20 | Ring dark fallback; `scene.bmu2.ring` and `scene.bmu2.ring_notes` need light | Met |
| 21 | `chart_ring` light only; notes paragraph lit while available; take needs `combat`; attack not gated on the chart | Met |
| 22 | `attack_ring` light + unresolved, confirmation `bmu2.warning.attack_ring`; 600 XP; cleared variant; notes pickup and delivery | Met |
| 23 | `srd_ref: Specter` only | Engine guarantee |
| 24 | Guarded variant needs no light; three ghouls and two zombies, gear `[]`; 700 XP; castellan edge gate | Met |
| 25 | `scene.bmu2.castellan_guarded.greeting` with dedicated flag; attack/withdraw; workroom edge gated | Met (A3) |
| 26 | Wight `srd_ref` + `studded_leather`; 1,300 XP; edge; cleared fallback | Met; stat block and drain are engine |
| 27 | Workroom lit variant; `force_chest` with `noise: null` and no confirmation; pick DC 15; contents 160 gp + 2 potions; no rubble route | Met |
| 28 | `report_full`: 7/7, `active→full`, `claim full`; messages full → rubble (workroom fact) → `ending.full`; the admitted fact is never unset | Met |
| 29 | `report_partial`: 1–6, confirmation, `active→partial`, 40/800; rubble only with the workroom fact | Met |
| 30 | `abandon`: 0/7, confirmation, `active→abandoned`, no claim; requests untouched | Met |
| 31 | Reward totals 7,000 XP and 450 gp; three potions | Met as authored; split and advancement are engine |
| 32 | No candidate field; relies on `@3` campaign scope | Engine guarantee |
| 33 | `extends` pins `@3` | Composition and migration guarantee |

## Forbidden inferences

None is enabled by the candidate.

- **Atacyl, the helmet and the army.** The candidate adds no prose. The catalog
  lines it selects keep these within the contracts.
- **Rubble.** No route leads into the rubble stair.
- **Writings.** There are no documents, so nothing is readable.
- **Thale.** The castellan offers attack or withdraw only.
- **Creatures.** Only the five permitted creatures appear.
- **Offer conditions.** The offer requires full or partial plus the chapel.
- **Journal.** Requests stay `unavailable` until pickup.
- **Specters.** The specters are never required: the chart needs no ring
  resolution and nothing auto-starts.
- **Rests and darts.** The candidate claims no Short Rest restore. It has
  `no_damage` and `max_triggers: 3`.
- **Darkness.** Every dark-room reveal is light-gated, through display variants,
  scene requirements, source visibility, container and trap light and action
  guards.
- **No upcasting, no Long Rest below ground.** Neither is offered.
- **Context and voice.** Catalog context and voice are not used as branches.
- **Earlier packages.** Earlier packages are only imported.
- **Level cap.** There is no level cap.

## Verdict

**Source fidelity for the bounded authoring/backend gate: pass, with no
material source violation to reconcile.**

- The raw candidate faithfully represents:
  - every oracle inventory member, the seven edges and all machine-comparable
    fixed values;
  - the admission chain and the quest and fact transitions;
  - the four encounters with their exact positions and creatures, and the dart
    passage with both-end access;
  - the containers, the pickup-activated requests and the conditional rest;
  - the imported chapel description, the one-time challenge, rewards, ordered
    settlement messages and revisits.
- Ambiguities A1–A3 should be reconciled with the primary evaluation and the
  validator. A1 can affect how the evaluator resolves labels; A2 can affect
  single application of the transition or consumption if the reward-event fields
  are operational; A3 decides whether the greeting fires on arrival.
- This verdict does not claim schema validation, composition, route or fight
  results, runtime persistence, balance, presentation or a player journey.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
