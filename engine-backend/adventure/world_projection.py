"""Read-only view projection for WorldSession.

Separates presentation and legal-action projection from world state mutations.
All functions in this module are pure reads over a WorldSession and must never
mutate world state, spend resources, or advance RNG.
"""

from __future__ import annotations

from contextlib import contextmanager
from copy import deepcopy
from typing import TYPE_CHECKING

from adventure.ir import DialogueNode
from adventure.resources import ROUNDS_PER_HOUR
from adventure.site_map import build_site_map
from models import (
    AcceptDefeatOffer,
    DialogueOptionView,
    DialogueView,
    GameState,
    InventoryItemView,
    PartyMemberView,
    QuestObjectiveView,
    QuestView,
    SiteMapView,
    StashView,
    Unit,
    WorldActionView,
    WorldExitView,
    WorldView,
)

if TYPE_CHECKING:
    from adventure.world import WorldSession


_DIALOGUE_LABELS: dict[str, str] = {
    "opt.offer_food": "Offer food",
    "opt.promise_escort": "Promise to escort her out",
    "opt.threaten": "Threaten her",
    "opt.leave": "Leave her",
}

_INTENT_LINE: dict[str, str] = {
    "frightened_plea": (
        "Wren is wedged behind the gear housing, ankle bent the wrong way. "
        "She holds a knife she does not know how to use."
    ),
    "shares_knowledge": "She talks, fast, in exchange for the deal.",
    "refuses": "She turns her face to the housing and will not speak.",
}


def _read_resource_units(world: WorldSession) -> dict[str, Unit]:
    """Return durable party resource units for projection without mutating world state."""
    units = world.party_combatants
    if all(slot.id in units for slot in world.party_slots):
        needs_hp_overlay = any(
            slot.id in world.party_hp
            and (units[slot.id].hp, units[slot.id].hp_max) != world.party_hp[slot.id]
            for slot in world.party_slots
        )
        if not needs_hp_overlay:
            return units
        projected: dict[str, Unit] = {}
        for unit_id, unit in units.items():
            hp_pair = world.party_hp.get(unit_id)
            if hp_pair is not None and (unit.hp, unit.hp_max) != hp_pair:
                projected[unit_id] = unit.model_copy(
                    update={"hp": hp_pair[0], "hp_max": hp_pair[1]}
                )
            else:
                projected[unit_id] = unit
        return projected
    fresh = world._fresh_party()
    projected = {}
    for slot in world.party_slots:
        unit = units.get(slot.id) or fresh.get(slot.id)
        if unit is None:
            continue
        hp_pair = world.party_hp.get(slot.id)
        if hp_pair is not None and (unit.hp, unit.hp_max) != hp_pair:
            unit = unit.model_copy(update={"hp": hp_pair[0], "hp_max": hp_pair[1]})
        projected[slot.id] = unit
    return projected


@contextmanager
def _projection_guard(world: WorldSession):
    """Isolate mutable world containers so nested mixin reads cannot mutate state during projection."""
    if getattr(world, "_projecting", False):
        yield
        return
    saved_equipment_state = world.equipment_state
    saved_utility_prompt = world._utility_prompt
    saved_party_slots = world.party_slots
    saved_party_combatants = world.party_combatants
    saved_reaction_state = getattr(world, "reaction_state", None)
    world._projecting = True
    try:
        world.equipment_state = deepcopy(saved_equipment_state)
        world._utility_prompt = (
            deepcopy(saved_utility_prompt) if saved_utility_prompt is not None else None
        )
        world.party_slots = [slot.model_copy(deep=True) for slot in saved_party_slots]
        world.party_combatants = {
            uid: unit.model_copy(deep=True) for uid, unit in saved_party_combatants.items()
        }
        if saved_reaction_state is not None:
            world.reaction_state = deepcopy(saved_reaction_state)
        yield
    finally:
        world.equipment_state = saved_equipment_state
        world._utility_prompt = saved_utility_prompt
        world.party_slots = saved_party_slots
        world.party_combatants = saved_party_combatants
        if saved_reaction_state is not None:
            world.reaction_state = saved_reaction_state
        world._projecting = False


def project_state(world: WorldSession) -> GameState:
    """Build the full read-only GameState projection for a WorldSession."""
    with _projection_guard(world):
        state = world.game.to_state()
        state.mode = world.mode
        state.world = project_world_view(world)
        if world.mode == "combat" and state.world.encounter_id:
            from adventure.arena import project_scenery

            encounter = next((e for e in world.ir.encounters if e.id == state.world.encounter_id), None)
            if encounter is not None:
                project_scenery(state, world.game, world.ir.adventure.id, encounter)
        resource_units = _read_resource_units(world)
        state.advancement = [
            project_advancement_view(world, unit) for unit in resource_units.values()
        ]
        if world.can_accept_defeat():
            state.accept_defeat = AcceptDefeatOffer(
                label="Accept defeat…",
                confirmation=(
                    "Accept defeat? This fight ends as a loss, and the party returns "
                    "to where it stood before the fight began. Everything since then is undone."
                ),
            )
        if world.mode == "explore":
            state.show_deployment_zone = False
            state.reachable_tiles = []
            state.strike_tiles = []
            state.attackable_unit_ids = []
            state.party = project_party_members(world)
            from srd.spell_access import pending_view

            state.spell_choices = [
                view
                for unit in resource_units.values()
                if (view := pending_view(unit)) is not None
            ]
        return state


