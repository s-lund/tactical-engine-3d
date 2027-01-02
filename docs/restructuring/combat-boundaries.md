# Combat Boundaries & `GameSession` MRO Inventory (R6 · C1)

This document maps the actual runtime Method Resolution Order (MRO) of `GameSession` in `engine-backend/game.py`, inventories every multi-class method override across action dispatch (`apply`), state projection (`to_state`), targeting/movement/flight, playback queue management, damage/death lifecycle, and ability resolution, and publishes the deterministic C1 characterization trace comparison commands for C2–C5.

> **Authority:** Captured directly from `GameSession.__mro__` on the post-gate baseline (`ticket/TKT-10`). Do not edit runtime behavior in C1; C2–C5 use this inventory and the golden traces in `engine-backend/tests/fixtures/combat_traces/` to retire overrides incrementally with zero behavioral drift.

---

## 1. Complete `GameSession` MRO (52 entries)

`GameSession` (`engine-backend/game.py:5619`) composes 23 outer mixins in front of `_GameSessionBase`, which in turn inherits from 25 base mixins (`DemoSetupMixin` also brings in `VisualFixturesMixin`).

| Index | Class | Module | File | Layer |
| ---: | --- | --- | --- | --- |
| 0 | `GameSession` | `game` | `engine-backend/game.py` | Public entry point |
| 1 | `QuietMovementGameMixin` | `game_botanical_quiet_movement` | `engine-backend/game_botanical_quiet_movement.py` | Outer mixin (measured quiet movement) |
| 2 | `BotanicalSupportFlightMixin` | `game_botanical_support_flight` | `engine-backend/game_botanical_support_flight.py` | Outer mixin (measured support flight + rollback) |
| 3 | `BotanicalSupportActionMixin` | `game_botanical_support_actions` | `engine-backend/game_botanical_support_actions.py` | Outer mixin (measured support actions/views) |
| 4 | `BotanicalSceneRuntimeMixin` | `game_botanical_scene_runtime` | `engine-backend/game_botanical_scene_runtime.py` | Outer mixin (measured scene consumer guard) |
| 5 | `BotanicalFireballVolumeMixin` | `game_botanical_fireball_volume` | `engine-backend/game_botanical_fireball_volume.py` | Outer mixin (measured 3D fireball volume) |
| 6 | `AuthoredObjectAttackMixin` | `game_authored_object_attack` | `engine-backend/game_authored_object_attack.py` | Outer mixin (authored objects & burning) |
| 7 | `MonsterWebMixin` | `game_monster_web` | `engine-backend/game_monster_web.py` | Outer mixin (native monster webs) |
| 8 | `WaveBMixin` | `game_wave_b` | `engine-backend/game_wave_b.py` | Outer mixin (Wave B abilities) |
| 9 | `WaveCMixin` | `game_wave_c` | `engine-backend/game_wave_c.py` | Outer mixin (Wave C abilities) |
| 10 | `WaveDMixin` | `game_wave_d` | `engine-backend/game_wave_d.py` | Outer mixin (Wave D abilities) |
| 11 | `WaveD2Mixin` | `game_wave_d2` | `engine-backend/game_wave_d2.py` | Outer mixin (Wave D2 enablement/abilities) |
| 12 | `W4UtilityMixin` | `game_w4` | `engine-backend/game_w4.py` | Outer mixin (W4 utility spells) |
| 13 | `C5L3Mixin` | `game_c5_l3` | `engine-backend/game_c5_l3.py` | Outer mixin (L3 spells) |
| 14 | `C5L3RemainingMixin` | `game_c5_l3_remaining` | `engine-backend/game_c5_l3_remaining.py` | Outer mixin (remaining L3 spells) |
| 15 | `C5L4L6Mixin` | `game_c5_l4_l6` | `engine-backend/game_c5_l4_l6.py` | Outer mixin (L4–L6 spells) |
| 16 | `C5L6To12ClassMixin` | `game_c5_l6_12_classes` | `engine-backend/game_c5_l6_12_classes.py` | Outer mixin (L6–L12 class features) |
| 17 | `C5SpeciesMixin` | `game_c5_species` | `engine-backend/game_c5_species.py` | Outer mixin (species traits) |
| 18 | `C5MonkMixin` | `game_c5_monk` | `engine-backend/game_c5_monk.py` | Outer mixin (Monk features) |
| 19 | `C5WarlockMixin` | `game_c5_warlock` | `engine-backend/game_c5_warlock.py` | Outer mixin (Warlock features) |
| 20 | `C5ScrollMixin` | `game_c5_scrolls` | `engine-backend/game_c5_scrolls.py` | Outer mixin (spell scrolls) |
| 21 | `EpicBoonMixin` | `game_epic_boons` | `engine-backend/game_epic_boons.py` | Outer mixin (L19+ Epic Boon feats: Blink Steps, Merge with Shadows) |
| 22 | `C5Tier4Mixin` | `game_c5_tier4` | `engine-backend/game_c5_tier4.py` | Outer mixin (L13–L20 Tier 4 class/subclass features & L7–L9 spell helpers) |
| 23 | `SmokingBayCombatMixin` | `game_smoking_bay` | `engine-backend/game_smoking_bay.py` | Outer mixin (Smoking Bay underwater/regional) |
| 24 | `_GameSessionBase` | `game` | `engine-backend/game.py` | Core combat session base |
| 23 | `C5FireballMixin` | `game_c5_fireball` | `engine-backend/game_c5_fireball.py` | Base mixin (grid Fireball) |
| 24 | `C5RevivifyMixin` | `game_c5_revivify` | `engine-backend/game_c5_revivify.py` | Base mixin (Revivify) |
| 25 | `C5FlightMixin` | `game_c5_flight` | `engine-backend/game_c5_flight.py` | Base mixin (3D flight movement & falls) |
| 26 | `C5FearMixin` | `game_c5_fear` | `engine-backend/game_c5_fear.py` | Base mixin (Fear) |
| 27 | `C5RogueMixin` | `game_c5_rogue` | `engine-backend/game_c5_rogue.py` | Base mixin (Rogue / Sneak Attack) |
| 28 | `C5AidMixin` | `game_c5_aid` | `engine-backend/game_c5_aid.py` | Base mixin (Aid) |
| 29 | `C5SpellMixin` | `game_c5_spells` | `engine-backend/game_c5_spells.py` | Base mixin (C5 spell helpers) |
| 30 | `C5SlotMixin` | `game_c5_slots` | `engine-backend/game_c5_slots.py` | Base mixin (spell slot accounting) |
| 31 | `C5CasterMixin` | `game_c5_casters` | `engine-backend/game_c5_casters.py` | Base mixin (caster dispatch) |
| 32 | `BotanicalNavigationMixin` | `game_botanical_navigation` | `engine-backend/game_botanical_navigation.py` | Base mixin (measured navigation fallback) |
| 33 | `C5ActionMixin` | `game_c5_actions` | `engine-backend/game_c5_actions.py` | Base mixin (enablement, feature moves, attack budget) |
| 34 | `MonsterMixin` | `game_monsters` | `engine-backend/game_monsters.py` | Base mixin (monster AI & block events) |
| 35 | `FocusedSpellMixin` | `game_focused_spells` | `engine-backend/game_focused_spells.py` | Base mixin (Command, Alter Self) |
| 36 | `C1SupportMixin` | `game_c1_support` | `engine-backend/game_c1_support.py` | Base mixin (C1 support abilities) |
| 37 | `ChromaticMixin` | `game_chromatic` | `engine-backend/game_chromatic.py` | Base mixin (Chromatic Orb) |
| 38 | `WebMixin` | `game_web` | `engine-backend/game_web.py` | Base mixin (Web spell & ignition) |
| 39 | `ReactionMixin` | `game_reactions` | `engine-backend/game_reactions.py` | Base mixin (reactions & OA) |
| 40 | `VisibilityMixin` | `game_visibility` | `engine-backend/game_visibility.py` | Base mixin (sight & discovery) |
| 41 | `DecisionMixin` | `game_decisions` | `engine-backend/game_decisions.py` | Base mixin (pending decisions) |
| 42 | `InitiativeMixin` | `game_initiative` | `engine-backend/game_initiative.py` | Base mixin (initiative & ties) |
| 43 | `DeploymentMixin` | `game_deployment` | `engine-backend/game_deployment.py` | Base mixin (pre-combat deployment) |
| 44 | `PlaybackQueueMixin` | `game_playback` | `engine-backend/game_playback.py` | Base mixin (playback queue) |
| 45 | `DemoSetupMixin` | `game_demos` | `engine-backend/game_demos.py` | Base mixin (demo scenarios) |
| 46 | `VisualFixturesMixin` | `game_visual_fixtures` | `engine-backend/game_visual_fixtures.py` | Inherited via `DemoSetupMixin` |
| 47 | `L2AbilityMixin` | `game_l2` | `engine-backend/game_l2.py` | Base mixin (level-2 abilities) |
| 48 | `StatusAbilityMixin` | `game_status` | `engine-backend/game_status.py` | Base mixin (status & area spells) |
| 49 | `object` | `builtins` | — | Python root |

