"""Fear130/Frightened182/Dash180/Concentration178, SRD_CC_v5.2.pdf; NOTICE.

These exercise real GameSession primitives through the owned preparation mixin.
The preparation does not install shared dispatch. A separately retained review
snapshot proves the proposed ordinary API/turn hooks before Root integrates them.
"""
from copy import deepcopy
from dataclasses import replace
import random
import json
from pathlib import Path
import subprocess
import sys

import pytest
from pydantic import ValidationError

from adventure.resources import arena_copy, durable_copy, recover
from consumables import ConsumableStock
from game import GameSession
from game_c5_fear import (C5FearMixin, FEAR_ABILITY, FearSource, active_fear_sources,
    drop_held_items, fear_approach_prefix, fear_source_visible, frightened_sources,
    held_drop_plan, reconcile_held_records, safest_fear_route)
from grid import Grid
from models import (AreaEffect, CastAction, CharacterRecord, DroppedHeldItem,
    EquippedGear, ItemStack, SavedParty, SettleCombatAction, SettleMoveAction, Unit, Vec2, Vec3, WeaponSet)
from srd.abilities import ABILITIES
from srd.character import unit_from_character
from srd.dice import ScriptedRng


if issubclass(GameSession, C5FearMixin):
    PreparedGame = GameSession
else:
    class PreparedGame(C5FearMixin, GameSession):
        """Explicitly exposes the owned mixin; no production MRO/registry edit."""


@pytest.fixture(autouse=True)
def reviewed_definition(monkeypatch):
    # Exact definition supplied to Root; test-local registration only permits
    # existing status/description/playback helpers to describe the owned source.
    monkeypatch.setitem(ABILITIES, 'fear', FEAR_ABILITY)


def arena(*, rolls=None, width=15, height=15):
    game = PreparedGame(random.Random(7))
    game._clear_arena_hooks()
    game.grid = Grid(width=width, height=height)
    caster = Unit(id='caster', name='Ember', kind='mage', controller='player',
        position=Vec3(x=7, y=12, z=0), class_kit='sorcerer', class_level=5,
        subclass='draconic_sorcery', hp=45, hp_max=45, charisma=16,
        proficiency_bonus=3, spellcasting_ability='charisma', spell_slots_3=2,
        spell_slots_3_max=2, granted_abilities=['fear', 'fire_bolt'],
        feature_uses={'sorcery_points':5}, movement_max=6, movement_remaining=6)
    target = Unit(id='target', name='Target', kind='goblin_spear', controller='ai',
        position=Vec3(x=7, y=7, z=0), hp=50, hp_max=50,
        movement_max=6, movement_remaining=6)
    game.units = {caster.id:caster, target.id:target}
    game.selected_unit_id = caster.id
    game.active_side = 'player'
    game._pending, game._playback_queue = None, []
    game.deployment_pending = False
    game.show_deployment_zone = False
    game.rng = ScriptedRng(rolls if rolls is not None else [1] * 30)
    game.clear_combat_log()
    return game, caster, target


def cast(game, caster, *, aim=None, confirm=True, ability=FEAR_ABILITY, **kwargs):
    return game._cast_c5_fear(caster, ability, CastAction(unit_id=caster.id,
        ability_id='fear', target=aim or Vec2(x=7, y=6), confirm=confirm, **kwargs))


def affect(game, caster, target, *, slot=3, dc=14):
    caster.concentrating_ability = 'fear'
    caster.concentration_rounds_left = 10
    if target.id not in caster.concentration_target_ids:
        caster.concentration_target_ids.append(target.id)
    target.status_sources.append(FearSource(source=caster.id, side=caster.controller,
        conditions=['frightened'], rounds=10, dc=dc, slot=slot).model_dump())
    from srd.status import sync_status
    sync_status(target)


def held_hero(game, target, main='longsword', off='shield'):
    items = [item for item in (main, off) if item]
    record = CharacterRecord(id=target.id, name='Arden', species_id='human',
        background_id='soldier', class_id='fighter', class_level=5, kind='fighter', subclass='champion',
        hp=45, hp_max=45, strength=16, dexterity=12,
        equipped=EquippedGear(weapon_sets=[WeaponSet(main_hand=main, off_hand=off), WeaponSet()]),
        carried=[ItemStack(id=item,name=item,qty=items.count(item)) for item in set(items)]
            + [ItemStack(id='arcane_focus', name='Carried focus',qty=1)])
    import gear
    gear.validate(record)
    hero = unit_from_character(record, (target.position.x, target.position.y), 'S', target.id)
    game.units[target.id] = hero
    game.consumable_stock = ConsumableStock({}, [record])
    return hero, record


