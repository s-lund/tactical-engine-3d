"""Standalone semantic checks for candidate v2 packages, with conservative reachability.

A v2 package may reference an earlier pinned package only through its declared
`extends` imports; composition (adventure/composition.py) later proves those
imports against the actual pinned dependency. Writes are always package-local.
Like v1, this is authoring validation, not execution or full solvability.
The frozen v1 validator is reused only for its unchanged helpers.
"""
from __future__ import annotations

from collections import Counter
from pathlib import PurePosixPath

from adventure import candidate as c1
from adventure import candidate_v2 as c
from adventure.candidate_validation import CREATURE_VARIANTS, CandidateError, requires_light, walk
from adventure.srd_ref import resolve_creature
from adventure.text_assets import TextCatalog
from deployment import deployment_origin, deployment_tiles
from srd.checks import SKILL_ABILITY
from srd.monsters import BLOCKS
from srd.prices import BUNDLES, COST_CP
import gear

TABLES = ("sources", "campaign_facts", "sites", "locations", "routes", "actors", "quests", "flags",
          "facts", "items", "item_sources", "caches", "rewards", "encounters", "traps", "containers",
          "shops", "services", "actions", "scenes", "obstacles", "documents", "assets")

# Reviewed SRD 5.2 trap definitions (Gameplay Toolbox → Traps, rules/SRD_CC_v5.2.pdf).
# A v2 trap must match its entry exactly; `adaptation` records the declared
# exploration adaptations (turn-based reset and cone geometry are not simulated).
SRD_TRAPS = {
    "Fire-Casting Statue": dict(
        page=199, severity="Deadly Trap (Levels 1-4)", save=("dexterity", 15), damage=(2, 10, "fire"),
        condition=None, tiers=[10, 15], tool_dc=None,
        adaptation_required=True),
    "Poisoned Needle": dict(
        page=200, severity="Nuisance Trap (Levels 1-4)", save=("constitution", 11), damage=(1, 10, "poison"),
        condition=("poisoned", 600), tiers=[15], tool_dc=15,
        adaptation_required=True),
}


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

    def all_ids(self):
        return [*self.sites, *self.locations, *self.actors, *self.quests, *self.facts]


def validate_candidate_v2(ir: c.Candidate, catalog: TextCatalog) -> None:
    issues: list[str] = []

    def error(path, message):
        issues.append(f"{path}: {message}")

    imports = Imports(ir)
    tables = {}
    declared = {}
    for field in TABLES:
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
               [r.id for r in extension.quests], extension.campaign_facts]
        for values in ids:
            if len(values) != len(set(values)):
                error(path, "duplicate imported IDs")
        for quest in extension.quests:
            if len(quest.states) != len(set(quest.states)):
                error(path + ".quests", f"duplicate imported states for {quest.id}")
        for loc in extension.locations:
            if loc.site not in extension.sites:
                error(path + ".locations", f"imported location {loc.id} names an unimported site")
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
                ref("facts", fact, path + ".facts")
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
        ref("actors", quest.giver, path + ".giver")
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
                    if variant.quest_status not in quest.terminal:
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
                    resolve_creature(unit.creature.srd_ref)
                except ValueError:
                    error(upath + ".creature.srd_ref",
                          f"unresolved exact SRD reference {unit.creature.srd_ref!r}")
                block = BLOCKS.get(unit.creature.srd_ref)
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
                        if variant and not any(isinstance(e, c1.Transition) and e.quest == event.quest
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
                    if trap and trap.location != action.location:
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
            quest = tables["quests"].get(effect.quest)
            if quest and set(effect.from_states) & set(quest.terminal):
                error(f"{path}.on_talk[{j}]", "cannot transition from a terminal quest status")
        unique([t.quest for t in scene.on_talk], path + ".on_talk")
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
        expected = SRD_TRAPS[trap.srd_trap]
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
            if enc and box.location not in enc.noise_locations:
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
    facts: set[str] = set()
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

    def possible(node):
        if isinstance(node, c1.Always | c1.Light):
            return True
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
                + len(taken) + sum(map(len, flags.values()))
                + sum(map(len, quests.values())) + sum(map(len, sources.values()))
                + sum(map(len, encounters.values())))

    while True:
        before = size()
        for edge in ir.routes:
            if possible(edge.requires) and {edge.start, edge.end} & locations:
                locations.update((edge.start, edge.end))
        for scene in ir.scenes:
            if scene.location in locations and possible(scene.requires):
                for effect in scene.on_talk:
                    if quests[effect.quest] & set(effect.from_states):
                        quests[effect.quest].add(effect.to_state)
        for action in ir.actions:
            if action.location not in locations or not possible(action.requires):
                continue
            if action.trigger == "combat_resolved" and action.encounter not in started:
                continue
            for result in results(action):
                if not intrinsic(result):
                    continue
                possible_actions.add(action.id)
                if isinstance(action.resolution, c1.SkillCheck):
                    attempted.add(action.resolution.attempt)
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
                    elif isinstance(effect, c.TakeContainer):
                        taken.add(effect.container)
        if size() == before:
            break
    errors = []
    for i, quest in enumerate(ir.quests):
        for status in quest.required_success:
            if status not in quests[quest.id]:
                errors.append(f"$.quests[{i}].required_success: {status!r} is unreachable even under "
                              "relaxed prerequisites (missing producer/circular gate)")
    return errors
