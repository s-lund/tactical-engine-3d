"""Direct candidate8 static invariants on actual input; no compatibility projection.

The explicit predicates port the immutable v2 direct checker and v3-v6 additions.
Historical files remain executable and byte-identical. The invariant inventory
records precise source/target traces. Static success is not runtime admission.
Rules: rules/SRD_CC_v5.2.pdf; existing exact registries/geometry; see NOTICE.
"""
from __future__ import annotations

from collections import Counter
from pathlib import PurePosixPath

import gear
from adventure import candidate as c1
from adventure import candidate_v2 as c
from adventure import candidate_v3 as c3
from adventure import candidate_v4 as c4
from adventure import candidate_v5 as c5
from adventure import candidate_v6 as c6
from adventure import candidate_v7 as c7
from adventure import candidate_v8 as c8
from adventure.candidate_validation import CREATURE_VARIANTS, CandidateError, requires_light, walk
from adventure.candidate_v2_validation import TABLES, SRD_TRAPS
from adventure.candidate_v4_validation import _ACTION_OWN, _SCENE_OWN
from adventure.candidate_v5_validation import V5_TRAPS, own_state_issues
from adventure.candidate_v6_validation import geometry_issues, resolve_creature_v6, new_own_state_issues
from adventure.text_assets import TextCatalog
from deployment import deployment_origin, deployment_tiles
from srd.checks import SKILL_ABILITY
from srd.monsters import BLOCKS
from srd.monsters_v5 import V5_BLOCKS
from srd.monsters_v6 import V6_BLOCKS
from srd.prices import BUNDLES, COST_CP

ACTUAL_BLOCKS = {**BLOCKS, **V5_BLOCKS, **V6_BLOCKS}
ALL_TABLES = (*TABLES, 'imported_descriptions', 'personal_supplies', 'authored_spans', 'authored_objects')
v2, v3 = c, c3  # Unchanged predicate aliases in the direct v5 port.


def _v8_checks(ir: c8.Candidate, catalog: TextCatalog) -> None:
    """Closed successor references and result-context scopes on actual v8 nodes."""
    from adventure.botanical_scene_declarations import scene_declaration_issues
    issues = scene_declaration_issues(scenes=ir.measured_scenes, placements=ir.object_placements,
        locations=ir.locations, encounters=ir.encounters, authored_objects=ir.authored_objects)
    actions = {row.id: row for row in ir.actions}
    locations = {row.id: row for row in ir.locations}
    containers = {row.id: row for row in ir.containers}
    encounters = {row.id: row for row in ir.encounters}
    actors = {row.id: row for row in ir.actors}
    actors.update({row.id: row for dep in ir.extends for row in dep.actors})
    rewards = {row.id: row for row in ir.rewards}
    sources = {row.id: row for row in ir.item_sources}
    facts = {row.id for row in ir.facts}
    items = {row.id: row for row in ir.items}
    documents = {row.id for row in ir.documents}
    assets = {row.id: row for row in catalog.assets}
    for index, item in enumerate(ir.items):
        if item.document is not None and item.document not in documents:
            issues.append(f'$.items[{index}].document: requires an own declared document')
    for index, document in enumerate(ir.documents):
        source = sources.get(document.source)
        if document.source is not None and (source is None or source.location != document.location):
            issues.append(f'$.documents[{index}].source: requires an own source at the original document location')
        item = items.get(source.item) if source is not None else None
        if document.source is not None and (item is None or item.document != document.id):
            issues.append(f'$.documents[{index}].source: its actual own source Item must carry this document identity')
        if document.study is None:
            continue
        if source is None or not document.portable or document.study.fact not in facts:
            issues.append(f'$.documents[{index}].study: requires own source/fact and a portable document')
        for message_index, message in enumerate(document.study.messages):
            asset = assets.get(message.text.text_id)
            if asset is None or asset.kind not in {'message', 'narration'}:
                issues.append(f'$.documents[{index}].study.messages[{message_index}].text: requires an approved message or narration TextRef')
    allowed_selectors = set()
    for index, action in enumerate(ir.actions):
        operation = getattr(action.resolution, 'operation', None)
        for branch, result in enumerate(results(action)):
            revealed = [effect.location for effect in result.effects if isinstance(effect, c8.RevealLocation)]
            if len(revealed) != len(set(revealed)):
                issues.append(f'$.actions[{index}].resolution: conflicting duplicate known-location writes')
            for message_index, message in enumerate(result.messages):
                for path, node in walk(message.when):
                    if not isinstance(node, c8.TargetWebDestroyed):
                        continue
                    if not isinstance(operation, c6.FreeRetainedWeb) or operation.encounter != node.encounter:
                        issues.append(f'$.actions[{index}].resolution.messages[{message_index}]: target selector requires its actual free_retained_web operation')
                    else:
                        allowed_selectors.add(id(node))
    for index, scene in enumerate(ir.scenes):
        revealed = [effect.location for effect in scene.on_talk if isinstance(effect, c8.RevealLocation)]
        if len(revealed) != len(set(revealed)):
            issues.append(f'$.scenes[{index}].on_talk: conflicting duplicate known-location writes')
    for path, node in walk(ir):
        if isinstance(node, c8.ActionCompleted) and node.action not in actions:
            issues.append(f'{path}.action: completed prerequisite requires an own declared action')
        elif isinstance(node, c8.ActorOutcome | c8.ActorVisible):
            if node.actor not in actors:
                issues.append(f'{path}.actor: requires an own or exact declared imported actor')
            if isinstance(node, c8.ActorOutcome) and len(node.states) != len(set(node.states)):
                issues.append(f'{path}.states: duplicate actor outcomes')
        elif isinstance(node, c8.RevealLocation) and node.location not in locations:
            issues.append(f'{path}.location: known-location writes require an own declared location')
        elif isinstance(node, c8.RetainedWeb | c8.TargetWebDestroyed):
            row = encounters.get(node.encounter)
            if row is None or not any(getattr(resolve_creature_v6(unit.creature), 'web', None) is not None for unit in row.combatants):
                issues.append(f'{path}.encounter: requires an own actual Web-producing encounter')
            if isinstance(node, c8.TargetWebDestroyed) and id(node) not in allowed_selectors:
                issues.append(f'{path}: target_web_destroyed is limited to the settled operation result messages')
    for index, cache in enumerate(ir.caches):
        if cache.container is None:
            continue
        row = containers.get(cache.container)
        if row is None or row.location != cache.location:
            issues.append(f'$.caches[{index}].container: requires an own container at the cache location')
    # Every actual declared native combat entry must select the combat
    # variant when a mapping is opted into. Empty maps retain legacy defaults.
    objects = {row.id: row for row in ir.authored_objects}
    combat_entries = set()
    for _, node in walk(ir):
        if isinstance(node, c1.StartEncounter):
            combat_entries.add(node.encounter)
        elif isinstance(node, c7.EncounterCheck):
            combat_entries.add(node.failure_encounter)
        elif isinstance(node, c.ForceContainer):
            container = containers.get(node.container)
            if container is not None and container.force.noise is not None:
                combat_entries.add(container.force.noise.encounter)
        elif isinstance(node, c6.DamageAuthoredObject):
            obj = objects.get(node.object)
            if obj is not None:
                combat_entries.add(obj.noise_encounter)
    for index, encounter in enumerate(ir.encounters):
        mapping = encounter.resolution_reward_variants
        event = rewards.get(encounter.reward_event)
        variants = {row.id for row in event.variants} if event is not None else set()
        for method, variant in mapping.items():
            if variant not in variants:
                issues.append(f'$.encounters[{index}].resolution_reward_variants.{method}: unknown variant of its own resolution event')
        if mapping:
            methods = {node.method for _, node in walk(ir) if isinstance(node, c1.ResolveEncounter) and node.encounter == encounter.id}
            if any(isinstance(action.resolution, c7.EncounterCheck) and action.resolution.failure_encounter == encounter.id for action in ir.actions):
                methods.update({'peaceful', 'combat'})
            if encounter.id in combat_entries:
                methods.add('combat')
            if not methods <= mapping.keys():
                issues.append(f'$.encounters[{index}].resolution_reward_variants: every declared resolution method needs an explicit variant')
    if issues:
        raise CandidateError(issues)

