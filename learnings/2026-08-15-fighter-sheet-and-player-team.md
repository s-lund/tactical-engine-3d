# Male fighter sheet: identity drift and mage cell lock

## 8-dir generation is not a turntable
Prompting “same man, rotate 45°” does not keep identity. SW and SE first came back as a different helmeted plate knight with a kite shield and painted cross, even with the South leather fighter as a reference.

**Fix:** lock identity from successful leather frames only (S + W/E, then SE). Explicitly forbid helmet, full plate, kite shield, and heraldry. Do not use the mage three-quarter frames as pose refs for those angles — the model treats them as “invent a counterpart” instead of “orbit this man.”

## Match the mage billboard cell, not the raw render
Source renders are 1024×1024 with extra headroom and a contact shadow. The mage frames are a strict 256×256 cell: bbox height 210, top 31, bottom pad 15, center x ≈ 127.5.

**Fix:** `build_sheet.py` flood-fills void from the edges, drops desaturated ground shadow near the feet (brown boots stay), scales to height 210, and pastes into that cell before stitching `fighter_spritesheet_2048x256.png`.

## Dark leather becomes a ghost on the map
The mage sheet is binary alpha (0 or 255). The first fighter sheet used a luma-16 void flood plus a wide contact-shadow flood, then LANCZOS. That punched holes through charcoal armor; the resize averaged those holes into interior alpha ≈ 130. On black in the editor the man still looks solid. On gray tiles the grid shows through the torso.

Nearest filtering on a 256px photoreal frame minified to ~80px also dropped dark texels.

**Fix:** key only true void (luma ≤ 8), snap alpha to 0/255, 1px-dilate thin boots/sword, lift crushed blacks to luma 32, sample with linear filtering, `alphaTest` 0.15. Do not treat every near-black pixel as background.

## SW is left, not a right-facing three-quarter
Image models default three-quarter portraits to “look right.” `fighter_1_SW` came back with the head aimed SE. Prompt from the west profile: “look LEFT, nose points left,” and do not use the mage SW frame as a pose ref.

## Multi-unit player turn
Hard-coding End Turn to refill `mage-1` and chase only the mage breaks as soon as a second player unit exists. Occupied-tile pathfinding already supported extra units.

**Fix:** refill every unit on the side that is about to act. Skeleton prey = nearest player by Manhattan, then Chebyshev, then stable unit id.
