# M4 Spell-Summon Asset Batch (`otherworldly_steed` & `draconic_spirit`) — 16–17 December 2026

Complete Check A delivery, prompt log, SHA-256 inventory, and Check B/C integration brief for Model 4 of the 6-model parallel asset pipeline eliminating the two most jarring spell-summon visual stand-ins in `c:\Users\big10\projects\tactical-engine`:
- **`Find Steed`** (`otherworldly_steed`, Large `2×2`, `--target-height 190`, replacing `wild_shape_wolf` in `engine-backend/srd/c5_classes.py:186` and `engine-backend/game_district_summons.py:32`)
- **`Summon Dragon`** (`draconic_spirit`, Large `2×2`, `--target-height 195`, replacing `familiar_owl` in `engine-backend/srd/c5_l4_l6_spells.py:854`)

## Completion & Check A Verification Summary

- **Preflight:** Verified with `mcp-skills\.venv\Scripts\python.exe` (Pillow `12.3.0 OK`, both `assets_index.json` readable).
- **Full `asset-creation` Contract Completed (`64/64` frames + `8/8` `2048×256` sheets + `2/2` `384×512` 3:4 portraits + `2/2` `proposed-bindings.json`):**
  1. **`otherworldly_steed`** (`assets/sprites/summons/otherworldly_steed/`, Large `2×2`, `--target-height 190`, `--no-public-copy`):
     - `idle`, `attack` (rearing hoof strike), `defend` (lowered-head braced barding stance), `hit` (grounded recoil flinch) — **all 4/4 sheets `check_sheet.py` PASS (`32/32` frames)**.
     - Enclosed stirrup loops, rein loops, tail-crupper gaps, and raised-foreleg gaps cleared cleanly via `assets/sprites/summons/otherworldly_steed/void_seeds.json`.
     - Visually inspected all 4 gray/checker contact sheets (`tmp/visual-checks/m4-spell-summons/otherworldly_steed_{idle,attack,defend,hit}_contact.png`), all 8 `1_SW`/`7_SE` raw frames across all 4 poses, and `assets/sprites/portraits/otherworldly_steed/otherworldly_steed_portrait.png` (`384×512`).
  2. **`draconic_spirit`** (`assets/sprites/summons/draconic_spirit/`, Large `2×2`, `--target-height 195`, `--no-public-copy`):
     - `idle`, `attack` (lunging claw/bite rend), `defend` (wings swept forward like a shield wall), `hit` (grounded recoil flinch) — **all 4/4 sheets `check_sheet.py` PASS (`32/32` frames)**.
     - Enclosed curled-tail loops, wing-arch gaps, and horn/wing-claw pockets cleared cleanly via `assets/sprites/summons/draconic_spirit/void_seeds.json`.
     - Visually inspected all 4 gray/checker contact sheets (`tmp/visual-checks/m4-spell-summons/draconic_spirit_{idle,attack,defend,hit}_contact.png`), all 8 `1_SW`/`7_SE` raw frames across all 4 poses, and `assets/sprites/portraits/draconic_spirit/draconic_spirit_portrait.png` (`384×512`).
- **Exclusive Write-Scope Compliance:** Only paths under `assets/sprites/summons/otherworldly_steed/**`, `assets/sprites/summons/draconic_spirit/**`, `assets/sprites/portraits/otherworldly_steed/**`, `assets/sprites/portraits/draconic_spirit/**`, `tmp/visual-checks/m4-spell-summons/**`, and `prompts/2026-12-16-m4-spell-summons.md` were written. Never modified `assets_index.json`, `map-visualizer/**`, `engine-backend/**`, `PLAN.md`, or any other `assets/` folder; `--no-public-copy` passed on every `build_sheet.py` call; no commits/pushes/CI runs triggered.

---

## Locked Identity & Pose Prompts

### 1. `otherworldly_steed` (`--target-height 190`)

