# Milestone 3 Combat Feel & Live Playtest Pitfalls

**Context:** Milestone 3 (Phases 5 + 7 — Combat Feel & Soundscape) added procedural attack/hit choreography, floating damage numbers, GPU-instanced battle decals, F7 reaction spotlighting, ambient particles, and Web Audio synthesis/ambience.

## 1. Cold sprite-sheet Suspense can starve floating combat numbers

- **Symptom:** During live Playwright playtesting (without `?visualQA=1`), clicking `Skip` on F7 Shield or casting Fire Bolt settled combat cleanly, yet no `[data-floating-number]` DOM element ever appeared on screen.
- **Root cause:** On a unit's first attack or hit in a session, `SpriteBillboard` switches from `idle` to `attack`/`hit` and React `<Suspense>` fetches the pose PNGs. On SwiftShader or cold disk caches, that fetch + decode can stall rendering for `> 900 ms`, causing a `DamageNumbers` entry keyed only on `createdAtMs` to expire before its first painted frame. In addition, placing `triggerCombatImpact` directly inside `BattleScene`'s playback `useEffect` dependency list allowed state polls to cancel the melee impact timeout before it fired.
- **Fix:** Stamp `firstRenderedAtMs` on the first painted animation frame inside `map-visualizer/components/DamageNumbers.tsx` (and advance `pruneFloatingNumbers` against `firstRenderedAtMs ?? createdAtMs` in `map-visualizer/lib/combatJuice.ts`), keep `triggerCombatImpact` and `onSettleCombat` behind refs in `BattleScene.tsx`, and increase `LOOK.juice.numbers.durationMs` to `1150 ms` (`fadeMs: 350`). Covered by a unit regression test in `map-visualizer/lib/combatJuice.test.ts` and live Playwright playtesting.

## 2. `overflow-y-auto` HUD sidebars clip `position: absolute` popovers

- **Symptom:** Inspecting the live playtest screenshot of `AudioControls` opened from `BattleHUD` showed the bottom `Reduce motion` checkbox clipped off inside the right-hand HUD sidebar.
- **Root cause:** `BattleHUD`'s side panel uses `overflow-y-auto`, which clips any descendant dropdown positioned with `position: absolute` inside its scroll container.
- **Fix:** Anchor the `Sound & Motion` popover with `position: fixed` and viewport-clamped coordinates derived from `gearRef.current.getBoundingClientRect()` (updating on window resize/scroll).

## 3. Keep sibling imports inside `map-visualizer/lib/` relative

- **Symptom:** `scripts/verify.py` failed to execute the new `map-visualizer/lib/combatJuice.test.ts` suite with `Cannot find module '@/lib/...'`, even though `tsc --noEmit` and Next.js builds succeeded.
- **Root cause:** `scripts/verify.py` compiles `map-visualizer/lib/*.ts` directly via `tsc` (`--module commonjs`) into a temporary directory and runs each `*.test.js` under Node. Raw `tsc` does not rewrite TypeScript `@/lib/...` path aliases in emitted CommonJS `require()` calls.
- **Fix:** Always use relative `./...` imports between sibling files in `map-visualizer/lib/`.

## 4. Check explicit `damageType` before ability-ID substrings

- **Symptom:** `combatJuice.test.ts` caught `resolveDamageTypeColor("radiant", "sacred_flame", LOOK)` returning fire (`#E07A34`) instead of radiant (`#F0D27A`).
- **Root cause:** Concatenating `damageType` and `abilityId` into one string caused the `"flame"` check to match `"sacred_flame"` before checking `"radiant"`.
- **Fix:** Resolve explicit backend `damage_type` first in both `map-visualizer/lib/combatChoreography.ts` and `map-visualizer/lib/audioEngine.ts`, and only fall back to `abilityId` keyword matching (with `radiant`/`sacred` ordered before `fire`/`flame`) when `damage_type` is absent.