def results(action) -> list:
    r = action.resolution
    return [r.result] if isinstance(r, c1.Fixed) else [r.success, r.failure]


def required_domains(node):
    """Necessary atomic domains inside conjunctions; disjunctions stay unknown."""
    if isinstance(node, c1.All):
        return [pair for child in node.conditions for pair in required_domains(child)]
    if isinstance(node, c.CampaignFact):
        return [(("campaign_fact", node.fact), {node.value})]
    if isinstance(node, c1.EncounterStatus):
        return [(("encounter", node.encounter), {node.state})]
    if isinstance(node, c.TrapArmed):
        return [(("trap_armed", node.trap), {node.value})]
    if isinstance(node, c.TrapFound):
        return [(("trap_found", node.trap, node.tier), {node.value})]
    if isinstance(node, c.ContainerOpen):
        return [(("container_open", node.container), {node.value})]
    if isinstance(node, c.ContainerTaken):
        return [(("container_taken", node.container), {node.value})]
    if isinstance(node, c8.ActionCompleted):
        return [(("completed", node.action), {node.value})]
    if isinstance(node, c8.ActorOutcome):
        return [(("actor_outcome", node.actor), set(node.states))]
    if isinstance(node, c8.ActorVisible):
        domains = [(("actor_visible", node.actor), {node.value})]
        if node.value:
            domains.extend([(("actor_outcome", node.actor), {'alive'}), (("visual_witness",), {True})])
        return domains
    if isinstance(node, c8.VisualWitness):
        return [(("visual_witness",), {node.value})]
    if isinstance(node, c8.RetainedWeb):
        return [(("retained_web", node.encounter), {node.value})]
    from adventure.candidate_validation import required_domains as v1_domains
    return v1_domains(node)


class Imports:
    """Declared read/attach points, keyed by kind; owners are proven at composition."""

    def __init__(self, ir: c.Candidate):
        self.packages = {e.package: e for e in ir.extends}
        self.sites = {s for e in ir.extends for s in e.sites}
        self.locations = {row.id: row for e in ir.extends for row in e.locations}
        self.names = {row.name.text_id for row in self.locations.values()}
        self.actors = {row.id: row for e in ir.extends for row in e.actors}
        self.quests = {row.id: row for e in ir.extends for row in e.quests}
        self.facts = {f for e in ir.extends for f in e.campaign_facts}
        self.ordinary_facts = {f for e in ir.extends for f in e.facts}

    def all_ids(self):
        return [*self.sites, *self.locations, *self.actors, *self.quests, *self.facts, *self.ordinary_facts]


