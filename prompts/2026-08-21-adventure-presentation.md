# Prompts — Adventure presentation (all fixtures)

Date: 2026-08-21

PLAN.md only: lift mill-only arena-tile and action-label bullets into a general **Adventure presentation (all fixtures)** rule so later scenarios cannot ignore them.

- Arena tiles: combat board reads as that room’s explore still ground (or that encounter’s ground), not a default cyan field. Texture preferred; per-location color fallback. Grill texture vs color when built. Visualizer paints; no engine-owned tile art; overlays from backend lists; yaw keeps texture on world XZ.
- Action labels: short English sentences; ids stay machine keys; backend owns labels. No IR tokens on buttons. Future adventures emit English, not schema.

Keep mill as the current example (8×8 dogs, still keys, cyan board unbuilt, English labels shipped). Do not implement tiles; do not check mill items off; do not commit.
