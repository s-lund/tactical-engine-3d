# BM21 revision 2, run 01: independent source-fidelity review

Subject: the raw, unrepaired candidate `run-01/candidate.yaml` (package
`blackmarsh_undercastle_l2` version 1, `schema_version: 5`, profile
`authored-district-v5`, extending `blackmarsh_undercastle@3`) and its
`run-01/generation-report.md`. Reviewed on 1 October 2026 against the frozen
sixteen-file generator packet and the withheld oracle
`docs/adventures/blackmarsh/undercastle-l2-expectations.json`.

This is a static, by-hand review. It is **not** CLI validation, composition,
a route or fight check, a negative probe or a player journey.

## Reviewer identity and settings

- Model: Claude Opus 5.5 (model ID `claude-opus-5-5`, as stated in this
  session's system context). It ran as a subagent in Claude Code (Claude Agent
  SDK) on Windows 11, launched by a parent agent with the task text.
- Sampling settings (temperature, top-p, reasoning budget) are not exposed to
  me, so I do not report them.
- **Same model family as the generator.** The generation report names the same
  model. This review is independent because it ran in a fresh context. It does
  not claim to come from a separate model family.
- Context: fresh for this task. The harness injected, without my reading them,
  the repository's `CLAUDE.md`/`AGENTS.md` project instructions, the user's
  memory index (two entry titles) and a git-status snapshot. That snapshot held
  the branch, the subjects of recent commits and the untracked paths. One
  commit subject summarizes the **first** revision's import trial at headline
  level. I used none of this as evidence, and I did not open any of those commits
  or paths.

## Input scope actually read

All of the following were read in full:

1. `docs/adventures/blackmarsh/imports/undercastle-l2-v2/packet/manifest.json`
2. Beneath `.../undercastle-l2-v2/packet/`: `docs/adventures/blackmarsh/UNDERCASTLE_L2.md`,
   `docs/adventures/blackmarsh/UNDERCASTLE_L2_CONTRACTS.md`,
   `content/text/blackmarsh_undercastle_l2.yaml`, `docs/adventure-candidates-v2.md`,
   `-v3.md`, `-v4.md`, `-v5.md`, `docs/adventure-candidates/authoring-guide-v2.md`
   to `-v6.md`, `docs/adventures/blackmarsh/opening-extension-surface.json`,
   `docs/adventures/blackmarsh/undercastle-extension-surface.json`,
   `docs/adventures/blackmarsh/IMPORT_PROCEDURE_UNDERCASTLE_L2_V2.md`.
3. `docs/adventure-candidates/v5.schema.json` (packet copy). I did not read
   its 4,880 lines one by one. A read-only Python helper printed the top-level
   properties and every `$defs` entry the candidate uses into my scratchpad,
   and I read that dump.
4. `docs/adventures/blackmarsh/undercastle-l2-expectations.json` (oracle).
5. `docs/adventures/blackmarsh/imports/undercastle-l2-v2/run-01/candidate.yaml`
   (1,626 lines) and `run-01/generation-report.md`.

Helpers: one directory listing of the packet (names and sizes). One read-only
PyYAML script indexed only the candidate and the packet catalog. It
cross-referenced every `text_id`, checked catalog kinds and dialogue speakers
per slot, counted IDs, scene membership and labels shared at one location. It
imports nothing from the repository and is not the repository validator.

Not read: implementation, tests, the development fixture, `run-01/prompt.md`
(which the generation report lists as one of its reads), every other file in
`undercastle-l2-v2` (including `evaluation.json` and any mapping or check
output), the first revision's `imports/undercastle-l2`, provenance links,
the SRD PDF and git history. I ran no validator, test or CLI.

## Verdict

**Source fidelity: pass for the bounded authoring/backend gate. This review
raises no material source violation.**