def settle(game):
    while game._pending is not None:
        game.apply(SettleMoveAction() if game._pending.kind == 'move' else SettleCombatAction())


def test_actual_30_foot_cone_clear_path_full_footprint_once_and_allies():
    game, caster, target = arena(rolls=[1,1])
    target.footprint_w = target.footprint_h = 2
    ally = Unit(id='ally', name='Ally', kind='fighter', controller='player',
        position=Vec3(x=8,y=8,z=0), hp=40,hp_max=40)
    outside = Unit(id='outside', name='Outside', kind='goblin_spear', controller='ai',
        position=Vec3(x=7,y=5,z=0), hp=40,hp_max=40)
    game.units.update(ally=ally, outside=outside)
    preview = cast(game,caster,confirm=False)
    assert set(game.selected_target_ids) == {'target','ally'}
    assert caster.spell_slots_3 == 2 and caster.action_available and game.rng._rolls == [1,1]
    cast(game,caster)
    assert len(target.status_sources) == len(ally.status_sources) == 1
    assert not outside.status_sources and caster.spell_slots_3 == 1
    assert not caster.action_available and caster.bonus_available
    assert caster.concentrating_ability == 'fear' and caster.concentration_rounds_left == 10
    assert not game.rng._rolls
    assert preview.playback is None and game.to_state().playback.impact.asset == 'fear'


@pytest.mark.parametrize('kwargs', [{'target_ids':[]},{'target_id':'target'},{'effect_color':'red'}])
def test_individual_selection_and_color_refuse_without_rng_or_resources(kwargs):
    game,caster,_ = arena()
    before = caster.model_dump(mode='json'), list(game.rng._rolls)
    with pytest.raises(ValueError):cast(game,caster,**kwargs)
    assert (caster.model_dump(mode='json'),game.rng._rolls) == before


def test_empty_dead_scenery_and_whole_immune_selection_refuse_before_spend():
    game,caster,target = arena()
    target.dead = True
    with pytest.raises(ValueError,match='can be affected'):cast(game,caster)
    target.dead = False
    target.controller = 'scenery'
    with pytest.raises(ValueError,match='clear path'):cast(game,caster)
    target.controller = 'ai'
    target.condition_immunities = ['frightened']
    with pytest.raises(ValueError,match='can be affected'):cast(game,caster)
    assert caster.spell_slots_3 == 2 and caster.action_available and len(game.rng._rolls) == 30


def test_saved_target_does_not_drop_or_concentrate_and_caster_replaces_old_source():
    game,caster,target = arena(rolls=[20])
    target, record = held_hero(game,target)
    before = record.model_dump(mode='json')
    caster.concentrating_ability, caster.concentration_target_ids = 'bless', [target.id]
    target.conditions = ['blessed']
    cast(game,caster)
    assert record.model_dump(mode='json') == before and not target.dropped_held_items
    assert not caster.concentrating_ability and 'blessed' not in target.conditions
    assert caster.spell_slots_3 == 1 and not caster.action_available and not game.rng._rolls


def test_real_owned_weapon_shield_drop_deactivates_ac_and_retains_inventory_once():
    game,caster,target = arena(rolls=[1])
    target,record = held_hero(game,target)
    original = deepcopy(record.carried)
    ac = target.armor_class
    cast(game,caster)
    assert target.armor_class == ac - 2 and target.free_hands == 2
    assert not record.equipped.weapon and not record.equipped.shield
    assert record.carried == original
    assert [(item.item_id,item.held_slot) for item in target.dropped_held_items] == [
        ('longsword','main_hand'),('shield','shield')]
    assert all(item.position == Vec2(x=7,y=7) for item in target.dropped_held_items)
    assert target.dropped_weapon and target.dropped_weapon_at == Vec2(x=7,y=7)
    assert not target.equipped_weapon_id and not target.offhand_profile
    assert not any(item.item_id == 'arcane_focus' for item in target.dropped_held_items)
    game._end_concentration(caster.id)
    assert len(target.dropped_held_items) == 2 and target.dropped_weapon
    assert drop_held_items(game,target) == []


