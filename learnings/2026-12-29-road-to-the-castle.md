# Learnings: The Road to the Castle (29 December 2026)

Implementation and live-playtest findings from Steps 1–9 of [DESIGN.md](../docs/adventures/blackmarsh/road_to_the_castle/DESIGN.md) (`feat/road-to-the-castle`, isolated worktree).

## 1. Zero-churn Schema-13 persistence via `exclude_if`
- Adding `ItemStack.charges`, `SavedParty.road_progress`, and `CampaignRecord.road_memory` with `Field(default=None, exclude_if=lambda value: value is None)` kept all legacy Schema-13 fixtures and `combat_rules_v1`/`v2`/`v3` replay fixtures byte-identical (`CURRENT_SCHEMA == 13`, zero migration churn) while still failing closed on older binaries (`extra="forbid"` / `Snapshot.complete_snapshot`).
- Keep `recharge_wands_for_dawns` in `adventure/district_services.py:elapse_party_and_fuel` strictly zero-RNG when no hero carries a wand with `< 7` charges; otherwise existing deterministic RNG-fingerprinted replay tests shift.

## 2. Five real bugs caught only by live Playwright + Vulkan playtesting
Every one of these passed isolated backend unit tests and TypeScript/GDScript compilation, and was caught only by exercising the live integrated clients and inspecting every screenshot:

1. **Godot `menus._do` re-entrancy dropped `road.open()`:** Calling `road.open(p, "parties")` inside `start_party()`'s `_do` closure silently skipped `_load_road()` because `menus.busy` was still `true`, leaving the player stuck on `"Loading the Ash valley road..."`. Fix: `road.open_now()` awaits `_fetch_road()` directly inside the enclosing `_do` transaction (`game-godot/scripts/road.gd`, `menus.gd`).
2. **Godot `link.gd` omitted `X-Request-Id` on `/campaigns/handover/preview`:** Exempting `/campaigns/handover/preview` from `changing` skipped `X-Request-Id`, causing backend middleware to reject Godot's handover preview with `"A request identifier is required."`. Fix: keep `/campaigns/handover/preview` in the standard `POST` header path in `game-godot/scripts/link.gd`.
3. **Barge Arrival vs. post-Long-Rest `SpellChoicesPanel` modal stacking (both clients):** Because the barge passage includes an SRD 5.2 Long Rest (p. 185), prepared casters (Cleric/Paladin/Wizard/Druid) arrive at Castle Blackmarsh with pending `spell_choices`. Both React (`CampaignHUD.tsx`) and Godot (`hud.gd`) opened `SpellChoicesPanel` immediately on top of the `BargeArrival` modal. Fix: defer `SpellChoicesPanel` / `hud.prepare.offer(s)` until after the player clicks `"Step onto the quay"`.
4. **Godot `BargeArrival` sheet missing `hud.root.add_child(arrival_sheet)`:** Creating `Sheet.new(...)` without adding it to `hud.root` caused `grab_focus` `!is_inside_tree()` errors and hid the barge sheet completely during live play. Fix: add `hud.root.add_child(arrival_sheet)` and call `part.build(...)` before `open()` in `game-godot/scripts/district.gd`.
5. **Godot `Part` (`MarginContainer`) stacking multiple harbor remarks on top of each other:** Calling `_box(blocks.Remarks, ...)` in a loop placed `Wren Halloway` directly over `On the Quay` instead of vertically. Fix: wrap remark cards inside `Ui.column(8)` (matching `district.gd:_containers`).

## 3. Cross-client parity & standalone test isolation
- `same_heroes.mjs` enforces exact menu text parity; Godot-first road entries (`DESIGN.md §7`) are explicitly listed in `ONLY_HERE` in `game-godot/tests/same_heroes.gd`.
- In `game-godot/tests/menus.gd`, running `road` before `saves` prevents `saves`'s leftover combat state from blocking `POST /parties/{id}/road/start`.
- Adding `content/text/blackmarsh_road.yaml` to `game-godot/tools/server_files.json` ensures standalone packed builds bundle the reviewed road catalog cleanly.
