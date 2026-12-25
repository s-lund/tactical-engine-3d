# Learning Log: W4 Completion — Blackmarsh District Utility Spells, Authored NPC Reactions & Opt-In Metadata Mechanics

Date: 2026-12-09

## Root Causes Caught & Fixed

### 1. Permanent & O(1) Status Sources Expiring on Round Ticks (`game_botanical_scene_elapsed.py`)
- **Symptom:** Casting `Continual Flame` in Blackmarsh and elapsing exploration rounds risked decrementing its status-source counter because `tick_actual_status_source_clock()` only exempted `{'zero_hp', 'grapple', 'monster_web'}`.
- **Root cause:** `game_status.py` already exempted long-horizon O(1)/permanent spells, while `game_botanical_scene_elapsed.py` (used by Blackmarsh district elapsed-round ticks) maintained a separate smaller exemption set.
- **Fix:** Exempted `{'continual_flame', 'gentle_repose', 'arcanists_magic_aura'}` and any effect carrying `effect.get('permanent')` inside `tick_actual_status_source_clock()` and `_timed()` in `adventure/district_services.py`, matching `game_status.py`.

### 2. Zero-Schema-Bump Blackmarsh Persistence (`CURRENT_SCHEMA = 12`)
- **Symptom:** Wiring ~40+ W4/W5 exploration utility spells and rituals into the Blackmarsh district runtime could not modify any frozen district contract files or bump `CURRENT_SCHEMA = 12`.
- **Fix:** Stored all durable W4 district state inside existing Schema-12 fields (`Unit.status_sources`, `Unit.timed_conditions`, `Unit.spell_modifiers`, `Unit.feature_uses`, `Unit.familiar_state`, `State.containers` with `opened_by="spell"`, `State.party.currency_gp`) via `adventure/district_w4.py`, keeping all 17 authoring freeze manifests (127 hashed files) and Schema 1–12 save compatibility intact.

### 3. Icon 404 Prevention in `CampaignHUD.tsx` (`knownAbilityIcon` vs `iconForAbility`)
- **Symptom:** Rendering utility spell rows in `CampaignHUD` via `iconForAbility(row.icon)` falls back to `/assets/sprites/abilities/icons/${key}.png?v=5` even for spells without a dedicated icon, risking 404 image requests.
- **Fix:** Used `knownAbilityIcon(service.icon)` in `CampaignUtilitySpells` and light service rows in `map-visualizer/components/CampaignHUD.tsx`, rendering painted 256×256 icons when indexed and cleanly omitting `<img>` otherwise (0 HTTP 404s or broken images across all 12 Playwright screenshots).

### 4. Pre-Existing Drowned Mill `reopenable_via` Bug (`adventure/world.py`)
- **Symptom:** Testing Wren's `hostile_act` reaction (`Threaten her` → `node.wren_shuts_down`) followed by offering rations (`opt.offer_food`) threw `StopIteration` in `_choose_dialogue`.
- **Root cause:** `_dialogue_actions()` exposed `reopenable_via` options from `actor.dialogue.root` when parked on `node.wren_shuts_down`, whereas `_choose_dialogue()` only searched `current_node.options`.
- **Fix:** Extended `_choose_dialogue()` in `engine-backend/adventure/world.py` to resolve `reopenable_via` option IDs from `actor.dialogue.root` cleanly, matching `_dialogue_actions()`.

### 5. Cross-Room Encounter Witness Visibility & Skill Ability Fallback (`adventure/w4_reactions.py`)
- **Symptom:** Two edge cases surfaced in new unit tests: (a) authored `ConditionMechanic` skill disadvantage failed to apply when an obstacle specified `skill` without explicit `ability`, and (b) encounter witnesses alerted from the current room (e.g., Mill Undercroft bandits / Kessel alerted by `Knock` on the Mill Floor) did not surface in the `WorldHUD` witness alertness strip because the encounter's own `location` was the adjacent room.
- **Fix:** Derived ability from `SKILL_ABILITY.get(skill)` in `_authored_condition_disadvantage()`, and included witnesses whose recorded alert `location` matches the current room in `_reaction_views()`.

### 6. Misleading `Knock` Confirmation Copy (`adventure/district_w4.py`) — Caught by Live Playwright Visual Inspection
- **Symptom:** Visual inspection of `11_blackmarsh_knock_confirm.png` showed the `Confirm action` modal reading `"Forcing the strongbox open takes ten minutes and makes a lot of noise. The ghouls in the holding pens will hear it and come. (Knock creates a loud sound audible up to 300 feet away.)"`.
- **Root cause:** `district_w4.options()` reused `box.force.noise.warning` verbatim, which was authored for crowbar/physical forcing (`takes ten minutes`), contradicting SRD 5.2 `Knock` (1 Action, 60 ft, bypassing touch lock traps).
- **Fix:** Replaced the `Knock` confirmation builder in `engine-backend/adventure/district_w4.py` with a data-driven `Knock`-specific disclosure referencing the resolved encounter's location (`"Knock unlocks {box_name} in one Action from 60 ft (bypassing touch lock traps), but creates a loud knock audible up to 300 feet away. Hostile creatures in {enc_loc} will hear it and come."`), added a regression assertion in `engine-backend/tests/test_district_w4_utility.py`, and re-verified via Playwright visual inspection.
