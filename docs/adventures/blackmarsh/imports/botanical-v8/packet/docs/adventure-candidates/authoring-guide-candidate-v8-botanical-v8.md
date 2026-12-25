# Candidate8 wire clarification, guidance revision 8

This additive clarification applies to `schema_version: 8` and
`profile: authored-district-v8`. Guidance revision 8 is a procedural document
revision; it does not create Candidate9. Read it alongside the
[Candidate8 contract](authoring-guide-candidate-v8.md) and
[guidance revision 7](authoring-guide-candidate-v8-botanical-v7.md).
The [public native model](../../engine-backend/adventure/candidate_v8.py),
[exported schema](v8.schema.json) and
[direct validator](../../engine-backend/adventure/candidate_v8_validation.py)
remain the representation authorities. Released source defines the adventure's
actual locations, guards, targets, outcomes, costs and rewards.

This document makes the existing HeroOperation no-mirror rule operational when
source-authorized work is available at both ends of a route. It adds no field,
operation, source mapping, gameplay policy or runtime capability.

## Both-end availability requires separate declarations

`Action.mirror_of` is not a general shorthand for offering work in two places.
For **every** action whose resolution has `kind: hero_operation`, the existing
`_definition_checks` requires all four properties:

- `duration_rounds: 0`;
- `trigger: player`;
- no navigation (`navigation` omitted or null);
- no mirror (`mirror_of` omitted or null).

The operation owns its actual time and settlement. Do not put its elapsed time
on the enclosing Action, substitute a fixed result, or use a combat callback to
avoid these checks. The rule applies to either end and every operation subtype.
It already appears under **Effects and real operations** in revision 7 and in
`candidate_v8_validation.py`'s `_definition_checks`.

When the released source requires the same permitted operation at two locations:

1. Declare two owned Action rows with distinct package-unique Action IDs and
   their respective actual locations. Each row needs its own complete required
   fields, source evidence and approved label TextRef.
2. Put a complete `resolution: {kind: hero_operation, ...}` and complete typed
   `operation` object inside **each** row. Neither HeroOperation nor Operation
   has an independent `id` field; do not invent one, an alias field or a reference
   to another Action's resolution.
3. Bind both nested operations to the same actual declared target when the
   source describes one shared target. Distinct Action IDs do not require two
   spans, objects, containers, encounters or copies of their durable state.
   Preserve every subtype-specific field. Check that the subtype actually
   permits each proposed location before declaring availability there.
4. Preserve the complete source-owned prerequisites separately on both rows,
   including applicable phase, prior-work, resource, encounter and once-only
   consequence gates. Carry a shared prerequisite to both ends when the source
   requires it; retain a source-declared difference when the ends differ. A
   second declaration does not authorize `requires: {op: always}` or a broader
   alternative. Do not invent a gate, flag, clock, reward or restriction to make
   the declarations look symmetric.
5. Declare complete typed `success` and `failure` Results for each operation.
   Preserve source-authorized writes, messages and reward references, including
   empty branches. Publication of an outcome belongs to actual settlement;
   merely displaying either choice cannot complete the work or grant an effect.
6. If scenes expose the choices, use ordinary, separately declared local scenes
   referencing their respective local Action IDs. Do not place HeroOperations
   in a legacy mirror-scene pair. Scene action references must be local and
   player-triggered; the scene's own source eligibility still applies.

These steps specify representation, not automatic availability for every
operation at both ends. In `_definition_checks`, span scouting/repair/preparation
use that span's declared endpoints; a detour survey uses its declared detour
locations. Supply purchase, unlocking, object damage and retained-Web operations
each retain their own target/location restrictions. A route does not grant
remote access to a local object. An unrepresentable source requirement must be
reported under the existing procedure.

## Repeatability and shared consequences

Do not set `once: true` as a substitute for the shared target's source-owned
state. The current validator permits that value for HeroOperations only on
`unlock_container` and `survey_detour`; this exception does not require it or
authorize a new source restriction. Other HeroOperations require `once: false`
(or its default). Purchases, prepared retries and actual attack/approach rounds
cannot be globally once-only.

`Action.once` controls that declared Action's repeatability.
`action_completed` names one own declared Action ID and reads completion state,
including a settled check failure; it does not prove success or completion of a
different Action. Thus completing one endpoint's Action must not be assumed to
mark the other endpoint's ID completed. Preserve the source's actual shared
target-state gates and any explicitly required completion prerequisites. Do not
invent cross-completion writes or use new flags as an authoring convenience.
Existing reward-event ownership and once-per-campaign policy remain unchanged;
two access points cannot create a second reward entitlement.

