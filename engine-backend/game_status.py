"""Status spells and contextual actions. SRD 5.2 Spell Descriptions / Glossary.

Canonical source: rules/SRD_CC_v5.2.pdf. Attribution and license: root NOTICE.
"""
from dataclasses import replace
from game_measured_playback import measured_playback
import math

from models import Vec2, ImpactSpec, AttackableUnit, AreaEffect
from srd.abilities import get_ability, legal_targets, enablement, unit_spell_save_dc
from srd.status_catalog import STATUS_SPELLS, AREA_SPELLS, CONTEXT_ACTIONS
from srd.status import sync_status, remove_status, charmed_by, active_sources
from srd.saves import resolve_save
from srd.dice import Dice
from srd.checks import resolve_skill_check
from los import has_los, occluder_cells


class StatusAbilityMixin:
    @measured_playback
    def _resolve_c2_spell(self, caster, ability, target):
        from srd.c2_catalog import ATTACKS
        if ability.id=='chromatic_orb':
            return self._offer_chromatic_type(caster,ability,target)
        if ability.id=='dragons_breath':
            from models import DecisionOption
            return self._offer_decision(caster,"Dragon's Breath",'Choose the damage type for the granted breath.',kind='dragon_type',
                options=[DecisionOption(id=kind,label=kind.title()) for kind in ('acid','cold','fire','lightning','poison')],
                data={'ability':ability,'target_id':target.id})
        if ability.id in ATTACKS:
            count, die, kind, melee = ATTACKS[ability.id]
            if ability.slot_level:
                count += ability.slot_level - 1
            return self._resolve_spell_attack(caster, ability, target, damage_dice=count,
                damage_die=die, damage_type=kind, damage_modifier=0, melee=melee)
        dice = Dice(self.rng)
        if ability.id == 'false_life' and caster.temp_hp >= 12 + 5 * (ability.slot_level-1):
            raise ValueError('Your current temporary HP cannot be improved by this cast.')
        self._spend_cast(caster, ability)
        if ability.id == 'protection_from_evil_and_good':
            self._begin_concentration(caster, ability, [target])
            self._add_status(caster, target, ability.id, [ability.id], concentration=True)
        elif ability.id == 'spare_the_dying':
            from srd.dying import stabilize
            stabilize(target, dice)
        elif ability.id == 'false_life':
            from srd.c5_warlock import has_invocation, is_warlock
            if is_warlock(caster) and has_invocation(caster, 'fiendish_vigor') and ability.slot_level == 1:
                caster.temp_hp = max(caster.temp_hp, 12)
            else:
                caster.temp_hp = max(caster.temp_hp, dice.roll(2, 4) + 4 + 5*(ability.slot_level-1))
        elif ability.id == 'inflict_wounds':
            damage = self._cut_damage_roll(caster, dice, sum(self._maybe_empower(caster, dice.roll_faces(ability.slot_level+1, 10), 10)), ability.label)
            saved = self._status_save(target, 'CON', unit_spell_save_dc(caster, ability.id))
            dealt = self._hurt(target, damage//2 if saved else damage, dice, damage_type='necrotic', source=caster, spell=ability.id)
            self._push_log('damage', actor=caster.name, target=target.name,
                text=f'Inflict Wounds deals {dealt} Necrotic damage to {target.name}.', damage=dealt)
        self._disarm()
        self._queue_ability_playback(caster, target, ability=ability, outcome='hit',
            impact=ImpactSpec(style='buff', asset=ability.id, origin=Vec2(x=caster.position.x,y=caster.position.y),
                target=Vec2(x=target.position.x,y=target.position.y)))
        return self.to_state()

    @staticmethod
    def _thunderwave_anchor(caster, x, y):
        # Cube origin lies on a face; the origin is excluded. Rules Glossary â†’
        # Cube, rules/SRD_CC_v5.2.pdf. Anchor uses the existing square preview.
        cx, cy = caster.position.x, caster.position.y
        return ((cx in {x-1, x+3} and y <= cy < y+3)
                or (cy in {y-1, y+3} and x <= cx < x+3))

    @measured_playback
    def _resolve_c2_area(self, caster, ability, aim, candidates, action):
        """Named Spell Descriptions, rules/SRD_CC_v5.2.pdf; see NOTICE."""
        if action.target_id is not None or action.target_ids is not None:
            raise ValueError('This spell affects every eligible occupant; targets cannot be excluded.')
        if aim not in self._area_aim_tiles(caster, ability):
            raise ValueError('That area is no longer available.')
        cells = self._area_shape(caster, ability, aim)
        if not candidates or not cells and self.botanical_context is None:
            raise ValueError('No creature can be affected in that area.')
        volume, cover_facts = None, {}
        if self.botanical_context is not None:
            from adventure.botanical_spell_volumes import actual_volume, effect_origin_cover
            volume = actual_volume(self, caster, ability, aim)
            cover_facts = {target.id: effect_origin_cover(self, caster, volume, target)
                           for target in candidates if target.controller != 'scenery'}
        if any(charmed_by(caster, target) for target in candidates):
            raise ValueError('Charmed creatures cannot harm their charmer.')
        from srd.status import damage_after_traits
        kind = 'fire' if ability.id == 'burning_hands' else 'acid' if ability.id == 'acid_splash' else 'thunder'
        breath = next((e for e in active_sources(caster) if e['spell']=='dragons_breath'),None) if ability.id=='exhale_dragon_breath' else None
        if ability.id=='exhale_dragon_breath':
            if breath is None:
                raise ValueError('Dragon’s Breath is no longer active.')
            kind = breath['damage_type']
        if ability.id != 'faerie_fire' and ability.metamagic != 'transmuted' and not any(
                damage_after_traits(target, 100, kind)
                or ability.id == 'thunderwave' and self._push_options(caster, target)
                or ability.id == 'burning_hands' and target.controller == 'scenery'
                for target in candidates):
            raise ValueError('Every creature in that area is immune to this damage.')
        from srd.metamagic import begin
        begin(self, caster, ability, targets=candidates)
        self._spend_cast(caster, ability)
        self._begin_concentration(caster, ability, candidates)
        if not breath:
            kind = caster.metamagic_cast.get('damage_type', kind)
        dice = Dice(self.rng)
        count = ability.slot_level + (2 if ability.id == 'burning_hands' else 1)
        die = 6 if ability.id == 'burning_hands' else 8
        if ability.id == 'acid_splash':
            from srd.c5_cantrips import damage_count
            count, die = damage_count(ability.id, caster.class_level, 1), 6
        if breath:
            count,die = breath['slot']+1,6
        faces = self._maybe_empower(caster, dice.roll_faces(count, die), die) if ability.id != 'faerie_fire' else []
        if faces and hasattr(self, '_tier4_apply_overchannel'):
            oc = self._tier4_apply_overchannel(caster, ability, dice, dice_count=len(faces), die_sides=die)
            if oc is not None:
                faces = oc
        total = self._cut_damage_roll(caster, dice, sum(faces), ability.label) if faces else 0
        dc = unit_spell_save_dc(caster, ability.id)
        if breath:
            dc=breath['dc']
        for target in candidates:
            if target.controller == 'scenery':
                if ability.id == 'faerie_fire':
                    self._add_status(caster, target, ability.id, ['faerie_fire'], concentration=True,
                        color=action.effect_color or 'violet')
                elif ability.id == 'burning_hands':
                    target.object_burning = True
                    self._push_log('spell', actor=caster.name, target=target.name,
                        text=f'{ability.label} ignites {target.name}.')
                elif ability.id == 'thunderwave':
                    options = self._push_options(caster, target)
                    if options:
                        destination = options[-1].target
                        target.position.x, target.position.y = destination.x, destination.y
                elif ability.id == 'shatter':
                    from game_monster_web import MonsterWebObject
                    from game_authored_object_attack import AuthoredObjectUnit
                    if isinstance(target, (MonsterWebObject, AuthoredObjectUnit)):
                        # Shatter p161 / Giant Spider p351, SRD_CC_v5.2.pdf:
                        # damage actual object owners, never only their projections.
                        damage = self._hurt(target,total,dice,damage_type=kind,
                                            source=caster,spell=ability.id)
                    else:
                        damage = damage_after_traits(target, total, kind)
                        target.hp = max(0, target.hp - damage)
                    self._push_log('damage', actor=caster.name, target=target.name,
                        text=f'Shatter deals {damage} Thunder damage to {target.name}.', damage=damage)
                continue
            from srd.w4_wards import effective_creature_type
            save = resolve_save(dice, target=target, ability=ability.save_ability,
                score=target.dexterity if ability.save_ability == 'DEX' else target.constitution,
                dc=dc, source=caster, units=self.units.values(),
                extra=dice.roll(1, 4) if 'blessed' in target.conditions else 0,
                disadvantage=ability.id == 'shatter' and effective_creature_type(target) == 'construct',
                botanical_context=self.botanical_context, effect_cover=cover_facts.get(target.id))
            self._push_log('save', actor=target.name,
                text=f'{target.name}: {ability.save_ability} save {save.total} vs {dc} — {"success" if save.success else "failure"}.',
                save_ability=ability.save_ability, save_dc=dc, save_success=save.success)
            if ability.id == 'faerie_fire':
                if not save.success and caster.concentrating_ability == ability.id:
                    self._add_status(caster, target, ability.id, ['faerie_fire'], concentration=True,
                        color=action.effect_color or 'violet')
                continue
            from srd.feature_rules import potent_cantrip
            is_potent = ability.id == 'acid_splash' and save.success and potent_cantrip(caster, ability)
            amount = total // 2 if save.success else total
            if ability.id == 'acid_splash' and save.success and not is_potent:
                amount = 0
            dealt = self._hurt(target, amount, dice,
                damage_type=kind, source=caster, spell=ability.id)
            potent_note = ' (Potent Cantrip)' if is_potent else ''
            self._push_log('damage', actor=caster.name, target=target.name,
                text=f'{ability.label}{potent_note} deals {dealt} {kind} damage to {target.name}.',
                damage=dealt, damage_faces=list(faces), attack_name=ability.label)
            if ability.id == 'thunderwave' and not save.success:
                options = self._push_options(caster, target)
                if options:
                    for option in options:
                        previous_cells=set(target.occupied_cells())
                        destination = option.target
                        target.position.x, target.position.y = destination.x, destination.y
                        self._web_enter(target,previous_cells)
                    from srd.grapple import refresh_grapples
                    refresh_grapples(self.units.values())
        if ability.id == 'thunderwave':
            self._push_log('spell', actor=caster.name, text='Thunderwave is audible out to 300 ft.')
            self.environment_events.append('thunderwave_noise')
        if (ability.id == 'burning_hands' or breath) and kind == 'fire':
            if self.botanical_context is None:
                self._ignite_webs(((t.x,t.y) for t in cells),caster)
            else:
                from adventure.botanical_spell_volumes import energy_blocks, layer_exposed
                from adventure.botanical_effect_volumes import actual_floor_layers
                blocks = energy_blocks(self, caster)
                for _, area, tiles, height in actual_floor_layers(self):
                    if area.ability_id == 'web':
                        touched = [cell for cell in tiles
                            if layer_exposed(volume,cell,height,5,blocks)]
                        self._ignite_webs(touched, caster, area_id=area.id)
        self._disarm()
        self._recompute_reachable(caster)
        self._queue_ability_playback(caster, candidates[0], ability=ability, outcome='hit',
            target_ids=[u.id for u in candidates], impact=ImpactSpec(style='buff', asset=f'exhale_dragon_breath_{kind}' if breath else ability.id,
                origin=Vec2(x=caster.position.x, y=caster.position.y), target=aim, tiles=cells))
        return self.to_state()

    def _refresh_area_projection(self):
        # Quiet-scene Revivify wrappers own deferred spell consent only, never
        # room darkness, fog, webs, or cover (owned by the active spatial scene).
        if (getattr(self, '_quiet_revival_birth', None) is not None
                or getattr(self, '_quiet_revival_frame', None) is not None):
            return
        from srd.hunter_devotion import light_cells
        from srd.sheets import has_darkvision
        darkness = {(t.x,t.y) for source in self.units.values() for area in source.area_effects
                    if area.ability_id == 'darkness' for t in area.tiles}
        if darkness and hasattr(self, '_dispel_light_in_darkness'):
            self._dispel_light_in_darkness(darkness)
        bright, dim = light_cells(self)
        from game_botanical_scene_elapsed import local_source_areas
        local_areas = list(local_source_areas(self))
        fog = {(t.x,t.y) for _,area in local_areas
               if area.ability_id in {'fog_cloud', 'sleet_storm', 'stinking_cloud', 'wall_of_fire', 'wall_of_stone', 'wall_of_thorns', 'cloudkill'} for t in area.tiles}
        lightly_obscured = (
            {(t.x, t.y) for _, area in local_areas if area.ability_id == 'web' for t in area.tiles}
            | {(t.x, t.y) for _, area in local_areas if area.ability_id == 'insect_plague' for t in area.tiles}
        )
        from srd.epic_boons import blindsight_range_squares, truesight_range_squares
        for unit in self.units.values():
            radius = unit.darkvision_feet // 5
            if not unit.equipment_managed and has_darkvision(unit.kind):
                radius = max(radius, 12)
            if 'darkvision' in unit.conditions:
                radius = max(radius, 30)
            ts_range = truesight_range_squares(unit)
            bs_range = blindsight_range_squares(unit)
            ds_range = 24 if 'devils_sight' in unit.senses else 0
            see_dark_range = max(ts_range, bs_range, ds_range)
            ux, uy = unit.position.x, unit.position.y
            unit.unlit_cells = {
                (x, y)
                for x in range(self.grid.width)
                for y in range(self.grid.height)
                if self.arena_dark
                and (x, y) not in (bright | dim)
                and math.hypot(x - ux, y - uy) > radius + 1e-9
                and (see_dark_range == 0 or max(abs(x - ux), abs(y - uy)) > see_dark_range)
            }
            illusion_cells: set[tuple[int, int]] = set()
            for source in self.units.values():
                for area in source.area_effects:
                    if area.ability_id == 'silent_image' or (
                        area.ability_id == 'minor_illusion' and area.meta.get('mode') == 'image'
                    ):
                        if unit.id != area.source_id and unit.id not in area.meta.get('disbelieved_by', []):
                            for t in area.tiles:
                                if ts_range == 0 or max(abs(t.x - ux), abs(t.y - uy)) > ts_range:
                                    illusion_cells.add((t.x, t.y))
            obscuring_darkness = {
                cell for cell in darkness
                if see_dark_range == 0 or max(abs(cell[0] - ux), abs(cell[1] - uy)) > see_dark_range
            }
            # Physical obscurement (Fog Cloud, Stinking Cloud, Cloudkill, Sleet Storm, Walls)
            # ALWAYS obscures sight even with Truesight (SRD 5.2 Rules Glossary → Truesight p. 192).
            unit.obscured_cells = fog | obscuring_darkness | illusion_cells
            unit.lightly_obscured_cells = set(lightly_obscured)
            unit.terrain_cover = getattr(self, 'mechanical_cover', {})
        self._sync_silence_units()

    def disperse_fog(self, tiles):
        """Fog Cloud: a source-declared strong wind disperses intersecting clouds."""
        cells = set(tiles)
        from game_botanical_scene_elapsed import local_source_areas
        sources = {source.id: source for source, area in local_source_areas(self)
                   if area.ability_id in {'fog_cloud', 'stinking_cloud'}
                   and cells.intersection((tile.x, tile.y) for tile in area.tiles)}
        for source in sources.values():
            self._end_concentration(source.id)
        self._refresh_area_projection()

    def _available_ability_ids(self, unit):
        from srd.abilities import granted_ability_ids_for
        from srd.w4_utility import beast_parley_status
        from srd.wave_d2 import (
            active_familiar_of,
            active_unseen_servant_of,
            goodberry_source_for,
        )
        if unit.summon_kind == "familiar":
            extras = ("stand",) if "prone" in unit.conditions else ()
            return ("familiar_help", *extras)
        if unit.summon_kind == "steed":
            extras = ("stand",) if "prone" in unit.conditions else ()
            return (*unit.granted_abilities, *extras)
        if unit.summon_kind == "unseen_servant":
            return ()
        interactions = ('authored_interaction',) if self._interaction_options(unit) else ()
        parley = ('parley_beasts',) if beast_parley_status(self, unit)[0] else ()
        roster = list(self.units.values())
        dynamic: list[str] = []
        if goodberry_source_for(unit, roster) is not None:
            dynamic.append("eat_goodberry")
        if active_familiar_of(unit, roster) is not None:
            dynamic.append("familiar_dismiss")
        elif unit.familiar_state.get("active") and unit.familiar_state.get("dismissed"):
            dynamic.append("familiar_reappear")
        if active_unseen_servant_of(unit, roster) is not None:
            dynamic.extend(("command_unseen_servant", "unseen_servant_dismiss"))
        if any(
            u.id != unit.id and u.controller == unit.controller
            and {"hypnotic_pattern", "eyebite_asleep"} & set(u.conditions)
            for u in roster
        ):
            dynamic.append("shake_awake")
        if "burning" in unit.conditions:
            dynamic.append("extinguish_burning")
        from game_spells_l4_l6.programmed_illusion import followups
        dynamic.extend(followups(self, unit))
        return tuple(dict.fromkeys((*granted_ability_ids_for(unit), *dynamic, *parley, *interactions, *sorted(CONTEXT_ACTIONS))))
    def _add_status(self, caster, target, spell, conditions, *, rounds=None, **extra):
        # Multiple casters retain separate lifetimes; identical benefits do not stack.
        from srd.spells_l4_l6.magic_jar import soul_only
        if soul_only(target):
            return
        from srd.status import protected_condition
        conditions = [condition for condition in conditions if not protected_condition(target, caster, condition)]
        if not conditions:
            return
        remove_status(target, spell=spell, source=caster.id)
        meta = caster.metamagic_cast if caster.metamagic_cast.get('spell') == spell else {}
        extra.setdefault('metamagic', dict(meta))
        if rounds is None and meta.get('modifier') == 'extended':
            rounds = meta['duration']
        target.status_sources.append(dict(spell=spell, source=caster.id,
            side=caster.controller, conditions=conditions,
            rounds=rounds if rounds is not None else get_ability(spell).duration_rounds,
            dc=unit_spell_save_dc(caster, spell), **extra))
        sync_status(target)
        self._end_incapacitated_wild_shape(target)
        if "incapacitated" in target.conditions:
            self._end_concentration(target.id)
            from srd.grapple import refresh_grapples
            refresh_grapples(self.units.values())
        if "unconscious" in conditions:
            if "prone" not in target.conditions:
                target.conditions.append("prone")
            target.dropped_weapon = True
            target.dropped_weapon_at = Vec2(x=target.position.x, y=target.position.y)

    def _status_save(self, target, ability, dc, *, advantage=False, condition=None, source=None, metamagic=None):
        score = {"STR": "strength", "DEX": "dexterity", "CON": "constitution", "INT": "intelligence", "WIS": "wisdom", "CHA": "charisma"}[ability]
        protected = metamagic or {}
        if protected.get('modifier') == 'careful' and target.id in protected.get('targets', []):
            return True
        heightened = protected.get('modifier') == 'heightened' and target.id in protected.get('targets', [])
        result = resolve_save(Dice(self.rng), score=getattr(target, score), dc=dc, disadvantage=heightened,
            ability=ability, target=target, advantage=advantage, condition=condition, source=source, units=self.units.values(),
            botanical_context=self.botanical_context,
            extra=Dice(self.rng).roll(1, 4) if "blessed" in target.conditions else 0)
        self._push_log("save", actor=target.name, text=f"{target.name}: {ability} save {result.total} vs {dc} — {'success' if result.success else 'failure'}.",
            save_ability=ability, save_dc=dc, save_success=result.success)
        return result.success

    def _status_break_invisibility(self, unit, *, reason="action"):
        # Spell Descriptions → Mislead, rules/SRD_CC_v5.2.pdf p. 150.
        # A non-spell Magic action (including moving the double) is safe.
        if unit.concentrating_ability == "mislead" and reason not in {"Magic action", "downed"}:
            from game_spells_l4_l6.mislead import break_mislead_invisibility
            break_mislead_invisibility(self, unit, reason=reason)
        remove_status(unit, spell="invisibility")
        self._prune_status_concentration()

    def _prune_status_concentration(self):
        from game_botanical_scene_elapsed import source_units
        for caster in source_units(self):
            spell = caster.concentrating_ability
            if spell not in {"sleep", "invisibility", "ensnaring_strike", "bane", "hideous_laughter", "heat_metal", "suggestion", "levitate"}:
                continue
            remaining = [u.id for u in source_units(self) if any(
                e["spell"] == spell and e["source"] == caster.id for e in u.status_sources)]
            caster.concentration_target_ids = remaining
            if not remaining:
                self._end_concentration(caster.id)

    def _status_damage(self, unit, amount, source=None):
        if amount <= 0:
            return
        remove_status(unit, spell="sleep")
        self._prune_status_concentration()
        if source is not None:
            self._status_break_invisibility(source, reason="dealing damage")
            for effect in list(unit.status_sources):
                if effect["spell"] in {'charm_person', 'animal_friendship', 'suggestion'} and effect["side"] == source.controller:
                    remove_status(unit, spell=effect['spell'], source=effect["source"])
                    self._push_log("spell", actor=unit.name, text=f"Allied damage ends {get_ability(effect['spell']).label} on {unit.name}.")
                    self._prune_status_concentration()

    def _status_tick(self, side, *, end=False, unit_id=None):
        from game_botanical_scene_elapsed import native_phase_consumed, source_unit
        if native_phase_consumed(self, 'status_end' if end else 'status_start', unit_id):
            return
        if not end:
            self._web_turn_start(side,unit_id)
        for unit in list(self.units.values()):
            for effect in list(unit.status_sources):
                if effect not in unit.status_sources:
                    continue
                spell = effect["spell"]
                if effect.get('spell') == 'cunning_strike_poison':
                    if end:
                        self._tick_c5_poison_source(unit, effect, side, end=True, unit_id=unit_id)
                    continue
                if spell in {'zero_hp', 'grapple', 'monster_web', 'continual_flame', 'gentle_repose', 'arcanists_magic_aura'} or effect.get('permanent'):
                    continue  # HP/grapple/native-object/until-dispelled/long O(1) lifecycle owns expiry.
                if 'target_turn_starts' in effect:
                    if not end and (unit.id == unit_id if unit_id is not None else unit.controller == side):
                        effect['target_turn_starts'] -= 1
                        if effect['target_turn_starts'] <= 0:
                            remove_status(unit, spell=spell, source=effect['source'])
                    continue
                if end and (unit.id == unit_id if unit_id is not None else unit.controller == side):
                    if "target_turn_ends" in effect:
                        # "Until the end of its next turn" (Ghoul Claw, BM12).
                        effect["target_turn_ends"] -= 1
                        if effect["target_turn_ends"] <= 0:
                            remove_status(unit, spell=spell, source=effect["source"])
                            sync_status(unit)
                        continue
                    if spell == "blindness_deafness" and self._status_save(unit, "CON", effect["dc"], metamagic=effect.get("metamagic")):
                        remove_status(unit, spell=spell, source=effect["source"])
                        continue
                    if spell == "hideous_laughter" and self._status_save(unit, "WIS", effect["dc"], condition="incapacitated", source=self.units.get(effect["source"]), metamagic=effect.get("metamagic")):
                        remove_status(unit, spell=spell, source=effect["source"])
                        self._push_log("spell", actor=unit.name, text=f"{unit.name} shakes off Hideous Laughter.")
                        continue
                    if spell == "sleep" and effect.get("stage") == "drowsy":
                        effect["save_ends_left"] = effect.get("save_ends_left", 1) - 1
                    if spell == "sleep" and effect.get("stage") == "drowsy" and effect["save_ends_left"] <= 0:
                        if self._status_save(unit, "WIS", effect["dc"], metamagic=effect.get("metamagic")):
                            remove_status(unit, spell=spell, source=effect["source"])
                        else:
                            effect["stage"] = "asleep"
                            effect["conditions"] = ["unconscious", "incapacitated"]
                            if "prone" not in unit.conditions:
                                unit.conditions.append("prone")
                            unit.dropped_weapon = True
                            unit.dropped_weapon_at = Vec2(x=unit.position.x, y=unit.position.y)
                        sync_status(unit)
                if not end and (unit.id == unit_id if unit_id is not None else unit.controller == side) and spell == "ensnaring_strike" and any(effect is e for e in active_sources(unit)):
                    source = source_unit(self, effect["source"])
                    self._hurt(unit, self._cut_damage_roll(source, Dice(self.rng), Dice(self.rng).roll(effect.get("slot", 1), 6), "Ensnaring Strike"), Dice(self.rng), damage_type="piercing", source=source)
                if (not end and spell == 'animal_friendship'
                        and (source_unit(self, effect['source']) is None
                             or source_unit(self, effect['source']).dead)
                        and (unit.id == unit_id if unit_id is not None else unit.controller == side)):
                    effect["rounds"] -= 1
                    if effect["rounds"] <= 0:
                        remove_status(unit, spell=spell, source=effect["source"])
            sync_status(unit)
            self._end_incapacitated_wild_shape(unit)
        from game_botanical_scene_elapsed import tick_actual_status_source_clock
        tick_actual_status_source_clock(self, side, end=end, unit_id=unit_id)
        if end and not self.initiative_order and unit_id is None:
            for unit in list(self.units.values()):
                if unit.controller == side:
                    self._wave_b_end_turn(unit)
                    self._wave_c_end_turn(unit)
        self._prune_status_concentration()

    def _area_aim_tiles(self, caster, ability):
        fireball_aims = getattr(self, "_c5_fireball_area_aim_tiles", None)
        if fireball_aims is not None:
            handled = fireball_aims(caster, ability)
            if handled is not None:
                return handled
        from srd.metamagic import effective
        ability = effective(caster, ability)
        from srd.wave_b import WAVE_B_AREAS
        from srd.wave_c import WAVE_C_AREAS
        from srd.wave_d import WAVE_D_AREAS
        from srd.wave_d2 import WAVE_D2_AREAS
        from srd.w4_utility import W4_UTILITY_AREAS
        from srd.w4_illusion import W4_BATCH_E_AREAS
        from srd.c5_l3_spells import C5_L3_AREAS
        from srd.c5_l3_remaining import L3_REMAINING_AREAS
        from srd.c5_l4_l6_spells import L4_L6_AREAS
        from srd.c5_tier4 import TIER4_AREAS
        from srd.spells_l7_l9 import L7_L9_AREAS
        if ability.id in L7_L9_AREAS:
            from game_spells_l7_l9 import run_valid_area_origins
            valid = run_valid_area_origins(self, caster, ability)
            if valid is not None:
                return [Vec2(x=x, y=y) for x, y in valid]
            origin = (caster.position.x, caster.position.y)
            reach = max(1, ability.range_feet // 5)
            return [
                Vec2(x=x, y=y)
                for x in range(self.grid.width) for y in range(self.grid.height)
                if max(abs(x - origin[0]), abs(y - origin[1])) <= reach
            ]
        if ability.id in TIER4_AREAS:
            origin = (caster.position.x, caster.position.y)
            reach = max(1, ability.range_feet // 5)
            return [
                Vec2(x=x, y=y)
                for x in range(self.grid.width) for y in range(self.grid.height)
                if max(abs(x - origin[0]), abs(y - origin[1])) <= reach
            ]
        if ability.id in L3_REMAINING_AREAS:
            valid = self._c5_l3_rem_valid_area_origins(caster, ability)
            if valid is not None:
                return [Vec2(x=x, y=y) for x, y in valid]
            origin = (caster.position.x, caster.position.y)
            reach = max(1, ability.range_feet // 5)
            return [
                Vec2(x=x, y=y)
                for x in range(self.grid.width) for y in range(self.grid.height)
                if max(abs(x - origin[0]), abs(y - origin[1])) <= reach
            ]
        if ability.id in L4_L6_AREAS:
            valid = self._c5_l4_l6_valid_area_origins(caster, ability)
            if valid is not None:
                return [Vec2(x=x, y=y) for x, y in valid]
            origin = (caster.position.x, caster.position.y)
            reach = max(1, ability.range_feet // 5)
            return [
                Vec2(x=x, y=y)
                for x in range(self.grid.width) for y in range(self.grid.height)
                if max(abs(x - origin[0]), abs(y - origin[1])) <= reach
            ]
        if ability.id in C5_L3_AREAS:
            valid = self._c5_l3_valid_area_origins(caster, ability)
            if valid is not None:
                return [Vec2(x=x, y=y) for x, y in valid]
            origin = (caster.position.x, caster.position.y)
            reach = max(1, ability.range_feet // 5)
            return [
                Vec2(x=x, y=y)
                for x in range(self.grid.width) for y in range(self.grid.height)
                if max(abs(x - origin[0]), abs(y - origin[1])) <= reach
                and (ability.id != "lightning_bolt" or (x, y) != origin)
            ]
        if ability.id in WAVE_B_AREAS:
            return self._wave_b_area_aim_tiles(caster, ability)
        if ability.id in WAVE_C_AREAS:
            return self._wave_c_area_aim_tiles(caster, ability)
        if ability.id in WAVE_D_AREAS:
            return self._wave_d_area_aim_tiles(caster, ability)
        if ability.id in WAVE_D2_AREAS:
            return self._wave_d2_area_aim_tiles(caster, ability)
        if ability.id in W4_UTILITY_AREAS | W4_BATCH_E_AREAS:
            return self._w4_area_aim_tiles(caster, ability)
        origin = (caster.position.x, caster.position.y)
        if self.botanical_context is not None:
            from adventure.botanical_sight import clear_path_to_floor, floor_point_distance_feet
            from adventure.botanical_spell_volumes import CONES, actual_volume, energy_blocks, energy_reaches
            geometry = self.botanical_context.geometry
            blocked = {(p.x, p.y) for p in geometry.blocked_cells}
            cells = [(p.x, p.y) for p in geometry.surfaces if (p.x, p.y) not in blocked]
            if ability.id in CONES or ability.id == 'thunderwave':
                # Vec2 chooses a horizontal direction/adjacent cube face for
                # these Self areas. It does not aim the effect down at the floor.
                from adventure.botanical_flight_reach import physical_foot_height
                height = physical_foot_height(geometry, caster)
                result = []
                for x, y in cells:
                    if (max(abs(x-origin[0]), abs(y-origin[1])) > ability.range_feet//5
                            or ability.id in CONES and (x,y) == origin
                            or ability.id == 'thunderwave' and not self._thunderwave_anchor(caster,x,y)):
                        continue
                    volume = actual_volume(self, caster, ability, Vec2(x=x,y=y))
                    if energy_reaches(volume, ((x+.5)*5,(y+.5)*5,height), energy_blocks(self,caster)):
                        result.append(Vec2(x=x,y=y))
                return result
            return [Vec2(x=x, y=y) for x, y in cells
                if floor_point_distance_feet(self.botanical_context, caster, (x, y)) <= ability.range_feet
                and (ability.id not in {'color_spray', 'burning_hands','exhale_dragon_breath'} or (x, y) != origin)
                and (ability.id != 'thunderwave' or self._thunderwave_anchor(caster, x, y))
                and clear_path_to_floor(self.botanical_context, caster, (x, y), self.units.values())]
        blockers = occluder_cells((u for u in self.units.values() if u.controller == "scenery"), caster.id, "")
        return [Vec2(x=x, y=y) for x in range(self.grid.width) for y in range(self.grid.height)
            if (max(abs(x-origin[0]), abs(y-origin[1])) <= ability.range_feet // 5
                if ability.id == 'thunderwave' or ability.range_feet <= 5
                else math.hypot(x-origin[0], y-origin[1]) <= ability.range_feet / 5.0 + 1e-9)
            and (ability.id not in {'color_spray', 'burning_hands','exhale_dragon_breath'} or (x, y) != origin)
            and (ability.id != 'thunderwave' or self._thunderwave_anchor(caster, x, y))
            and (origin == (x, y) or has_los(origin, (x, y), blockers)) and (x, y) not in blockers]

    def _area_shape(self, caster, ability, aim):
        from game_action_dispatch import AREA_SHAPE_HOOKS, dispatch_first_handled

        handled = dispatch_first_handled(self, AREA_SHAPE_HOOKS, caster, ability, aim)
        if handled is not None:
            return handled
        if ability.id == "fear":
            return self._fear_area_shape(caster, aim)
        from srd.wave_b import WAVE_B_AREAS
        from srd.wave_c import WAVE_C_AREAS
        from srd.wave_d import WAVE_D_AREAS
        from srd.wave_d2 import WAVE_D2_AREAS
        from srd.w4_utility import W4_UTILITY_AREAS
        from srd.w4_illusion import W4_BATCH_E_AREAS
        from srd.c5_l3_spells import C5_L3_AREAS
        from srd.c5_l3_remaining import L3_REMAINING_AREAS
        from srd.c5_l4_l6_spells import L4_L6_AREAS
        from srd.c5_tier4 import TIER4_AREAS
        from srd.spells_l7_l9 import L7_L9_AREAS
        if ability.id in L7_L9_AREAS:
            from game_spells_l7_l9 import run_area_preview
            preview = run_area_preview(self, caster, ability, aim)
            return [Vec2(x=x, y=y) for x, y in preview[0]] if preview else []
        if ability.id in TIER4_AREAS:
            t4 = self._tier4_area_shape(caster, ability, aim)
            return t4 if t4 is not None else []
        if ability.id in L3_REMAINING_AREAS:
            preview = self._c5_l3_rem_area_preview(caster, ability, aim)
            return [Vec2(x=x, y=y) for x, y in preview[0]] if preview else []
        if ability.id in L4_L6_AREAS:
            preview = self._c5_l4_l6_area_preview(caster, ability, aim)
            return [Vec2(x=x, y=y) for x, y in preview[0]] if preview else []
        if ability.id in C5_L3_AREAS:
            preview = self._c5_l3_area_preview(caster, ability, aim)
            return [Vec2(x=x, y=y) for x, y in preview[0]] if preview else []
        if ability.id in WAVE_B_AREAS:
            return self._wave_b_area_shape(caster, ability, aim)
        if ability.id in WAVE_C_AREAS:
            return self._wave_c_area_shape(caster, ability, aim)
        if ability.id in WAVE_D_AREAS:
            return self._wave_d_area_shape(caster, ability, aim)
        if ability.id in WAVE_D2_AREAS:
            return self._wave_d2_area_shape(caster, ability, aim)
        if ability.id in W4_UTILITY_AREAS | W4_BATCH_E_AREAS:
            return self._w4_area_shape(caster, ability, aim)
        if self.botanical_context is not None:
            from adventure.botanical_spell_volumes import SUPPORTED, actual_volume, floor_projection
            if ability.id in SUPPORTED:
                return floor_projection(self, caster, actual_volume(self, caster, ability, aim))
        origin = (caster.position.x, caster.position.y)
        dx, dy = aim.x-origin[0], aim.y-origin[1]
        length = math.hypot(dx, dy)
        cells = []
        blockers = occluder_cells((u for u in self.units.values() if u.controller == "scenery"), caster.id, "")
        for x in range(self.grid.width):
            for y in range(self.grid.height):
                if ability.id in {'sleep', 'fog_cloud', 'shatter', 'acid_splash'}:
                    radius = 1 if ability.id in {'sleep', 'acid_splash'} else 2 if ability.id == 'shatter' else 4 * ability.slot_level
                    inside = math.hypot(x-aim.x, y-aim.y) <= radius + 1e-9
                    center = (aim.x, aim.y)
                elif ability.id in {'entangle', 'faerie_fire', 'thunderwave', 'web'}:
                    width = 3 if ability.id == 'thunderwave' else 4
                    inside = aim.x <= x < aim.x + width and aim.y <= y < aim.y + width
                    if ability.id in {'entangle','web'}:
                        inside &= (x,y) not in self.void_tiles
                    center = (aim.x, aim.y)
                else:
                    along = ((x-origin[0])*dx + (y-origin[1])*dy) / max(length, 1)
                    across = abs((x-origin[0])*dy - (y-origin[1])*dx) / max(length, 1)
                    inside = 0 < along <= 3.001 and across <= along / 2 + 0.001
                    center = origin
                object_area = ability.id in {'burning_hands', 'thunderwave', 'faerie_fire', 'shatter'}
                if inside and (object_area or (x, y) not in blockers) and (center == (x, y) or has_los(center, (x, y), blockers - {(x, y)} if object_area else blockers)):
                    cells.append(Vec2(x=x, y=y))
        return cells

    def _area_occupants(self, caster, ability, aim):
        from game_action_dispatch import AREA_OCCUPANTS_HOOKS, dispatch_first_handled

        handled = dispatch_first_handled(self, AREA_OCCUPANTS_HOOKS, caster, ability, aim)
        if handled is not None:
            return handled
        if self.botanical_context is not None:
            from adventure.botanical_spell_volumes import SUPPORTED, actual_volume, exposed_cells
            if ability.id in SUPPORTED:
                volume = actual_volume(self, caster, ability, aim)
                return [u for u in self.units.values() if not u.dead and (u.controller != 'scenery'
                    or ability.id == 'faerie_fire'
                    or ability.id == 'burning_hands' and u.object_flammable and not u.object_burning
                    or ability.id == 'thunderwave' and u.object_unsecured
                    or ability.id == 'shatter' and u.object_damageable and not u.object_magical and u.hp > 0)
                    and exposed_cells(self, caster, volume, u,
                        entire=ability.id == 'thunderwave' and u.controller == 'scenery')]
        from srd.spells_l4_l6.wind_walk import above_ground_effects
        cells = {(v.x, v.y) for v in self._area_shape(caster, ability, aim)}
        if self.botanical_context is not None and ability.id in {'web', 'entangle'}:
            from adventure.botanical_effect_volumes import floor_layer_height
            from adventure.botanical_flight_reach import physical_foot_height
            height = floor_layer_height(self, cells)
            return [u for u in self.units.values() if not u.dead and u.controller != 'scenery'
                and cells.intersection(u.occupied_cells())
                and height <= physical_foot_height(self.botanical_context.geometry, u)
                    < height + (5 if ability.id == 'web' else 1)]
        return [u for u in self.units.values() if not u.dead and (u.controller != 'scenery'
            or ability.id == 'faerie_fire'
            or ability.id == 'burning_hands' and u.object_flammable and not u.object_burning
            or ability.id == 'thunderwave' and u.object_unsecured
            or ability.id == 'shatter' and u.object_damageable and not u.object_magical and u.hp > 0)
            and cells.intersection(u.occupied_cells()) and not above_ground_effects(u)]

    @measured_playback
    def _cast_status_area(self, caster, ability, action):
        from game_ability_dispatch import cast_status_area_dispatch

        return cast_status_area_dispatch(self, caster, ability, action)

    @measured_playback
    def _resolve_status_spell(self, caster, ability, targets, action=None):
        spell = ability.id
        if len(targets) == 1 and spell not in {"ice_knife", "true_strike"}:
            if self._check_sanctuary_spell(caster, ability, targets[0]):
                return self.to_state()
        if spell in {'command', 'alter_self'}:
            return self._resolve_focused_spell(caster, ability, targets)
        from srd.c2_catalog import C2_SPELLS
        if spell in C2_SPELLS:
            return self._resolve_c2_spell(caster, ability, targets[0])
        from srd.wave_b import WAVE_B_SPELLS
        if spell in WAVE_B_SPELLS:
            return self._resolve_wave_b_spell(caster, ability, targets, action)
        from srd.wave_c import WAVE_C_FOLLOWUPS, WAVE_C_SPELLS
        if spell in WAVE_C_SPELLS | WAVE_C_FOLLOWUPS:
            return self._resolve_wave_c_spell(caster, ability, targets, action)
        from srd.wave_d import WAVE_D_FOLLOWUPS, WAVE_D_SPELLS
        if spell in WAVE_D_SPELLS | WAVE_D_FOLLOWUPS:
            return self._resolve_wave_d_spell(caster, ability, targets, action)
        from srd.wave_d2 import WAVE_D2_FOLLOWUPS, WAVE_D2_SPELLS
        if spell in WAVE_D2_SPELLS | WAVE_D2_FOLLOWUPS:
            return self._resolve_wave_d2_spell(caster, ability, targets, action)
        from srd.w4_utility import W4_UTILITY_FOLLOWUPS, W4_UTILITY_SPELLS
        from srd.w4_divination import W4_BATCH_A_SPELLS
        from srd.w4_survival import W4_BATCH_B_SPELLS
        from srd.w4_wards import W4_BATCH_C_SPELLS
        from srd.w4_social import W4_BATCH_D_SPELLS
        from srd.w4_illusion import W4_BATCH_E_FOLLOWUPS, W4_BATCH_E_SPELLS
        if spell in W4_UTILITY_SPELLS | W4_UTILITY_FOLLOWUPS | W4_BATCH_A_SPELLS | W4_BATCH_B_SPELLS | W4_BATCH_C_SPELLS | W4_BATCH_D_SPELLS | W4_BATCH_E_SPELLS | W4_BATCH_E_FOLLOWUPS:
            return self._resolve_w4_spell(caster, ability, targets, action)
        if spell in CONTEXT_ACTIONS:
            return self._resolve_status_context(caster, ability, targets[0])
        target = targets[0]
        condition = getattr(action, "condition", None) or "blinded"
        if spell == "blindness_deafness" and action is not None and action.condition is None:
            self.armed_action_id = spell
            self.selected_target_ids = [target.id]
            return self.to_state()
        desired = {"charm_person": "charmed", 'animal_friendship': 'charmed', "ensnaring_strike": "restrained", "blindness_deafness": condition}.get(spell)
        from srd.status import protected_condition
        if desired and all(desired in unit.condition_immunities or protected_condition(unit, caster, desired) for unit in targets):
            raise ValueError("That condition cannot affect the selected creature.")
        from srd.metamagic import begin
        begin(self, caster, ability, targets=targets)
        self._spend_cast(caster, ability)
        self._begin_concentration(caster, ability, targets)
        success = False
        for target in targets:
            condition = {"charm_person": "charmed", 'animal_friendship': 'charmed', "ensnaring_strike": "restrained"}.get(spell, condition)
            if ability.save_ability:
                advantage = spell == "charm_person" and target.controller != caster.controller
                advantage |= spell == "ensnaring_strike" and target.size in {"large", "huge", "gargantuan"}
                success = condition in target.condition_immunities or protected_condition(target, caster, condition) or self._status_save(target, ability.save_ability,
                    unit_spell_save_dc(caster, ability.id), advantage=advantage, condition=condition, source=caster)
            if success:
                continue
            if spell == "protection_from_poison":
                remove_status(target, condition="poisoned")
            conditions = [condition] if spell in {"charm_person", 'animal_friendship', "ensnaring_strike", "blindness_deafness"} else ["invisible" if spell == "invisibility" else spell]
            self._add_status(caster, target, spell, conditions, concentration=ability.concentration,
                duplicates=3 if spell == "mirror_image" else 0, slot=ability.slot_level)
        if spell == "ensnaring_strike" and success:
            self._end_concentration(caster.id)
        self._disarm()
        self._push_log("spell", actor=caster.name, text=f"{caster.name} casts {ability.label}.", attack_name=ability.label)
        self._queue_ability_playback(caster, target, ability=ability, outcome="miss" if success else "hit",
            impact=ImpactSpec(style="buff", asset=ability.id, origin=Vec2(x=caster.position.x,y=caster.position.y), target=Vec2(x=target.position.x,y=target.position.y)))
        return self.to_state()

    def _cast_charm_multiple(self, caster, ability, action):
        legal = {u.id: u for u in legal_targets(caster, ability, self.units.values(), botanical_context=self.botanical_context)}
        if self.armed_action_id != ability.id:
            self.selected_target_ids = []
        self.armed_action_id = ability.id
        self.cast_slot_level = ability.paid_slot_level if ability.paid_slot_level is not None else ability.slot_level
        selected = list(self.selected_target_ids)
        if action.target_id:
            if action.target_id not in legal:
                raise ValueError("Choose an eligible creature you can see in range.")
            if action.target_id in selected:
                selected.remove(action.target_id)
            else:
                selected.append(action.target_id)
        if action.target_ids is not None:
            selected = list(action.target_ids)
        if len(selected) > ability.slot_level or len(set(selected)) != len(selected) or not set(selected) <= legal.keys():
            raise ValueError("Choose up to two different eligible creatures.")
        self.selected_target_ids = selected
        if not action.confirm:
            return self.to_state()
        if not selected:
            raise ValueError("Choose at least one eligible creature.")
        return self._resolve_status_spell(caster, ability, [legal[key] for key in selected], action)

    def _resolve_status_context(self, caster, ability, target):
        if ability.id == 'grapple':
            from srd.grapple import apply_grapple
            from srd.dice import ability_modifier
            dc = 8 + ability_modifier(caster.strength) + caster.proficiency_bonus
            # Deterministic monster choice: use its better save, including proficiency.
            from srd.saves import resolve_save
            from srd.classes import CLASS_SAVE_PROFICIENCIES, kit_of_kind
            profs = CLASS_SAVE_PROFICIENCIES.get(kit_of_kind(target.kind, target.class_kit), ())
            score = 'STR' if target.strength + (2*target.proficiency_bonus if 'STR' in profs else 0) >= target.dexterity + (2*target.proficiency_bonus if 'DEX' in profs else 0) else 'DEX'
            result = resolve_save(Dice(self.rng), target=target, score=target.strength if score=='STR' else target.dexterity, dc=dc, ability=score, botanical_context=self.botanical_context)
            if target.controller != caster.controller and target.controller != 'scenery':
                # Classes → Barbarian → Rage: forcing an enemy to make a saving throw extends Rage.
                from srd.barbarian import extend_rage
                extend_rage(caster)
            self._spend_cast(caster, ability)
            if not result.success:
                apply_grapple(caster, target, self.units.values(), dc=dc, free_hands=caster.free_hands)
            self._push_log('save', actor=target.name, text=f'{target.name}: {score} save — {"resisted grapple" if result.success else "Grappled"}.')
        elif ability.id == 'toggle_drag':
            caster.dragging = not caster.dragging
            self._push_log('check', actor=caster.name, text=f'{caster.name}: dragging {"enabled" if caster.dragging else "disabled"}.')
        elif ability.id == 'release_grapple':
            remove_status(target, spell='grapple', source=caster.id)
        elif ability.id.startswith('escape_grapple_') or ability.id in {'escape_entangle','escape_web'}:
            spell = ability.id.removeprefix('escape_') if ability.id in {'escape_entangle','escape_web'} else 'grapple'
            effect = next(e for e in active_sources(caster) if e['spell'] == spell)
            self._spend_cast(caster, ability)
            skill = 'athletics' if spell in {'entangle','web'} else ability.id.removeprefix('escape_grapple_')
            from srd.checks import ability_for
            from srd.wave_b import enhance_ability_adv
            from srd.wave_d import has_heat_metal_disadv
            ab_name = ability_for(skill)
            from srd.c5_species import goliath_powerful_build
            result = resolve_skill_check(Dice(self.rng), caster, skill, dc=effect['dc'],
                advantage=enhance_ability_adv(caster, ab_name) or (ab_name == 'strength' and 'enlarged' in caster.conditions) or (spell == 'grapple' and goliath_powerful_build(caster)),
                disadvantage=has_heat_metal_disadv(caster) or (ab_name == 'strength' and ('enfeebled' in caster.conditions or 'reduced' in caster.conditions)),
                roster=list(self.units.values()))
            if result.success:
                remove_status(caster, spell=spell, source=effect['source'])
            self._push_log('check', actor=caster.name, text=f'{caster.name}: {skill.title()} {result.total} vs {effect["dc"]} — {"escaped" if result.success else "still held"}.')
        elif ability.id == "stand":
            from srd.mastery import effective_speed
            caster.movement_remaining -= effective_speed(caster) / 2
            if self.botanical_context is not None:
                self._record_measured_distance(caster, effective_speed(caster) / 2)
            caster.conditions = [c for c in caster.conditions if c != "prone"]
        elif ability.id == "retrieve_weapon":
            caster.dropped_weapon = False
            caster.dropped_weapon_at = None
        else:
            self._spend_cast(caster, ability)
            if ability.id == 'stabilize':
                from srd.dying import stabilize
                from srd.wave_b import enhance_ability_adv
                from srd.wave_d import has_heat_metal_disadv
                result = resolve_skill_check(Dice(self.rng), caster, 'medicine', dc=10,
                    advantage=enhance_ability_adv(caster, 'wisdom'),
                    disadvantage=has_heat_metal_disadv(caster),
                    roster=list(self.units.values()))
                if result.success:
                    stabilize(target, Dice(self.rng))
                self._push_log('check', actor=caster.name, text=f'{caster.name}: Medicine {result.total} vs 10 — {"Stable" if result.success else "still dying"}.')
            elif ability.id == "wake":
                remove_status(target, spell="sleep")
            else:
                from srd.wave_b import enhance_ability_adv
                from srd.wave_d import has_heat_metal_disadv
                effect = next(e for e in target.status_sources if e["spell"] == "ensnaring_strike")
                result = resolve_skill_check(Dice(self.rng), caster, "athletics", dc=effect["dc"],
                    advantage=enhance_ability_adv(caster, 'strength') or 'enlarged' in caster.conditions,
                    disadvantage=has_heat_metal_disadv(caster) or "enfeebled" in caster.conditions or "reduced" in caster.conditions,
                    roster=list(self.units.values()))
                self._push_log("check", actor=caster.name, text=f"{caster.name}: Athletics {result.total} vs {effect['dc']} — {'freed' if result.success else 'still restrained'}.")
                if result.success:
                    self._end_concentration(effect["source"])
        self._disarm()
        self._prune_status_concentration()
        self._recompute_reachable(caster)
        return self.to_state()
