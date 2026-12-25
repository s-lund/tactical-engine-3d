# Model 2 — Smoking Bay Scene Plates & 3:4 CRPG NPC Portraits (16 December 2026)

Delivery, prompt, SHA-256, and visual-inspection log for Model 2 of the 6-model parallel asset pipeline:
- **6 bespoke 16:9 Smoking Bay scene/map paintings** (`1344×756` opaque RGB PNG)
- **9 bespoke 3:4 CRPG NPC bust portraits** (`384×512` opaque RGB PNG: 5 Smoking Bay + 4 earlier district stand-in replacements)
- **Proposed bindings manifest:** [`assets/scenes/blackmarsh_smoking_bay/proposed-bindings-m2.json`](../assets/scenes/blackmarsh_smoking_bay/proposed-bindings-m2.json)

All 6 previously shipped Smoking Bay `-v1.png` plates, `assets_index.json`, `engine-backend/**`, `map-visualizer/**`, `PLAN.md`, and Model 3 assets (`azure_king`, `sapphire_enchantress`) remain completely untouched.

---

## Style References Inspected Before Generation

- Scenes: `assets/scenes/blackmarsh_smoking_bay/maelstrom_0909-v1.png`, `imperial_fleet_1112-v1.png`, `azure_grottos_2416-v1.png`, `mermaid_lagoon_2114-v1.png`, and `assets/scenes/blackmarsh_vasan/vasan_coast_map-v1.png`
- Portraits & Sprite Identity: `assets/sprites/portraits/dragon_turtle/dragon_turtle_portrait.png`, `assets/blackmarsh/mara.png`, `assets/blackmarsh/undercastle/ilvaren.png`, `assets/sprites/portraits/bandit_short_sword/bandit_short_sword_portrait.png`, `assets/sprites/portraits/cultist_fanatic/cultist_fanatic_portrait.png`, and `assets/sprites/enemies/bandits/crossbow/raw_frames/river_bandit_crossbow_0_S.png`

---

## SHA-256 Digests & Validation Summary

Every asset was exported to opaque `RGB` PNG (`optimize=True`, Lanczos resample where scaled) and verified against `scripts/validate_assets.py`'s `image_size()` + PNG `IHDR` header check (`1344×756` for all 6 scenes; `384×512` exact 3:4 for all 9 portraits).

### A. 6 Smoking Bay Scene / Map Paintings (`1344×756`, 16:9 RGB PNG)

| Artifact | Size | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| `assets/scenes/blackmarsh_smoking_bay/smoking_bay_chart-v1.png` | `1344×756` | 1,738,452 | `b38c2ad8a67a91200d4e416b0992828b025cacd2a582e90548f948886d945241` |
| `assets/scenes/blackmarsh_smoking_bay/harbor_viz_club_0913-v1.png` | `1344×756` | 1,596,739 | `7f1ecebe11517c0638acc16dd1bc027969d8296579dae376fff4a354b43a4bdd` |
| `assets/scenes/blackmarsh_smoking_bay/neptar_grotto_1107-v1.png` | `1344×756` | 1,582,781 | `0d78ac601ccdbe28d58cf7630eb94f4d27e33d8a25687d2600121a562bcf3569` |
| `assets/scenes/blackmarsh_smoking_bay/ochre_lagoon_1816-v1.png` | `1344×756` | 1,553,937 | `4bdb401fa102736cf231d36daa3ab6e860943ad218f1343a6fafa1d76d59dbd9` |
| `assets/scenes/blackmarsh_smoking_bay/ochre_ship_2618-v1.png` | `1344×756` | 1,652,913 | `c8860de2c841c0025186385845de887ac4adca1f28e81f81d73a6326b94d1dbd` |
| `assets/scenes/blackmarsh_smoking_bay/crystalline_trench_2714-v1.png` | `1344×756` | 1,596,609 | `fc941824878cb9b63c9293c86d42cc31a4195ced7dd3c96806e4f1cb5c5e1934` |

### B. 9 CRPG Bust Portraits (`384×512`, exact 3:4 RGB PNG)