def test_failed_immune_save_still_drops_actual_held_things_without_condition():
    game,caster,target = arena(rolls=[1])
    target,record = held_hero(game,target)
    target.condition_immunities = ['frightened']
    cast(game,caster)
    assert len(target.dropped_held_items) == 2 and not target.status_sources
    assert 'frightened' not in target.conditions and not caster.concentrating_ability
    assert caster.spell_slots_3 == 1 and record.carried


def test_lit_held_torch_drops_light_without_consuming_fuel_or_carried_copies():
    game,_,target = arena()
    target,record = held_hero(game,target,main='torch',off=None)
    record.light_state = {'lit':'torch','fuel':{'torch':300},'hooded':False}
    from srd.carried_light import projection
    target.carried_light = projection(record)
    drop_held_items(game,target)
    assert not target.carried_light and record.light_state['fuel']['torch'] == 300
    assert target.dropped_held_items[0].held_slot == 'light'
    assert next(item.qty for item in record.carried if item.id == 'torch') == 1


def test_duplicate_copy_and_already_dropped_preset_cannot_fabricate_owned_held_item():
    game,_,target = arena()
    target,record = held_hero(game,target,'dagger','dagger')
    plan = held_drop_plan(game,target)
    assert len(plan.slots) == 2
    record.carried[0].qty = 1 if record.carried[0].id == 'dagger' else record.carried[0].qty
    # Set the actual dagger stack directly regardless of carried ordering.
    next(item for item in record.carried if item.id == 'dagger').qty = 1
    with pytest.raises(ValueError):held_drop_plan(game,target)
    next(item for item in record.carried if item.id == 'dagger').qty = 2
    target.dropped_held_items = [DroppedHeldItem(item_id='dagger',held_slot='main_hand')]
    with pytest.raises(ValueError,match='already dropped'):held_drop_plan(game,target)


def test_managed_gear_without_record_refuses_before_cast_roll_spend_or_source_loss():
    game,caster,target = arena()
    target.equipment_managed = True
    caster.concentrating_ability = 'bless'
    with pytest.raises(ValueError,match='actual personal record'):cast(game,caster)
    assert caster.spell_slots_3 == 2 and caster.action_available
    assert caster.concentrating_ability == 'bless' and len(game.rng._rolls) == 30


def test_quiet_and_new_arena_normalize_tile_only_and_rest_never_retrieves():
    game,_,target = arena()
    target,record = held_hero(game,target)
    drop_held_items(game,target)
    quiet = durable_copy(target)
    assert all(item.position is None for item in quiet.dropped_held_items)
    assert quiet.dropped_weapon and quiet.dropped_weapon_at is None
    assert target.dropped_held_items[0].position == Vec2(x=7,y=7)
    recover(quiet,quiet.model_copy(deep=True))
    assert len(quiet.dropped_held_items) == 2 and quiet.dropped_weapon
    restored = arena_copy(quiet,target)
    assert len(restored.dropped_held_items) == 2 and all(item.position is None for item in restored.dropped_held_items)
    assert Unit.model_validate_json(restored.model_dump_json()).dropped_held_items == restored.dropped_held_items


def test_record_reconciliation_prevents_reappearing_gear_preserves_current_clock_fuel():
    game,_,target = arena()
    target,record = held_hero(game,target,'torch',None)
    authority = record.model_copy(deep=True)
    record.light_state = {'lit':'torch','fuel':{'torch':300}}
    authority.light_state = {'lit':'torch','fuel':{'torch':240}}
    before = deepcopy(authority.carried)
    drop_held_items(game,target)
    reconcile_held_records(game,{target.id:authority})
    assert authority.equipped.weapon is None and authority.carried == before
    assert authority.light_state['fuel']['torch'] == 240


