"""Fireball131, Cover15, Areas176, Burning177, Metamagic66-67, SRD5.2.

Canonical rules/SRD_CC_v5.2.pdf; attribution NOTICE. Actual Game consumers with
test-local installation of the reviewed definition, never catalogue auto-grants.
These synthetic arenas do not certify earned progression or measured flight.
"""
from dataclasses import replace

import pytest
from pydantic import ValidationError

import game as game_module
import game_status
from game import GameSession
from game_c5_fireball import (
    BurningObject, C5FireballMixin, FIREBALL_ABILITY, FireballCreature,
    FireballPoint, FireballVolume, FireballWebContact, extinguish_burning_object,
    tick_burning_object,
)
from models import AreaEffect, CastAction, DecideAction, SelectAction
from models import SettleCombatAction, SpellSelection, Unit, Vec2, Vec3
from srd.abilities import ABILITIES
from srd.dice import Dice, ScriptedRng
from srd.spell_access import grant_selection, recommended, validate


if issubclass(GameSession, C5FireballMixin):
    PreparedGame = GameSession
else:
    class PreparedGame(C5FireballMixin, GameSession):
        pass


@pytest.fixture(autouse=True)
def installation(monkeypatch):
    monkeypatch.setitem(ABILITIES, 'fireball', FIREBALL_ABILITY)
    for module in (game_module, game_status):
        monkeypatch.setattr(module, 'AREA_SPELLS', module.AREA_SPELLS | {'fireball'})
    from srd.spell_access import SPELLS
    monkeypatch.setitem(SPELLS, 'fireball', {'name': 'Fireball', 'level': 3,
        'school': 'evocation', 'classes': ['sorcerer', 'wizard']})


def battle(rolls=None, *, chosen=True):
    game = PreparedGame(rng=ScriptedRng(rolls or [1]*500))
    choice = recommended('sorcerer', 5, previous=SpellSelection(
        prepared=['shield', 'magic_missile'] + (['fireball'] if chosen else []),
        cantrips=['fire_bolt']))
    validate('sorcerer', 5, choice)
    caster = Unit(id='ember', name='Ember', kind='mage', controller='player',
        class_kit='sorcerer', subclass='draconic_sorcery', class_level=5,
        position=Vec3(x=1, y=1), hp=100, hp_max=100, charisma=16,
        spell_slots_1=4, spell_slots_1_max=4, spell_slots_2=3, spell_slots_2_max=3,
        spell_slots_3=2, spell_slots_3_max=2,
        feature_uses={'sorcery_points': 5},
        spell_selection=choice, spell_selection_level=5)
    grant_selection(caster)
    target = Unit(id='foe', name='Foe', kind='fighter', controller='ai',
        position=Vec3(x=10, y=10), hp=100, hp_max=100, dexterity=10)
    game.units = {caster.id: caster, target.id: target}
    game.apply(SelectAction(unit_id=caster.id))
    return game


def cast(game, **kwargs):
    return game.apply(CastAction(unit_id='ember', ability_id='fireball', **kwargs))


def resources(game):
    unit = game.units['ember']
    return (unit.action_available, unit.bonus_available, unit.spell_slots_1,
        unit.spell_slots_2, unit.spell_slots_3, dict(unit.feature_uses),
        unit.leveled_spell_this_turn, list(game.rng._rolls))


def add(game, key, *, x=10, y=11, **kwargs):
    unit = Unit(id=key, name=key.title(), kind='fighter', controller='ai',
        position=Vec3(x=x, y=y), hp=100, hp_max=100, **kwargs)
    game.units[key] = unit
    return unit


def test_preview_cancel_uses_real_selected_access_without_cost_or_rng():
    game = battle()
    before = resources(game)
    state = cast(game, target=Vec2(x=10, y=10))
    assert state.ability_tiles and [hit.unit_id for hit in state.attackable_unit_ids] == ['foe']
    assert resources(game) == before
    choice = game.units['ember'].spell_selection
    assert len(choice.prepared) == 9 and {'shield', 'magic_missile', 'fireball'} <= set(choice.prepared)
    # Existing area disarm intent cancels targeting without paying the spell.
    game._disarm()
    assert resources(game) == before