| Artifact | Size | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| `assets/sprites/portraits/lord_travvarn/lord_travvarn_portrait.png` | `384×512` | 309,184 | `daf059ab1b605d42ab1f9c57ea530a7700d7562ddb574fb308fa6ae6fd7ca7d3` |
| `assets/sprites/portraits/archon_devers/archon_devers_portrait.png` | `384×512` | 319,374 | `f2e16ed200971c12309d96e6549f4d73aa749ffb959090ff51c3816edf4310c9` |
| `assets/sprites/portraits/king_neptar/king_neptar_portrait.png` | `384×512` | 344,739 | `e6ae08fbc66879c927b5249507fbfdb3f7bc92597d61be7e2f3955a4f74a45bd` |
| `assets/sprites/portraits/smoking_bay_mermaid/smoking_bay_mermaid_portrait.png` | `384×512` | 355,268 | `7a6f3699b4cdc89fe94f051a11d3a3646b7d4382ba005cbb5c65a06ee11fe859` |
| `assets/sprites/portraits/thil_cowled/thil_cowled_portrait.png` | `384×512` | 312,386 | `d08394421d24b6368ad55f9f571e748c7f8ec8e7a9b960da21fe8106816a5fb7` |
| `assets/sprites/portraits/river_bandit/river_bandit_portrait.png` | `384×512` | 302,199 | `88d7a50575ebcd7dcb9081168cee8ead9fe436aebfaab1bc6454c9af1a73c894` |
| `assets/blackmarsh/tavin.png` | `384×512` | 324,169 | `9ecd3695620b4fd70628975f3379d4e4f78ca48c5dd2d267c282b0f8d5919774` |
| `assets/blackmarsh/bera.png` | `384×512` | 311,119 | `97b735d5e125222ff99dd0dd91576d9a894e3a2e1eeb12e441ce277e229ab473` |
| `assets/blackmarsh/undercastle/sefton.png` | `384×512` | 320,709 | `b5b353672a212c7ede43a742b576e71ae18d6d87e9ae275a48063492f1243644` |

---

## Prompts & Visual Inspection Notes (All 15 Final PNGs Read via `read_file`)

### Scenes

1. **`smoking_bay_chart-v1.png`**
   - **Prompt summary:** 16:9 hand-painted parchment/maritime nautical chart matching `vasan_coast_map-v1.png` blended with weathered ink and muted slate-teal sea wash; western headland keep & harbor docks (`0913`), swirling maelstrom & wreck shoals, moonlit tide-pool mermaid isle, six dark pillars on shallow shoal, sheltered dragon-turtle cove, eastern seamount with depth rings, foaming abyssal trench on far right, unlabelled star compass rose & rhumb lines, zero text/letters/UI.
   - **Visual check (PASS):** All 8 Smoking Bay geographic landmarks read clearly (exact count of 6 dark pillars on the central-east bank, coiled leviathan shadow in the sheltered cove, western keep & timber piers, vortex with broken hulls, seamount contours, foaming eastern chasm). Compass rose has zero letters; zero English text or labels anywhere.

2. **`harbor_viz_club_0913-v1.png`**
   - **Prompt summary:** 16:9 grimdark oil-and-gouache CRPG illustration matching `maelstrom_0909-v1.png` / `imperial_fleet_1112-v1.png`; rain-slick stone harbor quay of Castle Blackmarsh, moored coastal cutters on choppy grey-green water, half-timber & steep-slate Viz Club & Emporium waterfront facade with warm amber oil lanterns and leaded windows, castle curtain wall in storm mist, zero text/signage.
   - **Visual check (PASS):** Coherent harbor quay masonry, wet cobblestone reflections, believable cutter rigging, restrained amber lantern pools on rain-streaked stone and half-timbering, brooding castle silhouette in mist, zero text or signage.

3. **`neptar_grotto_1107-v1.png`**
   - **Prompt summary:** 16:9 grimdark underwater limestone grotto matching `azure_grottos_2416-v1.png`; swaying dark kelp fronds, pale diffused surface light shafts through ceiling fissure, carved reef-stone & coral funeral bier draped in dark sea-silk shroud hung with pale shell garlands, upright maritime tridents/spears planted in vigil, zero text/characters.
   - **Visual check (PASS):** Solemn underwater atmosphere with clear focal hierarchy on the draped reef bier, shell garlands, and flanking tridents/spears; coherent underwater light shafts and kelp silhouettes; zero text.

