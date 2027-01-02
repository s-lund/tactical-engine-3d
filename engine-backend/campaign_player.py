"""Player projections and portable-party entry, independent of legacy world policy.

Reused equipment/light/rest/advancement rules: SRD 5.2; see repository NOTICE.
"""
from copy import copy
from fast_copy import deepcopy

import gear
from adventure.campaign import (
    CampaignSession,
    REGION_ARC_COMBAT_UNCHANGED,
    create_campaign_branch_with_region,
)
from adventure.campaign_regions import RegionalSnapshot
from adventure.campaign_state import CampaignRecord
from adventure.campaign_store import CampaignStore
from adventure import district_state as d, district_services as services, district_healing as healing
from adventure.district import IntentError, condition
from adventure.district_v8_operations import cache_container_open, cache_collection_lighted
from adventure.equipment import EquipmentWorld
from adventure.district_presentation import build_maps, build_scene, coalesce_dismiss_choices
from adventure.resources import durable_copy, arcane_recovery_options_l5, feature_capacity, ROUNDS_PER_HOUR
from srd.carried_light import LIGHTS, PACK_LIGHTS, quantity
from srd.abilities import get_ability
from srd.character import unit_from_character
from session_runtime import current_runtime
from game_c5_revivify import quiet_revival_reason
from campaign_packages import presentation_for
from adventure import district_devices as devices
from adventure.district_devices import unit_weight
import campaign_api_models as m


def portable_party(saved):
    """An explicit new expedition copy, never a write to the source party/library."""
    if saved.money_cp % 100:
        raise ValueError('This campaign uses whole gold pieces; this party has silver or copper to preserve.')
    if any(saved.inventory.values()) or saved.wand_charges or saved.wand_bearer_id:
        raise ValueError('This party has shared expedition items unsupported by this campaign. Choose another party; its supplies were preserved.')
    records = {row.id: row.model_copy(deep=True) for row in saved.members}
    if len(records) != len(saved.members) or not records:
        raise ValueError('Choose distinct saved heroes for this expedition.')
    if saved.combatants and set(saved.combatants) != set(records):
        raise ValueError('The saved party has incomplete durable resources; its original record was preserved.')
    units = ({key: durable_copy(value) for key, value in saved.combatants.items()} if saved.combatants else
             {key: unit_from_character(row, (0, 0), 'N', unit_id=key) for key, row in records.items()})
    if saved.adventure_history and not saved.combatants:
        raise ValueError('This experienced party has no resource checkpoint; it cannot be reconstructed safely.')
    from srd.spells_l4_l6.magic_jar import new_adventure, state as jar_state
    for key, record in records.items():
        unit = units[key]
        if jar_state(unit):  # This campaign has no exploration controls for the soul.
            raise ValueError(f'{record.name}’s soul is outside their body. End Magic Jar before this expedition.')
        new_adventure(unit)
        if (unit.id != key or unit.controller != 'player' or unit.class_kit != record.class_id
                or unit.class_level != record.class_level or unit.hp != record.hp or unit.hp_max != record.hp_max
                or unit.hp_max_reduction != record.hp_max_reduction):
            raise ValueError('Saved hero and resource records disagree; the original party was preserved.')
        record.gold_gp = 0
    if not any(u.hp > 0 and not u.dead for u in units.values()):
        raise ValueError('No hero is conscious to make the journey to Castle Blackmarsh. Load an earlier save.')
    gp = saved.money_cp // 100
    records[sorted(records)[0]].gold_gp = gp
    return d.Party(records=records, units=units, currency_gp=gp, xp_remainder=saved.xp_remainder)


class GearHost(EquipmentWorld, services._LightHost):
    def __init__(self, state, ir, game=None, rng=None):
        super().__init__(state, ir, rng)
        self.game = game
        if game is not None:
            self.party_hp = {key: (game.units[key].hp, game.units[key].hp_max) for key in state.party.units}
        self.inventory = {}  # No legacy free lantern/starting-kit grants.


