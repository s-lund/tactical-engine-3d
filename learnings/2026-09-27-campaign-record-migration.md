# Campaign records need explicit migrations for every new persisted field

**Context:** BM11 (multi-package campaigns) added one state field,
`campaign_facts`, to the district runtime state.

**Symptom (found before shipping):** BM06's `Snapshot` validator deliberately
rejects any payload whose nested keys differ from the normalized model
(`incomplete_campaign_snapshot`), so a missing ledger field can never default to
fresh loot. Adding *any* field to `district_state.State`, `models.ItemStack` or
`models.Unit` therefore makes every stored BM06/BM08 autosave unreadable. The
same addition breaks named exploration saves a second way: their integrity digest
hashes the whole state dump, so the new key changes the digest and the save is
reported as "does not match the current engine".

**Fix:** a versioned payload migration (`campaign_state.migrate_record_payload`,
marker `record-v1-to-v2`) moves the old flat package pin into `packages[0]` and
inserts exactly the fields the new schema introduced, then the normal complete
check runs. A v1 payload that already contains a later field is treated as
damage. Manual saves carry a digest version: version 1 hashes the schema-1 state
shape (dropping only migrated fields that still hold their migrated value).

**Rule:** before adding a field to any model reachable from a campaign snapshot,
bump the record schema and extend the migration with that exact field, and test
against genuine payloads from the previous engine (BM11 keeps them in
`engine-backend/tests/fixtures/bm10_legacy_saves.json`). Never loosen the
completeness check to "fill defaults".

**Related finding:** the candidate contract freezes hash `gear.py`,
`srd/sheets.py`, `srd/equipment.py` and `srd/checks.py`. Engine work for later
contract versions must live in new modules consumed only by that version.
