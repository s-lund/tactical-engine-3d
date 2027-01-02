# Engine Backend

Python source of truth for the tactical battle module. Combat math follows **SRD 5.2.1** (`../rules/SRD_CC_v5.2.1.pdf`, package `srd/`). Required attribution is in repo-root `NOTICE`. Do not implement 5e rules from memory — read the PDF and `../rules/engine-mapping.md`.

## Run

```bash
uv sync
uv run uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

## Endpoints

- `POST /game/init` — reset the sandbox. Query params: `encounter=attacking|defended|stumble` (default `attacking`), `approach=N|S|E|W` (default `S`; ignored when defended), `projectile_demo=1` (park a spear in mage LOS for orb checks), `adventure=drowned_mill` (hand-fed fixture 001 world runtime instead of the goblin sandbox). Party deploys in a 3×3 zone; scenery and enemies cannot spawn there. Goblins scatter on the opposite half from the party.
- `GET /game/state` — current state. Adventure sessions include `mode` (`explore`|`combat`) and `world` (location, actions, inventory, quests). The visualizer only paints those lists.
- `POST /game/action` — `{ "action": { "type": "select"|"move"|"attack"|"end_turn"|"settle_move"|"settle_combat"|"cancel_move"|"world"|"escape", ... } }`. `move` returns `playback` with `kind: "move"` (path includes start). The visualizer walks those tiles then sends `settle_move`. `attack` spends the unit's Action (not Speed), rolls d20 vs AC, and returns `playback` with `kind: "combat"` (`delivery: "melee"|"projectile"`, plus `d20` / `critical`). Ranged casters include `projectile` (origin, target, miss_end). `settle_combat` despawns `hp <= 0` units. `cancel_move` with `{ "stop": { "x", "y" } }` on the path stops a hero early. End Turn queues each goblin chase (and one attack if in range) as playbacks; HUD stays on the enemy side until the last settle. `world` runs a verb from `world.actions[].id`. `escape` is a contested Strength check to break Kessel's Undertow.