class PlayerCampaignSession(CampaignSession):
    def revivify(self, intent, *, expected_revision):
        from game_c5_revivify import quiet_revivify
        def mutate(work):
            quiet_revivify(work,intent,self.program)
        return self._transaction(expected_revision,mutate,revival_choice=True)

    def buy_temple_supply(self, item, hero, *, expected_revision):
        from adventure import district_temple_supply as temple_supply
        def mutate(work):
            note = temple_supply.buy_supply(work.state, self.program, item, hero)
            work.notes.append(note)
        return self._transaction(expected_revision, mutate)

    def barter_trade(self, shop, hero, buy, sell, *, expected_revision):
        arc = self.active_regional_arc() if hasattr(self, 'active_regional_arc') else None
        with self._allow_active_arc_hero_management():
            return self.barter(shop, hero, buy, sell, expected_revision=expected_revision, active_arc=arc)

    def attune_gear(self, hero, item, operation='attune', *, instance_id=None, expected_revision):
        with self._allow_active_arc_hero_management():
            return self.attune(hero, item, operation, instance_id=instance_id, expected_revision=expected_revision)

    def identify_gear(self, hero, item, *, owner_hero=None, method='short_rest', instance_id=None, expected_revision):
        with self._allow_active_arc_hero_management():
            return self.identify_item(hero, item, owner_hero=owner_hero, method=method, instance_id=instance_id, expected_revision=expected_revision)

    def use_carried_item(self, hero, item, *, target=None, instance_id=None, expected_revision):
        with self._allow_active_arc_hero_management():
            return self.use_item(hero, item, target=target, instance_id=instance_id, expected_revision=expected_revision)

    def _validate_create(self, record):
        self._record = record
        try:
            project(self)
        finally:
            del self._record

    def _before_publish(self, work):
        # Validate all player projections on the candidate transaction before disk
        # publication, including visual packages, regional arcs, and resource/advancement views.
        if not hasattr(self, '_record'):
            raise IntentError('campaign_requires_create_or_resume')
        self._require_definition()
        stage = self._resolve_region_stage(work)
        ordinary_region, prebuilt_record = self._prepare_ordinary_region_with_record(work) if stage is None else (None, None)
        staged_record = self._record.model_copy(update={'revision': work.state.revision})
        notes = (work.state.revision, [*work.notes, *player_notes(self, self._work.state, work.state)])
        from campaign_packages import presentation_for as _default_presentation_for
        if presentation_for is _default_presentation_for:
            verified_presentation = presentation_for(self, verified_pins=self._record.packages)
        else:
            verified_presentation = presentation_for(self)
        proj_kwargs = dict(staged_work=work, staged_record=staged_record, staged_player_notes=notes,
                           presentation=verified_presentation)
        if stage is not None:
            proj_kwargs['staged_region'] = stage.resolved_region
            if stage.arc_combat_specified and stage.resolved_arc_combat is not REGION_ARC_COMBAT_UNCHANGED:
                proj_kwargs['staged_arc_combat'] = stage.resolved_arc_combat
        else:
            proj_kwargs['staged_region'] = ordinary_region
        view = project_staged_view(self, **proj_kwargs)
        if stage is not None and stage.pre_commit is not None and not stage.pre_commit_ran:
            stage.pre_commit(work, stage.resolved_region)
            stage.pre_commit_ran = True
        self._prepared_ordinary_publish = (work, ordinary_region, prebuilt_record) if stage is None else None
        try:
            super()._before_publish(work)
        finally:
            self._prepared_ordinary_publish = None
        # Durable commit succeeded; self._work is still the previous state here.
        self._player_notes = notes
        if stage is None and work.state.mode == 'combat' and '_published_combat_view' in self.__dict__:
            self._published_combat_view = (work, view)

    def arc_combat_action(
        self,
        action,
        *,
        expected_revision: int,
        playback_id: int | None = None,
        playback_epoch: str | None = None,
        validate_playback: bool = True,
    ):
        """Revision-aware staged regional combat action and atomic settlement (exported for P4)."""
        from campaign_arcs import stage_and_commit_arc_combat_action
        return stage_and_commit_arc_combat_action(
            self,
            action,
            expected_revision=expected_revision,
            playback_id=playback_id,
            playback_epoch=playback_epoch,
            validate_playback=validate_playback,
        )

    def announce(self, lines):
        """Interface lines for the current revision only, like the notes after a
        commit (BM17 upgrade notice); the next commit replaces them."""
        if lines:
            self._player_notes = (self.state.revision, list(lines))

    def execute(self, action_id, *, expected_revision, hero=None, confirmed=False, operation_intent=None):
        route = self.withdrawal_route(action_id)
        if route is None:
            return super().execute(action_id, expected_revision=expected_revision, hero=hero,
                                   confirmed=confirmed, operation_intent=operation_intent)

        def mutate(work):
            if operation_intent is not None:
                raise IntentError('withdrawal_has_no_operation_arguments')
            # BM15 player policy (user-approved 28 September 2026): a precombat
            # Withdraw steps back one room toward the site entrance in the same
            # commit. The frozen action stays a no-effect dismissal; the move is
            # the ordinary route, with its normal time and no trap on it.
            state = work.state
            action = self.actions[action_id]
            self._guard(action, state)
            if self.withdrawal_route(action_id, state) != route:
                raise IntentError('route_unavailable')
            services.elapse(state, action.duration_rounds + self.routes[route].duration_rounds, work.rng)
            self._complete_action(action, state)
            state.messages = [row.text for row in action.resolution.result.messages if self._condition(row.when, state, work=work)]
            record = self.routes[route]
            state.location = record.end if state.location == record.start else record.start
            state.known_locations.add(state.location)
            state.visited_locations.add(state.location)
            state.dialogue_actor = state.open_document = None
        return self._transaction(expected_revision, mutate)

    def withdrawal_route(self, action_id, state=None):
        """The first route back toward the site entrance for a precombat withdrawal.

        A withdrawal is structural, not a text match: a no-effect, unconfirmed
        dismissal at a location while that location's encounter is unresolved.
        The target is the nearest location in the same site that connects to
        another site. Trap-armed or unavailable routes are never chosen.
        """
        from adventure import candidate as c
        action = self.actions.get(action_id)
        if (action is None
                or not isinstance(self.runtime_bindings.navigation.get(action_id), d.Dismiss)
                or not isinstance(action.resolution, c.Fixed) or action.resolution.result.effects
                or action.confirmation is not None):
            return None
        state = state or self.state
        if state.mode != 'explore' or state.location != action.location:
            return None
        guards = (action.requires.conditions if isinstance(action.requires, c.All) else [action.requires])
        if not any(isinstance(g, c.EncounterStatus) and g.state == 'unresolved'
                   and self.encounters[g.encounter].location == action.location
                   and state.encounters[g.encounter] == 'unresolved' for g in guards):
            return None
        site = self.locations[action.location].site
        entrances = {loc for route in self.program.routes for loc, other in
                     ((route.start, route.end), (route.end, route.start))
                     if self.locations[loc].site == site and self.locations[other].site != site}
        if action.location in entrances:
            return None
        frontier, first = [action.location], {action.location: None}
        while frontier:
            here = frontier.pop(0)
            if here in entrances:
                return first[here]
            for route in self.program.routes:
                if here not in {route.start, route.end} or not self._condition(route.requires, state):
                    continue
                if devices.armed_route_traps(self.program, state, route.id):
                    continue
                there = route.end if here == route.start else route.start
                if there not in first and self.locations[there].site == site:
                    first[there] = first[here] or route.id
                    frontier.append(there)
        return None

    def switch_weapons(self, hero, preset, *, expected_revision):
        def mutate(work):
            if work.state.mode not in {'explore', 'combat'} or ':' in hero:
                raise IntentError('weapon_switch_unavailable')
            if type(preset) is not int or preset not in (0, 1):
                raise IntentError('invalid_weapon_preset')
            host = GearHost(work.state, self.program, work.game, work.rng)
            host._gear_action(f'gear:switch:{hero}:{preset}')
        with self._allow_active_arc_hero_management():
            return self._transaction(expected_revision, mutate)

    def player_light(self, operation, hero, item, *, expected_revision):
        if self.state.mode != 'combat':
            return self.light(operation, hero, item, expected_revision=expected_revision)
        def mutate(work):
            if operation not in {'ignite', 'snuff', 'hood'} or any(':' in v for v in (hero, item)):
                raise IntentError('combat_light_unavailable')
            GearHost(work.state, self.program, work.game, work.rng)._light_action(f'light:{operation}:{hero}:{item}')
        with self._allow_active_arc_hero_management():
            return self._transaction(expected_revision, mutate)