def project_party_members(world: WorldSession) -> list[PartyMemberView]:
    """Explore has no grid units; HP still lives on the world party bag."""
    from character_art import effective_unit_portrait

    members: list[PartyMemberView] = []
    for slot in world.party_slots:
        hp, hp_max = world.party_hp[slot.id]
        unit = world.party_combatants.get(slot.id)
        if unit is not None:
            portrait = effective_unit_portrait(unit)
        else:
            portrait = slot.record.portrait if slot.record is not None else None
        members.append(
            PartyMemberView(
                id=slot.id,
                name=slot.name,
                kind=slot.kind,
                portrait=portrait,
                hp=hp,
                hp_max=hp_max,
                downed=hp <= 0,
            )
        )
    return members


def project_failure_reason(world: WorldSession) -> str:
    if "flag.party_wiped" in world.flags:
        return "The party is wiped."
    if "flag.too_late" in world.flags:
        return "The digging ran out of time."
    return "The quest has failed."


def project_rest_action(world: WorldSession) -> list[WorldActionView]:
    loc = world._location()
    if not loc.rest_allowed or world.mode != "explore":
        return []
    hours = world._rest_duration() / ROUNDS_PER_HOUR
    cost = f"{loc.rest_cost_gp} gp" if loc.rest_cost_gp else "free"
    reason = None
    if world.currency < loc.rest_cost_gp:
        reason = f"Need {loc.rest_cost_gp} gp"
    elif any(
        {"searing_smite", "acid_arrow"} & set(u.conditions)
        for u in _read_resource_units(world).values()
    ):
        reason = "Ongoing damage prevents resting."
    label = f"Long rest ({hours:g} hours, {cost})"
    if world.last_rest_round is not None and hours > max(8, loc.rest_hours):
        label = f"Wait and rest ({hours:.1f} hours, {cost})"
    service = next(
        (s for s in world.ir.services if s.effect == "long_rest" and s.provider == loc.id),
        None,
    )
    action_id = f"service:{service.id}" if service else "rest:long"
    return [
        WorldActionView(
            id=action_id,
            label=label,
            verb="service",
            enabled=reason is None,
            reason=reason,
        )
    ]


def project_short_rest_actions(world: WorldSession) -> list[WorldActionView]:
    with _projection_guard(world):
        return _project_short_rest_actions_inner(world)


def _project_short_rest_actions_inner(world: WorldSession) -> list[WorldActionView]:
    rope_trick = world._w4_rope_trick_active_here()
    if world.mode != "explore" or (
        not world._location().rest_allowed
        and rope_trick is None
        and not world.short_rest_unit_ids
    ):
        return []
    units = _read_resource_units(world)
    reason = None
    if any({"searing_smite", "acid_arrow"} & set(u.conditions) for u in units.values()):
        reason = "Ongoing damage prevents resting."
    elif any(u.wild_shape_backup for u in units.values()):
        reason = "Return to normal form before resting."
    if not world.short_rest_unit_ids:
        start_label = (
            "Short rest (1 hour)"
            if world._location().rest_allowed
            else "Short rest inside Rope Trick (1 hour)"
        )
        rest_actions = [
            WorldActionView(
                id="short-rest:start",
                label=start_label,
                verb="service",
                enabled=reason is None,
                reason=reason,
            )
        ]
        # Spell Descriptions → Prayer of Healing p155, rules/SRD_CC_v5.2.pdf.
        from srd.abilities import granted_ability_ids_for
        from srd.c5_slots import available_ranks

        eligible_prayer = [
            u
            for u in units.values()
            if u.hp > 0 and not u.dead and not u.feature_uses.get("prayer_of_healing_rested", 0)
        ]
        for caster in units.values():
            if caster.hp <= 0 or caster.dead or caster.wild_shape_backup:
                continue
            if "prayer_of_healing" not in granted_ability_ids_for(caster):
                continue
            from srd.w7_equipment import UNTRAINED_ARMOR_CAST_REASON, unit_untrained_armor

            for rank in available_ranks(caster, 2, ability_id="prayer_of_healing"):
                prayer_reason = reason or (
                    UNTRAINED_ARMOR_CAST_REASON
                    if unit_untrained_armor(caster)
                    else (
                        "All living party members already benefited from Prayer of Healing since their last Long Rest."
                        if not eligible_prayer
                        else None
                    )
                )
                rest_actions.append(
                    WorldActionView(
                        id=f"short-rest:prayer_of_healing:{caster.id}:{rank}",
                        label=f"{caster.name}: Prayer of Healing (L{rank} slot, 10 min — Short Rest + {rank}d8 HP)",
                        verb="service",
                        enabled=prayer_reason is None,
                        reason=prayer_reason,
                    )
                )
        return rest_actions
    actions = [WorldActionView(id="short-rest:finish", label="Finish resting", verb="service")]
    for unit_id in world.short_rest_unit_ids:
        unit = units.get(unit_id)
        if unit is not None:
            from adventure.resources import arcane_recovery_options_l3

            for first, second, third in arcane_recovery_options_l3(unit):
                labels = ([f"{first} level-1 slot" + ("s" if first > 1 else "")] if first else [])
                labels += ([f"{second} level-2 slot" + ("s" if second > 1 else "")] if second else [])
                labels += ([f"{third} level-3 slot" + ("s" if third > 1 else "")] if third else [])
                suffix = f"{first}:{second}:{third}" if third else f"{first}:{second}"
                actions.append(
                    WorldActionView(
                        id=f"short-rest:arcane:{unit.id}:{suffix}",
                        label=f"{unit.name}: Arcane Recovery — " + " and ".join(labels),
                        verb="service",
                    )
                )
            from srd.c5_sorcerer import restoration_max

            for amount in range(1, restoration_max(unit) + 1):
                label = f"{unit.name}: Sorcerous Restoration — regain {amount} Sorcery Point" + (
                    "s" if amount != 1 else ""
                )
                actions.append(
                    WorldActionView(
                        id=f"short-rest:restoration:{unit.id}:{amount}",
                        label=label,
                        verb="service",
                    )
                )
        from srd.spells_l4_l6.magic_jar import other_body
        if (unit is None or unit.hp <= 0 or unit.hp >= unit.hp_max or unit.hit_dice_spent >= unit.class_level
                or other_body(unit)):
            continue
        from adventure.progression import hit_die_for

        remaining = unit.class_level - unit.hit_dice_spent
        actions.append(
            WorldActionView(
                id=f"short-rest:die:{unit.id}",
                label=f"{unit.name}: spend Hit Point Die (d{hit_die_for(unit.kind, unit.class_kit)}, {remaining} left; HP {unit.hp}/{unit.hp_max})",
                verb="service",
            )
        )
    return actions