def _base_checks(ir: c.Candidate, catalog: TextCatalog) -> None:
    issues: list[str] = []

    def error(path, message):
        issues.append(f"{path}: {message}")

    imports = Imports(ir)
    tables = {}
    declared = {}
    for field in ALL_TABLES:
        rows = getattr(ir, field)
        tables[field] = {row.id: row for row in rows}
        for index, row in enumerate(rows):
            path = f"$.{field}[{index}].id"
            if row.id in declared:
                error(path, f"duplicate ID {row.id}; first at {declared[row.id]}")
            declared[row.id] = path
    for i, extension in enumerate(ir.extends):
        path = f"$.extends[{i}]"
        if extension.package == ir.id:
            error(path + ".package", "a package cannot extend itself")
        ids = [extension.sites, [r.id for r in extension.locations], [r.id for r in extension.actors],
               [r.id for r in extension.quests], extension.campaign_facts, extension.facts]
        for values in ids:
            if len(values) != len(set(values)):
                error(path, "duplicate imported IDs")
        for quest in extension.quests:
            if len(quest.states) != len(set(quest.states)):
                error(path + ".quests", f"duplicate imported states for {quest.id}")
        # Transitive imported site ownership is checked by actual composition (v5 contract).
        for actor in extension.actors:
            if actor.location not in {row.id for row in extension.locations}:
                error(path + ".actors", f"imported actor {actor.id} names an unimported location")
    if len(imports.packages) != len(ir.extends):
        error("$.extends", "one extension entry per dependency package")
    counts = Counter(imports.all_ids())
    for key, n in counts.items():
        if n > 1:
            error("$.extends", f"{key} imported more than once")
        if key in declared:
            error("$.extends", f"imported ID {key} is also declared by this package")

    def ref(table, key, path, *, imported=()):
        if key in tables[table]:
            return tables[table][key]
        if key in imported:
            return None
        error(path, f"unknown {table} ID {key!r}")
        return None

    def location(key, path, *, allow_import):
        return ref("locations", key, path, imported=imports.locations if allow_import else ())

    def unique(values, path):
        if len(values) != len(set(values)):
            error(path, "duplicate entries")

    def quest_states(quest, values, path, *, write=False):
        unique(values, path)
        if quest in imports.quests:
            if write:
                error(path, f"cross-package write: quest {quest} belongs to "
                            f"{_owner(ir, 'quests', quest)}")
            elif not set(values) <= set(imports.quests[quest].states):
                error(path, f"undeclared imported status for quest {quest}: "
                            f"{set(values) - set(imports.quests[quest].states)}")
            return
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

    def speaker_at(actor_id, loc_id, path):
        if actor_id in tables["actors"]:
            if tables["actors"][actor_id].location != loc_id:
                error(path, "speaker is not at the location")
        elif actor_id in imports.actors:
            if imports.actors[actor_id].location != loc_id:
                error(path, "imported speaker is not at the location")
        else:
            error(path, f"unknown actors ID {actor_id!r}")

    text(ir.title, "$.title", {"label"})
    location(ir.entry, "$.entry", allow_import=True)
    if ir.accept_defeat:
        text(ir.accept_defeat.label, "$.accept_defeat.label", {"label"})
        text(ir.accept_defeat.confirmation, "$.accept_defeat.confirmation", {"message"})
    for i, source in enumerate(ir.sources):
        p = PurePosixPath(source.path)
        if p.is_absolute() or ".." in p.parts or "\\" in source.path or ":" in source.path:
            error(f"$.sources[{i}].path", "must be a repository-relative POSIX evidence path")
    for path, node in walk(ir):
        if isinstance(node, c1.All):
            domains = {}
            for key, values in required_domains(node):
                domains[key] = domains.get(key, values) & values
            if any(not values for values in domains.values()):
                error(path, "contradictory conditions in conjunction")
        elif isinstance(node, c1.Evidence):
            ref("sources", node.source, path + ".source")
        elif isinstance(node, c1.Flag | c1.SetFlag):
            ref("flags", node.flag, path + ".flag")
        elif isinstance(node, c1.QuestStatus):
            quest_states(node.quest, node.states, path)
        elif isinstance(node, c1.Facts):
            for fact in node.facts:
                ref("facts", fact, path + ".facts", imported=imports.ordinary_facts)
        elif isinstance(node, c1.SourceState | c1.RevealSource | c1.TakeSource | c1.ConsumeSource):
            ref("item_sources", node.source, path + ".source")
        elif isinstance(node, c1.EncounterStatus | c1.StartEncounter | c1.ResolveEncounter):
            ref("encounters", node.encounter, path + ".encounter")
        elif isinstance(node, c1.CacheStatus | c1.InspectCache):
            ref("caches", node.cache, path + ".cache")
        elif isinstance(node, c1.Learn):
            ref("facts", node.fact, path + ".fact")
        elif isinstance(node, c1.Transition):
            quest_states(node.quest, node.from_states + [node.to_state], path, write=True)
            quest = tables["quests"].get(node.quest)
            if quest and set(node.from_states) & set(quest.terminal):
                error(path, "cannot transition from a terminal quest status")
        elif isinstance(node, c1.Reward):
            event = ref("rewards", node.event, path + ".event")
            if event and node.variant not in {v.id for v in event.variants}:
                error(path + ".variant", "unknown reward variant")
        elif isinstance(node, c1.SkillCheck):
            if SKILL_ABILITY.get(node.skill) != node.ability:
                error(path + ".skill", "unknown skill or unsupported ability/skill pairing")
        elif isinstance(node, c1.Display):
            text(node.fallback, path + ".fallback", {"narration"})
            for j, variant in enumerate(node.variants):
                text(variant.text, f"{path}.variants[{j}].text", {"narration"})
        elif isinstance(node, c.CampaignFact):
            if node.fact not in tables["campaign_facts"] and node.fact not in imports.facts:
                error(path + ".fact", f"unknown campaign fact {node.fact!r}")
        elif isinstance(node, c.TrapArmed | c.SearchTrap):
            ref("traps", node.trap, path + ".trap")
        elif isinstance(node, c.TrapFound):
            trap = ref("traps", node.trap, path + ".trap")
            if trap and node.tier not in {t.id for t in trap.discovery.tiers}:
                error(path + ".tier", f"unknown discovery tier {node.tier!r}")
        elif isinstance(node, c.DisarmTrap):
            trap = ref("traps", node.trap, path + ".trap")
            if trap and node.method not in {m.id for m in trap.disarm}:
                error(path + ".method", f"unknown disarm method {node.method!r}")
        elif isinstance(node, c.ContainerOpen | c.ContainerTaken | c.PickLock | c.ForceContainer
                        | c.TakeContainer):
            ref("containers", node.container, path + ".container")
        elif isinstance(node, c.UseService):
            ref("services", node.service, path + ".service")
        elif isinstance(node, c.SetCampaignFact):
            if node.fact in imports.facts:
                error(path + ".fact", f"cross-package write: campaign fact {node.fact} is owned by "
                                      f"{_owner(ir, 'campaign_facts', node.fact)}")
            elif node.fact not in tables["campaign_facts"]:
                error(path + ".fact", f"unknown campaign fact {node.fact!r}")

    attempts = {}
    for i, action in enumerate(ir.actions):
        if isinstance(action.resolution, c1.SkillCheck):
            attempt = action.resolution.attempt
            if attempt in attempts or attempt in declared:
                error(f"$.actions[{i}].resolution.attempt", "attempt ID must have one check owner")
            attempts[attempt] = action.id
    for path, node in walk(ir):
        if isinstance(node, c1.Attempted) and node.attempt not in attempts:
            error(path + ".attempt", "unknown attempt ID")

    for field in ("sites", "locations", "actors", "items"):
        for i, row in enumerate(getattr(ir, field)):
            if row.name is not None:
                text(row.name, f"$.{field}[{i}].name", {"label"})
    speakers = {s.speaker for s in [*ir.scenes, *ir.actions] if s.speaker}
    exact = {u.actor for e in ir.encounters for u in e.combatants if isinstance(u.creature, c1.ExactCreature)}
    for i, row in enumerate(ir.actors):
        if row.name is None and (row.id in speakers or row.id not in exact or row.id in {q.giver for q in ir.quests}):
            error(f"$.actors[{i}].name", "only a non-speaking exact-creature combatant may omit its name")
    for i, site in enumerate(ir.sites):
        asset = ref("assets", site.map_asset, f"$.sites[{i}].map_asset")
        if asset and asset.role not in {"town_map", "site_map"}:
            error(f"$.sites[{i}].map_asset", "site needs town_map or site_map art request")
    site_of = {row.id: row.site for row in ir.locations}
    site_of.update({row.id: row.site for row in imports.locations.values()})
    for i, loc in enumerate(ir.locations):
        ref("sites", loc.site, f"$.locations[{i}].site", imported=imports.sites)
        if loc.map_layer == "interior" and loc.initially_known:
            error(f"$.locations[{i}].initially_known", "interior requires visit discovery in this profile")
    for i, quest in enumerate(ir.quests):
        path = f"$.quests[{i}]"
        ref("actors", quest.giver, path + ".giver", imported=imports.actors)
        unique(quest.states, path + ".states")
        quest_states(quest.id, quest.terminal, path + ".terminal")
        quest_states(quest.id, quest.required_success, path + ".required_success")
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
        location(route.start, path + ".start", allow_import=True)
        location(route.end, path + ".end", allow_import=True)
        if route.start == route.end:
            error(path, "route cannot connect a location to itself")
        if route.start not in tables["locations"] and route.end not in tables["locations"]:
            error(path, "an extension route needs one endpoint owned by this package")
        a, b = site_of.get(route.start), site_of.get(route.end)
        if a and b and (a == b) != (route.kind == "local"):
            error(path + ".kind", "local routes stay within a site; passage/charter cross sites")
        for slot, label, end in (("outbound_label", route.outbound_label, route.end),
                                 ("return_label", route.return_label, route.start)):
            if end in imports.locations and label.text_id == imports.locations[end].name.text_id:
                continue  # The owner's reviewed name for the imported destination.
            text(label, f"{path}.{slot}", {"label"})

    for field in ("actors", "item_sources", "caches", "encounters", "obstacles", "documents", "traps",
                  "containers", "shops"):
        for i, row in enumerate(getattr(ir, field)):
            location(row.location, f"$.{field}[{i}].location", allow_import=False)
    for field in ("actions", "scenes", "services"):
        for i, row in enumerate(getattr(ir, field)):
            location(row.location, f"$.{field}[{i}].location", allow_import=True)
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
                    if variant.quest_status is not None and variant.quest_status not in quest.terminal:
                        error(f"$.rewards[{i}].variants[{j}].quest_status",
                              "quest reward must name a terminal status")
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
        zone = deployment_tiles(deployment_origin(encounter.width, encounter.height, "attacking",
                                                  encounter.approach))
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
            if isinstance(unit.creature, c1.ExactCreature):
                try:
                    resolve_creature_v6(unit.creature)
                except ValueError:
                    error(upath + ".creature.srd_ref",
                          f"unresolved exact SRD reference {unit.creature.srd_ref!r}")
                block = ACTUAL_BLOCKS.get(unit.creature.srd_ref)
                if block is None:
                    error(upath + ".creature.srd_ref",
                          f"no exact SRD 5.2 stat block implemented for {unit.creature.srd_ref!r}; "
                          "declare a reviewed variant instead")
                elif Counter(unit.recoverable_gear) - Counter(block.gear):
                    error(upath + ".recoverable_gear", "gear not listed in the exact stat block")
            else:
                expected = CREATURE_VARIANTS[unit.creature.variant]["recoverable_gear"]
                if Counter(unit.recoverable_gear) != Counter(expected):
                    error(upath + ".recoverable_gear", "gear differs from reviewed creature variant")

    for i, encounter in enumerate(ir.encounters):
        unique(encounter.noise_locations, f"$.encounters[{i}].noise_locations")
        for key in encounter.noise_locations:
            location(key, f"$.encounters[{i}].noise_locations", allow_import=False)
            if key == encounter.location:
                error(f"$.encounters[{i}].noise_locations", "noise location repeats the encounter location")
    validate_devices(ir, tables, imports, error, text, ref, unique)

    for i, reward in enumerate(ir.rewards):
        if not reward.quest and reward.id not in claimed_by_encounter:
            error(f"$.rewards[{i}]", "reward event needs one quest or encounter owner")

    for i, action in enumerate(ir.actions):
        path = f"$.actions[{i}]"
        text(action.label, path + ".label", {"label"})
        if action.speaker:
            speaker_at(action.speaker, action.location, path + ".speaker")
        if action.confirmation:
            text(action.confirmation, path + ".confirmation", {"message"})
        if (action.trigger == "combat_resolved") != (action.encounter is not None):
            error(path + ".trigger", "only combat_resolved actions require an encounter callback")
        if action.encounter:
            enc = ref("encounters", action.encounter, path + ".encounter")
            if enc and enc.location != action.location:
                error(path + ".location", "combat callback must be at encounter location")
        for j, result in enumerate(results(action)):
            slot = "result" if isinstance(action.resolution, c1.Fixed) else ("success", "failure")[j]
            rpath = f"{path}.resolution.{slot}"
            touched, started, resolved = [], [], []
            for k, effect in enumerate(result.effects):
                epath = f"{rpath}.effects[{k}]"
                if isinstance(effect, c1.Transition):
                    touched.append(("quest", effect.quest))
                elif isinstance(effect, c1.SetFlag):
                    touched.append(("flag", effect.flag))
                elif isinstance(effect, c.SetCampaignFact):
                    touched.append(("campaign_fact", effect.fact))
                elif isinstance(effect, c1.Reward):
                    touched.append(("reward", effect.event))
                    if effect.event in claimed_by_encounter:
                        error(epath, "encounter owns this reward; resolve it instead of awarding twice")
                    event = tables["rewards"].get(effect.event)
                    if event and event.quest:
                        variant = next((v for v in event.variants if v.id == effect.variant), None)
                        if variant and variant.quest_status is not None and not any(isinstance(e, c1.Transition) and e.quest == event.quest
                                               and e.to_state == variant.quest_status for e in result.effects):
                            error(epath, "quest payout must atomically transition its owner to the variant status")
                        if event.consumes_source and not any(isinstance(e, c1.ConsumeSource)
                                                            and e.source == event.consumes_source
                                                            for e in result.effects):
                            error(epath, "delivery reward must atomically consume its declared carried source")
                elif isinstance(effect, c1.RevealSource | c1.TakeSource | c1.ConsumeSource):
                    touched.append(("item_source", effect.source))
                elif isinstance(effect, c1.InspectCache):
                    touched.append(("cache", effect.cache))
                elif isinstance(effect, c.SearchTrap | c.DisarmTrap):
                    touched.append(("trap", effect.trap))
                    trap = tables["traps"].get(effect.trap)
                    if trap and action.location not in _trap_action_locations(trap, tables["routes"], action):
                        error(epath, "trap search/disarm must be local")
                    if trap and action.trigger != "player":
                        error(epath, "trap search/disarm must be a player action")
                elif isinstance(effect, c.PickLock | c.ForceContainer | c.TakeContainer):
                    touched.append(("container", effect.container))
                    box = tables["containers"].get(effect.container)
                    if box and box.location != action.location:
                        error(epath, "container interaction must be local")
                    if isinstance(effect, c.ForceContainer) and box and box.force.noise and action.confirmation:
                        error(epath, "the engine previews a container's noise; no static confirmation")
                    if isinstance(effect, c.TakeContainer) and box and box.contents_policy != "take_action":
                        error(epath, "these contents are granted on opening")
                    if isinstance(effect, c.ForceContainer | c.PickLock) and len(result.effects) != 1:
                        error(epath, "opening a container must be the sole effect of its result")
                elif isinstance(effect, c.UseService):
                    touched.append(("service", effect.service))
                    service = tables["services"].get(effect.service)
                    if service and service.location != action.location:
                        error(epath, "a service is used at its own location")
                elif isinstance(effect, c1.StartEncounter):
                    started.append(effect.encounter)
                    enc = tables["encounters"].get(effect.encounter)
                    if (not action.confirmation or action.trigger != "player"
                            or not isinstance(action.resolution, c1.Fixed)):
                        error(epath, "combat start must be a confirmed fixed player action")
                    if enc and enc.location != action.location:
                        error(epath, "encounter start must be local")
                elif isinstance(effect, c1.ResolveEncounter):
                    resolved.append(effect.encounter)
                    enc = tables["encounters"].get(effect.encounter)
                    if enc and enc.location != action.location:
                        error(epath, "encounter resolution must be local")
                    if effect.method == "combat" and (action.trigger != "combat_resolved"
                                                      or action.encounter != effect.encounter):
                        error(epath, "combat resolution requires its engine callback, not a player action")
                    if effect.method != "combat" and action.trigger != "player":
                        error(epath, "peaceful/departed resolution must be a player action")
                if isinstance(effect, c1.RevealSource | c1.TakeSource):
                    source = tables["item_sources"].get(effect.source)
                    if source and source.location != action.location:
                        error(epath, "source reveal/pickup must be local; delivery may occur elsewhere")
                    loc = tables["locations"].get(action.location)
                    if isinstance(effect, c1.RevealSource) and loc and loc.lighting == "dark":
                        if (not action.once or action.duration_rounds < 1
                                or not requires_light(action.requires, action.duration_rounds)):
                            error(epath, "dark visual discovery needs a once-only timed action and "
                                         "carried light for its duration")
                if isinstance(effect, c1.InspectCache):
                    cache = tables["caches"].get(effect.cache)
                    if cache and cache.location != action.location:
                        error(epath, "cache inspection must be local")
                    if (not action.once or action.duration_rounds < 1
                            or not requires_light(action.requires, action.duration_rounds)):
                        error(epath, "cache inspection needs a once-only timed action and carried "
                                     "light for its duration")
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
            speaker_at(scene.speaker, scene.location, path + ".speaker")
        for j, paragraph in enumerate(scene.paragraphs):
            text(paragraph, f"{path}.paragraphs[{j}]", {"narration", "dialogue", "message"}, scene.speaker)
        if not scene.paragraphs and not scene.actions:
            error(path, "a scene needs paragraphs or choices")
        if scene.on_talk and not scene.speaker:
            error(path + ".on_talk", "greeting transitions need a speaker")
        for j, effect in enumerate(scene.on_talk):
            if isinstance(effect, c1.Transition):
                quest = tables["quests"].get(effect.quest)
                if quest and set(effect.from_states) & set(quest.terminal):
                    error(f"{path}.on_talk[{j}]", "cannot transition from a terminal quest status")
        unique([t.quest for t in scene.on_talk if isinstance(t, c1.Transition)], path + ".on_talk")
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