def player_notes(session, before, after):
    """Interface lines for committed exploration outcomes the catalog prose
    leaves implicit. They report state changes only; no clue, reward or rule."""
    if before.mode != 'explore' or after.mode != 'explore':
        return []
    notes = []
    losses = [(after.party.records[key].name, old.hp - after.party.units[key].hp, after.party.units[key])
              for key, old in before.party.units.items()
              if key in after.party.units and after.party.units[key].hp < old.hp]
    if losses:
        notes.append('Hit points lost: ' + '; '.join(
            f'{name} {lost} ({unit.hp}/{unit.hp_max} left)' for name, lost, unit in losses) + '.')
    if any(cache.revealed and cache.item is None and key in before.caches and not before.caches[key].revealed
           for key, cache in after.caches.items()):
        notes.append('Nothing in it is new to your party: you already carry everything useful it holds.')
    return notes


_UNSET = object()


def project_staged_view(
    session,
    *,
    staged_region: RegionalSnapshot | None = _UNSET,  # type: ignore[assignment]
    staged_work=None,
    staged_record: CampaignRecord | None = None,
    staged_arc_combat=_UNSET,
    staged_player_notes=_UNSET,
    notice=None,
    presentation=None,
) -> m.CampaignView:
    """Project an outgoing `CampaignView` on a disposable probe without mutating `session`.

    Exported for P2/P3/P4: validates candidate Work, Record, RegionalSnapshot,
    and/or regional combat arena state BEFORE committing or publishing live state.
    """
    probe = copy(session)
    if staged_work is not None:
        probe._work = staged_work
        probe._pending_check = None
        probe._pending_object_round = None  # Complete outgoing commit only.
        probe._pending_quiet_cast = None
        probe._pending_quiet_movement = None
    if staged_record is not None:
        probe._record = staged_record
    if staged_region is not _UNSET:
        probe._staged_region = staged_region
    if staged_arc_combat is not _UNSET:
        probe._arc_combat = (
            deepcopy(staged_arc_combat) if staged_arc_combat is not None else None
        )
    if staged_player_notes is not _UNSET:
        probe._player_notes = staged_player_notes
    return project(probe, notice=notice, presentation=presentation)


