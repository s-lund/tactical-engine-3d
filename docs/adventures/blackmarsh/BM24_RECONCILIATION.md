# BM24 — delivery reconciliation and progression scheduling

Status: complete, 2 October 2026. The user confirmed all four recommendations:
botanical dwellings 0814 next, the existing quartet's level-five support first,
a full district route earning level five, and connected optional campaign arcs.
Planning only. Author and reviewer: Codex primary agent, with a
separate same-agent source/code/editorial review; no independent reviewer is claimed.

Baseline: `b778f1a34c0ca0c9ad9e8fbf5fca601e60549278`, clean working tree before
BM24. Read the campaign/root plans, BM16–BM23 delivery/evaluation records, current
consumers, BM22/BM23 learnings, source ledger and relevant original-source extracts.
Rules were read from a fresh extraction of the pinned `rules/SRD_CC_v5.2.pdf`.

## Delivery and hosted evidence

The records below were checked with `gh run list` for their exact commits.
Failed publication runs remain visible; an import gate and a CI run are separate
claims. Previously frozen imports, evaluations and delivery records stay intact.

| Milestone | Commit | Hosted Verify | Reconciliation |
| --- | --- | --- | --- |
| BM17 package upgrade | `6c15362` | [passed](https://github.com/s-lund/tactical-engine/actions/runs/36522842750) | Existing saves can upgrade the statue package at a quiet checkpoint; older pins remain readable. |
| BM18 exploration healing | `14eb00f` → `dd65ea8` | [failed](https://github.com/s-lund/tactical-engine/actions/runs/36668236918) → [passed](https://github.com/s-lund/tactical-engine/actions/runs/36671104366) | Follow-up fixes the F2 reward-browser Skip race. Subsequent Prone normalization reached master in `4eebfe6`, [passed](https://github.com/s-lund/tactical-engine/actions/runs/36739813622). |
| BM19 reviewed contract | `34f9b61` | [passed](https://github.com/s-lund/tactical-engine/actions/runs/36745253549) | Authoring/freeze evidence, separate from gameplay. |
| BM19a environment art | `6df8d79` | [passed](https://github.com/s-lund/tactical-engine/actions/runs/36767782119) | Its recorded Wight prerequisite was subsequently completed by BM22. |
| BM20 backend consumers | `24ee226` | [passed](https://github.com/s-lund/tactical-engine/actions/runs/36824383220) | Candidate v5, exact Specter/Wight, persisted maximum reduction and other required consumers. |
| BM21 original trial | `a46dae4` | [passed](https://github.com/s-lund/tactical-engine/actions/runs/36904226048) | The retained authoring trial still failed; green CI did not accept it. |
| BM21 revision 2 / evaluator erratum | `003fc2c` → `bbf8036` → `545ec8a` | [failed](https://github.com/s-lund/tactical-engine/actions/runs/36914908911) → [passed](https://github.com/s-lund/tactical-engine/actions/runs/36917222341) → [passed](https://github.com/s-lund/tactical-engine/actions/runs/36917840572) | First publication failed the legacy lighting browser case. The accepted raw candidate passes 45 route checks under the recorded evaluator erratum, six fight checks and 20 isolated probes; the lighting follow-up is separate. |
| BM22 presentation | `d8c9f22` → `779828c` | [failed](https://github.com/s-lund/tactical-engine/actions/runs/36962470700) → [passed](https://github.com/s-lund/tactical-engine/actions/runs/36963850544) | Eight setup errors on a fresh checkout came from an absent scratch parent. The generator now creates it and has a fresh-root regression. |
| BM23 player integration | `b778f1a` | [passed](https://github.com/s-lund/tactical-engine/actions/runs/36973304155) | Registered unchanged accepted import; earned quartet through level four, real spending/rests, restart, named load and separate loss/recovery. |

BM23's [record](BM23_PLAYER_JOURNEYS.md), [compact evidence](evidence/bm23-journey.json)
and retained local log agree on 1,827 backend tests passed, three skipped,
894 image decodes and eight browser cases. These checks were run by BM23 and were
reviewed here; BM24 does not claim a new root verification or player journey.

Code checks: [campaign_packages.py](../../../engine-backend/campaign_packages.py)
registers the opening, undercastle@3 and the accepted lower works in dependency
order. It retains the retired undercastle for upgrades/manual reads and selects
BM22 presentation only for the exact composed pins.
[district_progression.py](../../../engine-backend/adventure/district_progression.py)
uses each character record's XP, commits sequential choices and synchronizes build
fields without reconstructing inventory or spent resources.

## Accepted continuation and retained risk

BM23 continued genuine BM08 earned data after the BM15 temporary database was
lost; the user selected that replay. It earned level three and then level four
through ordinary controls. Do not relabel it a recovered BM15 playthrough or seed
the next acceptance journey with a manufactured level-five party.

The retained `tmp/bm23-accepted-data` owns the primary expedition
`fb77b4e6-be75-4ca7-8a5b-96bfec7a8d61`. Its immutable **BM23 earned level 4**
checkpoint is revision 1044, clock 106,666, four confirmed advancements,
2,775 XP each, 499 gp and full HP/resources. The later primary autosave is revision
1053, clock 106,747, after a real torch/travel refusal check. Both are valid
continuation points with distinct fuel/time. Keep a verified copy before another
QA run and preserve the immutable source when loading a branch. The directories
are local gitignored evidence, not shipped compatibility fixtures.

**Life Drain remains X2 work.** Ada and Ember needed retreat, potions and real town
rests on the successful route; a passive Specter branch killed all four. The
paper encounter label did not predict that consequence. Preserve exact rules and
the frozen encounters; BM24 authorizes no retuning. Future contracts must separately
review maximum-HP loss, death, escape, recovery access and resource pressure.
One successful route and a Low/Moderate/High XP budget cannot certify low risk.

Exploration healing is still level-one-only. Combat potion access is personal;
exploration can administer stock from any party stash. Sneak Attack retains the
user-locked facing/flank adaptation in [srd/sneak.py](../../../engine-backend/srd/sneak.py).
Automatic live-combat saving, general replay migration, arbitrary builds, complete
class/spell lists and free regional exploration remain outside delivered scope.

## Source choices for the next district

The [source review](SOURCE_REVIEW.md) and [coverage ledger](SOURCE_COVERAGE.md)
inventory 75 locales, 20 rumors and 11 town establishments. That is a source
inventory, not 75 authored quests or a complete level/ending plan. The source
prescribes neither a final campaign level nor one mandatory storyline.

| Candidate / source anchor | Fit after BM23 | Missing work / disposition |
| --- | --- | --- |
| Botanical dwellings, `blackmarsh.hex.0814`, [RTF L214–215](intake/extracted/Blackmarsh_Ver_11.rtf.txt#L214) | **Selected level 4→5 expedition:** abandoned research residences, damaged connecting paths and strange plants provide a new local subject. | Authored interiors, exact creature choices, measured causeway routes, travel/time/rest contract and missing art. A town commission or ties to prior research would be labelled additions; the source supplies no such quest. |
| Darkheart's conclave, `blackmarsh.hex.0918`, [RTF L274–275](intake/extracted/Blackmarsh_Ver_11.rtf.txt#L274) | Strong continuation of the undead/history thread. | Exact Wraith/commander conversion, lethal-drain review and travel/interiors. The legacy Fighter-12 notation is not an SRD stat block. Recommended later, after accepted level-five tools; do not reduce the threat to fit current support. |
| Further undercastle, [RTF L230–237](intake/extracted/Blackmarsh_Ver_11.rtf.txt#L230) | Reuses town, package ownership and current travel. | Another wholly authored interior. Feasible, but gives less regional variety and still requires C5 for further progression. |
| Blackoak/Rangers `0407`, signal island `0912`, coven `1214` | Useful later faction, coastal and historical branches. | Wider travel, witnesses/knowledge, faction/time decisions and additional authoring. Preserve these in coverage; none is declared playable. |

Rumor 13 stays false. Atacyl's earlier vampire episode and destruction are source
history; no new chapter may establish his survival. Maps preserve regional/town/
tactical scales. Painted bogs do not grant swimming, falling or free flight.

## C5 audit: the first higher-level increment

Read SRD 5.2 **Character Creation → Character Advancement; Classes → Fighter,
Rogue, Cleric/Life Domain, Sorcerer/Draconic Sorcery; Spells → Cantrip Upgrade,
Fear, Fly, Mass Healing Word, Revivify and Fireball**, `rules/SRD_CC_v5.2.pdf`.
Ability contracts and each actual resolver must reread their named entries when
implementation starts under the ability-creation skill.

Level five requires **6,500 XP each**, with Proficiency Bonus +3. The BM23 quartet
has 2,775 each: **3,725 more per hero / 14,900 party XP** reaches the threshold.
This is more than twice the lower-works route's 7,000 party XP. The next contract
must deliberately budget combat and noncombat rewards, alternative/partial routes,
rest pressure and money use; do not compensate with duplicated/repeatable payouts.

| Requirement | Current consumer / verified boundary | Planned C5 slice |
| --- | --- | --- |
| XP and earned advancement | [progression.py](../../../engine-backend/adventure/progression.py) stops its XP table at four; [advancement.py](../../../engine-backend/adventure/advancement.py) explicitly caps previews; legacy `world.py` also caps advancement. | Sequential L4→L5 support for Champion Fighter, Draconic Sorcerer, Life Cleric and Thief Rogue, +3 proficiency, HP/Hit Dice and idempotent build changes. Unsupported builds need truthful reasons; retain their XP and L1–L4 behavior. Other classes' higher levels stay later work. |
| Third-level slot access | [models.py](../../../engine-backend/models.py) has slot resources 1/2 and `CastAction.slot_level: Literal[1, 2]`; [spell_access.py](../../../engine-backend/srd/spell_access.py) restricts selection to levels 1–4 and spell levels 1/2. Frontend cast intent also restricts 1/2. | Pydantic/strict-TypeScript slot-three projection and intents, durable resources, spell pools/preparation, effective slot level and explicit casting consumers. Preserve existing spell picks. |
| Spend/recovery/save continuity | [resources.py](../../../engine-backend/adventure/resources.py) advances/restores slots through loops over `(1, 2)`; district snapshots enforce complete durable fields. | Slot-three spend/capacity and Sorcery Point recovery through advancement, combat handoff, rests, autosaves/manual branches and true restart. Add explicit migrations/default semantics where needed; never refill old spending. |
| Champion Fighter 5 | No Extra Attack or Tactical Shift consumers found. | Two attacks per Attack action; correct Action Surge/mastery/optional-decision accounting. Second Wind opens its half-Speed movement without Opportunity Attacks. Backend owns continuation and playback. |
| Thief Rogue 5 | `srd/sneak.py` already computes `(level + 1) // 2`; level five therefore gives 3d6 once advancement is supported. Cunning Strike/Uncanny Dodge consumers are absent. | Reuse that scaling. Cunning Strike Poison/Trip/Withdraw with the pre-roll die cost, saves, personal Poisoner's Kit and timing; optional visible-hit Uncanny Dodge uses the Reaction. Keep the accepted Sneak Attack trigger. |
| Life Cleric 5 | Current preparation/subclass grant tables stop at four. Turn Undead/Preserve Life and Disciple of Life already exist. | Sear Undead without ending the turn effect; 4/3/2 slots, nine ordinary prepared spells plus always-prepared Mass Healing Word and Revivify. Resource/target/component/death-time consumers are required, not grants alone. |
| Draconic Sorcerer 5 | Current preparation and Font actions stop at spell tier two; Draconic HP synchronization already handles attained levels. | Sorcerous Restoration, five Sorcery Points, 4/3/2 slots, nine ordinary prepared spells and always-prepared Fear/Fly; tier-three Font conversion/creation. Reuse idempotent Draconic HP and existing Metamagic consumers. |
| Cantrips and selected level-three spells | Catalog availability does not establish level-five scaling or new spell access. | Audit each selectable/owned cantrip's specific level-five upgrade, and pin the next district's useful third-level spell list. Include selection, actual use, interruption, resource spend and persistence. |
| Candidate admission/freezes | Candidate v5 inherits `entry_level <= 4` from v2. Frozen earlier contracts must remain reproducible. | Version the required admission/schema/validator and recorded release surface. Do not edit historical limits/hashes to make a new package validate. |

Life's Revivify consumes a diamond worth at least 300 gp and requires a death within
one minute. Its contract needs an actual personal material item and persisted death
time, plus the maximum-HP-zero interaction; it cannot promise to undo any Life
Drain death. Fly needs explicit movement, concentration/expiry and landing
semantics; rendering an airborne figure or granting the spell is insufficient.
These requirements belong in the C5 contracts before a dependent route is authored.

## Accepted decisions

`tactical_skills` is absent from this session's tool catalog. Four questions were
therefore asked directly through the conversation on 2 October 2026. After the
recommendations were restated in chat, the user answered **“all 4: yes”**.
This is an explicit answer, separate from the choice UI's initial suggestions.

| Decision | Accepted choice | Consequence |
| --- | --- | --- |
| Next district | Botanical dwellings, hex 0814 | BM25 authors the source-compatible residences, damaged dry paths and plant-research expedition. Darkheart and further undercastle remain later options. |
| First higher-level roster | Champion Fighter, Draconic Sorcerer, Life Cleric, Thief Rogue | BM26–BM28 deliver and accept level five for this quartet. All-ten-class level-five acceptance is deferred, with XP/saves and current supported choices preserved. |
| Level pacing | The next full route earns level five | Budget at least 14,900 new party XP for the continuing BM23 quartet. Settlement thresholds for partial/alternative routes are explicit BM25 outputs. Do not guarantee the same ending level to a fresh or differently earned party. |
| Campaign structure | Connected optional arcs with planned level ranges | Use the outline below; develop persistent local outcomes and optional connections. No mandatory single plot, fixed global ending or final level ceiling is imposed. |

The next milestone is **BM25: botanical district and level-five contracts**.
The user's later parallel-work request splits its first work into BM25a mechanics,
BM25b district design and BM25q acceptance preparation, ready together; the
[parallel delivery plan](PARALLEL_PLAN.md) owns the revised execution dependencies.
Specific reviewed contracts release mechanics/art preparation; generation waits
for the complete frozen packet and genuine validator/resolvers. Exact creature
conversions, routes, rests, rewards, spell choices, interactions and unresolved
engine adaptations remain BM25 outputs, not blockers to BM24.

## Campaign arc and level outline

The next 4→5 route is selected. Later ranges below are **provisional authoring
targets**, not levels stated by Blackmarsh or accepted balance claims. Conversion
and route review may move a confrontation to a higher band; stronger threats
must retain their intended danger. Social contact, investigation and withdrawal
may be available before direct combat. The remaining 75-locale ledger stays
authoritative for source coverage; this outline does not replace its deferred work.

| Arc / player levels | Source locations and conflicts | Planned progression / prerequisites |
| --- | --- | --- |
| Port, lighthouse and undercastle / **1→4, delivered** | Castle Blackmarsh 0913, Lanis lighthouse 0712, two authored undercastle levels | Existing survey/recommendation/commission chain, portable resources, local outcomes and earned quartet. No further XP is earned by replaying completed rewards. |
| Botanical expedition / **4→5, selected next** | Research dwellings 0814: deserted residences, damaged dry paths, unfinished experiments and strange plant life | Full-route level five for BM23's quartet; source-compatible alternate outcomes and partial reporting. C5 first increment, authored measured travel/terrain, exact new creatures and reviewed art. |
| Rangers and disputed borders / **5–7** | Blackoak/Rangers 0407, Inuacus Keep 1113, Jorvik 1316; signal island 0912 where coastal contact fits | Optional commissions and local reputation/knowledge consequences. Authored travel, witnesses, faction identities and away-time decisions precede clocks. Causari's politics and Jorvik's propaganda remain distinct interests. |
| Atacyl's legacy / **5–8** | Darkheart's conclave 0918, surviving coven 1214 and later undercastle work rooted in 0913 | Investigation, withdrawal and separately reviewed confrontation routes. Exact commander/Wraith conversion, drain/death/escape and recovery review; higher-level support before dependent encounters. Source history and false rumor 13 never become proof that Atacyl survived. |
| Raven pressure and resistance / **6–10** | Raven hydra scheme 1905/1701, headquarters 1807, tribute relationships 1911/2207/2109 | Begin with a bounded local intervention; later captivity, tribute and faction outcomes may connect districts. Define timing and opposing groups; do not put whole populations into one tactical fight. Resolve Kinkaris's source contradiction before using that NPC. |
| Vasan succession and coastal conflict / **6–10** | Ragnar/Taldane 2505, Yngvar/Gamla 2509, Kalfvald/Hamdir/Daretop 2704; Egil's fleet 1406 and supply guards 2015 | Negotiation and limited expeditions can precede larger conflict. Persistent identities, succession/death consequences, authored water travel and explicit raid/away-time rules. No invented mandatory succession winner or general ship combat. |
| Smoking Bay exploration and viz / **8–12** | Maelstrom 0909, sunken fleet 1112, Azure King's grottos 2416 and other ledger sites | Underwater access, measured traversal, exact major creatures, viz/item powers and regional rewards before implementation. Exploration/negotiation and full confrontation receive separate admission/risk reviews. |
| Dragon alliances and the Mountain / **10+, later bands unresolved** | Scytheback's family/alliance 2105/1807, ruined settlement 1902 and Mountain/Wizard 1309 | Early information, diplomacy or perimeter expeditions do not imply safe combat with ancient threats. Exact conversions determine later confrontation bands and required progression/flight. No final campaign level or promised dragon-battle ending. |

Source keys and facts come from [SOURCE_COVERAGE.md](SOURCE_COVERAGE.md), with
the [source review](SOURCE_REVIEW.md) resolving authority and aliases. Arc grouping,
level bands, commissions, local ending designs and any connecting evidence are
original adaptation plans. A later contract must review them before they become
player-facing text, authored clues, gates or executable state.

Arcs may overlap. Filing a report can expose an optional contact or commission
only when a reviewed contract declares that effect; it must not silently activate
every regional conflict. Keep heard rumors, true facts, visited places and resolved
quests separate. Completed, partial, refused and abandoned outcomes persist; any
deadlines or off-screen changes need explicit triggers and away-time behavior.
Each arc gets its own resolution and aftermath. The player can leave unresolved
arcs in the setting rather than completing a compulsory global finale.

C5 scheduling: first level five (BM26–BM28); then source-required increments
through the 6–8 and 9–12 bands before their dependent districts, with later levels
decided from exact converted threats. This does not authorize blanket support up
to 20 or claim complete classes. Other-class higher-level slices require their own
contracts and earned journeys; the quartet is the first proving roster.

## Next task sequence

A = strong reasoning/writing/review; B = bounded wiring/evidence; C = image tool.
These roles do not launch agents. Every task retains a separately recorded review,
including disclosure when one agent fills both author and reviewer roles.
The [parallel schedule](PARALLEL_PLAN.md) supersedes the original linear sequence
after the user's scheduling request. The milestone summaries below retain scope;
its G0–G5 start/completion gates, suffix packages and file ownership are canonical.

| ID / status | Deliverable / role | Depends on | Acceptance / reviewer |
| --- | --- | --- | --- |
| BM25 / next: a/b/q together | Mechanics/interfaces (a), botanical source/adaptation design (b), acceptance preparation (q), district/asset contracts (c), reviewed manuscript/catalog and frozen input/oracle (d). A. | BM24 complete; release contracts in reviewed slices | Source facts/additions separated; 14,900-party-XP minimum for the BM23 full route and alternate rewards reviewed; required C/E/W/K slices named. Consumers start from their specific reviewed contracts; generation needs complete G2. A writing plus separate A review. |
| BM26 / pending: a/b split | C5 shared advancement/resource/persistence foundation (a) and real next-version candidate validation/admission (b). A. | a: G0; b: G0/G1 plus genuine creature references for G2 | XP boundary/stale/duplicate checks; +3 proficiency and slots; spent resources/picks/gear/drains retained; real old-save/manual migrations; strict validation/freeze. Root Verify. A review. |
| BM27 / pending: independent packages | C5 class-feature and cantrip consumers. A, ability-creation workflow. | Specific G0 interface; real foundation/hooks for final integration | Actual Attack/Reaction/optional choices, movement/cost/timing/scaling and interruption cases; ordinary UI plus inspected visuals. A review. |
| BM28 / pending: independent packages | C5 required subclass and selected third-level spell consumers, including components, resurrection timing and bounded movement needed by Fly. A + C where visuals are required. | Specific G0 spell contract and only its named primitives | Selection/preparation, real spend/targets, concentration/expiry/recovery and save/restart; existing Metamagic and Disciple of Life at effective slot levels; truthful unsupported reasons. Root Verify and inspected normal use. A review. |
| BM29 / pending: a/b split | Exact creature admission (a), botanical deterministic world/travel/rest consumers (b); version contracts without altering predecessors. A. | G1 and each operation's shared API; no whole-C5 wait | Essential gates/alternatives, measured routes/hazards from both sides, one-time effects/rewards, ownership/restart and seeded combat/escape review. A review. |
| BM30 / pending: a/b split | Frozen candidate generation/source review (a), actual runtime acceptance (b). B authoring, A evaluation. | a: G2 frozen packet/actual validator/resolvers; b: G3 integrated consumers | Retained raw output, semantic/negative/source checks, then real route/fight checks; explicit evidence scope. A. |
| BM31 / pending: a/b split | Source assets/proposed bindings (a), real UI/binding integration and inspected presentation (b). A + C. | a: individual reviewed briefs; b: real development consumers, G3 for full completion | Inspect existing indexes before commissions; full asset workflow, hidden/visited/light-filtered disclosure; PC sizes/four yaws; sole visualizer owner. A review. |
| BM32 / pending: a/b split | Rolling hooks/registry/migrations/QA preparation (a); earned next-level journey and actual new-tool use (b). A. | a: each released interface/module; b: G4 complete accepted package | Full/alternative/partial/refusal/withdrawal/loss routes; actual spending/loot/rest; true restart/cross-district manual load; PC/legacy checks; final local root Verify. Hosted Verify after authorized push. A review. |
| BM33 / pending | Reconcile the delivered increment and select the next district/level increment. A/B. | G5 local earned-player/root acceptance; truthful publication status | Truthful root/campaign scope, X2 pressure findings, preserved source coverage and a named next task. A review. |

Contract work comes first. C5 must pass before registering content whose full route
needs level-five advancement. A settlement that ends at level five cannot by
itself prove that the newly earned tools work in play: BM32 must continue to a
normal encounter/interaction without seeded XP, refills or forced outcomes.

Start BM25a/b/q together. Reviewed G0 releases foundation/features/spells; G1
releases validator/creatures/world/art; G2 releases qualified generation. These
tracks join at G3 for actual runtime/visual checks, then G4 for earned journeys
and G5 for reconciliation. The [dependency graph](PARALLEL_PLAN.md#dependency-graph)
and exclusive file owners replace the old consecutive chain. Only one worker
may edit/screenshot the visualizer; planning launches none.

The accepted BM19 procedure used one reviewed import. BM25 must decide whether
its changed contract warrants the five-run protocol; BM24 does not automatically
authorize extra agents or claim fresh imports. The required normal player,
restart, named-load and visual gates remain regardless of the import-run count.

## Review and local validation

BM24 changes internal documentation only. Diff, local-link and evidence-reference
checks are required before closeout. No new mechanics, player prose, catalog,
package, migration or image is delivered by this milestone. Existing root W/I/X/K
items and C5 remain open; scheduling a slice does not mark its implementation done.
At BM24's initial planning checkpoint, local validation passed: 290 local Markdown links across this record, the root and
campaign plans and the prompt log resolve; referenced source-line anchors are
within their files; `git diff --check` and the new documents' whitespace checks
pass. The separate same-agent review checked the XP arithmetic, rule/source
boundaries, historical failed/passed runs and current consumer claims. The final
same-agent pass also checked the four accepted choices, provisional arc ranges,
source-versus-addition labels, C5 prerequisites and matching root/campaign tasks.
BM24 is complete as a planning milestone; BM25 is the next unfinished task.
BM23's passed hosted run certifies its exact commit, not this unpushed plan.
The later scheduling revision and its current documentation/DAG validation are
recorded separately in [the parallel plan](PARALLEL_PLAN.md#review-and-verification).

Blackmarsh source: Robert S. Conley, CC BY 4.0; [source credit and decisions](SOURCE_REVIEW.md).
Rules attribution: [NOTICE](../../../NOTICE).

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
