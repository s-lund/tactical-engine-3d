"""Real grounded botanical movement consumers; SRD_CC_v5.2.pdf, NOTICE.

Movement pp13-16 / Climbing pp178-179 / Speed p188. Declared supports and
links are authored geometry. Flight and measured gallery sight are separate.
"""
from adventure.botanical_flight_reach import footprint_distance_feet
from adventure.botanical_navigation import as_path_result, botanical_reachable, navigation_frame
from combat import can_attack_target


class BotanicalNavigationMixin:
    def _botanical_paths(self, actor, budget, *, movement_kind='ordinary'):
        def _core():
            if any(u.movement_mode == 'flight' for u in self.units.values()):
                from adventure.botanical_volume_navigation import volume_ground_frame, volume_ground_reachable
                frame = volume_ground_frame(self, actor, movement_kind=movement_kind)
                return {origin: as_path_result(route)
                        for origin, route in volume_ground_reachable(frame, budget).items()}
            frame = navigation_frame(self, actor, movement_kind=movement_kind)
            return {origin: as_path_result(route)
                    for origin, route in botanical_reachable(frame, budget).items()}

        support = getattr(self, '_support_botanical_paths', None)
        if support is not None:
            return support(actor, budget, movement_kind=movement_kind, proceed=_core)
        return _core()

    def _botanical_chase(self, actor, target):
        """Plan within the actual remaining budget using full supported bodies."""
        def _core():
            paths = self._botanical_paths(actor, actor.movement_remaining)
            occupied = self._occupied(except_unit_id=actor.id)
            choices = []
            for destination, path in paths.items():
                if len(path.path) < 2:
                    continue
                probe = actor.model_copy(update={'position': actor.position.model_copy(
                    update={'x': destination[0], 'y': destination[1]})})
                roster = [probe if unit is actor else unit for unit in self.units.values()]
                attack = can_attack_target(self.grid, probe, target, occupied, roster,
                                           botanical_context=self.botanical_context)
                distance = footprint_distance_feet(self.botanical_context.geometry, probe, target)
                # Reach an attack position by the shortest actual route; otherwise
                # approach the target using only legal current movement endpoints.
                key = (0, path.cost, distance, destination) if attack else (1, distance, path.cost, destination)
                choices.append((key, path))
            return min(choices, key=lambda item: item[0])[1] if choices else None

        support = getattr(self, '_support_botanical_chase', None)
        if support is not None:
            return support(actor, target, _core)
        return _core()

    def _botanical_opportunity_hits(self, mover, path, roster):
        """Opportunity Attacks, rules/SRD_CC_v5.2.pdf, using departure sight."""
        def _core():
            from adventure.botanical_sight import ground_departure_can_see
            from srd.opportunity import above_reach, can_make_opportunity
            from srd.status import charmed_by
            if 'disengage' in mover.conditions:
                return []
            found = []
            geometry = self.botanical_context.geometry
            for index, (start, end) in enumerate(zip(path, path[1:])):
                before = mover.model_copy(update={'position': mover.position.model_copy(
                    update={'x': start[0], 'y': start[1]})})
                after = mover.model_copy(update={'position': mover.position.model_copy(
                    update={'x': end[0], 'y': end[1]})})
                observers = []
                for observer in roster:
                    if (observer.id == mover.id or observer.controller == mover.controller
                            or not can_make_opportunity(observer) or above_reach(observer, mover)
                            or charmed_by(observer, mover)):
                        continue
                    if (footprint_distance_feet(geometry, observer, before) <= observer.range_feet
                            < footprint_distance_feet(geometry, observer, after)
                            and ground_departure_can_see(self, observer, mover, start, roster)):
                        observers.append(observer)
                if observers:
                    found.append((index, sorted(observers, key=lambda unit: unit.id)))
            return found

        support = getattr(self, '_support_botanical_opportunity_hits', None)
        if support is not None:
            return support(mover, path, roster, _core)
        return _core()