The candidate covers every oracle inventory member, all seven edges, every
machine-comparable fixed value and all sixteen forbidden inferences. For each
of the 33 cases it has a path that matches, or the case depends only on engine
or presentation guarantees that v5 cannot express. I found no invented
mechanic, price, statistic or player-facing prose. Every player-facing
`text_id` belongs to the frozen catalog, except the two owner name labels
`bmu.name.gate` and `bmu.name.chapel`, which come from the `@3` surface. Every
catalog asset is used. Kinds and dialogue speakers fit their slots.

The findings below are minor interpretations (section A), format omissions
that the generator reported correctly (B), evaluator or format ambiguities
that execution must settle (C), and engine or presentation guarantees (D).

The verdict covers source fidelity only. It does not certify validity,
composition, the route and fight checks, the negative probes, persistence,
balance or any BM22/BM23 player journey.

## A. Source deviations and interpretations (none material)

| # | Path (candidate.yaml) | Finding | Severity |
| --- | --- | --- | --- |
| A1 | `actions[action.bmu2.withdraw_ring]` (l. 1217–1228): `requires` is only `encounter_status ring unresolved` | Withdraw is offered in the **dark** binding room. The catalog's `bmu2.ring.dark` context says darkness reveals neither the ring nor the specters, and `bmu2.choice.withdraw` is labelled for "any level-two encounter room". So the dark room's menu hints at an encounter. Case BM-L2-20 forbids only attack, chart and take in the dark, so this is not a case failure. | Minor (presentation) |
| A2 | `minimum_rounds` on chart/search/wedge/pick (10) and plug/force (100), for example l. 945, 966, 1008, 1166 | The candidate requires carried light to last the whole action. The sources say only "needs light", under "the opening's light rules", which are not in the packet. Guide 6 states the duration rule only for reveal and inspect actions. This is stricter than the literal text, and it matters only when a light is nearly spent. Displays, visibility, take and ring-attack use `minimum_rounds: 0`. Reported as assumption 5. | Minor (interpretation) |
| A3 | `title: {text_id: bmu2.name.lower_site}` (l. 7) | The site label "The lower works" doubles as the package title, because the catalog has no package-title label. The label is approved text and its kind is valid. Reported as assumption 2. | Minor |
| A4 | Chart actions are `once: true` and also guarded by `facts … maximum: 0` (for example l. 884–885) | A repeat chart is hidden rather than offered as a no-op. This is consistent with "a repeated intent changes nothing" and "1 minute first time". | None |
| A5 | `quests[quest.bmu2.ledger/notes].required_success: [delivered]` (l. 362, 373) | The schema requires a nonempty terminal list, and `delivered` is the only terminal status. This marks optional requests as "success", which affects relaxed reachability only. The sources do not make the writings mandatory. Format artefact, not a fidelity change. | None |

## B. Requirements v5 cannot express (correctly reported, not silent)

The generation report's list (items 1–19) matches what I found. The material
ones:

- Site hierarchy ("below `site.bm.undercastle`", "within locale 0913"): there
  is no field. Only `sites[site.bmu2.lower].source_key: blackmarsh.town.01` is
  declared (l. 74).
- The three creature adaptations in the oracle `declared_adaptations` (flight
  on a flat arena, no object Force damage, no Wight zombie rising): the schema
  has no per-creature or per-encounter adaptation field. The trap's
  `adaptation` (l. 599–617) covers only the trap. This rests on the engine's
  exact `Specter`/`Wight` blocks (`srd_ref`, l. 531–533, 550).
- Hit Point maximum reduction (persistence, restoration only by a Long Rest,
  death at a maximum of 0), non-pursuit, the binding of the specters and the
  flat arena with no water, cover or elevation: these are engine semantics,
  and they hold only because the candidate authors nothing to the contrary.
- Map disclosure is presentation (guide 6). It is carried by
  `initially_known: false` on all seven locations and the pending `site_map`
  asset (l. 61–68).
- Journal visibility and objective presentation are BM22 bindings. The candidate
  expresses quest status only.

## C. Evaluator and format ambiguities (to be settled by execution, not by this review)