def test_unselected_fireball_remains_unavailable_and_lower_picks_unchanged():
    game = battle(chosen=False)
    before = resources(game)
    with pytest.raises(ValueError, match='not available'):
        cast(game, target=Vec2(x=10, y=10), confirm=True)
    assert resources(game) == before
    choice = game.units['ember'].spell_selection
    assert len(choice.prepared) == 9 and {'shield', 'magic_missile'} <= set(choice.prepared)
    assert 'fireball' not in choice.prepared


def test_actual_common_roll_full_footprints_friendly_fire_and_paid_l3_once():
    game = battle([1]*8 + [1, 20, 1] + [1]*30)
    ally = add(game, 'ally', x=11, y=10)
    ally.controller = 'player'
    add(game, 'huge', x=13, y=10, footprint_w=2, footprint_h=2)
    state = cast(game, target=Vec2(x=10, y=10), confirm=True)
    assert [game.units[key].hp for key in ('ally', 'foe', 'huge')] == [92, 96, 92]
    caster = game.units['ember']
    assert (caster.spell_slots_1, caster.spell_slots_2, caster.spell_slots_3) == (4, 3, 1)
    assert not caster.action_available and caster.leveled_spell_this_turn
    damages = [entry for entry in state.combat_log if entry.kind == 'damage']
    assert len(damages) == 3 and all(entry.damage_faces == [1]*8 for entry in damages)
    assert not state.playback.critical and state.playback.d20 is None
    assert state.playback.projectile.target == Vec2(x=10, y=10)
    assert state.playback.projectile.miss_end == Vec2(x=10, y=10)
    assert state.playback.impact.target == Vec2(x=10, y=10)


def test_half_before_resistance_then_vulnerability_and_temp_hp():
    game = battle([2, 1, 1, 1, 1, 1, 1, 1, 20])
    target = game.units['foe']
    target.damage_resistances = ['fire']
    target.damage_vulnerabilities = ['fire']
    target.temp_hp = 3
    cast(game, target=Vec2(x=10, y=10), confirm=True)
    target = game.units['foe']
    assert target.hp == 99 and target.temp_hp == 0  # floor(9/2)//2*2 = 4


def test_caster_in_own_sphere_is_harmed_without_ending_other_concentration_automatically():
    game = battle([1]*8 + [20, 20] + [1]*30)
    caster = game.units['ember']
    caster.concentrating_ability = 'fog_cloud'
    caster.concentration_rounds_left = 10
    caster.area_effects = [AreaEffect(id='fog', ability_id='fog_cloud', source_id=caster.id,
        origin=Vec2(x=1, y=1), tiles=[Vec2(x=1, y=1)], slot_level=1)]
    state = cast(game, target=Vec2(x=1, y=1), confirm=True)
    caster = game.units['ember']
    assert caster.hp == 96 and caster.concentrating_ability == 'fog_cloud'
    assert len([entry for entry in state.combat_log if entry.kind == 'damage']) == 1


@pytest.mark.parametrize('extra', [
    {'target_ids': []}, {'target_id': 'foe'}, {'effect_color': 'blue'},
    {'condition': 'blinded'}, {'skill': 'arcana'}, {'slot_level': 2},
])
def test_invalid_intents_preserve_rng_personal_resources(extra):
    game = battle()
    before = resources(game)
    with pytest.raises(ValueError):
        cast(game, target=Vec2(x=10, y=10), confirm=True, **extra)
    assert resources(game) == before
    assert game.units['foe'].hp == 100 and game._pending is None


def test_wholly_immune_area_refuses_before_spend_roll_or_concentration_loss():
    game = battle()
    game.units['foe'].damage_immunities = ['fire']
    game.units['ember'].concentrating_ability = 'fog_cloud'
    before = resources(game)
    with pytest.raises(ValueError, match='cannot affect'):
        cast(game, target=Vec2(x=10, y=10), confirm=True)
    assert resources(game) == before
    assert game.units['ember'].concentrating_ability == 'fog_cloud'


def test_mixed_immune_and_vulnerable_area_spends_once():
    game = battle()
    game.units['foe'].damage_immunities = ['fire']
    add(game, 'other')
    cast(game, target=Vec2(x=10, y=10), confirm=True)
    assert game.units['foe'].hp == 100 and game.units['other'].hp == 92
    assert game.units['ember'].spell_slots_3 == 1


def test_down_and_dead_targets_use_actual_death_consumers():
    game = battle()
    game.units['foe'].hp = 0
    game.units['foe'].conditions = ['unconscious']
    dead = add(game, 'dead', x=11, y=10)
    dead.dead = True
    state = cast(game, target=Vec2(x=10, y=10), confirm=True)
    assert game.units['foe'].death_failures == 1
    assert 'dead' not in state.playback.target_ids


