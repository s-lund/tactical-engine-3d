"""Player formation is setup, not movement or an SRD action."""
from deployment import deployment_origin, deployment_tiles, party_spawn_slots
from models import Vec2, Vec3


def cells(unit, position=None):
    p = position or unit.position
    return {(p.x + x, p.y + y) for x in range(unit.footprint_w)
            for y in range(unit.footprint_h)}


class DeploymentMixin:
    def begin_deployment(self, *, encounter=None, approach=None):
        self._require_no_pending()
        encounter = encounter or self.encounter
        approach = approach or self.approach
        origin = deployment_origin(self.grid.width, self.grid.height, encounter, approach)
        zone = deployment_tiles(origin)
        from game_district_summons import is_arena_summon
        heroes = [u for u in self.units.values() if u.controller == 'player' and not u.bystander and not is_arena_summon(u)]
        others = [u for u in self.units.values() if u.controller != 'player']
        displaced = [u for u in others if cells(u) & zone]
        blocked = set().union(*(cells(u) for u in others if u not in displaced))
        outside_placements = []
        # Reserve all nine cells at entry. Move conflicting authored actors only as
        # far as necessary, preserving identity, facing, resources and terrain.
        for unit in displaced:
            candidates = sorted(((x, y) for x in range(self.grid.width) for y in range(self.grid.height)),
                                key=lambda p: (abs(p[0]-unit.position.x)+abs(p[1]-unit.position.y), p))
            tile = next((p for p in candidates if not cells(unit, Vec2(x=p[0], y=p[1])) & (blocked | zone)
                         and all(self.grid.in_bounds(x,y) for x,y in cells(unit, Vec2(x=p[0], y=p[1])))), None)
            if tile is None:
                raise ValueError('The arena has no room outside the deployment zone.')
            position = Vec3(x=tile[0], y=tile[1], z=unit.position.z)
            blocked |= cells(unit, position)
            outside_placements.append((unit, position))
        slots = party_spawn_slots(origin, encounter, approach)
        if len(heroes) > len(slots):
            raise ValueError('Deployment supports parties of up to four heroes.')
        placements = []
        for unit, (preferred, facing) in zip(heroes, slots):
            candidates = [preferred] + sorted(zone - {preferred})
            tile = next((p for p in candidates if cells(unit, Vec2(x=p[0], y=p[1])) <= zone
                         and not cells(unit, Vec2(x=p[0], y=p[1])) & blocked), None)
            if tile is None:
                raise ValueError('The deployment zone has no room for this party.')
            position = Vec3(x=tile[0], y=tile[1], z=unit.position.z)
            blocked |= cells(unit, position)
            placements.append((unit, position, facing))
        for unit, position in outside_placements:
            unit.position = position
        for unit, position, facing in placements:
            unit.position, unit.facing = position, facing
        self.encounter, self.approach = encounter, approach
        self.deployment_zone = zone
        self.deployment_pending = True
        self.show_deployment_zone = True
        self.selected_unit_id = None
        self._disarm()
        self._reachable = {}

    def deployment_targets(self):
        unit = self.units.get(self.selected_unit_id)
        if unit is None or unit.bystander:
            return []
        return [Vec2(x=x, y=y) for x, y in sorted(self.deployment_zone)
                if self._deployment_placement(unit, Vec2(x=x, y=y)) is not None
                and (x, y) != (unit.position.x, unit.position.y)]

    def _deployment_placement(self, unit, target):
        wanted = cells(unit, target)
        if not wanted <= self.deployment_zone:
            return None
        occupants = [other for other in self.units.values()
                     if other.id != unit.id and cells(other) & wanted]
        if len(occupants) > 1 or any(u.controller != 'player' or u.bystander for u in occupants):
            return None
        swap = occupants[0] if occupants else None
        if swap:
            replacement = cells(swap, unit.position)
            if not replacement <= self.deployment_zone or replacement & wanted:
                return None
            if any(cells(other) & replacement for other in self.units.values()
                   if other.id not in {unit.id, swap.id}):
                return None
        return (swap,)

    def place_deployment(self, unit_id, target):
        if not self.deployment_pending:
            raise ValueError('Formation has already been confirmed.')
        unit = self.units.get(unit_id)
        if unit is None or unit.controller != 'player' or unit.bystander or unit.summon_kind or self.selected_unit_id != unit_id:
            raise ValueError('Select a party member before placing them.')
        result = self._deployment_placement(unit, target)
        if result is None:
            raise ValueError('Choose a free tile or an ally inside the deployment zone.')
        swap = result[0]
        if swap:
            swap.position = unit.position.model_copy()
        unit.position = Vec3(x=target.x, y=target.y, z=unit.position.z)
        return self.to_state()

    def confirm_deployment(self):
        if not self.deployment_pending:
            raise ValueError('Formation has already been confirmed.')
        self.deployment_pending = False
        self.show_deployment_zone = False
        return self._roll_initiative()
