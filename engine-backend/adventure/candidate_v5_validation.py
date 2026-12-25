"""Semantic checks for candidate v5 (BM20). Frozen v1–v4 validators are reused unchanged.

A v5 candidate is valid when (1) its v4 projection passes the complete frozen
v4 validation (and with it v3 and v2), and (2) the v5 checks below accept every
construct the projection neutralized. The projection replaces each v5
construct by a strictly weaker stand-in, so the frozen checks still see every
other row exactly as authored:

- conditions that read an imported fact, and conditions on a v5 trap, become
  `always` (a relaxation of the conservative reachability check);
- search/disarm effects on a v5 trap are removed, and v5 trap rows are dropped;
- a Specter or Wight combatant becomes a gearless Zombie in the same slot
  (position, actor and deployment checks are unchanged);
- an imported quest giver becomes an own actor (validation only);
- an imported location's site that the dependency itself imports is listed
  with that extension's sites (validation only; composition proves the import);
- rest conditions, imported facts and imported descriptions are omitted.

Rules: Gameplay Toolbox → Traps → Poisoned Darts (p.200); Monsters → Specter
(p.324), Wight (p.338); rules/SRD_CC_v5.2.pdf; see NOTICE.
"""
from __future__ import annotations

from collections import Counter

from adventure import candidate as c1
from adventure import candidate_v2 as v2
from adventure import candidate_v3 as v3
from adventure import candidate_v4 as v4
from adventure import candidate_v5 as c
from adventure.candidate_validation import CandidateError, walk
from adventure.candidate_v2_validation import TABLES
from adventure.candidate_v4_validation import validate_candidate_v4
from srd.monsters_v5 import V5_BLOCKS

# Reviewed v5 trap registry (Gameplay Toolbox → Traps, rules/SRD_CC_v5.2.pdf).
# The SRD gives two separate DC 15 Search actions (walls, then floor); the
# contract merges them into one search with one threshold because the DCs are
# equal, so both tiers share the threshold (declared adaptation).
V5_TRAPS = {
    "Poisoned Darts": dict(
        page=200, severity="Deadly Trap (Levels 1-4)", save=("dexterity", 13), damage=(1, 6, "poison"),
        count=(1, 3), on_success="no_damage", condition=None, tiers=[15, 15], reset="rearm_until",
        max_triggers=3, methods=(v2.ConsumeItemDisarm, c.NoItemDisarm), adaptation_required=True),
}
_TRAP_OPS = {"trap_armed", "trap_found", "trap_status"}
_TRAP_EFFECTS = {"search_trap", "disarm_trap"}


def _rewrite(value, imported_facts: set[str], v5_traps: set[str]):
    if isinstance(value, list):
        rows = [_rewrite(row, imported_facts, v5_traps) for row in value]
        return [row for row in rows if not (isinstance(row, dict) and row.get("op") in _TRAP_EFFECTS
                                            and row.get("trap") in v5_traps)]
    if not isinstance(value, dict):
        return value
    op = value.get("op")
    if op == "facts" and set(value.get("facts", ())) & imported_facts:
        return {"op": "always"}
    if op in _TRAP_OPS and value.get("trap") in v5_traps:
        return {"op": "always"}
    return {key: _rewrite(row, imported_facts, v5_traps) for key, row in value.items()}


def v4_projection(ir: c.Candidate) -> v4.Candidate:
    """The same package with every v5 construct neutralized, as a v4 candidate."""
    imported_facts = {key for e in ir.extends for key in e.facts}
    v5_traps = {t.id for t in ir.traps if t.srd_trap in V5_TRAPS}
    own_actors = [a.id for a in ir.actors]
    data = ir.model_dump(mode="python")
    data.update(schema_version=4, profile="authored-district-v4")
    data.pop("imported_descriptions")
    for extension in data["extends"]:
        extension.pop("facts")
        for loc in extension["locations"]:
            # v5: the site of an imported location may be one the dependency
            # itself imports (composition proves it); the frozen per-extension
            # rule sees it as declared here.
            if loc["site"] not in extension["sites"]:
                extension["sites"].append(loc["site"])
    for loc in data["locations"]:
        if loc["rest"] is not None:
            loc["rest"].pop("requires")
    traps = []
    for trap in data["traps"]:
        if trap["id"] in v5_traps:
            continue
        trap.pop("max_triggers")
        trap.pop("exhausted_message")
        trap["damage"].pop("count")
        traps.append(trap)
    data["traps"] = traps
    for quest in data["quests"]:
        if quest["giver"] not in own_actors and own_actors:
            quest["giver"] = own_actors[0]  # Imported giver: checked by the v5 rules below.
    for encounter in data["encounters"]:
        for unit in encounter["combatants"]:
            creature = unit["creature"]
            if creature["kind"] == "srd" and creature["srd_ref"] in V5_BLOCKS:
                unit["creature"] = {"kind": "srd", "srd_ref": "Zombie"}
                unit["recoverable_gear"] = []
    data = _rewrite(data, imported_facts, v5_traps)
    return v4.Candidate.model_validate(data)


