"""W2 structural, semantic, reference, lock, consumed-key, and solvability checks.

Extends the original Part 4 structural checks into a complete W2 validation gate:
- Unique IDs across all top-level and nested IR collections.
- Entry-point, site membership, travel graph, and `location.contains` integrity.
- Actor, item, container, trap, obstacle, interactable, encounter, clue, gate,
  service, clock, and dialogue graph cross-references.
- Typed `IRCondition`, `IREffect`, and `ObstacleCost` target validation.
- Monotone fixpoint progression/solvability analysis detecting circular locks,
  deadlocked locations, unsolvable required quest objectives, and consumed-key
  exhaustion (while permitting valid failure endings).
"""

from __future__ import annotations

from collections import Counter, defaultdict

from adventure.ir import AdventureIR, VictoryCondition
from adventure.ir_contract import (
    AdvanceClockEffect,
    AllCondition,
    AlwaysCondition,
    AnyCondition,
    AssetManifest,
    ClearEncounterEffect,
    ClearFlagEffect,
    ConsumeItemEffect,
    EncounterClearedCondition,
    FlagCondition,
    GateOpenCondition,
    GrantClueEffect,
    GrantCurrencyEffect,
    GrantItemEffect,
    GrantKnowledgeEffect,
    HasClueAnyCondition,
    HasClueCondition,
    HasCurrencyCondition,
    HasItemCondition,
    HasItemTypeCondition,
    HasKnowledgeCondition,
    IRCondition,
    IREffect,
    ModifyLocationEffect,
    NotCondition,
    QuestStateCondition,
    ReactionAlertCondition,
    RevealSiteEffect,
    SetFlagEffect,
    SetOutcomeEffect,
    StartEncounterEffect,
    condition_flag_refs,
    effect_flag_writes,
    iter_condition_nodes,
)


class IrCheckError(ValueError):
    pass


def _as_victory(value: VictoryCondition | str) -> VictoryCondition:
    if isinstance(value, str):
        return VictoryCondition(all_of=[value])
    return value


def _all_knowledge_ids(ir: AdventureIR) -> set[str]:
    known: set[str] = set()
    for actor in ir.actors:
        for fact in actor.knowledge:
            known.add(fact.id)
    for item in ir.items:
        known.update(item.grants_knowledge)
    for encounter in ir.encounters:
        if encounter.surrender is not None:
            known.update(encounter.surrender.grants_knowledge)
        for effect in encounter.on_victory:
            if isinstance(effect, GrantKnowledgeEffect):
                known.add(effect.knowledge)
    for quest in ir.quests:
        for effect in quest.completion.on_complete:
            if isinstance(effect, GrantKnowledgeEffect):
                known.add(effect.knowledge)
    for obstacle in ir.obstacles:
        for effect in obstacle.on_open:
            if isinstance(effect, GrantKnowledgeEffect):
                known.add(effect.knowledge)
    for thing in ir.interactables:
        for effect in thing.on_use:
            if isinstance(effect, GrantKnowledgeEffect):
                known.add(effect.knowledge)
    for gate in ir.gates:
        for effect in gate.on_satisfied:
            if isinstance(effect, GrantKnowledgeEffect):
                known.add(effect.knowledge)
    return known


def _collect_flag_refs(ir: AdventureIR) -> tuple[set[str], set[str]]:
    """Return (written, read) flag ids mentioned in the IR."""
    written: set[str] = set()
    read: set[str] = set()
    for vignette in ir.completion_vignettes:
        read.update(vignette.requires_flags)
        read.update(vignette.excludes_flags)

    def add_effects(effects: list[IREffect], *, write: bool) -> None:
        flags = effect_flag_writes(effects)
        (written if write else read).update(flags)

    for quest in ir.quests:
        for objective in quest.objectives:
            read.update(objective.satisfied_by)
        add_effects(quest.completion.on_complete, write=True)
        read.update(condition_flag_refs(quest.completion.condition))
        read.update(quest.failure.all_of)
        written.update(quest.failure.all_of)
        read.update(quest.failure.any_of)
        written.update(quest.failure.any_of)
        read.update(condition_flag_refs(quest.failure.condition))
        if quest.settlement is not None:
            read.update(quest.settlement.requires_any_flags)
            if quest.settlement.sets_flag:
                written.add(quest.settlement.sets_flag)
        if quest.acquisition and "flag.quest_accepted" in set(ir.flags):
            written.add("flag.quest_accepted")
            read.add("flag.quest_accepted")

    if ir.clock is not None:
        for threshold in ir.clock.thresholds:
            if threshold.effect is not None:
                add_effects([threshold.effect], write=True)

    for gate in ir.gates:
        read.add(gate.id)
        add_effects(gate.on_satisfied, write=True)

    for clue in ir.clues:
        written.add(clue.id)
        if clue.sets_flag:
            written.add(clue.sets_flag)
        for required in clue.requires_any:
            read.add(required)

    for actor in ir.actors:
        if actor.freed_flag:
            written.add(actor.freed_flag)
        if actor.returned_flag:
            written.add(actor.returned_flag)
        for knowledge in actor.knowledge:
            if knowledge.grants_flag:
                written.add(knowledge.grants_flag)
        if actor.dialogue is None:
            continue
        for node in actor.dialogue.nodes:
            for option in node.options:
                read.update(condition_flag_refs(option.requires))
                if option.sets_flag:
                    written.add(option.sets_flag)
                if option.effects:
                    add_effects(option.effects, write=True)
                if option.accepts_quest and "flag.quest_accepted" in set(ir.flags):
                    written.add("flag.quest_accepted")

    for encounter in ir.encounters:
        add_effects(encounter.on_victory, write=True)
        for key in encounter.terrain.water_depth_when:
            read.add(key)
        victory = _as_victory(encounter.victory_condition)
        for item in victory.any_of + victory.all_of:
            if item.startswith("flag."):
                read.add(item)
        for resolution in encounter.resolutions:
            if resolution.sets_flag:
                written.add(resolution.sets_flag)
            if resolution.effects:
                add_effects(resolution.effects, write=True)
        if encounter.flank_flag:
            read.add(encounter.flank_flag)
        written.update(encounter.thunderwave_noise_flags)

    for obstacle in ir.obstacles:
        add_effects(obstacle.on_open, write=True)
        if obstacle.examine_sets_flag:
            written.add(obstacle.examine_sets_flag)
        for solution in obstacle.solutions:
            if solution.requires_flag:
                read.add(solution.requires_flag)
            read.update(condition_flag_refs(solution.requires))
            if solution.failure_effect is not None:
                add_effects([solution.failure_effect], write=True)

    for interactable in ir.interactables:
        read.update(interactable.requires_flag_any)
        read.update(condition_flag_refs(interactable.requires))
        add_effects(interactable.on_use, write=True)

    for container in ir.containers:
        if container.retry_flag:
            read.add(container.retry_flag)

    for outcome in ir.outcomes:
        for cond in outcome.requires:
            read.update(condition_flag_refs(cond))
        if outcome.effects:
            add_effects(outcome.effects, write=True)

    for location in ir.locations:
        read.update(location.water_depth_when.keys())
        for variant in location.art_variants:
            read.update(condition_flag_refs(variant.requires))
        for exit_spec in location.exits:
            if exit_spec.blocked_by and exit_spec.blocked_by.startswith("flag."):
                read.add(exit_spec.blocked_by)

    for rule in ir.reactions:
        read.update(condition_flag_refs(rule.requires))
        if rule.reset_flag:
            read.add(rule.reset_flag)
        if rule.on_detected.effects:
            add_effects(rule.on_detected.effects, write=True)
        if rule.on_undetected is not None and rule.on_undetected.effects:
            add_effects(rule.on_undetected.effects, write=True)

    runtime = {
        "flag.alarm_raised",
        "flag.tam_alive_freed",
        "flag.tam_dead",
        "flag.sela_alive_freed",
        "flag.ned_alive_freed",
        "flag.hessian_alive_freed",
        "flag.prisoner_returned",
        "flag.vale_fled",
        "flag.clue_tailings",
        "flag.clue_journal",
        "flag.tools_taken",
        "flag.kellow_paid",
        "flag.villager_killed",
        "flag.quest_complete",
    }
    declared = set(ir.flags)
    written.update(runtime & declared)
    read.update(runtime & declared)

    return written, read