def project_advancement_view(world: WorldSession, unit: Unit):
    from adventure.advancement import preview
    from adventure.progression import MAX_ADVANCEMENT_LEVEL

    xp = world.hero_xp.get(unit.id, 0) if world.hero_xp is not None else world.party_xp
    size = 1 if world.hero_xp is not None else len(world.party_slots)
    view = preview(unit, world._earned_level(unit.id), xp, size, world.mode == "explore", level_cap=MAX_ADVANCEMENT_LEVEL)
    if world.quest_failed:
        view.can_confirm = False
        view.reason = project_failure_reason(world)
    return view


def project_spoken_line(world: WorldSession, node: DialogueNode) -> str:
    line = (node.line or "").strip()
    if line:
        return line
    if world._is_mill():
        return _INTENT_LINE.get(node.intent, node.intent)
    pretty = (node.intent or "").replace("_", " ").strip()
    if not pretty:
        return ""
    return pretty[0].upper() + pretty[1:] + ("." if not pretty.endswith(".") else "")


def project_stash_views(world: WorldSession) -> list[StashView]:
    views = []
    for slot in world.party_slots:
        record = slot.record
        if record is None:
            continue
        actions = []
        if world.mode == "explore" and not world.quest_failed:
            for item_id, qty in sorted(world.inventory.items()):
                if qty <= 0 or world.item_types.get(item_id) not in {"consumable", "potion", "scroll"}:
                    continue
                actions.append(
                    WorldActionView(
                        id=f"stash:take:{slot.id}:{item_id}",
                        label=f"Stash {world.item_names.get(item_id, item_id)}",
                        verb="stash",
                        enabled=len(record.stash) < 4,
                        reason="Personal stash is full" if len(record.stash) >= 4 else None,
                    )
                )
            for item_id in dict.fromkeys(item.id for item in record.stash):
                item = next(item for item in record.stash if item.id == item_id)
                actions.append(
                    WorldActionView(
                        id=f"stash:return:{slot.id}:{item_id}",
                        label=f"Return {item.name} to party",
                        verb="stash",
                    )
                )
        views.append(
            StashView(
                character_id=slot.id,
                name=slot.name,
                items=list(record.stash),
                actions=actions,
            )
        )
    return views


def project_hollowbeck_actions(world: WorldSession) -> list[WorldActionView]:
    if world._is_mill():
        return []
    actions: list[WorldActionView] = []
    loc = world._location()
    for service in world.ir.services:
        if service.effect == "long_rest":
            continue
        if service.provider == loc.id or service.provider in loc.contains:
            label = service.label or {
                "restore_hp": "Ask Ilve to treat wounds" if world._is_hollowbeck() else "Treat wounds",
                "long_rest": "Rest until morning (1 gp)",
                "buy_repair": "Ask Hallam about repairs" if world._is_hollowbeck() else "Check repairs",
            }.get(service.effect or "", service.id)
            enabled = True
            reason = None
            if service.cost_gp and world.currency < service.cost_gp:
                enabled = False
                reason = f"Need {service.cost_gp} gp"
            actions.append(
                WorldActionView(
                    id=f"service:{service.id}",
                    label=label,
                    verb="service",
                    enabled=enabled,
                    reason=reason,
                )
            )
    enc_here = world.ir.encounter_at(loc.id)
    room_safe = enc_here is None or enc_here.id in world.cleared_encounters
    if room_safe:
        for actor_id, state in world.prisoners.items():
            if state != "captive":
                continue
            actor = world.ir.actor(actor_id)
            if actor.location == loc.id or actor.id in loc.contains:
                actions.append(
                    WorldActionView(
                        id=f"free:{actor_id}",
                        label=f"Free {actor.name}",
                        verb="free",
                    )
                )
    if world._in_hub() and world.escort:
        actions.append(
            WorldActionView(
                id="return-prisoners",
                label="See the rescued home",
                verb="return",
            )
        )
        if world._is_hollowbeck() and "flag.vale_dead" not in world.flags and "flag.vale_bargain" not in world.flags:
            actions.append(
                WorldActionView(
                    id="walkaway",
                    label="Leave the digging unfinished",
                    verb="walkaway",
                )
            )
    for quest in world.ir.quests:
        if quest.settlement is None:
            continue
        s = quest.settlement
        if loc.id != s.location:
            continue
        if world.quest_states.get(quest.id) != "active":
            continue
        if s.requires_any_flags and not any(f in world.flags for f in s.requires_any_flags):
            continue
        actions.append(
            WorldActionView(
                id=f"settle:{quest.id}",
                label=s.label or f"Settle {quest.title or quest.id}",
                verb="settle",
            )
        )
    if (
        world._is_hollowbeck()
        and loc.id == "loc.tavern"
        and world.quest_accepted
        and not world.quest_rewarded
        and (
            "flag.vale_dead" in world.flags
            or "flag.vale_fled" in world.flags
            or "flag.vale_bargain" in world.flags
            or "flag.prisoner_returned" in world.flags
        )
    ):
        actions.append(
            WorldActionView(
                id="settle",
                label="Settle up with Bettan",
                verb="settle",
            )
        )
    return actions


