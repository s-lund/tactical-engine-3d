"""Actual Revivify consumers, SRD_CC_v5.2.pdf pp159/180, Death pp16–17.

See NOTICE. Shared dispatch/clock/storage hooks are a separately reviewed
preparation packet until the coordinator integrates them. No client consent,
item name, shared gold or legacy timestamp establishes authority here.
"""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from models import CharacterRecord, DecisionOption, ImpactSpec, Unit, Vec2
from runtime_ids import new_id


class DiamondDefinition(BaseModel):
    model_config = ConfigDict(extra='forbid', frozen=True)
    item_id: Literal['diamond_300gp'] = 'diamond_300gp'
    kind: Literal['diamond'] = 'diamond'
    value_gp: Literal[300] = 300


DIAMOND = DiamondDefinition()
def revivify_definition():
    from srd.abilities import AbilityDef
    return AbilityDef(id='revivify', label='Revivify', kind='spell', cost='action',
        slot_level=3, concentration=False, duration_rounds=None, range_feet=5,
        touch=True, max_targets=1, target_filter='creature', multi_confirm=False,
        icon='revivify', delivery='buff', description=(
            'Touch a creature dead for no more than 1 minute. With its spirit’s consent, consume your '
            'carried diamond worth 300 GP and a level-three slot to return it to life '
            'with 1 Hit Point.'))



class NativeCorpseStamp(BaseModel):
    """Proposed State7 server provenance. Old State5/6 migrations start empty."""
    model_config = ConfigDict(extra='forbid', frozen=True)
    record_id: str = Field(min_length=1)
    unit_id: str = Field(min_length=1)
    death_round: int = Field(strict=True, ge=0)
    death_cause: Literal['combat', 'hp_max_zero']
    provenance: Literal['native_intact_body_v1'] = 'native_intact_body_v1'
    death_event_id: str = Field(min_length=1)

    @field_validator('death_event_id')
    @classmethod
    def canonical_event(cls, value):
        from uuid import UUID
        if str(UUID(value)) != value:
            raise ValueError('A canonical native death event identity is required.')
        return value


class NativeBodyWitness(BaseModel):
    """Immutable authority tied to actual mutable objects in one owned Work."""
    model_config = ConfigDict(extra='forbid', frozen=True)
    stamp: NativeCorpseStamp
    body: Unit = Field(exclude=True)
    owner: CharacterRecord = Field(exclude=True)


class RevivalAttempt(BaseModel):
    model_config = ConfigDict(extra='forbid', frozen=True)
    caster_id: str
    target_id: str
    death_event_id: str
    attempt_id: str = Field(default_factory=new_id)


class RevivalIntent(BaseModel):
    """Proposed strict exploration transport, never a client body/consent flag."""
    model_config = ConfigDict(extra='forbid')
    type: Literal['revivify']
    hero: str
    target: str
    operation: Literal['offer', 'accept', 'refuse'] = 'offer'
    attempt_id: str | None = None


def matches_stamp(stamp: NativeCorpseStamp, unit: Unit,
                  record: CharacterRecord) -> bool:
    return (unit.controller == 'player' and unit.id == record.id == stamp.record_id
            == stamp.unit_id and unit.dead and unit.death_round == stamp.death_round
            and unit.death_cause == stamp.death_cause)


