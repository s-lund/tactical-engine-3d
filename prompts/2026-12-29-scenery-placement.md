# Review placements in three encounters

Place the scenery from the three collections into Drowned Mill's bandit encounter, Hollowbeck's desecrated row and the Hollowbeck mine entrance. Use the approved **Clustered** mill and **By guard** mine in live combat, including their cover tiles. Keep the graveyard and actor spawns as reviewed. Open all three in one viewer with free orbit, prop focus, an art comparison and guides for the tile, base and front.

## Setup

Use the [Round 3](2026-12-28-scenery-round-3.md) setup with the usual models, sprites and floor art. The placement build measures installed scenery, builds missing sack, headstone and crate models, and makes two shallow wooden boxes using the existing mine crate builder. Run the following in the repository root with the workshop Python environment and Godot 4.7.2.

```powershell
python game-godot/tools/scenery/build.py --placement
godot --headless --path game-godot --import
game-godot\placements.cmd
```

The launcher runs the backend in memory to generate `game-godot/build/encounters.json`. This file and the derived models remain local. The viewer shows the same Battle, Land, Figure and scenery code that the game uses. It freezes the encounter at deployment, hides the battle HUD and accepts only inspection controls. The art comparison keeps terrain and camera fixed.

## Acceptance

- Check the four sack piles on the 0.90 m ledges in [B2](../story/fixture-drowned-mill.md). The pairs at (4, 0), (5, 0) and (7, 9), (8, 9) face one another. Each pile matches an existing unit.
- Check five different south-facing stones along the back of their cover tiles. Leave space at the centre.
- Orbit the ore box on the tile shared with the zombie in [M1](../story/fixture-hollowbeck.md). Check the character's feet from the side. The closed chest at (6, 3) and open tools at (7, 3) sit beside the guard at (5, 3).
- Toggle figures, guides, grid and art. Switch back to the full map with Escape. Check every quarter turn and a complete orbit. The original nine-site gallery stays separate.
- Compare the live positions with **Previous** using C. Try **Behind guard** in the mine. Confirm that these comparisons leave the live encounter and saves alone. The graveyard has one layout.

```powershell
uv run --project engine-backend --locked python -m pytest -q engine-backend/tests/test_scenery_placement.py
uv run --project engine-backend --locked python game-godot/tools/scenery/encounters.py
godot --headless --path game-godot res://scenes/placements.tscn -- --check
godot --headless --path game-godot res://scenes/placements.tscn -- --check --previous
godot --headless --path game-godot res://scenes/placements.tscn -- --check --behind
godot --path game-godot --windowed --resolution 1280x720 res://scenes/placements.tscn -- --shots pictures/placements
```

## Wording review

The inspection window is a developer tool. Its labels follow the existing scenery gallery and have no adventure catalog consumer. I checked names against the fixtures and cards and reviewed the labels in the rendered window. “Previous” and “Clustered” compare positions. “By guard” is the live mine layout. “Behind guard” is a preview. “Original art” and “Placed art” compare artwork only. “Hide figures” leaves scenery visible. The viewer includes no story dialogue or gameplay choices.
