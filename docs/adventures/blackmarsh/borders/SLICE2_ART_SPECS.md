# Blackmarsh Borders — Pending Art Commission Specs (Blocked Only by Image-Gen Quota)

**Status:** Ready to execute immediately after image-generation quota resets (on 10 December 2026 `image-generator` returned `HTTP 429 RESOURCE_EXHAUSTED`, ~4h reset window, after generating the 5 Slice 1 scenes and 33 Troll renders + portrait).  
**Isolation rule:** Stage all outputs strictly inside `assets/sprites/enemies/{ochre_jelly,black_pudding}/`, `assets/sprites/portraits/`, and `assets/scenes/blackmarsh_borders/` with local `proposed-bindings.json`; do **not** edit `assets_index.json` or `map-visualizer/` until sequential integration.

---

## 1. Ochre Jelly (`0309` Ruined Wizard's Keep)

- **Target directories:**
  - `assets/sprites/enemies/ochre_jelly/ochre_jelly/` (4 poses × 8 directions `2048×256` RGBA binary-alpha sheets, `target_height = 180`)
  - `assets/sprites/portraits/ochre_jelly/ochre_jelly_portrait.png` (`384×512` 3:4 opaque RGB)
- **Build / Check commands (use `mcp-skills\.venv\Scripts\python.exe` with 6px JPEG perimeter zeroing first):**
  ```powershell
  python .agents\skills\asset-creation\scripts\build_sheet.py --stem ochre_jelly --pose <idle|attack|defend|hit> --target-height 180 --asset-dir assets\sprites\enemies\ochre_jelly\ochre_jelly --no-public-copy
  python .agents\skills\asset-creation\scripts\check_sheet.py --stem ochre_jelly --pose <idle|attack|defend|hit> --target-height 180 --asset-dir assets\sprites\enemies\ochre_jelly\ochre_jelly
  ```
- **Visual Identity Lock (South master `ochre_jelly_0_s`):**
  - Elevated ~40° three-quarter isometric view on pure `#000000` pitch-black void, NO floor/shadow/eyes/face/skull/text.
  - Towering heavy rearing amorphous mound of translucent amber-ochre and mustard-gold acidic jelly, surging forward with a clear directional crest/prow, two stubby bulbous pseudopod lobes on front flanks, trailing wet ooze tail behind, suspended translucent bubbles, dark organic flecks, crisp rim light.
  - Pose differentiation across all 8 angles (`S, SW, W, NW, N, NE, E, SE`):
    - `idle`: compact balanced surging mound (`height ~ width`).
    - `attack`: forward-lashing thick amber pseudopod whip thrusting ahead toward facing direction.
    - `defend`: flattened denser huddled mound bracing against impact, thick outer membrane rippling.
    - `hit`: jolted shuddering recoil with amber droplets/crest flung backward and split-seam ripple across center.

---

## 2. Black Pudding (`0309` Old Great Hall)

- **Target directories:**
  - `assets/sprites/enemies/black_pudding/black_pudding/` (4 poses × 8 directions `2048×256` RGBA binary-alpha sheets, `target_height = 180`)
  - `assets/sprites/portraits/black_pudding/black_pudding_portrait.png` (`384×512` 3:4 opaque RGB)
- **CRITICAL PIPELINE CONTRAST RULE (`build_sheet.py` `BG_LUMA = 8`):**
  - Body MUST be glossy dark obsidian-charcoal / slate-indigo / oil-slick gunmetal (`RGB ~ 28–75`) with **crisp pale slate-silver and faint sickly-teal specular rim highlights along every outer contour** so `punch_background()` never tunnels into the body silhouette against the `#000000` background void.
- **Visual Identity Lock (South master `black_pudding_0_s`):**
  - Massive rearing amorphous mass of glistening corrosive tar-ooze with a high billowing directional front crest, curling glossy pseudopod ridges, bubbling surface blisters, and thin caustic vapor wisps hugging the body. No eyes, face, bones, floor, or text.
  - Distinct 4 poses: `idle` (billowing mound), `attack` (rearing caustic pseudopod slam extending forward), `defend` (compressed braced tar-dome), `hit` (splashing shock-ripple recoil with glistening fissure line).