| # | Topic | Candidate path | Note |
| --- | --- | --- | --- |
| C1 | Offer when level one was settled **partial without the chapel**, and the chapel is charted afterwards | `actions[action.bmu2.ask_seal].requires` (l. 682–687), `scenes[scene.bmu2.gate_offer]` | The candidate reads the chapel observation at the time of asking, which is the contract's literal precondition ("`observation.bmu.chapel` charted"; oracle `offer_requires`). Case BM-L2-03 says "with the chapel among its observations" and BM-L2-04 says "partial without the chapel → no offer". If level one lets the party chart the chapel after a partial settlement, the oracle and the contract disagree. The candidate follows the contract. Not a candidate violation. |
| C2 | Castellan "first arrival" expressed as a scene `greeting` | `scenes[scene.bmu2.castellan_guarded].greeting` (l. 1598–1600), `flags[flag.bmu2.thale_challenge_seen]` | The contract names a greeting. The schema says the greeting fires "on entering an eligible speaker scene", while format v3 says "first conversation". Whether entering the room counts as that conversation is engine behaviour (report item 10). BM-L2-25 decides it. |
| C3 | "Wedge unavailable without a spike" (BM-L2-15) | `actions[action.bmu2.wedge_darts_*].requires` (l. 983–989, 1063–1068) | v5 has no condition that a hero carries an item. Without a spike the wedge is refused intrinsically (v2 execution rule 2) rather than hidden. Whether "unavailable" means hidden or refused is for the evaluator to decide. |
| C4 | Label collisions with `@3`'s own gate choices | `action.bmu2.leave_offered`, `action.bmu2.leave_active` (l. 717, 805) | The candidate's label pairs at one location (Leave; take/retake ledger; take/retake notes) are mutually exclusive by quest status. Whether `@3` offers its own "Leave" at the same time cannot be seen from the packet (report item 18). |
| C5 | Item sources in dark rooms use `initially_revealed: true` + `visible_when: carried_light` instead of a once-only reveal action | `item_sources` (l. 416–430) | Guide 6's reveal rule addresses reveal actions. The candidate's form matches "visible from the first lit visit; darkness hides the source listing". Whether validation accepts it is outside this review. |
| C6 | Locked chapel exit before admission | `routes[route.bmu2.chapel_descent].requires` (l. 200) | BM-L2-01 says "no edge". The route exists but is gated by the fact. Whether a gated exit is hidden or shown as locked is engine presentation. |
| C7 | Noise-started cistern fight resolved in the archive | `encounters[encounter.bmu2.cistern].noise_locations: [loc.bmu2.archive]` (l. 520); callback `action.bmu2.cistern_resolved` at the cistern (l. 1308–1321) | Guide 6 requires the callback at the encounter's own location. Applying it after a fight in the archive is engine behaviour (report item 11). |
| C8 | Accept defeat in level-two fights | No `accept_defeat` in the candidate | Correct under format v5 ("level two relies on the undercastle's campaign-scope concession"; at most one `scope: campaign` per campaign). Whether that scope covers a package joined after `@3` is engine behaviour (contract: "BM20 must confirm"). |

## D. Engine and presentation guarantees (not candidate obligations)

Atomic commit and unchanged state on rejection; the checkpoint before a forcing
commit; checkpoint restore, including earlier drains; the shared XP split and
normal advancement to level 4; the arithmetic of the Poisoned Darts firing (the
dart count and each dart's damage are rolled once per firing, no damage on a
success, the persistent firing count); the eligibility of the light-bearer; the
Dax-quality +1; the capacity of the selected hero; the generic
`collect_container` intent; whether the speaker profile copy is identical
(composition); the @2 → @3 → join migration (BM-L2-33); and combat-replay
engine versions. Art (the castellan's portrait and billboards, room
backgrounds) is BM22/BM23. The asset brief is not an input, so the missing art
requests are not a source finding.

## Inventory mapping (oracle `inventory`)

