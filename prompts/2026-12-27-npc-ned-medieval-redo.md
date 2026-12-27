# Prompts — Ned (`npc_ned`) Medieval Artwork Redo

Replaced Victorian-era flat cap, notched-lapel jacket, chest patch, cravat neckerchief, and lace-up work boots with an authentic grimdark late-medieval drifter look matching `story/fixture-hollowbeck.md` (`ned: [older]`, `shared_traits: [emaciated, chained, mine_filth]`, `combatant: false`).

## Identity Lock

- **Subject:** Older gaunt weathered human man in his early 50s, hollow soot-smudged cheeks, tired deep-set eyes, bareheaded with unkempt thinning salt-and-pepper grey-brown hair and a scruffy short grey-brown beard/stubble.
- **Restraints:** Heavy riveted dark wrought-iron prisoner neck collar with short hanging iron link ring at front; wrists bound tightly together in front of his lower waist with rough braided hemp rope across all 8 views.
- **Clothing:** Worn, frayed sleeveless dark mud-brown rawhide-laced medieval leather-and-wool jerkin (no lapels, no buttons, no pockets) over a filthy muted grey-ochre homespun medieval linen tunic with long ragged sleeves, tied at the waist with a braided hemp rope belt, patched dark brown medieval wool trousers tucked into low cuffed dark brown medieval leather turnshoe boots.
- **Camera & style:** Elevated isometric ~40° down, pure `#000000` void, no floor, photorealistic PBR grimdark muted earth tones (style/scale reference: `assets/sprites/characters/npc/tam/source_renders/npc_tam_0_S.png`).
- **Portrait:** 3:4 painted CRPG head-and-shoulders bust (`864×1152` PNG) on dark textured painted dungeon stone background (framing reference: `assets/sprites/portraits/npc/tam_portrait.png`).

## Outputs & Verification

- `assets/sprites/characters/npc/ned/source_renders/npc_ned_{0..7}_{S,SW,W,NW,N,NE,E,SE}.png` (`1024×1024` RGB PNG)
- `assets/sprites/characters/npc/ned/raw_frames/npc_ned_{0..7}_{DIR}.png` + `npc_ned_spritesheet_2048x256.png` (`check_sheet.py` → `PASS`)
- `assets/sprites/portraits/npc/ned_portrait.png` (`864×1152` 3:4 RGB PNG)
- Synced via `assets_index.json` (`?v=2` idle, `?v=3` portrait) and `scripts/sync_assets.py --write` → `PASS`.
- Matching 3D model rebuilt in `workshop-3d/library/people/npc_ned/` (`1.74 m`, `174,909` tris, `movements.gd` → `"all fine"`).