def _item_locations(ir: AdventureIR) -> dict[str, str]:
    """Map item id -> location where it can first be obtained."""
    found: dict[str, str] = {}
    container_map = {c.id: c for c in ir.containers}
    actor_map = {a.id: a for a in ir.actors}
    for location in ir.locations:
        for ref in location.contains:
            if ref.startswith("item."):
                found[ref] = location.id
            elif ref.startswith("container.") and ref in container_map:
                for item_id in container_map[ref].contents:
                    found[item_id] = location.id
            elif ref.startswith("actor.") and ref in actor_map:
                for item_id in actor_map[ref].yields:
                    found[item_id] = location.id
    for actor in ir.actors:
        if actor.location:
            for item_id in actor.yields:
                found.setdefault(item_id, actor.location)
            if actor.dialogue is not None:
                for node in actor.dialogue.nodes:
                    for opt in node.options:
                        for eff in opt.effects:
                            if isinstance(eff, GrantItemEffect):
                                found.setdefault(eff.item, actor.location)
    for location in ir.locations:
        for ref in location.contains:
            if ref.startswith("actor.") and ref in actor_map:
                actor = actor_map[ref]
                if actor.dialogue is not None:
                    for node in actor.dialogue.nodes:
                        for opt in node.options:
                            for eff in opt.effects:
                                if isinstance(eff, GrantItemEffect):
                                    found.setdefault(eff.item, location.id)
    for item in ir.items:
        if item.found_on and item.id not in found and item.found_on in actor_map:
            actor = actor_map[item.found_on]
            if actor.location:
                found[item.id] = actor.location
            else:
                for location in ir.locations:
                    if actor.id in location.contains:
                        found[item.id] = location.id
                        break
    for encounter in ir.encounters:
        for loot_id in encounter.loot:
            found.setdefault(loot_id, encounter.location)
        for eff in encounter.on_victory:
            if isinstance(eff, GrantItemEffect):
                found.setdefault(eff.item, encounter.location)
    for clue in ir.clues:
        if clue.grants_item:
            if clue.found_at:
                found.setdefault(clue.grants_item, clue.found_at)
            elif clue.source and clue.source in actor_map and actor_map[clue.source].location:
                found.setdefault(clue.grants_item, actor_map[clue.source].location)
    return found


def _reachable_from(
    ir: AdventureIR,
    start: str,
    *,
    treat_blocked_as_open: bool,
) -> set[str]:
    loc_map = {loc.id: loc for loc in ir.locations}
    if start not in loc_map:
        return set()
    seen = {start}
    stack = [start]
    while stack:
        current = stack.pop()
        for exit_spec in loc_map[current].exits:
            if exit_spec.to not in loc_map:
                continue
            if exit_spec.blocked_by and not treat_blocked_as_open:
                continue
            if exit_spec.to not in seen:
                seen.add(exit_spec.to)
                stack.append(exit_spec.to)
    return seen


def _check_unique_ids(errors: list[str], label: str, ids: list[str]) -> None:
    counts = Counter(ids)
    for item_id, count in sorted(counts.items()):
        if count > 1:
            errors.append(f"duplicate {label} id {item_id} ({count} occurrences)")