| Oracle member | Candidate path | Result |
| --- | --- | --- |
| campaign / package / extends | `campaign: blackmarsh`, `id: blackmarsh_undercastle_l2`, `package_version: 1`, `extends[0]` = `blackmarsh_undercastle` v3 (l. 4–6, 43–45) | Match |
| `site.bmu2.lower` | `sites[0]` (l. 70) | Match |
| 7 locations | `locations[0..6]` (l. 77–188); all `map_layer: interior`, `initially_known: false` | Match |
| extended `loc.bmu.gate`, `loc.bmu.chapel` | `extends[0].locations` (l. 48–49). The gate's site `site.bm.castle` is a dependency site of `@3` (surface `dependency_sites`), as v5 allows. Labels match the surface. | Match |
| imported reads `quest.bmu.chart`, `observation.bmu.chapel` | `extends[0].quests` states `[full, partial]` (l. 53); `extends[0].facts` (l. 54) | Match |
| actors (Ilvaren + 25 own) | `extends[0].actors[actor.bmu.ilvaren]` at the gate (l. 51); `actors` (l. 262–339), assignment per the contract (hall skeletons 1–6 and zombies 1–4; cistern ghouls 1–3 and zombies 5–6; ring specters 1–3; castellan ghouls 4–5 and zombies 7–10; Thale with a name label) | Match |
| 3 quests | `quests` (l. 341–373); chart states and terminals as in the contract; ledger/notes `unavailable/active/delivered`; giver is the imported warden (v5) | Match |
| `fact.bmu2.admitted` | `campaign_facts[0]` (l. 56) | Match |
| 7 observations | `facts` (l. 375–395), text kind `message` | Match |
| 4 encounters | `encounters` (l. 474–562) | Match |
| `trap.bmu2.darts` | `traps[0]` (l. 564) | Match |
| `container.bmu2.coffer`, `container.bmu2.chest` | `containers` (l. 619–663) | Match |
| `item.bmu2.ledger`, `item.bmu2.notes` | `items` (l. 402–415), `quest_bundle`, 2 lb / 1 lb, sale 0; no `documents` (unreadable) | Match |
| 7 reward events | `rewards` (l. 432–472); the chart, ledger and notes events are owned by their quests (the ledger and notes events with `consumes_source`); the encounter events have no quest | Match |

## Edges (oracle `edges`)

All seven routes are bidirectional by schema default and take `duration_rounds: 10`
(one minute). No other movement edges exist, and there is no route to the
rubble-filled stair.

| Pair | Candidate | Gate in candidate | Result |
| --- | --- | --- | --- |
| chapel ↔ descent | `route.bmu2.chapel_descent`, `kind: passage` (l. 190–200); labels `bmu2.name.descent` / the owner's `bmu.name.chapel` | `campaign_fact fact.bmu2.admitted true` | Match |
| descent ↔ hall | `route.bmu2.descent_hall` (l. 201–210) | `always` | Match |
| hall ↔ archive | `route.bmu2.hall_archive` (l. 211–220); `traps[0].trigger.route` names it (l. 572) | `encounter.bmu2.hall combat` | Match |
| hall ↔ ring | `route.bmu2.hall_ring` (l. 221–230) | hall `combat` | Match |
| hall ↔ cistern | `route.bmu2.hall_cistern` (l. 231–240) | hall `combat` | Match |
| cistern ↔ castellan | `route.bmu2.cistern_castellan` (l. 241–250) | cistern `combat` | Match |
| castellan ↔ workroom | `route.bmu2.castellan_workroom` (l. 251–260) | castellan `combat` | Match |

"Resolved" is expressed as `state: combat`. This is exact because no encounter
has a peaceful or departed resolution. A noise-started cistern fight also
resolves by combat.

## Fixed values (oracle `fixed_values`)

