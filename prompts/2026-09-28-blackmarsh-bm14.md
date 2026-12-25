# BM14 presentation prompts and review

28 September 2026. User: “Please finish BM14 … validate, commit, push and run the ci.”

Primary agent performed implementation, art direction, a dedicated writing pass for
preview labels, then a separate continuity/editorial review. The image-capable
role used the built-in ImageGen tool; no CLI/API fallback and no subagents.
Existing frozen adventure prose and character profiles were reused unchanged.

## Commission contract

Read BM10 manuscript/contracts and BM13 revision-3 reconciliation before work.
Select unchanged run-01 only as the presentation target. Preserve candidate,
catalog and save fingerprints. Add an art-only companion manifest and strict
composed-package projector. No BM15 player registration or new gameplay.

All scene/portrait prompts use illustration-story; one finished raster per call.
Room calls additionally required: landscape 3:2 low-fantasy CRPG structural scene,
fine realistic oil brushwork, slate/olive/ochre, neutral illustrative illumination;
empty permanent architecture only, no people, creatures, loot, traps, supplies,
portable items, text, split panels or montage. Visibility remains backend-owned.
Town/portrait calls additionally requested a single finished game asset.
No source or repository image was passed as a generation input. Existing BM07
paintings were inspected for style; the keyed standalone Castle map was inspected
for gate (key 1) and Dax (key 7) anchor placement, not used as generated floor plans.

## Prompts

### gate.png

Landscape 3:2 painted low fantasy CRPG scene. Open inner gate of a weathered grey stone coastal castle, cobbled ward behind the arch, plain table with closed ledger and oil lamp beside arch, two distant Greywood elf sentries watching the yard. Daylight, muted grey olive and warm ochre, fine realistic brushwork, grounded medieval materials. No dungeon or coastline geography, no writing or logos.

### dax.png

Landscape 3:2 painted low fantasy CRPG scene, warm realistic oil-painted medieval outfitter interior. Shelves to rafters, blades in oiled racks, mail on wooden frames, coils of rope and bundles of torches, wooden counter with shipping ledger, blank unreadable price board. No people, no magic, no glowing items, no readable text or logos. Muted oak, ochre, grey metal.

### ilvaren.png

Portrait 3:4, painted classic CRPG head-and-shoulders bust of Warden Ilvaren Sael, adult female Greywood elf, pointed ears, composed measured courteous face, practical weathered forest-grey cloak over modest mail, dark hair tied back. Soft neutral castle-stone background. Grounded medieval low fantasy, natural lighting, fine realistic brushwork, muted olive slate ochre palette. No crown, magic, weapons in frame, lettering or logos.

### wenna.png

Portrait 3:4, painted classic CRPG head-and-shoulders bust of Wenna Dax, adult female human outfitter shopkeeper, brisk confident practical expression, brown hair pinned up, linen blouse and worn leather work apron. Soft blurred oak shop background. Grounded medieval low fantasy, warm natural lighting, fine realistic brushwork, muted browns and ochre. No magic, weapons, lettering or logos.

### stair.png

A broad medieval stone stair turning down beneath a castle east wing, elven oil lamps in wall niches at each landing. Only the stair and its stone enclosure; darkness past the bottom opening.

### ossuary.png

A long vaulted medieval stone ossuary hall with rows of EMPTY burial niches, worn flagstones, plain closed doors at far end. No bones or skulls.

### gallery.png

A bare medieval stone vaulted gallery and passage mouth, simple pillars and worn flagstones. Compose the view facing away from the side where a statue would stand; do NOT show any statue, glyph, pressure plate, scorching or other trap clues.

### study.png

An old medieval stone study chamber, fixed wooden writing desk completely EMPTY, bare shelves set into walls, worn flagstone floor. NO paper, books, ink, writing, cipher, box, chest, treasure or movable objects.

### pens.png

An underground medieval stone holding chamber with fixed iron bars dividing empty cells and bare flagstones. No cages collapsed, no debris, no cache, no bodies, no feeding.

### chapel.png

An underground medieval stone chapel, simple worn columns, bare stone altar, a sealed stone doorway at the far wall, small steady candles in fixed niches. No scratched glyphs, no tools, no rubble, no crawlway or extra exits.

### undercastle.png

A sparse landscape 3:2 parchment cartography illustration, warm aged dark ochre paper and almost entirely blank. ONLY at 18 percent from the left and 50 percent from the top, a small simple ink drawing of a single descending stone entrance stair, occupying at most 8 percent of canvas width. All the rest is empty uniform parchment for future UI markers. NO other rooms, doors, corridors, map outlines, route lines, symbols, compass, border, letters or text.

## Targeted corrections

Study: remove the entire window and outdoor mountains; replace with blank stone.
Remove banners and floor medallion; retain empty desk and shelves. Dim off-camera
torch illumination, no daylight or visible source; no papers, books, boxes, loot,
creatures or text. Input was the initial study image, inspected before editing.

Pens: remove the staircase and bright barred window at the back; replace the
entire far opening with continuous stone. Preserve empty iron cells and bare
floor. No debris, creatures, extra exit or daylight. Input was the initial pens
image, inspected before editing. Both corrected results were inspected in the HUD.

## Outputs and disclosure review

Eleven generated images are saved under `assets/blackmarsh/undercastle/`, with
byte-identical copies in `map-visualizer/public/assets/blackmarsh/undercastle/`.
Two 1086×1448 portraits; nine 1536×1024 scene/map images. Existing cultist-fanatic
portrait supplies Sefton. Skeleton/zombie/ghoul/cultist/fanatic sprites are reused.

Structural paintings deliberately omit mutable scene details. Gallery view looks
away from the trap; study has no papers/box; pens have no cache/debris/creatures;
chapel omits the crawlway and chiselling. No image implies a usable extra route.
Entrance parchment has one stair icon only; backend nodes/edges reveal visits.

Preview copy brief: developer art review, plainly mark recorded states, disabled
travel and seeded later outcomes. Wording reviewed against actual generator;
no invented player controls, clues, rewards or promises. BM07 keeps its wording;
BM14 adds its milestone label and seeded-state explanation. Numeric yaw buttons
express local camera angles. These are development UI strings outside adventure
catalog slots; same-agent writing/review, no independent review claimed.

Detailed verification and retained BM15 boundaries: [BM14 delivery](../docs/adventures/blackmarsh/BM14_PRESENTATION.md).
