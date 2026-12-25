# Candidate8 authoring contract

Candidate8 uses `schema_version: 8` and `profile: authored-district-v8`.
Its canonical types are `engine-backend/adventure/candidate_v8.py`; the generated
strict schema is `docs/adventure-candidates/v8.schema.json`. Static validation
reads the actual typed v8 object and retains the direct v7 invariant inventory.
It never projects creatures, conditions, effects or operations into an older IR.
Versions 1–7, their checkers and their frozen packets remain unchanged.

Use `scripts/adventure_candidates_v8.py schema --check` and
`scripts/adventure_candidates_v8.py static-validate <candidate.yaml>`. Source and
contract freezes are optional command arguments; their generation-only read set
excludes private expectations. A static pass does not compose dependencies,
admit operations, certify solvability, register a scenario or prove player play.

## Required values and explicit nulls

The schema's `required` lists are authoritative. A nullable value and an omitted
field are different. Unknown fields, operation names and discriminator values
fail; booleans, integers and literals do not accept scalar coercion.

| Field | Omission | Explicit `null` | Required meaning |
|---|---|---|---|
| `Action.requires`, `Action.duration_rounds`, `Action.resolution` | rejected | rejected | source-owned prerequisites, exact rounds, typed resolution |
| `Message.when` | rejected | rejected | an explicit predicate; `op: always` only for unconditional text |
| `Container.name`, `.lock`, `.force` | rejected | rejected | approved label TextRef and complete typed lock/force metadata |
| `Container.force.method`, `.adaptation` | rejected | rejected | required existing metadata, including when an HP object supersedes legacy forcing |
| `Cache.container` | defaults to no association | allowed | optional own container at exactly the cache location |
| `Encounter.resolution_reward_variants` | empty map | rejected | optional method-to-existing-variant map |
| `Item.document`, `Document.source`, `Document.study` | no source-bound study | allowed | explicit reciprocal item/source/document identity and owned study declaration |
| `DocumentStudy.duration_rounds`, `.policy`, `.fact` | rejected | rejected | strict integer `10`, `quiet_selected_carrier_full_owned_light`, own fact ID |
| `Scene.on_talk` | empty list | rejected | own quest transitions and/or own known-location reveals |
| `Rest.requires` | no extra gate | allowed | optional predicate, retaining the inherited rest restrictions |
| `HeldWeapon.attack_id` in an operation intent | rejected | allowed | explicit `null` requests the actual primary attack profile |

`Result.effects` and `.messages` may be omitted for empty lists. `Fixed.result`
and a check/operation's `success` and `failure` remain required typed results.
TextRef fields contain `{text_id: ...}` referencing approved text of the right
kind. An action label such as “Inspect…” is not automatically a reviewed noun
name for a container. Technical metadata does not supply missing adventure prose.
Do not derive clocks, extra flags, extra facts, checks, rewards or restrictions
from a schema default or a generator's convenience.

## Measured physical declarations

`measured_scenes` and `object_placements` are optional lists, empty for historical
candidate8 packages. Their rows are strict, frozen authoring values with every
field required. They carry no HP, hero position, runtime state or elapsed clock.
Each scene names its own location and own encounter, including an explicitly
declared encounter noise location. `initial_deployment` names the existing
southern formation and requires its exact 3×3 origin and uniform support height.
Each placement names its own authored object, the same location and the object's
exact noise encounter. A declared scene requires one placement for every own
authored object there. Imported tables cannot supply missing declarations.

Object rows require `position`, `footprint_w`, `footprint_h`, `support_feet`,
`foot_feet`, `body_feet`, `solid`, `cover_degree` and
`target_sample_offset_feet: 5`, as well as the three references. Feet equal support;
heights use five-foot voxels. The complete supported footprint and body must fit
the encounter geometry, ceiling and reserved arrival zone without intersecting
initial creature bodies or another object. Creature body heights use the accepted
authored mapping: Giant Spider 10 feet and Awakened Tree 15 feet. Unknown measured
creature bodies fail. These heights are engine geometry, not SRD Size rules.