These distinctions come from the inherited Action model, native `ActionCompleted`,
the Candidate8 contract's **Completed own actions** section and revision 7's
**Reward variant lookups**. They do not prescribe an adventure's particular
success condition or convert completion into success.

## Source-neutral illustrative shape

The following is **pseudocode**, not valid YAML or a complete candidate. Its
fictional names carry no adventure facts. Angle-bracket placeholders require
the released source's complete typed values; they are not permitted wire
values. It illustrates a span operation only if the source already authorizes
that operation at both of the same span's declared endpoints. It grants no
route, phase, retry, movement, reward or timing policy.

```text
actions:
  - id: act.example_end_a
    evidence: <actual source evidence for this declaration>
    location: loc.example_a
    label: <approved label TextRef>
    requires: <complete source condition at endpoint A>
    duration_rounds: 0
    trigger: player
    once: false
    navigation: null
    mirror_of: null
    resolution:
      kind: hero_operation
      operation:
        op: scout_span
        hero: selected_living_hero
        span: span.example_shared
        jump_mode: <source-authorized running or standing literal>
      success: <complete source-authorized Result>
      failure: <complete source-authorized Result>

  - id: act.example_end_b
    evidence: <actual source evidence for this declaration>
    location: loc.example_b
    label: <approved label TextRef>
    requires: <complete source condition at endpoint B>
    duration_rounds: 0
    trigger: player
    once: false
    navigation: null
    mirror_of: null
    resolution:
      kind: hero_operation
      operation:
        op: scout_span
        hero: selected_living_hero
        span: span.example_shared
        jump_mode: <source-authorized running or standing literal>
      success: <complete source-authorized Result>
      failure: <complete source-authorized Result>
```

The two Action IDs and locations differ. Each operation is declared in full;
the target span ID is shared. The illustrated subtype has no operation ID.
`SurveyDetour` instead has only `op` and `span`, with no `hero` field; use the
actual subtype definition rather than copying this example into another
operation. The inherited definitions are in
[candidate_v6.py](../../engine-backend/adventure/candidate_v6.py)'s
`Operation` union and `HeroOperation`; v8 replaces its result types.

## Keep legacy trap mirroring within its existing scope

The inherited `mirror_of` property still exists. Its presence in Action's schema
does not make it legal for every resolution. `_mirror_checks` accepts only the
qualifying legacy **fixed search/disarm effects for one trap**, with a
`route_ends` route trap, an own-location base action, an other-end mirror, the
required equality checks and a matching mirror scene. It does not accept a
HeroOperation. In addition, `_v5_checks` rejects `mirror_of` for actions touching
the registered v5 traps: their permitted endpoint actions stand there directly.
Do not copy either trap representation into a HeroOperation or infer that all
trap mirroring is forbidden. The unchanged validator selects the actual rules.

## Submission and evidence boundary

Retain revision 7's source-only read limits and the canonical
[parser procedure](../../.agents/skills/story-to-game/parser.md): five independent
new source-only initial outputs, with all five passing the frozen source-matched
checks. Preserve rejected initials; repairing, replacing or relabelling them
does not satisfy that rule. A guide revision requires a newly retained five-run
set under the released procedure. Static validity, genuine composition, source
fidelity, runtime/persistence, inspected visuals and earned-player acceptance
remain separate claims.

This draft releases no packet or generation gate. Root must independently review
the document and explicitly release a newly frozen public input packet and a
fresh private freeze of withheld expectations before any new generation. Do not
read prior candidates, reports, evaluation helpers, source-review conclusions,
private expectations, oracles or transcripts to produce source-only outputs.
Public executable files used to prepare this guide become generator inputs only
if explicitly released.
Do not change an initial candidate, source, schema, validator or runtime to make
this clarification appear successful. No generation or acceptance result is
claimed here.

Writer: delegated Codex `botanical_guide_v8`. Contract and editorial review: a
separate pass by that same agent. Independent public-contract review by
Codex `botanical_guide_v8_review` and Root review completed on 29 October 2026;
the predicate wording correction was applied. This documentation review releases
no packet or generation gate. The
[prompt record](../../prompts/2026-10-27-blackmarsh-botanical-guide-v8.md) and
[learning record](../../learnings/2026-10-27-blackmarsh-botanical-guide-v8.md)
describe scope and documentation-only evidence.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
