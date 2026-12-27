# Cross-Region Manual Save Origin Fix, Raven Polish & `same_campaign.gd` Speedup (27 December 2026)

Follow-up to [2026-12-26-godot-regions.md](2026-12-26-godot-regions.md) resolving the recurring cross-region manual-save refusal, post-combat grapple persistence, Raven server/browser polish items, and the Godot campaign parity harness bottleneck.

## 1. Manual Save Origin Divergence After Regional Combat

**Symptom:** Calling `campaign_manual_saves.write` after regional combat (observed in Legacy, Ostrobard after Camden Mines, and Raven after Tribute Hall + Castle Blackmarsh rest) raised:
`"Quiet manual save origin disagrees with committed campaign record; records were preserved."`
Reopening the expedition from SQLite cleared the failure.

**Root cause:**
1. `Unit.movement_remaining` (`engine-backend/models.py`) is typed `float` without `validate_assignment=True`.
2. During combat, `srd/mastery.py:effective_speed(unit)` returned Python `int(0)` whenever a combatant was grappled, restrained, unconscious, paralyzed, stunned, etc. (and combat handlers also assigned `movement_remaining = 0`).
3. On combat settlement, `adventure/resources.py:durable_copy` and snapshot capture used `model_copy(deep=True)` (no Pydantic coercion), leaving `int(0)` inside `session._record` and `session._work.state`.
4. `CampaignStore.put` / `put_with_region` persisted via JSON and re-validated via `CampaignRecord.model_validate_json(...)`, coercing `0` -> `float(0.0)`.
5. `campaign_manual_saves._canonical_json` uses `model_dump(mode="python")`, so `json.dumps(0.0)` (`"0.0"`) disagreed with `json.dumps(0)` (`"0"`). Because rests and travel did not overwrite `movement_remaining`, the mismatch persisted until the expedition was reloaded from SQLite.

**Fix:**
- Canonicalize `record = CampaignStore._validated(record)` in `CampaignSession.create_with_region` and `CampaignSession._before_publish` (`engine-backend/adventure/campaign.py`) before disk writes and live checkpoints, and normalize `int` `movement_max`/`movement_remaining` fields to `float` in-place on `work.state` outside combat (preserving `work.state` object identity) so in-memory `self._record`, `work.state`, and `self._store.get(...)` share identical JSON-canonical types.
- Return `float` consistently from `effective_speed(unit)` (`engine-backend/srd/mastery.py`) and normalize `movement_max`/`movement_remaining` to `float` in `durable_copy` (`engine-backend/adventure/resources.py`).

## 2. Post-Combat `grappled` / `restrained` Persistence

**Root cause:** Ostrobard Griffon `Rend` and Roc `Talons` (`engine-backend/game_monsters.py`) append `"grappled"` and `"restrained"` directly to `unit.conditions` with `spell_modifiers["ostrobard_grapple"]`, rather than via `status_sources` entries tagged `spell="grapple"`. `_reconcile_arena_party_to_state` (`engine-backend/campaign_arcs.py`) only removed `spell="grapple"` and popped `"ostrobard_grapple"`, leaving heroes stuck `grappled`/`restrained` (and blocking `stand_outside_combat` from clearing `"prone"`).

**Fix:** Explicitly clear `remove_status(unit, condition="grappled")`, `remove_status(unit, condition="restrained")`, and `unit.dragging = False` in `_reconcile_arena_party_to_state` before `stand_outside_combat(unit)` (SRD 5.2 Rules Glossary -> Grappled p. 182, Restrained p. 187, `rules/SRD_CC_v5.2.pdf`).

## 3. Raven Server Polish & Browser UI Parity

- **Server (`engine-backend/campaign_arcs_raven.py`, `engine-backend/adventure/raven_operations.py`):**
  - Named `rinisar_anothil` `"Rinisar Anothil"` in combat setup instead of `b.srd_ref` (`"Warrior Veteran"`).
  - Dropped defeated/routed boss portraits (`rinisar`, `hydra`, `kinkaris`, `elana`, and hostile `suduk`/`gmung`) once their encounters resolve, and stopped prepending pre-combat taunts (`bmr.rinisar.taunt`, `bmr.kinkaris.exposed_chaotic`, `bmr.suduk.audience`, `bmr.elana.greeting`) to post-victory / post-clear messages.
  - Extracted `wessex_price_multiplier(ostrobards_standing)` and wired actual Wessex Keep Ostrobard discounts (`0.90` cordial / `0.85` allied) and `STANDING_PRICE_MULTIPLIERS` into the Raven faction view instead of hardcoding `1.0`.
  - Gated `rinisar_ridge <-> raven_ravines` on `"s1_and_s2"` so a standalone Part 2 party cannot enter the dead-end ridge without the Part 1 Wessex Hydra Charter.
- **Browser UI (`map-visualizer/components/regions/RavenArcWorkspace.tsx`):**
  - Aligned `RavenHQLeversCard` with server `active_hq_levers` (Lever 1 requires `kinkaris_resolution !== "unresolved"` plus one tributary halted/allied; Lever 2 requires `slave_revolt_tier >= 3`).
  - Mapped `item.bmr.*` evidence IDs to canonical document names, hid raw `knowledge_id` strings on `ArcKnowledgeList`, rendered `✓` + space-separated outcomes for Raven's non-`"unresolved"` encounters, and omitted the empty `Encounters` heading.
  - Deleted the corresponding narrow Raven badge and `item.bmr.*` workarounds from `game-godot/tests/same_campaign.gd`.

## 4. `same_campaign.gd` Speedup & Flake Fix

Profiling `game-godot/tests/same_campaign.gd` showed two compounding hotspots:
1. `_match()` / `_locked()` ran `JSON.stringify` + `JSON.parse_string` + `Link.whole` inside an $O(B^2)$ button-matching loop, and `_look()` / `_words()` did repeated `_seen += ...` reallocations and uncached `_plain()` / `_words_of()` / `RegEx.create_from_string` calls.
2. Pressing buttons inside `Regional arcs` / `Commissions` / `Utility spells` triggered `Sheet.close()` -> `part.build(null)`, destroying and rebuilding the 14-card `Regional arcs` grid and re-decoding `.webp` maps ~30 times per state (15 normal + 15 in the busy `_locked()` pass where every disabled button was ignored).

**Fix:** Indexed `_match()` by precomputed canonical JSON (`_norm()` without redundant JSON parse roundtrip), cached `_words_of()` / `_plain()` / precompiled regexes, buffered `_seen` in `PackedStringArray` + exact lookup set, pinned `Camp.Shot` textures during the test run (cleared before `quit`), skipped disabled buttons in `_pressed(..., only_open=true)` for `_locked()`, and held `regions`/`commissions`/`spells` open across `_one(b)` emission. Also cleared `hud.numbers` inside `_show()` so lingering floating labels (e.g. `"STABLE\nUNCONSCIOUS"` while `battle.set_process(false)`) cannot bleed into a following `_room()` text audit.

**Result:** Full 22-player `same_campaign.mjs` (`1,484` states, `220,590` buttons, `1,032,134` texts, `412` saves) completed in **142.7s** (`71s` play + `71.7s` Godot comparison, down from ~10 min) with **0 differences** (`all the same`).