4. **`ochre_lagoon_1816-v1.png`**
   - **Prompt summary:** 16:9 grimdark underwater seabed illustration (40 ft depth) matching `imperial_fleet_1112-v1.png`; murky emerald-teal lagoon floor, barnacle-crusted broken Ochre Empire caravel hull with tattered faded ochre sailcloth, scattered iron-bound supply chests and amphorae, dark kelp-choked basalt crevices.
   - **Visual check (PASS):** Crisp broken hull geometry, muted faded ochre sailcloth on snapped yardarm, detailed iron-bound chests (one half-open with faint dull coin glint) and amphorae on seabed silt, ominous dark flanking reef crevices, zero text.

5. **`ochre_ship_2618-v1.png`**
   - **Prompt summary:** 16:9 grimdark stormy sea deck painting matching `maelstrom_0909-v1.png`; wet oak mid-deck of an Ochre Empire search galley looking toward forecastle and rigging, billowing salt-stained ochre-dyed canvas sails, iron-rimmed crimson-and-ochre dragon-crest pennants, grim armed watch in dark iron-and-ochre scale with polearms and shields, choppy grey-green swells.
   - **Visual check (PASS):** Strong maritime perspective along wet deck planks, cohesive ochre sails and tattered dragon banners, well-proportioned armored watch along both gunwales, stormy Smoking Bay swells, zero text.

6. **`crystalline_trench_2714-v1.png`**
   - **Prompt summary:** 16:9 grimdark abyssal underwater trench (100 ft depth); sheer dark basalt chasm, colossal faceted smoky-quartz and glacier-teal skeletal ribs, segmented mineral vertebrae, barnacle-encrusted fractured crystal skull half-buried in volcanic silt, dense foaming hydrothermal vent bubbles rising from floor fissures, no neon glow.
   - **Visual check (PASS):** Cohesive geological scale and translucent smoky-quartz/glacier-teal facets matching `crystalline_skeleton_portrait.png` palette, convincing rising vent-bubble plumes, dark basalt gloom with no neon glow, zero text.

### Portraits

7. **`lord_travvarn_portrait.png`**
   - **Prompt summary:** 3:4 grimdark oil CRPG bust of Lord Travvarn (`2618`, Ochre Empire Myrmidon Ftr7); stern middle-aged commander, rain-damp grey-templed dark hair, short weathered beard, lacquered muted ochre-and-iron scale armor, weathered bronze dragon-knot clasp, wet timber ship railing and stormy sea mist backdrop.
   - **Visual check (PASS):** Authoritative facial anatomy, detailed riveted ochre-iron scale chest and pauldron, bronze wyrm-knot clasp, dark painted stormy deck backdrop, exact 3:4 bust framing.

8. **`archon_devers_portrait.png`** *(generated on retry after initial transient HTTP 429 capacity error)*
   - **Prompt summary:** 3:4 grimdark oil CRPG bust of Archon Devers (`2618`, Church of Sarrath Clr5); austere storm-weathered older cleric, heavy damp charcoal hood over oxidized iron chainmail and dark ochre-trimmed vestments, hammered iron draconic medallion on thick chain, rain-streaked ship cabin timbers backdrop.
   - **Visual check (PASS):** Convincing austere expression beneath hooded brow, clean chainmail link detail, crisp round hammered-iron winged dragon medallion, dark painted timber cabin background, exact 3:4 bust framing.

9. **`king_neptar_portrait.png`**
   - **Prompt summary:** 3:4 grimdark oil CRPG bust of King Neptar (`1107`, grieving merman king Ftr4); regal aged sea-weathered merman with slate-teal scales and neck gill slits, silver-streaked wet hair/beard, dark bone-and-pale-coral circlet crown, heavy sorrowful eyes, barnacle-scarred bronze pauldrons, maritime trident behind shoulder, dim teal-slate grotto backdrop.
   - **Visual check (PASS):** Deeply expressive grieving eyes, seamless blend of slate-teal cheek/neck scales and gill slits, detailed bone-coral crown and three-pronged trident behind shoulder, dark underwater grotto backdrop, exact 3:4 bust framing.

