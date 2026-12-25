# BM29 flight source and measured frame publication

Prepared 3 October 2026. This publishes the reviewed pure-query source and frame
packet on `codex/blackmarsh-flight-frame`, based on
`d3738a71e6ebe6d0e835a5a5ebc53eb256f3995f`. Its exact base
[Verify run](https://github.com/s-lund/tactical-engine/actions/runs/37135609895)
was independently inspected: `completed`, `success`, matching that full SHA.
That result does not certify this publication commit.

## Scope and provenance

Implementation provenance is the reviewed BM25a/BM29a packet supplied by Root.
Root performed the source/frame review and released these exact destinations.
The `flight_frame_publication` agent performed the bounded publication, copy and
locator audits, strict metadata probes and local checks. The publisher did not
claim a separate independent implementation/source-review model or a new earned
player journey.

The source packet lives under
`tmp/blackmarsh-parallel/bm25a/tmp/bm29a/flight-consumer-v1/`; the released frame
and its test live under the sibling `flight-consumer-v2/`. These preparation
packets remain unchanged. The publication changes only four new Python files,
this ledger, its unique prompt and the schema-audit learning.

| Production path | Raw SHA-256 |
| --- | --- |
| [Source guardian](../../../engine-backend/game_botanical_flight_sources.py) | `c5de2e8a22c90df5bca383dc5063c3e6976f12a1122016ad90d7eabab6ab5dda` |
| [Measured frame](../../../engine-backend/adventure/botanical_flight.py) | `67a36688f1814b520d2d71e02db6d627d234388b8341ab9a42f47b386ad4eb28` |
| [Source tests](../../../engine-backend/tests/test_bm29a_flight_sources.py) | `a9113675d78c3521776abcca5e10119f2ca7d364169a9b9fa758a91c9b0557dc` |
| [Frame tests](../../../engine-backend/tests/test_bm29a_flight.py) | `f79eaefdcaf1b19c0717e64b28ec81cf4c135f6cc07ab38efac7429abf445b8c` |

The source guardian, frame and source tests are byte-identical to their assigned
packet files. The original frame test raw SHA-256 is
`070a002e94c2aad1033884666affe40919c19a7def349335f81399314dd241c5`.
Its sole released delta changes exactly one import locator:

```diff
-from botanical_flight import (FlightWaypoint as W, fall_plan, flight_frame,
+from adventure.botanical_flight import (FlightWaypoint as W, fall_plan, flight_frame,
```

The frame-evidence packet `FRAME_V2.md` remains pinned at
`c0d40547b86025a3d9f9f8dc77762be4cf7fbf11563981eeaabc521b54c22147`.
The original v1 frame, v1 test and `FRAME_V1.md` remain respectively
`5e2b31370ecb5f391293a72845b9421faa5751e60b96317f92074c73e083008f`,
`1c3946e2a8ff50b20c2ead13a0fac31b60446c1e4eac583a1717fa5f529e63e7` and
`1a1b1816349f7cfc2dd546de532bd75bc48e8c8db9b07fd85f6b771bc56d87e7`.
The audit checked all eight assigned source/frame/evidence pins. The four
published Python files have LF bytes, so their Git blob contents preserve the
listed raw hashes under the current `core.autocrlf=true` checkout.

## Rules and authored geometry

The canonical file named by [rules/README.md](../../../rules/README.md) is
`rules/SRD_CC_v5.2.pdf`, raw SHA-256
`cf18e1f88a360646940b6fada63fd1bd04c1c02581ca668a9115c2f4577bf8aa`.
The publisher read the actual file's Fly (p133), Concentration (p179), Combining
Spell Effects (p106), Flying/Fly Speed/Falling (p182), Hover (p183), Prone (p186),
Speed (p188), Dash (p180), and grid/movement/size/creature transit (pp13–14).
No later SRD or wiki supplied these mechanics.

The user-approved measured tile-map adaptation supplies quartet body height
5 feet, Giant Spider height 10 feet and Awakened Tree height 15 feet. Support
columns are solid below their declared tops; the herbarium gallery support is
10 feet and its ceiling underside is 20 feet. These are authored collision
measurements, separate from SRD creature Size and the pending gallery sight-point
answer. The latter does not release sight code or alter body heights.

The retained `flight-contract-v2/FLIGHT_GEOMETRY_V2.md` raw SHA-256 is
`9118469a529f03a6089eba5b04772458cd98192e945aad08f42bc72b255ececc`.
The retained `SOURCE_REGISTRATION_V2.md` raw SHA-256 is
`e33f159baf535ca74915f83da9645301ea81368f3ddc9d2b8bf749ac536eeafe`.
Historical G1 and prior packets were not refreshed or rewritten.

## Published contracts

`checked_fly_source(game, actor)` validates the actual `GameSession`, actual
roster object and closed `FlyRegistration` row. It filters ended providers
against their actual concentration/targets/clock before choosing the strongest,
latest surviving row. A corrupt live clock refuses explicitly. The immutable
`CheckedFlySource` supplies the fixed 60-foot Fly benefit and hover, current
Speed modifiers and the actual remaining caster lifetime; it owns no new clock
or movement budget.

`flight_frame(game, actor, movement_kind=...)` checks actual quartet records and
projected Units, exact native creature kind/block/full-footprint identity,
retained arena geometry and matching Grid. It snapshots immutable physical
bodies and support/ceiling/floor facts. Flight height is absolute above the
arena datum; the ground `flight_altitude_feet=0` sentinel derives its physical
height from its actual support.

`flight_reachable(frame, budget_squares, ground_allowance_squares=...)` and
`flight_legal_prefix(frame, route, budget_squares, ground_allowance_squares=...)`
consume supplied actual Fly and walking allowances after the same distance
already spent. Every planar leg and separate five-foot vertical leg is paid.
Every leg accumulates into the shared route distance; changing speed mode never
resets it. A ground-only path may use a larger actual walking allowance, while
each later Fly leg must still fit the supplied Fly allowance after prior costs.
Root's real caller must always provide the current walking allowance. `None`
preserves predecessor pure-call behavior and does not certify mixed-mode play.

Floor Difficult Terrain applies at actual support contact, including landing;
writing `mode='flight'` cannot evade it. Clearance checks ceiling/support/wall
solids, full body volume, creature transit/endpoints and both diagonal corner
sweeps. Mere vertical boundary contact is legal. Unsupported actual Web/Entangle,
carrying/dragging, pits/liquids, unmeasured scenery and unknown identities refuse
explicitly. Source loss or current movement locks refuse voluntary routes.

`landing_reason` checks supported separation/clearance. `fall_plan` supplies a
same-column descent to actual support with exact drop, descent contacts and
landing overlaps, including dead or source-less admitted quartet actors. It
does not settle damage, Prone, Reaction or overlap/separation consequences.

## Registration schema audit and retained limitation

The retained `FLY_REGISTRATION_V2.schema.json` raw SHA-256 is
`72da3490d030b0d89f15063f5919c7068e21692955fc95cda34f0c75c83cfe59`.
All nine generated row properties, required fields, constants, closed-object
policy and bounds match this declared transport schema after removing schema
annotations. Locked Pydantic 2.13.4 nevertheless emits
`"$defs": {"JsonValue": {}}` from `FlyRegistration.model_json_schema()`.
The emitted JSON schema is therefore incomplete for recursive metadata; it must
not be presented as the exact declared transport schema.

Actual strict runtime validation accepted empty metadata, boolean values and
recursive JSON. Thirteen invalid metadata probes were refused: integer/boolean
outer keys, nested non-string keys, object/tuple/set values, nested tuple values,
and top-level/nested NaN, Infinity and negative Infinity. Six boolean-as-integer
probes for slot/rounds/DC and two numeric-concentration probes also refused.
Root reviewed these results and released unchanged production source with this
emission limitation recorded. No frozen packet, schema or test was weakened.

For any schema consumer, retain the reviewed transport definition below. This
is the exact structural content of the pinned supplemental schema; formatting
is compacted here. A later schema-export fix needs its own reviewed source/test
change and regenerated evidence.

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "FlyRegistration",
  "type": "object",
  "additionalProperties": false,
  "required": ["spell", "source", "side", "conditions", "concentration", "slot", "rounds", "dc", "metamagic"],
  "properties": {
    "spell": {"type": "string", "const": "fly"},
    "source": {"type": "string", "minLength": 1},
    "side": {"type": "string", "enum": ["player", "ai"]},
    "conditions": {"type": "array", "items": {"type": "string"}, "minItems": 0, "maxItems": 0},
    "concentration": {"type": "boolean", "const": true},
    "slot": {"type": "integer", "minimum": 3, "maximum": 9},
    "rounds": {"type": "integer", "minimum": 1, "maximum": 200},
    "dc": {"type": "integer", "minimum": 0},
    "metamagic": {"type": "object", "additionalProperties": {"$ref": "#/$defs/JsonValue"}}
  },
  "$defs": {
    "JsonValue": {
      "anyOf": [
        {"type": "null"},
        {"type": "boolean"},
        {"type": "integer"},
        {"type": "number"},
        {"type": "string"},
        {"type": "array", "items": {"$ref": "#/$defs/JsonValue"}},
        {"type": "object", "additionalProperties": {"$ref": "#/$defs/JsonValue"}}
      ]
    }
  }
}
```

## Verification and consumer handoff

The assigned worktree is
`tmp/blackmarsh-parallel/flight-frame`. Its production-focused command was:

```text
uv run --project engine-backend --locked python -m pytest -q engine-backend/tests/test_bm29a_flight_sources.py engine-backend/tests/test_bm29a_flight.py --basetemp tmp/flight-publication-focused-pytest
```

Result: **114 passed in 15.43 seconds**, using actual Game/arena/record objects
and explicit diagnostic Fly rows. These tests certify pure queries, not a cast
or an earned journey. The copy/schema/locator audit passed with all packet pins
preserved and production import resolution checked. Audit artifacts remain in
ignored `tmp/audit_flight_publication.py` and `tmp/flight-publication-audit.json`.

Root verification command:

```text
uv run --project engine-backend --locked --group qa python scripts/verify.py
```

Result: **Verification PASSED**, exit 0. Backend pytest completed with
**2,899 passed, 3 skipped in 1124.29 seconds**; all required reviewed-text,
candidate/schema, source/coverage/freeze, assets/decoding/mapping, catalog,
capability/inventory, agent-adapter, fresh route type, strict TypeScript,
zero-warning lint and frontend assertion checks passed. The isolated log is
`tmp/flight-publication-root-verify.log`. Eleven local Markdown links,
whitespace/NOTICE and the exact embedded supplemental schema passed review;
the seven staged files matched the allowlist and their audited Git blob bytes.
The final record edits affect documentation only; no Python source/test changed
after the successful implementation checks.

Publication completes only after the pushed commit's own Verify run reaches
`completed` / `success`. The publisher handoff supplies that exact SHA and run
URL, without reusing the base commit's result. Hosted browser cases remain
separate from personally inspected visual evidence and earned-player acceptance.

No player-visible consumer changed in this bounded publication. The publisher
did not use a browser, screenshot, map or service and claims no visual acceptance.
Root remains the sole visualizer owner. Hosted browser regressions are CI
regressions, not manual flight acceptance or BM32b journey proof.

Root still owns actual casting/paid source emission and replacement/expiry,
per-mode spend/Dash/feature awards, height intent and retained playback,
discovery/Opportunity Attacks, measured Web/contact/areas/sight, fall damage and
Reaction/Prone/overlap settlement, legal landing/stop-concentration controls,
quiet aftermath/time/persistence/restart and earned quartet acceptance. Current
source queries and fall plans do not supply these missing consumers. The
generated metadata schema-export limitation above also remains explicit.

The BM24 Champion/Draconic/Life/Thief quartet, botanical 0814 selection, earned
level-five route and connected optional arcs remain unchanged. This publication
does not modify shared dispatch/models/storage/status, root/campaign roadmaps,
manifests/frontend, retained BM23 saves or any evaluated source/import packet.
It does not complete G2/G3/BM29/BM32/BM33 or cancel remaining campaign scope.

Related records: [prompt](../../../prompts/2026-10-03-blackmarsh-flight-frame-publication.md),
[schema learning](../../../learnings/2026-10-03-blackmarsh-flight-frame-schema-export.md),
[parallel plan](PARALLEL_PLAN.md), [NOTICE](../../../NOTICE).

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