| Value | Candidate evidence | Result |
| --- | --- | --- |
| gp; no entry grant | No currency grant anywhere; every reward is in `gp` | Match |
| `offer_requires` | `ask_seal.requires`: `quest.bmu.chart` ∈ {full, partial}, `observation.bmu.chapel` 1..1, `quest.bmu2.chart` unavailable (l. 682–687) | Match (see C1) |
| `warning_below_level: 3` | `accept_commission` message `when: party_level_below 3` → `bmu2.ilvaren.warning_novice`, before `bmu2.ilvaren.accepted` (l. 712–716). The schema defines the predicate as "any living hero", so a dead novice is excluded as in BM-L2-06. There is no admission guard on level. | Match |
| chart full 120 / 2,700 / 7 | `rewards[reward.bmu2.chart].variants[full]` (l. 437); `report_full` facts 7..7 (l. 740) | Match |
| chart partial 40 / 800 / 1–6 | variant `partial` (l. 438); `report_partial` facts 1..6, confirmation `bmu2.warning.partial` (l. 762–767) | Match |
| abandoned 0 / 0 / 0 | `abandon`: facts 0..0, confirmation, no claim (l. 787–804) | Match |
| ledger 40 / 600 / 2 lb, starts on first pickup | `reward.bmu2.ledger` (l. 439–445); `take_ledger` takes the source and moves `unavailable → active` atomically (l. 1114–1117) | Match |
| notes 40 / 600 / 1 lb, pickup needs ring resolved | `reward.bmu2.notes`; `take_notes` requires `encounter.bmu2.ring combat` (l. 1253) | Match |
| encounter XP 500 / 700 / 600 / 1,300 | `reward.bmu2.hall/cistern/ring/castellan` variants `defeated`, 0 gp (l. 453–472) | Match |
| 15×15, attacking, S, not automatic | Every encounter: `width/height 15`, `deployment: attacking`, `approach: S`, `trigger: explicit_confirmed_action`; no encounter starts on arrival | Match |
| positions and creatures | Every coordinate and `srd_ref` matches the oracle exactly, all facing S, outside the player zone x6–8 / y12–14 | Match |
| exact stat blocks | Every combatant is `kind: srd` | Match |
| ring attack needs light; ring chart needs no resolution | `attack_ring` requires `carried_light` (l. 1210); `chart_ring` has no encounter condition (l. 1185–1189) | Match |
| no peaceful resolutions | Only the `combat_resolved` callbacks resolve encounters (`method: combat`) | Match |
| recoverable gear | Skeleton `[shortbow, shortsword]`; Wight `[studded_leather]`; Zombie/Ghoul/Specter `[]` | Match |
| darts | `srd_trap: Poisoned Darts`; Dexterity DC 13; `damage` 1d6 poison with `count` 1d3; `on_success: no_damage`; `condition: null`; `reset: rearm_until`, `max_triggers: 3`, `exhausted_message: bmu2.darts.empty`; `targets: all_living_heroes`; `access: route_ends`; tiers `darts_holes`/`darts_plate` at 15; `wedge_plate` = `consume_item iron_spikes ×1` on the plate tier; `plug_holes` = `no_item` on the holes tier; warning on the plate tier; nonempty `adaptation` (l. 564–617). Search 10 rounds, repeatable at both ends; wedge 10 rounds; plug 100 rounds | Match |
| coffer | archive; Lock thieves_tools, Dexterity (Sleight of Hand), DC 15; `trap: null`; pick 10 rounds, repeatable; force 100 rounds `no_roll` with noise → `encounter.bmu2.cistern`, warning `bmu2.warning.force_coffer`, no static confirmation; `noise_locations: [loc.bmu2.archive]`; contents 90 gp + one `potion_of_healing`, `take_action` | Match |
| chest | workroom; same lock; `trap: null`; force 100 rounds, `noise: null`; contents 160 gp + two potions | Match |
| rest | hall: `short_rest: true`, `long_rest_gp: null`, `requires: encounter.bmu2.hall combat` (l. 103–107); every other level-two room `rest: null` | Match |
| light | descent `dim`, the other six `dark` | Match |
| chart 1 minute the first time | All seven chart actions take 10 rounds, `once` | Match |
| accept defeat | Relies on `@3`'s campaign scope (see C8) | Format-correct |
| full route 7,000 | 500 + 700 + 600 + 1,300 + 2,700 + 600 + 600, from the declared events; `reward_review` agrees | Match |

## Forbidden inferences