### Subclasses in `engine-backend/`

No production runtime module subclasses `GameSession`; all runtime combat (sandbox, district, regional, measured) instantiates `GameSession` directly. Test suites define 11 subclasses that prepend mixins or helpers in front of `GameSession` (C2–C5 must preserve compatibility with these):

- `AidGame(C5AidMixin, GameSession)` (`tests/test_bm28_aid_consumers.py:26`)
- `PreparedGame(C5FearMixin, GameSession)` (`tests/test_bm28_fear_consumers.py:35`)
- `PreparedGame(C5FireballMixin, GameSession)` (`tests/test_bm28_fireball_consumers.py:30`)
- `PreparedGame(MonsterWebMixin, GameSession)` (`tests/test_bm29_monster_web.py:26`)
- `PreparedGame(AuthoredObjectAttackMixin, GameSession)` and `PreparedGame(AuthoredObjectAttackMixin, MonsterWebMixin, GameSession)` (`tests/test_bm29_object_attack_round.py:30,33`)
- `L3RemainingGame(GameSession)` (`tests/test_c5_l3_remaining.py:69`)
- `L4L6GameSession(GameSession)` (`tests/test_c5_l4_l6_spells.py:58`)
- `L6To12Game(GameSession)` (`tests/test_c5_l6_12_classes.py:59`)
- `LegacyRehearsalSession(GameSession)` (`tests/test_legacy_combat_rehearsal.py:46`)
- `RavenRehearsalSession(GameSession)` (`tests/test_raven_integration_contracts.py:108`)

---

## 2. Complete Override Inventory (52 Multi-Class Methods)

Every method defined on two or more classes in `GameSession.__mro__` is listed below in exact resolution order (outermost to innermost), grouped by the C2–C5 extraction boundary that owns it.

### 2.1 Action Dispatch & State Projection (`C2`)

#### `apply` (1 active definition + 5 dispatch interceptors + `@optional_checks`)

All 5 outer mixin `apply` overrides (`BotanicalSupportFlightMixin`, `BotanicalSupportActionMixin`, `BotanicalSceneRuntimeMixin`, `AuthoredObjectAttackMixin`, `MonsterWebMixin`) are retired in C2a/C2b and replaced by `game_action_dispatch.INTERCEPTOR_HOOKS`, executed outer-to-inner before `@optional_checks` and `validate_combat_action`:

| Order | Class | Location | Mechanism | Responsibility |
| --- | --- | --- | --- | --- |
| `[2]` | `BotanicalSupportFlightMixin` | `game_botanical_support_flight.py:316` | `_intercept_botanical_support_flight_action` | Deep-copies/restores pre-action owners on escaped `settle_move` failure for `PendingFlightMove` in measured scenes. |
| `[3]` | `BotanicalSupportActionMixin` | `game_botanical_support_actions.py:902` | `_intercept_botanical_support_action` | Rejects mutation during read-only body observation; enters `support_action_scope(self)` when measured support is active. |
| `[4]` | `BotanicalSceneRuntimeMixin` | `game_botanical_scene_runtime.py:306` | `_intercept_botanical_scene_runtime_action` | Enforces `_require_supported_action_consumer()` before inner ground-only handlers run in measured scenes. |
| `[6]` | `AuthoredObjectAttackMixin` | `game_authored_object_attack.py:187` | `_intercept_authored_object_action` | Validates measured objects, binds `_object_work` contextvar + burning work RNG, snapshots/restores `authored_objects`/`containers` on `_tactical_resume` or exception. |
| `[7]` | `MonsterWebMixin` | `game_monster_web.py:84` | `_intercept_monster_web_action` | Binds `_transaction_owner` contextvar + `Work.rng`, snapshots/restores `monster_webs`/`web_aftermath_positions` on `_tactical_resume` or exception. |
| `[22]` | `_GameSessionBase` | `game.py:866` → `game_action_dispatch.dispatch_combat_action` (wrapped by `@optional_checks` in `tactical_checks.py`) | `apply` | Single public `apply` entry point: invokes `INTERCEPTOR_HOOKS`, then `@optional_checks` speculative replay (`AwaitCheck` / `_tactical_resume` rollback), then `validate_combat_action` and single-owner route execution across all `GameAction` variants. |

