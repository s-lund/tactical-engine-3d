# Arena-only unit fields must not reach durable party state

**Context:** BM12 added two arena-only `Unit` fields, `stat_block` (exact SRD
creature) and `species_id` (so Ghoul Claw can spare elves). Both are declared
`Field(exclude=True)` so campaign snapshots never contain them and no record
migration is needed.

**Symptom:** the full suite failed two BM06 campaign tests
(`test_synthetic_defeat_restart_and_explicit_recovery`, the real combat
aftermath test): after a fight, the live session state differed from the same
record resumed from disk.

**Root cause:** `collect_aftermath` stores `durable_copy(arena_unit)` for every
hero. `model_copy` keeps excluded fields, so the hero carried `species_id='human'`
in memory while the serialized snapshot (which excludes it) resumed with `''`.
Pydantic equality compares all fields, including excluded ones.

**Fix:** `adventure/resources.py:durable_copy` clears both arena-only fields.
`build_arena` sets them again for each new arena.

**Rule:** an excluded field is invisible on disk but not in memory. Clear
arena-only identities wherever an arena unit becomes durable, and compare the
live state with a disk round trip in tests.

**Related:** the new cross-catalog speaker check first flagged the narrator.
Narrator profiles are per-work voice direction; only copied character profiles
must stay identical.
