# A new persistent hero field needs a record migration

Date: 1 October 2026 (BM20).

## Symptom

Adding `hp_max_reduction` (default 0) to `Unit` and `CharacterRecord` made every
stored campaign record, including the genuine BM15 fixtures, fail to load with
`incomplete_campaign_snapshot`.

## Root cause

`adventure/campaign_state.Snapshot.complete_snapshot` compares the stored state
with its own normalized dump key by key. A missing field is treated as damage,
never filled with a default (so a missing `collected` flag cannot refill loot).
Any new field on a model inside the snapshot therefore changes the record
schema. Manual-save digests hash the same state shape.

## Fix

Record schema 4 adds an explicit `record-v3-to-v4` step that writes
`hp_max_reduction: 0` on every party record and unit in the snapshot and the
precombat checkpoint, and refuses a schema-3 payload that already has the
field. Manual saves gained digest version 4; `_legacy_shape` drops the field
when verifying older saves. Reading a record still writes nothing; the first
commit stores schema 4.

## Lesson

Before adding a field to `Unit`, `CharacterRecord` or `district_state.State`,
plan the record migration and digest version with it, and run the genuine
BM10/BM11/BM15 save fixtures. Tests that assert a schema version or the
migration list change with it.
