# Candidate v6: bounded botanical contract preparation

Use `schema_version: 6`, `profile: authored-district-v6` and the generated
[candidate schema](adventure-candidates/v6.schema.json). This isolated version
reuses unchanged candidate versions 1–5. Its typed models and static checks
prepare the reviewed [botanical contract](adventures/blackmarsh/BOTANICAL_CONTRACTS.md);
they do not register a playable district or release G2/G3.

The source input is `bm25c-g1-v1`, commit `41a100e`, Git-blob SHA256
`3809b028e2cf43a65d17a0827d33c59c4caf7d5334b2a89974699c4a225a3c4e`.
The worker's raw CRLF pin differs only by line endings. Actual exact creature
source is `ba0235a`'s `srd/monsters_v6.py`, SHA256
`bd01586f90f09fa03327f4c983cb59dea3f982c51837e7555f17088f3adb1ca4`.
Only a base containing that real module can publish this preparation.

| Addition | Exact boundary |
| --- | --- |
| `personal_supplies` | Declared location, personal Rope, quantity 1, price 1 gp, weight 5 lb. The real handler must use owned currency and capacity in one transaction. No entry grant or quest-source consumption. |
| `authored_spans` | Two distinct own endpoints and detour locations. The supported profile fixes gap 5 ft, run-up 10 ft, mud drop 2 ft, scout 20 rounds, repair/preparation/detour 100 rounds, DC 10 Dexterity (Sleight of Hand), retained Rope and 2 consumed Iron Spikes on repair success. Typed State6 owns phase/revisions/history; these are definitions, not game-state fields. |
| `authored_objects` | One HP-owned wooden cabinet per actual container, AC 15/maximum HP 10, exact Poison/Psychic immunity, declared `key_item` and reliable `key_source` containing that exact item, actual previewed noise encounter, unlock 10 rounds. Opening leaves contents for separate optional collection. Legacy no-roll force is refused for an HP-owned object; old v5 containers keep their policy. |
| `confirmed_party_level` | Only level 5. The concrete helper reads actual portable Units/Records, supported foundation cap, PB +3, matching committed build and spell choices. XP alone, record-only levels, missing bags or incomplete required choices return false. An optional rest-replacement window does not erase an already confirmed level. Imported description variants and conditional rests retain their original own-state policy and refuse this party-level input. |
| `span_phase` | Reads the declared own span's prepared / needs_preparation / repaired phase, including in own-state-only contexts. The actual State6 condition consumer remains an integration prerequisite. |
| `encounters[].geometry` | Explicit uniform stand surfaces at 0/10 ft, blocked cells, ceiling 20 ft or open sky, and typed size-specific atomic 10 ft handhold links. No general flight, ceiling standing or multi-storey map is inferred. |
| Botanical creatures | Exact `Giant Spider` and `Awakened Tree` use the actual registry, full 2×2/3×3 footprints, printed gear and tree's distinct supported second language. This does not implement their AI, traits or Web lifecycle. |
| `entry_level` | Structural range 1–5. Botanical's reviewed declaration stays 4; metadata is not a new party admission guard. |

The geometry validator checks that surfaces and blocked cells partition the
actual arena without duplicates, each whole creature footprint fits one support
height, no footprints overlap, and the backend's whole 3×3 deployment zone has
one unblocked support height and no creature overlap. Each climb link proves
both full endpoints, swept handhold columns, height difference, displacement and
normal/Climb-Speed costs. One-cell links cost 25/15 ft; two-cell spider links cost
30/20 ft. Huge creatures receive no link. Runtime Use and every playback beat
must additionally recheck current occupancy, swept routes, Speed and clearance.

Each new world operation is a `HeroOperation` resolution with zero outer
`action.duration_rounds`. It contains a closed operation variant plus declared
success/failure Results. Actual handlers own prerequisites, optional decisions,
resources, elapsed rounds and delayed settlement. A failed attempted action can
spend its printed/authored costs; a malformed, stale or refused intent cannot.