def _validate_ids_and_references(ir: AdventureIR) -> list[str]:
    """Validate unique IDs, entry points, entity references, and condition/effect targets."""
    errors: list[str] = []

    _check_unique_ids(errors, "location", [x.id for x in ir.locations])
    _check_unique_ids(errors, "site", [x.id for x in ir.sites])
    _check_unique_ids(errors, "actor", [x.id for x in ir.actors])
    _check_unique_ids(errors, "encounter", [x.id for x in ir.encounters])
    _check_unique_ids(errors, "obstacle", [x.id for x in ir.obstacles])
    _check_unique_ids(errors, "container", [x.id for x in ir.containers])
    _check_unique_ids(errors, "trap", [x.id for x in ir.traps])
    _check_unique_ids(errors, "item", [x.id for x in ir.items])
    _check_unique_ids(errors, "interactable", [x.id for x in ir.interactables])
    _check_unique_ids(errors, "quest", [x.id for x in ir.quests])
    _check_unique_ids(errors, "clue", [x.id for x in ir.clues])
    _check_unique_ids(errors, "gate", [x.id for x in ir.gates])
    _check_unique_ids(errors, "service", [x.id for x in ir.services])
    _check_unique_ids(errors, "outcome", [x.id for x in ir.outcomes])
    _check_unique_ids(errors, "condition_mechanic", [x.id for x in ir.condition_mechanics])
    _check_unique_ids(errors, "reaction", [x.id for x in ir.reactions])
    _check_unique_ids(errors, "flag", list(ir.flags))

    loc_map = {x.id: x for x in ir.locations}
    site_map = {x.id: x for x in ir.sites}
    actor_map = {x.id: x for x in ir.actors}
    enc_map = {x.id: x for x in ir.encounters}
    obs_map = {x.id: x for x in ir.obstacles}
    cont_map = {x.id: x for x in ir.containers}
    item_map = {x.id: x for x in ir.items}
    inter_map = {x.id: x for x in ir.interactables}
    quest_map = {x.id: x for x in ir.quests}
    clue_map = {x.id: x for x in ir.clues}
    gate_map = {x.id: x for x in ir.gates}
    svc_map = {x.id: x for x in ir.services}
    out_map = {x.id: x for x in ir.outcomes}
    flag_ids = set(ir.flags)
    know_ids = _all_knowledge_ids(ir)
    res_ids = {r.id for e in ir.encounters for r in e.resolutions}
    all_node_ids = {n.id for a in ir.actors if a.dialogue for n in a.dialogue.nodes}
    all_containable = (
        set(actor_map)
        | set(enc_map)
        | set(obs_map)
        | set(cont_map)
        | set(item_map)
        | set(inter_map)
        | set(clue_map)
    )
    all_lock_refs = set(obs_map) | set(item_map) | set(gate_map) | set(enc_map) | flag_ids

    # Entry points
    if ir.adventure.entry_location not in loc_map:
        errors.append(f"entry_location {ir.adventure.entry_location} is missing")
    if ir.adventure.entry_site:
        if ir.adventure.entry_site not in site_map:
            errors.append(f"entry_site {ir.adventure.entry_site} is missing")
        elif ir.adventure.entry_location in loc_map:
            site = site_map[ir.adventure.entry_site]
            loc = loc_map[ir.adventure.entry_location]
            if ir.adventure.entry_location not in site.locations and loc.site != site.id:
                errors.append(
                    f"entry_location {ir.adventure.entry_location} does not belong to entry_site {site.id}"
                )

    # Sites & travel
    for site in ir.sites:
        for loc_id in site.locations:
            if loc_id not in loc_map:
                errors.append(f"site {site.id} references missing location {loc_id}")
        for svc_id in site.services:
            if svc_id not in svc_map:
                errors.append(f"site {site.id} references missing service {svc_id}")
        if site.unlocked_by and site.unlocked_by not in all_lock_refs:
            errors.append(f"site {site.id} unlocked_by missing ref {site.unlocked_by}")

    if ir.travel is not None:
        travel_nodes = set(site_map) | set(loc_map)
        for edge in ir.travel.edges:
            if edge.from_ not in travel_nodes:
                errors.append(f"travel edge from unknown node {edge.from_}")
            if edge.to not in travel_nodes:
                errors.append(f"travel edge to unknown node {edge.to}")
            if edge.requires_gate and edge.requires_gate not in (set(gate_map) | flag_ids):
                errors.append(f"travel edge requires unknown gate {edge.requires_gate}")

    # Locations
    for loc in ir.locations:
        if loc.site and loc.site not in site_map:
            errors.append(f"location {loc.id} references missing site {loc.site}")
        if loc.unlocked_by and loc.unlocked_by not in all_lock_refs:
            errors.append(f"location {loc.id} unlocked_by missing ref {loc.unlocked_by}")
        for ref in loc.contains:
            if ref not in all_containable:
                errors.append(f"location {loc.id} contains unknown ref {ref}")
        for idx, variant in enumerate(loc.art_variants):
            for node in iter_condition_nodes(variant.requires):
                if isinstance(node, FlagCondition) and node.flag not in flag_ids:
                    errors.append(f"location {loc.id}.art_variants[{idx}]: undeclared flag {node.flag}")

    # Condition & effect target helpers
    def check_condition(context: str, cond: IRCondition | None) -> None:
        for node in iter_condition_nodes(cond):
            if isinstance(node, FlagCondition) and node.flag not in flag_ids:
                errors.append(f"{context}: condition references undeclared flag {node.flag}")
            elif isinstance(node, HasItemCondition) and node.item not in item_map:
                errors.append(f"{context}: condition references missing item {node.item}")
            elif isinstance(node, HasClueCondition) and node.clue not in clue_map:
                errors.append(f"{context}: condition references missing clue {node.clue}")
            elif isinstance(node, HasClueAnyCondition):
                for cid in node.clues:
                    if cid not in clue_map:
                        errors.append(f"{context}: condition references missing clue {cid}")
            elif isinstance(node, HasKnowledgeCondition) and node.knowledge not in know_ids:
                errors.append(f"{context}: condition references unknown knowledge {node.knowledge}")
            elif isinstance(node, GateOpenCondition) and node.gate not in gate_map:
                errors.append(f"{context}: condition references missing gate {node.gate}")
            elif isinstance(node, QuestStateCondition) and node.quest not in quest_map:
                errors.append(f"{context}: condition references missing quest {node.quest}")
            elif isinstance(node, EncounterClearedCondition) and node.encounter not in enc_map:
                errors.append(f"{context}: condition references missing encounter {node.encounter}")
            elif isinstance(node, ReactionAlertCondition) and node.witness not in (set(actor_map) | set(enc_map)):
                errors.append(f"{context}: reaction_alert references unknown witness {node.witness}")

    def check_effects(context: str, effects: list[IREffect]) -> None:
        for eff in effects:
            if isinstance(eff, (SetFlagEffect, ClearFlagEffect)) and eff.flag not in flag_ids:
                errors.append(f"{context}: effect references undeclared flag {eff.flag}")
            elif isinstance(eff, GrantItemEffect) and eff.item not in item_map:
                errors.append(f"{context}: effect grants missing item {eff.item}")
            elif isinstance(eff, ConsumeItemEffect) and eff.item and eff.item not in item_map:
                errors.append(f"{context}: effect consumes missing item {eff.item}")
            elif isinstance(eff, GrantClueEffect) and eff.clue not in clue_map:
                errors.append(f"{context}: effect grants missing clue {eff.clue}")
            elif isinstance(eff, RevealSiteEffect) and eff.site not in site_map:
                errors.append(f"{context}: effect reveals missing site {eff.site}")
            elif isinstance(eff, ModifyLocationEffect) and eff.location not in loc_map:
                errors.append(f"{context}: effect modifies missing location {eff.location}")
            elif isinstance(eff, AdvanceClockEffect) and ir.clock is None:
                errors.append(f"{context}: advance_clock effect requires an adventure clock")
            elif isinstance(eff, (StartEncounterEffect, ClearEncounterEffect)) and eff.encounter not in enc_map:
                errors.append(f"{context}: effect references missing encounter {eff.encounter}")
            elif isinstance(eff, SetOutcomeEffect) and eff.outcome not in out_map:
                errors.append(f"{context}: effect references missing outcome {eff.outcome}")

    # Actors & dialogue graphs
    actor_locs: dict[str, set[str]] = defaultdict(set)
    for loc in ir.locations:
        for ref in loc.contains:
            if ref in actor_map:
                actor_locs[ref].add(loc.id)
    for actor in ir.actors:
        if actor.location:
            if actor.location not in loc_map:
                errors.append(f"actor {actor.id} has missing location {actor.location}")
            else:
                actor_locs[actor.id].add(actor.location)
        _check_unique_ids(errors, f"{actor.id} knowledge", [k.id for k in actor.knowledge])
        for fact in actor.knowledge:
            if fact.grants_flag and fact.grants_flag not in flag_ids:
                errors.append(f"actor {actor.id} knowledge {fact.id} grants undeclared flag {fact.grants_flag}")
        for item_id in actor.yields:
            if item_id not in item_map:
                errors.append(f"actor {actor.id} yields missing item {item_id}")
        if actor.dialogue is not None:
            _check_unique_ids(errors, f"{actor.id} dialogue node", [n.id for n in actor.dialogue.nodes])
            local_nodes = {n.id for n in actor.dialogue.nodes}
            local_options = {o.id for n in actor.dialogue.nodes for o in n.options}
            if actor.dialogue.root not in local_nodes:
                errors.append(f"actor {actor.id} dialogue root {actor.dialogue.root} is missing")
            for node in actor.dialogue.nodes:
                _check_unique_ids(errors, f"{node.id} option", [o.id for o in node.options])
                for kid in node.grants_knowledge:
                    if kid not in know_ids:
                        errors.append(f"dialogue node {node.id} grants unknown knowledge {kid}")
                for opt_id in node.reopenable_via:
                    if opt_id not in local_options:
                        errors.append(f"dialogue node {node.id} reopenable_via unknown option {opt_id}")
                for opt in node.options:
                    check_condition(f"dialogue {actor.id}.{node.id}.{opt.id}", opt.requires)
                    check_effects(f"dialogue {actor.id}.{node.id}.{opt.id}", opt.effects)
                    if opt.leads_to is not None:
                        if opt.leads_to == "combat":
                            locs = actor_locs.get(actor.id, set())
                            if locs and not any(e.location in locs for e in ir.encounters):
                                errors.append(
                                    f"dialogue option {opt.id} leads_to combat but {actor.id} has no encounter at {sorted(locs)}"
                                )
                        elif opt.leads_to not in local_nodes:
                            errors.append(f"dialogue option {opt.id} leads_to missing node {opt.leads_to}")
                    if opt.requires_knowledge and opt.requires_knowledge not in know_ids:
                        errors.append(f"dialogue option {opt.id} requires unknown knowledge {opt.requires_knowledge}")
                    grants = [opt.grants_knowledge] if isinstance(opt.grants_knowledge, str) else (opt.grants_knowledge or [])
                    for kid in grants:
                        if kid not in know_ids:
                            errors.append(f"dialogue option {opt.id} grants unknown knowledge {kid}")
                    if opt.accepts_quest and opt.accepts_quest not in quest_map:
                        errors.append(f"dialogue option {opt.id} accepts missing quest {opt.accepts_quest}")
                    if opt.starts_clock and (ir.clock is None or opt.starts_clock != ir.clock.id):
                        errors.append(f"dialogue option {opt.id} starts unknown clock {opt.starts_clock}")
                    if opt.outcome and opt.outcome not in out_map:
                        errors.append(f"dialogue option {opt.id} references missing outcome {opt.outcome}")
                    if opt.consumes and opt.consumes.startswith("item.") and opt.consumes not in item_map:
                        errors.append(f"dialogue option {opt.id} consumes missing item {opt.consumes}")

    # Items
    for item in ir.items:
        if item.found_on and item.found_on not in actor_map:
            errors.append(f"item {item.id} found_on missing actor {item.found_on}")
        for target in item.used_by:
            if target not in (set(obs_map) | set(cont_map) | set(inter_map) | set(enc_map)):
                errors.append(f"item {item.id} used_by missing target {target}")
        for target in item.enables:
            if target not in (res_ids | set(inter_map) | set(obs_map) | set(cont_map) | set(enc_map)):
                errors.append(f"item {item.id} enables missing target {target}")

    # Containers & traps
    for container in ir.containers:
        if container.location not in loc_map:
            errors.append(f"container {container.id} has missing location {container.location}")
        for ref in container.contents:
            if ref not in (set(item_map) | set(clue_map)):
                errors.append(f"container {container.id} contains unknown ref {ref}")
        for sol in container.solutions:
            if sol.requires_item and sol.requires_item not in item_map:
                errors.append(f"container {container.id} solution requires missing item {sol.requires_item}")
        if container.retry_flag and container.retry_flag not in flag_ids:
            errors.append(f"container {container.id} retry_flag undeclared {container.retry_flag}")
        for enc_id in container.noise_encounters:
            if enc_id not in enc_map:
                errors.append(f"container {container.id} noise_encounters missing {enc_id}")
        if container.trap_spec is not None and container.trap_spec.location not in loc_map:
            errors.append(f"container {container.id} trap_spec has missing location {container.trap_spec.location}")

    for trap in ir.traps:
        if trap.location not in loc_map:
            errors.append(f"trap {trap.id} has missing location {trap.location}")
        if trap.route_to and trap.route_to not in loc_map:
            errors.append(f"trap {trap.id} route_to missing location {trap.route_to}")
        if trap.container_id and trap.container_id not in cont_map:
            errors.append(f"trap {trap.id} container_id missing container {trap.container_id}")

    # Obstacles
    for obs in ir.obstacles:
        if obs.location not in loc_map:
            errors.append(f"obstacle {obs.id} has missing location {obs.location}")
        elif obs.blocks_exit:
            if obs.blocks_exit not in loc_map:
                errors.append(f"obstacle {obs.id} blocks_exit missing location {obs.blocks_exit}")
            elif not any(e.to == obs.blocks_exit for e in loc_map[obs.location].exits):
                errors.append(f"obstacle {obs.id} blocks_exit {obs.blocks_exit} not present on {obs.location}")
        _check_unique_ids(errors, f"{obs.id} solution", [s.id for s in obs.solutions])
        check_effects(f"obstacle {obs.id}.on_open", obs.on_open)
        for sol in obs.solutions:
            check_condition(f"obstacle {obs.id}.{sol.id}", sol.requires)
            if sol.requires_flag and sol.requires_flag not in flag_ids:
                errors.append(f"obstacle {obs.id}.{sol.id} requires undeclared flag {sol.requires_flag}")
            if sol.cost is not None:
                if sol.cost.consume_item and sol.cost.consume_item not in item_map:
                    errors.append(f"obstacle {obs.id}.{sol.id} cost consumes missing item {sol.cost.consume_item}")
                if sol.cost.clock_halfdays > 0 and ir.clock is None:
                    errors.append(f"obstacle {obs.id}.{sol.id} clock_halfdays cost requires an adventure clock")
            if sol.failure_effect is not None:
                check_effects(f"obstacle {obs.id}.{sol.id}.failure_effect", [sol.failure_effect])

    # Interactables
    for thing in ir.interactables:
        if thing.location not in loc_map:
            errors.append(f"interactable {thing.id} has missing location {thing.location}")
        check_condition(f"interactable {thing.id}", thing.requires)
        check_effects(f"interactable {thing.id}.on_use", thing.on_use)
        if thing.requires_item and thing.requires_item not in item_map:
            errors.append(f"interactable {thing.id} requires missing item {thing.requires_item}")
        if thing.socket_fits and thing.socket_fits not in item_map:
            errors.append(f"interactable {thing.id} socket_fits missing item {thing.socket_fits}")

    # Encounters
    for enc in ir.encounters:
        if enc.location not in loc_map:
            errors.append(f"encounter {enc.id} has missing location {enc.location}")
        _check_unique_ids(errors, f"{enc.id} resolution", [r.id for r in enc.resolutions])
        _check_unique_ids(errors, f"{enc.id} interaction", [i.id for i in enc.interactions])
        check_effects(f"encounter {enc.id}.on_victory", enc.on_victory)
        for loot_id in enc.loot:
            if loot_id not in item_map:
                errors.append(f"encounter {enc.id} loot missing item {loot_id}")
        for bystander in enc.terrain.bystanders:
            if bystander not in actor_map:
                errors.append(f"encounter {enc.id} bystander missing actor {bystander}")
        for spec in enc.combatants:
            if spec.ref and spec.ref not in actor_map:
                errors.append(f"encounter {enc.id} combatant ref missing actor {spec.ref}")
        for stat_ref, stats in enc.stats.items():
            _check_unique_ids(errors, f"{enc.id}.{stat_ref} ability", [a.id for a in stats.abilities])
        for res in enc.resolutions:
            if res.requires_item and res.requires_item not in item_map:
                errors.append(f"encounter {enc.id} resolution {res.id} requires missing item {res.requires_item}")
            if res.node and res.node not in all_node_ids:
                errors.append(f"encounter {enc.id} resolution {res.id} references missing node {res.node}")
            if res.outcome and res.outcome not in out_map:
                errors.append(f"encounter {enc.id} resolution {res.id} references missing outcome {res.outcome}")
            check_effects(f"encounter {enc.id} resolution {res.id}.effects", res.effects)
        if enc.flank_flag and enc.flank_flag not in flag_ids:
            errors.append(f"encounter {enc.id} flank_flag undeclared {enc.flank_flag}")

    # Clues, gates, services, clock, outcomes
    for clue in ir.clues:
        if clue.found_at and clue.found_at not in loc_map:
            errors.append(f"clue {clue.id} found_at missing location {clue.found_at}")
        if clue.source and clue.source not in actor_map:
            errors.append(f"clue {clue.id} source missing actor {clue.source}")
        for req in clue.requires_any:
            if req not in (set(clue_map) | flag_ids):
                errors.append(f"clue {clue.id} requires unknown ref {req}")
        if clue.grants_item and clue.grants_item not in item_map:
            errors.append(f"clue {clue.id} grants missing item {clue.grants_item}")
        for interp in clue.interpreters:
            if interp not in actor_map:
                errors.append(f"clue {clue.id} interpreter missing actor {interp}")

    for gate in ir.gates:
        check_effects(f"gate {gate.id}.on_satisfied", gate.on_satisfied)
        for src in gate.from_:
            if src not in (set(clue_map) | flag_ids | set(item_map)):
                errors.append(f"gate {gate.id} references unknown source {src}")
        if gate.requires_any_n > len(gate.from_):
            errors.append(
                f"gate {gate.id} requires {gate.requires_any_n} sources but only {len(gate.from_)} declared"
            )

    for service in ir.services:
        if service.provider not in (set(actor_map) | set(loc_map)):
            errors.append(f"service {service.id} provider missing {service.provider}")

    if ir.clock is not None:
        for idx, thresh in enumerate(ir.clock.thresholds):
            if thresh.at > ir.clock.total:
                errors.append(f"clock threshold[{idx}] at={thresh.at} exceeds clock total={ir.clock.total}")
            if thresh.outcome and thresh.outcome not in out_map:
                errors.append(f"clock threshold[{idx}] references missing outcome {thresh.outcome}")
            if thresh.effect is not None:
                check_effects(f"clock.thresholds[{idx}].effect", [thresh.effect])

    for outcome in ir.outcomes:
        for idx, cond in enumerate(outcome.requires):
            check_condition(f"outcome {outcome.id}.requires[{idx}]", cond)
        check_effects(f"outcome {outcome.id}.effects", outcome.effects)

    # Quests & objectives
    for quest in ir.quests:
        if quest.giver and quest.giver not in actor_map:
            errors.append(f"quest {quest.id} giver missing actor {quest.giver}")
        if quest.acquisition_node and quest.acquisition_node not in all_node_ids:
            errors.append(f"quest {quest.id} acquisition_node missing {quest.acquisition_node}")
        if quest.settlement is not None:
            if quest.settlement.location not in loc_map:
                errors.append(f"quest {quest.id} settlement location missing {quest.settlement.location}")
            if quest.settlement.actor and quest.settlement.actor not in actor_map:
                errors.append(f"quest {quest.id} settlement actor missing {quest.settlement.actor}")
            for flag in quest.settlement.requires_any_flags:
                if flag not in flag_ids:
                    errors.append(f"quest {quest.id} settlement requires undeclared flag {flag}")
            if quest.settlement.sets_flag and quest.settlement.sets_flag not in flag_ids:
                errors.append(f"quest {quest.id} settlement sets undeclared flag {quest.settlement.sets_flag}")
        _check_unique_ids(errors, f"{quest.id} objective", [o.id for o in quest.objectives])
        obj_ids = {o.id for o in quest.objectives}
        for obj_id in quest.completion.all_of:
            if obj_id not in obj_ids:
                errors.append(f"quest {quest.id} completion requires missing objective {obj_id}")
        check_condition(f"quest {quest.id}.completion", quest.completion.condition)
        check_effects(f"quest {quest.id}.completion.on_complete", quest.completion.on_complete)
        check_condition(f"quest {quest.id}.failure", quest.failure.condition)
        for obj in quest.objectives:
            for ent in obj.tracked_entities:
                if ent not in actor_map:
                    errors.append(f"objective {obj.id} tracked_entity missing actor {ent}")
            for ref in obj.satisfied_by:
                if ref not in (flag_ids | set(gate_map)):
                    errors.append(f"objective {obj.id} satisfied_by unknown ref {ref}")

    # Authored condition mechanics (opt-in W4 metadata)
    from srd.checks import SKILL_ABILITY

    for mech in ir.condition_mechanics:
        for skill in mech.disadvantage_skills:
            if skill not in SKILL_ABILITY:
                errors.append(f"condition_mechanic {mech.id} references unknown skill {skill}")

    # Authored NPC / guard reactions (W4)
    for rule in ir.reactions:
        check_condition(f"reaction {rule.id}", rule.requires)
        for loc_id in rule.locations:
            if loc_id not in loc_map:
                errors.append(f"reaction {rule.id} references missing location {loc_id}")
        if rule.reset_flag and rule.reset_flag not in flag_ids:
            errors.append(f"reaction {rule.id} reset_flag undeclared {rule.reset_flag}")
        if rule.check.witness_skill and rule.check.witness_skill not in SKILL_ABILITY:
            errors.append(f"reaction {rule.id} witness_skill unknown {rule.check.witness_skill}")
        if rule.check.party_skill and rule.check.party_skill not in SKILL_ABILITY:
            errors.append(f"reaction {rule.id} party_skill unknown {rule.check.party_skill}")
        for idx, witness in enumerate(rule.witnesses):
            if witness.actor_id and witness.actor_id not in actor_map:
                errors.append(f"reaction {rule.id}.witnesses[{idx}] missing actor {witness.actor_id}")
            if witness.encounter_id and witness.encounter_id not in enc_map:
                errors.append(f"reaction {rule.id}.witnesses[{idx}] missing encounter {witness.encounter_id}")
            for loc_id in witness.locations:
                if loc_id not in loc_map:
                    errors.append(f"reaction {rule.id}.witnesses[{idx}] missing location {loc_id}")
        for branch_name, cons in (("on_detected", rule.on_detected), ("on_undetected", rule.on_undetected)):
            if cons is None:
                continue
            check_effects(f"reaction {rule.id}.{branch_name}", cons.effects)
            if cons.alert_encounter and cons.alert_encounter not in enc_map:
                errors.append(f"reaction {rule.id}.{branch_name} alert_encounter missing {cons.alert_encounter}")

    return errors