def project_available_actions(world: WorldSession) -> list[WorldActionView]:
    with _projection_guard(world):
        actions = project_active_world_actions(world)
        if world.mode == "explore":
            from adventure.world_spells_l4_l6.wind_walk import restrict
            actions = restrict(world, actions)
            from adventure.world_spells_l4_l6.magic_jar import restrict as restrict_souls
            actions = restrict_souls(world, actions)
        if world.quest_failed:
            for action in actions:
                action.enabled = False
                action.reason = project_failure_reason(world)
        return actions


def project_active_world_actions(world: WorldSession) -> list[WorldActionView]:
    with _projection_guard(world):
        return _project_active_world_actions_inner(world)


def _project_active_world_actions_inner(world: WorldSession) -> list[WorldActionView]:
    if world.mode == "combat":
        actions: list[WorldActionView] = world._light_actions()
        if world.game.active_side == "player":
            for unit in world.game.units.values():
                if (
                    unit.controller == "player"
                    and (not world.game.initiative_order or unit.id == world.game.active_unit_id)
                    and not world.game._pending
                    and "restrained" in unit.conditions
                    and unit.action_available
                ):
                    actions.append(
                        WorldActionView(
                            id=f"combat-escape:{unit.id}",
                            label=f"Escape undertow ({unit.name})",
                            verb="escape",
                        )
                    )
        return actions
    if world.dialogue_node and world.dialogue_actor:
        return project_dialogue_actions(world)
    actions = world._light_actions() + world._w4_light_actions()
    loc = world._location()
    map_names = {node.id: node.name for node in project_site_map_view(world).nodes}
    for exit_spec in loc.exits:
        dest = world.ir.location(exit_spec.to)
        blocked = world._blocked(exit_spec.blocked_by)
        gate_obj = next((g for g in world.ir.gates if g.id == exit_spec.blocked_by), None)
        blocked_reason = (
            (gate_obj.blocked_reason if gate_obj and gate_obj.blocked_reason else None)
            or ("The mine is not on your map yet" if exit_spec.blocked_by == "gate.mine_located" else None)
            or "That way is blocked"
        )
        actions.append(
            WorldActionView(
                id=f"travel:{exit_spec.to}",
                label=_travel_label(exit_spec.via, dest.name, map_names.get(dest.id, dest.name)),
                verb="travel",
                enabled=not blocked,
                reason=blocked_reason if blocked else None,
            )
        )
    for ref in loc.contains:
        if ref.startswith("actor."):
            actor = world.ir.actor(ref)
            if actor.dialogue is not None:
                refused_reason = world._reaction_actor_refused_reason(actor.id)
                actions.append(
                    WorldActionView(
                        id=f"talk:{actor.id}",
                        label=f"Talk to {actor.name}",
                        verb="talk",
                        enabled=refused_reason is None,
                        reason=refused_reason,
                    )
                )
            if actor.searchable and actor.id not in world.searched:
                actions.append(
                    WorldActionView(
                        id=f"search:{actor.id}",
                        label=f"Search {actor.name}",
                        verb="search",
                    )
                )
        if ref.startswith("container."):
            container = world.ir.container(ref)
            if (
                (container.hidden_under or container.perception_dc)
                and container.id not in world.revealed_containers
            ):
                if container.perception_dc:
                    continue
                actions.append(
                    WorldActionView(
                        id=f"search:{container.id}",
                        label=container.search_label or "Search under the cot",
                        verb="search",
                    )
                )
            elif container.id not in world.opened:
                if container.trap_damage and container.id not in world.equipment_state["traps"]:
                    actions.append(
                        WorldActionView(
                            id=f"disarm:{container.id}",
                            label=f"Disarm trap (DC {container.trap_dc}). Failure: {container.trap_warning}",
                            verb="disarm",
                            enabled=world._has_tools(),
                            reason=None if world._has_tools() else "Need Thieves' Tools",
                        )
                    )
                for solution in container.solutions:
                    reason = None
                    enabled = True
                    if solution.method == "pick" and not world._has_tools():
                        enabled, reason = False, "Need Thieves' Tools"
                    if solution.requires_item and not world._has_item(solution.requires_item):
                        enabled = False
                        item_name = world.item_names.get(solution.requires_item, "item")
                        reason = f"Need the {item_name.lower()}"
                    actions.append(
                        WorldActionView(
                            id=f"open:{container.id}:{solution.method}",
                            label=_open_label(solution.method)
                            + (f" — {container.reward_note}" if container.reward_note else "")
                            + (f" — {container.noise_warning}" if solution.method == "force" else "")
                            + (
                                f" — {container.trap_warning}"
                                if container.trap_damage and container.id not in world.equipment_state["traps"]
                                else ""
                            ),
                            verb="open",
                            enabled=enabled,
                            reason=reason,
                        )
                    )
                actions.extend(world._w4_container_actions(container))
        if ref.startswith("item.") and ref in world.ground[loc.id]:
            item = world.ir.item(ref)
            actions.append(
                WorldActionView(
                    id=f"take:{item.id}",
                    label=f"Take {item.name}",
                    verb="take",
                )
            )
        if ref.startswith("obstacle."):
            obstacle = world.ir.obstacle(ref)
            if obstacle.id not in world.open_obstacles:
                if obstacle.examine_skill:
                    actions.append(
                        WorldActionView(
                            id=f"examine:{obstacle.id}",
                            label=obstacle.examine_label
                            or f"Examine {obstacle.label or obstacle.id.rsplit('.', 1)[-1].replace('_', ' ')}",
                            verb="examine",
                        )
                    )
                elif world._is_mill():
                    actions.append(
                        WorldActionView(
                            id=f"examine:{obstacle.id}",
                            label="Examine the sluice mechanism",
                            verb="examine",
                        )
                    )
                for solution in obstacle.solutions:
                    enabled = True
                    reason = None
                    if solution.requires is not None:
                        ok, cond_reason = world._eval_condition(solution.requires)
                        if not ok:
                            enabled = False
                            reason = cond_reason
                    if solution.requires_item and not world._has_item(solution.requires_item):
                        enabled = False
                        reason = (
                            "Need the pry bar"
                            if world._is_mill()
                            else f"Need the {world.item_names.get(solution.requires_item, 'item').lower()}"
                        )
                    if solution.requires_flag and solution.requires_flag not in world.flags:
                        enabled = False
                        reason = "Need to know the chain trick" if world._is_mill() else "Requirement not met"
                    if solution.cost is not None and solution.cost.currency and world.currency < solution.cost.currency:
                        enabled = False
                        reason = f"Need {solution.cost.currency} gp"
                    if solution.method == "attribute_check" and solution.check is None:
                        enabled = False
                        reason = "This authored obstacle has no defined ability check."
                    if solution.method == "skill_check" and not solution.skill:
                        enabled = False
                        reason = "This authored obstacle has no defined skill check."
                    actions.append(
                        WorldActionView(
                            id=f"solve:{obstacle.id}:{solution.id}",
                            label=solution.label or _solve_label(solution.id),
                            verb="solve",
                            enabled=enabled,
                            reason=reason,
                        )
                    )
                actions.extend(world._w4_obstacle_actions(obstacle))
        if ref.startswith("interactable."):
            thing = world.ir.interactable(ref)
            if thing.once and thing.id in world.used_interactables:
                continue
            # The authored Mill restoration is permanent, including after
            # checkpoint load. Do not offer (or accept) the spent action.
            if world._is_mill() and ref == "interactable.drive_shaft" and "flag.wheel_running" in world.flags:
                continue
            enabled = True
            reason = None
            if thing.requires is not None:
                ok, cond_reason = world._eval_condition(thing.requires)
                if not ok:
                    enabled = False
                    reason = cond_reason
            if thing.requires_item and not world._has_item(thing.requires_item):
                enabled = False
                item_name = world.item_names.get(thing.requires_item, "item").lower()
                reason = "Need the bronze wheel-key" if world._is_mill() else f"Need the {item_name}"
            if thing.requires_flag_any and not any(flag in world.flags for flag in thing.requires_flag_any):
                enabled = False
                reason = "Kessel still holds the pit" if world._is_mill() else "Requirement not met"
            actions.append(
                WorldActionView(
                    id=f"interact:{thing.id}",
                    label=(
                        thing.label
                        or ("Seat the wheel-key in the drive shaft" if world._is_mill() else None)
                        or f"Use {thing.id.rsplit('.', 1)[-1].replace('_', ' ')}"
                    ),
                    verb="interact",
                    enabled=enabled,
                    reason=reason,
                )
            )
        if ref.startswith("encounter.") and ref not in world.cleared_encounters:
            enc = world.ir.encounter(ref)
            if ref == "encounter.kessel":
                if world._has_item("item.ledger"):
                    actions.append(
                        WorldActionView(
                            id="recite:res.ledger",
                            label="Recite the eleven crossings",
                            verb="recite",
                        )
                    )
                actions.append(
                    WorldActionView(
                        id="engage:encounter.kessel",
                        label="Attack Kessel",
                        verb="engage",
                    )
                )
            elif ref == "encounter.pen_guard":
                from adventure.world_spells_l4_l6.magic_jar import leader_refused_reason
                jar_reason = leader_refused_reason(world, "encounter.pen_guard")
                actions.append(
                    WorldActionView(
                        id="bribe:encounter.pen_guard",
                        label="Bribe the guard (30 gp)",
                        verb="bribe",
                        enabled=jar_reason is None and world.currency >= 30,
                        reason=jar_reason or (None if world.currency >= 30 else "Need 30 gp"),
                    )
                )
                actions.append(
                    WorldActionView(
                        id="engage:encounter.pen_guard",
                        label="Attack the guard",
                        verb="engage",
                    )
                )
            elif ref == "encounter.vale":
                refused_reason = world._reaction_actor_refused_reason("actor.vale")
                actions.append(
                    WorldActionView(
                        id="talk:actor.vale",
                        label="Talk to Corrin Vale",
                        verb="talk",
                        enabled=refused_reason is None,
                        reason=refused_reason,
                    )
                )
                actions.append(
                    WorldActionView(
                        id="engage:encounter.vale",
                        label="Attack Vale",
                        verb="engage",
                    )
                )
            elif world._encounter_is_manual(enc):
                for res in enc.resolutions:
                    if res.method == "combat":
                        continue
                    if res.node:
                        speaker = next(
                            (
                                a
                                for a in world.ir.actors
                                if a.dialogue and any(n.id == res.node for n in a.dialogue.nodes)
                            ),
                            None,
                        )
                        if speaker is not None and f"talk:{speaker.id}" not in {a.id for a in actions}:
                            refused_reason = world._reaction_actor_refused_reason(speaker.id)
                            actions.append(
                                WorldActionView(
                                    id=f"talk:{speaker.id}",
                                    label=res.label or f"Talk to {speaker.name}",
                                    verb="talk",
                                    enabled=refused_reason is None,
                                    reason=refused_reason,
                                )
                            )
                        continue
                    enabled = True
                    reason = None
                    if res.requires_item and not world._has_item(res.requires_item):
                        enabled = False
                        reason = f"Need {world.item_names.get(res.requires_item, res.requires_item)}"
                    if res.cost_currency and world.currency < res.cost_currency:
                        enabled = False
                        reason = f"Need {res.cost_currency} gp"
                    actions.append(
                        WorldActionView(
                            id=f"resolve:{enc.id}:{res.id}",
                            label=res.label or res.id.rsplit(".", 1)[-1].replace("_", " ").title(),
                            verb="resolve",
                            enabled=enabled,
                            reason=reason,
                        )
                    )
                actions.append(
                    WorldActionView(
                        id=f"engage:{enc.id}",
                        label=f"Engage {enc.id.rsplit('.', 1)[-1].replace('_', ' ')}",
                        verb="engage",
                    )
                )
        if ref.startswith("clue."):
            clue_obj = next((c for c in world.ir.clues if c.id == ref), None)
            actions.append(
                WorldActionView(
                    id=f"examine:{ref}",
                    label=(
                        (clue_obj.examine_label if clue_obj and clue_obj.examine_label else None)
                        or ("Examine the spoil" if "tailings" in ref else None)
                        or ("Search the shelves" if "journal" in ref else None)
                        or f"Examine {ref.rsplit('.', 1)[-1].replace('_', ' ')}"
                    ),
                    verb="examine",
                )
            )
    for item_id, (page_key, _text) in world._document_pages().items():
        del page_key
        if not world._has_item(item_id):
            continue
        name = world.item_names.get(item_id, "ledger")
        actions.append(
            WorldActionView(
                id=f"read:{item_id}",
                label=f"Read {name}",
                verb="read",
            )
        )
    extras = project_hollowbeck_actions(world)
    actions.extend(extras)
    actions.extend(world._typed_trap_actions())
    actions.extend(world._w4_utility_drawer_actions())
    actions.extend(world._w5_scroll_and_class_actions())
    actions.extend(project_rest_action(world))
    actions.extend(project_short_rest_actions(world))
    return [item for item in actions if item.enabled or item.reason]