Composition rechecks each actual package's own tables before flattening and
retains typed declarations on the composed Program. This preserves source
ownership; legacy packages cannot acquire these tables through mutable model
bypasses. Composition does not create a live scene or a position receipt. The five-foot
target sample is separate from the object's half-open collision body. Actual
ray/body intersection determines cover in the runtime; `cover_degree` alone
does not award a bonus. Runtime scene admission, genuine party placement,
movement, quiet round execution and persistence require their separate consumers.

## Completed own actions

`action_completed` requires an `action` ID owned by this package and a boolean
`value`. It reads the existing durable `State.used_actions` declared-action set.
Every completed v8 action is recorded inside the real transaction, even when
repeatable. `Action.once` independently controls whether another execution is
available. Completion means the action committed, including a completed check
failure; it does not mean its check or operation succeeded.

Cancellation, rejected confirmation, invalid selection, failed preflight and a
pending optional check publish no completion. Use/Skip replays re-enter the same
guards and record completion only after actual settlement. Combat callbacks also
record their declared action ID. No new authorable flag, invented attempt ID or
once-only restriction is needed to express an inspection prerequisite.

## Actor and Web predicates

All/Any recursively accept the v8 conditions in action and route prerequisites,
scene eligibility, descriptions, imported descriptions, document availability,
item-source visibility, rest gates and result-message conditions. The inherited
field-specific ownership restrictions still apply.

| Predicate | Required fields | Actual interpretation |
|---|---|---|
| `actor_outcome` | `actor`, nonempty unique `states` | exact retained `alive`, `dead`, `unconscious`, `departed` outcome |
| `actor_visible` | `actor`, boolean `value` | actual declared actor at current location, alive, with existing room-light and living visual-witness eligibility |
| `visual_witness` | boolean `value` | room is visually lit and at least one actual party unit passes the existing visual-inspector eligibility helper |
| `retained_web` | own `encounter`, boolean `value` | at least one retained HP-positive Web from that actual Web-producing encounter at the current location |
| `target_web_destroyed` | own `encounter` | result-only selector for the specific target of the actual settled free-Web operation |

Actor reads may name an own actor or an exact declared imported actor. Actual
composition proves the imported owner, source location and pinned package. Actor
visibility adds no quiet LOS, tactical range or new sight rule. Existing
`district_services.eligible(..., visual=True)` excludes dead, HP-zero,
incapacitated and Blinded units; existing source lighting and carried-light
projection determine room visibility. A dead speaker cannot be offered by a v8
scene or invoked through a stale direct v8 speaker action.

`target_web_destroyed` is allowed only inside result-message `when` trees of its
matching `free_retained_web` HeroOperation. The actual completed operation must
supply the genuine requested HP-positive target context, and that same Web must
then retain HP0 and its destruction timestamp. An unrelated HP0 Web cannot
satisfy it. Without operation context it is false, including scene/route calls;
static validation also rejects those placements. Committed matching messages are
stored as ordinary TextRefs, so reload does not reconstruct or fabricate intent
metadata. Declaring a Web operation does not install its runtime handler.

## Revealing known locations

`reveal_location` writes an own location ID into `State.known_locations`. It is
available in results and in `Scene.on_talk` alongside existing own quest
transitions. Repeated reveals are idempotent. Reveal does not visit the location,
move the party, bypass routes, admit an interior, reveal actors or advance time.
Any clock or prerequisite comes from the authored source action. Imported
locations remain read/attach surfaces and cannot receive this package's reveal
write.

## Encounter resolution and cache association

`Encounter.resolution_reward_variants` maps `peaceful`, `combat` and/or `departed`
to variants of the encounter's existing own `reward_event`. If a map is supplied,
every declared resolution method needs an explicit entry. Combat entries include
typed `start_encounter` effects, encounter-check failure, legacy container noise
and authored-object damage noise; the combat callback alone is not the entry
inventory. A nonempty map also refuses a missing method at runtime before any
resolution or reward write. Empty maps retain the
existing `reward_variant` behavior. Variant names cannot create another reward
event, double award or write a quest status. Equal XP does not make distinct
source-authored resolution methods interchangeable in durable bookkeeping.

