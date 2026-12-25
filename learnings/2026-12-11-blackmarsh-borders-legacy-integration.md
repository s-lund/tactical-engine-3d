# Learning: Blackmarsh Borders + Legacy Full Non-Asset Integration & Live Playtest

Date: 2026-12-11
Scope: Rangers & Disputed Borders (L5–7, Slice 1 + Slice 2) and Atacyl's Legacy (L5–8, Slice 1: `0918` + `1214`), live combat turn-loop wiring, Schema-13 normal campaign registration, painted-CRPG visualizer workspaces, Borders X2 quantitative balance proof, and isolated live Playwright playtesting (`:8096`/`:3096`).

All rules mechanics cited below follow `rules/SRD_CC_v5.2.pdf` exclusively (see `NOTICE`).

## Non-Trivial Root Causes Caught & Fixed

### 1. Live `0`-HP Troll Survival & Hostile Targeting (`srd/abilities.py`, `game.py`, `game_monsters.py`)
- **Symptom:** Under Monsters → Troll (`rules/SRD_CC_v5.2.pdf`, p. 330), a Troll that drops to `0 HP` without having taken Acid or Fire damage since its previous turn does **not** die (`dead = False`); it regenerates `15 HP` at the start of its next turn unless suppressed by Acid/Fire before then. In the existing combat engine, hostile spells and attacks filtered targets with `target.hp > 0`, making a `0 HP` un-suppressed Troll untargetable by `Fire Bolt` / `Acid Splash` to finish it off!
- **Fix:** Preserved `dead = False` on `0 HP` regenerating Trolls / Troll Limbs in `game.py:_hurt` and allowed hostile targeting of `not target.dead` regenerating monsters (`hp == 0 and not dead`), while terminating them cleanly at turn start (`_process_borders_turn_start_regeneration`) only when `hp == 0` and Fire/Acid suppression is active. Verified in `engine-backend/tests/test_borders_live_combat_traits.py`.

### 2. `SessionMiddleware` Ignored `_arc_combat` for Animation Settlement (`session_runtime.py`)
- **Symptom:** During live 3D regional combat launched from Borders or Legacy (`session._arc_combat`), every `POST /campaigns/{id}/combat` `settle_move` / `settle_combat` / `cancel_move` returned `HTTP 409 "No active combat animation"` because `SessionMiddleware._request` only inspected `runtime.campaign_session._work.game` (which is `None` during regional arc combat).
- **Fix:** Extracted `_animation_game(runtime, campaign_combat)` in `session_runtime.py` checking `getattr(runtime.campaign_session, "_arc_combat", None)` before falling back to `_work.game`. Added synchronous unit regression test `test_session_middleware_settle_move_uses_arc_combat_game` in `test_campaign_regional_arcs.py`.
- **Sandbox pitfall noted:** Avoid `asyncio.run(...)` inside Windows-sandboxed unit tests because Python's Windows event loop creates a loopback `socket.socketpair()` that blocks indefinitely inside the sandbox. Pure synchronous helpers avoid this completely.

### 3. Coven Marsh-Ward Charm Bypassed `_aura_of_life_protects` in Live Darkheart Sanctum Combat (`game_c5_l4_l6.py`, `campaign_arcs.py`)
- **Symptom:** Caught only by visually inspecting `18_legacy_darkheart_live_combat_1440.png`! The HUD showed `Coven Marsh-Ward` + the `Aura of Life` shield icon on Bram, yet Darkheart's Wraith crit Bram for 44 necrotic damage and dropped his Hit Point maximum from `48` to `4`. Why? `_aura_of_life_protects(unit)` checked only `src.area_effects` (30-ft Emanation from a living caster concentrating on `Aura of Life`, SRD 5.2 p. 111), whereas the 1214 Coven Marsh-Ward Charm applied `aura_of_life` in `unit.status_sources` / `unit.conditions` without an `area_effects` tile ring.
- **Fix:** Tagged Coven Marsh-Ward status entries with `"source": "coven_marsh_ward"` in `campaign_arcs.py`, honored that exact source in `game_c5_l4_l6.py:_aura_of_life_protects(unit)`, added direct live-combat assertions in `test_campaign_regional_arcs.py` (verifying both `0` max-HP reduction and halved Necrotic damage), and re-ran + visually inspected the updated Darkheart Sanctum screenshot.

### 4. `CorrodedArmorState.ac_penalty` vs `.penalty` Projection Crash (`campaign_arcs.py`)
- **Symptom:** Caught during live Slice 2 `0309` Black Pudding playtest (`09_borders_slice2_0309_corrosion_1440.png` showed a stale-revision red banner after HTTP 500): `_build_borders_view` accessed `astate.penalty` instead of `astate.ac_penalty` (SRD 5.2 Black Pudding Dissolving Pseudopod, p. 262).
- **Fix:** Corrected to `astate.ac_penalty`, enriched the `JUST NOW` banner with corrosion & `Mending` repair confirmation, and added regression assertions in `test_campaign_regional_arcs.py` exercising both weapon and armor corrosion + `Mending` buttons.