Remaining `GameSession` overrides in the `C2` boundary (`to_state` across `[3]`, `[4]`, `[5]`, `[6]`, `[22]`, and `_require_supported_action_consumer` across `[3]`, `[4]`) remain active as inventoried below.

#### `to_state` (5 definitions)

| Order | Class | Location | Calls `super()` | Responsibility |
| --- | --- | --- | --- | --- |
| `[3]` | `BotanicalSupportActionMixin` | `game_botanical_support_actions.py:908` | Yes | Wraps state projection in `support_action_scope(self)` when measured support is active. |
| `[4]` | `BotanicalSceneRuntimeMixin` | `game_botanical_scene_runtime.py:312` | Yes | Enforces `_require_supported_action_consumer()` before projection. |
| `[5]` | `BotanicalFireballVolumeMixin` | `game_botanical_fireball_volume.py:381` | Yes | Attaches/validates measured 3D fireball aim/volume views. |
| `[6]` | `AuthoredObjectAttackMixin` | `game_authored_object_attack.py:178` | Yes | Enters `measured_object_view_scope(self)` and validates measured object records. |
| `[22]` | `_GameSessionBase` | `game.py:692` | No | Projects full `GameState` wire model (units, visibility, targeting lists, actions, playback queue, pending decision, log). |

#### `_require_supported_action_consumer` (2 definitions)

| Order | Class | Location | Calls `super()` |
| --- | --- | --- | --- |
| `[3]` | `BotanicalSupportActionMixin` | `game_botanical_support_actions.py:894` | Yes |
| `[4]` | `BotanicalSceneRuntimeMixin` | `game_botanical_scene_runtime.py:297` | No |

---

### 2.2 Playback Queue Validation & Advancement (`C2` / `C3`)

| Method | Override Chain (MRO Order) | Locations | Notes |
| --- | --- | --- | --- |
| `_enqueue` | `[5]` `BotanicalFireballVolumeMixin` → `[44]` `PlaybackQueueMixin` | `game_botanical_fireball_volume.py:360`, `game_playback.py:157` | Freezes measured fireball playback fields before base enqueue. |
| `_advance_queue` | `[1]` `QuietMovementGameMixin` → `[22]` `_GameSessionBase` | `game_botanical_quiet_movement.py:974`, `game.py:1807` | Quiet-movement measured queue advance wraps core queue advance. |
| `_validate_queued_walk` | `[1]` `QuietMovementGameMixin` → `[2]` `BotanicalSupportFlightMixin` → `[3]` `BotanicalSupportActionMixin` → `[44]` `PlaybackQueueMixin` | `game_botanical_quiet_movement.py:944`, `game_botanical_support_flight.py:458`, `game_botanical_support_actions.py:1074`, `game_playback.py:64` | Four-layer walk validation chain; all outer layers delegate via `super()`. |
| `_validate_queued_flight` | `[2]` `BotanicalSupportFlightMixin` → `[3]` `BotanicalSupportActionMixin` → `[25]` `C5FlightMixin` | `game_botanical_support_flight.py:466`, `game_botanical_support_actions.py:981`, `game_c5_flight.py:422` | Three-layer flight queue validation chain. |

---

### 2.3 Targeting, Visibility, Movement & Flight (`C3`)

> **C3b extraction:** Core movement reachability, occupancy layers, walk cost calculation, OA/web event segmentation, player/AI/reaction route planning, quiet movement prefix/destination planning (`game_botanical_quiet_movement.py`), support-top egress planning (`game_botanical_support_actions.py`), and measured flight prefix/discovery/event/cancel helpers (`game_botanical_support_flight.py`) are extracted into `engine-backend/game_movement.py` (zero top-level `game`/`game_*` imports). Duplicated `_format_squares`/`_move_info`, inline `replace(self.grid, ...)` builders, duplicated `fear_approach_prefix` filters, duplicated support-top `NEIGHBOR_STEPS` egress loops, duplicated `_visible` vs `_visible_observed` body, duplicated flight award-allowance math, and duplicated OA/web-entry filters were retired onto `game_movement.py`.