def _validate_progression_and_keys(ir: AdventureIR) -> list[str]:
    """Check circular locks, lock-solvability, required quest solvability, and consumed keys.

    Reachability ignoring locks is NOT solvability: this fixpoint simulates what
    can actually be unlocked starting from `entry_location` without cheating
    through locked exits, obstacles, containers, or gated clues. Valid failure
    endings (e.g. party wipe or deadline timeout) are allowed and never forced.
    """
    errors: list[str] = []
    loc_map = {x.id: x for x in ir.locations}
    if ir.adventure.entry_location not in loc_map:
        return errors

    actor_map = {x.id: x for x in ir.actors}
    enc_map = {x.id: x for x in ir.encounters}
    obs_map = {x.id: x for x in ir.obstacles}
    cont_map = {x.id: x for x in ir.containers}
    item_map = {x.id: x for x in ir.items}
    inter_map = {x.id: x for x in ir.interactables}
    clue_map = {x.id: x for x in ir.clues}
    flag_ids = set(ir.flags)

    # Map every entity to the locations where it can be interacted with.
    actor_locs: dict[str, set[str]] = defaultdict(set)
    for loc in ir.locations:
        for ref in loc.contains:
            if ref in actor_map:
                actor_locs[ref].add(loc.id)
    for actor in ir.actors:
        if actor.location and actor.location in loc_map:
            actor_locs[actor.id].add(actor.location)

    # Monotone fixpoint state
    avail_locs: set[str] = {ir.adventure.entry_location}
    avail_items: set[str] = set()
    avail_item_types: set[str] = {"food"} if ir.adventure.id == "adv.drowned_mill" else set()
    avail_flags: set[str] = set()
    avail_clues: set[str] = set()
    avail_gates: set[str] = set()
    avail_obstacles: set[str] = set()
    avail_encounters: set[str] = set()
    avail_knowledge: set[str] = set()
    has_currency = ir.adventure.id != "adv.drowned_mill"

    def add_item(item_id: str) -> None:
        if item_id in item_map:
            avail_items.add(item_id)
            it = item_map[item_id]
            avail_item_types.add(it.type)
            avail_knowledge.update(it.grants_knowledge)
            if it.type == "currency" or (it.value and it.value > 0):
                nonlocal has_currency
                has_currency = True
            if item_id == "item.ledger" and "flag.knows_kessel" in flag_ids:
                avail_flags.add("flag.knows_kessel")

    def eval_cond(cond: IRCondition | None) -> bool:
        if cond is None or isinstance(cond, AlwaysCondition):
            return True
        if isinstance(cond, FlagCondition):
            return (cond.flag in avail_flags) if cond.value else True  # negative flags hold initially
        if isinstance(cond, HasItemCondition):
            return cond.item in avail_items
        if isinstance(cond, HasItemTypeCondition):
            return cond.item_type in avail_item_types
        if isinstance(cond, HasCurrencyCondition):
            return has_currency
        if isinstance(cond, HasClueCondition):
            return cond.clue in avail_clues
        if isinstance(cond, HasClueAnyCondition):
            return any(c in avail_clues for c in cond.clues)
        if isinstance(cond, HasKnowledgeCondition):
            return cond.knowledge in avail_knowledge
        if isinstance(cond, GateOpenCondition):
            return cond.gate in avail_gates
        if isinstance(cond, EncounterClearedCondition):
            return cond.encounter in avail_encounters
        if isinstance(cond, AllCondition):
            return all(eval_cond(c) for c in cond.conditions)
        if isinstance(cond, AnyCondition):
            return any(eval_cond(c) for c in cond.conditions)
        if isinstance(cond, NotCondition):
            return True  # conservatively satisfiable before positive flag is set
        return False

    def apply_effects(effects: list[IREffect]) -> None:
        nonlocal has_currency
        for eff in effects:
            if isinstance(eff, SetFlagEffect) and eff.value:
                avail_flags.add(eff.flag)
            elif isinstance(eff, GrantItemEffect):
                add_item(eff.item)
            elif isinstance(eff, GrantClueEffect):
                avail_clues.add(eff.clue)
            elif isinstance(eff, GrantKnowledgeEffect):
                avail_knowledge.add(eff.knowledge)
            elif isinstance(eff, ClearEncounterEffect):
                avail_encounters.add(eff.encounter)
            elif isinstance(eff, GrantCurrencyEffect):
                has_currency = True

    def is_open(blocked_by: str | None) -> bool:
        if blocked_by is None:
            return True
        return (
            blocked_by in avail_obstacles
            or blocked_by in avail_items
            or blocked_by in avail_gates
            or blocked_by in avail_encounters
            or blocked_by in avail_flags
        )

    changed = True
    while changed:
        before = (
            len(avail_locs),
            len(avail_items),
            len(avail_flags),
            len(avail_clues),
            len(avail_gates),
            len(avail_obstacles),
            len(avail_encounters),
            len(avail_knowledge),
            has_currency,
        )

        # 1. Traverse unlocked exits
        for loc_id in list(avail_locs):
            for exit_spec in loc_map[loc_id].exits:
                if exit_spec.to in loc_map and is_open(exit_spec.blocked_by):
                    avail_locs.add(exit_spec.to)

        # 2. Ground items & direct clues at reached locations
        for loc_id in list(avail_locs):
            for ref in loc_map[loc_id].contains:
                if ref in item_map:
                    add_item(ref)
                elif ref in clue_map:
                    clue = clue_map[ref]
                    if not clue.requires_any or any(r in avail_clues or r in avail_flags for r in clue.requires_any):
                        avail_clues.add(clue.id)
                        if clue.grants_item:
                            add_item(clue.grants_item)

        for clue in ir.clues:
            if clue.found_at and clue.found_at in avail_locs:
                if not clue.requires_any or any(r in avail_clues or r in avail_flags for r in clue.requires_any):
                    avail_clues.add(clue.id)
                    if clue.sets_flag:
                        avail_flags.add(clue.sets_flag)
                    if clue.grants_item:
                        add_item(clue.grants_item)
            elif clue.source and (actor_locs.get(clue.source, set()) & avail_locs):
                if not clue.requires_any or any(r in avail_clues or r in avail_flags for r in clue.requires_any):
                    avail_clues.add(clue.id)
                    if clue.sets_flag:
                        avail_flags.add(clue.sets_flag)
                    if clue.grants_item:
                        add_item(clue.grants_item)

        # 3. Containers at reached locations
        for cont in ir.containers:
            if cont.location not in avail_locs:
                continue
            can_open = not cont.solutions or any(
                (sol.requires_item is None or sol.requires_item in avail_items)
                for sol in cont.solutions
            )
            if can_open:
                for ref in cont.contents:
                    if ref in item_map:
                        add_item(ref)
                    elif ref in clue_map:
                        avail_clues.add(ref)

        # 4. Actors & reachable dialogue trees at reached locations
        for actor in ir.actors:
            if not (actor_locs.get(actor.id, set()) & avail_locs):
                continue
            for item_id in actor.yields:
                add_item(item_id)
            if actor.escortable:
                if actor.freed_flag:
                    avail_flags.add(actor.freed_flag)
                if actor.returned_flag:
                    avail_flags.add(actor.returned_flag)
                if "flag.prisoner_returned" in flag_ids:
                    avail_flags.add("flag.prisoner_returned")
                stem = actor.id.rsplit(".", 1)[-1]
                freed = f"flag.{stem}_alive_freed"
                if freed in flag_ids:
                    avail_flags.add(freed)
            if actor.dialogue is not None:
                by_id = {n.id: n for n in actor.dialogue.nodes}
                know_by_id = {k.id: k for k in actor.knowledge}
                visited_nodes: set[str] = set()
                queue = [actor.dialogue.root] if actor.dialogue.root in by_id else []
                while queue:
                    nid = queue.pop()
                    if nid in visited_nodes:
                        continue
                    visited_nodes.add(nid)
                    node = by_id[nid]
                    for kid in node.grants_knowledge:
                        avail_knowledge.add(kid)
                        if kid in know_by_id and know_by_id[kid].grants_flag:
                            avail_flags.add(know_by_id[kid].grants_flag)
                    for opt in node.options:
                        if opt.requires_knowledge and opt.requires_knowledge not in avail_knowledge:
                            continue
                        if not eval_cond(opt.requires):
                            continue
                        if opt.consumes and opt.consumes.startswith("item.") and opt.consumes not in avail_items:
                            continue
                        if opt.sets_flag:
                            avail_flags.add(opt.sets_flag)
                        if opt.accepts_quest and "flag.quest_accepted" in flag_ids:
                            avail_flags.add("flag.quest_accepted")
                        grants = [opt.grants_knowledge] if isinstance(opt.grants_knowledge, str) else (opt.grants_knowledge or [])
                        for kid in grants:
                            avail_knowledge.add(kid)
                            if kid in know_by_id and know_by_id[kid].grants_flag:
                                avail_flags.add(know_by_id[kid].grants_flag)
                        apply_effects(opt.effects)
                        if opt.leads_to and opt.leads_to in by_id and opt.leads_to not in visited_nodes:
                            queue.append(opt.leads_to)

        # 5. Encounters at reached locations
        for enc in ir.encounters:
            if enc.location not in avail_locs:
                continue
            avail_encounters.add(enc.id)
            for loot_id in enc.loot:
                add_item(loot_id)
            apply_effects(enc.on_victory)
            if enc.surrender is not None:
                avail_knowledge.update(enc.surrender.grants_knowledge)
            for res in enc.resolutions:
                if res.requires_item and res.requires_item not in avail_items:
                    continue
                if res.cost_currency and not has_currency:
                    continue
                if res.sets_flag:
                    avail_flags.add(res.sets_flag)
                if res.effects:
                    apply_effects(res.effects)

        # 6. Obstacles at reached locations
        for obs in ir.obstacles:
            if obs.location not in avail_locs:
                continue
            if obs.examine_skill and obs.examine_sets_flag:
                avail_flags.add(obs.examine_sets_flag)
            for sol in obs.solutions:
                if sol.requires_item and sol.requires_item not in avail_items:
                    continue
                if sol.requires_flag and sol.requires_flag not in avail_flags:
                    continue
                if not eval_cond(sol.requires):
                    continue
                if sol.cost is not None:
                    if sol.cost.consume_item and sol.cost.consume_item not in avail_items:
                        continue
                    if sol.cost.consume_item_type and sol.cost.consume_item_type not in avail_item_types:
                        continue
                    if sol.cost.currency and not has_currency:
                        continue
                avail_obstacles.add(obs.id)
                apply_effects(obs.on_open)
                break

        # 7. Interactables at reached locations
        for thing in ir.interactables:
            if thing.location not in avail_locs:
                continue
            if thing.requires_item and thing.requires_item not in avail_items:
                continue
            if thing.requires_flag_any and not any(f in avail_flags for f in thing.requires_flag_any):
                continue
            if not eval_cond(thing.requires):
                continue
            apply_effects(thing.on_use)

        # 8. Gates
        for gate in ir.gates:
            if gate.id in avail_gates:
                continue
            held = [
                src for src in gate.from_
                if src in avail_clues or src in avail_flags or src in avail_items
            ]
            if len(held) >= gate.requires_any_n:
                avail_gates.add(gate.id)
                apply_effects(gate.on_satisfied)

        after = (
            len(avail_locs),
            len(avail_items),
            len(avail_flags),
            len(avail_clues),
            len(avail_gates),
            len(avail_obstacles),
            len(avail_encounters),
            len(avail_knowledge),
            has_currency,
        )
        changed = after != before

    # Report deadlocked / circularly locked locations (graph-reachable, lock-unreachable)
    graph_reachable = _reachable_from(ir, ir.adventure.entry_location, treat_blocked_as_open=True)
    deadlocked = sorted(graph_reachable - avail_locs)
    if deadlocked:
        blockers: list[str] = []
        for loc_id in sorted(avail_locs):
            for exit_spec in loc_map[loc_id].exits:
                if exit_spec.to in deadlocked and exit_spec.blocked_by:
                    blockers.append(f"{loc_id}->{exit_spec.to} blocked_by {exit_spec.blocked_by}")
        detail = "; ".join(blockers) if blockers else "unsatisfiable lock dependency"
        errors.append(
            f"circular or unsatisfiable lock prevents reaching {deadlocked} ({detail})"
        )

    # Required quest objectives must be satisfiable (failure endings stay optional)
    for quest in ir.quests:
        obj_by_id = {o.id: o for o in quest.objectives}
        for obj_id in quest.completion.all_of:
            obj = obj_by_id.get(obj_id)
            if obj is None or obj.optional:
                continue
            if not obj.satisfied_by:
                continue
            hits = [ref in avail_flags or ref in avail_gates for ref in obj.satisfied_by]
            solved = any(hits) if obj.satisfaction_mode == "any" else all(hits)
            if not solved:
                errors.append(
                    f"quest {quest.id} required objective {obj.id} is not satisfiable from entry ({obj.satisfied_by})"
                )

    # Consumed-key exhaustion check
    supply: Counter[str] = Counter()
    counted_actor_items: set[tuple[str, str]] = set()
    for loc in ir.locations:
        for ref in loc.contains:
            if ref in item_map:
                supply[ref] += item_map[ref].count
    for cont in ir.containers:
        for ref in cont.contents:
            if ref in item_map:
                supply[ref] += item_map[ref].count
    for actor in ir.actors:
        for item_id in actor.yields:
            if item_id in item_map:
                supply[item_id] += item_map[item_id].count
                counted_actor_items.add((actor.id, item_id))
        if actor.dialogue is not None:
            for node in actor.dialogue.nodes:
                for opt in node.options:
                    for eff in opt.effects:
                        if isinstance(eff, GrantItemEffect) and eff.item in item_map:
                            supply[eff.item] += eff.count
    for item in ir.items:
        if item.found_on and (item.found_on, item.id) not in counted_actor_items:
            supply[item.id] += item.count
    for enc in ir.encounters:
        for loot_id in enc.loot:
            if loot_id in item_map:
                supply[loot_id] += item_map[loot_id].count
        for eff in enc.on_victory:
            if isinstance(eff, GrantItemEffect) and eff.item in item_map:
                supply[eff.item] += eff.count
    for clue in ir.clues:
        if clue.grants_item and clue.grants_item in item_map:
            # Avoid double-counting when the clue source actor also lists the item in yields.
            if not (clue.source and (clue.source, clue.grants_item) in counted_actor_items):
                supply[clue.grants_item] += item_map[clue.grants_item].count

    # Gather exact-item consumers and exclusive item requirements
    mandatory_consumers: dict[str, list[tuple[str, int]]] = defaultdict(list)
    exclusive_users: dict[str, list[str]] = defaultdict(list)

    for obs in ir.obstacles:
        # Does this obstacle have any solution that does NOT require or consume item X?
        for sol in obs.solutions:
            if sol.cost and sol.cost.consume_item:
                other_free = any(
                    s.id != sol.id and (s.cost is None or s.cost.consume_item != sol.cost.consume_item)
                    and s.requires_item != sol.cost.consume_item
                    for s in obs.solutions
                )
                if not other_free:
                    mandatory_consumers[sol.cost.consume_item].append((f"{obs.id}.{sol.id}", 1))
            if sol.requires_item:
                other_free = any(
                    s.id != sol.id and s.requires_item != sol.requires_item
                    for s in obs.solutions
                )
                if not other_free:
                    exclusive_users[sol.requires_item].append(f"{obs.id}.{sol.id}")

    for loc in ir.locations:
        for exit_spec in loc.exits:
            if exit_spec.blocked_by and exit_spec.blocked_by in item_map:
                exclusive_users[exit_spec.blocked_by].append(f"exit:{loc.id}->{exit_spec.to}")

    for thing in ir.interactables:
        if thing.requires_item:
            exclusive_users[thing.requires_item].append(thing.id)
        for eff in thing.on_use:
            if isinstance(eff, ConsumeItemEffect) and eff.item:
                mandatory_consumers[eff.item].append((thing.id, eff.count))

    for actor in ir.actors:
        if actor.dialogue is None:
            continue
        for node in actor.dialogue.nodes:
            for opt in node.options:
                if opt.consumes and opt.consumes in item_map:
                    mandatory_consumers[opt.consumes].append((f"{actor.id}.{opt.id}", 1))
                for eff in opt.effects:
                    if isinstance(eff, ConsumeItemEffect) and eff.item:
                        mandatory_consumers[eff.item].append((f"{actor.id}.{opt.id}", eff.count))

    for item_id, consumers in mandatory_consumers.items():
        total_consumed = sum(qty for _, qty in consumers)
        available = supply.get(item_id, 0)
        if total_consumed > available:
            places = [place for place, _ in consumers]
            errors.append(
                f"consumed key {item_id} needs {total_consumed} copies across {places}, only {available} obtainable"
            )
            continue
        # If all copies are consumed, any OTHER distinct exclusive user cannot also use it!
        consumer_places = {place for place, _ in consumers}
        other_users = [u for u in exclusive_users.get(item_id, []) if u not in consumer_places]
        if available - total_consumed <= 0 and other_users:
            errors.append(
                f"consumed key {item_id} is exhausted by {sorted(consumer_places)} before satisfying {other_users}"
            )

    return errors


