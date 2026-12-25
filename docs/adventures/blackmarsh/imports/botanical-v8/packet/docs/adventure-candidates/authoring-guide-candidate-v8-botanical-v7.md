# Candidate8 strict wire guide, guidance revision 7

This additive guide applies to `schema_version: 8`, `profile: authored-district-v8`
and a source-only submission. Guidance revision 7 is a document revision, not
candidate schema version 7. The [public v8 model](../../engine-backend/adventure/candidate_v8.py),
[exported schema](v8.schema.json) and [direct validator](../../engine-backend/adventure/candidate_v8_validation.py)
define representation. Frozen source manuscripts/contracts and reviewed text
define adventure facts, conditions, identities, clocks and rewards.

Use this guide alongside the [Candidate8 contract](authoring-guide-candidate-v8.md)
and inherited public guides in the released packet. The schema remains the
complete permitted-property/type inventory; the focused tables below make the
inherited shapes and reference checks explicit. This guide adds no field,
operation, source-specific mapping, prose, reward or runtime capability.

## Source-only submission

Read only the released public inputs and task/output paths. Public executable
files informed this guide's author; they are not extra generator inputs unless
explicitly released. Do not read prior candidates, reports/results, trial outputs,
evaluation or source-review conclusions, expected behavior, private helpers,
oracles, expectation files, transcripts or other workers' artifacts. Generate
each initial candidate/report once; preserve original outputs without repair.
Report unsupported source requirements rather than inventing a representation.

Root must separately review/freeze exact inputs, procedure, executable contract
and withheld expectations before dispatching fresh contexts. This guide releases
no gate. Declare actual writer/tool/model identity, automatic instruction access
and access-log visibility limits honestly. A procedural allowlist alone is not
capability isolation. Static validity, composition, source fidelity, runtime,
persistence, visual inspection and earned-player acceptance remain separate.

## Required values, nulls and inheritance

All models inherit strict scalar checking and `extra="forbid"`: no unknown keys,
scalar coercion or nonfinite numbers. IDs match `^[a-z][a-z0-9_.-]*$`; catalog and
supplement stems match `^[a-z][a-z0-9_-]*$`. Digests are 64 lowercase hexadecimal
characters. Booleans are actual booleans; integer fields do not accept strings,
boolean stand-ins or floats. Read each definition's `required` array. Nullable
required fields still need a key; optional lists/maps default empty and reject
null. A default cannot authorize missing source-required content.

Root has exact `format: adventure-candidate`, integer `schema_version: 8`,
`profile: authored-district-v8` and `rules_pdf: rules/SRD_CC_v5.2.pdf`.
`package_version` is positive; party size is 1–4 and entry level 1–5.
`routes` and `actors` are required lists even when empty. `sources`, `locations`
and `actions` are nonempty required lists. Inspect the schema for all other root
fields; earlier required fields remain required after a successor override.

The root chain is `Candidate8 → Candidate7 → Candidate6 → Candidate5 →
Candidate4 → Candidate3 → Candidate2 → Strict`. Candidate2 declares its root
directly; it does not subclass Candidate1. Shared atomic types may still be v1.
Relevant exact inheritance is:

| Current public type | Inheritance and retained fields |
| --- | --- |
| v8.Scene | v6.Scene → v4.Scene → v3.Scene → v2.Scene → v1.Scene. v2 supplies list defaults; v3 greeting; v4 mirror; v8 replaces requires/on_talk. |
| v8.Action | v7.Action → v6.Action → v4.Action → v3.Action → v2.Action → v1.Action. Required label/requires/duration/resolution survive; navigation/mirror/callback fields survive. |
| v8.Encounter | v7.Encounter → v6.Encounter → v2.Encounter → v1.Encounter. Noise locations, geometry, alert latch and method map are separate fields. |
| v8.Message / Result | v6 → v3 → v2 → v1 counterparts. Message.when stays required; Result lists default empty. |
| v8.Cache / Item | v1 counterparts, adding optional container / document respectively. |
| v8.Document | v6.Document → v3.Document → v2.Document → v1.Document, adding source/study and replacing availability. |
| EncounterStatus / SetCampaignFact | v2.EncounterStatus → v1.EncounterStatus; v2.SetCampaignFact → v1.Strict. |
| ResolveEncounter in the v8 Effect union | **v1.ResolveEncounter → v1.Strict**, not the wider v2.ResolveEncounter. |

