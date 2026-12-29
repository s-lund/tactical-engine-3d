# Standalone Player Portraits (Decoupled from `UnitKind`)

Decouples player-selectable HUD/menu portraits from `UnitKind` 8-direction sprite suites via optional `StoredPortrait` (`SkipJsonSchema`, omitted when `None`) on `CharacterDraft`, `CharacterRecord`, `Unit`, `PartyMemberView`, and `CharacterAppearanceUpdate`, served from `GET /meta/portraits` (`include_in_schema=False`) while keeping `GET /meta/appearances`, `UnitKind`, `map-visualizer/lib/generated-api.ts`, and `map-visualizer/lib/generated-assets.ts` untouched.

## Shared Art Direction & Framing

Built-in image generator (`3:4` vertical bust, downsampled with Lanczos to exact `384×512` PNG). Match the grimdark dark-fantasy oil-painting brushwork, muted earthy palette (iron, charcoal, umber, slate, tarnished brass/silver, forest green, muted burgundy), and warm upper-front-left directional key light of the existing player portraits (`fighter`, `human_female_cleric`, `dwarf_paladin`, `elf_rogue`, `sorcerer`, `woodland_druid`, `barbarian`, `bard`).

- **Framing:** Head and upper shoulders centered in the upper-middle frame with comfortable headroom above the crown (and above horn tips for Tieflings) so full `3:4` sheets (`creator.gd`, `camp.gd`, `level.gd`) and top-cropped HUD/roster cards (`party.gd`, `order.gd`, `menus.gd`, `corner.gd`) never clip faces or horns.
- **Backdrop:** Dark painterly interior or atmospheric outdoor backdrop (stone, timber, smoky tavern, dusky woods) — never flat `#000000` void, no glowing magic aura, no neon colors, no anime/glossy finish, no borders or text.

## The 20 Standalone Hero Portraits