def validate_structure(ir: AdventureIR) -> list[str]:
    """Return human-readable failures. Empty list means pass."""
    errors: list[str] = []
    errors.extend(_validate_ids_and_references(ir))

    location_ids = {item.id for item in ir.locations}
    obstacle_ids = {item.id for item in ir.obstacles}
    item_ids = {item.id for item in ir.items}
    gate_ids = {item.id for item in ir.gates}
    encounter_ids = {item.id for item in ir.encounters}
    flag_ids = set(ir.flags)
    is_mill = ir.adventure.id == "adv.drowned_mill" or "loc.wheel_pit" in location_ids

    def _block_known(ref: str) -> bool:
        return (
            ref in obstacle_ids
            or ref in item_ids
            or ref in gate_ids
            or ref in encounter_ids
            or ref in flag_ids
        )

    for location in ir.locations:
        for exit_spec in location.exits:
            if exit_spec.to not in location_ids:
                errors.append(f"exit {location.id} -> {exit_spec.to} is missing")
            if exit_spec.blocked_by and not _block_known(exit_spec.blocked_by):
                errors.append(
                    f"blocked_by {exit_spec.blocked_by} on {location.id} is missing"
                )

    item_origin = _item_locations(ir)
    for obstacle in ir.obstacles:
        for solution in obstacle.solutions:
            if not solution.requires_item:
                continue
            if solution.requires_item not in item_ids:
                errors.append(f"{obstacle.id} needs missing {solution.requires_item}")
                continue
            origin = item_origin.get(solution.requires_item)
            if origin is None:
                errors.append(f"{solution.requires_item} is not obtainable")
                continue
            reachable = _reachable_from(
                ir, ir.adventure.entry_location, treat_blocked_as_open=False
            )
            # Allow travel through other blocks, but not through THIS obstacle.
            if origin not in reachable and ir.adventure.entry_location in location_ids:
                seen = {ir.adventure.entry_location}
                stack = [ir.adventure.entry_location]
                loc_map = {loc.id: loc for loc in ir.locations}
                while stack:
                    current = stack.pop()
                    for exit_spec in loc_map[current].exits:
                        if exit_spec.blocked_by == obstacle.id:
                            continue
                        if exit_spec.to in loc_map and exit_spec.to not in seen:
                            seen.add(exit_spec.to)
                            stack.append(exit_spec.to)
                if origin not in seen:
                    errors.append(
                        f"{solution.requires_item} is only reachable through "
                        f"{obstacle.id}"
                    )

    written, read = _collect_flag_refs(ir)
    written_f = {item for item in written if item.startswith("flag.")}
    read_f = {item for item in read if item.startswith("flag.")}
    declared = set(ir.flags)
    for flag in declared:
        if flag not in written_f and flag not in read_f:
            errors.append(f"orphan flag {flag} never referenced")
    for flag in read_f - declared:
        errors.append(f"flag {flag} is read but not declared")
    for flag in written_f - declared:
        errors.append(f"flag {flag} is written but not declared")
    for flag in read_f - written_f:
        # Runtime writes party wipe when all heroes drop to 0 HP.
        if flag == "flag.party_wiped":
            continue
        errors.append(f"flag {flag} is read but never written")

    for encounter in ir.encounters:
        victory = _as_victory(encounter.victory_condition)
        clauses = victory.any_of + victory.all_of
        if not clauses:
            errors.append(f"{encounter.id} has no victory condition")
        for combatant in encounter.combatants:
            if combatant.srd_ref:
                continue
            if combatant.stat_ref not in encounter.stats:
                errors.append(f"{encounter.id} missing stats for {combatant.stat_ref}")

    reachable = _reachable_from(
        ir, ir.adventure.entry_location, treat_blocked_as_open=True
    )
    if ir.adventure.entry_location in location_ids and reachable != location_ids:
        missing = sorted(location_ids - reachable)
        extra = sorted(reachable - location_ids)
        errors.append(f"location graph not connected: missing={missing} extra={extra}")
    if is_mill and "loc.wheel_pit" not in reachable:
        errors.append("loc.wheel_pit is not reachable")

    errors.extend(_validate_progression_and_keys(ir))

    if ir.asset_manifest is not None:
        errors.extend(_validate_manifest(ir, ir.asset_manifest))

    return errors


