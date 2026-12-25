from __future__ import annotations

from dataclasses import dataclass
import math

# Tactical Euclidean grid circle (user-chosen grid geometry, see rules/engine-mapping.md):
# orthogonal steps cost 1.0 square (5 ft), diagonal steps cost sqrt(2) (~1.414 squares),
# and Difficult Terrain doubles the step's cost. 5-ft melee reach remains all 8 adjacent cells.
SQUARE_COST = 1.0
DIFFICULT_COST = 2.0
ORTHO_COST = SQUARE_COST
DIAGONAL_COST = math.sqrt(2.0)


def euclidean_distance(a: tuple[int, int], b: tuple[int, int]) -> float:
    """True center-to-center Euclidean distance in grid squares."""
    return math.hypot(a[0] - b[0], a[1] - b[1])


def step_cost(
    a: tuple[int, int],
    b: tuple[int, int],
    *,
    difficult: set[tuple[int, int]] | None = None,
) -> float:
    """Movement cost to enter `b` from adjacent `a` (Euclidean grid circle)."""
    base = DIAGONAL_COST if (a[0] != b[0] and a[1] != b[1]) else ORTHO_COST
    if difficult and b in difficult:
        return base * DIFFICULT_COST
    return base


# (dx, dy, cost, facing)
NEIGHBOR_STEPS: tuple[tuple[int, int, float, str], ...] = (
    (0, 1, ORTHO_COST, "S"),
    (-1, 1, DIAGONAL_COST, "SW"),
    (-1, 0, ORTHO_COST, "W"),
    (-1, -1, DIAGONAL_COST, "NW"),
    (0, -1, ORTHO_COST, "N"),
    (1, -1, DIAGONAL_COST, "NE"),
    (1, 0, ORTHO_COST, "E"),
    (1, 1, DIAGONAL_COST, "SE"),
)


@dataclass(frozen=True, slots=True)
class Grid:
    width: int
    height: int
    movement_surcharge: float = 0
    climb_speed: bool = False
    heights: tuple[tuple[int, int, int], ...] = ()
    swimming_tiles: frozenset[tuple[int, int]] = frozenset()
    swim_speed: bool = False

    def swim_cost(self, destination):
        """Climbing, Swimming and Crawling, rules/SRD_CC_v5.2.pdf.

        Only explicitly authored swimming cells count; wading art is not depth.
        A Swim Speed removes the extra foot per foot spent swimming.
        """
        return int(destination in self.swimming_tiles and not self.swim_speed)

    def climb_cost(self, a, b, difficult=False):
        """Authored vertical leg, in feet. Climbing, rules/SRD_CC_v5.2.pdf.

        Adjacent centers retain their horizontal grid step. Traversing a ledge
        adds a vertical climb; no invented checks on ordinary handholds.
        """
        if not self.heights:
            return 0
        heights = {(x, y): height for x, y, height in self.heights}
        return abs(heights.get(a, 0) - heights.get(b, 0)) / 5 * ((2 if difficult else 1) if self.climb_speed else (3 if difficult else 2))

    def hop_cost(
        self,
        a: tuple[int, int],
        b: tuple[int, int],
        *,
        difficult: set[tuple[int, int]] | None = None,
    ) -> float:
        """Full Euclidean movement cost for one adjacent step including terrain/status surcharges."""
        base = DIAGONAL_COST if (a[0] != b[0] and a[1] != b[1]) else ORTHO_COST
        is_hard = bool(difficult and b in difficult)
        return (
            base * (1.0 + float(is_hard) + self.swim_cost(b) + self.movement_surcharge)
            + self.climb_cost(a, b, is_hard)
        )

    def in_bounds(self, x: int, y: int) -> bool:
        return 0 <= x < self.width and 0 <= y < self.height

    def is_walkable(
        self,
        x: int,
        y: int,
        blocked: set[tuple[int, int]] | None = None,
    ) -> bool:
        if not self.in_bounds(x, y):
            return False
        if blocked and (x, y) in blocked:
            return False
        return True

    def neighbors(
        self,
        x: int,
        y: int,
        blocked: set[tuple[int, int]] | None = None,
    ) -> list[tuple[int, int, float, str]]:
        """8-dir steps. Diagonals cannot clip through a blocked orthogonal corner."""
        result: list[tuple[int, int, float, str]] = []
        for dx, dy, cost, facing in NEIGHBOR_STEPS:
            nx, ny = x + dx, y + dy
            if not self.is_walkable(nx, ny, blocked):
                continue
            if dx != 0 and dy != 0:
                if not self.is_walkable(x + dx, y, blocked):
                    continue
                if not self.is_walkable(x, y + dy, blocked):
                    continue
            result.append((nx, ny, cost, facing))
        return result

    def adjacent_coords(self, x: int, y: int) -> list[tuple[int, int]]:
        coords: list[tuple[int, int]] = []
        for dx, dy, _cost, _facing in NEIGHBOR_STEPS:
            nx, ny = x + dx, y + dy
            if self.in_bounds(nx, ny):
                coords.append((nx, ny))
        return coords