def own_state_issues(node, ir: c.Candidate, path: str) -> list[str]:
    """A condition that reads only this package's own state (no imported, light
    or party-level inputs)."""
    issues = []
    own = dict(flags={r.id for r in ir.flags}, quests={r.id: r for r in ir.quests}, facts={r.id for r in ir.facts},
               sources={r.id for r in ir.item_sources}, encounters={r.id for r in ir.encounters},
               caches={r.id for r in ir.caches}, campaign_facts={r.id for r in ir.campaign_facts},
               traps={r.id: r for r in ir.traps}, containers={r.id for r in ir.containers},
               attempts={a.resolution.attempt for a in ir.actions if isinstance(a.resolution, c1.SkillCheck)})
    for where, item in walk(node, path):
        if isinstance(item, c1.Always | c1.All | c1.AnyOf):
            continue
        ok = False
        if isinstance(item, c1.Flag):
            ok = item.flag in own["flags"]
        elif isinstance(item, c1.QuestStatus):
            quest = own["quests"].get(item.quest)
            ok = quest is not None and set(item.states) <= set(quest.states)
        elif isinstance(item, c1.Facts):
            ok = set(item.facts) <= own["facts"]
        elif isinstance(item, c1.SourceState):
            ok = item.source in own["sources"]
        elif isinstance(item, c1.EncounterStatus):
            ok = item.encounter in own["encounters"]
        elif isinstance(item, c1.CacheStatus):
            ok = item.cache in own["caches"]
        elif isinstance(item, c1.Attempted):
            ok = item.attempt in own["attempts"]
        elif isinstance(item, v2.CampaignFact):
            ok = item.fact in own["campaign_facts"]
        elif isinstance(item, v2.TrapArmed):
            ok = item.trap in own["traps"]
        elif isinstance(item, v2.TrapFound):
            trap = own["traps"].get(item.trap)
            ok = trap is not None and item.tier in {t.id for t in trap.discovery.tiers}
        elif isinstance(item, v2.ContainerOpen | v2.ContainerTaken):
            ok = item.container in own["containers"]
        elif not isinstance(item, c1.Light | v2.PartyLevelBelow):
            continue  # Not a condition node (for example a list or the ID strings).
        if not ok:
            issues.append(f"{where}: may read only this package's own declared state")
    return issues


def _results(action):
    r = action.resolution
    return [r.result] if isinstance(r, c1.Fixed) else [r.success, r.failure]


