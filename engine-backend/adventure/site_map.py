"""IR travel graph with authored illustration anchors (presentation, not geography rules)."""

from __future__ import annotations

from models import SiteMapEdgeView, SiteMapNodeView, SiteMapView

from adventure.ir import AdventureIR

# Anchors on site illustrations. Levels are explicit: graph rows are not floor numbers.
_PRESENTATION = {
    "mill_floor": (52, 40, "Ground"), "loft": (58, 16, "Upper floor"),
    "grain_store": (58, 64, "Lower floor"), "sluice_gate": (22, 49, "Lower floor"),
    "millers_room": (78, 40, "Ground"), "undercroft": (65, 85, "Lower floor"),
    "wheel_pit": (23, 78, "Lower floor"),
    "tavern": (75, 27, "Ground"), "street": (57, 60, "Ground"),
    "smithy": (31, 43, "Ground"), "chapel": (23, 73, "Ground"),
    "grounds": (32, 46, "Ground"), "desecrated_row": (72, 42, "Ground"),
    "shed": (36, 15, "Ground"), "crypt": (62, 80, "Below ground"),
    "m1": (23, 19, "Entrance"), "m2": (46, 33, "Upper galleries"),
    "m3": (37, 53, "Lower galleries"), "m4": (70, 32, "Above the drift"),
    "m5": (80, 53, "Lower galleries"), "m6": (57, 70, "Deep workings"),
    "m7": (50, 89, "Deep workings"),
}

# +x east, +y physically higher (loft above mill floor).
_VIA_DELTA: dict[str, tuple[int, int]] = {
    "stair_down": (0, -1),
    "stair_up": (0, 1),
    "steps_down": (0, -1),
    "steps_up": (0, 1),
    "passage_east": (1, 0),
    "passage_west": (-1, 0),
}


def _via_delta(via: str, source_id: str, dest_id: str) -> tuple[int, int]:
    if via in _VIA_DELTA:
        return _VIA_DELTA[via]
    if via == "ladder":
        if dest_id.endswith("loft"):
            return (0, 1)
        if source_id.endswith("loft"):
            return (0, -1)
        return (0, 1)
    if via == "low_arch":
        if "grain" in source_id and "sluice" in dest_id:
            return (-1, 0)
        if "sluice" in source_id and "grain" in dest_id:
            return (1, 0)
        return (-1, 0)
    return (0, 0)


def _nearest_free(
    occupied: dict[tuple[int, int], str], seed: tuple[int, int]
) -> tuple[int, int]:
    if seed not in occupied:
        return seed
    sx, sy = seed
    for radius in range(1, 8):
        for dx in range(-radius, radius + 1):
            for dy in range(-radius, radius + 1):
                cell = (sx + dx, sy + dy)
                if cell not in occupied:
                    return cell
    return (sx + 8, sy)


def layout_locations(ir: AdventureIR) -> dict[str, tuple[int, int]]:
    """Place every location from exits. Coordinates are physical (east, up)."""
    start = ir.adventure.entry_location
    pos: dict[str, tuple[int, int]] = {start: (0, 0)}
    occupied: dict[tuple[int, int], str] = {(0, 0): start}
    queue = [start]
    while queue:
        current = queue.pop(0)
        cx, cy = pos[current]
        for exit_spec in ir.location(current).exits:
            if exit_spec.to in pos:
                continue
            dx, dy = _via_delta(exit_spec.via, current, exit_spec.to)
            cell = _nearest_free(occupied, (cx + dx, cy + dy))
            pos[exit_spec.to] = cell
            occupied[cell] = exit_spec.to
            queue.append(exit_spec.to)
    for location in ir.locations:
        if location.id in pos:
            continue
        cell = _nearest_free(occupied, (0, 0))
        pos[location.id] = cell
        occupied[cell] = location.id
    return pos


def build_site_map(
    ir: AdventureIR,
    *,
    current_id: str,
    water: dict[str, str],
    open_obstacles: set[str],
    location_ids: set[str] | None = None,
    extra_open: set[str] | None = None,
) -> SiteMapView:
    opened = set(open_obstacles) | (extra_open or set())
    physical = layout_locations(ir)
    chosen = [
        loc
        for loc in ir.locations
        if location_ids is None or loc.id in location_ids
    ]
    if not chosen:
        chosen = list(ir.locations)
    xs = [physical[loc.id][0] for loc in chosen]
    ys = [physical[loc.id][1] for loc in chosen]
    min_x, min_y = min(xs), min(ys)
    max_y = max(ys)
    nodes: list[SiteMapNodeView] = []
    allowed = {loc.id for loc in chosen}
    for location in chosen:
        east, up = physical[location.id]
        col = east - min_x
        row = max_y - up
        nodes.append(
            SiteMapNodeView(
                id=location.id,
                name=location.name,
                col=col,
                row=row,
                water=water.get(location.id, location.water_depth),
                current=location.id == current_id,
            )
        )
    seen: set[tuple[str, str]] = set()
    edges: list[SiteMapEdgeView] = []
    for location in chosen:
        for exit_spec in location.exits:
            if exit_spec.to not in allowed:
                continue
            pair = tuple(sorted((location.id, exit_spec.to)))
            if pair in seen:
                continue
            seen.add(pair)
            blocked = bool(
                exit_spec.blocked_by and exit_spec.blocked_by not in opened
            )
            if not blocked:
                reverse = next(
                    (
                        item
                        for item in ir.location(exit_spec.to).exits
                        if item.to == location.id
                    ),
                    None,
                )
                if reverse and reverse.blocked_by:
                    blocked = reverse.blocked_by not in opened
            edges.append(
                SiteMapEdgeView(a=pair[0], b=pair[1], blocked=blocked)
            )
    cols = max((node.col for node in nodes), default=0) + 1
    rows = max((node.row for node in nodes), default=0) + 1
    site = ir.site_of(current_id)
    art = site.id.removeprefix("site.") if site else "mill"
    for node in nodes:
        node.x, node.y, node.level = _PRESENTATION.get(
            node.id.removeprefix("loc."),
            (12 + 76 * node.col / max(1, cols - 1), 15 + 70 * node.row / max(1, rows - 1), "Ground"),
        )
    return SiteMapView(
        nodes=nodes, edges=edges, cols=cols, rows=rows, art=art,
        title=site.name if site else "Ashgate Mill",
        perspective="Side cutaway" if art in {"mill", "mine"} else "Bird’s-eye view",
    )