| Method | Override Chain (MRO Order) | Locations |
| --- | --- | --- |
| `_targeting_lists` | `[1]` `QuietMovementGameMixin` → `[3]` `BotanicalSupportActionMixin` → `[22]` `_GameSessionBase` → `game_targeting.project_targeting_lists` (`AuthoredObjectAttackMixin._targeting_lists` retired in C3a; shared object strike predicate `game_targeting.object_strike_legal` used by both preview and `_attack`) | `game_botanical_quiet_movement.py:957`, `game_botanical_support_actions.py:917`, `game.py`, `game_targeting.py` |
| `_visibility` | `[1]` `QuietMovementGameMixin` → `[40]` `VisibilityMixin` → `game_visibility.compute_visibility` | `game_botanical_quiet_movement.py:952`, `game_visibility.py` |
| `_combat_actions` | `[1]` `QuietMovementGameMixin` → `[22]` `_GameSessionBase` | `game_botanical_quiet_movement.py:960`, `game.py:2827` |
| `_move` | `[3]` `BotanicalSupportActionMixin` (`game_movement.plan_support_top_move`) → `[22]` `_GameSessionBase` (`game_movement.plan_player_move`) | `game_botanical_support_actions.py`, `game.py`, `game_movement.py` |
| `_apply_walk` | `[3]` `BotanicalSupportActionMixin` → `[22]` `_GameSessionBase` (`game_movement.compute_walk_cost`) | `game_botanical_support_actions.py`, `game.py`, `game_movement.py` |
| `_walk_events_with_oa` | `[3]` `BotanicalSupportActionMixin` → `[22]` `_GameSessionBase` (`game_movement.walk_events_with_oa`) | `game_botanical_support_actions.py`, `game.py`, `game_movement.py` |
| `_walk_path_cost` | `[3]` `BotanicalSupportActionMixin` (`game_movement.support_top_walk_cost`) → `[33]` `C5ActionMixin` | `game_botanical_support_actions.py`, `game_c5_actions.py`, `game_movement.py` |
| `_legal_walk_prefix` | `[3]` `BotanicalSupportActionMixin` (`game_movement.support_top_legal_prefix` / `native_ground_legal_prefix`) → `[33]` `C5ActionMixin` | `game_botanical_support_actions.py`, `game_c5_actions.py`, `game_movement.py` |
| `_discovery_path` | `[3]` `BotanicalSupportActionMixin` → `[40]` `VisibilityMixin` | `game_botanical_support_actions.py:1092`, `game_visibility.py:51` |
| `_split_web_moves` | `[3]` `BotanicalSupportActionMixin` (`game_movement.split_events_on_web_entry`) → `[38]` `WebMixin` | `game_botanical_support_actions.py`, `game_web.py:93`, `game_movement.py` |
| `_botanical_paths` | `[3]` `BotanicalSupportActionMixin` (`game_movement.support_top_paths`) → `[32]` `BotanicalNavigationMixin` | `game_botanical_support_actions.py`, `game_botanical_navigation.py:12`, `game_movement.py` |
| `_botanical_chase` | `[3]` `BotanicalSupportActionMixin` → `[32]` `BotanicalNavigationMixin` | `game_botanical_support_actions.py:1144`, `game_botanical_navigation.py:22` |
| `_botanical_opportunity_hits` | `[3]` `BotanicalSupportActionMixin` (`game_movement.leaving_reach_opportunity_observers`) → `[32]` `BotanicalNavigationMixin` | `game_botanical_support_actions.py`, `game_botanical_navigation.py:42`, `game_movement.py` |
| `_feature_move_paths` | `[25]` `C5FlightMixin` → `[33]` `C5ActionMixin` | `game_c5_flight.py:249`, `game_c5_actions.py:153` |
| `_offer_feature_move` | `[25]` `C5FlightMixin` → `[33]` `C5ActionMixin` | `game_c5_flight.py:260`, `game_c5_actions.py:210` |
| `_use_feature_move` | `[25]` `C5FlightMixin` → `[33]` `C5ActionMixin` | `game_c5_flight.py:281`, `game_c5_actions.py:226` |
| `_flight_routes` | `[2]` `BotanicalSupportFlightMixin` → `[3]` `BotanicalSupportActionMixin` → `[25]` `C5FlightMixin` | `game_botanical_support_flight.py:447`, `game_botanical_support_actions.py:971`, `game_c5_flight.py:239` |
| `_flight_events` | `[2]` `BotanicalSupportFlightMixin` (`game_movement.plan_flight_events`) → `[3]` `BotanicalSupportActionMixin` → `[25]` `C5FlightMixin` | `game_botanical_support_flight.py`, `game_botanical_support_actions.py`, `game_c5_flight.py:378`, `game_movement.py` |
| `_flight_move_views` | `[1]` `QuietMovementGameMixin` → `[25]` `C5FlightMixin` | `game_botanical_quiet_movement.py:963`, `game_c5_flight.py:300` |
| `_flight_discovery_route` | `[2]` `BotanicalSupportFlightMixin` (`game_movement.plan_flight_discovery_route`) → `[25]` `C5FlightMixin` | `game_botanical_support_flight.py`, `game_c5_flight.py:355`, `game_movement.py` |
| `_cancel_flight` | `[2]` `BotanicalSupportFlightMixin` (`game_movement.resolve_flight_cancel_waypoint`) → `[25]` `C5FlightMixin` | `game_botanical_support_flight.py`, `game_c5_flight.py:463`, `game_movement.py` |
| `_settle_flight_move` | `[2]` `BotanicalSupportFlightMixin` → `[25]` `C5FlightMixin` | `game_botanical_support_flight.py:556`, `game_c5_flight.py:442` |
| `_settle_lost_flight` | `[4]` `BotanicalSceneRuntimeMixin` → `[25]` `C5FlightMixin` | `game_botanical_scene_runtime.py:317`, `game_c5_flight.py:534` |
| `_settle_fall_plan` | `[4]` `BotanicalSceneRuntimeMixin` → `[25]` `C5FlightMixin` | `game_botanical_scene_runtime.py:320`, `game_c5_flight.py:565` |
| `_settle_object_support_loss` | `[3]` `BotanicalSupportActionMixin` → `[25]` `C5FlightMixin` | `game_botanical_support_actions.py:920`, `game_c5_flight.py:617` |
| `_project_measured_remaining` | `[1]` `QuietMovementGameMixin` → `[2]` `BotanicalSupportFlightMixin` → `[25]` `C5FlightMixin` | `game_botanical_quiet_movement.py:966`, `game_botanical_support_flight.py:433`, `game_c5_flight.py:122` |
| `_measured_view_heights` | `[3]` `BotanicalSupportActionMixin` → `[25]` `C5FlightMixin` | `game_botanical_support_actions.py:945`, `game_c5_flight.py:309` |
| `_measured_view_supports` | `[3]` `BotanicalSupportActionMixin` → `[25]` `C5FlightMixin` | `game_botanical_support_actions.py:951`, `game_c5_flight.py:322` |
| `_measured_ground_playback_heights` | `[3]` `BotanicalSupportActionMixin` → `[25]` `C5FlightMixin` | `game_botanical_support_actions.py:1099`, `game_c5_flight.py:315` |

---

### 2.4 Damage, Attacks, Reactions & Death Lifecycle (`C4`)