class C5RevivifyMixin:
    def _bind_revival_authority(self, records, *, elapsed_rounds,
                                corpse_stamps=None, quiet=False):
        """Server adapter only; no request may set a clock/body/material flag."""
        if type(elapsed_rounds) is not int or elapsed_rounds < 0:
            raise ValueError('A verified campaign clock is required.')
        self._revival_records = records
        self._revival_clock_origin = elapsed_rounds
        self._revival_quiet = quiet
        self._native_corpse_stamps = corpse_stamps if corpse_stamps is not None else {}
        self._native_body_witnesses = {}
        for uid, stamp in list(self._native_corpse_stamps.items()):
            unit, record = self.units.get(uid), records.get(uid)
            if (not isinstance(stamp, NativeCorpseStamp) or unit is None or record is None
                    or not matches_stamp(stamp, unit, record)):
                self._native_corpse_stamps.pop(uid, None)
                continue
            self._native_body_witnesses[uid] = NativeBodyWitness(
                stamp=stamp, body=unit, owner=record)

    def _revival_now(self):
        origin = getattr(self, '_revival_clock_origin', None)
        if type(origin) is not int or origin < 0:
            return None
        return origin if self._revival_quiet else origin + max(0, self.round_number - 1)

    def _observe_native_death(self, unit, *, was_dead, cause='combat'):
        """Call ONLY around an actual native damage/drain/death-save transition."""
        if was_dead or not unit.dead:
            return
        now = self._revival_now()
        if now is None:
            return  # Legacy/unbound deaths remain unknown, never stamped on load.
        unit.death_round, unit.death_cause = now, cause
        records = getattr(self, '_revival_records', {})
        record = records.get(unit.id)
        if (unit.controller != 'player' or self.units.get(unit.id) is not unit
                or record is None or record.id != unit.id):
            return  # No represented NPC spirit/body ownership.
        stamp = NativeCorpseStamp(record_id=record.id, unit_id=unit.id,
            death_round=now, death_cause=cause, death_event_id=new_id())
        self._native_corpse_stamps[unit.id] = stamp
        self._native_body_witnesses[unit.id] = NativeBodyWitness(
            stamp=stamp, body=unit, owner=record)

    def _native_death_save(self, unit, dice):
        from game_botanical_scene_elapsed import native_phase_consumed
        if native_phase_consumed(self,'death_save',unit.id):
            return None
        from srd.dying import death_save
        before = unit.dead
        result = death_save(unit, dice)
        self._observe_native_death(unit, was_dead=before)
        return result

    def _hp_max_ward(self, unit) -> str:
        """Name of what keeps this creature's Hit Point maximum from being reduced, or ""."""
        # SRD 5.2 Spell Descriptions -> Aura of Life (p. 111): while inside the 30-ft
        # Emanation, a living non-hostile creature's Hit Point maximum cannot be reduced.
        if hasattr(self, "_aura_of_life_protects") and self._aura_of_life_protects(unit):
            return "Aura of Life"
        # Thil's charm (original item, blackmarsh_castle_intrigue): the same ward for one battle.
        if "ci_vault_anchor_ward" in unit.conditions:
            return "Vault-Anchor Charm"
        return ""

    def _native_reduce_hp_max(self, unit, amount):
        """Every monster drain goes through here, so a ward is checked and logged once."""
        if amount > 0 and not unit.dead and (ward := self._hp_max_ward(unit)):
            self._push_log(
                "buff",
                actor=unit.name,
                attack_name=ward,
                text=f"{ward} shields {unit.name}'s Hit Point maximum from reduction.",
            )
            return 0
        from srd.drain import reduce_hp_max
        before = unit.dead
        result = reduce_hp_max(unit, amount)
        self._observe_native_death(unit, was_dead=before, cause='hp_max_zero')
        return result

    def _body_witness(self, target):
        witness = getattr(self, '_native_body_witnesses', {}).get(target.id)
        record = getattr(self, '_revival_records', {}).get(target.id)
        if (witness is None or witness.body is not target or witness.owner is not record
                or not matches_stamp(witness.stamp, target, record)
                or self._native_corpse_stamps.get(target.id) != witness.stamp):
            return None
        return witness

    def _personal_diamond(self, caster):
        record = getattr(self, '_revival_records', {}).get(caster.id)
        stock = self.consumable_stock
        if (record is None or record.id != caster.id or stock is None
                or stock.characters.get(caster.id) is not record):
            return None
        return next((item for item in record.carried if item.id == DIAMOND.item_id
                     and type(item.qty) is int and item.qty > 0), None)

    def _revivify_target_reason(self, caster, target, *, willing):
        from srd.c5_life_spells import revivify_reason
        now = self._revival_now()
        if now is None:
            return 'The death clock is not verified for this session.'
        if self.units.get(target.id) is not target:
            return 'That body is no longer present.'
        witness = self._body_witness(target)
        reason = revivify_reason(caster, target, now_round=now,
            personal_diamond=self._personal_diamond(caster) is not None,
            willing=willing, body_eligible=witness is not None)
        if reason:
            return reason
        from game_c5_revivify_quiet_scene import scoped_quiet_scene_touch_reason
        handled, scene_reason = scoped_quiet_scene_touch_reason(self, caster, target)
        if handled:
            return scene_reason
        # Root owns measured vertical touch/sight. Unintegrated botanical flight
        # refuses rather than silently projecting an airborne body to ground.
        if (self.botanical_context is not None or caster.flight_altitude_feet
                or target.flight_altitude_feet or caster.movement_mode == 'flight'
                or target.movement_mode == 'flight'):
            from game_c5_revivify_measured import measured_revivify_touch_reason
            return measured_revivify_touch_reason(self, caster, target)
        from los import cover_between
        from srd.abilities import _has_path
        from srd.grapple import distance
        if distance(caster, target) > 1:
            return 'The body is outside clear touch reach.'
        # Non-measured combat aftermath (durable_copy) places party units at (0, 0, 0);
        # los.has_los returns False for origin == target, which falsely blocked quiet Revivify.
        same_cell = (caster.position.x, caster.position.y) == (target.position.x, target.position.y)
        if same_cell:
            if cover_between(caster, target, list(self.units.values())) == 'total':
                return 'The body is outside clear touch reach.'
            return None
        if not _has_path(caster, target, list(self.units.values()), revivify_definition()):
            return 'The body is outside clear touch reach.'
        return None

    def _revivify_enablement(self, caster, ability, units):
        from srd.abilities import enablement
        enabled, reason, detail = enablement(caster, ability, units,
            spell_slot_cast_used=caster.id in self._spell_slot_turn.paid_casts)
        if not enabled:
            return enabled, reason, detail
        if caster.dead:
            return False, 'The caster must be alive.', detail
        if 'silenced' in caster.conditions:
            return False, 'Revivify requires its Verbal component.', detail
        if (ability.slot_level != 3 or ability.paid_slot_level not in (None, 3)
                or caster.metamagic_readied or 'quickened' in caster.conditions):
            return False, 'This Life spell requires an ordinary Action and a level-three slot.', detail
        targets = [u for u in self.units.values()
                   if not self._revivify_target_reason(caster, u, willing=True)]
        if not targets:
            return False, 'No eligible recently dead body is within touch reach.', detail
        return True, None, 'Action · Level 3 · Consume your carried 300 GP diamond after consent'

    def _revivify_targets(self, caster):
        return [u for u in self.units.values()
                if not self._revivify_target_reason(caster, u, willing=True)]

    def _cast_revivify(self, caster, ability, action):
        enabled, reason, _ = self._revivify_enablement(caster, ability, list(self.units.values()))
        if not enabled:
            raise ValueError(reason)
        if action.target_ids or action.target is not None or action.confirm or action.skill:
            raise ValueError('Choose one body for Revivify.')
        if not action.target_id:
            self.armed_action_id = 'revivify'
            self.selected_target_ids = []
            return self.to_state()
        target = self.units.get(action.target_id)
        if target is None:
            raise ValueError('That body is no longer present.')
        reason = self._revivify_target_reason(caster, target, willing=True)
        if reason:
            raise ValueError(reason)
        attempt = RevivalAttempt(caster_id=caster.id, target_id=target.id,
            death_event_id=self._body_witness(target).stamp.death_event_id)
        self._disarm()
        return self._offer_decision(target, 'Return to life',
            f'{caster.name} offers to return {target.name} to life with 1 Hit Point. '
            'Accept consumes the caster’s diamond and level-three spell slot; Refuse spends nothing.',
            kind='revivify_spirit', options=[DecisionOption(id='accept', label='Accept'),
                DecisionOption(id='refuse', label='Refuse')], data={'attempt': attempt})

    def _decide_revivify(self, target, option, data, action):
        from srd.c5_life_spells import revive
        attempt = data['attempt']
        caster = self.units.get(attempt.caster_id)
        if action.allocations or target.id != attempt.target_id:
            raise ValueError('Respond only for the offered spirit.')
        if option.id in {'refuse', 'skip'}:
            self.pending_decision, self._decision_data = None, {}
            self._push_log('spell', actor=target.name,
                           text=f'{target.name} declines the return to life. Nothing is spent.')
            return self._advance_queue()
        witness = self._body_witness(target)
        if (caster is None or option.id != 'accept' or witness is None
                or witness.stamp.death_event_id != attempt.death_event_id
                or self.selected_unit_id != caster.id):
            raise ValueError('That revival attempt is no longer available.')
        self._require_player_turn()
        enabled, reason, _ = self._revivify_enablement(caster, revivify_definition(), list(self.units.values()))
        failure = self._revivify_target_reason(caster, target, willing=True)
        if not enabled or failure:
            raise ValueError(failure or reason)
        diamond = self._personal_diamond(caster)
        record = self._revival_records[caster.id]
        # All validation precedes the deterministic mutation. The owning Work
        # publishes Unit+record+clock+RNG together in one campaign CAS; never call
        # ConsumableStock.spend/persist or mutate the authoritative disk record.
        from game_c5_revivify_inventory_delta import prepare_revival_debit, record_revival_debit
        debit = prepare_revival_debit(self, attempt)
        self._spend_cast(caster, revivify_definition())
        diamond.qty -= 1
        record.carried = [item for item in record.carried if item is not diamond or item.qty > 0]
        revive(target)
        record_revival_debit(self, debit)
        self._native_body_witnesses.pop(target.id, None)
        self._native_corpse_stamps.pop(target.id, None)
        self.pending_decision, self._decision_data = None, {}
        self._disarm()
        self._push_log('spell', actor=caster.name, target=target.name, attack_name='Revivify',
            text=f'{caster.name} casts Revivify; {target.name} returns to life with 1 Hit Point.')
        self._queue_ability_playback(caster, target, ability=revivify_definition(), outcome='hit',
            heal=1, impact=ImpactSpec(style='heal', asset='revivify',
                origin=Vec2(x=caster.position.x, y=caster.position.y),
                target=Vec2(x=target.position.x, y=target.position.y)))
        return self.to_state()