def validate_devices(ir, tables, imports, error, text, ref, unique):
    """Traps, containers, shops and services: references, SRD registry, locality."""
    for i, trap in enumerate(ir.traps):
        path = f"$.traps[{i}]"
        expected = SRD_TRAPS.get(trap.srd_trap)
        if expected is None:
            continue  # Actual v5 registry checks run in _v5_checks, never as a v2 trap.
        if (trap.save.ability, trap.save.dc) != expected["save"]:
            error(path + ".save", f"{trap.srd_trap} save must be {expected['save']}")
        if (trap.damage.dice, trap.damage.die, trap.damage.damage_type) != expected["damage"]:
            error(path + ".damage", f"{trap.srd_trap} damage must be {expected['damage']}")
        condition = (trap.condition.condition, trap.condition.duration_rounds) if trap.condition else None
        if condition != expected["condition"]:
            error(path + ".condition", f"{trap.srd_trap} condition must be {expected['condition']}")
        tiers = [t.minimum_total for t in trap.discovery.tiers]
        if tiers != expected["tiers"]:
            error(path + ".discovery.tiers", f"{trap.srd_trap} discovery thresholds must be {expected['tiers']}")
        unique([t.id for t in trap.discovery.tiers], path + ".discovery.tiers")
        if expected["adaptation_required"] and not trap.adaptation:
            error(path + ".adaptation", "declare the exploration adaptation of this SRD trap")
        tier_ids = {t.id for t in trap.discovery.tiers}
        unique([m.id for m in trap.disarm], path + ".disarm")
        for j, method in enumerate(trap.disarm):
            if method.requires_tier not in tier_ids:
                error(f"{path}.disarm[{j}].requires_tier", "unknown discovery tier")
            if isinstance(method, c.ToolCheckDisarm) and method.dc != expected["tool_dc"]:
                error(f"{path}.disarm[{j}].dc", f"{trap.srd_trap} disarm DC must be {expected['tool_dc']}")
        if trap.warning and trap.warning.tier not in tier_ids:
            error(path + ".warning.tier", "unknown discovery tier")
        if trap.warning:
            text(trap.warning.text, path + ".warning.text", {"message"})
        text(trap.trigger_message, path + ".trigger_message", {"message"})
        if trap.name:
            text(trap.name, path + ".name", {"label"})
        if isinstance(trap.trigger, c.RouteTrigger):
            route = ref("routes", trap.trigger.route, path + ".trigger.route")
            if route and trap.location not in {route.start, route.end}:
                error(path + ".trigger.route", "a route trap must be at one end of its route")
            if trap.targets != "all_living_heroes":
                error(path + ".targets", "a crossing trap affects the whole crossing party")
        else:
            box = ref("containers", trap.trigger.container, path + ".trigger.container")
            if box and (box.trap != trap.id or box.location != trap.location):
                error(path + ".trigger.container", "a lock trap must be its container's declared trap")
            if trap.targets != "triggering_hero":
                error(path + ".targets", "a lock trap affects the hero who triggered it")
    for i, box in enumerate(ir.containers):
        path = f"$.containers[{i}]"
        text(box.name, path + ".name", {"label"})
        if box.trap:
            trap = ref("traps", box.trap, path + ".trap")
            if trap and not (isinstance(trap.trigger, c.LockTrigger) and trap.trigger.container == box.id):
                error(path + ".trap", "the container's trap must trigger on its lock")
        if box.lock.dc != 15:
            error(path + ".lock.dc", "Equipment → Lock: pick with a DC 15 check")
        if box.force.noise:
            enc = ref("encounters", box.force.noise.encounter, path + ".force.noise.encounter")
            if enc and box.location not in (set(enc.noise_locations) | ({enc.location} if any(obj.container == box.id for obj in ir.authored_objects) else set())):
                error(path + ".force.noise.encounter", "the encounter must list this location in noise_locations")
            text(box.force.noise.warning, path + ".force.noise.warning", {"message"})
    for i, shop in enumerate(ir.shops):
        path = f"$.shops[{i}]"
        keeper = ref("actors", shop.keeper, path + ".keeper")
        if keeper and keeper.location != shop.location:
            error(path + ".keeper", "the keeper is not at the shop")
        unique([row.item for row in shop.stock], path + ".stock")
        for j, row in enumerate(shop.stock):
            if row.item in BUNDLES:
                if row.name is None:
                    error(f"{path}.stock[{j}].name", "a bundle needs its reviewed name")
                else:
                    text(row.name, f"{path}.stock[{j}].name", {"label"})
            elif COST_CP.get(row.item) is None:
                error(f"{path}.stock[{j}].item", f"no SRD price for {row.item!r}")
            elif row.name is not None:
                error(f"{path}.stock[{j}].name", "equipment uses its engine name")
    for i, service in enumerate(ir.services):
        path = f"$.services[{i}]"
        users = [a for a in ir.actions for result in results(a) for e in result.effects
                 if isinstance(e, c.UseService) and e.service == service.id]
        if not users:
            error(path, "service is never offered by an action")