def project_dialogue_actions(world: WorldSession) -> list[WorldActionView]:
    actor = world.ir.actor(world.dialogue_actor or "")
    assert actor.dialogue is not None
    node = next(item for item in actor.dialogue.nodes if item.id == world.dialogue_node)
    options = list(node.options)
    if node.id == "node.wren_shuts_down":
        intro = next(item for item in actor.dialogue.nodes if item.id == actor.dialogue.root)
        options = [item for item in intro.options if item.id in node.reopenable_via]
        options.append(next(item for item in intro.options if item.id == "opt.leave"))
    actions: list[WorldActionView] = []
    for option in options:
        enabled = True
        reason = None
        if option.requires_knowledge and option.requires_knowledge not in world.knowledge:
            enabled = False
            reason = "You have not learned that information"
        if option.requires is not None:
            ok, cond_reason = world._eval_condition(option.requires)
            if not ok:
                enabled = False
                reason = cond_reason
        label = option.label or _DIALOGUE_LABELS.get(option.id, "Continue")
        actions.append(
            WorldActionView(
                id=f"dialogue:{option.id}",
                label=label,
                verb="dialogue",
                enabled=enabled,
                reason=reason,
            )
        )
    return actions


def project_location_art_key(world: WorldSession, location_id: str | None = None) -> str:
    """Illustration id. State variants are backend-owned.

    Checks IR-declared `art_variants` and `art_key` first, then legacy
    Mill room variants, then the location ID stem.
    """
    target_id = location_id or world.location_id
    loc_obj = world.ir.location(target_id)
    for variant in loc_obj.art_variants:
        if world._eval_condition(variant.requires)[0]:
            return variant.art_key
    if loc_obj.art_key:
        return loc_obj.art_key
    loc = target_id.split(".", 1)[-1]
    if loc == "undercroft" and "flag.bandits_surrendered" in world.flags:
        return "bandits_surrendered_waist" if "flag.sluice_open" in world.flags else "bandits_surrendered"
    if loc == "sluice_gate":
        return "sluice_open" if "obstacle.sluice" in world.open_obstacles else "sluice_closed"
    if loc == "undercroft":
        return "undercroft_waist" if "flag.sluice_open" in world.flags else "undercroft_knee"
    if loc == "wheel_pit":
        if "flag.kessel_departed" in world.flags and "flag.wheel_running" not in world.flags:
            return "kessel_departed"
        return "wheel_turning" if "flag.wheel_running" in world.flags else "wheel_jammed"
    return loc