> **C4a extraction:** Creature and authored-object damage resolution (`resolve_creature_hurt`, `resolve_authored_object_hurt`, `settle_authored_object_damage`, `apply_savage_attacker`, `apply_weapon_damage_cut`, `apply_object_strike_damage`), concentration-on-damage (`resolve_concentration_damage`), death & aftermath settlement (`remove_dead_creature`, `remove_dead_object`, `check_surrender`, `check_combat_over`, `settle_combat_aftermath`), and reaction lifecycle (`offer_shield_reaction`, `resolve_shield_decision`, `resolve_pre_damage_attack_reactions`, `run_magic_missile_reactions`, `spend_opportunity_reaction`, `spend_familiar_touch_reaction`, `try_counterspell_reaction`, `try_dissonant_whispers_flee_reaction`, `dispatch_attack_damage_reactions`) are extracted into `engine-backend/game_damage.py` and `engine-backend/game_reactions.py` behind explicit area, creature, concentration, reaction, and death callbacks (`DamageCallbacks`, `ReactionCallbacks`), with zero top-level runtime imports of `game` or `game_*` mixins. `AuthoredObjectAttackMixin`, `_GameSessionBase`, and `ReactionMixin` remain thin MRO entry points preserving state ownership, roll order, interrupted decisions, and wire schemas.
>
> **C4b extraction:** Ordered turn lifecycle hooks (`run_turn_start`, `run_turn_end`, `run_end_turn_conditions`, `run_round_wrap` with `TURN_START_PHASES`/`TURN_END_PHASES`/`END_CONDITION_PHASES`/`ROUND_WRAP_PHASES` and per-boundary double-tick guards), initiative lifecycle (`reset_initiative_state`, `roll_initiative`, `next_alert_swap`, `attach_steeds_to_initiative`, `finish_initiative_roll`, `choose_initiative_order`, `build_initiative_views`, `is_own_turn`, `build_death_save_callout`, `advance_initiative`), and explicit encounter contexts (`UnderwaterEncounterContext`, `EncounterTurnContext`) are extracted into `engine-backend/game_turn_effects.py` (zero top-level runtime imports of `game` or `game_*` mixins). `InitiativeMixin` (`engine-backend/game_initiative.py`) is now a thin delegator, `SmokingBayCombatMixin` (`engine-backend/game_smoking_bay.py`) routes underwater arena/start/end/damage effects through `UnderwaterEncounterContext`, and `MonsterWebMixin` (`engine-backend/game_monster_web.py`) routes web clock/row/reconcile/hurt/contact/aftermath hooks through explicit `EncounterTurnContext` while preserving `_WebContext` and transaction-owner rollback semantics.

| Method | Override Chain (MRO Order) | Locations | Notes |
| --- | --- | --- | --- |
| `_attack` | `[6]` `AuthoredObjectAttackMixin` → `[22]` `_GameSessionBase` | `game_authored_object_attack.py`, `game.py` | Intercepts attacks targeting authored objects before creature attack resolution (`apply_object_strike_damage` in `game_damage.py`). |
| `_hurt` | `[6]` `AuthoredObjectAttackMixin` → `[7]` `MonsterWebMixin` → `[22]` `_GameSessionBase` | `game_authored_object_attack.py` (`resolve_authored_object_hurt`), `game_monster_web.py:363`, `game.py` (`resolve_creature_hurt`) | Three-layer damage pipeline: authored-object / support-loss hooks (`game_damage.py`), monster-web fire/damage hooks, then core HP/trait/resistance/concentration/reaction/death resolution (`game_damage.py`). |
| `_remove_dead` | `[6]` `AuthoredObjectAttackMixin` → `[22]` `_GameSessionBase` | `game_authored_object_attack.py` (`remove_dead_object`), `game.py` (`remove_dead_creature`) | Cleans up authored-object/web projections alongside core creature death removal in `game_damage.py`. |
| `_resolve_block_event` | `[7]` `MonsterWebMixin` → `[34]` `MonsterMixin` | `game_monster_web.py:315`, `game_monsters.py:130` | Native monster-web block events precede generic monster block resolution. |

---

### 2.5 Ability Resolution, Area Volumes & Enablement (`C5`)

> **C5a extraction:** Shared casting preconditions (`require_cast_actor`, `prepare_cast_ability`, `validate_ability_enabled`, `validate_single_target_preconditions`, `validate_resolve_preconditions`, `check_sanctuary_interruption`, `check_ability_interruptions`, `validate_area_preconditions`), unified resource/slot accounting (`spend_ability_cast`), and deterministic phase- and order-sorted catalog resolver lookup (`ResolverEntry`, `AbilityResolverRegistry`, `DEFAULT_ABILITY_REGISTRY`, `DEFAULT_AREA_REGISTRY`, `resolve_ability_dispatch`, `cast_status_area_dispatch`) are extracted into `engine-backend/game_ability_dispatch.py` (zero top-level runtime imports of `game` or `game_*` mixins). `_GameSessionBase._cast_inner`, `_spend_cast`, and `_resolve_ability` (`game.py`) plus `StatusAbilityMixin._cast_status_area` (`game_status.py`) delegate to the dispatch core while preserving `@measured_playback`, MRO overrides, and wire schemas. Three pilot abilities are verified end-to-end in `engine-backend/tests/test_combat_ability_parity.py`: targeted spell (`guiding_bolt`), area spell (`entangle`, `fog_cloud`, `web` via `zone_area`), and interruptible ability (`magic_missile` via Shield reaction, Counterspell, and Slow somatic disruption).
>
> **C5b migration (`TKT-19`):** All remaining monolithic dispatch branch tables across `game_c5_aid.py`, `game_c5_l3.py`, `game_c5_l3_remaining.py`, and `game_c5_l4_l6.py` are migrated onto explicit catalog-backed `ResolverEntry` tuples in `engine-backend/game_ability_dispatch.py` (`C5_L3_ABILITY_ENTRIES`, `C5_L3_REMAINING_ABILITY_ENTRIES`, `C5_L4_L6_ABILITY_ENTRIES` + `C5_*_ABILITY_REGISTRY` and `dispatch_c5_*_ability` helpers). The three coarse `is_batch=True` catch-all entries (`c5_l3`, `c5_l3_remaining`, `c5_l4_l6`) are retired from `DEFAULT_ABILITY_REGISTRY`, replacing them with 116 explicit catalog-backed IDs (24 C5 L3 class/spell/followup IDs excluding reaction `counterspell`, 27 L3-remaining IDs including 7 fail-closed exploration-only guards, and 65 L4–L6 IDs including 3 fail-closed exploration-only guards), plus `aid` and `mass_healing_word` in `phase="early"`. `C5AidMixin._resolve_ability` delegates through `DEFAULT_ABILITY_REGISTRY` for standalone mixin composition compatibility. See Section 5 for the complete residual override inventory across `GameSession.__mro__`.