def _owner(ir, kind, key) -> str:
    for extension in ir.extends:
        rows = {"quests": [q.id for q in extension.quests],
                "campaign_facts": extension.campaign_facts}[kind]
        if key in rows:
            return extension.package
    return "another package"


def prerequisite_issues(ir: c.Candidate) -> list[str]:
    """Monotone relaxation over own state. Imported locations are reachable and
    imported quest statuses/campaign facts are assumed possible (the dependency
    owns them); composition cannot make an impossible own route possible."""
    imports = Imports(ir)
    locations = {ir.entry} | set(imports.locations)
    flags = {f.id: {f.initial} for f in ir.flags}
    quests = {q.id: {q.initial} for q in ir.quests}
    quests.update({key: set(row.states) for key, row in imports.quests.items()})
    facts: set[str] = set(imports.ordinary_facts)
    campaign_facts: set[str] = set(imports.facts)
    sources = {s.id: {"available" if s.initially_revealed else "hidden"} for s in ir.item_sources}
    encounters = {e.id: {"unresolved"} for e in ir.encounters}
    attempted: set[str] = set()
    caches: set[str] = set()
    started: set[str] = set()
    possible_actions: set[str] = set()
    disarmed: set[str] = set()
    found: set[tuple[str, str]] = set()
    opened: set[str] = set()
    taken: set[str] = set()
    noise = {box.id: box.force.noise.encounter for box in ir.containers if box.force.noise}
    spans = {span.id: {span.initial_phase} for span in ir.authored_spans}
    actor_states = {actor.id: {'alive'} for actor in ir.actors}
    actor_states.update({key: {'alive', 'dead', 'unconscious', 'departed'} for key in imports.actors})
    web_encounters = {row.id for row in ir.encounters if any(
        getattr(resolve_creature_v6(unit.creature), 'web', None) is not None for unit in row.combatants)}

    def possible(node):
        if isinstance(node, c8.ActionCompleted):
            return not node.value or node.action in possible_actions
        if isinstance(node, c8.ActorOutcome):
            return bool(actor_states[node.actor] & set(node.states))
        if isinstance(node, c8.ActorVisible | c8.VisualWitness):
            return True  # Same stated optimistic living-party/light relaxation.
        if isinstance(node, c8.RetainedWeb):
            return not node.value or node.encounter in started and node.encounter in web_encounters
        if isinstance(node, c8.TargetWebDestroyed):
            raise TypeError('Result-only selector cannot be a prerequisite')
        if isinstance(node, c1.Always | c1.Light | c6.ConfirmedPartyLevel):
            return True  # Existing stated optimistic light/party-level relaxation.
        if isinstance(node, c6.SpanPhase):
            return node.phase in spans[node.span]
        if isinstance(node, c1.All):
            return all(possible(v) for v in node.conditions)
        if isinstance(node, c1.AnyOf):
            return any(possible(v) for v in node.conditions)
        if isinstance(node, c1.Flag):
            return node.value in flags[node.flag]
        if isinstance(node, c1.QuestStatus):
            return bool(quests[node.quest] & set(node.states))
        if isinstance(node, c1.Facts):
            return len(facts & set(node.facts)) >= node.minimum
        if isinstance(node, c1.SourceState):
            return node.state in sources[node.source]
        if isinstance(node, c1.EncounterStatus):
            return node.state in encounters[node.encounter]
        if isinstance(node, c1.Attempted):
            return not node.value or node.attempt in attempted
        if isinstance(node, c1.CacheStatus):
            return not node.value or node.cache in caches
        if isinstance(node, c.CampaignFact):
            return not node.value or node.fact in campaign_facts
        if isinstance(node, c.PartyLevelBelow):
            return True
        if isinstance(node, c.TrapArmed):
            return node.value or node.trap in disarmed
        if isinstance(node, c.TrapFound):
            return not node.value or (node.trap, node.tier) in found
        if isinstance(node, c.ContainerOpen):
            return not node.value or node.container in opened
        if isinstance(node, c.ContainerTaken):
            return not node.value or node.container in taken
        raise TypeError(type(node))

    def intrinsic(result):
        for effect in result.effects:
            if isinstance(effect, c1.InspectCache):
                cache = next(row for row in ir.caches if row.id == effect.cache)
                if cache.container is not None and cache.container not in opened:
                    return False
            if isinstance(effect, c1.Transition) and not quests[effect.quest] & set(effect.from_states):
                return False
            if isinstance(effect, c1.TakeSource) and "available" not in sources[effect.source]:
                return False
            if isinstance(effect, c1.ConsumeSource) and "carried" not in sources[effect.source]:
                return False
        return True

    def size():
        return (len(locations) + len(facts) + len(campaign_facts) + len(attempted) + len(caches)
                + len(started) + len(possible_actions) + len(disarmed) + len(found) + len(opened)
                + len(taken) + sum(map(len, spans.values())) + sum(map(len, flags.values()))
                + sum(map(len, quests.values())) + sum(map(len, sources.values()))
                + sum(map(len, encounters.values())) + sum(map(len, actor_states.values())))

    while True:
        before = size()
        for edge in ir.routes:
            if possible(edge.requires) and {edge.start, edge.end} & locations:
                locations.update((edge.start, edge.end))
        for scene in ir.scenes:
            if scene.location in locations and possible(scene.requires):
                for effect in scene.on_talk:
                    if isinstance(effect, c1.Transition) and quests[effect.quest] & set(effect.from_states):
                        quests[effect.quest].add(effect.to_state)
        for document in ir.documents:
            if (document.study is not None and document.source in sources
                    and 'carried' in sources[document.source]
                    and possible(document.available_when)):
                facts.add(document.study.fact)
        for action in ir.actions:
            if action.location not in locations or not possible(action.requires):
                continue
            if action.trigger == "combat_resolved" and action.encounter not in started:
                continue
            for branch, result in enumerate(results(action)):
                if not intrinsic(result) or not _operation_possible(action, spans, sources):
                    continue
                possible_actions.add(action.id)
                if isinstance(action.resolution, c1.SkillCheck):
                    attempted.add(action.resolution.attempt)
                _intrinsic_domains(action, branch, spans, opened, started, flags, ir)
                for effect in result.effects:
                    if isinstance(effect, c1.SetFlag):
                        flags[effect.flag].add(effect.value)
                    elif isinstance(effect, c1.Learn):
                        facts.add(effect.fact)
                    elif isinstance(effect, c.SetCampaignFact):
                        campaign_facts.add(effect.fact)
                    elif isinstance(effect, c1.Transition):
                        quests[effect.quest].add(effect.to_state)
                    elif isinstance(effect, c1.RevealSource):
                        sources[effect.source].add("available")
                    elif isinstance(effect, c1.TakeSource):
                        sources[effect.source].add("carried")
                    elif isinstance(effect, c1.ConsumeSource):
                        sources[effect.source].add("consumed")
                    elif isinstance(effect, c1.StartEncounter):
                        started.add(effect.encounter)
                        _possible_alert(effect.encounter, flags, ir)
                    elif isinstance(effect, c1.ResolveEncounter):
                        encounters[effect.encounter].add(effect.method)
                    elif isinstance(effect, c1.InspectCache):
                        caches.add(effect.cache)
                    elif isinstance(effect, c.SearchTrap):
                        trap = next(t for t in ir.traps if t.id == effect.trap)
                        found.update((trap.id, tier.id) for tier in trap.discovery.tiers)
                    elif isinstance(effect, c.DisarmTrap):
                        disarmed.add(effect.trap)
                    elif isinstance(effect, c.PickLock | c.ForceContainer):
                        opened.add(effect.container)
                        if isinstance(effect, c.ForceContainer) and effect.container in noise:
                            started.add(noise[effect.container])
                            _possible_alert(noise[effect.container], flags, ir)
                    elif isinstance(effect, c.TakeContainer):
                        taken.add(effect.container)
        for row in ir.encounters:
            if row.id in started:
                for unit in row.combatants:
                    actor_states[unit.actor].update({'dead', 'unconscious'})
            if 'departed' in encounters[row.id]:
                for unit in row.combatants:
                    actor_states[unit.actor].add('departed')
        if size() == before:
            break
    errors = []
    for i, quest in enumerate(ir.quests):
        for status in quest.required_success:
            if status not in quests[quest.id]:
                errors.append(f"$.quests[{i}].required_success: {status!r} is unreachable even under "
                              "relaxed prerequisites (missing producer/circular gate)")
    return errors


