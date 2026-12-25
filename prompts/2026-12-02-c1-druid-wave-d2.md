# Prompts: C1 Druid & C2 Wave D2 (2026-12-02)

Core image-generation prompts used for the C1 Druid + C2 Wave D2 HUD icons, Owl familiar, and Unseen Servant sprites.

## Painted 256×256 HUD Icons (`assets/sprites/abilities/icons/`)

All icons used a consistent dark-fantasy oil-painted CRPG square-icon brief on pure `#000000` background with zero text or borders:

- **`lands_aid.png`:** "Dark-fantasy CRPG spell icon, oil-painted style on pure black background, no border, no text: a glowing circle of thorny green vines and golden woodland blossoms radiating emerald healing light and faint purple necrotic mist."
- **`wild_companion.png`:** "Dark-fantasy CRPG ability icon, oil-painted style on pure black background, no border, no text: a translucent golden-emerald spirit barn owl emerging from swirling autumn leaves and fey motes."
- **`find_familiar.png`:** "Dark-fantasy CRPG spell icon, oil-painted style on pure black background, no border, no text: a small brown barn owl perched inside a glowing golden arcane summoning circle with faint incense smoke."
- **`goodberry.png`:** "Dark-fantasy CRPG spell icon, oil-painted style on pure black background, no border, no text: a fresh dark-green sprig bearing a cluster of glowing ruby-red enchanted berries with warm golden healing sparkles."
- **`feather_fall.png`:** "Dark-fantasy CRPG spell icon, oil-painted style on pure black background, no border, no text: a luminous silver-blue owl feather drifting gently downward through soft swirling wind ribbons."
- **`unseen_servant.png`:** "Dark-fantasy CRPG spell icon, oil-painted style on pure black background, no border, no text: a translucent silvery-blue spectral hooded silhouette and reaching ghostly hand of magical force."
- **`help.png`:** "Dark-fantasy CRPG action icon, oil-painted style on pure black background, no border, no text: a swift golden owl wing sweeping past an enemy blade with bright distraction sparks."

## Sprites & Portraits

- **`familiar_owl` South, SW, W, NW, and N frames:** "Full-body isometric tactical RPG sprite (~40° elevated camera) of a tiny brown-and-cream tawny/barn owl hovering with outstretched barred wings in flight, classic Baldur's Gate dark-fantasy oil-painted illustration, centered on a solid pure black #000000 background, crisp silhouette, no ground shadow, no text" — generated individually for `0_S`, `1_SW`, `2_W` (full left profile), `3_NW` (rear 3/4 facing away/left), and `4_N` (dead-center rear view, no face), with symmetric mirrors for `5_NE`, `6_E`, and `7_SE`.
- **`familiar_owl` 3:4 Portrait (`384×512`):** "Classic dark-fantasy CRPG 3:4 head-and-shoulders character portrait bust of a vigilant brown-and-white barn owl familiar against a moody midnight forest backdrop, oil-painted style matching Baldur's Gate / Pathfinder party portraits, no text, no frame."
- **`unseen_servant` South frame:** "Full-body isometric tactical RPG sprite of a Medium translucent silvery-blue humanoid magical force — a faint ghostly cloaked silhouette with wispy trailing hem hovering just above the ground — facing South, classic dark-fantasy oil-painted style on solid pure black #000000 background, no text."

## Art Scope & Stand-In Disclosure

- `familiar_owl_spritesheet_2048x256.png`: Complete 8-direction idle sheet (`S`, `SW`, `W`, `NW`, `N` painted; `SE`, `E`, `NE` mirrored cleanly for symmetric plumage) verified with `check_sheet.py` and 4-yaw Playwright screenshots. Combat pose sheets (`attack`/`defend`/`hit`) currently use the engine's idle fallback (`gemini-3.1-flash-image` returned HTTP 503 UNAVAILABLE during combat-pose generation; in SRD 5.2 a familiar also cannot take the Attack action).
- `unseen_servant_spritesheet_2048x256.png`: Because the SRD 5.2 Unseen Servant is a shapeless translucent force, the stitched 8-direction sheet derives symmetric directional cells from the painted South render, and `unseen_servant_portrait.png` is cropped/framed from that high-resolution render.
