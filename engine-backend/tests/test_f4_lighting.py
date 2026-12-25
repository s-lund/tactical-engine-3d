"""F4 seeded feature checks, not F5 journeys. Equipment / Vision and Light /
Ability Checks, rules/SRD_CC_v5.2.pdf. See NOTICE and docs/f4-adventure-limitations.md.
"""
import random
from copy import deepcopy

import pytest
import gear
from adventure.world import WorldSession
from models import ArmAction, AttackAction, CharacterDraft, ItemStack, WorldSnapshot
from parties import begin_adventure, capture, new_party
from srd.carried_light import PACK_LIGHTS, quantity
from srd.character import finalize_character
from srd.dice import Dice, ScriptedRng
from srd.hunter_devotion import light_cells
from test_focused_party_contract import CONTRACT
from turn_helpers import world_turn


def world():
    records = [finalize_character(CharacterDraft.model_validate(m['draft']), character_id=f'f4-{n}')
               for n, m in enumerate(CONTRACT['members'])]
    return begin_adventure(new_party('F4', records), 'hollowbeck')


def prepare(w, index=0, item='torch'):
    r = w.party_slots[index].record
    pack = next(p for p in PACK_LIGHTS if item in PACK_LIGHTS[p] and quantity(r, p))
    w.do(f'light:unpack:{r.id}:{pack}')
    w.do(f'gear:equip:{r.id}:main_hand:-:0')
    w.do(f'gear:equip:{r.id}:off_hand:{item}:0')
    return r


@pytest.mark.parametrize('pack', PACK_LIGHTS)
def test_unpack_is_owned_once_and_weight_neutral(pack):
    w = world()
    r = w.party_slots[0].record
    r.carried.append(ItemStack(id=pack, name=pack))
    before = gear.weight(r)
    count = quantity(r, pack)
    w.do(f'light:unpack:{r.id}:{pack}')
    assert gear.weight(r) == before
    assert quantity(r, pack) == count - 1
    assert quantity(r, pack + '_remainder') == 1
    if count == 1:
        with pytest.raises(ValueError, match='not carried'):
            w.do(f'light:unpack:{r.id}:{pack}')


def test_torch_held_fuel_expiry_and_no_rest_refill():
    w = world()
    r = prepare(w)
    w.do(f'light:ignite:{r.id}:torch')
    assert r.light_state['fuel']['torch'] == 599
    assert w._resource_units()[r.id].free_hands == 1
    w._elapse(599)
    assert not r.light_state.get('lit') and quantity(r, 'torch') == 9
    w._elapse(4800)
    assert quantity(r, 'torch') == 9


def test_oil_pauses_hood_and_ownership_guards_are_atomic():
    w = world()
    r = prepare(w, 3, 'hooded_lantern')
    w.do(f'light:ignite:{r.id}:hooded_lantern')
    assert quantity(r, 'oil') == 6
    w.do(f'light:hood:{r.id}:hooded_lantern')
    assert r.light_state['hooded']
    w.do(f'light:snuff:{r.id}:hooded_lantern')
    fuel = r.light_state['fuel']['hooded_lantern']
    w._elapse(100)
    assert r.light_state['fuel']['hooded_lantern'] == fuel
    w.do(f'light:ignite:{r.id}:hooded_lantern')
    assert quantity(r, 'oil') == 6
    before = r.model_dump()
    for action in [f'light:ignite:{r.id}:hooded_lantern', f'gear:equip:{r.id}:off_hand:-:0',
                   f'gear:transfer:{r.id}:hooded_lantern:f4-0']:
        with pytest.raises(ValueError):
            w.do(action)
        assert r.model_dump() == before


def test_darkness_and_authored_fire_offer_only_available_sources():
    w = world()
    r = prepare(w)
    r.carried = [i for i in r.carried if i.id != 'tinderbox']
    assert 'peat fire' in w.to_state().world.description
    w.do(f'light:ignite:{r.id}:torch')  # Source-authored fire, no fabricated fireplace.
    w.do(f'light:snuff:{r.id}:torch')
    w.location_id = 'loc.m3'
    assert 'quite dark' in w.to_state().world.description
    before = deepcopy(r.light_state)
    with pytest.raises(ValueError, match='Tinderbox'):
        w.do(f'light:ignite:{r.id}:torch')
    assert r.light_state == before