def test_latest_provider_wins_even_lower_paid_rank_and_old_provider_resumes():
    game,caster,target = arena()
    affect(game,caster,target,slot=5)
    newer = caster.model_copy(deep=True)
    newer.id,newer.position = 'newer',Vec3(x=2,y=7,z=0)
    game.units[newer.id] = newer
    affect(game,newer,target,slot=3)
    assert [row.source for row in active_fear_sources(game,target)] == ['newer']
    assert len(target.status_sources) == 2 and [u.id for u in frightened_sources(game,target)] == ['newer']
    game._end_concentration(newer.id)
    assert [row.source for row in active_fear_sources(game,target)] == ['caster']
    assert 'frightened' in target.conditions


@pytest.mark.parametrize('change', ['dead','incapacitated','ended','missing','duration'])
def test_source_authority_and_closed_corruption_guards(change):
    game,caster,target = arena()
    affect(game,caster,target)
    if change == 'dead':caster.dead = True
    elif change == 'incapacitated':caster.conditions.append('incapacitated')
    elif change == 'ended':caster.concentrating_ability = ''
    elif change == 'missing':game.units.pop(caster.id)
    else:
        caster.concentration_rounds_left = 11
        with pytest.raises(ValueError,match='clock'):active_fear_sources(game,target)
        return
    assert active_fear_sources(game,target) == []


@pytest.mark.parametrize('key,value', [('rounds',True),('rounds',21),('dc',0),('slot',2),
    ('conditions',['poisoned']),('extra','invalid'),('concentration',False)])
def test_fear_payload_closed_typed_roundtrip(key,value):
    raw = FearSource(source='caster',side='player',conditions=['frightened'],rounds=10,dc=14,slot=3).model_dump()
    raw[key] = value
    with pytest.raises(ValidationError):FearSource.model_validate(raw)


def test_turn_dash_current_speed_cost_no_physical_forced_exemption_and_no_repeat_grant():
    game,caster,target = arena()
    affect(game,caster,target)
    game.active_side,game.active_unit_id = 'enemy',target.id
    game.initiative_order = [caster.id,target.id]
    game.initiative_index = 1
    target.mastery_marks = [{'kind':'slow','source':'caster'}]
    from srd.mastery import effective_speed
    target.movement_remaining = effective_speed(target)
    assert game._start_fear_turn(target)
    assert not target.action_available and target.movement_remaining == 8
    assert game._pending.kind == 'move' and not game._pending.cancellable
    assert not game._pending.free and game._pending.movement_kind == 'ordinary'
    before = target.movement_remaining,game._playback_seq
    assert game._start_fear_turn(target)
    assert (target.movement_remaining,game._playback_seq) == before


@pytest.mark.parametrize('condition', ['restrained','grappled','incapacitated','unconscious','stunned','petrified'])
def test_nowhere_or_zero_speed_does_not_spend_dash_or_teleport(condition):
    game,caster,target = arena()
    affect(game,caster,target)
    target.conditions.append(condition)
    game.active_side,game.active_unit_id = 'enemy',target.id
    before = target.position.model_dump(),target.movement_remaining
    assert game._start_fear_turn(target)
    assert game._pending is None and target.action_available
    assert (target.position.model_dump(),target.movement_remaining) == before


def test_different_turn_source_blocks_closer_edges_and_same_spell_older_does_not_stack():
    game,caster,target = arena()
    affect(game,caster,target,slot=5)
    newer = caster.model_copy(deep=True)
    newer.id,newer.position = 'newer',Vec3(x=2,y=7,z=0)
    game.units[newer.id] = newer
    affect(game,newer,target,slot=3)
    assert fear_approach_prefix(game,target,[(7,7),(8,8)]) == 1
    target.frightened_of = caster.id
    assert fear_approach_prefix(game,target,[(7,7),(8,8)]) == 0


def test_footprint_wall_corner_difficult_cost_and_routes_never_get_closer():
    game,caster,target = arena()
    affect(game,caster,target)
    target.footprint_w = target.footprint_h = 2
    target.position = Vec3(x=7,y=8,z=0)
    game.difficult_terrain = {(x,y) for x in range(15) for y in range(15)}
    wall = Unit(id='wall',name='Wall',kind='huge_boulder',controller='scenery',position=Vec3(x=7,y=6,z=0))
    game.units[wall.id] = wall
    route = safest_fear_route(game,target,caster,4)
    assert route is not None and route.cost <= 4
    assert all((7,6) not in target.model_copy(update={'position':Vec3(x=x,y=y,z=0)}).occupied_cells()
               for x,y in route.path)
    assert fear_approach_prefix(game,target,route.path) == len(route.path)-1
    assert len(route.path) <= 3