def project_location_cleared(world: WorldSession, location_id: str) -> bool:
    """Travel clearance is visited + encounter resolved, not completion of loot/dialogue."""
    encounter = world.ir.encounter_at(location_id)
    return location_id in world.visited_locations and (
        encounter is None or encounter.id in world.cleared_encounters
    )


def project_site_routes(world: WorldSession) -> dict[str, list[str]]:
    """Only intermediate rooms must be cleared; entering the endpoint resolves normally."""
    if world.mode != "explore" or world.dialogue_node or world.quest_failed:
        return {}
    site = world.ir.site_of(world.location_id)
    allowed = set(site.locations) if site else {loc.id for loc in world.ir.locations}
    routes: dict[str, list[str]] = {world.location_id: []}
    queue = [world.location_id]
    for current in queue:
        for exit_spec in world.ir.location(current).exits:
            dest = exit_spec.to
            if dest not in allowed or dest in routes or world._blocked(exit_spec.blocked_by):
                continue
            routes[dest] = routes[current] + [dest]
            if project_location_cleared(world, dest):
                queue.append(dest)
    routes.pop(world.location_id)
    return routes


def project_site_map_view(world: WorldSession) -> SiteMapView:
    site = world.ir.site_of(world.location_id)
    allowed = None
    if site is not None:
        allowed = set(site.locations)
    result = build_site_map(
        world.ir,
        current_id=world.location_id,
        water={loc.id: world._water_depth(loc) for loc in world.ir.locations},
        open_obstacles=world.open_obstacles,
        location_ids=allowed,
        extra_open=world.open_gates
        | world.flags
        | world.cleared_encounters
        | {item for item, qty in world.inventory.items() if qty > 0 and item.startswith("item.")},
    )
    routes = project_site_routes(world)
    for node in result.nodes:
        node.visited = node.id in world.visited_locations
        node.cleared = project_location_cleared(world, node.id)
        node.art = project_location_art_key(world, node.id)
        if node.id in routes:
            node.travel_action = f"map-travel:{node.id}"
        elif node.current:
            node.travel_reason = "You are here"
        elif world.dialogue_node:
            node.travel_reason = "Finish the conversation to travel"
        else:
            node.travel_reason = "Explore the route and open its passages first"
    from adventure.map_discovery import apply_discovery

    return apply_discovery(world, result)