def quiet_revival_reason(state, hero, target_id):
    """Read-only server eligibility for the actual exploration service row."""
    from srd.abilities import enablement
    from srd.c5_life_spells import revivify_reason
    source, target = state.party.units[hero], state.party.units[target_id]
    caster = source.model_copy(deep=True)
    caster.action_available = True
    caster.extra_action = caster.leveled_spell_this_turn = False
    enabled, reason, _ = enablement(caster, revivify_definition(), state.party.units.values())
    if not enabled:
        return reason
    if caster.dead or 'silenced' in caster.conditions:
        return 'The caster must be alive and able to speak.'
    if caster.metamagic_readied or 'quickened' in caster.conditions:
        return 'This Life spell requires an ordinary Action.'
    if (caster.flight_altitude_feet or target.flight_altitude_feet
            or caster.movement_mode == 'flight' or target.movement_mode == 'flight'):
        return 'Measured corpse reach requires the flight integration.'
    record, owner = state.party.records[hero], state.party.records[target_id]
    stamp = state.native_corpse_stamps.get(target_id)
    return revivify_reason(caster, target, now_round=state.elapsed_rounds,
        personal_diamond=any(item.id == DIAMOND.item_id and type(item.qty) is int
                             and item.qty > 0 for item in record.carried),
        willing=True, body_eligible=stamp is not None and matches_stamp(stamp, target, owner))


