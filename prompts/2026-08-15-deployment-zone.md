# Prompt log: hero deployment zone

## Intent
Heroes start in a 9-tile square deployment zone. No other asset may be placed there. Attacked → center. Attacking or stumbling into something → a map side, from the (future) strategic-map approach.

## Locked after grill
- Sandbox default: attacking from the south (flush 3×3 on the south edge).
- Edge geometry: flush + centered. Skeleton stays at `(7,0)` unless that tile is inside the zone; then north-ish free tile outside the zone.
- Exclusion lifetime: init only.
- Formation: front rank (inward-most), facing inward.
- Overlay: highlight until first move or End Turn. Later: a deployment phase where the zone stays visible until battle starts — added to `PLAN.md`.