def test_charmed_charmer_in_area_refuses_before_spend():
    game = battle()
    caster = game.units['ember']
    game._add_status(game.units['foe'], caster, 'charm_person', ['charmed'])
    before = resources(game)
    with pytest.raises(ValueError, match='charmer'):
        cast(game, target=Vec2(x=10, y=10), confirm=True)
    assert resources(game) == before


def test_total_cover_blocks_blast_from_aim_not_from_caster():
    game = battle()
    game.units['ember'].position = Vec3(x=10, y=1)
    # Long wall: caster and foe share a side, but the blast origin is opposite.
    wall = Unit(id='wall', name='Wall', kind='huge_boulder', controller='scenery',
        position=Vec3(x=9, y=0), footprint_w=1, footprint_h=8, cover_degree='total')
    game.units['wall'] = wall
    game.units['wall2'] = Unit(id='wall2', name='Wall', kind='huge_boulder', controller='scenery',
        position=Vec3(x=9, y=8), footprint_w=1, footprint_h=7, cover_degree='total')
    # Internal point geometry cannot bypass the caster's clear path to the aim.
    with pytest.raises(ValueError, match='clear path'):
        game._fireball_volume(game.units['ember'], FIREBALL_ABILITY, FireballPoint(x=8, y=10))
    wall.position.y = 3
    wall.footprint_h = 5
    game.units['foe'].position = Vec3(x=10, y=6)
    volume = game._fireball_volume(game.units['ember'], FIREBALL_ABILITY, FireballPoint(x=8, y=2))
    assert 'foe' not in [hit.unit_id for hit in volume.creatures]


def test_cover_bonus_origin_and_partial_footprint_are_real_geometry():
    game = battle()
    game.units['ember'].position = Vec3(x=10, y=1)
    game.units['foe'].position = Vec3(x=10, y=10)
    wall = Unit(id='wall', name='Low wall', kind='huge_boulder', controller='scenery',
        position=Vec3(x=10, y=9), footprint_w=1, footprint_h=1, cover_degree='half')
    game.units['wall'] = wall
    volume = game._fireball_volume(game.units['ember'], FIREBALL_ABILITY, FireballPoint(x=10, y=8))
    hit = next(hit for hit in volume.creatures if hit.unit_id == 'foe')
    assert hit.cover_bonus == 2
    opposite = game._fireball_volume(game.units['ember'], FIREBALL_ABILITY, FireballPoint(x=10, y=11))
    assert next(hit.cover_bonus for hit in opposite.creatures if hit.unit_id == 'foe') == 0


@pytest.mark.parametrize(('mode', 'reason'), [
    ('botanical', 'scene_runtime_actual_current_owner_required'),
    ('airborne', 'measured'),
    ('height', 'measured'),
])
def test_unsupported_measured_geometry_refuses_before_rng(mode, reason):
    game = battle()
    before = resources(game)
    if mode == 'botanical':
        game.botanical_context = object()
    elif mode == 'airborne':
        game.units['foe'].flight_altitude_feet = 10
    point = FireballPoint(x=10, y=10, height_feet=5 if mode == 'height' else 0)
    with pytest.raises(ValueError, match=reason):
        game._fireball_volume(game.units['ember'], FIREBALL_ABILITY, point)
    assert resources(game) == before


def web(game, *, key='web', x=10, y=10):
    owner = add(game, key+'-owner', x=14, y=0)
    owner.concentrating_ability = 'web'
    owner.concentration_rounds_left = 10
    area = AreaEffect(id=key, ability_id='web', source_id=owner.id,
        origin=Vec2(x=x, y=y), tiles=[Vec2(x=x, y=y)], slot_level=2)
    owner.area_effects = [area]
    return area


def test_web_only_cast_ignites_actual_source_and_existing_one_round_cleanup():
    game = battle()
    del game.units['foe']
    area = web(game)
    cast(game, target=Vec2(x=10, y=10), confirm=True)
    assert area.burning_tiles == {'10,10': {'source': 'ember', 'side': 'player'}}
    assert game.units['ember'].spell_slots_3 == 1
    game._web_turn_start('player', unit_id='ember')
    assert area.tiles == [] and area.burning_tiles == {}


