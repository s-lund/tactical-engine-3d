# Map knowledge and exterior layers

## Thumbnail follow-up

User review caught two misleading representations: generic background crops obscured cemetery landmarks, and an unknown mine passage reused its origin's entrance picture. Cemetery pins now use explicit, tighter landmark crop windows independent of pin position. Unknown interior nodes carry `art_source: unknown` and render a question-mark trail symbol with no background image. This preserves disclosure and travel permissions without implying another entrance. Checked actual compact cemetery/mine screenshots, hover and expanded keyboard focus; 14 discovery/travel tests, TypeScript and targeted ESLint pass.

The first illustrated map exposed every room twice: through its node graph and through the cutaway artwork. Removing nodes alone would still reveal crypt architecture and mine depth. Three registered exterior variants now close those cutaways; the frontend overlays only backend-supplied coarse room sections. Village art is already exterior-only.

The backend projects knowledge from visits, visible site exteriors, observed adjacent exits, and explicitly authored sources. An unexplored interior reached through a visible exit gets a generic passage marker near its known origin, not its hidden name, water depth, actual level or true position. Unknown nodes and edges are absent; partial graph dimensions do not disclose hidden extent. Nearby markers do not grant route clearance. Seeing an exterior grants no interior floor plan.

`MapReveal` in adventure/ir.py supports `location`, `detail: known|mapped`, and an optional label. Knowledge facts use it only when acquired; items record it durably when acquired. Location declarations provide explicit sightline exceptions such as looking into a ravine. These sources do not recursively discover exits, grant visits, resolve encounters or bypass gates. A building/floor plan lists exactly the locations it depicts. Invalid references fail IR validation. No new collectible or dialogue prose was invented for this slice; the crypt key and Gorney's existing cemetery report have bounded source declarations.

Snapshot fields map_known and map_mapped preserve acquired item information even after disposal. Existing saved knowledge and visits continue to disclose their observations; legacy saves conservatively reconstruct only their known current visit when visit history is absent.

The crypt is still one playable location. Before discovery its marker sits on the visible doorway; after discovery its connection bends through that doorway to the chamber. The existing crypt-key gate is unchanged. The doorway is a presentation waypoint, not an invented extra room.

QA fixes: obscuring a room name exposed the old travel helper's name-based ladder direction heuristic. Direction now uses the original name while display copy uses the known label. Room thumbnails crop inside the same mapped rectangle as the background reveal, preventing adjacent-room spoilers. Registered full-image scaling keeps exterior and interior patches aligned in compact and expanded views.

Validation: 64 tests across map discovery, site travel, mill site map, mill/Hollowbeck worlds and IR/ingest. TypeScript, targeted ESLint, asset validation and generated-asset drift checks pass. Playwright screenshots inspected initial cemetery, known crypt doorway/chamber, initial mine, one-room mine discovery and mill; live loft travel reveals exactly one extra section. Expanded/Escape and 390px mobile bounds checked. Mine/known-crypt states are isolated backend-generated fixtures, not live quest completion; interception removed after QA.

Future art needs registered exterior/interior layers and authored reveal rectangles. This is coarse adventure knowledge, not combat fog of war, geometric line-of-sight inference or a certification that every clue in the story has a reveal declaration.
