# Fly registration: strict runtime and incomplete generated metadata schema

The bounded flight-frame publication audit compared the reviewed transport
schema with `FlyRegistration.model_json_schema()` under locked Pydantic 2.13.4.
All nine row properties/required keys, closed-object policy, constants and
bounds match after removing annotations. The generated `$defs.JsonValue` is
an empty object, while the reviewed transport schema explicitly defines
recursive JSON values. Generated-schema equivalence therefore does not pass.

This is an observed schema emission limitation; the publication audit did not
identify or patch an upstream internal cause. Actual strict runtime probes
accepted recursive JSON and boolean values, but refused integer/boolean and
nested non-string keys, objects, tuples (including nested tuples), sets and
top-level/nested NaN or either Infinity. Boolean slot/rounds/DC and numeric
concentration values also refused. Treat emitted-schema completeness and actual
runtime validation as separate claims.

Root reviewed the discrepancy and released unchanged production source with
the exact supplemental transport schema retained in the
[publication ledger](../docs/adventures/blackmarsh/BM29_FLIGHT_FRAME_PUBLICATION.md).
No frozen packet/schema or source test was weakened. Consumers that need a
transport schema must use the reviewed recursive definition, not the incomplete
generated definition. A source-level schema-export fix remains a separately
reviewed change with its own test/pin update.

Implementation provenance is the supplied BM25a/BM29a packet; Root reviewed and
released it. The `flight_frame_publication` agent authored this learning from
its own copy/schema/runtime audit. No independent model review by that publisher
is claimed. Pure-source/frame tests and metadata probes do not certify casting,
movement spending, persistence, visuals or earned player routes.

Mechanical source: Fly (p133), Concentration (p179), Combining Spell Effects
(p106), Speed (p188), and Flying/Fly Speed/Hover (pp182–183),
`rules/SRD_CC_v5.2.pdf`, raw SHA-256
`cf18e1f88a360646940b6fada63fd1bd04c1c02581ca668a9115c2f4577bf8aa`.
This learning records a validation/export issue, not a change to those rules.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