Actual v8 peaceful resolution preserves each actor's retained outcome. It cannot
revive dead, unconscious or departed actors. Departure changes only an actor who
is actually alive. The inherited typed encounter-check success uses the same v8
method selector and completion hook; its failure still starts the actual arena,
with the original alert latch, roll, time, checkpoint and replay rules.

`Cache.container`, when present, names an own container at the cache's own
location. Its first inspection and generic collection both require that actual
container to be open. Existing once-only first-lit inspection, full-duration
light, eligible visual inspectors, frozen gear selection, capacity, collection
and no-retry behavior remain in force. No `take_cache` effect is introduced.
The exact inspection duration is authored in `Action.duration_rounds`.
Collection also enforces the associated actual container's `requires_light`;
backend controls retain the discovered cache but disable collection in darkness.
Collection introduces no additional clock or inspection roll.

## Source-bound document study

An item may declare `document: <own-document-id>`. A source-bound document must
name its own item source in `source`; that source must carry the item whose
`document` points back to this exact document. The document and source share
their declared location and owner. Study requires a portable document and an
explicit `study` object containing an own `fact`, strict integer
`duration_rounds: 10`, and `policy: quiet_selected_carrier_full_owned_light`.
Optional study messages use the same explicit typed `Message.when` conditions.
These fields cannot turn an unrelated key or bundle into the ledger.

`study_document` is a separate player intent with the exact document ID and hero
ID. The real transaction requires quiet exploration, a conscious reader able
to see who actually carries that bound source, the document's availability
predicate, and existing owned light lasting the complete ten rounds. It elapses
those rounds through existing services, rechecks the actual reader and carrier,
then learns only the declared fact. Exact ten-round fuel may expire at
completion; no extra interval is charged. A repeated study refuses without
time, fuel, RNG, reward or completion changes. Pending optional decisions and
object rounds retain their normal transaction guards.

Whole-duration light uses actual one-round service ticks and eligible owned
bearers before and after each interval, including damage to another torch bearer.
The same consumer applies to a v8 timed action whose declared prerequisites
require owned light for its complete duration. A positive visual-witness gate
also retains actual visual eligibility through those intervals. `All` and `Any`
keep their ordinary meaning; an optional light branch cannot invent a mandatory
light requirement. Failed interval eligibility rolls back the uncommitted
action and its effects through the existing transaction.

Opening, closing or redisplaying the document teaches nothing and spends no
time. Before pickup the original is readable only at its source location;
while carried it follows the actual source carrier. Once delivered or consumed,
it is unavailable for first learning. An already learned fact persists. Backend
controls expose the actual carrier and study eligibility; the HUD only renders
those controls. No copy, teaching service or automatic study is implied.

Static prerequisite analysis counts a source-bound study as a possible fact
producer only when both taking its actual source and satisfying its declared
document availability are possible. Static validity does not certify full light,
living reader eligibility, actual gameplay, persistence or visual acceptance.

## Existing constraints retained

Quest transitions require unique `from_states`, a distinct `to_state`, and no
terminal source status. Separate first pickup transitions from later pickups
that leave an active quest unchanged. Atomic results reject duplicate writes;
this restriction is not a prohibition on repeated TextRefs.

Imports identify the exact provider that owns each entity. A dependency's
imported site is not a site it owns. An extending package can import its owned
location with a transitive site reference, using the existing exact composition
contract, without claiming that site in the wrong provider's `sites` list.

Confirmed party level, exact SRD registries, full-footprint geometry, authored
spans/objects, real selected heroes, strict operation intents, milestones,
terminal settlements, mirrors, traps, light, text approval, source membership and
reference ownership keep their inherited checks. Every operation requires its
actual consumer. Static acceptance never substitutes a capability flag for an
installed consumer.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