def _presentation_checks(ir: c3.Candidate, catalog) -> None:
    # v3 subclasses retain every v2 ownership, source, text and rule check.
    # TrapStatus is deliberately limited to result messages, outside the
    # conservative prerequisite solver's input language.
    issues = []
    documents = {row.id: row for row in ir.documents}
    traps = {row.id for row in ir.traps}
    flags = {row.id: row for row in ir.flags}
    assets = {row.id: row for row in catalog.assets}
    greeting_flags = []
    for path, node in walk(ir):
        if isinstance(node, c3.TrapStatus) and node.trap not in traps:
            issues.append(f"{path}.trap: unknown trap {node.trap}")
    for i, action in enumerate(ir.actions):
        nav = action.navigation
        if nav is None:
            continue
        if (action.trigger != "player" or action.duration_rounds or action.once
                or action.confirmation or not isinstance(action.resolution, c3.Fixed)
                or action.resolution.result.effects or action.resolution.result.messages):
            issues.append(f"$.actions[{i}].navigation: requires a free repeatable presentation action")
        if isinstance(nav, c3.OpenDocument):
            doc = documents.get(nav.document)
            if doc is None or (not doc.portable and doc.location != action.location):
                issues.append(f"$.actions[{i}].navigation: unknown or inaccessible document")
    for i, scene in enumerate(ir.scenes):
        greeting = scene.greeting
        if greeting is None:
            continue
        greeting_flags.append(greeting.seen_flag)
        flag = flags.get(greeting.seen_flag)
        if flag is None or flag.initial:
            issues.append(f"$.scenes[{i}].greeting: requires an own initially false flag")
        asset = assets.get(greeting.text.text_id)
        if (scene.speaker is None or asset is None or asset.kind != "dialogue"
                or asset.speaker != scene.speaker):
            issues.append(f"$.scenes[{i}].greeting: requires reviewed dialogue for this speaker")
    if len(greeting_flags) != len(set(greeting_flags)):
        issues.append("$.scenes: greeting flags must be unique")
    # These flags belong solely to the once-only presentation consumer. This
    # prevents undeclared gameplay producers and keeps v2 reachability sound.
    for path, node in walk(ir):
        if isinstance(node, c.Flag | c.SetFlag) and node.flag in greeting_flags:
            issues.append(f"{path}: greeting flags cannot be read or written by authored logic")
    if issues:
        raise CandidateError(issues)


def _trap_action_locations(trap, routes, action):
    """Actual route-end access; mirrors also receive their full equality check."""
    places = {trap.location}
    if (isinstance(trap.trigger, c.RouteTrigger)
            and trap.access == 'route_ends'
            and (trap.srd_trap in V5_TRAPS or action.mirror_of is not None)):
        route = routes.get(trap.trigger.route)
        if route is not None:
            places.update((route.start, route.end))
    return places


def _required(node, cls, key, expected):
    """Prove a typed prerequisite in every disjunct; never rewrite its node."""
    if isinstance(node, c1.All):
        return any(_required(child, cls, key, expected) for child in node.conditions)
    if isinstance(node, c1.AnyOf):
        return all(_required(child, cls, key, expected) for child in node.conditions)
    return isinstance(node, cls) and all(getattr(node, field) == value for field, value in {key: expected[0], **expected[1]}.items())