def _pre_projection_issues(ir: c.Candidate, catalog) -> list[str]:
    issues: list[str] = []
    assets = {a.id: a for a in catalog.assets}
    routes = {r.id: r for r in ir.routes}

    def text(ref, path, kinds):
        asset = assets.get(ref.text_id)
        if asset is None or asset.kind not in kinds:
            issues.append(f"{path}: requires approved {sorted(kinds)} text {ref.text_id!r}")

    for i, trap in enumerate(ir.traps):
        path = f"$.traps[{i}]"
        if trap.srd_trap not in V5_TRAPS:
            if (trap.damage.count is not None or trap.on_success != "half_damage"
                    or trap.reset == "rearm_until" or trap.max_triggers is not None
                    or trap.exhausted_message is not None
                    or any(isinstance(m, c.NoItemDisarm) for m in trap.disarm)):
                issues.append(f"{path}: v5 trap options belong only to the reviewed v5 trap registry")
            continue
        expected = V5_TRAPS[trap.srd_trap]
        if (trap.save.ability, trap.save.dc) != expected["save"]:
            issues.append(f"{path}.save: {trap.srd_trap} save must be {expected['save']}")
        if (trap.damage.dice, trap.damage.die, trap.damage.damage_type) != expected["damage"]:
            issues.append(f"{path}.damage: {trap.srd_trap} damage per dart must be {expected['damage']}")
        count = (trap.damage.count.dice, trap.damage.count.die) if trap.damage.count else None
        if count != expected["count"]:
            issues.append(f"{path}.damage.count: {trap.srd_trap} rolls {expected['count']} darts")
        if trap.on_success != expected["on_success"]:
            issues.append(f"{path}.on_success: {trap.srd_trap} deals no damage on a success")
        if trap.condition is not None:
            issues.append(f"{path}.condition: {trap.srd_trap} imposes no condition")
        if [t.minimum_total for t in trap.discovery.tiers] != expected["tiers"]:
            issues.append(f"{path}.discovery.tiers: {trap.srd_trap} thresholds must be {expected['tiers']}")
        tiers = [t.id for t in trap.discovery.tiers]
        if len(tiers) != len(set(tiers)):
            issues.append(f"{path}.discovery.tiers: duplicate entries")
        if trap.reset != expected["reset"] or trap.max_triggers != expected["max_triggers"]:
            issues.append(f"{path}.reset: {trap.srd_trap} rearms until it has fired "
                          f"{expected['max_triggers']} times")
        if expected["adaptation_required"] and not trap.adaptation:
            issues.append(f"{path}.adaptation: declare the exploration adaptation of this SRD trap")
        methods = [m.id for m in trap.disarm]
        if len(methods) != len(set(methods)):
            issues.append(f"{path}.disarm: duplicate entries")
        for j, method in enumerate(trap.disarm):
            if method.requires_tier not in tiers:
                issues.append(f"{path}.disarm[{j}].requires_tier: unknown discovery tier")
            if not isinstance(method, expected["methods"]):
                issues.append(f"{path}.disarm[{j}]: {trap.srd_trap} has no reviewed {method.method} disarm")
        if trap.warning is not None:
            if trap.warning.tier not in tiers:
                issues.append(f"{path}.warning.tier: unknown discovery tier")
            text(trap.warning.text, f"{path}.warning.text", {"message"})
        text(trap.trigger_message, f"{path}.trigger_message", {"message"})
        if trap.exhausted_message is not None:
            text(trap.exhausted_message, f"{path}.exhausted_message", {"message"})
        if trap.name is not None:
            text(trap.name, f"{path}.name", {"label"})
        if not isinstance(trap.trigger, v2.RouteTrigger):
            issues.append(f"{path}.trigger: {trap.srd_trap} is a pressure plate on a route")
            continue
        route = routes.get(trap.trigger.route)
        if route is None or trap.location not in {route.start, route.end}:
            issues.append(f"{path}.trigger.route: a route trap must be at one end of a declared route")
        if trap.targets != "all_living_heroes":
            issues.append(f"{path}.targets: a crossing trap affects the whole crossing party")
        if trap.location not in {loc.id for loc in ir.locations}:
            issues.append(f"{path}.location: unknown own location")
        sources = {s.id for s in ir.sources}
        for j, item in enumerate(trap.evidence):
            if item.source not in sources:
                issues.append(f"{path}.evidence[{j}].source: unknown source {item.source!r}")
    for i, trap in enumerate(ir.traps):
        if trap.reset == "rearm_until" and trap.max_triggers is None:
            issues.append(f"$.traps[{i}].max_triggers: rearm_until needs a firing limit")
        if trap.reset != "rearm_until" and trap.max_triggers is not None:
            issues.append(f"$.traps[{i}].max_triggers: only rearm_until has a firing limit")
    return issues