| Method | Override Chain (MRO Order) | Locations | Notes |
| --- | --- | --- | --- |
| `_ability_enablement` | `[11]` `WaveD2Mixin` → `[23]` `C5FireballMixin` → `[25]` `C5FlightMixin` → `[33]` `C5ActionMixin` | `game_wave_d2.py:53`, `game_c5_fireball.py:323`, `game_c5_flight.py:157`, `game_c5_actions.py:47` | Four-layer enablement chain; each outer mixin delegates via `super()`. |
| `_resolve_ability` | `[22]` `_GameSessionBase` (`@measured_playback`) — **shadows** `[28]` `C5AidMixin` | `game.py:4091` (wrapped in `game_measured_playback.py:9`), `game_c5_aid.py:27` | `_GameSessionBase._resolve_ability` does **not** call `super()`; it explicitly dispatches `aid` to `self._resolve_aid(...)` and delegates sequentially to `_resolve_c5_l3_ability`, `_resolve_c5_l3_remaining_ability`, `_resolve_c5_l4_l6_ability`, `_resolve_c5_l6_12_ability`, `_resolve_c5_species_ability`, `_resolve_c5_monk_ability`, `_resolve_c5_warlock_ability`, `_resolve_c5_caster_ability`, `_resolve_focused_spell`, etc. `C5AidMixin._resolve_ability` is only active in subclasses that prepend `C5AidMixin` before `GameSession` (e.g. `AidGame`). |
| `_resolve_aid` | `[28]` `C5AidMixin` — **shadows** `[47]` `L2AbilityMixin` | `game_c5_aid.py:151`, `game_l2.py:484` | `C5AidMixin._resolve_aid` supersedes `L2AbilityMixin._resolve_aid` without `super()`. |
| `_cast_status_area` | `[5]` `BotanicalFireballVolumeMixin` → `[23]` `C5FireballMixin` → `[48]` `StatusAbilityMixin` (`@measured_playback`) | `game_botanical_fireball_volume.py:332`, `game_c5_fireball.py:353`, `game_status.py:624` (wrapped in `game_measured_playback.py:9`) | Three-layer area spell cast chain. |
| `_area_aim_tiles` | `[23]` `C5FireballMixin` → `[48]` `StatusAbilityMixin` | `game_c5_fireball.py:335`, `game_status.py:442` | Fireball aim-tile override over generic area aim tiles. |
| `_area_shape` | `[5]` `BotanicalFireballVolumeMixin` → `[23]` `C5FireballMixin` → `[48]` `StatusAbilityMixin` | `game_botanical_fireball_volume.py:319`, `game_c5_fireball.py:340`, `game_status.py:534` | Three-layer area geometry projection. |
| `_area_occupants` | `[5]` `BotanicalFireballVolumeMixin` → `[23]` `C5FireballMixin` → `[48]` `StatusAbilityMixin` | `game_botanical_fireball_volume.py:325`, `game_c5_fireball.py:346`, `game_status.py:596` | Three-layer area occupant selection. |
| `_resolve_fireball` | `[5]` `BotanicalFireballVolumeMixin` → `[23]` `C5FireballMixin` | `game_botanical_fireball_volume.py:342`, `game_c5_fireball.py:377` | Measured 3D volume fireball overrides grid fireball. |
| `_fireball_grid_guard` | `[5]` `BotanicalFireballVolumeMixin` → `[23]` `C5FireballMixin` | `game_botanical_fireball_volume.py:278`, `game_c5_fireball.py:218` | Measured guard precedes grid guard. |
| `_fireball_grid_aims` | `[5]` `BotanicalFireballVolumeMixin` → `[23]` `C5FireballMixin` | `game_botanical_fireball_volume.py:283`, `game_c5_fireball.py:226` | Measured aim set precedes grid aim set. |
| `_fireball_volume` | `[5]` `BotanicalFireballVolumeMixin` → `[23]` `C5FireballMixin` | `game_botanical_fireball_volume.py:297`, `game_c5_fireball.py:238` | Measured 3D sphere volume precedes grid sphere. |
| `_ignite_webs` | `[23]` `C5FireballMixin` → `[38]` `WebMixin` | `game_c5_fireball.py:455`, `game_web.py:45` | Fireball height/area-aware web ignition precedes generic web ignition. |

---

## 3. Deterministic Trace Harness & Normalization Contract

The C1 characterization harness lives in `engine-backend/tests/combat_trace.py`, with recorded golden fixtures in `engine-backend/tests/fixtures/combat_traces/` and verification tests in `engine-backend/tests/test_combat_trace.py`.

### Recorded Trace Matrix (8 Golden Scenarios)

| Scenario ID | Play Mode | Seed | Mechanics Exercised |
| --- | --- | ---: | --- |
| `sandbox_deployment_and_combat` | Sandbox | 101 | Pre-combat deployment rejection (zero mutation), formation reposition, `confirm_deployment` + initiative roll, `second_wind` limited resource, walk, attack, death, turn handoff. |
| `sandbox_interruption_reactions_concentration` | Sandbox | 202 | `bless` concentration + slot spend, movement provoking Opportunity Attack reaction, `cancel_move` interruption & resumption, enemy AI turn. |
| `sandbox_area_and_limited_resources` | Sandbox | 303 | `fireball` arm + area-target cast (3rd-level slot, multi-target saves, lethal damage/death), rejected double slot cast in same turn (zero spend/RNG drift). |
| `sandbox_discovery_and_interruption` | Sandbox | 404 | Opaque scenery pillar wall, walk around corner opening line of sight, unseen enemy discovery & visibility expansion, resumed movement and turn transition. |
| `district_combat_encounter` | District | 505 | Genuine `DistrictSession` encounter entry (`fight`), deployment confirmation, initiative tie resolution, live `GameSession` combat turn. |
| `regional_borders_combat` | Regional | 606 | Borders tactical encounter (`encounter.bmb1.troll_wagon_pack`), Gladiator Parry reaction / decision handling, Fire Bolt suppressing Troll regeneration & lethal finish. |
| `measured_flight_and_area_volume` | Measured | 707 | Measured botanical scene (`botanical_context`), Twinned `fly` (concentration, 3rd-level slot, sorcery points), `FlightMoveAction` to 15 ft altitude, measured 3D air-cone `burning_hands`. |
| `measured_quiet_discovery` | Measured | 808 | Genuine `DistrictSession` measured room (`QuietMovementGameMixin`), `begin_quiet_movement` + `cancel_move` interruption (zero state leak) + resumed `continue_quiet_movement` settlement capturing full `view.game`, `playback`, `playback_epoch`, and `scene_positions` with fail-closed relationship checks. |