def publish_campaign_branch(
    session: PlayerCampaignSession,
    campaign_store: CampaignStore,
    record: CampaignRecord,
    region: RegionalSnapshot | None = None,
    *,
    notice: str | None = None,
) -> tuple[PlayerCampaignSession, m.CampaignView]:
    """Validate outgoing view and atomically publish a campaign branch + optional region.

    Exported for P3 (`campaign_manual_saves.py`): validates the complete branch
    and outgoing `CampaignView` on a disposable probe BEFORE committing once via
    `CampaignStore.create_with_region`. Any validation, SQL, or commit failure
    leaves zero rows created in `campaigns` or `campaign_regions` and leaves
    `session._store` / `session._record` untouched.
    """
    with session._lock:
        def _validate(validated_record: CampaignRecord, validated_region: RegionalSnapshot | None) -> m.CampaignView:
            return project_staged_view(
                session,
                staged_record=validated_record,
                staged_region=validated_region,
                notice=notice,
            )

        validated_record, validated_region, view = create_campaign_branch_with_region(
            campaign_store,
            record,
            region,
            validate_branch=_validate,
        )
        session._store = campaign_store
        session._record = validated_record
        session._region_snapshot = (
            validated_region.model_copy(deep=True) if validated_region is not None else None
        )
        session._region_snapshot_revision = validated_record.revision
        if hasattr(session, '_arc_store_root'):
            delattr(session, '_arc_store_root')
        return session, view


def _ensure_regional_launch_intents(regional_arcs):
    """Ensure every projected regional arc option carries an additive backend launch_intent."""
    if regional_arcs is None:
        return None
    for opt in regional_arcs.available_arcs:
        if opt.launch_intent is None:
            method = 'enter_legacy' if opt.arc == 'legacy' else f'enter_{opt.arc}'
            params = {} if opt.arc == 'legacy' else {'slice': opt.slice}
            opt.launch_intent = m.ArcLaunchIntentSpec(
                type='regional_arc',
                arc='hub',
                method=method,
                params=params,
            )
    return regional_arcs


