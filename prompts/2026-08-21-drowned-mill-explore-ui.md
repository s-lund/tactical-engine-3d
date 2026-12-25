# Prompts — Drowned Mill explore UI

Date: 2026-08-21

## Task

Implement the Drowned Mill explore UI. Backend owns strings. Visualizer paints backend lists. Do not invent Part 5 lore. Do not commit.

## Grill (locked)

1. Mill image: **C) Both** — large viewport art AND a small HUD thumbnail.
2. Combat start: **A)** Hide mill image completely; only isometric arena + existing combat HUD.
3. Description vs log: **A)** Description = this room, this moment only. Log = learned facts / past events, never a second copy of the room text. Changing rooms replaces description; log keeps growing.
4. After Wren: **A)** Keep showing her as "here now" until you leave Mill Floor. Description updates; her answers go to the log only.
5. Back from combat: **A)** Immediate explore layout. Wire a backend-owned location-art key for a later aftermath variant. Ship ONE mill-floor illustration. Do not commission post-battle art unless fixture copy clearly needs it.

## Defaults

- Explore: hide the dead 8×8; mill image + HUD.
- Combat: real arena from the encounter spec.

## Asset

`asset.env.mill_floor` still — dark gritty, wet stone / rot black / rust / tallow. Create → check in HUD/viewport (not only on black) → fix. Merge both `assets_index.json` files.
