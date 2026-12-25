# Axe geometry and rear-view grip

The guard North source had a kink where the shaft entered the head. The idle
Northwest source put the butt behind the near hip instead of continuing the
front-view two-handed carry in front of the torso. A plausible individual image
is insufficient: the grip and occlusion must remain coherent across directions.

Regenerated those two sources with explicit collinearity and anatomical hand
ownership. Rebuilt the idle/defend sheets and bumped their frontend cache queries.
Inspected full sources and gray/checker contact sheets, then isolated Playwright
screenshots at four idle camera yaws and the exact North guard frame (NE unit
facing, camera yaw 3). Body opacity, placement and corrected axes read correctly.

Defend's full sheet check and source/public manifest validation pass. Idle's
checker still reports the unchanged SE silhouette center (181 vs 128; its foot
contact passes). That existing asymmetric silhouette was not part of these two
repairs; this check is not claimed as a full idle-sheet PASS. Both edited frames
pass the same individual pixel checks. No checker tolerances or renderer offsets
were changed.
