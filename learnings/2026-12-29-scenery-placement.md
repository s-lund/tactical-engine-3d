# Seating scenery in the mill and mine

The [mill encounter](../engine-backend/adventure/arena.py) records a height of three feet on the grid. The adventure view used to pass the raised tiles without that measurement. [Land](../game-godot/scripts/land.gd) then used its generic 0.30 m step. Projecting each visible ledge's measured height puts the floor, bandit and sack bases together at 0.90 m. The unit stays centred on the tile for selection. The sack mesh can slide toward the neighbouring pile within the bounds of its tile.

At the mine entrance a zombie starts on an ore cover tile. Putting a full crate at the centre would hide its feet, and choosing a spot based on the current occupants would move the crate as people walk. The shallow box straddles the north edge with clearance on both sides. The server sends the anchor only when both tiles are visible. A permanent feature name keeps the right model attached as the layout changes.

The [backend tests](../engine-backend/tests/test_scenery_placement.py) check the projected cells against cover, visibility and deployment. The [Godot check](../prompts/2026-12-29-scenery-placement.md) inspects the actual models, sack heights, mesh positions, tile picking and clearance.