Entity rows also inherit required `id` and nonempty `evidence` from v1.Entity.
Exact declarations are in [v1](../../engine-backend/adventure/candidate.py),
[v2](../../engine-backend/adventure/candidate_v2.py),
[v3](../../engine-backend/adventure/candidate_v3.py),
[v4](../../engine-backend/adventure/candidate_v4.py),
[v6](../../engine-backend/adventure/candidate_v6.py) and
[v7](../../engine-backend/adventure/candidate_v7.py); unchanged ancillary tables
retain their actual selected public schema definitions.

## Scene, text and action shapes

Scene has only the following fields. Shape acceptance still needs local ID/text
closure and the semantic checks beneath the table.

| Field | Requiredness and exact shape |
| --- | --- |
| id, evidence, location, requires | Required: ID, nonempty Evidence list, location ID, Condition object. |
| speaker | Optional nullable actor ID; own/exact imported actor at this location. |
| paragraphs | Optional TextRef list, default `[]`; no strings or `{when, text}` variants. |
| actions | Optional declared Action ID list, default `[]`; no nested Action objects. |
| on_talk | Optional list, default `[]`; only Transition or RevealLocation objects. |
| greeting | Optional nullable `{seen_flag: <own-flag-id>, text: <TextRef>}`. |
| mirror_of | Optional nullable own Scene ID; inherited mirror equality/locality checks apply. |

A Scene needs paragraphs or actions; greeting/talk writes alone do not suffice.
Action IDs are unique, local and player-triggered; non-mirror scenes cannot name
mirror actions. `on_talk` needs a speaker. It accepts own quest transitions and
own known-location reveals, not generic effects, messages or rewards. Transitions
use unique declared `from_states`, a distinct `to_state`, and no terminal source
status. One talk batch cannot transition a quest or reveal a location twice.
Greeting dialogue must match its speaker; its unique own initially-false flag
belongs exclusively to the greeting consumer, with no authored reads/writes.

Every supplied TextRef is exactly `{text_id: <approved-id>}`, including nonnull
Action.confirmation. Action requires label TextRef, `requires`, integer
`duration_rounds` and typed `resolution` in addition to Entity/location fields.
A combat callback has `trigger: combat_resolved` and its own `encounter`; player
actions cannot supply that callback field. `once` controls repeatability;
`action_completed` separately records actual completion, including settled check
failure. Pending/cancelled/rejected work is not completion.

Display is required fallback TextRef plus an optional `variants` list of
`{when: <Condition>, text: <TextRef>}`. It chooses the first match, then fallback.
It has no effects. Guard every dynamic prose claim by the source's actual actor,
light, method and stage context. Unresolved does not imply living/visible. Text
cannot admit a location, teach a fact, resolve an encounter or grant a reward.

## Predicate domains

Condition uses the exact `op` union below. `all`/`any` recurse over that union;
field-specific ownership/context checks still apply. IDs are not interchangeable
between action, attempt, actor, source, encounter, quest, fact and flag domains.

| op | Required fields beyond op; domain |
| --- | --- |
| always | None. |
| flag | flag ID; boolean value; own declared flag. |
| quest_status | quest ID; nonempty states ID list; declared own/exact imported read statuses. |
| facts | unique nonempty facts ID list; integer minimum/maximum with `0 <= minimum <= maximum <= count`; own/exact imported facts. |
| source_state | source: own item-source ID; state: hidden / available / carried / consumed. |
| encounter_status | encounter: own encounter ID; state: unresolved / peaceful / combat / departed. No method field. |
| carried_light | nonnegative integer minimum_rounds; optional boolean active defaults true. |
| attempted | attempt: unique declared check attempt ID; boolean value. |
| cache_revealed | cache: own cache ID; boolean value. |
| campaign_fact | fact: declared own/exact imported campaign fact ID; boolean value. |
| party_level_below | integer level 2–20; read of living heroes' class levels. |
| trap_armed | trap: own trap ID; boolean value. |
| trap_found | trap: own trap ID; tier: declared tier ID; boolean value. |
| container_open / container_taken | container: own container ID; boolean value. |
| confirmed_party_level | integer literal level: 5; actual committed progression, not XP alone. |
| span_phase | span: own span ID; phase: prepared / needs_preparation / repaired. |
| action_completed | action: own action ID; boolean value; completion does not mean success. |
| actor_outcome | actor: own/exact imported actor ID; unique nonempty states: alive / dead / unconscious / departed. |
| actor_visible | actor: own/exact imported actor ID; boolean value; existing location/light/living visibility eligibility. |
| visual_witness | boolean value; existing room-light and party visual eligibility. |
| retained_web | encounter: own real Web-producing encounter ID; boolean value. |
| target_web_destroyed | encounter: own encounter ID; only matching settled free_retained_web result-message when trees. |
| all / any | nonempty conditions list. Contradictory mandatory conjunction values fail. |

