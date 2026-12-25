"""Semantic checks for candidate IR, with conservative prerequisite reachability.

This is authoring validation, not execution or complete state-space solvability.
The relaxation may combine mutually exclusive outcomes. A pass never certifies
timing, combat balance, resource sufficiency, persistence or all player routes.
"""
from __future__ import annotations

from collections import Counter
from pathlib import PurePosixPath

from pydantic import BaseModel

from adventure import candidate as c
from adventure.srd_ref import resolve_creature
from adventure.text_assets import TextCatalog
from deployment import deployment_origin, deployment_tiles
from srd.checks import SKILL_ABILITY
import gear

# Reviewed adaptation, NOT an alias accepted by resolve_creature("Bandit").
# SRD 5.2 Monsters → Bandits, p.258; Equipment → Weapons; rules/SRD_CC_v5.2.pdf.
# Existing srd/sheets.py:_BANDIT replaces Scimitar with Shortsword, omits crossbow.
CREATURE_VARIANTS = {
    "bandit_shortsword_v1": {
        "base_srd_ref": "Bandit", "rules_pdf": "rules/SRD_CC_v5.2.pdf",
        "section": "Monsters > Bandits > Bandit", "page": 258,
        "kind": "bandit_short_sword", "recoverable_gear": ["leather", "shortsword"],
        "adaptations": ["Replace Scimitar with Shortsword (piercing).",
                        "Omit Light Crossbow and its ranged attack."],
    },
}


class CandidateError(ValueError):
    def __init__(self, issues: list[str]):
        self.issues = issues
        super().__init__("Candidate validation failed:\n" + "\n".join(issues))


def walk(value, path="$"):
    """Typed objects only; textual context/source strings are never parsed."""
    yield path, value
    if isinstance(value, BaseModel):
        for key in type(value).model_fields:
            yield from walk(getattr(value, key), f"{path}.{key}")
    elif isinstance(value, list):
        for i, child in enumerate(value):
            yield from walk(child, f"{path}[{i}]")


def results(action: c.Action) -> list[c.Result]:
    r = action.resolution
    return [r.result] if isinstance(r, c.Fixed) else [r.success, r.failure]


def requires_light(condition: c.Condition, rounds: int) -> bool:
    """True only if every alternative explicitly guarantees carried light."""
    if isinstance(condition, c.Light):
        return condition.active and condition.minimum_rounds >= rounds
    if isinstance(condition, c.All):
        return any(requires_light(v, rounds) for v in condition.conditions)
    if isinstance(condition, c.AnyOf):
        return all(requires_light(v, rounds) for v in condition.conditions)
    return False


def required_domains(node):
    """Necessary atomic domains inside conjunctions; disjunctions stay unknown."""
    if isinstance(node, c.All):
        return [pair for child in node.conditions for pair in required_domains(child)]
    if isinstance(node, c.Flag):
        return [(('flag', node.flag), {node.value})]
    if isinstance(node, c.QuestStatus):
        return [(('quest', node.quest), set(node.states))]
    if isinstance(node, c.SourceState):
        return [(('source', node.source), {node.state})]
    if isinstance(node, c.EncounterStatus):
        return [(('encounter', node.encounter), {node.state})]
    if isinstance(node, c.Light):
        return [(('light',), {node.active})]
    if isinstance(node, c.Attempted):
        return [(('attempt', node.attempt), {node.value})]
    if isinstance(node, c.CacheStatus):
        return [(('cache', node.cache), {node.value})]
    if isinstance(node, c.Facts):
        return [(('facts', *sorted(node.facts)), set(range(node.minimum, node.maximum + 1)))]
    return []