---

## 3. Dedicated NPC HUD Portraits (3:4 `384×512` Opaque RGB)

| Portrait Path | Character & Source Anchor | Visual Brief (Grounded Dark Painterly CRPG, No Text/Border) |
| --- | --- | --- |
| `assets/sprites/portraits/high_captain_sinerian/high_captain_sinerian_portrait.png` | **High Captain Sinerian** (`0407` Blackoak Castle, RTF L170: `Ftr4/Mu6 L, Elf`) | Stern weathered **Elven** veteran fighter-mage & Ranger commander (sharp elven features, visible pointed ears, silver-streaked dark hair tied back, calm watchful pale eyes); moss-green hooded wool cloak with tarnished bronze oak-leaf clasp over scarred boiled leather & subtle rune-etched silver gorget; dim hearthlight & misty pines behind. |
| `assets/sprites/portraits/sir_causari/sir_causari_portrait.png` | **Sir Causari** (`1113` Inuacus Keep, RTF L288–290: lawful castellan, NOT a villain) | Dignified weathered human knight in late 40s (iron-grey close-cropped beard, wind-chapped honest eyes); salt-dulled steel gorget & pauldrons over dark navy-and-slate wool surcoat with modest silver trim; cold sea-mist battlement twilight behind. |
| `assets/sprites/portraits/harbormaster_halvor/harbormaster_halvor_portrait.png` | **Halvor** (`0912` Fishing Island, authored signal-warden) | Rugged middle-aged coastal fisherman & tower warden (salt-streaked russet-grey beard, knit wool cap, thick oiled-canvas storm coat); warm brass lantern light against sea-fog and timber pilings. |
| `assets/sprites/portraits/sigrun_the_boneless/sigrun_the_boneless_portrait.png` | **Sigrun the Boneless** (`0107` Brigand March, RTF L152: `Ftr9` warleader) | Fierce gaunt battle-hardened human veteran warleader (pale hard eyes, braided grime-streaked ash-blond hair, jaw scar); scarred lamellar-and-chainmail over dark wolf-fur mantle, weathered iron pauldron, pine campfire embers behind. |
| `assets/sprites/portraits/lord_maracan/lord_maracan_portrait.png` | **Lord Maracan** (`1316` Jorvik, RTF L318–323: `Ftr11, C` ruler) | Calculating polished human lord in early 50s (neatly trimmed grey-streaked goatee, sharp assessing eyes, faint politic smile); dark crimson-and-charcoal embroidered velvet doublet over concealed fine mail collar and silver signet clasp; candlelit fortified timber-and-stone manor behind. |

---

## 4. Slice 2 Exploration Scene Paintings (`1344×756` Opaque RGB PNG)

All staged into `assets/scenes/blackmarsh_borders/` with entries added to `assets/scenes/blackmarsh_borders/proposed-bindings.json`:

1. `wizards_ooze_keep-v1.png` (`0309` Ruined Wizard's Keep): Crumbling thousand-year Bright Empire stone keep overgrown by dark marsh pines; collapsed arched portico opening onto acid-pitted flagstones, toppled carved columns, shattered glass alembics on a ruined dais, overcast mist through high lancet windows. Empty of monsters/people.
2. `sigrun_march_road-v1.png` (`0107` Sigrun's Brigand March Road): Muddy rutted northern pine ridge road with deep wagon tracks, abandoned picket stakes, trampled heather, and distant faint lines of blue campfire smoke behind a wooded rise. Empty of soldiers/units.
3. `jorvik_manor-v1.png` (`1316` Jorvik Fortified Market & Manor): Coastal frontier palisade village atop stone footings, steep timber-gabled market stalls, hanging iron lanterns, damp cobbled square climbing toward a stout stone-and-timber manor hall overlooking grey bay mist. Empty of prominent foreground actors.