def validate_candidate_v5(ir: c.Candidate, catalog) -> None:
    issues = _pre_projection_issues(ir, catalog)
    if issues:
        raise CandidateError(issues)
    validate_candidate_v4(v4_projection(ir), catalog)
    assets = {a.id: a for a in catalog.assets}
    sources = {s.id for s in ir.sources}
    own_ids = {row.id for table in ("sites", "locations", "routes", "actors", "quests", "flags", "facts",
                                    "items", "item_sources", "caches", "rewards", "encounters", "traps",
                                    "containers", "shops", "services", "actions", "scenes", "obstacles",
                                    "documents", "assets", "campaign_facts", "imported_descriptions")
               for row in getattr(ir, table)}
    declared = Counter(row.id for table in TABLES for row in getattr(ir, table))
    for i, row in enumerate(ir.imported_descriptions):
        if declared[row.id] + [r.id for r in ir.imported_descriptions].count(row.id) > 1:
            issues.append(f"$.imported_descriptions[{i}].id: duplicate ID {row.id}")
    imported_facts = [key for e in ir.extends for key in e.facts]
    other_imports = [key for e in ir.extends for key in
                     [*e.sites, *(r.id for r in e.locations), *(r.id for r in e.actors),
                      *(r.id for r in e.quests), *e.campaign_facts]]
    imported_locations = {r.id for e in ir.extends for r in e.locations}
    imported_actors = {r.id for e in ir.extends for r in e.actors}
    own_facts = {f.id for f in ir.facts}
    traps = {t.id: t for t in ir.traps}
    v5_traps = {key: t for key, t in traps.items() if t.srd_trap in V5_TRAPS}
    routes = {r.id: r for r in ir.routes}

    for key, n in Counter(imported_facts).items():
        if n > 1:
            issues.append(f"$.extends: fact {key} imported more than once")
        if key in own_ids:
            issues.append(f"$.extends: imported fact {key} is also declared by this package")
        if key in other_imports:
            issues.append(f"$.extends: imported fact {key} collides with another import")
    for path, node in walk(ir):
        if isinstance(node, c1.Learn) and node.fact in imported_facts:
            issues.append(f"{path}.fact: cross-package write: fact {node.fact} is imported read-only")
        elif isinstance(node, c1.Facts):
            unknown = set(node.facts) - own_facts - set(imported_facts)
            if unknown:
                issues.append(f"{path}.facts: unknown facts {sorted(unknown)}")
        elif isinstance(node, v2.TrapFound | v2.TrapArmed | v3.TrapStatus) and node.trap in v5_traps:
            if isinstance(node, v2.TrapFound) and node.tier not in {t.id for t in v5_traps[node.trap].discovery.tiers}:
                issues.append(f"{path}.tier: unknown discovery tier {node.tier!r}")

    for i, quest in enumerate(ir.quests):
        if quest.giver not in {a.id for a in ir.actors} | imported_actors:
            issues.append(f"$.quests[{i}].giver: unknown own or imported actor {quest.giver!r}")

    seen_locations = set()
    for i, row in enumerate(ir.imported_descriptions):
        path = f"$.imported_descriptions[{i}]"
        if row.location not in imported_locations:
            issues.append(f"{path}.location: must be an imported location")
        if row.location in seen_locations:
            issues.append(f"{path}.location: one description entry per imported location")
        seen_locations.add(row.location)
        for j, item in enumerate(row.evidence):
            if item.source not in sources:
                issues.append(f"{path}.evidence[{j}].source: unknown source {item.source!r}")
        for j, variant in enumerate(row.variants):
            asset = assets.get(variant.text.text_id)
            if asset is None or asset.kind != "narration":
                issues.append(f"{path}.variants[{j}].text: requires approved narration text")
            issues.extend(own_state_issues(variant.when, ir, f"{path}.variants[{j}].when"))

    for i, loc in enumerate(ir.locations):
        if loc.rest is not None and loc.rest.requires is not None:
            issues.extend(own_state_issues(loc.rest.requires, ir, f"$.locations[{i}].rest.requires"))

    for i, encounter in enumerate(ir.encounters):
        for j, unit in enumerate(encounter.combatants):
            if isinstance(unit.creature, c1.ExactCreature) and unit.creature.srd_ref in V5_BLOCKS:
                block = V5_BLOCKS[unit.creature.srd_ref]
                if Counter(unit.recoverable_gear) - Counter(block.gear):
                    issues.append(f"$.encounters[{i}].combatants[{j}].recoverable_gear: "
                                  "gear not listed in the exact stat block")

    def ends(trap):
        route = routes[trap.trigger.route]
        if trap.access == "route_ends":
            return {route.start, route.end}
        return {trap.location}

    for i, action in enumerate(ir.actions):
        path = f"$.actions[{i}]"
        for j, result in enumerate(_results(action)):
            touched = [e.trap for e in result.effects if isinstance(e, v2.SearchTrap | v2.DisarmTrap)
                       and e.trap in v5_traps]
            if len(touched) != len(set(touched)):
                issues.append(f"{path}: conflicting duplicate writes in one atomic result")
            for effect in result.effects:
                if not isinstance(effect, v2.SearchTrap | v2.DisarmTrap) or effect.trap not in v5_traps:
                    continue
                trap = v5_traps[effect.trap]
                if action.mirror_of is not None:
                    issues.append(f"{path}.mirror_of: a v5 trap's actions stand at either end directly")
                if action.location not in ends(trap):
                    issues.append(f"{path}.location: {trap.id} is searched and disarmed at "
                                  f"{sorted(ends(trap))}")
                if action.trigger != "player":
                    issues.append(f"{path}: trap search/disarm must be a player action")
                if isinstance(effect, v2.DisarmTrap) and effect.method not in {m.id for m in trap.disarm}:
                    issues.append(f"{path}: unknown disarm method {effect.method!r}")
    if issues:
        raise CandidateError(issues)
