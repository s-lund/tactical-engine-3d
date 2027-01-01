# Vampire Spawn — Medieval Dark-Fantasy 2D Asset Redesign (1 January 2027)

Replaced all 2D assets for `vampire_spawn` (`32` source renders across `idle`/`attack`/`defend`/`hit`, `32` `256x256` raw frames, `4` `2048x256` 8-direction sheets, and the `384x512` 3:4 CRPG HUD portrait; plus refreshed `map-visualizer/public/assets/`, `map-visualizer/lib/generated-assets.ts` at `?v=3`, and Godot 2D portrait/sprites) to remove the prior 17th-century frock-coat/cravat/cavalier-boot pirate silhouette and ground the creature in grimdark 12th–14th century medieval fantasy.

## Identity Lock

- **Role:** Century-entombed Deeper Undercastle medieval Vampire Spawn thrall (`SRD 5.2 Vampire Spawn`, `Monsters -> Vampire Spawn`, pp. 331–332, `rules/SRD_CC_v5.2.pdf`; `Blackmarsh — Castle Blackmarsh Intrigue`).
- **Face & Hair:** Cadaverous ash-pale gaunt face with hollow sunken cheeks, sharp cheekbones, pointed ears, furrowed brow, deep-set shadowed eyes with muted dark crimson irises (no neon glow), subtle sharp fangs, thin lank shoulder-length dusty charcoal-black medieval hair swept back behind the ears.
- **Medieval Gear (zero 17th-century coat/lapels/buttons/cravat/folded boots):**
  - Faded dried-oxblood tattered split-front medieval woolen surcoat laced up the upper chest with dark leather cord, frayed and grave-stained at the hems.
  - Tarnished dark-iron medieval chainmail hauberk visible at the neck, sleeves, and front split, topped with slim pitted dull-iron medieval shoulder pauldrons.
  - Compact tattered charcoal-black coarse-wool hooded cloak (hood resting down behind the neck, compact close-hanging drape) fastened at the left collarbone by a single tarnished dull-iron ring brooch.
  - Weathered dark-brown medieval leather belt (buckle slightly right of center, strap tongue hanging down left hip), dark-brown leather forearm vambraces, unarmed bare gaunt ash-pale sinewy hands with long dark razor claws, dark charcoal woolen trousers, and straight strapped dark-brown medieval leather boots.
- **Camera & Style:** Elevated isometric ~40° downward camera matching `assets/sprites/characters/player/fighter/source_renders/fighter_0_S.png`, photoreal grimdark PBR lighting, pure solid `#000000` background void (sprites) and dark painted medieval stone crypt vault arches (3:4 portrait).

## Idle South Body Landmarks (`vampire_spawn_0_S.png`, 1024x1024)

- Opaque bounding box: `x=[314, 707]` (`394px` wide, centered at `x=510.5`), `y=[57, 949]` (`893px` tall).
- Normalized vertical landmarks: crown `y ≈ 0.056`, pauldrons/shoulders `y ≈ 0.195`, leather belt `y ≈ 0.425`, surcoat hem `y ≈ 0.67`, boot soles `y ≈ 0.927`.

## Pose & Orbit Prompts Summary

1. **Idle (`S, SW, W, NW, N, NE, E, SE`):** Generated `0_S` from `fighter_0_S.png` (camera/lighting/PBR style ref only), then anchored `1_SW`, `7_SE`, `4_N` from `0_S`, then orbited `2_W`, `3_NW`, `5_NE`, `6_E` from adjacent approved idle views.
2. **Attack (`attack_0_S..7_SE`):** Ferocious unarmed claw-and-fang strike — snarling open fanged mouth, right clawed arm slashing forward/downward across front, left clawed arm raised curled back ready to rake, compact taller-than-wide planted stance. Refined `attack_7_SE` stance balance so `foot_contact_x` and `center x` stay within `check_sheet.py` bounds.
3. **Defend (`defend_0_S..7_SE`):** Grounded defensive crouch with hunched shoulders, taut glare, cloak pulled tight, and both leather-vambraced forearms with open claws raised across the chest to parry/deflect (no added shield/weapon).
4. **Hit (`hit_0_S..7_SE`):** Reeling backward from heavy impact — torso twisted back off-balance, head snapped back in a pained fang-baring grimace, arms flung slightly open within a compact taller-than-wide silhouette, knees staggered with both boots planted upright (not a death crumple).
5. **Lighting Polish Pass:** Illuminated deep inner-cloak folds and shadowed trousers beneath the surcoat hem as solid cool-lit medium-dark slate-charcoal wool on `idle 1_SW`/`7_SE`, `attack 1_SW`/`7_SE`, `defend 7_SE`, and `hit 1_SW`/`2_W`/`7_SE` so `build_sheet.py`'s `BG_LUMA = 8` edge flood removes only the `#000000` outer void without carving inner-cloak cutouts.
6. **Portrait (`vampire_spawn_portrait.png`, 384x512):** 3:4 oil-painted grimdark CRPG head-and-shoulders bust derived from `vampire_spawn_0_S.png` (referencing `autarch_elana_portrait.png` strictly for painterly CRPG bust framing/finish) set against dark slate-gray stone crypt vault arches.
7. **Downed Fallback:** No custom downed sheet commissioned; enemy downed rendering continues to use the existing renderer fallback (`humanoid_downed`).

## Shipped Assets & SHA-256 Digests

| Asset | Size / Cell | Check | Path | SHA-256 |
|---|---|---|---|---|
| Idle 8-dir sheet | `2048x256` (`210px` cell) | `check_sheet.py` PASS | `assets/sprites/enemies/vampire_spawn/vampire_spawn_spritesheet_2048x256.png` | `2e163200f03250a9f7cd71cf9eb7fb89d5d49e23b796b32513a38e77adc06746` |
| Attack 8-dir sheet | `2048x256` (`210px` cell) | `check_sheet.py` PASS | `assets/sprites/enemies/vampire_spawn/vampire_spawn_attack_spritesheet_2048x256.png` | `8f342bbe98d55e0add478013c9cfd42944646bc22f06c416ccf73638d9a7f358` |
| Defend 8-dir sheet | `2048x256` (`210px` cell) | `check_sheet.py` PASS | `assets/sprites/enemies/vampire_spawn/vampire_spawn_defend_spritesheet_2048x256.png` | `0ef2df7ce602f1e5a3f982ce67b054ad3bc3689631e12a55f0db8108d777a77d` |
| Hit 8-dir sheet | `2048x256` (`210px` cell) | `check_sheet.py` PASS | `assets/sprites/enemies/vampire_spawn/vampire_spawn_hit_spritesheet_2048x256.png` | `c3e9ebbe4aa2c7f6c43c7221089d929bc48d055dbd0ccd52d1063c02e9ee56c3` |
| 3:4 CRPG Portrait | `384x512` (`3:4`) | Live HUD verified (`?v=3`) | `assets/sprites/portraits/vampire_spawn/vampire_spawn_portrait.png` | `35f74532534d5b90c86729c087f4f2fba87f34f78b2dfaed479f9830af5af7e3` |