def _v7_checks(ir, catalog):
    """Only these precisely typed policies replace terminal-only/check-start policy."""
    issues = []
    quests = {row.id: row for row in ir.quests}
    encounters = {row.id: row for row in ir.encounters}
    flags = {row.id: row for row in ir.flags}
    locations = {row.id: row for row in ir.locations}
    latches = {}
    greetings = {scene.greeting.seen_flag for scene in ir.scenes if scene.greeting is not None}
    for index, encounter in enumerate(ir.encounters):
        flag = encounter.alerted_flag
        if flag is None:
            continue
        where = f'$.encounters[{index}].alerted_flag'
        if flag not in flags or flags[flag].initial:
            issues.append(f'{where}: alert latch requires an own initially-false flag')
        if flag in latches:
            issues.append(f'{where}: an alert latch belongs to one encounter only')
        if flag in greetings:
            issues.append(f'{where}: engine-owned alert latch cannot be a greeting flag')
        latches[flag] = encounter.id
    for where, node in walk(ir):
        if isinstance(node, c1.SetFlag) and node.flag in latches:
            issues.append(f'{where}: engine-owned alert latch cannot be written by an authored SetFlag')
    milestones = set()
    for index, event in enumerate(ir.rewards):
        if event.quest is None:
            continue
        statuses = [variant.quest_status for variant in event.variants]
        if any(status is None for status in statuses) and not all(status is None for status in statuses):
            issues.append(f'$.rewards[{index}].variants: cannot mix milestone and terminal settlement variants')
        if all(status is None for status in statuses):
            milestones.add(event.id)
            if event.quest not in quests:
                issues.append(f'$.rewards[{index}].quest: milestone requires an own quest owner')
            if event.consumes_source is not None:
                issues.append(f'$.rewards[{index}].consumes_source: status-preserving milestone cannot declare delivery consumption')
    for index, action in enumerate(ir.actions):
        where = f'$.actions[{index}]'
        for result in results(action):
            claims = [effect for effect in result.effects if isinstance(effect, c1.Reward) and effect.event in milestones]
            for claim in claims:
                event = next(row for row in ir.rewards if row.id == claim.event)
                if any(isinstance(effect, c1.Transition) and effect.quest == event.quest for effect in result.effects):
                    issues.append(f'{where}.resolution: milestone claim must preserve its owner quest status')
        resolution = action.resolution
        if not isinstance(resolution, c7.EncounterCheck):
            continue
        encounter = encounters.get(resolution.failure_encounter)
        if encounter is None or action.location != encounter.location:
            issues.append(f'{where}.resolution.failure_encounter: must name an own local encounter')
        if (action.trigger != 'player' or action.confirmation is None or action.duration_rounds < 1
                or action.navigation is not None or action.mirror_of is not None):
            issues.append(f'{where}: encounter check requires a confirmed timed local player action without navigation/mirror')
        if not _required(action.requires, c1.EncounterStatus, 'encounter',
                (resolution.failure_encounter, {'state': 'unresolved'})):
            issues.append(f'{where}.requires: encounter check must require its unresolved failure encounter in every alternative')
        if encounter is not None and encounter.alerted_flag is not None and not _required(action.requires,
                c1.Flag, 'flag', (encounter.alerted_flag, {'value': False})):
            issues.append(f'{where}.requires: encounter check must require its alert latch false in every alternative')
        location = locations.get(action.location)
        if location is not None and location.lighting == 'dark' and not requires_light(action.requires, action.duration_rounds):
            issues.append(f'{where}.requires: dark timed encounter check needs carried light for its whole duration')
        effects = resolution.success.effects
        if (len(effects) != 1 or not isinstance(effects[0], c1.ResolveEncounter)
                or effects[0].encounter != resolution.failure_encounter or effects[0].method != 'peaceful'):
            issues.append(f'{where}.resolution.success: encounter check success must solely resolve its own encounter peacefully')
        if resolution.failure.effects:
            issues.append(f'{where}.resolution.failure: encounter check failure effects must be empty; the typed consumer owns combat entry')
    for scene in ir.scenes:
        if scene.mirror_of is None:
            mirrored = {action.id for action in ir.actions if action.mirror_of is not None}
            if set(scene.actions) & mirrored:
                issues.append(f'$.scenes[{scene.id}].actions: own scene cannot reference a mirror action')
    if issues:
        raise CandidateError(issues)


def _possible_alert(encounter_id, flags, ir):
    encounter = next(row for row in ir.encounters if row.id == encounter_id)
    latch = encounter.alerted_flag
    if latch is not None:
        flags[latch].add(True)


def _operation_possible(action, spans, sources):
    resolution = action.resolution
    if not isinstance(resolution, c6.HeroOperation):
        return True
    operation = resolution.operation
    if isinstance(operation, c6.AttemptRepair):
        return 'prepared' in spans[operation.span]
    if isinstance(operation, c6.PrepareRepairRetry):
        return 'needs_preparation' in spans[operation.span]
    if isinstance(operation, c6.UnlockContainer):
        return 'carried' in sources[operation.key_source]
    return True  # Explicit legacy optimism about eligible personal resources/attacks.


def _intrinsic_domains(action, branch, spans, opened, started, flags, ir):
    """Actual typed operation consequences in the stated monotone relaxation."""
    resolution = action.resolution
    if isinstance(resolution, c7.EncounterCheck) and branch == 1:
        started.add(resolution.failure_encounter)
        _possible_alert(resolution.failure_encounter, flags, ir)
    if not isinstance(resolution, c6.HeroOperation):
        return
    operation = resolution.operation
    if isinstance(operation, c6.AttemptRepair):
        spans[operation.span].add('repaired' if branch == 0 else 'needs_preparation')
    elif isinstance(operation, c6.PrepareRepairRetry) and branch == 0:
        spans[operation.span].add('prepared')
    elif isinstance(operation, c6.UnlockContainer) and branch == 0:
        opened.add(operation.container)
    elif isinstance(operation, c6.DamageAuthoredObject):
        obj = next(row for row in ir.authored_objects if row.id == operation.object)
        if branch == 0:
            opened.add(obj.container)
        started.add(obj.noise_encounter)
        _possible_alert(obj.noise_encounter, flags, ir)


def validate_candidate_v8(ir: c8.Candidate, catalog: TextCatalog) -> None:
    """Static authoring only; inspect the actual IR, not a legacy stand-in."""
    if not isinstance(ir, c8.Candidate):
        raise TypeError('Actual strict candidate8 is required')
    check_measured_declarations_v8(ir)
    _v8_checks(ir, catalog)
    _definition_checks(ir, catalog)
    _v7_checks(ir, catalog)
    _base_checks(ir, catalog)
    _presentation_checks(ir, catalog)
    _mirror_checks(ir, catalog)
    _v5_checks(ir, catalog)

def _mirror_checks(ir: c4.Candidate, catalog) -> None:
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
        if trap.access == "route_ends" and not isinstance(trap.trigger, c.RouteTrigger):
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
        effects = [] if not isinstance(base.resolution, c.Fixed) else base.resolution.result.effects
        targets = {e.trap for e in effects if isinstance(e, c.SearchTrap | c.DisarmTrap)}
        trap = traps.get(next(iter(targets))) if len(targets) == 1 else None
        if (trap is None or not effects or len(targets) != 1
                or not all(isinstance(e, c.SearchTrap | c.DisarmTrap) for e in effects)):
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
            continue  # _v7_checks rejects own scenes naming mirror actions directly.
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

def _v5_trap_issues(ir: c5.Candidate, catalog) -> list[str]:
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
                    or any(isinstance(m, c5.NoItemDisarm) for m in trap.disarm)):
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

