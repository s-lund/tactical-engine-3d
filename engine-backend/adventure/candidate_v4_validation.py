"""Semantic checks for candidate v4 (BM17). Frozen v1–v3 validators are reused unchanged.

A v4 candidate is valid when (1) its v3 projection, which omits every mirror
and the v4-only fields, passes the complete frozen v3 validation, and (2) each
mirror repeats a validated own-location trap action or scene exactly, differing
only in identity, evidence, label and the other end of that trap's route. So a
mirror cannot introduce any rule, cost, effect or requirement the v3 contract
has not already accepted at the trap's own location.
"""
from __future__ import annotations

from adventure import candidate_v2 as v2
from adventure import candidate_v3 as v3
from adventure import candidate_v4 as c
from adventure.candidate_validation import CandidateError
from adventure.candidate_v2_validation import TABLES
from adventure.candidate_v3_validation import validate_candidate_v3

_ACTION_OWN = {"id", "evidence", "location", "label", "mirror_of"}
_SCENE_OWN = {"id", "evidence", "location", "actions", "mirror_of"}


def v3_projection(ir: c.Candidate) -> v3.Candidate:
    """The same package without mirrors or v4-only fields, as a v3 candidate."""
    data = ir.model_dump(mode="python")
    data.update(schema_version=3, profile="authored-district-v3")
    data.pop("text_supplements")
    data["traps"] = [{k: v for k, v in trap.items() if k != "access"} for trap in data["traps"]]
    for table in ("actions", "scenes"):
        data[table] = [{k: v for k, v in row.items() if k != "mirror_of"}
                       for row in data[table] if row["mirror_of"] is None]
    return v3.Candidate.model_validate(data)


def validate_candidate_v4(ir: c.Candidate, catalog) -> None:
    validate_candidate_v3(v3_projection(ir), catalog)
    issues: list[str] = []
    traps = {t.id: t for t in ir.traps}
    routes = {r.id: r for r in ir.routes}
    actions = {a.id: a for a in ir.actions}
    assets = {a.id: a for a in catalog.assets}
    sources = {s.id for s in ir.sources}
    declared = [row.id for table in TABLES for row in getattr(ir, table)]
    if len(declared) != len(set(declared)):
        issues.append("$: mirror IDs must be unique across the package")
    if len(set(ir.text_supplements)) != len(ir.text_supplements):
        issues.append("$.text_supplements: duplicate entries")

    def far_end(trap):
        route = routes.get(trap.trigger.route)
        if route is None or trap.location not in {route.start, route.end}:
            return None
        return route.end if route.start == trap.location else route.start

    for i, trap in enumerate(ir.traps):
        if trap.access == "route_ends" and not isinstance(trap.trigger, v2.RouteTrigger):
            issues.append(f"$.traps[{i}].access: route_ends needs a route trigger")

    def evidence(row, path):
        for j, item in enumerate(row.evidence):
            if item.source not in sources:
                issues.append(f"{path}.evidence[{j}].source: unknown source {item.source!r}")

    mirror_of: dict[str, str] = {}  # original action -> mirror
    mirror_at: dict[str, str] = {}  # mirror action -> its location
    for i, action in enumerate(ir.actions):
        if action.mirror_of is None:
            continue
        path = f"$.actions[{i}]"
        evidence(action, path)
        base = actions.get(action.mirror_of)
        if base is None or base.mirror_of is not None:
            issues.append(f"{path}.mirror_of: must name an own (non-mirror) action")
            continue
        if base.id in mirror_of:
            issues.append(f"{path}.mirror_of: {base.id} already has a mirror")
        mirror_of[base.id] = action.id
        effects = [] if not isinstance(base.resolution, v2.Fixed) else base.resolution.result.effects
        targets = {e.trap for e in effects if isinstance(e, v2.SearchTrap | v2.DisarmTrap)}
        trap = traps.get(next(iter(targets))) if len(targets) == 1 else None
        if (trap is None or not effects or len(targets) != 1
                or not all(isinstance(e, v2.SearchTrap | v2.DisarmTrap) for e in effects)):
            issues.append(f"{path}.mirror_of: only a search/disarm action of one trap can be mirrored")
            continue
        if trap.access != "route_ends" or base.location != trap.location:
            issues.append(f"{path}.mirror_of: {trap.id} is not a route_ends trap searched at its own location")
            continue
        if action.location != far_end(trap):
            issues.append(f"{path}.location: a mirror stands at the other end of {trap.trigger.route}")
        mirror_at[action.id] = action.location
        if action.model_dump(exclude=_ACTION_OWN) != base.model_dump(exclude=_ACTION_OWN):
            issues.append(f"{path}: a mirror must repeat {base.id} exactly")
        label = assets.get(action.label.text_id)
        if label is None or label.kind != "label":
            issues.append(f"{path}.label: requires an approved label text")

    scenes = {s.id: s for s in ir.scenes}
    shown: list[str] = []
    for i, scene in enumerate(ir.scenes):
        if scene.mirror_of is None:
            continue  # the v3 projection already rejects an own scene naming a mirror
        path = f"$.scenes[{i}]"
        evidence(scene, path)
        base = scenes.get(scene.mirror_of)
        if base is None or base.mirror_of is not None:
            issues.append(f"{path}.mirror_of: must name an own (non-mirror) scene")
            continue
        if base.speaker is not None or base.greeting is not None or base.on_talk:
            issues.append(f"{path}.mirror_of: a mirrored scene has no speaker or greeting")
        expected = [mirror_of.get(key) for key in base.actions]
        if not base.actions or None in expected or scene.actions != expected:
            issues.append(f"{path}.actions: must mirror every action of {base.id}, in order")
        if any(mirror_at.get(key) != scene.location for key in scene.actions):
            issues.append(f"{path}.location: must be where its mirrored actions stand")
        if scene.model_dump(exclude=_SCENE_OWN) != base.model_dump(exclude=_SCENE_OWN):
            issues.append(f"{path}: a mirror must repeat {base.id} exactly")
        shown.extend(scene.actions)
    for key in mirror_at:
        if shown.count(key) != 1:
            issues.append(f"$.actions<{key}>: a mirror action appears in exactly one mirror scene")
    if issues:
        raise CandidateError(issues)