def project_presence_lines(world: WorldSession) -> list[str]:
    lines: list[str] = []
    for ref in world._location().contains:
        if not ref.startswith("actor."):
            continue
        actor = world.ir.actor(ref)
        if actor.presence_text:
            lines.append(actor.presence_text)
            continue
        if ref != "actor.wren":
            continue
        if world.wren_shut:
            lines.append(_INTENT_LINE["refuses"])
        else:
            lines.append(_INTENT_LINE["frightened_plea"])
    return lines


def project_room_description(world: WorldSession) -> str:
    loc = world._location()
    depth = world._water_depth(loc)
    parts = [loc.description_seed.strip(), world._lighting_description()]
    encounter = world.ir.encounter_at(loc.id)
    if encounter and encounter.terrain.noise_penalty_spec is not None:
        if encounter.terrain.noise_penalty_spec.description:
            parts.append(encounter.terrain.noise_penalty_spec.description)
    elif encounter and encounter.terrain.noise_penalty:
        parts.append("The authored noise penalty has no defined mechanic; no extra penalty applies.")
    if world._is_mill() or depth not in {"none", ""}:
        parts.append(f"Water: {depth}.")
    for ref in loc.contains:
        if ref.startswith("obstacle."):
            obs = world.ir.obstacle(ref)
            if obs.open_text or obs.closed_text:
                text = obs.open_text if obs.id in world.open_obstacles else obs.closed_text
                if text:
                    parts.append(text)
            elif ref == "obstacle.sluice":
                parts.append(
                    "The sluice is open."
                    if "obstacle.sluice" in world.open_obstacles
                    else "The sluice is jammed shut."
                )
    parts.extend(project_presence_lines(world))
    return " ".join(p for p in parts if p)


def project_world_view(world: WorldSession) -> WorldView:
    with _projection_guard(world):
        return _project_world_view_inner(world)