No inference is present. The candidate's only free-text fields are
`reward_review`, the trap `adaptation` and the two container `force.adaptation`
strings. They restate contract values and add no claim about Atacyl, the helmet,
the rubble, readability, bargaining or other creatures. Specific checks:

- Atacyl, the helmet, a bargain: no prose exists outside the catalog. No action
  bargains with the castellan or lets the party pass. His scene offers only
  attack and withdraw (l. 1601).
- Exploring past the rubble: no route or obstacle.
- Readable writings: no `documents`. The items are `quest_bundle`.
- Other creatures: only Skeleton, Zombie, Ghoul, Specter and Wight.
- No offer after an abandoned level-one commission or without the chapel: see
  the `ask_seal` guard.
- Requests named before pickup: both quests start `unavailable` and move only
  on take.
- Specters leaving, pursuing or being required: no pursuit is authored, and
  `chart_ring` needs no fight.
- A Short Rest restoring the Hit Point maximum: no candidate field exists
  (engine).
- Half damage on a save, or a fourth firing: `no_damage` and `max_triggers: 3`.
- Dark-room reveals: the archive, ring and workroom displays, sources, scenes,
  dart, container, take and chart actions are all light-gated. Note A1 for the
  dark Withdraw choice.
- Upcasting or a Long Rest below ground: `long_rest_gp: null`; nothing else
  allows rest.
- Catalog context executing a branch: no.
- Frozen inputs changing: the chapel override is the sanctioned
  `imported_descriptions` entry and reads only the package's own fact
  (l. 665–672).
- A level cap: none; `entry_level: 3` is advisory.

## Cases BM-L2-01 to BM-L2-33