def _v5_checks(ir: c5.Candidate, catalog) -> None:
    issues = _v5_trap_issues(ir, catalog)
    if issues:
        raise CandidateError(issues)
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
        for j, result in enumerate(results(action)):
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

def _definition_checks(ir: c6.Candidate, catalog) -> None:
    """Static contract checks only; load/admit separately proves consumer bindings."""
    issues = []
    tables = ('personal_supplies', 'authored_spans', 'authored_objects')
    old_ids = {row.id for table in (*TABLES, 'imported_descriptions') for row in getattr(ir, table)}
    imported_locations = {row.id for extension in ir.extends for row in extension.locations}
    locations = {row.id for row in ir.locations} | imported_locations
    own_locations = {row.id for row in ir.locations}
    sources = {row.id for row in ir.sources}
    supplies = {row.id: row for row in ir.personal_supplies}
    spans = {row.id: row for row in ir.authored_spans}
    objects = {row.id: row for row in ir.authored_objects}
    containers = {row.id: row for row in ir.containers}
    encounters = {row.id: row for row in ir.encounters}
    items = {row.id: row for row in ir.items}
    item_sources = {row.id: row for row in ir.item_sources}
    new_ids = [row.id for table in tables for row in getattr(ir, table)]
    if len(new_ids) != len(set(new_ids)) or set(new_ids) & old_ids:
        issues.append('$.v6_tables: IDs must be unique across all declared tables')
    object_containers = [row.container for row in ir.authored_objects]
    if len(object_containers) != len(set(object_containers)):
        issues.append('$.authored_objects: one actual container may have only one HP-owned object definition')
    for table in tables:
        for index, row in enumerate(getattr(ir, table)):
            for evidence in row.evidence:
                if evidence.source not in sources:
                    issues.append(f'$.{table}[{index}].evidence: unknown input source')
    for index, supply in enumerate(ir.personal_supplies):
        if supply.location not in locations:
            issues.append(f'$.personal_supplies[{index}].location: unknown own/imported location')
    for index, span in enumerate(ir.authored_spans):
        if (len(set(span.endpoints)) != 2 or not set(span.endpoints) <= own_locations
                or len(set(span.detour_locations)) != 2 or not set(span.detour_locations) <= own_locations):
            issues.append(f'$.authored_spans[{index}]: distinct endpoints/detour locations must be owned')
        route_edges = [{route.start, route.end} for route in ir.routes]
        if set(span.endpoints) not in route_edges:
            issues.append(f'$.authored_spans[{index}]: no declared route crosses these endpoints')
    for index, obj in enumerate(ir.authored_objects):
        container, noise = containers.get(obj.container), encounters.get(obj.noise_encounter)
        if (obj.location not in own_locations or container is None or container.location != obj.location
                or noise is None or obj.location not in {noise.location, *noise.noise_locations}):
            issues.append(f'$.authored_objects[{index}]: object/container/noise must resolve at the actual location')
        key = item_sources.get(obj.key_source)
        if obj.key_item not in items or key is None or key.item != obj.key_item:
            issues.append(f'$.authored_objects[{index}].key_source: must contain the actual required declared key item')
        if container is not None:
            if container.contents_policy != 'take_action':
                issues.append(f'$.authored_objects[{index}].container: opening must leave contents for separate optional collection')
            if container.force.noise is None or container.force.noise.encounter != obj.noise_encounter:
                issues.append(f'$.authored_objects[{index}].noise_encounter: actual previewed container noise must match')
        if Counter(obj.immunities) != Counter(('poison', 'psychic')):
            issues.append(f'$.authored_objects[{index}].immunities: exact object immunities required')
    for index, encounter in enumerate(ir.encounters):
        issues.extend(geometry_issues(encounter, f'$.encounters[{index}]'))
    for index, row in enumerate(ir.imported_descriptions):
        for variant_index, variant in enumerate(row.variants):
            issues.extend(new_own_state_issues(variant.when, set(spans),
                f'$.imported_descriptions[{index}].variants[{variant_index}].when'))
    for index, location in enumerate(ir.locations):
        if location.rest is not None and location.rest.requires is not None:
            issues.extend(new_own_state_issues(location.rest.requires, set(spans),
                f'$.locations[{index}].rest.requires'))
    for path, node in walk(ir):
        if isinstance(node, c6.SpanPhase) and node.span not in spans:
            issues.append(f'{path}.span: unknown declared span')
        if isinstance(node, c.ForceContainer) and node.container in object_containers:
            issues.append(f'{path}: an HP-owned object cannot use the legacy no-roll force operation')
    for index, action in enumerate(ir.actions):
        if not isinstance(action.resolution, c6.HeroOperation):
            continue
        where, operation = f'$.actions[{index}]', action.resolution.operation
        if action.duration_rounds or action.trigger != 'player' or action.mirror_of is not None or action.navigation is not None:
            issues.append(f'{where}: a real HeroOperation owns settlement/time and cannot be mirrored, navigated or triggered by combat completion')
        if action.once and not isinstance(operation, c6.UnlockContainer | c6.SurveyDetour):
            issues.append(f'{where}.once: real purchases, prepared retries and actual attack/approach rounds cannot be globally once-only')
        if isinstance(operation, c6.PurchasePersonalSupply):
            row = supplies.get(operation.supply)
            if row is None or row.location != action.location:
                issues.append(f'{where}: unknown supply or wrong purchase location')
        elif isinstance(operation, c6.ScoutSpan | c6.AttemptRepair | c6.PrepareRepairRetry | c6.SurveyDetour):
            row = spans.get(operation.span)
            allowed = row.detour_locations if row and isinstance(operation, c6.SurveyDetour) else row.endpoints if row else []
            if row is None or action.location not in allowed:
                issues.append(f'{where}: unknown span or operation at the wrong endpoint/detour')
        elif isinstance(operation, c6.UnlockContainer):
            row = containers.get(operation.container)
            key = item_sources.get(operation.key_source)
            bound_objects = [obj for obj in ir.authored_objects if obj.container == operation.container]
            if (row is None or row.location != action.location or key is None or len(bound_objects) != 1
                    or bound_objects[0].key_source != operation.key_source):
                issues.append(f'{where}: unknown container/key source or wrong unlock location')
        elif isinstance(operation, c6.DamageAuthoredObject):
            row = objects.get(operation.object)
            if row is None or row.location != action.location:
                issues.append(f'{where}: unknown authored object or wrong damage location')
        elif isinstance(operation, c6.FreeRetainedWeb | c6.ApproachRetainedWeb):
            row = encounters.get(operation.encounter)
            if (row is None or row.location != action.location
                    or not any(getattr(resolve_creature_v6(unit.creature), 'web', None) is not None for unit in row.combatants)):
                issues.append(f'{where}: retained Web operation requires its actual Web-producing encounter location')
    if issues:
        raise CandidateError(issues)


def check_measured_declarations_v8(ir):
    """Check a native package's own physical metadata before any flattening.

    Empty tables retain pre-declaration candidate8 behavior. Once declarations
    are present, imported locations, encounters and objects cannot fill gaps.
    This static check never admits a live scene or creates runtime positions.
    """
    if not isinstance(ir, c8.Candidate):
        raise TypeError('Actual strict candidate8 required for measured declarations')
    if type(ir.object_placements) is not list or type(ir.measured_scenes) is not list:
        raise CandidateError(['$.measured_scenes/$.object_placements: require actual declaration lists'])
    if not (ir.object_placements or ir.measured_scenes):
        return
    from adventure.botanical_scene_declarations import scene_declaration_issues

    issues = scene_declaration_issues(
        scenes=ir.measured_scenes, placements=ir.object_placements,
        locations=ir.locations, encounters=ir.encounters,
        authored_objects=ir.authored_objects,
    )
    if issues:
        raise CandidateError(issues)