There is no direct `known_location`, `location_known`, `visited`, `encountered`,
`encounter_resolved` or equivalent predicate, and no `state: resolved` literal.
An `any` of source-accepted exact encounter states can express multiple permitted
methods; do not broaden the source's accepted set. `reveal_location` writes known
locations but does not visit, move, admit an interior, reveal actors or advance
time. Do not invent a predicate or an extra source-unauthorized flag.

Message.when additionally accepts a direct `trap_status` selector with required
trap/state (`armed`, `disarmed`, `inert`). It is not in Condition and cannot nest
under all/any. Inert does not mean successful disarming. Message.when is required;
use always only for source-unconditional text. Imported descriptions/rest gates
retain inherited own-state restrictions: no imported quest/fact/campaign-fact,
carried-light or party-level substitute; confirmed_party_level is excluded and
own span references are checked. New v8 predicates retain their specific scope
checks. The wider Condition union removes none of these checks.

## Effects and real operations

Result defaults effects/messages to empty lists; Fixed.result and each typed
check/operation's success/failure remain required. Every Message has when and
text. The v8 Effect union has exactly these shapes:

| op | Required fields beyond op |
| --- | --- |
| set_flag | own flag ID; boolean value. Engine-owned greeting/alert flags are not authored writers. |
| learn | fact: own ordinary fact ID. |
| transition_quest | quest: own quest ID; nonempty unique from_states; distinct to_state; no terminal source. |
| claim_reward | event: own event ID; variant: existing variant ID in that exact event. |
| reveal_source / take_source / consume_source | source: own item-source ID. |
| inspect_cache | cache: own cache ID. No take_cache effect exists. |
| start_encounter | encounter: own encounter ID; sole effect of a confirmed fixed local player action. |
| resolve_encounter | encounter: own encounter ID; **method: peaceful / combat only**. |
| set_campaign_fact | fact: own campaign fact ID only; no value/flag/state/unset field. |
| search_trap | trap: own trap ID. |
| disarm_trap | trap: own trap ID; method: declared method ID. |
| pick_lock / force_container / take_container | container: own container ID; local interaction restrictions. |
| use_service | service: own service ID; local service. |
| reveal_location | location: own location ID; known-location write only. |

Local flags have initial/value booleans; ordinary facts are learned/countable;
campaign facts are declared `type: boolean` and monotonically set true by the
two-field set_campaign_fact shape. Imported facts/campaign facts remain read-only.
Alert latches are own initially-false flags written only by actual encounter
entry. One atomic Result cannot duplicate conflicting writes; repeated TextRefs
are not duplicate state writes.

The **v1** ResolveEncounter effect permits peaceful/combat, while the **v2**
EncounterStatus read and **v8** resolution_reward_variants keys also permit
departed. Those wider read/map domains do not widen the effect: authored
`method: departed` fails the inspected v8 shape. Report an unrepresentable source
requirement; do not change types or substitute an outcome. Combat resolution
belongs to the encounter's matching local engine callback, never a player grant.

Resolution.kind is fixed / skill_check / hero_operation / encounter_check.
Navigation.kind is dismiss / return_root / document, with the inherited free,
repeatable fixed presentation checks. Encounter checks require a confirmed timed
local player action, own failure_encounter, unresolved/false-alert gates in every
alternative, and whole-duration light where required. Success solely resolves
peacefully; failure effects are empty because the consumer starts combat.
HeroOperation owns time/settlement: its Action has duration 0, player trigger,
no navigation/mirror. Use exactly the Operation definitions in the schema.
SurveyDetour has no hero field; the other operations require
`hero: selected_living_hero`. Player intent/settlement fields belong to their
separate public schemas, not Candidate, Scene or Action. Shape does not install
an operation consumer.

## Location and noise restrictions

Own actors, sources, caches, encounters, obstacles, documents, traps, containers
and shops stand at own locations. Actions/scenes/services and personal supplies
may attach to own/exact imported locations where their contracts permit it.
Routes have different endpoints, at least one own; local stays within a site,
passage/charter cross sites. Imported speakers stand at their declared location.
Imports pin actual providers and grant reads/attachments, not ownership writes;
composition separately proves exact/transitive provider ownership.

