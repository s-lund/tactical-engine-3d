# Prompts — Cover tile presentation

Date: 2026-08-22

Implement one presentation slice: paint backend `cover_tiles` on the isometric board.

Grilled decisions:

1. Cover uses a translucent fill plus rim so cover cells remain readable while grain sacks stay visible.
2. Locked palette: violet fill `#6d28d9` and lavender rim `#c4b5fd`.
3. Reachable cyan wins over cover; cover remains beneath deployment and the existing selection/attack chrome.
4. Visual verification uses the existing `?adventure=drowned_mill` Grain Store bandit fight; no `cover_demo` flag.
5. This slice paints only `cover_tiles`. Cover degrees, AC/save modifiers, and targeting rules remain unimplemented.

Keep the overlay on world XZ; Q/E camera yaw must not remap it. The backend owns the tile list, occupancy, and reachability.