def test_authored_objects_ignite_without_blanket_harm_to_scenery_or_inventory():
    game = battle()
    del game.units['foe']
    for key, flammable in [('timber', True), ('stone', False)]:
        game.units[key] = Unit(id=key, name=key.title(), kind='grain_sacks', controller='scenery',
            position=Vec3(x=10, y=10 if flammable else 11), object_flammable=flammable,
            object_damageable=True, hp=10, hp_max=10, cover_degree='none')
    cast(game, target=Vec2(x=10, y=10), confirm=True)
    assert game.units['timber'].object_burning and not game.units['stone'].object_burning
    assert game.units['timber'].hp == game.units['stone'].hp == 10


def answer(game, *, option='use', allocations=None):
    decision = game.pending_decision
    return game.apply(DecideAction(decision_id=decision.id, option_id=option,
                                  allocations=allocations or {}))


def test_careful_real_optional_replay_protects_selected_only_and_keeps_original_roll():
    game = battle()
    add(game, 'ally')
    caster = game.units['ember']
    caster.metamagic_choices = ['careful']
    caster.metamagic_readied = 'careful'
    before = resources(game)
    cast(game, target=Vec2(x=10, y=10), confirm=True)
    assert game._tactical_resume['kind'] == 'metamagic_targets'
    assert resources(game) == before
    with pytest.raises(ValueError, match='limits'):
        answer(game, allocations={'not-affected': 1})
    state = answer(game, allocations={'ally': 1})
    assert game.units['ally'].hp == 100 and game.units['foe'].hp == 92
    assert game.units['ember'].feature_uses['sorcery_points'] == 4
    assert [entry.damage_faces for entry in state.combat_log if entry.kind == 'damage'] == [[1]*8, [1]*8]


def test_heightened_actual_one_target_disadvantage():
    game = battle([1]*8 + [1, 20] + [1]*30)
    caster = game.units['ember']
    caster.metamagic_choices = ['heightened']
    caster.metamagic_readied = 'heightened'
    cast(game, target=Vec2(x=10, y=10), confirm=True)
    answer(game, allocations={'foe': 1})
    assert game.units['foe'].hp == 92 and game.rng._rolls == [1]*30
    assert game.units['ember'].feature_uses['sorcery_points'] == 3


def test_empowered_common_faces_rerolled_once_and_shared_by_all_targets():
    game = battle([1]*8 + [6, 1, 1] + [1]*30)
    add(game, 'ally')
    game.units['ember'].metamagic_choices = ['empowered']
    before = resources(game)
    cast(game, target=Vec2(x=10, y=10), confirm=True)
    assert game._tactical_resume['kind'] == 'metamagic_empowered' and resources(game) == before
    state = answer(game, allocations={'0': 1})
    assert game.units['ally'].hp == game.units['foe'].hp == 87
    assert game.units['ember'].feature_uses['sorcery_points'] == 4
    assert all(entry.damage_faces == [6]+[1]*7 for entry in state.combat_log if entry.kind == 'damage')


def test_distant_preserves_radius_and_paid_slot():
    game = battle()
    from grid import Grid
    game.grid = Grid(width=50, height=15)
    game.units['foe'].position = Vec3(x=40, y=10)
    before = resources(game)
    with pytest.raises(ValueError, match='clear path'):
        cast(game, target=Vec2(x=40, y=10), confirm=True)
    assert resources(game) == before
    game.units['ember'].metamagic_choices = ['distant']
    game.units['ember'].metamagic_readied = 'distant'
    state = cast(game, target=Vec2(x=40, y=10), confirm=True)
    assert game.units['foe'].hp == 92 and game.units['ember'].spell_slots_3 == 1
    assert game.units['ember'].feature_uses['sorcery_points'] == 4
    assert max(tile.x for tile in state.playback.impact.tiles) == 44


def test_quickened_uses_bonus_and_preserves_real_action():
    game = battle()
    caster = game.units['ember']
    caster.metamagic_choices = ['quickened']
    caster.metamagic_readied = 'quickened'
    cast(game, target=Vec2(x=10, y=10), confirm=True)
    caster = game.units['ember']
    assert caster.action_available and not caster.bonus_available
    assert caster.spell_slots_3 == 1 and caster.feature_uses['sorcery_points'] == 3


@pytest.mark.parametrize('option', ['twinned', 'extended'])
def test_inapplicable_metamagic_does_not_spend(option):
    game = battle()
    game.units['ember'].metamagic_choices = [option]
    game.units['ember'].metamagic_readied = option
    before = resources(game)
    with pytest.raises(ValueError):
        cast(game, target=Vec2(x=10, y=10), confirm=True)
    assert resources(game) == before


