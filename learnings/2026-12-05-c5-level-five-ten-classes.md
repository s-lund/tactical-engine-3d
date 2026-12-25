# C5 Level 5 Ten-Class Implementation & Live Playtest Learnings

Date: 5 December 2026

## 1. `Unit.spell_modifiers` is strictly `dict[str, dict[str, Any]]`
- **Symptom:** Storing flat keys (e.g. `unit.spell_modifiers["haste_lethargic"] = True` or flat `steed_meta`) raised Pydantic `ValidationError` on `GameSession` state serialization.
- **Fix:** Always store nested dictionaries (e.g. `{"steed_meta": {...}}`, `{"memorize_spell": {"pending": True}}`) or use `unit.conditions` / `unit.timed_conditions` for boolean flags.

## 2. `STATUS_SPELLS` vs `_resolve_ability` dispatch
- **Symptom:** Adding C5 Level 3 spells to `STATUS_SPELLS` caused `game.py`'s generic status dispatcher to intercept casts before reaching `C5L3Mixin._resolve_c5_l3_ability`.
- **Fix:** Keep C5 Level 3 area spells in `AREA_SPELLS` (for ground aim preview), and route all C5 Level 3 spells and follow-ups through `_resolve_c5_l3_ability` without registering them in `STATUS_SPELLS`.

## 3. `tactical_checks` deepcopy replay invalidates pre-decision `Unit` references
- **Symptom:** After `DecideAction` resumed a suspended `choose()` spell (`Find Steed`, `Spirit Guardians`, `Bestow Curse`), local Python variables holding `Unit` instances fetched before `DecideAction` pointed to stale copies rather than `game.units[uid]`.
- **Fix:** Always re-fetch `game.units[uid]` after `DecideAction`, and register every `choose()`-using spell in `tactical_checks.py`'s `spell_choice` set plus `counterspell_ready` for Reaction gating.

## 4. `choose()` / `use()` decision `kind` drives `CombatDecision.tsx` icon URLs
- **Symptom:** Live Playwright playtest against `?check=c5` passed all gameplay assertions but caught two HTTP 404 console errors (`c5_spirit_guardians_type.png` and `c5_find_steed_type.png`).
- **Root cause:** `feature_choices.choose()` sets `AwaitCheck.kind = key`, which maps to `PendingDecision.icon`, and `CombatDecision.tsx` passes `decision.icon` directly to `iconForAbility(...)`.
- **Fix:** Pass exact bound `ABILITY_ICONS` keys (`"spirit_guardians"`, `"find_steed"`, `"counterspell"`, `"protection_from_energy"`, `"bestow_curse"`, `"font_of_inspiration"`, `"wild_resurgence"`) as the `key` argument to `choose()` / `use()` so every modal renders its real hand-painted icon with zero 404s.

## 5. `place_c5_demo` relies on `reset_sandbox()` already run by `main.py`
- **Symptom:** First live Playwright load of `?check=c5` hit HTTP 500 (`AttributeError: 'GameSession' object has no attribute 'place_sandbox_units'`).
- **Fix:** `main.py` already calls `reset_sandbox()` prior to `place_ability_demo(stem)`. Set `self.show_deployment_zone = False` in `place_c5_demo()` and added a unit regression test (`test_c5_demo_arena_initializes_four_level_five_heroes`).