def test_checkpoint_and_next_adventure_preserve_loaded_fuel(tmp_path):
    w = world()
    r = prepare(w)
    w.do(f'light:ignite:{r.id}:torch')
    w._elapse(12)
    path = tmp_path / 'checkpoint.json'
    path.write_text(w.snapshot().model_dump_json())
    restored = WorldSession(ir=w.ir, party=[s.record.model_copy(deep=True) for s in w.party_slots],
                            snapshot=WorldSnapshot.model_validate_json(path.read_text()))
    assert restored.party_slots[0].record.light_state == r.light_state
    saved = capture(restored, w.saved_party, 'f4-checkpoint')
    next_world = begin_adventure(saved, 'drowned_mill')
    assert next_world.party_slots[0].record.light_state == r.light_state
    assert quantity(next_world.party_slots[0].record, 'dungeoneers_pack_remainder') == 1
    assert not quantity(next_world.party_slots[0].record, 'dungeoneers_pack')


def combat(w, r):
    w._start_combat(w.ir.encounter('encounter.row_skeletons'))
    w.game.rng = random.Random(1616)
    w.game.confirm_deployment()
    world_turn(w, r.id)
    w.game.arena_dark = True
    return w.game.units[r.id]


def test_light_moves_hood_limits_and_darkness_hides_distant_enemies():
    w = world()
    r = prepare(w, 3, 'hooded_lantern')
    w.do(f'light:ignite:{r.id}:hooded_lantern')
    actor = combat(w, r)
    actor.position.x, actor.position.y = 1, 1
    w.to_state()
    bright, dim = light_cells(w.game)
    assert (1, 1) in bright
    actor.position.x = 5
    w.to_state()
    assert (5, 1) in light_cells(w.game)[0]
    w.do(f'light:hood:{r.id}:hooded_lantern')
    assert not actor.bonus_available and actor.action_available
    assert not light_cells(w.game)[0]
    assert len(light_cells(w.game)[1]) <= 9
    enemy = next(u for u in w.game.units.values() if u.controller == 'ai')
    enemy.position.x, enemy.position.y = 0, 0
    for hero in w.game.units.values():
        if hero.controller == 'player':
            hero.position.x, hero.position.y = w.game.grid.width - 1, w.game.grid.height - 1
    state = w.to_state()
    assert enemy.id not in {u.id for u in state.units}
    assert all(e.unit_id != enemy.id for e in state.attackable_unit_ids)


def test_torch_offhand_attack_cancel_and_exact_base_fire_damage():
    w = world()
    r = prepare(w)
    r.origin_feat = ''  # Isolate the item from optional feat rerolls.
    w._resource_units()[r.id].origin_feat = ''
    w.do(f'light:ignite:{r.id}:torch')
    actor = combat(w, r)
    target = next(u for u in w.game.units.values() if u.controller == 'ai')
    target.position.x, target.position.y = actor.position.x, actor.position.y - 1
    target.armor_class = 1
    w.to_state()
    w.apply(ArmAction(unit_id=r.id, action_id='torch_strike'))
    assert all(x.attack_name == 'Torch' for x in w.to_state().attackable_unit_ids)
    w.apply(ArmAction(unit_id=r.id, action_id=None))
    assert actor.action_available
    hp = target.hp
    w.game.rng = ScriptedRng([15] * 20)
    w.apply(AttackAction(unit_id=r.id, target_id=target.id, attack_id='torch_strike'))
    assert target.hp == hp - 1
    assert not actor.action_available and actor.bonus_available
    assert actor.attack_name == 'Unarmed Strike'


