"""Concrete non-attack operations for the reviewed G1 botanical district.

Draft depends on real composed v6 Program, State6 and server operation ID.
SRD_CC_v5.2.pdf: Rope p99, Spikes p100, Long Jump pp184–185;
Rogue/Thief Second-Story Work. See NOTICE. No runtime registration here.
"""
from __future__ import annotations

import gear
from adventure import candidate_v6 as c
from adventure import district_devices as devices
from adventure import district_services as services
from adventure.botanical_state import AuthoredSpanState, RepairAttempt
from adventure.composition_current import Program
from adventure.district import Work, condition
from adventure.district_state import State
from adventure.candidate_v6_validation import validate_operation_intent
from srd.c1_support import jump_distance
from srd.equipment import WEAPONS
from srd.mastery import effective_speed
from srd.prices import COST_CP, GP


class BotanicalOperations:
    """Bind reviewed own definitions to the actual complete composed program."""

    def __init__(self, ir: c.Candidate, program: Program):
        if not isinstance(ir, c.Candidate) or not isinstance(program, Program):
            raise ValueError('actual_v6_candidate_and_composed_program_required')
        self.ir, self.program = ir, program
        for table in ('personal_supplies', 'authored_spans', 'authored_objects'):
            merged = {row.id: row for row in getattr(program, table)}
            for row in getattr(ir, table):
                if merged.get(row.id) != row or program.owner.get(row.id) != ir.id:
                    raise ValueError('botanical_definition_not_owned_by_actual_composed_package')
        self.supplies = {row.id: row for row in ir.personal_supplies}
        self.spans = {row.id: row for row in ir.authored_spans}
        self.objects = {row.id: row for row in ir.authored_objects}
        self.actions = [action for action in ir.actions if isinstance(action.resolution, c.HeroOperation)]
        for action in self.actions:
            if (program.owner.get(action.id) != ir.id
                    or not any(row.id == action.id and row == action for row in program.actions)):
                raise ValueError('botanical_action_not_owned_by_actual_composed_package')

    def handlers(self):
        return {'purchase_personal_supply': self.purchase_personal_supply,
                'scout_span': self.scout_span,
                'attempt_repair': self.attempt_repair,
                'prepare_repair_retry': self.prepare_repair_retry,
                'survey_detour': self.survey_detour,
                'unlock_container': self.unlock_container}

    def _begin(self, work: Work, definition: c.HeroOperation, intent: c.HeroOperationIntent, expected):
        if (not isinstance(work, Work) or not isinstance(definition, c.HeroOperation)
                or not isinstance(intent, c.HeroOperationIntent) or not isinstance(definition.operation, expected)):
            raise ValueError('invalid_actual_operation_binding')
        transaction = work.operation_transaction_id
        if not isinstance(transaction, str) or not transaction.strip():
            raise ValueError('server_operation_transaction_required')
        if intent.transaction_id is not None and intent.transaction_id != transaction:
            raise ValueError('stale_operation_transaction')
        validate_operation_intent(definition, intent)
        state = work.state
        if state.mode != 'explore':
            raise ValueError('operation_requires_quiet_exploration')
        if work.game is not None:
            from game_botanical_quiet import current_quiet_geometry_owner
            quiet = current_quiet_geometry_owner(work, self.program)
            if (expected is not c.UnlockContainer or quiet is None
                    or quiet.game is not work.game):
                raise ValueError('operation_requires_quiet_exploration')
        if not any(action.resolution == definition and action.location == state.location for action in self.actions):
            raise ValueError('operation_not_bound_at_current_location')
        if isinstance(definition.operation, c.SelectedHero):
            if intent.hero_id not in state.party.records or not services.eligible(state, intent.hero_id):
                raise ValueError('eligible_selected_hero_required')
        return state, definition.operation

    @staticmethod
    def _complete(work: Work, succeeded: bool = True) -> c.OperationSettlement:
        # The real outer transaction generated this ID before its replay closure.
        return c.OperationSettlement(transaction_id=work.operation_transaction_id,
            completed=True, succeeded=succeeded)

    def _span(self, state: State, span_id: str, *, detour: bool = False):
        span = self.spans.get(span_id)
        places = span.detour_locations if span and detour else span.endpoints if span else []
        if span is None or state.location not in places:
            raise ValueError('span_not_here')
        retained = state.authored_spans.get(span_id)
        if not isinstance(retained, AuthoredSpanState):
            raise ValueError('actual_retained_span_required')
        return span, retained

    @staticmethod
    def _engineering_hero(state: State, hero: str, span: c.AuthoredSpan) -> None:
        record, unit = state.party.records[hero], state.party.units[hero]
        if devices.count(record, span.rope_item) < 1 or devices.count(record, span.spikes_item) < span.spikes_consumed:
            raise ValueError('personal_engineering_supplies_required')
        equipped = record.equipped
        if (unit.wild_shape_backup or not unit.equipment_managed or type(equipped.active_set) is not int
                or len(equipped.weapon_sets) <= equipped.active_set):
            raise ValueError('actual_held_blunt_implement_required')
        hands = equipped.weapon_sets[equipped.active_set]
        if unit.equipped_weapon_id != (hands.main_hand or '') or equipped.weapon != hands.main_hand:
            raise ValueError('current_equipment_projection_required')
        held = []
        for slot, item in (('main_hand', hands.main_hand), ('off_hand', hands.off_hand)):
            if item not in WEAPONS or WEAPONS[item].damage_type != 'bludgeoning':
                continue
            copies = sum(value == item for value in (hands.main_hand, hands.off_hand))
            if devices.count(record, item) < copies:
                continue
            projected = (unit.equipped_weapon_id if slot == 'main_hand'
                else unit.offhand_profile.get('equipped_weapon_id'))
            if projected != item or slot == 'main_hand' and unit.dropped_weapon:
                continue
            if any(drop.held_slot == slot and drop.item_id == item for drop in unit.dropped_held_items):
                continue
            held.append((slot, item))
        if not held:
            raise ValueError('actual_held_blunt_implement_required')

    def purchase_personal_supply(self, work: Work, definition: c.HeroOperation,
            intent: c.HeroOperationIntent) -> c.OperationSettlement:
        state, operation = self._begin(work, definition, intent, c.PurchasePersonalSupply)
        supply = self.supplies.get(operation.supply)
        if supply is None or supply.location != state.location:
            raise ValueError('supply_not_here')
        if (COST_CP.get(supply.item) != supply.price_gp * GP
                or gear.WEIGHTS.get(supply.item) != supply.weight_lb):
            raise ValueError('source_supply_price_and_weight_not_installed')
        # Preview with the actual currency authority: spending can free the
        # selected owner's gold weight. No speculative mutation reaches Work.
        preview = state.model_copy(deep=True)
        devices.pay(preview, supply.price_gp)
        hero = intent.hero_id
        if services.source_load(preview, self.program, hero) + supply.weight_lb > gear.capacity(preview.party.records[hero]):
            raise ValueError('no_personal_capacity')
        devices.pay(state, supply.price_gp)
        devices.add_stack(state.party.records[hero], supply.item, supply.quantity)
        return self._complete(work)

    def scout_span(self, work: Work, definition: c.HeroOperation,
            intent: c.HeroOperationIntent) -> c.OperationSettlement:
        state, operation = self._begin(work, definition, intent, c.ScoutSpan)
        span, _ = self._span(state, operation.span)
        unit = state.party.units[intent.hero_id]
        if (effective_speed(unit) <= 0
                or jump_distance(unit, running=operation.jump_mode == 'running') < span.gap_feet):
            raise ValueError('actual_long_jump_distance_required')
        services.elapse(state, span.scout_rounds, work.rng, program=self.program, work=work)
        return self._complete(work)

    def attempt_repair(self, work: Work, definition: c.HeroOperation,
            intent: c.HeroOperationIntent) -> c.OperationSettlement:
        state, operation = self._begin(work, definition, intent, c.AttemptRepair)
        span, retained = self._span(state, operation.span)
        if retained.phase != 'prepared':
            raise ValueError('new_prepared_revision_required')
        hero = intent.hero_id
        self._engineering_hero(state, hero, span)
        # AwaitCheck escapes through the real existing replay before any
        # supply, attempt-history, clock or operation outcome is published.
        roll = services.roll_check(state, work.rng, hero, span.repair_skill, span.repair_dc)
        if roll.success:
            devices.remove_units(state.party.records[hero], span.spikes_item, span.spikes_consumed)
        services.elapse(state, span.repair_rounds, work.rng, program=self.program, work=work)
        state.authored_spans[span.id] = AuthoredSpanState(
            phase='repaired' if roll.success else 'needs_preparation',
            preparation_revision=retained.preparation_revision,
            attempts=[*retained.attempts, RepairAttempt(revision=retained.preparation_revision,
                roll=roll, ended_round=state.elapsed_rounds)])
        return self._complete(work, roll.success)

    def prepare_repair_retry(self, work: Work, definition: c.HeroOperation,
            intent: c.HeroOperationIntent) -> c.OperationSettlement:
        state, operation = self._begin(work, definition, intent, c.PrepareRepairRetry)
        span, retained = self._span(state, operation.span)
        if retained.phase != 'needs_preparation':
            raise ValueError('failed_previous_revision_required')
        self._engineering_hero(state, intent.hero_id, span)
        prepared = AuthoredSpanState(phase='prepared',
            preparation_revision=retained.preparation_revision + 1, attempts=retained.attempts)
        services.elapse(state, span.preparation_rounds, work.rng, program=self.program, work=work)
        state.authored_spans[span.id] = prepared
        return self._complete(work)

    def survey_detour(self, work: Work, definition: c.HeroOperation,
            intent: c.HeroOperationIntent) -> c.OperationSettlement:
        state, operation = self._begin(work, definition, intent, c.SurveyDetour)
        span, _ = self._span(state, operation.span, detour=True)
        if not any(services.eligible(state, key) for key in state.party.units):
            raise ValueError('eligible_living_party_required')
        if not any({route.start, route.end} == set(span.detour_locations)
                and condition(route.requires, state, self.program) for route in self.program.routes):
            raise ValueError('actual_detour_route_unavailable')
        services.elapse(state, span.detour_rounds, work.rng, program=self.program, work=work)
        return self._complete(work)

    def unlock_container(self, work: Work, definition: c.HeroOperation,
            intent: c.HeroOperationIntent) -> c.OperationSettlement:
        state, operation = self._begin(work, definition, intent, c.UnlockContainer)
        obj = next((row for row in self.objects.values() if row.container == operation.container), None)
        if obj is None or obj.location != state.location or obj.key_source != operation.key_source:
            raise ValueError('actual_container_key_binding_required')
        source_definition = devices.definition(self.program, 'item_sources', obj.key_source)
        source = state.sources.get(obj.key_source)
        if (source_definition.item != obj.key_item or source is None or source.status != 'carried'
                or source.carrier != intent.hero_id):
            raise ValueError('personally_carried_required_key_missing')
        box = devices.definition(self.program, 'containers', obj.container)
        container = state.containers.get(obj.container)
        if (box.location != state.location or container is None or container.status != 'locked'
                or box.contents_policy != 'take_action'):
            raise ValueError('actual_locked_optional_contents_required')
        if not services.has_light(state, obj.unlock_rounds):
            raise ValueError('container_requires_actual_light')
        # Construct through the actual released container type, so an absent
        # key literal cannot be bypassed by unchecked assignment to old State.
        opened = type(container).model_validate(dict(container.model_dump(), status='open', opened_by='key'))
        services.elapse(state, obj.unlock_rounds, work.rng, program=self.program, work=work)
        # Elapsed burning may already have destroyed/opened this actual owner.
        # Retain its damage provenance/tombstone and uncollected contents.
        if state.mode == 'explore' and state.authored_objects[obj.id].hp > 0:
            state.containers[obj.container] = opened
        return self._complete(work, state.containers[obj.container].status == 'open')
