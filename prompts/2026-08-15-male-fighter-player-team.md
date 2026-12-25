# Prompt log: Male fighter 8-dir sprites + player team

## Intent
Match the female mage asset pipeline with a male fighter, then spawn him as the second player unit.

## Locked decisions
- Same sheet contract: 8 frames, 256×256, order `S, SW, W, NW, N, NE, E, SE`, atlas `2048×256`.
- Same cell layout as the mage: character height 210px, 31px top pad, 15px foot gap, horizontally centered.
- Look: unhelmeted bearded man, dark leather/gambeson, small dull steel pauldrons, arming sword (right), round wooden iron-rimmed shield (left). Muted charcoal / mud / dull steel. No plate knight, no crusader kite shield.
- Fighter starts at `(6,7)` west of the mage at `(7,7)`. Same MP 5; ortho 1.0 / diagonal 1.5.
- Both player units are independently selectable; End Turn refills every player unit.
- Skeleton chases the nearest player unit (Manhattan, then Chebyshev, then unit id). No attacks yet.

## Generation notes
- Canonical South frame first, then rotate identity from that reference.
- Three-quarter prompts (SW/SE) can drift into a different helmeted knight if the mage frame is used as a style ref — regenerate from successful leather frames only, and forbid helmet/plate/kite/cross.
- `build_sheet.py` punches edge-connected void + desaturated contact shadow, then fits to the mage cell and copies into `map-visualizer/public`.