### Captured Per-Step Invariants

After every public `apply(action)` call, `combat_trace.py` captures:
- **Action payload** (normalized model dump) and whether it succeeded or raised an expected `ValueError` (for rejected-action zero-mutation checks).
- **RNG state digest** (`sha256` of `session.rng.getstate()`).
- **Turn & action-economy costs** (`round_number`, `active_unit_id`, `active_side`, `deployment_pending`, `combat_over`, per-unit `hp`, `hp_max`, `temp_hp`, `dead`, `position`, `facing`, `movement_mode`, `flight_altitude_feet`, `movement_remaining`, `movement_max`, `action_available`, `bonus_available`, `reaction_available`, `extra_action`, `concentrating_ability`, `concentration_target_ids`, `concentration_rounds_left`, `conditions`, `spell_slots`, `pact_slots`, `feature_uses`, `status_sources`).
- **Targeting & action surface** (`reachable_tiles`, `attackable_units`, `area_aim_count`, `combat_actions` `enabled`/`reason`).
- **Playback queue & pending decisions** (ordered `playback` summary, `playback_epoch`, `pending_decision`, `queue_length`, plus `scene_positions` and `elapsed_rounds` for quiet measured play).
- **Combat log delta** (ordered new `combat_log` entries emitted by the step: `kind`, `actor`, `target`, `attack_name`, `damage`, `text`).

### Transient Identity Normalization (Relationship-Preserving)

Only explicitly transient, non-semantic IDs are normalized using a per-trace first-seen bijection (`<prefix>_1`, `<prefix>_2`, ...), which preserves every referential relationship (e.g. a `decision_id` referenced in a `decide` action maps to the exact same normalized token as the `pending_decision.id` that offered it; a `playback_id` or `area_id` referenced across queue/log entries preserves exact identity):
- `pending_decision.id` and `DecideAction.decision_id` (only if non-deterministic UUID/counter format; sequential `_decision_seq` is already deterministic, normalized only when UUID-like).
- `combat_log` entry `id` (if UUID-like; sequential IDs are verified as-is).
- Transient `campaign_id` / `session_id` / temp directory paths (never written into trace records).

All unit IDs, ability IDs, tile coordinates, event order, RNG digests, resource counts, and damage/roll totals are compared **verbatim** with zero normalization. A deliberate event reorder or resource double-spend fails comparison immediately (enforced by negative tests in `engine-backend/tests/test_combat_trace.py`).

---

## 4. Exact Comparison Commands for C2–C5

Run all commands from the repository root with locked `uv` (Windows PowerShell 5.1; isolate `TEMP`/`TMP`/`TMPDIR`/`ENGINE_DATA_DIR` outside git when running concurrently):

### Primary C1 Golden Trace Comparison (run after every C2–C5 extraction)

```powershell
uv run --project engine-backend --locked python scripts/verify.py --backend-paths tests/test_combat_trace.py
```

Direct standalone trace comparison CLI (compares live `GameSession` execution against every recorded fixture in `engine-backend/tests/fixtures/combat_traces/` and exits non-zero on the first diff):

```powershell
uv run --project engine-backend --locked python engine-backend/tests/combat_trace.py --compare
```

### Full C1 Verification Matrix (AC3 Groups + Contracts/Freezes)

```powershell
# 1. C1 trace suite
uv run --project engine-backend --locked python scripts/verify.py --backend-paths tests/test_combat_trace.py

# 2. All 5 AC3 combat/integrity test groups from docs/restructuring/tasks.yaml
uv run --project engine-backend --locked python scripts/verify.py --backend-paths tests/test_combat_actions.py tests/test_decisions.py tests/test_initiative.py tests/test_player_deployment.py tests/test_visibility.py tests/test_pathfinding_range.py tests/test_bm29a_measured_playback.py tests/test_bm29_quiet_movement.py tests/test_bm31_flight_known_discovery.py tests/test_bm29_native_reaction_phase.py tests/test_status_spells.py tests/test_borders_live_combat_traits.py tests/test_raven_live_combat_traits.py tests/test_vasan_live_combat_traits.py tests/test_bm28_spell_slot_turn.py tests/test_bm28_aid_elapsed_scope.py tests/test_c5_l4_l6_spells.py tests/test_bm29a_spell_volume_consumers.py tests/test_bm29_native_scene_elapsed.py tests/test_bm28_revivify_production_hooks.py tests/test_bm28_revivify_quiet_scene.py tests/test_pathfinding_and_elapsed_equivalence.py

# 3. Contracts & freezes
uv run --project engine-backend --locked python scripts/verify.py --scope contracts,freezes
```

> **Re-recording policy:** Do **not** regenerate `engine-backend/tests/fixtures/combat_traces/` during C2–C5. C2–C5 are pure behavior-preserving modularizations; any diff against C1 golden traces indicates a regression in dispatch order, RNG consumption, resource accounting, or event ordering that must be fixed in the extracted runtime code.

---

## 5. Complete Residual Override Inventory (Post-TKT-131, 0 Multi-Class Overrides)

Captured directly from `GameSession.__mro__` (50 entries) after the post-R6 residual coupling cleanup and `TKT-131` retirement of `C5AidMixin._resolve_ability`. **All 51** post-C5b multi-class method overrides on `GameSession.__mro__` and **all 6** remaining coarse `is_batch=True` ability-dispatch entries (plus `selection_status_area`) have been retired onto explicit ordered hook tuples in `game_action_dispatch.py`, single-owner base methods, and catalog-backed `ResolverEntry` definitions in `game_ability_dispatch.py`.

