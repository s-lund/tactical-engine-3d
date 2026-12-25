# Illustrated site maps

The old map used numbered graph squares and a separate numbered legend. Graph rows also mixed relative height with arbitrary free-cell placement, so they could not reliably describe floors.

The map now paints backend illustration anchors over four original backgrounds. The mill and mine use cutaways; village and cemetery use elevated views (the cemetery includes its underground crypt). Levels are explicit presentation labels independent of graph rows. Existing room stills supply mill thumbnails; Hollowbeck thumbnails magnify regions of its site art. The large environment still is unchanged.

Visited locations persist in WorldSnapshot. Cleared means visited with any location encounter resolved; optional loot and conversations may remain. Legacy saves conservatively recover only the current location's visit. Route search stays in the current site and expands only through cleared intermediate locations. The destination can be unvisited; each step calls normal travel, charges its normal time, checks its gate, and stops on combat or failure. Dialogue and combat reject map travel, and stale requests recompute routes. Map edge gate painting now includes resolved encounters, flags, and positive-quantity keys.

Visual QA found stale browser state briefly lacked the new API fields after hot reload; a fresh adventure initialization picked up the updated server. No extra server was started. Thumbnail brightness was increased after inspecting compact screenshots. The expanded dialog uses native focus trapping and restores focus to Expand on Escape/close.

Validation: 47 tests across test_site_map_travel, test_drowned_mill_site_map, test_drowned_mill_world and test_hollowbeck_world pass. TypeScript and targeted ESLint pass. Playwright inspected mill/village/cemetery live views and a backend-generated mine fixture; verified thumbnail travel, hover/focus names, expand/Escape/focus restoration, and 390px mobile dialog bounds. The mine fixture and screenshots live in tmp/visual-checks; its interception was removed after QA.

Future sites need art and authored anchors. The fallback retains backend graph placement; automatic floor inference, overland fast travel, and full content-completion tracking are outside this slice.