| Declaration | Required binding/check |
| --- | --- |
| Encounter.noise_locations | Unique other own location IDs; cannot repeat Encounter.location. Not general remote action/start permission. |
| Legacy Container.force.noise | Encounter ID and warning TextRef; container location must appear in that encounter's noise_locations. Primary location alone is insufficient for a legacy box. |
| AuthoredObject | Own location/container/key Item/exact key ItemSource/noise encounter; object/container share a location; primary or declared noise location accepted. Container noise encounter must match. |
| HP-owned container | One AuthoredObject per container; contents_policy: take_action; legacy force_container forbidden. Keep required lock/force.method/force.adaptation/name/warning metadata. |
| Cache.container | Optional nullable own container at the cache's location; actual opening/light/inspection/collection checks remain. |

Legacy pick_lock/force_container are sole Result effects. Noisy legacy forcing
has no static confirmation because its consumer previews noise. Collection uses
take_action where declared. Object attack rounds use the typed damage operation;
prose cannot create noise or HP damage. Measured scene/placement fields remain
strict source-owned metadata, checked against own declarations and actual
geometry/footprints/support/ceiling/deployment. They do not grant runtime
positions, HP, cover, flight, roofs or additional routes. See the complete
[measurement declarations](../../engine-backend/adventure/botanical_scene_declarations.py)
and v8 contract for their required fields.

## Reward variant lookups

| Wire field | Exact declared lookup |
| --- | --- |
| claim_reward.event / variant | Own RewardEvent ID / unique RewardVariant.id in that event. |
| Encounter.reward_event / reward_variant | Own encounter-owned event / variant of that exact event; both remain required even with a method map. |
| resolution_reward_variants | Optional map: peaceful/combat/departed keys; each value is an existing variant ID of the same reward_event. |
| RewardVariant | Required id, nonnegative integer gp and party_xp; optional nullable quest_status. |

Never assume `default` or a method word is a declared variant. A nonempty method
map covers every declared method/actual combat entry, including explicit starts,
failed encounter checks, legacy container noise and authored-object damage noise.
An empty map preserves reward_variant behavior. The map creates no event,
payout, quest status or method. Equal numbers do not merge source method records.
Preserve source-authorized IDs, payouts and conditions, including explicit zeros.

Each event has one own quest or exactly one encounter owner; encounters cannot
share events or use quest events. Actions cannot directly claim encounter events
alongside resolution. Once-per-campaign policy prevents repeat/alternate payment.
Terminal settlement has nonnull terminal quest_status on every variant and must
atomically transition the owner and consume any declared delivery source. A
quest-owned milestone has null status on every variant, no consumes_source and
no owner transition in the claim Result. Do not mix modes or infer an implicit
active-quest prerequisite.

## Source and text closure

| Reference shape | Closure |
| --- | --- |
| InputSource: id, path, sha256_lf | Exact released source membership and LF pin; repository-relative POSIX path, no absolute path/colon/backslash/.. component. |
| Evidence: source, anchor, derivation | source resolves to InputSource.id; nonempty actual source anchor; derivation: extracted / authored / adapted. |
| TextRef: text_id | Approved member of the declared supplemented catalog, appropriate kind/speaker; no inline strings or extra kind field. |
| Extension imports | Exact provider package/version and declared entities; no own/imported ID collision or cross-package write. |
| Item.document / Document.source | Own reciprocal document → item source → item → same document; source/document share location. |
| Document.study | Portable bound document, own fact, integer duration_rounds: 10, exact policy: quiet_selected_carrier_full_owned_light. |

Input sources differ from gameplay item_sources and Document.source. Include all
released text-input rows without inventing/remapping IDs/paths/digests. A separate
raw-pinned PDF is not an LF InputSource row. Own entity IDs are unique across
tables; nested variant/tier/method/attempt IDs retain their particular lookups.
Text catalog identity and supplement filename-stem memberships must match the
released reviewed catalog. Do not rewrite prose/profiles/fingerprints or invent
assets to satisfy a slot. Approved text kinds are field-specific:

| Slot | Approved kind |
| --- | --- |
| Names, root/quest titles, Action labels, defeat label, bundle name | label |
| Quest objective | label / message |
| Fact text, confirmation, trap/noise warnings and trigger/exhausted text, defeat confirmation | message |
| Description variants/fallback | narration |
| Scene paragraphs / greeting | narration / message / matching-speaker dialogue; greeting is matching-speaker dialogue only |
| Result messages | narration / message / ending / document / matching-speaker dialogue |
| Document text / study messages | document; study messages are message / narration |
| Route labels | label, including the exact permitted imported destination-name reference |

An actor may omit name only as a non-speaking exact-creature combatant who is
not a quest giver. An action label is not automatically an object's noun name.
Opening/redisplaying a document does not learn it; real study requires its
installed carrier/reader/light/transaction consumer. Source-bound meaning and
reward semantics stay with frozen sources, not these representation examples.