def _project_world_view_inner(world: WorldSession) -> WorldView:
    loc = world._location()
    depth = world._water_depth(loc)
    dialogue = None
    if world.dialogue_node and world.dialogue_actor:
        actor = world.ir.actor(world.dialogue_actor)
        assert actor.dialogue is not None
        node = next(item for item in actor.dialogue.nodes if item.id == world.dialogue_node)
        dialogue = DialogueView(
            node_id=node.id,
            speaker=node.speaker,
            speaker_name=actor.name,
            intent=node.intent,
            text=project_spoken_line(world, node),
            options=[
                DialogueOptionView(
                    id=action.id.removeprefix("dialogue:"),
                    label=action.label,
                    enabled=action.enabled,
                    reason=action.reason,
                )
                for action in project_dialogue_actions(world)
            ],
        )
    quest_views: list[QuestView] = []
    for quest in world.ir.quests:
        q_state = world.quest_states.get(
            quest.id,
            "active" if (world.quest_accepted or world._is_mill() or quest.acquisition is None) else "unaccepted",
        )
        if q_state == "unaccepted":
            continue
        quest_views.append(
            QuestView(
                id=quest.id,
                hook=quest.hook.strip(),
                title=quest.title.strip() or world.ir.adventure.title,
                complete=(q_state == "completed"),
                failed=(q_state == "failed" or world.quest_failed),
                objectives=[
                    QuestObjectiveView(
                        id=obj.id,
                        summary=obj.summary,
                        done=world._objective_done(obj),
                        optional=obj.optional,
                    )
                    for obj in quest.objectives
                ],
            )
        )
    inventory = [
        InventoryItemView(
            id=item_id,
            name=world.item_names.get(item_id, item_id),
            type=world.item_types.get(item_id, "item"),
            qty=qty,
        )
        for item_id, qty in sorted(world.inventory.items())
        if qty > 0
    ]
    encounter = world.ir.encounter_at(world.location_id)
    encounter_id = None
    if world.mode == "combat":
        encounter_id = world.game.arena_encounter_id
    elif encounter and encounter.id not in world.cleared_encounters:
        encounter_id = encounter.id
    log_new = list(world.log[world.log_new_start :])
    heading = world.log_new_heading if log_new else None
    if heading is not None and not heading.strip():
        heading = None
    document_pages = world._document_pages()
    return WorldView(
        dark_without_light=world._dark_without_light(),
        equipment=world._gear_views(),
        loot_sources=world._loot_views(),
        adventure_id=world.ir.adventure.id,
        title=world.ir.adventure.title,
        location_id=loc.id,
        location_name=loc.name,
        description=project_room_description(world),
        water_depth=depth,
        location_art=project_location_art_key(world),
        site_map=project_site_map_view(world),
        log=list(world.log[: world.log_new_start]),
        log_new=log_new,
        log_new_heading=heading,
        exits=[
            WorldExitView(
                to=item.to,
                name=world.ir.location(item.to).name,
                via=item.via,
                blocked=world._blocked(item.blocked_by),
                blocked_by=item.blocked_by,
            )
            for item in loc.exits
        ],
        actions=project_available_actions(world),
        inventory=inventory,
        wand=world._wand_view(),
        stashes=project_stash_views(world),
        currency=world.currency,
        currency_label=(
            world.ir.adventure.currency_label or ("Silver" if world._is_mill() else "Gold")
        ),
        flags=sorted(world.flags),
        quests=quest_views,
        dialogue=dialogue,
        utility_prompt=world._w4_prompt_view(),
        reactions=world._reaction_views(),
        party_conditions=sorted(world.party_conditions),
        encounter_id=encounter_id,
        site_id=(world.ir.site_of(loc.id).id if world.ir.site_of(loc.id) else None),
        clock_day=(min(6, 1 + (world.clock_elapsed // 2)) if world.clock_started else None),
        party_xp=world.party_xp,
        party_level=world.party_level,
        document_page=(
            document_pages[world.open_document][0]
            if world.open_document in document_pages
            else None
        ),
        document_text=(
            document_pages[world.open_document][1]
            if world.open_document in document_pages
            else None
        ),
    )


def _place_phrase(name: str) -> str:
    text = name.strip()
    if text.lower().startswith("the "):
        return "the " + text[4:]
    return f"the {text}"


def _travel_label(via: str, dest_name: str, display_name: str | None = None) -> str:
    """Player-facing travel sentence. Never interpolate IR via tokens."""
    place = _place_phrase(display_name if display_name is not None else dest_name)
    if via in {"stair_down", "steps_down"}:
        return f"Go down to {place}"
    if via in {"stair_up", "steps_up"}:
        return f"Climb up to {place}"
    if via == "ladder":
        if "loft" in dest_name.lower():
            return f"Climb up to {place}"
        return f"Climb down to {place}"
    if via == "passage_west":
        return f"Go west to {place}"
    if via == "passage_east":
        return f"Go east to {place}"
    if via == "low_arch":
        return f"Go through the arch to {place}"
    return f"Go to {place}"


def _open_label(method: str) -> str:
    return {
        "key": "Open the strongbox with the key",
        "force": "Force the strongbox open",
        "pick": "Pick the strongbox lock",
        "open": "Open the lead box",
    }.get(method, "Open it")


def _solve_label(solution_id: str) -> str:
    return {
        "sol.chain": "Haul the counterweight chain",
        "sol.lever": "Force the gate with the pry bar",
        "sol.force": "Force the gate with raw strength",
        "sol.shore": "Shore the fallen timber (costs a half-day)",
        "sol.crowbar": "Pry a path with the crowbar",
        "sol.crawl": "Crawl through the gap",
    }.get(solution_id, "Work the mechanism")