| Operation | Static arguments / real intent |
| --- | --- |
| `purchase_personal_supply` | `supply`, `hero: selected_living_hero`; real `hero_id`. Repeat actual purchases remain possible. |
| `scout_span` | `span`, selected hero, `jump_mode: running|standing`; actual hero. No party split, travel unlock or fabricated flight. |
| `attempt_repair` | `span`, selected hero; actual hero and current prepared revision resolved by the handler. |
| `prepare_repair_retry` | `span`, selected hero; actual hero. The handler proves the previous failure and performs new 100-round preparation. |
| `survey_detour` | `span`; actual living party and declared detour route. It shares the repair/detour claim rather than adding XP. |
| `unlock_container` | `container`, `key_source`, selected hero; actual personal carrier. The key source must contain the object's required `key_item`; the real handler also proves possession of that actual key. |
| `damage_authored_object` | `object`, selected hero; closed actual held-weapon choice. The handler resolves real Attack action strikes and queues existing noise only after that action round settles. |
| `free_retained_web` | Web-producing `encounter`, selected hero; actual stable Web `object_id`, held weapon / Unarmed Strike / source-valid supported object spell. It never invents an authored Web or clears unrelated restraint. |
| `approach_retained_web` | Web-producing `encounter`, selected hero; actual stable Web object and exact offered path. The handler validates all footprint/layer/cost steps and real aftermath time. |

Real [intent](adventure-candidates/v6-hero-operation-intent.schema.json) contains
UUID-safe `hero_id`, optional actual retained `object_id`, closed `attack`, exact
`path`, and optional continuation `transaction_id`. Missing consequential or
extraneous arguments refuse before a handler runs. A paid spell slot is an
explicit strict integer 0–3; the handler must reject unsupported spells,
components, targets or slots before spending. Schema validity is not a grant.

The concrete handler signature is
`(work: Work, definition: HeroOperation, intent: HeroOperationIntent) -> OperationSettlement`.
The [settlement](adventure-candidates/v6-operation-settlement.schema.json) binds
an actual backend transaction ID. `completed: false` requires `succeeded: null`
and publishes no Result/reward or outer elapsed time. Completion requires a
boolean outcome. The caller must match its existing replay/transaction, publish
once, and refuse refresh/duplicate/stale settlements. These types do not provide
a new durable transaction store. Shared Attack/Action Surge/Extra Attack,
Unarmed Strike and Magic classification stay authoritative, including optional
Skip/finish and exactly one authored action round.

`validate_candidate_v6(ir, catalog)` is static source/schema/reference/geometry
validation. It runs the unchanged v5 validator against a weaker compatibility
projection: new predicates become always, botanical slots become gearless
Zombies, geometry/new definition tables are omitted, and new operation outcome
branches become an old skill-check shape. Entry 5 is projected 4 only for old
checks. For a new HP-owned cabinet only, its force-noise metadata is neutralized
after the separate v6 checks prove the actual previewed encounter and locality.
The frozen v2 noise-location policy excludes an encounter's own location;
botanical's cabinet and Spider encounter share one room. This projection never
admits the old no-roll force operation for that cabinet and leaves old containers
unchanged. It does not certify new operation, geometry or solvability.

`load_candidate_v6(..., operation_handlers=..., runtime_admission=...)` also
requires actual callable installed operation handlers and the integrator's
concrete `runtime_admission(ir, operation_handlers)` entry point for composition,
conditions and geometry. That function validates or raises; it cannot return an
advertised support flag. A callable's type is necessary, not evidence that an
empty implementation works. Separate review and actual integration/runtime tests
must establish its behavior. No generic capability registry or author-controlled
runtime fact can substitute for those consumers.

The new [CLI](../scripts/adventure_candidates_v6.py) exports/checks all three
typed schemas with `schema --write` / `schema --check`; `--directory` permits an
isolated export check. Its `static-validate <candidate.yaml>` command loads the
actual approved text and performs static validation only. Optional input and
contract freezes check their real declared source hashes while never opening
the withheld evaluator oracle. Output explicitly says `runtime_enabled: false`
and `runtime_admission: not_performed`; it provides no composition/admit command.
`--text-root` supports the actual reviewed catalog directory in isolated checks.

G2's evaluated-input freeze remains held until the actual support, reviewed
source/text packet and exact hashes exist. State6/digest6 migration, retained
Web contact/lifecycle/aftermath, persistent authored HP and preparation history,
real object attacks and round settlement, composition/current dispatch,
presentation and earned-player acceptance belong to their assigned owners.
Fly remains held; all required botanical routes have grounded alternatives.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