| `portrait_id` | Display Label | Species / Gender / Role | Prompt Summary |
|---|---|---|---|
| `goliath_male_barbarian` | Goliath Barbarian | Goliath (M) · Barbarian | Shaved/short-cropped bald male goliath with weathered pale stone-gray skin, matte slate-gray geometric lithic markings across brow and cheekbones, scarred clean-shaven rugged face, coarse shaggy dark fur mantle over worn stitched leather straps, dark painterly mountain-stone / smoky timber backdrop. |
| `goliath_female_fighter` | Goliath Fighter | Goliath (F) · Fighter | Female goliath with cool ash-gray skin, subtle matte weathered lithic markings along temple and jaw, short dark swept hair, resolute scarred features, battered dark iron pauldron and steel gorget over worn wool and leather straps, dark stone fortress interior backdrop. |
| `orc_male_fighter` | Orc Fighter | Orc (M) · Fighter | Stoic veteran male orc with weathered muted slate-olive skin (not cartoon green), realistic lower tusks, scarred brow, braided dark hair, riveted leather brigandine and battered iron shoulder plate, dim stone-and-timber keep backdrop. |
| `orc_female_ranger` | Orc Ranger | Orc (F) · Ranger | Unhooded female orc frontier scout with muted moss-olive skin, smaller refined lower tusks, practical braided black hair, dark worn stitched leather armor, moss-green cloak collar, natural feathered arrows in a back quiver, dusky shadowed woodland backdrop. |
| `tiefling_female_warlock` | Tiefling Warlock | Tiefling (F) · Warlock | Female tiefling with muted crimson-ash skin, realistic ridged dark charcoal swept-back horns framed cleanly inside the top margin, natural amber eyes (no glow), swept dark hair, coarse charcoal-burgundy hooded cloak with tarnished brass occult clasp, dark smoky stone study backdrop. |
| `tiefling_male_bard` | Tiefling Bard | Tiefling (M) · Bard | Weathered male tiefling with muted slate-plum skin, ridged swept-back dark charcoal horns framed cleanly inside the top margin, watchful dark eyes, tousled dark hair, worn frayed traveling cloak with tarnished silver brooch over stitched doublet, wooden lute headstock over one shoulder, smoky umber-charcoal tavern backdrop. |
| `human_female_paladin` | Human Female Paladin | Human (F) · Paladin | Weathered mid-30s human woman with bronze-olive skin, subtle cheekbone scar, dark chestnut hair in a practical low shoulder braid, battered dark steel pauldrons and gorget over a chainmail collar and worn dark burgundy-and-stone-gray wool surcoat with tarnished iron buckle clasp, dark stone chapel archway backdrop. |
| `human_male_rogue` | Human Male Rogue | Human (M) · Rogue | Roadworn unhooded human male rogue with sharp watchful features, scruffy dark stubble, tousled dark brown hair, high-collared worn brown stitched leather jerkin, charcoal wool scarf and pushed-down hood, leather baldric with an iron dagger hilt behind his shoulder, shadowed timber-and-stone medieval alley backdrop. |
| `elf_female_druid` | Elf Druid | Elf (F) · Druid | Mature weathered female elf druid with slender angular features, pointed elven ears, hazel-green eyes, braided dark auburn-chestnut hair tied with leather cords, frayed moss-green wool cloak fastened with a carved bone-and-holly clasp over stitched bark-brown leather armor, antler-tipped wooden staff behind shoulder, primeval twilight woods backdrop. |
| `dwarf_female_fighter` | Dwarf Fighter | Dwarf (F) · Fighter | Sturdy weathered clean-shaven female dwarf with brow/cheek scar, heavy dark-auburn side braids with iron rings, chainmail collar, iron-riveted leather brigandine, and scarred steel shoulder pauldrons, muted stone hall archway backdrop. |
| `human_male_wizard` | Human Wizard | Human (M) · Wizard | Weathered elder human wizard (late 50s–60s) with keen gray eyes, iron-gray hair and trimmed gray beard, layered coarse slate-indigo and charcoal wool robes with leather trim, tarnished bronze clasp, leather satchel strap, gnarled oak staff behind shoulder, shadowed stone study and bookshelves backdrop. |
| `human_male_paladin` | Human Male Paladin | Human (M) · Paladin | Veteran human knight-paladin angled three-quarter right, brow scar, short dark sandy hair with silver temples, neat beard, dented dark steel pauldrons and breastplate over dark gambeson, frayed dark slate-blue cloak pinned with an iron sun-wheel brooch, misty stone battlements twilight backdrop. |
| `elf_female_ranger` | Elf Ranger | Elf (F) · Ranger | Unhooded young-to-mid-20s female elf archer with pale ash-blonde hair pulled high, pointed ears, faint nose scar, dark pine-and-charcoal scouting mantle over scratched chestnut boiled-leather armor, gray-white feathered arrows behind left shoulder, misty alpine pine ridge dusk backdrop. |
| `human_female_rogue` | Human Female Rogue | Human (F) · Rogue | Guarded late-20s human female scout with choppy raven hair, subtle freckles, wry side-glance, waxed dark oxblood-and-soot leather doublet, frayed olive-gray neckcloth, brass buckles and utility knife pommel under collar strap, lantern-lit dockside warehouse timber and stone backdrop. |
| `human_male_cleric` | Human Male Cleric | Human (M) · Cleric | Solemn late-40s battle-hardened human priest with rich dark brown weathered skin, close-cropped salt-and-pepper hair and trimmed beard, blackened iron chainmail beneath coarse muted-ochre and charcoal wool scapular vestment, hammered pewter sun-and-scales medallion, dim candlelit stone abbey corridor backdrop. |
| `orc_female_barbarian` | Orc Barbarian | Orc (F) · Barbarian | Fierce early-30s female orc berserker with muted umber-olive skin, realistic lower tusks, diagonal cheek scar, shaved-temple warrior braids with bone rings, shaggy dark fur mantle over rusted iron-studded rawhide pauldrons and braided leather chest straps, windswept twilight highland and distant campfire smoke backdrop. |
| `goliath_female_monk` | Goliath Monk | Goliath (F) · Monk | Calm ascetic mid-30s bald Frost-lineage female goliath with cool frost-slate skin, matte pale-chalk geometric lithic markings across brow/temple/collarbone, old scars, linen neck wrap, dark wood-and-slate prayer beads, frayed charcoal and ochre-rust monastic wool wraps, low-key shadowed stone monastery interior backdrop. |
| `elf_female_sorcerer` | Elf Sorcerer | Elf (F) · Sorcerer | Poised early-30s female elf sorcerer with warm bronze-brown skin, pointed ears, pale amber-gray eyes, silver-streaked charcoal hair with braided side locks, muted deep-plum and dark-slate embroidered high-collared wool mantle with oxidized copper-and-obsidian clasp, shadowed stone chamber backdrop. |
| `human_male_warlock` | Human Warlock | Human (M) · Warlock | Gaunt brooding human male occultist with hollow-cheeked sallow weathered skin, dark-shadowed gray eyes, unkempt shoulder-skimming raven hair with a gray temple streak, frayed high-collared charcoal greatcoat over oxblood vest, bone-and-iron occult talisman, damp candlelit stone cellar and scroll shelves backdrop. |
| `tiefling_male_fighter` | Tiefling Fighter | Tiefling (M) · Fighter | Battle-hardened mid-30s Abyssal male tiefling with charcoal-slate skin, russet-amber eyes, scarred brow, wide-swept ridged bull horns framed cleanly inside top and side margins, scratched blackened steel pauldrons and gorget over iron chainmail and faded oxblood surcoat with heavy leather straps, dark medieval barracks courtyard backdrop. |

## Manifest, Sync, Import & Verification Commands

Each portrait is stored at `assets/sprites/portraits/<id>/<id>_portrait.png` (`384×512` PNG) and indexed in `assets_index.json` with `"role": "portrait"`, `"aspect": "3:4"`, `"category": "player_portrait"`, `"portrait_id": "<id>"`, `"label": "<Display Label>"`, and `"frontend_bindings": []`.

```powershell
uv run --project engine-backend --locked python scripts/sync_assets.py --write
uv run --project engine-backend --locked python scripts/validate_assets.py
uv run --offline --with pillow python game-godot/tools/import_art.py
godot --headless --path game-godot --import
uv run --project engine-backend --locked python -m pytest -q engine-backend/tests/test_player_portraits.py
uv run --project engine-backend python game-godot/tests/run_all.py --only menus,same_heroes
uv run --project engine-backend python game-godot/tests/same_look.py <godot>
godot --path game-godot --resolution 1920x1080 res://tests/live_portraits.tscn -- --data <temp-data> --out <shots-dir>
```

Rules mechanics (Character Species, Wild Shape) follow `rules/SRD_CC_v5.2.pdf`; see repository `NOTICE` for required CC-BY-4.0 attribution.