### 5. Action Button Method/Parameter Drift Caught by Visual Inspection & `inspect.signature` Audit (`campaign_arcs.py`)
- **Symptom:** Inspecting `11_borders_0107_sigrun_1440.png` exposed `sigrun_stage2_required_first` because `b2:sabotage_s2` passed `approach="sabotage"` instead of `method="sabotage", use_oil_or_fire=True`, and `b2:parley_s3` passed `method="parley"` instead of `method="parley_surrender"`. Similarly, Slice 1 witness-report flags checked `inspected_inuacus_muster`/`questioned_sir_causari` instead of `read_inuacus_muster`/`questioned_causari`.
- **Fix:** Audited all 52 `ArcActionButton` declarations in `campaign_arcs.py` programmatically against `inspect.signature(...)`, fixed both Sigrun payloads + enablement guards, and updated `test_campaign_regional_arcs.py` to execute buttons directly from projected `ArcActionButton` payloads.

### 6. `native_elapsed` Object Identity & Exact Completed-Clock Guards (`campaign_arcs.py`)
- **Symptom:** Direct mutation of `st.elapsed_rounds += ...` or replacing `st.party.units[uid]` with a fresh copy tripped `native_elapsed_exact_completed_clock_required` and `native_elapsed_original_round_resources_required` inside `PlayerCampaignSession._transaction`.
- **Fix:** Always route regional arc round advancement through `services.elapse(..., advance_k3=False)` and reconcile arena unit fields **in-place** onto the existing `state.party.units[uid]` instances.

### 7. Shared K1 Validation Across Merged Borders + Legacy (`adventure/borders_operations.py`)
- **Symptom:** `BordersSlice2Session.__init__` validated `k1_factions` against `BLACKMARSH_BORDERS_KNOWLEDGE` only, rejecting campaigns that already carried Legacy knowledge entries (`fact.bm.0913.deep_vault_tally`, `rumor.bm.13`, etc.).
- **Fix:** Validated against `BLACKMARSH_ALL_KNOWLEDGE` (`adventure/k1_factions.py`), keeping Borders and Legacy fully interoperable on shared Schema-13 ledgers without bumping `CURRENT_SCHEMA = 13`.

### 8. Regional Combat Withdrawal / Defeat Concession Parity (`campaign_arcs.py`, `campaign_player.py`, `campaign_api.py`)
- **Symptom:** If an L5 party lost a live Borders Troll fight (e.g., without Fire/Acid suppression) or wished to fall back, `_arc_combat` originally lacked `accept_defeat` projection (`campaign_player.py`), `Concede` dispatch (`campaign_api.py`), and a tactical `Withdraw & Regroup` control (`RegionalArcPanels.tsx`), risking a softlock.
- **Fix:** Added `accept_defeat` projection and `concede_active_arc_combat` plus tactical `Withdraw & Regroup` (Borders) and `Retreat to Sunlit Bluff Overlook` (Legacy) on `ArcCombatOverlayBanner`, verified both in pytest and live Playwright playtests.

### 9. Playtest-Only Seeder Lesson: SRD 5.2 Magic Initiate Exclusion (`srd/spell_access.py`)
- **Symptom:** After Borders `camp_rest` (`short`), Wizard Level 5 `Memorize Spell` (SRD 5.2 p. 79) opened `SpellChoicesPanel` for Tamsin (Sage background → Magic Initiate Wizard), and confirming raised HTTP 400 (`Class spells cannot duplicate spells already granted by Magic Initiate`) because the playtest seeder called `recommended(...)` without `excluded_spells=owned_spell_ids(unit)`.
- **Fix:** Passed `excluded_spells=owned_spell_ids(...)` in both `test_campaign_regional_arcs.py` and the playtest seeder and added an explicit post-camp-rest `m.Spells` confirmation regression test.

## Borders X2 Quantitative Balance Takeaway (`docs/adventures/blackmarsh/borders/X2_BALANCE_REVIEW.md`)
- Across 13,200 simulated trials (4 L5–L7 compositions, exact unmodified SRD 5.2 stats):
  - **0702 Staged Trolls (CR 5):** Unprepared no-Fire/Acid parties fail reliably due to `+15 HP/turn` Regeneration (`0 HP` survival), whereas cheap mundane torches/oil/Alchemist's Fire stocked at Blackoak bring L5 win rates up cleanly without downscaling Trolls.
  - **0309 Ochre Jelly & Black Pudding:** Slashing/Lightning triggers Reaction Split (`2→4` targets), while meleeing the Black Pudding with nonmagical Bludgeoning weapons still suffers Corrosive Form (`-1` hit/hit + `1d8` Acid recoil) and Dissolving Pseudopod (`-1` AC/hit). Ranged/cantrip kiting, magical weapons, and post-combat `Mending` repair (wired into the Slice 2 UI) resolve the gear-loss trap fairly without nerfing SRD 5.2 stats.