def quiet_revivify(work, intent, program):
    """Real Game dispatch on an owned Work, using the existing one-round clock."""
    from adventure import district_services as services
    from consumables import ConsumableStock
    from models import CastAction, DecideAction
    from game_c5_revivify_quiet_scene import quiet_scene_revivify
    if quiet_scene_revivify(work, intent, program):
        return
    state = work.state
    if state.mode != 'explore':
        raise ValueError('Revivify here requires exploration.')
    if intent.operation == 'offer':
        if work.revival_game is not None or intent.attempt_id is not None:
            raise ValueError('Finish the current spirit decision first.')
        source = state.party.units.get(intent.hero)
        if source is None or intent.target not in state.party.units:
            raise ValueError('Choose heroes in this expedition.')
        simulation = services._simulation(state, work.rng)
        simulation.units = dict(state.party.units)
        caster = source.model_copy(deep=True)
        # Exploration Actions take one round. No portable resource is refilled.
        caster.action_available = True
        caster.extra_action = caster.leveled_spell_this_turn = False
        simulation.units[caster.id] = caster
        simulation.consumable_stock = ConsumableStock({}, list(state.party.records.values()))
        simulation._bind_revival_authority(state.party.records,
            elapsed_rounds=state.elapsed_rounds,
            corpse_stamps=state.native_corpse_stamps, quiet=True)
        simulation.selected_unit_id, simulation.active_side = caster.id, 'player'
        from game_c5_revivify_inventory_delta import revival_dispatch
        work.revival_game = simulation
        with revival_dispatch(work, program, simulation, quiet=True):
            simulation.apply(CastAction(unit_id=caster.id, ability_id='revivify', target_id=intent.target))
        return
    game = work.revival_game
    if game is None or game.pending_decision is None:
        raise ValueError('That spirit decision is no longer pending.')
    attempt = game._decision_data['attempt']
    if (intent.attempt_id != attempt.attempt_id or intent.hero != attempt.caster_id
            or intent.target != attempt.target_id):
        raise ValueError('Respond only to this revival attempt.')
    game._revival_clock_origin = state.elapsed_rounds
    from game_c5_revivify_inventory_delta import revival_dispatch
    with revival_dispatch(work, program, game, quiet=True):
        game.apply(DecideAction(decision_id=game.pending_decision.id,
                              option_id=intent.operation))
    if intent.operation == 'accept':
        for _r in (3, 4, 5, 6):
            setattr(state.party.units[intent.hero], f'spell_slots_{_r}', getattr(game.units[intent.hero], f'spell_slots_{_r}'))
        work.revived_this_intent.add(intent.target)
        for uid in (intent.hero, intent.target):
            unit, record = state.party.units[uid], state.party.records[uid]
            record.hp, record.hp_max = unit.hp, unit.hp_max
        work.notes.append(f'{state.party.units[intent.target].name} returns to life with 1 Hit Point.')
        services.elapse(state, 1, work.rng)
    work.revival_game = None
