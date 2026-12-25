# Candidate v4: route-end trap access and mirrored trap actions

Version 4 (BM17) extends v3 through strict Pydantic types. It uses
`schema_version: 4`, `profile: authored-district-v4`. The v1/v2/v3 schema,
validator and composition files are unchanged. The current composition adapter
dispatches v4 validation. The complete exported `v4.schema.json` lists the
allowed fields.

v4 exists so that a registered package can be corrected by a recorded erratum
without a new import trial. Its first user is `blackmarsh_undercastle@3`
([erratum](adventures/blackmarsh/undercastle-r3/ERRATUM.md)).

| New field | Meaning and consumer |
| --- | --- |
| Trap `access` | `own_location` (default) or `route_ends`. Only a route trap may use `route_ends`. Search and disarm are then also available from the other end of its route. The trap's numbers, trigger, reset, warning and single state record are unchanged. |
| Action `mirror_of` | An own-location search/disarm action of one `route_ends` trap. The mirror stands at the other end of that trap's route and repeats its original exactly (requirements, duration, confirmation, trigger, resolution, effects and result messages). Only `id`, `evidence`, `location` and `label` differ. The label must be approved `label` text. |
| Scene `mirror_of` | A scene without speaker, greeting or talk transitions whose actions all have mirrors. The mirror stands where those mirrors stand, lists exactly their mirrors in order, and repeats everything else. Each mirror action appears in exactly one mirror scene. |
| `text_supplements` | Names of reviewed supplements in `content/text/supplements/`. A supplement is a catalog file whose `id` is the package's `text_catalog`. Its assets are reviewed and fingerprinted as members of that catalog. It may add assets and identical or new speaker profiles, and may never replace a base asset ([loader](../engine-backend/adventure/text_supplements.py)). The base catalog file stays byte-identical. |

## Validation

1. The **v3 projection** omits every mirror and the v4-only fields and must pass
   the complete, unchanged v3 validation, including the frozen rule that trap
   search and disarm are local. So anything that is not a declared mirror is
   still refused away from the trap.
2. Each mirror must satisfy the rules above
   ([validator](../engine-backend/adventure/candidate_v4_validation.py)). A
   mirror therefore cannot introduce a rule, cost, effect or requirement that
   v3 has not already accepted at the trap's own location.

Runtime: `district_devices.trap_accessible` admits a search or disarm at the
trap's location, or at either route end for `route_ends`. For every v2/v3 trap
the rule stays the trap's own location.

Run `scripts/adventure_candidates_v4.py validate PATH` through the backend
Python environment. A successful validation checks standalone semantics and
composition with the pinned opening. It does not certify solvability, source
fidelity or player acceptance.

Package upgrades for existing saves are a campaign migration, not part of this
format: see [BM17](adventures/blackmarsh/BM17_UPGRADE.md).
