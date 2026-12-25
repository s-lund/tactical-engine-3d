# Milestone 4 (Phase 6 UI Reskin) & Soundscape Overhaul Learnings

**Context:** After Sven's Milestone 3 soundscape review (replacing metallic sword-clash/oscillator placeholders with real Foley WAVs and `combatAudioProfile.ts`), Milestone 4 (Phase 6) converted the combat interface to a full-bleed 100% viewport with painted-CRPG dark-iron chrome, a top-center portrait Initiative ribbon, compact floating command dock, upward-expanding framed-icon action/spell drawer, collapsible Combat Log, `?` Help overlay, and non-blocking bottom-anchored Reaction / *Alert: Initiative Swap* cards.

## 1. Tailwind CSS v4 cascade: unlayered `.crpg-panel { position: relative; }` overrides `absolute`

- **Symptom:** On `F1.png`, the floating `Place your party` deployment banner (`className="crpg-panel absolute bottom-3 left-1/2 -translate-x-1/2 ..."`) jumped to the top-left of the viewport instead of anchoring at the bottom center.
- **Root cause:** In Tailwind CSS v4, utility classes (`absolute`, `fixed`, `bottom-3`) live inside `@layer utilities`. Any unlayered rule in `globals.css` (such as `.crpg-panel { position: relative; }`) beats all `@layer utilities` regardless of specificity or class order.
- **Fix:** Wrap `.combat-ui-root`, `.crpg-panel`, `.crpg-inset`, `.crpg-btn`, `.crpg-hairline-top`, and `.crpg-scrim-*` inside `@layer components { ... }` in `map-visualizer/app/globals.css` so layout utilities (`absolute`, `fixed`, `inset-0`) cleanly override defaults when needed.

## 2. Live SVG `feTurbulence` + `mix-blend-mode: overlay` stalls SwiftShader readbacks

- **Symptom:** Switching all combat HUD panels to a data-URI `<svg><filter><feTurbulence>` noise pseudo-element caused `scripts/qa.py --case initiative-ties` to time out inside its `finally` `page.screenshot(timeout=10000)` call under headless Chromium SwiftShader, and added ~45–100 ms/frame compositor overhead.
- **Root cause:** Software rasterizers (SwiftShader) re-evaluate SVG filter graphs and blend modes per composited HUD layer over the WebGL canvas on every frame/screenshot readback.
- **Fix:** Pre-bake a deterministic seeded 128×128 tileable RGBA PNG (`map-visualizer/public/textures/ui/panel_grain.png`, 26 KB, logged in `ASSETS.md`) and apply it via normal `background-image: url("/textures/ui/panel_grain.png"); opacity: var(--ui-grain-opacity)` with zero SVG filters or `mix-blend-mode`. Also aligned `scripts/qa_combat.py`'s `finally` screenshot timeout (`30000 ms`) with `scripts/visual-capture.ts` for full-bleed SwiftShader frames.

## 3. Adventure `WorldHUD` right sidebar vs. centered top Initiative ribbon

- **Symptom:** Inspecting `qa-3031-f2-rewards.png` (an adventure combat session with `state.world != null`) revealed two layout issues absent in sandbox fixtures: (a) the centered top Initiative ribbon touched the left edge of `WorldHUD`'s `w-96` (`384 px`) right sidebar, and (b) `CombatLogPanel` embedded inside `WorldHUD` collapsed to a single line when `min-h-24` was removed to support collapsible top-right behavior in sandbox mode.
- **Root cause:** In adventure mode (`hasWorldSidebar`), the right `384 px` column is occupied by `WorldHUD`, shifting the effective free top-bar span leftward; meanwhile `CombatLogPanel` serves both floating sandbox mode (`collapsible={true}`) and embedded `WorldHUD` mode (`collapsible={false}`).
- **Fix:** Pass `hasWorldSidebar={Boolean(state.world)}` into `BattleHUD` to apply `sm:pr-[25rem]` on the 3-zone top bar and omit the duplicate floating log, and keep `min-h-24` on `CombatLogPanel` whenever `!collapsible`.

## 4. Browser QA harness alignment for full-bleed viewports & explicit `?zoom=` fixtures

- **Symptom:** After promoting the battle canvas to full-bleed `100%` viewport height (`controlsInset={0}`) and syncing hero scale (`defaultOrthoZoom: 29`), `scripts/qa.py` failed on three legacy harness assumptions:
  1. `scripts/qa_r3_cases.py` still asserted `frame.bottom` left room for the removed solid-black bottom controls bar (`controlsHeight + 24`).
  2. `scripts/qa_canvas.py` (`settled_canvas`) and `scripts/qa_controls_case.py` compared rendered zoom against `data-default-zoom` (`29`) even when the QA case URL explicitly requested `?zoom=24`.
  3. `scripts/qa_f3_case.py` line 63 used Playwright's default 5 s `to_be_enabled()` timeout on `End Turn` (unlike lines 62, 66, 70 which already used `15000 ms`) while `Command: Grovel` settled under SwiftShader.
- **Fix:** Updated `qa_r3_cases.py` to assert full-bleed canvas height (`abs(frame.height - innerHeight) < 1`), updated `qa_canvas.py` to honor explicit `?zoom=` query parameters before falling back to `data-default-zoom`, updated `qa_controls_case.py` to assert zoom restores to its initial fixture value, and raised line 63 of `qa_f3_case.py` to `timeout=15000`. All 10/10 browser QA regression cases pass.

## 5. Ear-auditing Foley SFX prevents mislabelled stock clips and synthetic fallbacks

- **Symptom:** Sven reported that dwarf-vs-goblin combat lacked distinct "spear hits shield" / "hammer hits body" Foley and *Fire Bolt* sounded nothing like fire (and selecting it sounded like unsheathing a sword).
- **Root cause:** Listening directly to the WAV files revealed `blunt_shield_impact.wav` was a mislabelled dagger whoosh, all hit/miss samples were metallic sword clashes, spells fell back to Web Audio sawtooth/sine oscillators, `BattleScene.tsx` omitted weapon/armor/shield context when calling `playCombatSfx`, and arming any action played `weapon_unsheathe.wav`.
- **Fix:** Curated, trimmed, peak-normalized, and ear-audited 38 new/updated Mixkit Free + OpenGameArt CC0 WAVs (43 total), introduced pure deterministic `map-visualizer/lib/combatAudioProfile.ts`, wired full weapon/armor/shield/d20 context from `BattleScene.tsx`, and added `playUiSfx("arm_spell")` (soft arcane shimmer) for spells/cantrips vs. `"arm"` for blades and `"click"` for blunt weapons.