def validate_candidate(ir: c.Candidate, catalog: TextCatalog) -> None:
    issues: list[str] = []

    def error(path, message):
        issues.append(f"{path}: {message}")

    tables = {}
    declared = {}
    for field in ("sources", "sites", "locations", "routes", "actors", "quests", "flags",
                  "facts", "items", "item_sources", "caches", "rewards", "encounters",
                  "actions", "scenes", "obstacles", "documents", "assets"):
        rows = getattr(ir, field)
        tables[field] = {row.id: row for row in rows}
        for index, row in enumerate(rows):
            path = f"$.{field}[{index}].id"
            if row.id in declared:
                error(path, f"duplicate ID {row.id}; first at {declared[row.id]}")
            declared[row.id] = path

    def ref(table, key, path):
        if key not in tables[table]:
            error(path, f"unknown {table} ID {key!r}")
        return tables[table].get(key)

    def unique(values, path):
        if len(values) != len(set(values)):
            error(path, "duplicate entries")

    def states(quest, values, path):
        unique(values, path)
        q = ref("quests", quest, path)
        if q and not set(values) <= set(q.states):
            error(path, f"unknown status for quest {quest}: {set(values) - set(q.states)}")

    assets = {a.id: a for a in catalog.assets}
    if ir.text_catalog != catalog.id:
        error("$.text_catalog", "catalog identity mismatch")
    try:
        catalog.require_approved()
    except ValueError as exc:
        error("$.text_catalog", str(exc))

    def text(value, path, kinds, speaker=None):
        asset = assets.get(value.text_id)
        if asset is None:
            error(path, f"unknown text ID {value.text_id}")
        elif asset.kind not in kinds:
            error(path, f"text kind {asset.kind} must be one of {sorted(kinds)}")
        elif asset.kind == "dialogue" and asset.speaker != speaker:
            error(path, f"dialogue speaker {asset.speaker} does not match {speaker}")

    text(ir.title, "$.title", {"label"})
    ref("locations", ir.entry, "$.entry")
    for i, source in enumerate(ir.sources):
        p = PurePosixPath(source.path)
        if p.is_absolute() or ".." in p.parts or "\\" in source.path or ":" in source.path:
            error(f"$.sources[{i}].path", "must be a repository-relative POSIX evidence path")
    for path, node in walk(ir):
        if isinstance(node, c.All):
            domains = {}
            for key, values in required_domains(node):
                domains[key] = domains.get(key, values) & values
            if any(not values for values in domains.values()):
                error(path, "contradictory conditions in conjunction")
        elif isinstance(node, c.Evidence):
            ref("sources", node.source, path + ".source")
        elif isinstance(node, c.Flag | c.SetFlag):
            ref("flags", node.flag, path + ".flag")
        elif isinstance(node, c.QuestStatus):
            states(node.quest, node.states, path)
        elif isinstance(node, c.Facts):
            for fact in node.facts:
                ref("facts", fact, path + ".facts")
        elif isinstance(node, c.SourceState | c.RevealSource | c.TakeSource | c.ConsumeSource):
            ref("item_sources", node.source, path + ".source")
        elif isinstance(node, c.EncounterStatus | c.StartEncounter | c.ResolveEncounter):
            ref("encounters", node.encounter, path + ".encounter")
        elif isinstance(node, c.CacheStatus | c.InspectCache):
            ref("caches", node.cache, path + ".cache")
        elif isinstance(node, c.Learn):
            ref("facts", node.fact, path + ".fact")
        elif isinstance(node, c.Transition):
            states(node.quest, node.from_states + [node.to_state], path)
            quest = tables["quests"].get(node.quest)
            if quest and set(node.from_states) & set(quest.terminal):
                error(path, "cannot transition from a terminal quest status")
        elif isinstance(node, c.Reward):
            event = ref("rewards", node.event, path + ".event")
            if event and node.variant not in {v.id for v in event.variants}:
                error(path + ".variant", "unknown reward variant")
        elif isinstance(node, c.SkillCheck):
            if SKILL_ABILITY.get(node.skill) != node.ability:
                error(path + ".skill", "unknown skill or unsupported ability/skill pairing")
        elif isinstance(node, c.Display):
            text(node.fallback, path + ".fallback", {"narration"})
            for j, variant in enumerate(node.variants):
                text(variant.text, f"{path}.variants[{j}].text", {"narration"})

    attempts = {}
    for i, action in enumerate(ir.actions):
        if isinstance(action.resolution, c.SkillCheck):
            attempt = action.resolution.attempt
            if attempt in attempts or attempt in declared:
                error(f"$.actions[{i}].resolution.attempt", "attempt ID must have one check owner")
            attempts[attempt] = action.id
    for path, node in walk(ir):
        if isinstance(node, c.Attempted) and node.attempt not in attempts:
            error(path + ".attempt", "unknown attempt ID")

    for field in ("sites", "locations", "actors", "items"):
        for i, row in enumerate(getattr(ir, field)):
            text(row.name, f"$.{field}[{i}].name", {"label"})
    for i, site in enumerate(ir.sites):
        asset = ref("assets", site.map_asset, f"$.sites[{i}].map_asset")
        if asset and asset.role not in {"town_map", "site_map"}:
            error(f"$.sites[{i}].map_asset", "site needs town_map or site_map art request")
    for i, loc in enumerate(ir.locations):
        ref("sites", loc.site, f"$.locations[{i}].site")
        if loc.map_layer == "interior" and loc.initially_known:
            error(f"$.locations[{i}].initially_known", "interior requires visit discovery in this profile")
    for i, quest in enumerate(ir.quests):
        path = f"$.quests[{i}]"
        ref("actors", quest.giver, path + ".giver")
        unique(quest.states, path + ".states")
        states(quest.id, quest.terminal, path + ".terminal")
        states(quest.id, quest.required_success, path + ".required_success")
        if quest.initial not in quest.states or quest.initial in quest.terminal:
            error(path + ".initial", "initial status must be declared and nonterminal")
        if not set(quest.required_success) <= set(quest.terminal):
            error(path + ".required_success", "success statuses must be terminal")
        text(quest.title, path + ".title", {"label"})
        text(quest.objective, path + ".objective", {"label", "message"})
    for i, fact in enumerate(ir.facts):
        text(fact.text, f"$.facts[{i}].text", {"message"})
    for i, route in enumerate(ir.routes):
        path = f"$.routes[{i}]"
        a = ref("locations", route.start, path + ".start")
        b = ref("locations", route.end, path + ".end")
        if route.start == route.end:
            error(path, "route cannot connect a location to itself")
        if a and b and (a.site == b.site) != (route.kind == "local"):
            error(path + ".kind", "local routes stay within a site; charter crosses sites")
        text(route.outbound_label, path + ".outbound_label", {"label"})
        text(route.return_label, path + ".return_label", {"label"})

    for field in ("actors", "item_sources", "caches", "actions", "scenes", "encounters", "obstacles", "documents"):
        for i, row in enumerate(getattr(ir, field)):
            ref("locations", row.location, f"$.{field}[{i}].location")
    for i, source in enumerate(ir.item_sources):
        ref("items", source.item, f"$.item_sources[{i}].item")
    unique([s.item for s in ir.item_sources], "$.item_sources.item")
    for i, cache in enumerate(ir.caches):
        unique(cache.gear_pool, f"$.caches[{i}].gear_pool")
        for item in cache.gear_pool:
            if item not in gear.WEIGHTS:
                error(f"$.caches[{i}].gear_pool", f"unsupported gear {item}")
    for i, event in enumerate(ir.rewards):
        unique([v.id for v in event.variants], f"$.rewards[{i}].variants")
        if event.quest:
            quest = ref("quests", event.quest, f"$.rewards[{i}].quest")
            if quest:
                for j, variant in enumerate(event.variants):
                    if variant.quest_status not in quest.terminal:
                        error(f"$.rewards[{i}].variants[{j}].quest_status", "quest reward must name a terminal status")
        elif any(v.quest_status is not None for v in event.variants) or event.consumes_source:
            error(f"$.rewards[{i}]", "quest_status and delivery source need a quest owner")
        if event.consumes_source:
            ref("item_sources", event.consumes_source, f"$.rewards[{i}].consumes_source")

    claimed_by_encounter = {}
    encounter_actors = set()
    for i, encounter in enumerate(ir.encounters):
        path = f"$.encounters[{i}]"
        reward = ref("rewards", encounter.reward_event, path + ".reward_event")
        if reward and reward.quest:
            error(path + ".reward_event", "encounter resolution cannot own a quest settlement event")
        if reward and encounter.reward_variant not in {v.id for v in reward.variants}:
            error(path + ".reward_variant", "unknown reward variant")
        if encounter.reward_event in claimed_by_encounter:
            error(path + ".reward_event", "encounters cannot share a resolution reward event")
        claimed_by_encounter[encounter.reward_event] = encounter.id
        occupied = set()
        zone = deployment_tiles(deployment_origin(encounter.width, encounter.height, "attacking", encounter.approach))
        for j, unit in enumerate(encounter.combatants):
            upath = f"{path}.combatants[{j}]"
            actor = ref("actors", unit.actor, upath + ".actor")
            if actor and actor.location != encounter.location:
                error(upath + ".actor", "actor is not at encounter location")
            if unit.actor in encounter_actors:
                error(upath + ".actor", "persistent actor declared in multiple combatant slots")
            encounter_actors.add(unit.actor)
            pos = (unit.x, unit.y)
            if unit.x >= encounter.width or unit.y >= encounter.height or pos in zone or pos in occupied:
                error(upath, "combatant outside grid, overlapping, or inside reserved deployment zone")
            occupied.add(pos)
            for item in unit.recoverable_gear:
                if item not in gear.WEIGHTS:
                    error(upath + ".recoverable_gear", f"unsupported gear {item}")
            if isinstance(unit.creature, c.ExactCreature):
                try:
                    resolve_creature(unit.creature.srd_ref)
                except ValueError:
                    error(upath + ".creature.srd_ref", f"unresolved exact SRD reference {unit.creature.srd_ref!r}")
            else:
                expected = CREATURE_VARIANTS[unit.creature.variant]["recoverable_gear"]
                if Counter(unit.recoverable_gear) != Counter(expected):
                    error(upath + ".recoverable_gear", "gear differs from reviewed creature variant")

    for i, reward in enumerate(ir.rewards):
        if not reward.quest and reward.id not in claimed_by_encounter:
            error(f"$.rewards[{i}]", "reward event needs one quest or encounter owner")

    for i, action in enumerate(ir.actions):
        path = f"$.actions[{i}]"
        text(action.label, path + ".label", {"label"})
        if action.speaker:
            actor = ref("actors", action.speaker, path + ".speaker")
            if actor and actor.location != action.location:
                error(path + ".speaker", "speaker is not at action location")
        if action.confirmation:
            text(action.confirmation, path + ".confirmation", {"message"})
        if (action.trigger == "combat_resolved") != (action.encounter is not None):
            error(path + ".trigger", "only combat_resolved actions require an encounter callback")
        if action.encounter:
            enc = ref("encounters", action.encounter, path + ".encounter")
            if enc and enc.location != action.location:
                error(path + ".location", "combat callback must be at encounter location")
        for j, result in enumerate(results(action)):
            slot = "result" if isinstance(action.resolution, c.Fixed) else ("success", "failure")[j]
            rpath = f"{path}.resolution.{slot}"
            touched = []
            started = []
            resolved = []
            for k, effect in enumerate(result.effects):
                epath = f"{rpath}.effects[{k}]"
                if isinstance(effect, c.Transition):
                    touched.append(("quest", effect.quest))
                elif isinstance(effect, c.SetFlag):
                    touched.append(("flag", effect.flag))
                elif isinstance(effect, c.Reward):
                    touched.append(("reward", effect.event))
                    if effect.event in claimed_by_encounter:
                        error(epath, "encounter owns this reward; resolve it instead of awarding twice")
                    event = tables["rewards"].get(effect.event)
                    if event and event.quest:
                        variant = next((v for v in event.variants if v.id == effect.variant), None)
                        if variant and not any(isinstance(e, c.Transition) and e.quest == event.quest
                                               and e.to_state == variant.quest_status for e in result.effects):
                            error(epath, "quest payout must atomically transition its owner to the variant status")
                        if event.consumes_source and not any(isinstance(e, c.ConsumeSource)
                                                            and e.source == event.consumes_source for e in result.effects):
                            error(epath, "delivery reward must atomically consume its declared carried source")
                elif isinstance(effect, c.RevealSource | c.TakeSource | c.ConsumeSource):
                    touched.append(("item_source", effect.source))
                elif isinstance(effect, c.InspectCache):
                    touched.append(("cache", effect.cache))
                elif isinstance(effect, c.StartEncounter):
                    started.append(effect.encounter)
                    enc = tables["encounters"].get(effect.encounter)
                    if not action.confirmation or action.trigger != "player" or not isinstance(action.resolution, c.Fixed):
                        error(epath, "combat start must be a confirmed fixed player action")
                    if enc and enc.location != action.location:
                        error(epath, "encounter start must be local")
                elif isinstance(effect, c.ResolveEncounter):
                    resolved.append(effect.encounter)
                    enc = tables["encounters"].get(effect.encounter)
                    if enc and enc.location != action.location:
                        error(epath, "encounter resolution must be local")
                    if effect.method == "combat" and (action.trigger != "combat_resolved" or action.encounter != effect.encounter):
                        error(epath, "combat resolution requires its engine callback, not a player action")
                    if effect.method == "peaceful" and action.trigger != "player":
                        error(epath, "peaceful resolution must be a player action")
                if isinstance(effect, c.RevealSource | c.TakeSource):
                    source = tables["item_sources"].get(effect.source)
                    if source and source.location != action.location:
                        error(epath, "source reveal/pickup must be local; delivery may occur elsewhere")
                    loc = tables["locations"].get(action.location)
                    if isinstance(effect, c.RevealSource) and loc and loc.lighting == "dark":
                        if not action.once or action.duration_rounds < 1 or not requires_light(action.requires, action.duration_rounds):
                            error(epath, "dark visual discovery needs a once-only timed action and carried light for its duration")
                if isinstance(effect, c.InspectCache):
                    cache = tables["caches"].get(effect.cache)
                    if cache and cache.location != action.location:
                        error(epath, "cache inspection must be local")
                    if not action.once or action.duration_rounds < 1 or not requires_light(action.requires, action.duration_rounds):
                        error(epath, "cache inspection needs a once-only timed action and carried light for its duration")
            if len(set(touched)) != len(touched):
                error(rpath, "conflicting duplicate writes in one atomic result")
            if started and len(result.effects) != 1:
                error(rpath, "start_encounter must be the sole effect; no premature rewards or resolution")
            unique(resolved, rpath + ".resolve_encounter")
            if action.trigger == "combat_resolved" and resolved != [action.encounter]:
                error(rpath, "combat callback must resolve exactly its own encounter")
            for k, message in enumerate(result.messages):
                text(message.text, f"{rpath}.messages[{k}].text",
                     {"narration", "message", "ending", "document", "dialogue"}, action.speaker)
    for i, scene in enumerate(ir.scenes):
        path = f"$.scenes[{i}]"
        if scene.speaker:
            actor = ref("actors", scene.speaker, path + ".speaker")
            if actor and actor.location != scene.location:
                error(path + ".speaker", "speaker is not at scene location")
        for j, paragraph in enumerate(scene.paragraphs):
            text(paragraph, f"{path}.paragraphs[{j}]", {"narration", "dialogue", "message"}, scene.speaker)
        unique(scene.actions, path + ".actions")
        for key in scene.actions:
            action = ref("actions", key, path + ".actions")
            if action and (action.location != scene.location or action.trigger != "player"):
                error(path + ".actions", "scene action must be local and player-triggered")
    for i, obstacle in enumerate(ir.obstacles):
        ref("flags", obstacle.cleared_flag, f"$.obstacles[{i}].cleared_flag")
        unique(obstacle.actions, f"$.obstacles[{i}].actions")
        for key in obstacle.actions:
            action = ref("actions", key, f"$.obstacles[{i}].actions")
            if action and action.location != obstacle.location:
                error(f"$.obstacles[{i}].actions", "obstacle action must be local")
    for i, document in enumerate(ir.documents):
        text(document.text, f"$.documents[{i}].text", {"document"})
    for i, asset in enumerate(ir.assets):
        for subject in asset.subjects:
            if subject not in set(tables["sites"]) | set(tables["locations"]) | set(tables["actors"]):
                error(f"$.assets[{i}].subjects", f"unknown subject {subject}")
    if issues:
        raise CandidateError(issues)
    issues.extend(prerequisite_issues(ir))
    if issues:
        raise CandidateError(issues)