**Retired across C2–C5b + Post-R6 Cleanup + TKT-131:**
- **Action dispatch & state projection:** `apply` (retired into `INTERCEPTOR_HOOKS`), `to_state` (retired into `STATE_PROJECTION_HOOKS` + `_GameSessionBase.to_state`), and `_require_supported_action_consumer` (single owner `BotanicalSceneRuntimeMixin` calling `_check_botanical_support_action_consumer`).
- **Playback queue validation & advancement:** `_enqueue` (single owner `PlaybackQueueMixin` calling `_finalize_measured_fireball_enqueue`), `_advance_queue` (single owner `_GameSessionBase` calling `_advance_quiet_movement_queue`), `_validate_queued_walk` (retired into `WALK_QUEUE_VALIDATOR_HOOKS` + `PlaybackQueueMixin`), and `_validate_queued_flight` (retired into `FLIGHT_QUEUE_VALIDATOR_HOOKS` + `C5FlightMixin`).
- **Targeting, visibility, movement & flight (29 methods):** `_targeting_lists` (`TARGETING_LIST_HOOKS`), `_visibility` (`_quiet_visibility`), `_combat_actions` (`_quiet_combat_actions`), `_move` (`_support_top_move`), `_apply_walk` (`_support_top_apply_walk`), `_walk_events_with_oa` (`_wrap_support_walk_events_with_oa`), `_walk_path_cost` (`_support_walk_path_cost`), `_legal_walk_prefix` (`_support_legal_walk_prefix`), `_discovery_path` (`_support_discovery_path`), `_split_web_moves` (`_support_split_web_moves`), `_botanical_paths` / `_botanical_chase` / `_botanical_opportunity_hits` (`_support_botanical_*`), `_feature_move_paths` / `_offer_feature_move` / `_use_feature_move` (`_flight_*`), `_project_measured_remaining` (`MEASURED_REMAINING_GUARD_HOOKS`), `_flight_routes` (`FLIGHT_ROUTES_HOOKS`), `_flight_events` (`FLIGHT_EVENTS_HOOKS`), `_flight_move_views` (`_quiet_flight_move_views`), `_flight_discovery_route` / `_settle_flight_move` / `_cancel_flight` (`_support_*`), `_measured_view_heights` / `_measured_view_supports` / `_measured_ground_playback_heights`, `_settle_lost_flight` (removed no-op wrapper on `BotanicalSceneRuntimeMixin`), `_settle_fall_plan` (`_wrap_scene_runtime_settle_fall_plan`), and `_settle_object_support_loss` (`_wrap_support_settle_object_support_loss`).
- **Damage, attacks, reactions & death lifecycle (4 methods):** `_attack` (`_intercept_authored_object_attack`), `_hurt` (`HURT_INTERCEPTOR_HOOKS` + `_GameSessionBase._hurt`), `_remove_dead` (`_remove_dead_authored_object`), and `_resolve_block_event` (`_intercept_monster_web_block_event`).
- **Ability resolution, area volumes & enablement (12 methods + all coarse batches):** `_ability_enablement` (`ABILITY_ENABLEMENT_ADJUSTERS` + `C5ActionMixin`), `_cast_status_area` (`StatusAbilityMixin` `@measured_playback`; fireball routed explicitly to `C5FireballMixin._cast_fireball_area` with `_normalize_measured_fireball_action`), `_area_aim_tiles` (`_c5_fireball_area_aim_tiles`), `_area_shape` (`AREA_SHAPE_HOOKS`), `_area_occupants` (`AREA_OCCUPANTS_HOOKS`), `_resolve_fireball` / `_fireball_grid_guard` / `_fireball_grid_aims` / `_fireball_volume` (single owner `C5FireballMixin` calling `_measured_fireball_*` / `_wrap_measured_resolve_fireball`), `_ignite_webs` (`WebMixin` checking `_suppress_fireball_ignite_webs`), `_resolve_aid` (dead shadowed `L2AbilityMixin._resolve_aid` removed; single owner `C5AidMixin`), and `_resolve_ability` (`C5AidMixin._resolve_ability` retired in `TKT-131`; single owner `_GameSessionBase._resolve_ability` routing `aid` through `DEFAULT_ABILITY_REGISTRY` `phase="early"`).
- **Coarse ability-dispatch batch entries (`0` remaining):** All 6 remaining `is_batch=True` entries in `DEFAULT_ABILITY_REGISTRY` (`c5_l6_12`, `c5_species`, `c5_monk`, `c5_warlock`, `c5_caster`, `l2_ability`) and `selection_status_area` in `DEFAULT_AREA_REGISTRY` are retired onto explicit catalog-backed `ResolverEntry` items (`C5_L6_12_ABILITY_ENTRIES`, `C5_SPECIES_ABILITY_ENTRIES`, `C5_MONK_ABILITY_ENTRIES`, `C5_WARLOCK_ABILITY_ENTRIES`, `C5_CASTER_ABILITY_ENTRIES`, `L2_ABILITY_ENTRIES`, and `SELECTION_STATUS_AREA_SPELLS`). Enforced by `tests/test_combat_ability_parity.py` (`ability_batches == []`, `area_batches == []`) and `tests/test_combat_dispatch.py::test_gamesession_mro_overrides_retired_to_zero`.

### 5.1 Remaining Multi-Class Methods (0) & Standalone Aid Migration (`TKT-131`)

- **Residual multi-class overrides on `GameSession.__mro__`:** **`0`** (enforced by `tests/test_combat_dispatch.py::test_gamesession_mro_overrides_retired_to_zero`).
- **New ownership:** `_GameSessionBase._resolve_ability` (`game.py`, `@measured_playback`) is the sole `_resolve_ability` owner on `GameSession.__mro__`; `C5AidMixin` (`game_c5_aid.py`) owns `_resolve_aid` and Aid's elapsed/plan consumers only. `aid` reaches `DEFAULT_ABILITY_REGISTRY` (`phase="early"`, `game_ability_dispatch.py`) exactly once.
- **Standalone composition inventory & migration:** Across `engine-backend/`, the only standalone non-`GameSession` composition of `C5AidMixin` was `_Composed(C5AidMixin, _DummyBase)` in `tests/test_combat_ability_parity.py::test_c5b_aid_early_dispatch_preserved_through_mixin_and_registry` (`tests/test_bm28_aid_consumers.py` already aliases `AidGame = GameSession` because `issubclass(GameSession, C5AidMixin)` is true). Standalone callers now use either the explicit early-registry helper `game_ability_dispatch.dispatch_aid_early(...)` or `game_c5_aid.StandaloneAidResolverAdapter` (kept outside `GameSession.__mro__`), preserving early `aid` routing and clean non-Aid fallthrough.