| Case | Candidate paths | Assessment |
| --- | --- | --- |
| 01 | `ask_seal`/`scene.bmu2.gate_offer` guard; `imported_descriptions` reads the admitted fact; the chapel route requires the fact | Covered (C6) |
| 02 | `action.bmu2.ask_seal` (l. 675–696): `unavailable → offered`, `bmu2.ilvaren.offer`, 0 rounds, no claim | Covered |
| 03 | The same guard accepts `partial` | Covered (C1) |
| 04 | The guard excludes `abandoned`, and the case without the chapel | Covered (C1) |
| 05 | `accept_commission`: `offered → active` + `set_campaign_fact`; warning only when below level 3; 0 rounds; the requests stay `unavailable`; the chapel override and the edge depend on the fact | Covered |
| 06 | `party_level_below 3` message ordered before `accepted`; no refusal path | Covered |
| 07 | `leave_offered`: `dismiss`, empty result; `offered` persists | Covered |
| 08 | `chart_descent` has no light condition, 10 rounds, `once`; descent `rest: null`, `dim` | Covered |
| 09 | Hall description fallback `guarded` regardless of light; `scene.bmu2.hall_guarded` = attack (confirmation `bmu2.warning.attack_hall`) and withdraw; other exits gated | Covered |
| 10 | `hall_resolved` callback; `reward.bmu2.hall` 500; skeleton gear; conditional Short Rest; `cleared` variant | Covered |
| 11 | Route trigger; warning only on the plate tier; `trigger_message: bmu2.darts.fire`; `rearm_until` | Covered (engine arithmetic) |
| 12 | `max_triggers: 3`, `exhausted_message: bmu2.darts.empty` | Covered (engine) |
| 13 | `search_darts_hall`: 10 rounds, light, no `once`; messages keyed on the plate tier (`search.nothing` / `search.found`); warning tier | Covered |
| 14 | `search_darts_archive`, `wedge_darts_archive` at the archive, same rules; `bmu2.darts.wedged` on `trap_status disarmed`; the hall-side wedge and plug require `trap_armed true`, so they are hidden afterwards | Covered |
| 15 | `plug_darts_*`: holes tier, 100 rounds, `no_item`; `bmu2.darts.plugged`; search has no armed gate | Covered (C3 for wedge) |
| 16 | Archive fallback `dark`; the source, the `archive_ledger` scene and every archive action are light-gated | Covered |
| 17 | `scene.bmu2.archive_ledger` paragraph; `take_ledger` at 0 rounds starts the request; `deliver_ledger` consumes the source, transitions to `delivered`, claims the reward, then `bmu2.ilvaren.ledger`; `scene.bmu2.gate_deliveries` is independent of the chart | Covered |
| 18 | `force_coffer` (no static confirmation; the engine previews the noise), 100 rounds, `bmu2.coffer.forced`; noise starts the cistern encounter in the archive; the cistern `cleared` variant afterwards | Covered (C7) |
| 19 | `pick_coffer`: 10 rounds, repeatable, DC 15 lock; `take_action` with generic collect; `scene.bmu2.archive_coffer_contents` | Covered |
| 20 | Ring fallback `dark`; attack, chart and take light-gated | Covered (A1) |
| 21 | `chart_ring` without fighting; `scene.bmu2.ring_notes` shows `notes.found` with light while available; `take_notes` needs the ring resolved; `attack_ring` has no chart-status gate, so it stays offered after settlement | Covered |
| 22 | `attack_ring` confirmation `bmu2.warning.attack_ring`; three Specters; `reward.bmu2.ring` 600; `ring.cleared` variant; take and deliver notes | Covered |
| 23 | No candidate field | Engine (D) |
| 24 | Cistern fallback `guarded`; 3 Ghouls + 2 Zombies; 700; castellan edge gated on cistern `combat`; no gear | Covered |
| 25 | `scene.bmu2.castellan_guarded` greeting with a dedicated flag; attack and withdraw; workroom edge gated | Covered (C2) |
| 26 | Wight + 2 Ghouls + 4 Zombies; 1,300; `studded_leather` only; `castellan.cleared` | Covered (stat block in the engine) |
| 27 | `workroom.lit`; `force_chest` without confirmation, `noise: null`; `pick_chest`; contents 160 + 2; no rubble route | Covered |
| 28 | `report_full`: `full`, claim `full`; messages `ilvaren.full` → `ilvaren.rubble` (workroom observation) → `ending.full` | Covered |
| 29 | `report_partial` (confirmed): 40 / 800; terminal; rubble only when the workroom was charted; the fact persists | Covered |
| 30 | `abandon` (confirmed): no claim; the fact and the route remain; the request quests are not touched | Covered |
| 31 | Sum of the declared events and container contents: 7,000 XP; 120 + 40 + 40 + 90 + 160 = 450 gp; three potions | Covered (splitting by the engine) |
| 32 | No own concession; relies on `@3`'s campaign scope | Format-correct (C8) |
| 33 | `extends` pins `blackmarsh_undercastle` v3 | Engine/migration (D) |

## Generation report accuracy

The report's declarations match the candidate: the counts (25 actors, 43
actions, 19 scenes), the trap fields, the conditional rest, the greeting, the
take/retake pattern, settlement ordering and the assumptions. Its
"cannot express" list is complete for the material gaps I found. Assumption 5
(minimum light rounds) and assumption 11 (Withdraw also in the binding room)
are the sources of findings A2 and A1. Both are disclosed, not hidden.

## Limitations

- Static review only. I did not validate, compose or execute, so I make no
  claim about acceptance by the CLI, composition with the registered `@3`, or
  route, fight and probe outcomes.
- I could not see the `@3` package or its catalog. Speaker-profile identity,
  label collisions at the gate, `@3`'s accept-defeat behaviour and the chapel's
  own exits are therefore unverified.
- The level-one contracts, the opening's light rules and the asset brief are
  not inputs. Findings that depend on them (A2, C1) stay ambiguities.
- I did not read the schema line by line. I read every definition the
  candidate uses, through the read-only dump.
- The same model family as the generator, in a fresh context. This is not an
  independent-model review.

Rules: `rules/SRD_CC_v5.2.pdf` (Monsters: Skeleton, Zombie, Ghoul, Specter,
Wight; Gameplay Toolbox → Traps → Poisoned Darts; Equipment → Lock). I did not
consult the PDF. SRD-derived values were compared only with the frozen
contracts.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