def project(session, *, notice=None, presentation=None):
    from adventure.district_progression import advancement_views, spell_choice_views
    with session._lock:
        state = session.state
        view = session.view(_state=state)
        notes = getattr(session, '_player_notes', None)
        if notes and notes[0] == state.revision and view.pending_check is None:
            view.messages = [*view.messages, *(d.Text(id=f'player.note.{index}', text=text)
                                               for index, text in enumerate(notes[1]))]
        presentation = presentation or presentation_for(session)
        coalesce_dismiss_choices(session, view, presentation)
        object_round = session.object_round_view()
        quiet_cast = session.quiet_cast_view()
        quiet_movement = session.quiet_movement_view(include_idle=False)
        arc_combat = getattr(session, '_arc_combat', None)
        in_arc_combat = arc_combat is not None
        in_regional_arc = bool(hasattr(session, 'active_regional_arc') and session.active_regional_arc() != 'none')
        if in_regional_arc:
            # Parked Castle Blackmarsh room controls, shops, documents and containers are
            # unavailable inside a regional arc; keep only shared expedition state on `view`.
            view.documents = []
            view.document = None
            view.shop = None
            view.containers = []
            view.speakers = []
            view.actions = []
            view.exits = []
        pending = (view.pending_check is not None or object_round is not None or quiet_cast is not None
                   or quiet_movement is not None and quiet_movement.pending is not None)
        exploring = state.mode == 'explore' and not pending and not in_arc_combat
        game = session._work.game
        units = game.units if game else state.party.units
        host = GearHost(state, session.program, game)
        eligible = [m.Choice(id=key, name=row.name) for key, row in state.party.records.items()
                    if services.eligible(state, key)]
        equipment, party, controls = [], [], []

        def control(key, label, intent, reason=None, icon=None, category=None, confirmation=None):
            controls.append(m.Service(id=key, label=label, intent=intent,
                                      enabled=reason is None and not pending,
                                      reason='Finish the pending decision first.' if pending else reason,
                                      icon=icon, category=category, confirmation=confirmation))

        revival = session._work.revival_game
        if revival is not None:
            attempt = revival._decision_data['attempt']
            caster_name = revival.units[attempt.caster_id].name
            target_name = revival.units[attempt.target_id].name
            exploring = False
            for operation in ('accept', 'refuse'):
                label = f'{operation.title()} {caster_name}’s offer to return {target_name} to life'
                control('revivify:' + operation, label,
                    m.RevivalIntent(type='revivify', hero=attempt.caster_id, target=attempt.target_id,
                        operation=operation, attempt_id=attempt.attempt_id), icon='revivify')
        for key, record in state.party.records.items():
            unit = units[key]
            record.hp, record.hp_max = unit.hp, unit.hp_max
            record.hp_max_reduction = unit.hp_max_reduction
            if game and game.consumable_stock:
                record.stash = deepcopy(game.consumable_stock.characters[key].stash)
            resources = [m.Resource(label='HP', value=f'{unit.hp} / {unit.hp_max}'),
                         m.Resource(label='XP', value=str(record.xp)),
                         m.Resource(label='Hit Point Dice', value=f'{max(0, unit.class_level - unit.hit_dice_spent)} / {unit.class_level}')]
            for rank in (1, 2, 3, 4, 5, 6):
                maximum = getattr(unit, f'spell_slots_{rank}_max')
                if maximum:
                    resources.append(m.Resource(label=f'Level {rank} spell slots', value=f'{getattr(unit, f"spell_slots_{rank}")} / {maximum}'))
            for feature, maximum in feature_capacity(unit).items():
                resources.append(m.Resource(label=feature.replace('_', ' ').title(), value=f'{unit.feature_uses.get(feature, 0)} / {maximum}'))
            if record.light_state.get('lit'):
                item = record.light_state['lit']
                resources.append(m.Resource(label=gear.name(item), value=f"{record.light_state.get('fuel', {}).get(item, 0)} rounds of fuel"))
            from srd.w4_utility import unit_magical_light_label
            from adventure import district_w4 as w4
            magic_light = unit_magical_light_label(unit)
            if magic_light:
                rem = w4.unit_magical_light_rounds(unit)
                val = 'permanent' if rem >= w4.PERMANENT_LIGHT_ROUNDS else f'{rem} rounds'
                resources.append(m.Resource(label=magic_light, value=val))
            from adventure.wand_campaign import find_wand_stack, WAND_DISPLAY_NAME, WAND_MAX_CHARGES
            wand_stack = find_wand_stack(record)
            if wand_stack is not None:
                live_charges = (
                    int(unit.feature_uses.get('wand_charges', wand_stack.charges or 0))
                    if game is not None and not int(unit.feature_uses.get('wand_destroyed', 0))
                    else (wand_stack.charges if wand_stack.charges is not None else WAND_MAX_CHARGES)
                )
                resources.append(m.Resource(label=WAND_DISPLAY_NAME, value=f'{live_charges} / {WAND_MAX_CHARGES} charges'))
            party.append(m.PartyHero(record=record, unit=unit.model_copy(deep=True), resources=resources))
            switch_reason = ('Finish the active battle first.' if in_arc_combat else
                             'Finish the pending decision first.' if pending else
                             'Recover the expedition before changing equipment.' if state.mode == 'defeated' else
                             host._switch_reason(key) if game else None)
            from adventure import merchants as _merchants
            from srd.magic_items import attuned_stacks, max_attunement_for_record
            equipment.append(m.Equipment(
                id=key,
                name=record.name,
                weight=services.source_load(state, session.program, key),
                capacity=gear.capacity(record),
                equipped=record.equipped,
                carried=[m.Carried(**_merchants.build_carried_row(record, i, unit=unit)) for i in record.carried],
                options={slot: [m.Choice(id=item, name=gear.name(item)) for item in gear.options(record, slot)]
                         for slot in (*gear.BODY_SLOTS, 'main_hand', 'off_hand')},
                can_manage=exploring,
                can_switch=switch_reason is None,
                switch_reason=switch_reason,
                attuned_count=len(attuned_stacks(record)),
                max_attunement_slots=max_attunement_for_record(record, unit),
                can_identify_spell=any(
                    services.eligible(state, uk) and ('identify' in uu.granted_abilities or uu.class_kit in {'wizard', 'bard'})
                    for uk, uu in units.items()
                ),
                equipped_visual=_merchants.hero_equipped_visual(record),
            ))
            if in_arc_combat or state.mode not in {'explore', 'combat'}:
                continue
            slot = next(s for s in host.party_slots if s.id == key)
            operations = [('unpack', p) for p in sorted(PACK_LIGHTS) if quantity(record, p)] if not game else []
            for item in sorted(LIGHTS):
                if quantity(record, item):
                    if record.light_state.get('lit') == item:
                        operations.append(('snuff', item))
                        if item == 'hooded_lantern':
                            operations.append(('hood', item))
                    else:
                        operations.append(('ignite', item))
            for operation, item in operations:
                verb = {'unpack': 'Unpack', 'ignite': 'Light', 'snuff': 'Extinguish', 'hood': 'Adjust hood of'}[operation]
                control(f'light:{operation}:{key}:{item}', f'{verb} {gear.name(item)} — {record.name}',
                        m.Light(type='light', operation=operation, hero=key, item=item),
                        host._light_reason(slot, operation, item))

        sources, caches, salvage = [], [], []
        if not in_regional_arc and not in_arc_combat:
            # Actual source/carrier/light eligibility is derived in the backend.
            # The client groups these controls with their declared document only.
            study_reasons = {
                'selected_reader_must_carry_bound_document': 'Carry this document before studying it.',
                'living_visual_reader_required': 'The reader must be conscious and able to see.',
                'document_method_already_learned': 'Already learned.',
                'insufficient_carried_light': 'Light enough for the full minute is required.',
                'eligible_exploration_party_required': 'Study in a quiet location.',
                'document_unavailable': 'This document is unavailable for study here.',
            }
            for doc in view.documents:
                definition = session.documents[doc.id]
                if getattr(definition, 'study', None) is None:
                    continue
                source = state.sources.get(definition.source)
                carrier = source.carrier if source is not None and source.status == 'carried' else None
                readers = ([carrier] if carrier in state.party.records else list(state.party.records)[:1])
                for reader in readers:
                    reason = None
                    try:
                        session._study_context(doc.id, state, reader)
                    except IntentError as exc:
                        reason = study_reasons.get(str(exc), 'This document cannot be studied now.')
                    control(f'study:{doc.id}:{reader}',
                            f'Study for 1 minute — {state.party.records[reader].name}',
                            m.StudyDocument(type='study_document', document=doc.id, hero=reader), reason)
            for key, source in state.sources.items():
                definition = session.item_sources[key]
                if source.status == 'carried' or (source.status == 'available' and definition.location == state.location
                        and (not hasattr(definition, 'visible_when') or condition(definition.visible_when, state, session.program))):
                    item = session.items[definition.item]
                    sources.append(m.Source(id=key, name=session._text(item.name).text, weight=item.weight_lb,
                                            status=source.status, carrier=source.carrier))
            for key, cache in state.caches.items():
                if cache.revealed and cache.item and session.caches[key].location == state.location and cache_container_open(session.caches[key], state):
                    reason = ('Finish the pending decision first.' if pending else
                              'Collect this cache in a quiet location.' if state.mode != 'explore' else
                              'Light is required to collect this cache.' if not cache_collection_lighted(session.caches[key], state, session.program) else
                              'Already collected.' if cache.collected else None)
                    if reason is None:
                        try:
                            services._carrier(state, session.program, gear.WEIGHTS[cache.item], None)
                        except ValueError:
                            reason = 'A conscious hero with enough carrying capacity is required.'
                    caches.append(m.Cache(id=key, item=cache.item, name=gear.name(cache.item), collected=cache.collected,
                        can_collect=reason is None, reason=reason))
            for key, stock in state.salvage.items():
                if session.encounters[key].location == state.location:
                    items = [m.Carried(id=item, name=gear.name(item), qty=qty, weight=gear.WEIGHTS[item])
                             for item, qty in stock.items() if qty > 0]
                    if items:
                        salvage.append(m.SalvageView(encounter=key, items=items))
        profile = None if (in_regional_arc or in_arc_combat) else session.rest_profile(state)  # BM20: v5 rest conditions apply.
        wait = 0 if state.last_rest_round is None else max(0, state.last_rest_round + 16 * ROUNDS_PER_HOUR - state.elapsed_rounds)
        rest = m.RestView(available=profile is not None and exploring,
                          short_rest_heroes=[] if (in_regional_arc or in_arc_combat) else state.short_rest_heroes,
                          long_rest_gp=profile.long_rest_gp if profile else None,
                          last_rest_round=state.last_rest_round, wait_rounds=wait)
        if exploring and profile:
            common = ('A living hero is required.' if not any(u.hp > 0 and not u.dead for u in units.values()) else
                      'Resolve ongoing damage before resting.' if any({'searing_smite', 'acid_arrow'} & set(u.conditions) for u in units.values()) else None)
            if profile.short_rest:
                reason = common or ('Finish the open Short Rest first.' if state.short_rest_heroes else
                                    'Return to normal form before resting.' if any(u.wild_shape_backup for u in units.values()) else None)
                control('rest:short', 'Short Rest — 1 hour', m.Rest(type='rest', kind='short'), reason)
            if profile.long_rest_gp is not None:  # v2 places may allow no Long Rest.
                control('rest:long', f'Long Rest — {profile.long_rest_gp} gp', m.Rest(type='rest', kind='long'),
                        common or ('Not enough gold.' if state.party.currency_gp < profile.long_rest_gp else None))
        if exploring and not in_regional_arc and state.short_rest_heroes:
            from srd.spells_l4_l6.magic_jar import other_body
            for key in state.short_rest_heroes:
                unit = units[key]
                if 0 < unit.hp < unit.hp_max and unit.hit_dice_spent < unit.class_level and not other_body(unit):
                    control(f'hit-die:{key}', f'Spend a Hit Point Die — {unit.name}', m.HitDie(type='hit_die', hero=key))
                for first, second, third, fourth, fifth in arcane_recovery_options_l5(unit):
                    if third == fourth == fifth == 0:
                        cid = f'arcane:{key}:{first}:{second}'
                        label = f'Arcane Recovery — {unit.name}: {first} first-level, {second} second-level slots'
                        intent = m.Arcane(type='arcane_rest', hero=key, first=first, second=second)
                    else:
                        parts = [f'{n} {ord_name}-level' for n, ord_name in (
                            (first, 'first'), (second, 'second'), (third, 'third'),
                            (fourth, 'fourth'), (fifth, 'fifth')) if n]
                        cid = f'arcane:{key}:{first}:{second}:{third}:{fourth}:{fifth}'
                        label = f'Arcane Recovery — {unit.name}: ' + ', '.join(parts) + ' slots'
                        intent = m.Arcane(type='arcane_rest', hero=key, first=first, second=second,
                                          third=third, fourth=fourth, fifth=fifth)
                    control(cid, label, intent)
                from srd.c5_sorcerer import restoration_max
                for amount in range(1, restoration_max(unit) + 1):
                    label = f'Sorcerous Restoration — {unit.name}: regain {amount} Sorcery Point' + ('s' if amount != 1 else '')
                    control(f'restoration:{key}:{amount}', label,
                            m.SorcerousRestoration(type='sorcerous_restoration', hero=key, amount=amount),
                            icon='sorcerous_restoration')
            control('rest:finish', 'Finish Short Rest', m.Simple(type='finish_rest'))
        if exploring:
            # BM18 / TKT-62: every legal or refused heal (including paid higher slots) comes from the backend.
            from srd.magic_initiate import free_cast_available
            names = {key: row.name for key, row in state.party.records.items()}
            heal_lighting = 'bright' if in_regional_arc else session.locations[state.location].lighting
            heal_rows = healing.rank_options(state, heal_lighting)
            counts: dict[tuple[str, str, str], int] = {}
            for healer, ability, target, _slot_level, _reason in heal_rows:
                key = (healer, ability, target)
                counts[key] = counts.get(key, 0) + 1
            for healer, ability, target, slot_level, reason in heal_rows:
                if ability not in healing.POTION_ITEM_IDS:
                    whom = '(self)' if healer == target else f'heals {names[target]}'
                    base_label = f'{get_ability(ability).label} — {names[healer]} {whom}'
                    multi = counts[(healer, ability, target)] > 1
                    if slot_level is None:
                        is_free = free_cast_available(state.party.units[healer], ability)
                        cid = f'heal:{healer}:{ability}:{target}:free' if (is_free and multi) else f'heal:{healer}:{ability}:{target}'
                        label = f'{base_label} (Free cast)' if is_free else base_label
                    elif slot_level == 1 and not multi:
                        cid = f'heal:{healer}:{ability}:{target}'
                        label = base_label
                    else:
                        cid = f'heal:{healer}:{ability}:{target}:slot{slot_level}'
                        label = f'{base_label} (Level {slot_level} slot)'
                    intent = m.Heal(type='heal', hero=healer, ability=ability, target=target, slot_level=slot_level)
                else:
                    cid = f'heal:{healer}:{ability}:{target}'
                    pname = get_ability(ability).label
                    if healer == target:
                        label = f'{pname} — {names[healer]} drinks one'
                    else:
                        label = f'{pname} — {names[healer]} gives one to {names[target]}'
                    intent = m.Heal(type='heal', hero=healer, ability=ability, target=target)
                control(cid, label, intent, reason, icon=ability)
            from adventure import district_w4
            for row in district_w4.options(session, state, regional_only=in_regional_arc):
                control(
                    row['id'],
                    row['label'],
                    m.UtilitySpell(
                        type='utility_spell',
                        hero=row['hero'],
                        spell=row['spell'],
                        mode=row['mode'],
                        target=row['target'],
                    ),
                    row['reason'],
                    icon=row['icon'],
                    category=row['category'],
                    confirmation=row['confirmation'],
                )
            if not in_regional_arc:
                from adventure import district_temple_supply as temple_supply
                for row in temple_supply.options(state, session.program):
                    control(
                        row['id'],
                        row['label'],
                        m.TempleSupply(type='temple_supply', item=row['item'], hero=row['hero']),
                        row['reason'],
                        icon=row['icon'],
                        category='temple_supply',
                    )
        if exploring and not in_regional_arc:
            measured = any(scene.location == state.location for scene in session.program.measured_scenes)
            for hero, caster in state.party.units.items():
                for ability in ('fly', 'mass_healing_word'):
                    if ability not in caster.granted_abilities or ability == 'mass_healing_word' and not measured:
                        continue
                    reason = session.quiet_cast_reason(hero, ability)
                    quiet_cast_reasons = {
                        'measured_quiet_current_source_frame_required': (
                            'Casting this spell outside combat requires a tactical map with elevations.'
                        ),
                        'botanical_flight_checked_quartet_required': (
                            'Out-of-combat room-map casting is only available to supported level 1–5 parties '
                            '(and level 3–5 Champion Fighter, Draconic Sorcerer, Life Cleric, and Thief Rogue builds for Fly).'
                        ),
                        'botanical_runtime_checked_ground_hero_required': (
                            'Out-of-combat room-map casting is only available to supported level 1–5 parties.'
                        ),
                        'botanical_runtime_lower_level_ground_only': (
                            'Level 1–2 heroes must remain on the ground on the tactical room map.'
                        ),
                    }
                    if reason in quiet_cast_reasons:
                        reason = quiet_cast_reasons[reason]
                    control(f'quiet-cast:{ability}:{hero}', f'{get_ability(ability).label} — {caster.name}',
                        m.QuietCastBegin(type='quiet_cast_begin', hero=hero, ability_id=ability),
                        reason, icon=ability)
                if 'revivify' not in caster.granted_abilities:
                    continue
                for target, body in state.party.units.items():
                    if body.dead and target in state.native_corpse_stamps:
                        control(f'revivify:{hero}:{target}', f'Revivify — {caster.name} offers {body.name} a return to life',
                            m.RevivalIntent(type='revivify', hero=hero, target=target),
                            quiet_revival_reason(state, hero, target), icon='revivify')
        if quiet_cast is not None:
            token = dict(transaction_id=quiet_cast.transaction_id,
                         round_revision=quiet_cast.round_revision)
            ability = get_ability(quiet_cast.ability_id)
            controls.append(m.Service(id='quiet-cast:finish', label=f'Finish {ability.label}',
                intent=m.QuietCastFinish(type='quiet_cast_finish', **token),
                enabled=quiet_cast.can_finish, icon=ability.icon))
            if quiet_cast.can_cancel:
                controls.append(m.Service(id='quiet-cast:cancel', label=f'Cancel {ability.label}',
                    intent=m.QuietCastCancel(type='quiet_cast_cancel', **token),
                    enabled=True, icon=ability.icon))
        runtime = current_runtime()
        combat = arc_combat.game.to_state() if arc_combat is not None else session.combat_state()
        if combat:
            combat_game = arc_combat.game if arc_combat is not None else game
            combat.mode = 'combat'
            combat.scenario_id = 'blackmarsh_opening'
            combat.saved_party_id = session.party_id
            combat.saved_party_name = session._record.party_name
            combat.state_revision = getattr(runtime, 'revision', 0)
            combat.session_instance = getattr(runtime, 'incarnation', None)
            combat.playback_epoch = combat_game._playback_epoch
            if arc_combat is not None and not any(u.hp > 0 for u in combat.units if u.controller == 'player'):
                view.accept_defeat = d.Choice(
                    id='accept_defeat',
                    label=d.Text(id='arc.accept_defeat', text='Accept defeat and regroup'),
                    confirmation=d.Text(
                        id='arc.accept_defeat.confirm',
                        text='Concede this battle and regroup safely in exploration to prepare another approach.',
                    ),
                )
        if object_round is not None:
            arena = object_round.game
            arena.mode = 'combat'
            arena.scenario_id = 'blackmarsh_opening'
            arena.saved_party_id = session.party_id
            arena.saved_party_name = session._record.party_name
            arena.state_revision = getattr(runtime, 'revision', 0)
            arena.session_instance = getattr(runtime, 'incarnation', None)
        if quiet_cast is not None:
            arena = quiet_cast.game
            arena.mode = 'combat'
            arena.scenario_id = 'blackmarsh_opening'
            arena.saved_party_id = session.party_id
            arena.saved_party_name = session._record.party_name
            arena.state_revision = getattr(runtime, 'revision', 0)
            arena.session_instance = getattr(runtime, 'incarnation', None)
        from campaign_arcs import project_regional_arcs
        from adventure import merchants as _merchants
        regional_arcs = _ensure_regional_launch_intents(project_regional_arcs(session, _state=state))
        active_arc_name = session.active_regional_arc() if hasattr(session, 'active_regional_arc') else None
        avail_merchants = [
            m.MerchantChoice(**row)
            for row in _merchants.hub_merchants_at_location(state, session.program, active_arc=active_arc_name)
        ] if exploring else []
        merchant_view = (
            _merchants.project_merchant_view(
                state,
                session.program,
                shop_id=view.shop.id if view.shop else (avail_merchants[0].id if avail_merchants else None),
                active_arc=active_arc_name,
                text_fn=session._text,
            )
            if exploring and (view.shop is not None or avail_merchants)
            else None
        )
        road_memory = getattr(session._record, 'road_memory', None)
        from adventure.road_remarks import build_road_arrival, build_road_remarks
        keepsakes = (
            [m.KeepsakeView(id=k.id, name=k.name, icon_id=k.icon_id, source_story=k.source_story)
             for k in road_memory.keepsakes]
            if road_memory is not None
            else []
        )
        road_arrival = build_road_arrival(road_memory) if (road_memory is not None and state.revision == 0) else None
        active_arc = regional_arcs.active_arc if regional_arcs is not None else 'none'
        active_arc_view = (
            getattr(regional_arcs, active_arc, None)
            if (regional_arcs is not None and active_arc != 'none')
            else None
        )
        regional_location = getattr(active_arc_view, 'location_id', None) if active_arc_view is not None else None
        road_remarks = (
            []
            if in_arc_combat
            else build_road_remarks(
                road_memory,
                location=state.location,
                dialogue_actor=state.dialogue_actor,
                in_regional_arc=in_regional_arc,
                active_arc=active_arc,
                regional_location=regional_location,
                quests=state.quests,
            )
        )
        return m.CampaignView(id=session.instance_id, party_id=session.party_id,
            party_name=session._record.party_name or ', '.join(r.name for r in state.party.records.values()),
            revision=state.revision, state_revision=getattr(runtime, 'revision', 0),
            session_instance=getattr(runtime, 'incarnation', None), view=view,
            maps=build_maps(session, presentation, _state=state, _district=view),
            scene=build_scene(session, presentation, _state=state, _district=view, _validated=True),
            party=party, eligible_heroes=eligible, equipment=equipment, sources=sources, caches=caches,
            salvage=salvage, services=controls, rest=rest, advancement=advancement_views(session, state),
            spell_choices=spell_choice_views(session, state), combat=combat, object_round=object_round,
            quiet_movement=quiet_movement, quiet_cast=quiet_cast,
            regional_arcs=regional_arcs,
            merchant=merchant_view,
            available_merchants=avail_merchants,
            room_map_available=False if (in_regional_arc or in_arc_combat) else (session.quiet_room_map_available() and not pending),
            can_recover=state.mode == 'defeated' and session._work.checkpoint is not None, notice=notice,
            keepsakes=keepsakes, road_arrival=road_arrival, road_remarks=road_remarks)