def prerequisite_issues(ir: c.Candidate) -> list[str]:
    """Monotone relaxation: impossible even with unlimited resources => reject.

    Track possible values, not one jointly reachable state. Negation/count upper
    bounds, consumed items, exclusive quests and light can make a passing package
    unsolvable; BM04 semantic comparison and BM05b/BM08 route checks still apply.
    """
    locations = {ir.entry}
    flags = {f.id: {f.initial} for f in ir.flags}
    quests = {q.id: {q.initial} for q in ir.quests}
    facts: set[str] = set()
    sources = {s.id: {"available" if s.initially_revealed else "hidden"} for s in ir.item_sources}
    encounters = {e.id: {"unresolved"} for e in ir.encounters}
    attempted: set[str] = set()
    caches: set[str] = set()
    started: set[str] = set()
    possible_actions: set[str] = set()

    def possible(node):
        if isinstance(node, c.Always | c.Light):
            return True
        if isinstance(node, c.All):
            return all(possible(v) for v in node.conditions)
        if isinstance(node, c.AnyOf):
            return any(possible(v) for v in node.conditions)
        if isinstance(node, c.Flag):
            return node.value in flags[node.flag]
        if isinstance(node, c.QuestStatus):
            return bool(quests[node.quest] & set(node.states))
        if isinstance(node, c.Facts):
            return len(facts & set(node.facts)) >= node.minimum
        if isinstance(node, c.SourceState):
            return node.state in sources[node.source]
        if isinstance(node, c.EncounterStatus):
            return node.state in encounters[node.encounter]
        if isinstance(node, c.Attempted):
            return not node.value or node.attempt in attempted
        if isinstance(node, c.CacheStatus):
            return not node.value or node.cache in caches
        raise TypeError(type(node))

    def intrinsic(result):
        for effect in result.effects:
            if isinstance(effect, c.Transition) and not quests[effect.quest] & set(effect.from_states):
                return False
            if isinstance(effect, c.TakeSource) and "available" not in sources[effect.source]:
                return False
            if isinstance(effect, c.ConsumeSource) and "carried" not in sources[effect.source]:
                return False
        return True

    def size():
        return (len(locations) + len(facts) + len(attempted) + len(caches) + len(started)
                + len(possible_actions) + sum(map(len, flags.values())) + sum(map(len, quests.values()))
                + sum(map(len, sources.values())) + sum(map(len, encounters.values())))

    while True:
        before = size()
        for edge in ir.routes:
            if possible(edge.requires) and {edge.start, edge.end} & locations:
                locations.update((edge.start, edge.end))
        for action in ir.actions:
            if action.location not in locations or not possible(action.requires):
                continue
            if action.trigger == "combat_resolved" and action.encounter not in started:
                continue
            for result in results(action):
                if not intrinsic(result):
                    continue
                possible_actions.add(action.id)
                if isinstance(action.resolution, c.SkillCheck):
                    attempted.add(action.resolution.attempt)
                for effect in result.effects:
                    if isinstance(effect, c.SetFlag):
                        flags[effect.flag].add(effect.value)
                    elif isinstance(effect, c.Learn):
                        facts.add(effect.fact)
                    elif isinstance(effect, c.Transition):
                        quests[effect.quest].add(effect.to_state)
                    elif isinstance(effect, c.RevealSource):
                        sources[effect.source].add("available")
                    elif isinstance(effect, c.TakeSource):
                        sources[effect.source].add("carried")
                    elif isinstance(effect, c.ConsumeSource):
                        sources[effect.source].add("consumed")
                    elif isinstance(effect, c.StartEncounter):
                        started.add(effect.encounter)
                    elif isinstance(effect, c.ResolveEncounter):
                        encounters[effect.encounter].add(effect.method)
                    elif isinstance(effect, c.InspectCache):
                        caches.add(effect.cache)
        if size() == before:
            break
    errors = []
    for i, quest in enumerate(ir.quests):
        for status in quest.required_success:
            if status not in quests[quest.id]:
                errors.append(f"$.quests[{i}].required_success: {status!r} is unreachable even under relaxed prerequisites (missing producer/circular gate)")
    return errors
