"""Web zones: Spell Descriptions → Web, rules/SRD_CC_v5.2.pdf; NOTICE."""
from dataclasses import replace
from srd.status import remove_status
from srd.abilities import unit_spell_save_dc
from srd.dice import Dice


class WebMixin:
    def _web_contact(self, unit, area, cells=None, *, height_feet=None):
        cells = set(unit.occupied_cells()) if cells is None else set(cells)
        if self.botanical_context is None:
            return bool(cells.intersection((t.x, t.y) for t in area.tiles))
        from adventure.botanical_effect_volumes import layer_contact
        from adventure.botanical_flight_reach import physical_foot_height
        feet = physical_foot_height(self.botanical_context.geometry, unit) if height_feet is None else height_feet
        return layer_contact(self, area, cells, feet)

    def _web_areas(self):
        from game_botanical_scene_elapsed import local_source_areas
        return [(source,area) for source,area in local_source_areas(self)
            if area.ability_id=='web']

    def _web_cleanup(self, *, _web_areas=None):
        web_areas = self._web_areas() if _web_areas is None else _web_areas
        areas = {source.id:area for source,area in web_areas}
        for unit in self.units.values():
            for effect in list(unit.status_sources):
                if effect['spell']=='web' and (effect['source'] not in areas
                        or not self._web_contact(unit, areas[effect['source']])):
                    remove_status(unit,spell='web',source=effect['source'])

    def _web_enter(self, unit, previous_cells=(), *, previous_height_feet=None, _web_areas=None):
        if unit.controller=='scenery' or unit.dead:
            return
        web_areas = self._web_areas() if _web_areas is None else _web_areas
        self._web_cleanup(_web_areas=web_areas)
        for source,area in web_areas:
            cells={(t.x,t.y) for t in area.tiles}
            if (not self._web_contact(unit, area)
                    or self._web_contact(unit, area, previous_cells, height_feet=previous_height_feet)
                    or area.triggered.get(unit.id)==self.web_turn_serial):
                continue
            area.triggered[unit.id]=self.web_turn_serial
            if 'restrained' not in unit.condition_immunities and not self._status_save(unit,'DEX',unit_spell_save_dc(source),source=source, metamagic=source.spell_modifiers.get('web')):
                self._add_status(source,unit,'web',['restrained'],concentration=True)

    def _ignite_webs(self, tiles, source, *, height_feet=None, area_id=None):
        suppress = getattr(self, '_suppress_fireball_ignite_webs', None)
        if suppress is not None and suppress():
            return
        if source is None:
            return
        if self.botanical_context is not None and area_id is None and type(height_feet) is not int:
            raise ValueError('Measured Fire exposure requires its actual height or spell area.')
        cells=set(tiles)
        for _owner,area in self._web_areas():
            if area_id is not None and area.id != area_id:
                continue
            if self.botanical_context is not None:
                from adventure.botanical_effect_volumes import floor_layer_height
                floor = floor_layer_height(self, ((t.x,t.y) for t in area.tiles))
                if area_id is None and not floor <= height_feet < floor+5:
                    continue
            for tile in area.tiles:
                key=f'{tile.x},{tile.y}'
                if (tile.x,tile.y) in cells and key not in area.burning_tiles:
                    area.burning_tiles[key]={'source':source.id,'side':source.controller}

    def _web_turn_start(self, side, unit_id=None):
        self.web_turn_serial += 1
        web_areas = self._web_areas()
        for source,area in web_areas:
            expired=[]
            for key,fire in area.burning_tiles.items():
                from game_botanical_scene_elapsed import source_unit
                owner=source_unit(self,fire['source'])
                clock_id=owner.id if owner and not owner.dead else source.id
                clock_side=owner.controller if owner and not owner.dead else source.controller
                if clock_id==unit_id if unit_id is not None else clock_side==side:
                    expired.append(key)
            if expired:
                area.tiles=[t for t in area.tiles if f'{t.x},{t.y}' not in expired]
                for key in expired:
                    del area.burning_tiles[key]
        self._web_cleanup(_web_areas=web_areas)
        self._refresh_area_projection()
        if not web_areas:
            return
        for unit in list(self.units.values()):
            if not (unit.id==unit_id if unit_id is not None else unit.controller==side):
                continue
            burning = [(source,area) for source,area in web_areas
                if self._web_contact(unit, area) and any(f'{x},{y}' in area.burning_tiles for x,y in unit.occupied_cells())]
            if burning:
                source,_area=max(burning,key=lambda pair:pair[1].slot_level)
                damage=self._hurt(unit,self._cut_damage_roll(source,Dice(self.rng),Dice(self.rng).roll(2,4),'burning Web'),Dice(self.rng),damage_type='fire',source=source)
                self._push_log('damage',actor=source.name,target=unit.name,
                    text=f'Burning Web deals {damage} Fire damage to {unit.name}.',damage=damage)
                web_areas = self._web_areas()
            self._web_enter(unit, _web_areas=web_areas)

    def _split_web_moves(self, events, unit):
        support_split = getattr(self, '_support_split_web_moves', None)
        if support_split is not None:
            split = support_split(events, unit)
            if split is not None:
                return split
        from game_playback import PendingMove
        zones=[area for _,area in self._web_areas()]
        if not zones:
            return events
        result=[]
        for event in events:
            if not isinstance(event,PendingMove):
                result.append(event)
                continue
            last=0
            for index in range(1,len(event.path)):
                before=unit.model_copy(update={'position':unit.position.model_copy(update={'x':event.path[index-1][0],'y':event.path[index-1][1]})})
                after=unit.model_copy(update={'position':unit.position.model_copy(update={'x':event.path[index][0],'y':event.path[index][1]})})
                if any(not self._web_contact(before, zone) and self._web_contact(after, zone) for zone in zones):
                    result.append(replace(event,path=event.path[last:index+1],facings=event.facings[last:index]))
                    last=index
            if last<len(event.path)-1:
                result.append(replace(event,path=event.path[last:],facings=event.facings[last:]))
        return result
