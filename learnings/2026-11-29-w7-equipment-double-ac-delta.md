# W7 equipment: double AC delta on lazy `_resource_units()` initialization

**Date:** 29 November 2026
**Affected file:** `engine-backend/adventure/equipment.py` (`EquipmentWorld._gear_action`)

## Symptom
Equipping `Chain Mail` (AC 16) onto a newly created Wizard (base AC 12, DEX 14) on the very first equipment action of a `WorldSession` produced `unit.armor_class == 20` instead of `16`.

## Root cause
In `_gear_action`, `record.equipped` was overwritten with `candidate.equipped` **before** fetching `unit = self._resource_units().get(slot.id)`:
1. Because `self.resource_units` had not been lazily populated yet, `_resource_units()` built `unit` from the already-mutated `record` (so `unit.armor_class` was already `16`).
2. Immediately afterward, `gear.apply_stats(record, unit, previous)` (frozen in `gear.py`) computed `delta = armor_class(record) - armor_class(previous) = 16 - 12 = +4` and set `fresh.armor_class = unit.armor_class + delta = 16 + 4 = 20`.

## Fix
Fetch `unit = self.game.units.get(slot.id) if self.mode == 'combat' else self._resource_units().get(slot.id)` **before** assigning `record.equipped, record.carried = candidate.equipped, candidate.carried`, then apply `gear.apply_stats(record, unit, previous)` and `w7_equipment.sync_unit_armor_state(record, unit)`.

## Verification
Regression-tested in `engine-backend/tests/test_w7_remaining_rules.py::test_untrained_armor_blocks_combat_and_exploration_spells_and_penalizes_str_dex_d20` (asserts `unit.armor_class == 16`, speed `20`, and exact restoration on doff/reload).
