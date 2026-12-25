# Candidate v3: explicit document and presentation policies

Version 3 extends the v2 district format through strict Pydantic types. It uses
`schema_version: 3`, `profile: authored-district-v3`. The v1/v2 schema, validator
and composition files remain byte-identical. The current composition adapter
dispatches v3 validation and retains the original ownership and reference checks.

The frozen revision-2 and revision-3 authoring guides remain background guidance;
the revision-4 guide overrides their first-time-line and automatic-loot patterns.
Use the complete exported `v3.schema.json` for the actual allowed fields.

| New field | Meaning and consumer |
| --- | --- |
| Document `available_when`, `portable` | Explicit acquisition/read eligibility; portable documents can be listed and read anywhere in exploration. Conditions are evaluated by the backend, including save validation. The own location remains a provenance anchor. |
| Action `navigation` | `dismiss`, `return_root`, or `document` with an own document ID. Only a free, repeatable, unconfirmed player action with fixed empty result is allowed. Typed navigation cannot be overridden by integration bindings. |
| Scene `greeting` | `seen_flag` and reviewed dialogue `text`. On the first conversation while this scene is eligible, emit the line and set the own initially-false flag atomically. The flag is dedicated to this consumer and cannot appear in authored conditions/effects. Scene content/choice validity still applies. |
| Result-message `when: {op: trap_status, trap: ..., state: disarmed}` | Distinguish successful disarm from armed or triggered/inert. This predicate is allowed only directly in result-message selectors, not general prerequisites or nested conditions. |
| Item source `visible_when` | Backend source-list eligibility while available at its location. Carried sources remain visible. Action pickup prerequisites are still required. |
| Shop `buys_scope` | Required `stock` or `priced_equipment`. Stock bundles map to their component item for resale; all existing price, magic, equipped and zero-price exclusions still apply. |
| Accept defeat `scope` | Required `package` or `campaign`. One joined package may provide campaign scope, covering earlier encounters in that campaign. The existing all-zero-HP predicate and checkpoint recovery remain authoritative. |

Containers with `contents_policy: take_action` now have an ordinary backend
`collect_container` intent and a contents projection. Opening commits independently
of capacity; collecting all contents is optional, selected-hero, once-only and
atomic. The projection and intent require the box to be open, here and lit when
declared. No extra authored action or invented choice label is necessary.

The player API accepts `read_document` and `collect_container`. This is backend
support; controls, art, registration and normal-player journeys are separate gates.
No automatic conversion or repinning of existing district saves is implied.

Run `scripts/adventure_candidates_v3.py validate PATH --input-freeze FREEZE
--contract-freeze FREEZE` through the backend Python environment. A successful
validation checks standalone semantics and composition with the pinned opening.
It does not certify complete solvability, source fidelity or player acceptance.