def test_risky_legal_oa_route_is_not_nowhere_and_observed_safe_route_is_preferred():
    game,caster,target = arena(width=15,height=15)
    target.position = Vec3(x=7,y=10,z=0)
    affect(game,caster,target)
    # Caster is a real armed visible hostile reactor; every away step from
    # adjacent target provokes. This never grants the Push movement exemption.
    caster.position = Vec3(x=7,y=11,z=0)
    caster.attack_name,caster.attack_kind = 'Mace','melee'
    caster.damage_dice,caster.damage_die = 1,6
    route = safest_fear_route(game,target,caster,2)
    assert route is not None and route.path[-1][1] <= 8
    events = game._walk_events_with_oa(target,route.path,route.facings,cancellable=False)
    assert any(getattr(event,'opportunity',False) for event in events)
    caster.reaction_available = False
    safe = safest_fear_route(game,target,caster,2)
    assert safe is not None


def test_live_visible_web_risk_avoided_but_only_risky_route_remains_legal():
    game,caster,target = arena()
    affect(game,caster,target)
    web_owner = caster.model_copy(deep=True)
    web_owner.id,web_owner.concentrating_ability = 'web-owner','web'
    web_owner.area_effects = [AreaEffect(id='zone',ability_id='web',source_id=web_owner.id,
        origin=Vec2(x=7,y=6),tiles=[Vec2(x=7,y=6)],slot_level=2)]
    game.units[web_owner.id] = web_owner
    route = safest_fear_route(game,target,caster,2)
    assert route is not None and (7,6) not in route.path
    # A corridor restricts legal movement to one Web-bearing route.
    for index,cell in enumerate([(6,6),(6,7),(6,8),(8,6),(8,7),(8,8),(7,8)]):
        game.units[f'wall{index}'] = Unit(id=f'wall{index}',name='Wall',kind='huge_boulder',
            controller='scenery',position=Vec3(x=cell[0],y=cell[1],z=0))
    route = safest_fear_route(game,target,caster,2)
    assert route is not None and route.path[1] == (7,6)


def test_out_of_sight_retry_once_at_real_end_not_refresh_or_settle_and_row_isolation():
    game,caster,target = arena(rolls=[20])
    affect(game,caster,target)
    game.units['wall'] = Unit(id='wall',name='Wall',kind='huge_boulder',controller='scenery',
        position=Vec3(x=7,y=9,z=0))
    assert not fear_source_visible(game,target,caster)
    target.status_sources.append(dict(spell='ray_of_sickness',source='another',side='ai',
        conditions=['poisoned'],rounds=10))
    game.to_state();game.to_state()
    assert game.rng._rolls == [20]
    game._end_fear_turn(target)
    assert not game.rng._rolls and not active_fear_sources(game,target)
    assert target.status_sources[0]['spell'] == 'ray_of_sickness'
    game._end_fear_turn(target)
    assert not game.rng._rolls


def test_hidden_caster_keeps_los_and_does_not_fabricate_retry():
    game,caster,target = arena(rolls=[])
    affect(game,caster,target)
    caster.conditions = ['hidden','invisible']
    assert fear_source_visible(game,target,caster)
    game._end_fear_turn(target)
    assert len(target.status_sources) == 1 and game.rng._rolls == []


def test_failed_retry_and_down_zero_hp_retry_use_same_source_dc_without_action():
    game,caster,target = arena(rolls=[1])
    affect(game,caster,target)
    target.hp = 0
    target.conditions.extend(['unconscious','incapacitated'])
    target.action_available = target.bonus_available = target.reaction_available = False
    game.units['wall'] = Unit(id='wall',name='Wall',kind='huge_boulder',controller='scenery',
        position=Vec3(x=7,y=9,z=0))
    game._end_fear_turn(target)
    assert len(target.status_sources) == 1 and game.rng._rolls == []
    assert not any((target.action_available,target.bonus_available,target.reaction_available))