- **Grounding references:** `assets/sprites/beasts/black_bear/raw_frames/wild_shape_black_bear_0_S.png` (style/camera only), locked on `source_renders/otherworldly_steed_0_S.png`.
- **Identity lock:**
  > Isolated 1:1 full-body quadruped sprite, centered with generous pure `#000000` black void margin, NO floor, NO ground shadow, NO dust, NO glow, NO floating sparkles, NO rider, NO text. Elevated isometric camera ~40° down from horizontal. Grimdark photoreal PBR: muscular iron-grey and dapple-slate medieval destrier warhorse with dark charcoal braided mane (on horse's right side of neck) and tightly braided war-tail hanging straight down; riveted dull-steel chamfron faceplate with central diamond boss and diagonal scratch leaving eyes and muzzle clear; articulated steel neck crinet; riveted steel-and-boiled-leather pectoral chest guard with small tarnished brass side bosses; tarnished antique brass bridle and dark brown leather reins; heavy worn dark brown leather war-saddle with iron stirrups; riveted steel crupper over the rump; four sturdy iron-shod hooves planted compactly.
- **Pose locks (orbited from matching idle direction + pose `0_S` master):**
  - `attack`: Held rearing hoof strike — hind hooves planted firmly at center, forequarters reared upright with muscular forelegs striking forward/downward, compact taller-than-wide silhouette.
  - `defend`: Held braced barding stance — armored head lowered and tucked firmly toward riveted chest plate under arched steel crinet, ears pinned back, level grounded hooves on side profiles (`2_W`, `6_E`).
  - `hit`: Held impact recoil flinch — armored head jerking sharply up/aside with tense muzzle, shoulders jolted back, one forehoof lifted slightly off balance while three hooves remain grounded (never collapsed).
- **Portrait (`384×512` 3:4):** Classic CRPG painterly bust from `otherworldly_steed_0_S.png` against a moody overcast weathered-stone medieval courtyard dusk background (not `#000000` void).

### 2. `draconic_spirit` (`--target-height 195`)

- **Grounding references:** `assets/sprites/enemies/dragon_turtle/raw_frames/dragon_turtle_0_S.png` (style/scale texture/camera only), locked on `source_renders/draconic_spirit_0_S.png`.
- **Identity lock:**
  > Isolated 1:1 full-body four-legged dragon sprite, centered with generous pure `#000000` black void margin, NO floor, NO ground shadow, NO fire, NO flame, NO smoke, NO outer glow, NO magic aura, NO text. Elevated isometric camera ~40° down from horizontal. Grimdark photoreal PBR: compact menacing Large four-legged elemental dragon with weathered obsidian-charcoal and tarnished bronze-slate armored scales, ridged dorsal spine plates, weathered ash-bronze plated chest/belly, horned reptilian draconic head with swept-back dark bronze horn ridges, spiky cheek crests, toothed jaws, and fierce amber irises (no outer light bloom); angular dark slate-charcoal leathery bat-like wings folded tightly and arched high above back/shoulders (keeping silhouette roughly square so width ≤ 1.15× height and zero wingtips clip at 195px); four thick muscular clawed legs planted solidly on tile center; thick coiled spiked tail tucked closely behind hind legs.
- **Pose locks (orbited from matching idle direction + pose `0_S` master):**
  - `attack`: Held lunging claw-and-bite rend — jaws open snarling, one massive clawed forelimb swiping forward/downward while three clawed legs stay planted, wings compactly flared high above shoulders (zero fire breath).
  - `defend`: Held defensive wing-shield guard — crouched lower on four planted clawed legs with both heavy armored wings swept forward/inward across shoulders and flanks like a gargoyle shield wall, horned head tucked low glaring ahead.
  - `hit`: Held grounded impact recoil — horned head snapped sharply up/aside grimacing, shoulders twisted back, folded wings jostled asymmetrically upward (still compact inside square cell), one front claw lifted slightly while three legs stay grounded.
- **Portrait (`384×512` 3:4):** Classic CRPG painterly bust from `draconic_spirit_0_S.png` against a dark smoky volcanic-basalt and storm-ash painted background (not `#000000` void).

### Quadruped & Winged Engineering Notes Learned
- **Profile `foot_contact_x` clamping (`2_W`, `6_E`):** `build_sheet.py` computes `foot_contact_x` over the lowest 8px opaque band. On side-profile quadrupeds, if one front hoof steps even slightly lower than the hind hoof, `foot_contact_x` snaps to that single foot and fails `check_sheet.py` (`foot x` outside `128 ± 8`). Keeping front and hind hooves on the same horizontal ground line (or centering the near front claw beneath the torso on the dragon) guarantees `foot_x ≈ 128.0`.
- **Dragon wing arch vs. width-clamping:** Flat-lying wings on `2_W`/`6_E` make `width > 1.29× height`, forcing `fit_to_mage_cell` to shrink height below `195px`. Arching folded bat wings **high above the back** (gargoyle silhouette) locks `width ≈ height` and achieves exact `195px` height on all 8 angles with zero clipping.

---

## SHA-256 Digests (All 8 `PASS` Sheets + 2 Verified Portraits)

| Artifact | Check A | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| `assets/sprites/summons/otherworldly_steed/otherworldly_steed_spritesheet_2048x256.png` | **PASS** (`8/8` @190) | 308,135 | `d66dce52000aec0c48ab5739ddd9a9eabfaa6f12321f314acdb7ceda859fd3ac` |
| `assets/sprites/summons/otherworldly_steed/otherworldly_steed_attack_spritesheet_2048x256.png` | **PASS** (`8/8` @190) | 248,671 | `0350bccf8d6b318deabc8d181ec617c3e7090106b1dbc6da853f7f8fefe816a2` |
| `assets/sprites/summons/otherworldly_steed/otherworldly_steed_defend_spritesheet_2048x256.png` | **PASS** (`8/8` @190) | 336,319 | `1bde27a67f4ee9ebd49216b5dbfe5b5a91561375fe435e6d49ad4b3caa99a90b` |
| `assets/sprites/summons/otherworldly_steed/otherworldly_steed_hit_spritesheet_2048x256.png` | **PASS** (`8/8` @190) | 304,829 | `0a3b2b222fc1bbb49695532ad63d94836171fbf55dca9ff9b912138cd7227676` |
| `assets/sprites/portraits/otherworldly_steed/otherworldly_steed_portrait.png` | Verified (`384×512`) | 351,610 | `d10f25f33441b7ae5e0b423544f4011835c6c7f94d029a883c00893bff451bcf` |
| `assets/sprites/summons/draconic_spirit/draconic_spirit_spritesheet_2048x256.png` | **PASS** (`8/8` @195) | 407,364 | `56e0d9f120da350ccc3be8ecf8625fab055dc2ecae1787cdaaa34519c2c55107` |
| `assets/sprites/summons/draconic_spirit/draconic_spirit_attack_spritesheet_2048x256.png` | **PASS** (`8/8` @195) | 412,493 | `2ffec468b31820f1e12a17fc169a7e90e27bc0e20b136a2ad20d54bc7672f61e` |
| `assets/sprites/summons/draconic_spirit/draconic_spirit_defend_spritesheet_2048x256.png` | **PASS** (`8/8` @195) | 434,647 | `3a23bb51a88be6cec0cf380df9fcf751426249c31919e5b030385f7a7057bb1d` |
| `assets/sprites/summons/draconic_spirit/draconic_spirit_hit_spritesheet_2048x256.png` | **PASS** (`8/8` @195) | 406,475 | `7aa114c53148bd083be32fe20097094ecbaceb7db09261d3e202fcf91f4d6b08` |
| `assets/sprites/portraits/draconic_spirit/draconic_spirit_portrait.png` | Verified (`384×512`) | 360,020 | `72093044d7a22bfe53e370532d12ee2af324dbc7e17d76fd4a3e87c62a45ae93` |

---

## Check B & Check C Integration Notes (for Integrator Pass)

1. **Index & Sync (`assets_index.json` → `scripts/sync_assets.py --write`):**
   - Merge both sprite stems (`otherworldly_steed`, `draconic_spirit`) with their `poses` (`idle`, `attack`, `defend`, `hit`) and portrait entries (`role: "portrait"`, `aspect: "3:4"`) per `assets/sprites/summons/*/proposed-bindings.json`.
   - Run `scripts/sync_assets.py --write` to sync sheets, `raw_frames/`, and portraits into `map-visualizer/public/assets/` and regenerate `map-visualizer/lib/generated-assets.ts` (`IDLE`, `POSES`, `PORTRAITS`).
2. **Types & Debug Check Registration:**
   - Add `"otherworldly_steed"` and `"draconic_spirit"` to `UnitKind` in `engine-backend/models.py` and `map-visualizer/lib/types.ts`.
   - Register `?check=otherworldly_steed` and `?check=draconic_spirit` in `engine-backend/game.py` and `engine-backend/main.py` (spawning Large `2×2` adjacent to the mage facing `"S"`).
3. **Eliminate Backend Stand-Ins (3 exact lines):**
   - `engine-backend/srd/c5_classes.py:186` (`make_steed_unit`): replace `kind="wild_shape_wolf"` → `kind="otherworldly_steed"`.
   - `engine-backend/game_district_summons.py:32` (`_SUMMON_SPECS["steed"]`): replace `"wild_shape_wolf"` → `"otherworldly_steed"` (required for `validate_arena_summon` custody verification!).
   - `engine-backend/srd/c5_l4_l6_spells.py:854` (`make_draconic_spirit_unit`): replace `kind="familiar_owl"` → `kind="draconic_spirit"`.
   - Update any backend unit tests asserting `steed.kind == "wild_shape_wolf"` or `spirit.kind == "familiar_owl"`.
4. **Separate 1-Line Stand-In Bug Observed (`Animate Dead` Zombies):**
   - In `engine-backend/srd/c5_l3_remaining.py:713`, `make_animated_undead(..., kind: Literal["skeleton", "zombie"] = "skeleton")` hardcodes:
     ```python
     kind="skeleton",  # Existing sprite asset stem in assets_index.json
     ```
     even when `is_zombie` is `True`, despite `zombie` (`assets/sprites/enemies/undead/zombie/zombie_spritesheet_2048x256.png`) already existing in `assets_index.json` and `IDLE`. Changing line 713 to `kind="zombie" if is_zombie else "skeleton"` eliminates the skeleton stand-in for animated zombies immediately with zero new art required.
5. **Live Visual Verification (Check B + Check C):**
   - Run Playwright MCP on `?check=otherworldly_steed` and `?check=draconic_spirit`: capture all 4 camera yaws (`E` × 3) for idle, default-camera crops for `?pose=attack`, `?pose=defend`, `?pose=hit`, and verify both `384×512` HUD portraits appear in the party bar / inspect panel with zero ghosting, clipping, or console/network errors.
   - Downed art is not commissioned; confirm the renderer's standard downed fallback during Check B.

Rules attribution: [NOTICE](../NOTICE).
This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
