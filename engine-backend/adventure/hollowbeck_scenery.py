"""Visible art anchors for Hollowbeck. The encounter still owns all tactical geometry."""

from game import GameSession
from models import GameState, SceneryPlacement, Vec2

from .ir import Encounter

Cell = tuple[int, int]


def project_room(state: GameState, session: GameSession, encounter: Encounter, seen: set[Cell] | None) -> None:
    # Each rectangle lists the map cells touched by an assembly, including its
    # adjoining edge. Never reveal a shelf, prisoner furnishing or work station
    # from a tile the party cannot see. Positions stay fixed as actors move.
    def place(name, family, tile: Cell, facing, anchor, bounds, *, cover: Cell | None = None) -> None:
        left, top, right, bottom = bounds
        cells = {(x, y) for x in range(left, right + 1) for y in range(top, bottom + 1)}
        if cover is not None:
            if cover not in session.cover_tiles:
                return
            cells.add(cover)
        if seen is not None and not cells <= seen:
            return
        if not cells.isdisjoint(session.void_tiles) or not cells.isdisjoint(session.water_tiles):
            return
        state.scenery_placements.append(SceneryPlacement(
            feature_id=f"{encounter.id}/{name}", family=family,
            tile=Vec2(x=tile[0], y=tile[1]), facing=facing, anchor=anchor,
            cover_tile=Vec2(x=cover[0], y=cover[1]) if cover is not None else None,
        ))

    declarations = encounter.terrain.cover
    sources = {f.source for f in declarations} if isinstance(declarations, list) else set()
    size = state.width, state.height
    if encounter.id == "encounter.dig_floor" and size == (16, 14):
        if "spoil_heaps_half_cover" in sources:
            bench = next((i for i in encounter.interactions if i.id == "workbench_tripwire"), None)
            if bench and (bench.x, bench.y) == (2, 7):
                place("bench", "workbench", (2, 7), "S", "edge", (1, 6, 3, 7), cover=(2, 7))
            place("west_bank", "spoil", (5, 7), "N", "edge", (5, 7, 6, 8), cover=(5, 7))
            place("east_bank", "spoil", (8, 7), "N", "edge", (7, 7, 8, 8), cover=(8, 7))
            place("return", "spoil", (11, 7), "W", "edge", (11, 6, 12, 8), cover=(11, 7))
        if all((x, 2) in session.elevation_tiles and (x, 3) not in session.elevation_tiles
               for x in range(3, 13)):
            place("ramp", "ramp", (7, 2), "S", "deck", (3, 1, 12, 3))
        place("west_cut", "rock_face", (0, 4), "E", "rim", (0, 1, 0, 6))
    elif encounter.id == "encounter.pen_guard" and size == (8, 8):
        if "iron_door" in sources and (4, 1) in session.cover_tiles:
            place("entry", "iron_door", (4, 0), "S", "rim", (3, 0, 5, 0), cover=(4, 1))
            place("west_wall", "chain_wall", (2, 0), "S", "rim", (1, 0, 3, 0))
            place("east_wall", "chain_wall", (6, 0), "S", "rim", (5, 0, 7, 0))
        place("powder", "barrel", (1, 2), "E", "edge", (0, 1, 1, 2))
        place("west_head", "bedding", (2, 2), "S", "edge", (1, 1, 3, 2))
        place("west_foot", "bedding", (1, 3), "W", "edge", (1, 2, 2, 4))
        place("east_head", "bedding", (5, 1), "N", "edge", (5, 1, 6, 2))
        place("east_foot", "bedding", (6, 3), "W", "edge", (6, 2, 7, 3))
    elif encounter.id == "encounter.ghoul" and size == (8, 8) and "stone_shelves_half_cover" in sources:
        # The eleven shelves are beyond the walkable floor. No new cover.
        place("left", "shelf", (1, 0), "S", "rim", (1, 0, 2, 0))
        place("coffer", "shelf", (3, 0), "S", "rim", (3, 0, 4, 0))
        place("right", "shelf", (5, 0), "S", "rim", (5, 0, 6, 0))
        place("biers", "shelf", (0, 2), "E", "rim", (0, 1, 0, 3))
