# Schema-13 Integration Specification — K1 Factions & K3 Travel

Status: **Standalone Contract Ready for Sequential Integration** (10 December 2026).
Owners: `engine-backend/adventure/k1_factions.py`, `engine-backend/adventure/k3_travel.py`.
Consumers: **Blackmarsh — Rangers & Disputed Borders (`0407`/`0702`/`0912`/`1113` + Slice 2)**, **Atacyl's Legacy (`0918`/`1214`)**, and later campaign arcs (Raven, Vasan, Smoking Bay).

---

## 1. Design Guarantee

Both `k1_factions.py` and `k3_travel.py` are **100% framework-independent** Pydantic v2 modules (`extra="forbid"`). They hold zero imports from `campaign_state.py`, `district.py`, `district_w4.py`, `models.py`, or `map-visualizer/`.

During the sequential integration step (after Botanical Dwellings finishes and the shared-file lock releases), the integrator adds **~35 lines total** across four shared files to promote `CURRENT_SCHEMA` from `12` to `13` with zero loss of Schema 1–12 save compatibility.

---

## 2. Exact Shared-File Hooks (For Sequential Integration Only)

### Hook A — `engine-backend/adventure/district_state.py`
Subclass `State8` into `State9` and rebind `State = State9`:

```python
from adventure.k1_factions import FactionLedgerState
from adventure.k3_travel import TravelLedgerState

class State9(State8):
    k1_factions: FactionLedgerState = Field(default_factory=FactionLedgerState)
    k3_travel: TravelLedgerState = Field(default_factory=TravelLedgerState)

State = State9
```

### Hook B — `engine-backend/adventure/campaign_state.py`
1. Add migration constant and bump schema version:
   ```python
   RECORD_V12_TO_V13 = 'record-v12-to-v13'
   CURRENT_SCHEMA = 13
   ```
2. Define exact default payload helper:
   ```python
   def _schema13_state_defaults() -> dict:
       from adventure.k1_factions import FactionLedgerState
       from adventure.k3_travel import TravelLedgerState
       return {
           'k1_factions': FactionLedgerState().model_dump(mode='json'),
           'k3_travel': TravelLedgerState().model_dump(mode='json'),
       }
   ```
3. Add `_v12_to_v13(value)` (matching `_v5_to_v6` / `_v11_to_v12` strictness):
   ```python
   def _v12_to_v13(value):
       """Schema 13 adds K1 faction/knowledge/report ledger and K3 travel/clock/signal/camp ledger.

       Both current and precombat snapshots migrate atomically. Any Schema-12 save
       that already holds `k1_factions` or `k3_travel` is rejected as damaged.
       """
       defaults = _schema13_state_defaults()
       data = deepcopy(value)
       for _, snapshot in _states(data):
           state = snapshot['state']
           if defaults.keys() & state.keys():
               raise ValueError('invalid_v12_campaign_state')
           state.update(deepcopy(defaults))
       migrations = data.get('migrations')
       if type(migrations) is not list:
           raise ValueError('invalid_v12_campaign_record')
       return {**data, 'schema_version': 13, 'migrations': [*migrations, RECORD_V12_TO_V13]}
   ```
4. Chain `if value['schema_version'] == 12: value = _v12_to_v13(value)` in `migrate_record_payload(value)`.
5. Update `CampaignRecord.schema_version: Literal[13] = 13`.
6. In `validate_snapshot(snapshot, session)`:
   - Call `validate_faction_ledger(state.k1_factions, factions=..., declarations=...)` when the composed campaign registers K1 declarations.
   - Call `validate_travel_ledger(state.k3_travel, clock_specs=..., signal_specs=...)` when the composed campaign registers K3 declarations.

### Hook C — `engine-backend/adventure/district_services.py` & `district.py`
1. In `services.elapse(state, rounds, rng, ...)`:
   - If `state.k3_travel.clocks` or `state.k3_travel.signals` has active/lit entries, call `advance_clocks_and_signals(state.k3_travel, delta_rounds=rounds, new_current_round=state.elapsed_rounds, clock_specs=..., signal_specs=...)`.
   - Dormant (`hook_triggered`) clocks are skipped automatically.
2. In `district_w4.py` (when wiring `create_food_and_water` for Blackmarsh exploration):
   - Call `register_create_food_and_water(state.k3_travel, current_round=state.elapsed_rounds)` alongside the L3 slot spend so `k3_travel.consume_daily_provisions` immediately honors the 24-hour conjured food and water!
   - `Tiny Hut`, `Rope Trick`, `Alarm`, and `Goodberry` ALREADY write `district_shelter`, `district_alarm`, and `goodberries` into `Unit.spell_modifiers` — `k3_travel.inspect_party_camp_spells` reads them directly with **zero edits** to those handlers!
3. In `district_combat.py` (when starting combat with a pending `state.k3_travel.pending_approach`):
   - Pass `approach=pending.approach_direction`, `party_surprised=pending.party_surprised`, and `enemy_surprised=pending.enemy_surprised` into `deployment.py` / `GameSession`, then clear `state.k3_travel.pending_approach = None` on combat commit!

### Hook D — `engine-backend/campaign_packages.py` (Optional Package Registration)
- Register `blackmarsh_borders_slice1` as an optional sibling district alongside `blackmarsh_botanical` and `blackmarsh_atacyl`, with **no** `requires_completed` dependency on `0814` or `0918` (per Grill Q4).

---

## 3. Reuse Contract for Atacyl's Legacy (`0918`/`1214`)

Atacyl's Legacy can plug directly into Schema 13 without modifying `k1_factions.py` or `k3_travel.py`:
- **Factions:** Reuses `faction.bm.greywood_court`, `faction.bm.temple_thor`, `faction.bm.rangers`, and `faction.bm.jorvik` from `BLACKMARSH_FACTIONS`.
- **Epistemic Guard:** Reuses `rumor.bm.13` (`canonical_truth="false"`), guaranteeing Atacyl's survival rumor can only be `rumor_heard` or `refuted_false`, never `verified_true`.
- **Wilderness / Lake Travel & Camp:** Passes its own `TravelLegSpec` and `AwayClockSpec` dicts into `execute_travel_leg` and `resolve_wilderness_camp` while sharing the same `State.k3_travel` ledger.

---

## 4. Compatibility Verification Checklist (At Integration Time)

- [ ] Genuine Schema 1–12 autosaves and manual saves migrate cleanly to Schema 13 (`record-v12-to-v13`) with empty `k1_factions` / `k3_travel` defaults and identical pre-existing resources/clocks/flags.
- [ ] Damaged Schema-12 saves containing premature `k1_factions` or `k3_travel` keys are refused (`invalid_v12_campaign_state`), leaving original files untouched.
- [ ] `Snapshot.complete_snapshot` enforces all nested keys of `k1_factions` and `k3_travel` (no silent default refill on truncated saves).
- [ ] Legacy Drowned Mill and Hollowbeck `WorldSession` saves remain untouched and green.