### Literal frozen InputSource provenance

For a frozen submission, `repository-relative POSIX path` means the literal
`path` string in the released `generation_inputs` row, measured from the
repository root. A versioned frozen-packet prefix is part of that value when
present. Preserve every released `(id, path, sha256_lf)` triple and the complete
released row count. A document title, original authoring location, basename,
working-directory-relative file path, content-equivalent path or copy relocated
outside the packet is not interchangeable provenance.

The existing CLI's input-freeze membership check compares the exact set of
`(source.path, source.sha256_lf)` pairs and the source-row count. Preserving each
released `InputSource.id` is a separate authoring requirement; `Evidence.source`
resolves that ID. The membership comparison does not itself compare source IDs.
LF normalization applies to the UTF-8 text digest only. It does not normalize a
path string, strip a packet prefix, relocate a file or merge equal basenames.
Equal LF digests do not authorize substituting one provenance path for another.

For example, suppose a fictional frozen manifest releases exactly the following
two triples. The submission's `sources` repeats them literally. These paths,
IDs and digest strings are invented non-adventure metadata, not real inputs:

```yaml
sources:
  - id: input.assembly_manual
    path: docs/reference-packets/release-3/packet/manuals/assembly.md
    sha256_lf: "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
  - id: input.assembly_checklist
    path: docs/reference-packets/release-3/packet/checklists/assembly.md
    sha256_lf: "fedcba9876543210fedcba9876543210fedcba9876543210fedcba9876543210"
```

The conceptual originals `docs/manuals/assembly.md` and
`docs/checklists/assembly.md` may explain where these texts were authored; they
are not the frozen `path` values above. Neither `assembly.md` nor a path relative
to the current working directory can replace either row. The shared basename
does not merge the two distinct inputs or their released IDs.

Representation checklist, within the existing submission procedure:

- Copy all released InputSource triples into root `sources` without renaming,
  shortening, relocating, omitting or adding rows; preserve the released count.
- Keep `Evidence.source` as the exact released `InputSource.id`, with the actual
  source anchor and permitted derivation; it is not a file path or document title.
- Keep file provenance separate from gameplay: root `sources` contains
  InputSource metadata; `item_sources` declares gameplay item sources, and a
  gameplay `Document.source` resolves an own `item_sources.id` under its existing
  reciprocal document/item binding. Those gameplay references cannot replace
  InputSource rows or evidence references.
- Treat this as representation clarity only. It adds no validation command,
  generator input, trial step, release permission or gameplay declaration.

## Fictional fragments

These are shape examples, not complete candidates or adventure mappings.
Assume all referenced own IDs/source rows and approved text have been declared.

The valid Scene fragment uses a TextRef list, Action IDs and allowed talk writes:

```yaml
id: scene.silver_jetty
evidence:
  - {source: fictional_notes, anchor: "Jetty conversation", derivation: authored}
location: loc.silver_jetty
requires: {op: always}
speaker: actor.harbor_clerk
paragraphs: [{text_id: fiction.clerk.greeting}]
actions: [act.ask_weather]
on_talk: [{op: reveal_location, location: loc.lantern_quay}]
```

Valid atomic effect/read shapes are `{op: set_campaign_fact, fact: cf.harbor_notice}`
and `{op: campaign_fact, fact: cf.harbor_notice, value: true}`. Invalid shapes:

```yaml
{op: set_campaign_fact, fact: cf.harbor_notice, value: true} # extra field
{op: encounter_status, encounter: enc.clockwork_sentinels, state: resolved} # bad literal
{op: resolve_encounter, encounter: enc.clockwork_sentinels, method: departed} # v8 effect domain
paragraphs: fiction.clerk.greeting # needs a TextRef list
actions: [{id: act.ask_weather}] # needs declared IDs, not nested objects
on_talk: [{op: set_flag, flag: flag.notice_seen, value: true}] # unsupported talk write
```

Revision 7 provenance addition: delegated Codex botanical_guidance_v7 wrote it
and performed a separate editorial/contract-review pass as the same agent.
Root's independent review is pending. The revision 6 authorship record below
is retained from the copied guide.

Writer: delegated Codex botanical_guidance_v6 agent. Editorial/field review was
an explicit separate pass by the same agent; Root provides independent
integration review. Exact inspected public paths/hashes and documentation-only
checks are in [the preparation record](../adventures/blackmarsh/BM30A_GUIDANCE_V6_PREPARATION.md).
No candidate or gameplay gate is certified by this guide.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