def test_damage_never_uses_turn_undead_cleanup_for_fear_and_concentration_loss_removes_only_source():
    game,caster,target = arena()
    affect(game,caster,target)
    from srd.dice import Dice
    game._hurt(target,2,Dice(game.rng),damage_type='fire',source=caster)
    assert active_fear_sources(game,target) and target.frightened_of == ''
    game._end_concentration(caster.id)
    assert not target.status_sources and 'frightened' not in target.conditions


@pytest.mark.parametrize('mode,altitude', [('flight',0),('ground',10)])
def test_unintegrated_measured_flight_is_explicit_refusal_not_nowhere(mode,altitude):
    game,caster,target = arena()
    affect(game,caster,target)
    target.movement_mode,target.flight_altitude_feet = mode,altitude
    with pytest.raises(ValueError,match='live flight graph'):safest_fear_route(game,target,caster,6)


@pytest.mark.parametrize('value', [1,0,'true',None])
def test_concentration_literal_cannot_coerce_integer_or_string(value):
    raw = FearSource(source='caster',side='player',conditions=['frightened'],rounds=10,dc=14,slot=3).model_dump()
    raw['concentration'] = value
    with pytest.raises(ValidationError):FearSource.model_validate(raw)


def test_prepared_drop_and_fear_survive_real_saved_party_process_restart(tmp_path):
    """Actual cast/drop → durable bag → disk → fresh interpreter; no earned claim."""
    from persist import JsonStore
    game,caster,target = arena(rolls=[1])
    target,record = held_hero(game,target)
    cast(game,caster)
    party = SavedParty(id='fear-restart',name='Fear retention',members=[record.model_copy(deep=True)],
        combatants={target.id:durable_copy(target)},updated_at='2026-10-03T00:00:00Z')
    JsonStore(tmp_path).put_party(party)
    before = (tmp_path/'parties/fear-restart.json').read_bytes()
    code = '''
import json,sys
from pathlib import Path
from persist import JsonStore
from game_c5_fear import FearSource
p = JsonStore(Path(sys.argv[1])).get_party('fear-restart')
u = p.combatants['target']
print(json.dumps([p.members[0].equipped.weapon,p.members[0].equipped.shield,
    [i.model_dump(mode='json') for i in u.dropped_held_items],u.dropped_weapon,
    FearSource.model_validate(u.status_sources[0]).model_dump()]))
'''
    result = subprocess.run([sys.executable,'-c',code,str(tmp_path)],
        cwd=Path(__file__).resolve().parents[1],capture_output=True,text=True,timeout=30)
    assert result.returncode == 0,result.stderr
    weapon,shield,obligations,legacy,source = json.loads(result.stdout)
    assert weapon is None and not shield and legacy
    assert [(i['item_id'],i['position']) for i in obligations] == [('longsword',None),('shield',None)]
    assert source['source'] == caster.id and source['rounds'] == 10 and source['dc'] == 14
    assert (tmp_path/'parties/fear-restart.json').read_bytes() == before


def test_actual_queued_move_rechecks_new_occupancy_and_spends_only_retained_prefix():
    game,caster,target = arena()
    affect(game,caster,target)
    # Keep this direct preparation queue outside initiative so the existing
    # queue cannot also perform the still-uninstalled shared turn continuation.
    game.active_side = 'player'
    route = safest_fear_route(game,target,caster,6)
    assert route is not None and len(route.path) > 2
    game._queue_fear_walk(target,route)
    blocked = route.path[2]
    game.units['new-blocker'] = Unit(id='new-blocker',name='Obstacle',kind='huge_boulder',
        controller='scenery',position=Vec3(x=blocked[0],y=blocked[1],z=0))
    before = target.movement_remaining
    game.apply(SettleMoveAction())
    assert (target.position.x,target.position.y) == route.path[1]
    assert target.movement_remaining == before - game._walk_path_cost(target,route.path[:2])
    assert game._pending is None


def test_compelled_queue_detects_source_loss_and_releases_remaining_turn_resources():
    game,caster,target = arena()
    affect(game,caster,target)
    game.active_side,game.active_unit_id = 'enemy',target.id
    assert game._start_fear_turn(target)
    pending = game._pending
    assert game._fear_walk_live(pending,target)
    game._end_concentration(caster.id)
    assert not game._fear_walk_live(pending,target)
    game._pending,game._playback_queue = None,[]
    assert game._resume_fear_turn() == 'released'
    assert not target.action_available and target.bonus_available and target.reaction_available