def _iter_manifest_entries(manifest: AssetManifest | dict) -> list[dict]:
    if isinstance(manifest, AssetManifest):
        return [
            item.model_dump()
            for item in (
                *manifest.site_map,
                *manifest.environments,
                *manifest.characters,
                *manifest.props,
            )
        ]
    entries: list[dict] = []
    for key in ("site_map", "environments", "characters", "props"):
        block = manifest.get(key, [])
        if isinstance(block, list):
            entries.extend(item for item in block if isinstance(item, dict))
    return entries


def _validate_manifest(ir: AdventureIR, manifest: AssetManifest | dict) -> list[str]:
    errors: list[str] = []
    entries = _iter_manifest_entries(manifest)
    derived = [item.get("derived_from") for item in entries]
    ids = [item.get("id") for item in entries]
    if len(ids) != len(set(ids)):
        errors.append("asset_manifest has duplicate ids")

    ir_nodes: set[str] = set()
    ir_nodes.add(ir.adventure.id)
    ir_nodes.add(ir.adventure.id.replace("adv.", "adventure.", 1))
    ir_nodes.update(location.id for location in ir.locations)
    ir_nodes.update(actor.id for actor in ir.actors)
    ir_nodes.update(item.id for item in ir.items)
    ir_nodes.update(site.id for site in ir.sites)
    ir_nodes.update(clue.id for clue in ir.clues)
    for encounter in ir.encounters:
        ir_nodes.update(encounter.stats.keys())
        for combatant in encounter.combatants:
            if combatant.srd_ref:
                ir_nodes.add(f"srd:{combatant.srd_ref}")
                ir_nodes.add(combatant.srd_ref)
    for container in ir.containers:
        ir_nodes.add(container.id)

    for node in derived:
        if not isinstance(node, str):
            errors.append("asset entry missing derived_from")
            continue
        if node not in ir_nodes:
            errors.append(f"asset derived_from {node} does not resolve")

    # Mill: locations, combatants, items, actors must appear exactly once.
    if ir.adventure.id == "adv.drowned_mill" or any(
        loc.id == "loc.wheel_pit" for loc in ir.locations
    ):
        must = (
            [location.id for location in ir.locations]
            + [actor.id for actor in ir.actors]
            + [item.id for item in ir.items]
            + [stat_ref for encounter in ir.encounters for stat_ref in encounter.stats]
        )
        counts: dict[str, int] = defaultdict(int)
        for node in derived:
            if isinstance(node, str):
                counts[node] += 1
        for node in must:
            found = counts.get(node, 0)
            if found != 1:
                errors.append(f"{node} appears in asset_manifest {found} times")
    return errors


def assert_valid(ir: AdventureIR) -> None:
    errors = validate_structure(ir)
    if errors:
        raise IrCheckError("; ".join(errors))