10. **`smoking_bay_mermaid_portrait.png`**
    - **Prompt summary:** 3:4 grimdark oil CRPG bust of Moonlit Mermaid (`2114`) matching `mermaid_lagoon_2114-v1.png`; eerie classical coastal mermaid emerging from dark moonlit tide-pool water, pale sea-mist complexion, subtle iridescent slate-teal scales on cheeks/shoulders, dark kelp-woven raven hair, cupping two pale pearlescent Viz seashells near collarbone, moonlit sea-crag arches backdrop.
    - **Post-process & visual check (PASS):** Applied gentle balanced 3:4 crop `(0.09, 0.11, 0.91, 0.93)` before Lanczos downscale to `384×512` so head scale matches companion CRPG busts while preserving both 5-fingered hands, pearlescent seashells, kelp draping, rippling tide-pool water, and Smoking Bay sea arches. Coherent anatomy, haunting nocturnal mood, no neon glow.

11. **`thil_cowled_portrait.png`**
    - **Prompt summary:** 3:4 grimdark oil CRPG bust of Thil the Cowled (`0913`, Viz Club & Emporium); shrewd middle-aged arcane broker in damp charcoal wool hood and weathered leather collar, dim warm amber lantern light catching sharp calculating eyes and a small raw pale-crystalline Viz shard held in dark leather-gloved fingers, waterfront timber-and-stone parlor with leaded window and oil lantern backdrop.
    - **Visual check (PASS):** Sharp shrewd gaze, anatomically clean gloved hand holding faceted raw Viz crystal (subtle specular refraction, zero neon glow), warm amber lantern chiaroscuro matching `harbor_viz_club_0913-v1.png`, exact 3:4 bust framing.

12. **`river_bandit_portrait.png`**
    - **Prompt summary:** 3:4 grimdark oil CRPG bust matching `river_bandit_crossbow_0_S.png`; weathered outlaw with unkempt dirty-blond hair and stubbled jaw, dark brown riveted leather brigandine over muted olive-grey linen, damp dark wool hooded scarf, sturdy wooden stock and steel prod/stirrup of a crossbow slung behind shoulder, misty marsh riverbank backdrop.
    - **Visual check (PASS):** Faithful portrait match to `river_bandit_crossbow_0_S.png` hair/build/leather vest, physically sound crossbow prod/stirrup/string behind shoulder, misty riverbank backdrop, clearly distinct from `bandit_short_sword_portrait.png`.

13. **`tavin.png`**
    - **Prompt summary:** 3:4 grimdark oil CRPG bust matching `mara.png`; Tavin (Lanis Lighthouse ruffian, Blackmarsh Opening) — wiry salt-burned dockside brigand in patched wool tunic, laced tarred oilskin jerkin with brass buckle, and ragged neckerchief against damp coastal stone masonry and misty harbor fog.
    - **Visual check (PASS):** Lean, salt-weathered face clearly distinct from Bera, River Bandit, and `bandit_short_sword`; crisp stitched wool patch, laced oilskin, and misty stone harbor backdrop; exact 3:4 bust framing.

14. **`bera.png`**
    - **Prompt summary:** 3:4 grimdark oil CRPG bust matching `mara.png`; Bera (Lanis Lighthouse ruffian, Blackmarsh Opening) — stocky scarred middle-aged female coast-raider with cheek knife-scar, messy dark-reddish-brown braid, heavy dark charcoal knitted wool sea-shawl over buckled boiled-leather vest against damp sea-cliffs and fog.
    - **Visual check (PASS):** Stocky, hard-bitten silhouette clearly distinct from both Tavin and Mara; realistic knit shawl and buckled boiled-leather texture, natural cheek scar, dark painted foggy cliff backdrop; exact 3:4 bust framing.

15. **`sefton.png`**
    - **Prompt summary:** 3:4 grimdark oil CRPG bust matching `mara.png` / `ilvaren.png`; Sefton (Undercastle L1 loyalist/cultist leader) — gaunt hollow-eyed older fanatic in pulled-up damp charcoal wool cowl and tarnished jagged iron sigil chain against torchlit stone cellar arches.
    - **Visual check (PASS):** Distinct from bareheaded brown-robed `cultist_fanatic_portrait.png` (pulled-up wet charcoal cowl, gaunt bearded/stubbled hollow cheeks, jagged dark iron sigil chain, warm torchlit subterranean arches); exact 3:4 bust framing.

---

Blackmarsh setting credit: Robert S. Conley, copyright 2011, Bat in the Attic Games; CC BY 4.0.

Rules attribution: [NOTICE](../NOTICE).

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
