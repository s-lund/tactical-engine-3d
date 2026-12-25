# Learning Log: Blackmarsh — Smoking Bay Exploration & Viz (L8–12)

**Date:** 2026-12-13
**Branch / Worktree:** `feat/blackmarsh-smoking-bay` (`c:\Users\big10\projects\tactical-engine-smoking-bay`)

## 1. SRD 5.2 Underwater Rules Differ Significantly from SRD 5.1

Reading `rules/SRD_CC_v5.2.pdf` pp. 16 & 189 directly caught three critical differences from 5.1 memory:
1. **Ranged Attacks Underwater (p. 16):** SRD 5.2 imposes Disadvantage on *all* ranged weapon attacks underwater within normal range and auto-misses beyond normal range — there is no crossbow/javelin/net exemption for ranged attacks (melee piercing weapons like Dagger, Javelin, Shortsword, Spear, Trident remain unimpeded, and Swim Speed removes melee impediment).
2. **Suffocation Uses Exhaustion (p. 189):** Instead of immediate drop to 0 HP after `CON_mod` rounds, SRD 5.2 adds `+1` Exhaustion at the end of each turn while suffocating (death at Exhaustion 6), and immediately removes all Exhaustion gained from suffocation as soon as the creature breathes again.
3. **Dragon Turtle Fire Bypass (p. 278):** Both Bite's Fire rider and Steam Breath explicitly state *"Being underwater doesn't grant Resistance to this Fire damage."* Implementing an explicit `ignores_underwater_fire_resistance: bool` flag in `srd/underwater.py` keeps the general p. 16 underwater Fire Resistance intact while faithfully honoring Dragon Turtle's p. 278 rule.

## 2. Campaign Transaction Clock & Arena Invariants (`native_elapsed_transaction`)

Two backend integration invariants caught subtle bugs during integration tests:
- **Never mutate `state.elapsed_rounds` directly inside `_transaction`:** `game_botanical_scene_elapsed.py::NativeElapsedOwner._identity` enforces `native_elapsed_exact_completed_clock_required`. Regional arcs must advance campaign time strictly via `adventure.district_services.elapse(st, delta, work.rng, program=session.program, work=work, advance_k3=False)`, and commit gold/XP via `_award_party_xp_to_state` and `_sync_gold_to_state`.
- **Never write undeclared fields on `State9` when launching arc combat:** `_launch_smoking_bay_combat` should only build the `GameSession` via `_build_arc_arena(work.state, work.rng, encounter_id=..., title=..., combatant_specs=...)`, call `configure_underwater_arena(...)`, and append `ArcCombatContext` to `new_combat`. `campaign_arcs.py` owns binding `_arc_combat` onto the session.

## 3. Isolated Worktree Verification Strategy

Running all Smoking Bay development and Playwright verification in an isolated git worktree (`c:\Users\big10\projects\tactical-engine-smoking-bay`) with dedicated ports (`:8097` / `:3097`), isolated temp `ENGINE_DATA_DIR`, and zero edits to `assets_index.json` kept the concurrent sprite-generation session in `c:\Users\big10\projects\tactical-engine` completely undisturbed.