def test_paid_effective_rank_context_is_consumed_without_recounting():
    game = battle([1]*9 + [1]*30)
    ability = replace(FIREBALL_ABILITY, slot_level=4, paid_slot_level=3)
    volume = game._fireball_volume(game.units['ember'], ability, FireballPoint(x=10, y=10))
    game._resolve_fireball(game.units['ember'], ability, volume)
    assert game.units['foe'].hp == 91 and game.units['ember'].spell_slots_3 == 1


def test_repeated_settle_does_not_repeat_damage_cost_or_roll():
    game = battle()
    state = cast(game, target=Vec2(x=10, y=10), confirm=True)
    before = resources(game)
    game.apply(SettleCombatAction())
    assert game.units['foe'].hp == 92 and resources(game) == before
    game.apply(SettleCombatAction())
    assert game.units['foe'].hp == 92 and resources(game) == before


@pytest.mark.parametrize('bad', [True, 0.0, '2', -1, 3])
def test_volume_cover_is_strict_not_a_coerced_or_unprinted_bonus(bad):
    with pytest.raises(ValidationError):
        FireballCreature(unit_id='foe', cover_bonus=bad)


def test_immutable_closed_unique_volume_and_json_roundtrip():
    point = FireballPoint(x=10, y=10)
    volume = FireballVolume(geometry='ordinary_grid', aim=point, cells=(point,),
        creatures=(FireballCreature(unit_id='foe'),))
    assert FireballVolume.model_validate_json(volume.model_dump_json()) == volume
    with pytest.raises(ValidationError):
        volume.geometry = 'measured'
    with pytest.raises(ValidationError):
        FireballPoint(x=1, y=1, invented=1)
    with pytest.raises(ValidationError):
        FireballVolume(geometry='ordinary_grid', aim=point, cells=(point, point))
    with pytest.raises(ValidationError):
        FireballVolume(geometry='ordinary_grid', aim=point, cells=(point,),
            creatures=(FireballCreature(unit_id='foe'), FireballCreature(unit_id='foe')))


def burning(**kwargs):
    fields = dict(object_id='timber', hp=10, hp_max=10, burning=True, last_tick_round=50)
    fields.update(kwargs)
    return BurningObject(**fields)


def test_burning_authoritative_elapsed_rounds_duplicate_tick_and_restart_codec():
    rng = ScriptedRng([2, 3, 1])
    record = tick_burning_object(burning(), now_round=52, dice=Dice(rng))
    assert record.hp == 5 and record.last_tick_round == 52 and rng._rolls == [1]
    loaded = BurningObject.model_validate_json(record.model_dump_json())
    assert tick_burning_object(loaded, now_round=52, dice=Dice(rng)) == loaded
    assert rng._rolls == [1]
    assert tick_burning_object(loaded, now_round=53, dice=Dice(rng)).hp == 4


def test_burning_defenses_and_destroyed_objects_stop_consuming_rolls():
    rng = ScriptedRng([3, 4, 4])
    record = tick_burning_object(burning(hp=3, resistances=('fire',),
        vulnerabilities=('fire',)), now_round=55, dice=Dice(rng))
    assert record.hp == 0 and not record.burning and record.last_tick_round == 55
    assert rng._rolls == [4]
    immune_rng = ScriptedRng([4])
    assert tick_burning_object(burning(immunities=('fire',)), now_round=51,
        dice=Dice(immune_rng)).hp == 10


@pytest.mark.parametrize('method', ['doused', 'submerged', 'suffocated'])
def test_extinguishing_retains_actual_damage_clock_and_next_quiet_time(method):
    damaged = burning(hp=4)
    record = extinguish_burning_object(damaged, method=method)
    rng = ScriptedRng([4])
    settled = tick_burning_object(record, now_round=1850, dice=Dice(rng))
    assert settled.hp == 4 and not settled.burning and rng._rolls == [4]
    assert settled.last_tick_round == 1850


@pytest.mark.parametrize('now', [49, True, 51.0, '51'])
def test_bad_burning_clock_refuses_without_rng(now):
    rng = ScriptedRng([4])
    with pytest.raises(ValueError):
        tick_burning_object(burning(), now_round=now, dice=Dice(rng))
    assert rng._rolls == [4]
