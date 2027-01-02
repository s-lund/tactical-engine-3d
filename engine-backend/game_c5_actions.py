"""Shared Attack-action accounting for the reviewed Champion level-five slice.

Fighter → Extra Attack, p48; Rules Glossary → Attack [Action], p177, and
Unarmed Strike, p190, rules/SRD_CC_v5.2.pdf. See NOTICE. These budgets belong
to the live session; they are neither portable resources nor client game state.
"""
from __future__ import annotations

from dataclasses import replace
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from combat import can_afford_attack
from models import Unit
from srd.c5_fighter import attack_limit, tactical_shift_distance
from srd.feature_rules import incapacitated


class AttackActionBudget(BaseModel):
    model_config = ConfigDict(extra="forbid", validate_assignment=True)
    remaining: int = Field(strict=True, ge=0, le=3)


class FeatureMoveAward(BaseModel):
    """One live optional movement award, shared by its interrupted path beats."""
    model_config = ConfigDict(extra="forbid", validate_assignment=True, allow_inf_nan=False)
    actor_id: str
    feature: Literal['champion_move', 'tactical_shift', 'cunning_strike_withdraw']
    origin: tuple[int, int]
    allowance: float = Field(ge=0)
    spent: float = Field(default=0, ge=0)


class C5ActionMixin:
    def _remaining_attack_strikes(self, unit: Unit) -> int:
        if not self._is_own_turn(unit) or incapacitated(unit):
            return 0
        budget = self._attack_actions.get(unit.id)
        return budget.remaining if budget is not None else 0

    def _can_afford_attack(self, unit: Unit) -> bool:
        if incapacitated(unit):
            return False
        return can_afford_attack(unit, attack_remaining=self._remaining_attack_strikes(unit) > 0)

    def _ability_enablement(self, unit, ability, units):
        from game_action_dispatch import dispatch_ability_enablement

        if ability.id == 'revivify':
            base_result = self._revivify_enablement(unit, ability, list(units))
        else:
            from srd.abilities import enablement
            enabled, reason, detail = enablement(unit, ability, units,
                              spell_slot_cast_used=unit.id in self._spell_slot_turn.paid_casts,
                              botanical_context=self.botanical_context if ability.id == 'mass_healing_word' else None,
                              attack_remaining=bool(self._remaining_attack_strikes(unit)),
                              beneficial_shift=(ability.id == 'second_wind'
                                                and bool(self._feature_move_paths(unit, 'tactical_shift'))))
            if enabled and ability.id in {"transport_via_plants", "plant_crossing"}:
                from game_spells_l4_l6.transport_via_plants import unavailable
                reason = unavailable(self, unit, ability.id)
                enabled = reason is None
            if enabled and ability.id == "programmed_illusion_dispel":
                from game_spells_l4_l6.programmed_illusion import dispel_block
                reason = dispel_block(self, unit)
                enabled = reason is None
            from srd.spells_l4_l6.wind_walk import HEIGHT, action_block
            if block := action_block(unit, "cast", ability.id):
                enabled, reason = False, block
            from srd.spells_l4_l6.magic_jar import FOLLOWUP_IDS as JAR_IDS, action_block as jar_block
            if block := jar_block(unit, "cast", ability.id):
                enabled, reason = False, block
            if enabled and ability.id in JAR_IDS:
                from game_spells_l4_l6.magic_jar import action_reason
                reason = action_reason(self, unit, ability.id)
                enabled = reason is None
            if enabled and ability.id == HEIGHT:
                from game_spells_l4_l6.wind_walk import height_reason
                reason = height_reason(self, unit)
                enabled = reason is None
            if enabled and ability.id == "attack_ice":
                from game_spells_l4_l6.wall_of_ice import valid_area_origins
                if not valid_area_origins(self, unit, ability):
                    enabled, reason = False, "No ice section in reach with an available attack."
            if enabled and ability.id == "secret_chest_recall":
                from game_spells_l4_l6.secret_chest import recall_block_reason
                reason = recall_block_reason(self, unit)
                enabled = reason is None
            if enabled and ability.id == "secret_chest_dismiss":
                from game_spells_l4_l6.secret_chest import dismiss_block_reason
                reason = dismiss_block_reason(self, unit)
                enabled = reason is None
            if ability.id == "merge_with_shadows":
                from srd.epic_boons import has_merge_with_shadows, unit_in_dim_or_dark
                if has_merge_with_shadows(unit):
                    enabled, reason = False, "You are already merged with the shadows."
                elif reason == "Merge with Shadows requires Dim Light or Darkness." and unit_in_dim_or_dark(unit, session=self):
                    enabled, reason = True, None
                elif enabled and not unit_in_dim_or_dark(unit, session=self):
                    enabled, reason = False, "Merge with Shadows requires Dim Light or Darkness."
            if enabled and ability.id == "blink_steps":
                if not self._blink_steps_tiles(unit):
                    enabled, reason = False, "No unoccupied visible space within 30 feet."
            if hasattr(self, '_w4_context_block'):
                block = self._w4_context_block(unit, ability, units)
                if block is not None:
                    base_result = (False, block, detail)
                else:
                    base_result = (enabled, reason, detail)
            else:
                base_result = (enabled, reason, detail)
        return dispatch_ability_enablement(self, unit, ability, units, base_result)

    def _uses_light_attack(self, unit: Unit) -> bool:
        return (not unit.action_available and not unit.extra_action
                and not self._remaining_attack_strikes(unit) and unit.light_extra_ready)

    def _consume_attack_strike(self, unit: Unit) -> None:
        """Spend one resolved strike; open one budget only with an actual Action.

        Opportunity/Light/Nick/Mastery attacks use their separate consumers.
        Grapple is an Unarmed Strike even though its request is CastAction.
        """
        if incapacitated(unit):
            raise ValueError("Incapacitated creatures cannot take actions.")
        if self._remaining_attack_strikes(unit):
            self._attack_actions[unit.id].remaining -= 1
            if hasattr(self, "_arm_blink_steps"):
                self._arm_blink_steps(unit, auto_prompt=(self._remaining_attack_strikes(unit) == 0))
            return
        was_haste_only = (
            not unit.action_available
            and unit.extra_action
            and bool((unit.spell_modifiers.get("haste") or {}).get("action_ready"))
        )
        self._consume_action(unit, magic=False)
        if was_haste_only:
            unit.spell_modifiers.pop("haste", None)
        from srd.c5_l6_12_classes import l6_12_extra_attack_limit
        capacity = (
            l6_12_extra_attack_limit(unit, haste_action=was_haste_only)
            if self._is_own_turn(unit)
            else 1
        )
        self._attack_actions[unit.id] = AttackActionBudget(remaining=capacity - 1)
        if hasattr(self, "_arm_blink_steps"):
            self._arm_blink_steps(unit, auto_prompt=(self._remaining_attack_strikes(unit) == 0))

    def _movement_context(self, actor, *, forced=False):
        """Expand cell layers into legal full-footprint origins, including drag."""
        from srd.c1_support import thief
        from srd.focused_spells import aquatic
        from srd.grapple import drag_surcharge, held_by
        held = held_by(actor, self.units.values()) if actor.dragging and not forced else []
        moving = {actor.id, *(unit.id for unit in held)}
        occupied = {cell for unit in self.units.values() if unit.id not in moving
                    for cell in unit.occupied_cells()}
        if forced:
            blocked = occupied | (set() if actor.kind == 'specter' else self.void_tiles)
            no_stand, hard = set(), set()
        else:
            blocked, no_stand, hard = self._move_layers(actor)
            held_cells = {cell for unit in held for cell in unit.occupied_cells()}
            blocked -= held_cells
            no_stand -= held_cells
            hard -= held_cells
        origins_blocked, origins_no_stand, origins_hard = set(), set(), set()
        start = actor.position.x, actor.position.y
        for x in range(self.grid.width):
            for y in range(self.grid.height):
                cells = {(x + ox, y + oy) for ox in range(actor.footprint_w)
                         for oy in range(actor.footprint_h)}
                if any(not self.grid.is_walkable(cx, cy, blocked) for cx, cy in cells):
                    origins_blocked.add((x, y))
                if cells & no_stand:
                    origins_no_stand.add((x, y))
                if cells & hard:
                    origins_hard.add((x, y))
                for companion in held:
                    dx, dy = companion.position.x - start[0], companion.position.y - start[1]
                    obstruction = occupied | (set() if companion.kind == 'specter' else self.void_tiles)
                    if any(not self.grid.is_walkable(x + dx + ox, y + dy + oy, obstruction)
                           for ox in range(companion.footprint_w)
                           for oy in range(companion.footprint_h)):
                        origins_blocked.add((x, y))
        from srd.wave_d import has_climb_speed
        from srd.c5_l6_12_classes import roving_has_climb_speed, roving_has_swim_speed
        from srd.c5_monk import monk_has_acrobatic_movement
        from srd.c5_warlock import has_invocation
        cloud = 'wind_walk' in actor.conditions
        grid = replace(self.grid, swim_speed=cloud or aquatic(actor) or roving_has_swim_speed(actor) or monk_has_acrobatic_movement(actor) or has_invocation(actor, "gift_of_the_depths"),
                       climb_speed=cloud or has_climb_speed(actor) or roving_has_climb_speed(actor) or monk_has_acrobatic_movement(actor),
                       movement_surcharge=int('prone' in actor.conditions)
                       + drag_surcharge(actor, self.units.values()))
        return grid, origins_blocked, origins_no_stand, origins_hard

    def _feature_distance(self, actor, feature):
        from srd.champion import is_champion
        from srd.mastery import effective_speed
        if incapacitated(actor):
            return 0.0
        speed = effective_speed(actor)
        if feature == 'tactical_shift':
            return tactical_shift_distance(actor, speed)
        if feature == 'champion_move' and not is_champion(actor):
            return 0.0
        return speed / 2

    def _feature_move_paths(self, actor, feature):
        def _core():
            from pathfinding import dijkstra_reachable
            budget = self._feature_distance(actor, feature)
            if budget <= 0:
                return {}
            if self.botanical_context is not None:
                paths = self._botanical_paths(actor, budget, movement_kind='feature')
                return {cell: result for cell, result in paths.items() if len(result.path) > 1}
            grid, blocked, no_stand, hard = self._movement_context(actor)
            paths = dijkstra_reachable(grid, (actor.position.x, actor.position.y), budget,
                                       blocked, no_stand=no_stand, difficult=hard)
            return {cell: result for cell, result in paths.items() if len(result.path) > 1}

        flight_hook = getattr(self, '_flight_feature_move_paths', None)
        if flight_hook is not None:
            return flight_hook(actor, feature, _core)
        return _core()

    def _walk_path_cost(self, actor, path):
        support_cost = getattr(self, '_support_walk_path_cost', None)
        if support_cost is not None:
            cost = support_cost(actor, path)
            if cost is not None:
                return cost
        if self.botanical_context is not None:
            if any(u.movement_mode == 'flight' for u in self.units.values()):
                from adventure.botanical_volume_navigation import volume_ground_frame, volume_ground_path_cost
                return volume_ground_path_cost(volume_ground_frame(self, actor), path)
            from adventure.botanical_navigation import botanical_path_cost, navigation_frame
            return botanical_path_cost(navigation_frame(self, actor), path)
        grid, _, _, hard = self._movement_context(actor)
        return sum(grid.hop_cost(a, b, difficult=hard) for a, b in zip(path, path[1:]))

    def _legal_walk_prefix(self, actor, path, budget, *, forced=False, movement_kind='ordinary'):
        """Revalidate the retained route; never silently reroute a chosen path."""
        support_prefix = getattr(self, '_support_legal_walk_prefix', None)
        if support_prefix is not None:
            prefix = support_prefix(
                actor, path, budget, forced=forced, movement_kind=movement_kind
            )
            if prefix is not None:
                return prefix
        if self.botanical_context is not None:
            if any(u.movement_mode == 'flight' for u in self.units.values()):
                from adventure.botanical_volume_navigation import volume_ground_frame, volume_ground_prefix
                frame = volume_ground_frame(self, actor, movement_kind='forced' if forced else movement_kind)
                return volume_ground_prefix(frame, path, max(0, len(path)-1) if forced else max(0, budget)).last_index
            from adventure.botanical_navigation import botanical_legal_prefix, navigation_frame
            frame = navigation_frame(self, actor, movement_kind='forced' if forced else movement_kind)
            last = botanical_legal_prefix(frame, path, max(0, len(path)-1) if forced else max(0, budget)).last_index
            if not forced:
                from game_c5_fear import fear_approach_prefix
                last = min(last, fear_approach_prefix(self, actor, path))
            return last
        from srd.mastery import effective_speed
        if (not path or path[0] != (actor.position.x, actor.position.y)
                or not forced and (incapacitated(actor) or effective_speed(actor) <= 0)):
            return 0
        grid, blocked, no_stand, hard = self._movement_context(actor, forced=forced)
        cost, last = 0.0, 0
        for index, (a, b) in enumerate(zip(path, path[1:]), 1):
            if not any((x, y) == b for x, y, _, _ in grid.neighbors(*a, blocked)):
                break
            if not forced:
                cost += grid.hop_cost(a, b, difficult=hard)
                if cost > budget + 1e-6:
                    break
            if b not in no_stand:
                last = index
        if not forced:
            from game_c5_fear import fear_approach_prefix
            last = min(last, fear_approach_prefix(self, actor, path))
        return last

    def _offer_ground_feature_move(self, actor, feature, *, paths=None):
        from models import DecisionOption, Vec2
        paths = self._feature_move_paths(actor, feature) if paths is None else paths
        if not paths:
            return
        label = {'champion_move': 'Remarkable Athlete', 'tactical_shift': 'Tactical Shift',
                 'cunning_strike_withdraw': 'Cunning Strike: Withdraw'}[feature]
        award = FeatureMoveAward(actor_id=actor.id, feature=feature,
                                 origin=(actor.position.x, actor.position.y),
                                 allowance=self._feature_distance(actor, feature))
        self._offer_decision(actor, label,
            'Move up to half your Speed without spending movement or provoking Opportunity Attacks.',
            kind='feature_move',
            options=[DecisionOption(id=f'{x},{y}', label=f'Move to ({x}, {y})', target=Vec2(x=x, y=y))
                     for x, y in paths], data={'paths': paths, 'award': award})

    def _offer_feature_move(self, actor, feature, *, paths=None):
        flight_hook = getattr(self, '_flight_offer_feature_move', None)
        if flight_hook is not None:
            return flight_hook(
                actor,
                feature,
                paths=paths,
                proceed=lambda resolved: self._offer_ground_feature_move(
                    actor, feature, paths=resolved
                ),
            )
        return self._offer_ground_feature_move(actor, feature, paths=paths)

    def _use_feature_move(self, actor, option, data, action):
        def _core():
            from game_playback import PendingMove
            award = data['award']
            cell = (option.target.x, option.target.y) if option.target is not None else None
            result = data['paths'].get(cell)
            budget = min(award.allowance, self._feature_distance(actor, award.feature)) - award.spent
            if (action.allocations or award.actor_id != actor.id or incapacitated(actor)
                    or award.origin != (actor.position.x, actor.position.y) or result is None
                    or self._legal_walk_prefix(actor, result.path, budget) != len(result.path) - 1):
                raise ValueError('That optional movement is no longer available.')
            self.pending_decision, self._decision_data = None, {}
            path, facings = self._discovery_path(actor, list(result.path), list(result.facings))
            events = self._split_web_moves([PendingMove(id=self._next_playback_id(), unit_id=actor.id,
                path=path, facings=facings, free=True,
                movement_kind='feature', award=award)], actor)
            for event in events:
                self._enqueue(event)
            return self.to_state()

        flight_hook = getattr(self, '_flight_use_feature_move', None)
        if flight_hook is not None:
            return flight_hook(actor, option, data, action, _core)
        return _core()