def test_light_cannot_bypass_deployment_or_two_handed_gear():
    w = world()
    r = prepare(w)
    r.carried.append(ItemStack(id='greatsword', name='Greatsword'))
    with pytest.raises(ValueError, match='both hands'):
        w.do(f'gear:equip:{r.id}:main_hand:greatsword:0')
    w._start_combat(w.ir.encounter('encounter.row_skeletons'))
    before = r.model_dump()
    with pytest.raises(ValueError, match='formation'):
        w.do(f'light:ignite:{r.id}:torch')
    assert r.model_dump() == before


def test_sluice_raw_strength_does_not_gain_athletics_or_shoulder_disadvantage():
    w = begin_adventure(world().saved_party, 'drowned_mill')
    w.location_id = 'loc.sluice_gate'
    w.party_conditions.add('injured_shoulder')
    w.dice = Dice(ScriptedRng([17, 1]))
    w.do('solve:obstacle.sluice:sol.force')
    assert 'obstacle.sluice' in w.open_obstacles  # Strength 17 (+3), not a second d20.
    w2 = begin_adventure(world().saved_party, 'drowned_mill')
    w2.location_id = 'loc.sluice_gate'
    w2.dice = Dice(ScriptedRng([15]))
    w2.do('solve:obstacle.sluice:sol.force')
    assert 'obstacle.sluice' not in w2.open_obstacles  # No Athletics proficiency bonus.
    w2.ir.obstacle('obstacle.sluice').solutions[-1].check = None
    with pytest.raises(ValueError, match='not available'):
        w2.do('solve:obstacle.sluice:sol.force')


def test_legacy_supply_is_explicit_once_and_new_heroes_do_not_get_it():
    w = world()
    r = w.party_slots[0].record
    with pytest.raises(ValueError, match='already'):
        w.do(f'light:supply:{r.id}:torch')
    r.light_state = {}
    r.carried = [i for i in r.carried if i.id not in PACK_LIGHTS]
    before = gear.weight(r)
    w.do(f'light:supply:{r.id}:torch')
    assert gear.weight(r) == before + 4 and quantity(r, 'torch') == 2
    with pytest.raises(ValueError, match='already'):
        w.do(f'light:supply:{r.id}:torch')


def test_hallam_claim_once_and_priest_lamp_requires_owned_oil():
    w = world()
    r = prepare(w, 2, 'lamp')
    with pytest.raises(ValueError, match='Oil'):
        w.do(f'light:ignite:{r.id}:lamp')
    fighter = prepare(w)
    w.do(f'gear:transfer:{fighter.id}:oil:{r.id}')
    w.do(f'light:ignite:{r.id}:lamp')
    assert quantity(r, 'oil') == 0 and r.light_state['fuel']['lamp'] == 3599
    w.inventory['item.lantern'] = 1
    w.do(f'light:claim:{fighter.id}:hooded_lantern')
    assert quantity(fighter, 'hooded_lantern') == 1 and not w.inventory['item.lantern']
    with pytest.raises(ValueError, match='unassigned'):
        w.do(f'light:claim:{fighter.id}:hooded_lantern')


def test_destroyed_hanging_lanterns_do_not_extinguish_carried_light():
    w = world()
    r = prepare(w)
    w.do(f'light:ignite:{r.id}:torch')
    w._start_combat(w.ir.encounter('encounter.dig_floor'))
    assert not w.game.arena_dark
    for uid in w.game.lantern_ids:
        w.game.units[uid].hp = 0
    w.game._check_combat_over()
    w.to_state()
    assert w.game.arena_dark and light_cells(w.game)[0]


def test_untrained_armor_is_not_offered_or_accepted():
    """Frozen gear.options stays trained-only; W7 WorldSession allows equipping with SRD penalties."""
    w = world()
    r = w.party_slots[1].record
    r.carried.append(ItemStack(id='chain_mail', name='Chain Mail'))
    assert 'chain_mail' not in gear.options(r, 'armor')
    w.do(f'gear:equip:{r.id}:armor:chain_mail')
    assert r.equipped.armor == 'chain_mail'
    unit = w._resource_units()[r.id]
    from srd.w7_equipment import unit_untrained_armor
    assert unit_untrained_armor(unit)
