"""BM20: exact SRD 5.2 Specter and Wight, and Hit Point maximum reduction in combat.

Monsters → Specter (p.324), Wight (p.338); Playing the Game → Hit Point Maximum
of 0; Rules Glossary → Temporary Hit Points; rules/SRD_CC_v5.2.pdf; see NOTICE.
Unit-level probes place units directly (SYNTHETIC positions/dice); real fights
use the level-two development fixture and seeds with the naive BM12 driver
(not balance evidence).
"""
import random

import pytest

from game import GameSession
from models import AttackAction, EndTurnAction, Unit, Vec3
from pathfinding import dijkstra_reachable
from srd.dice import Dice, ScriptedRng, ability_modifier
from srd.drain import normal_hp_max, reduce_hp_max
from srd.monsters import BLOCKS
from srd.monsters_v5 import SPECTER, V5_BLOCKS, WIGHT, apply_v5_block, block_for
from srd.sheets import apply_sheet
from srd.status import damage_after_traits
from undercastle_l2_support import act, admitted, clear_hall, descend, go, light, quartet, session, talk, win

BASE = {'Specter': 'specter', 'Wight': 'zombie'}


def monster(ref, uid='m', at=(5, 5)):
    unit = apply_sheet(Unit(id=uid, name=ref, kind=BASE[ref], controller='ai',
                            position=Vec3(x=at[0], y=at[1], z=0), facing='S'))
    apply_v5_block(unit, V5_BLOCKS[ref])
    unit.kind = 'specter' if ref == 'Specter' else 'wight'
    return unit


def hero(uid='ada', at=(5, 6)):
    from srd.character import unit_from_character
    record = next(r for r in quartet() if r.id == 'ada')
    return unit_from_character(record, at, 'N', unit_id=uid)


def arena(*units, rng=None):
    game = GameSession(random.Random(0))
    game.reset_arena(15, 15)
    game.rng = rng or random.Random(1)
    for unit in units:
        game.units[unit.id] = unit
    return game


# ------------------------------------------------------------ stat fidelity

def test_specter_matches_its_printed_block():
    unit = monster('Specter')
    assert (unit.armor_class, unit.hp_max, unit.stat_block, unit.creature_type) == (12, 22, 'specter', 'undead')
    assert (unit.strength, unit.dexterity, unit.constitution, unit.intelligence, unit.wisdom,
            unit.charisma) == (1, 14, 11, 10, 10, 11)
    assert unit.speed_feet == 50 and unit.movement_max == 10  # Fly 50 ft. as ground movement (declared)
    assert set(unit.damage_resistances) == {'acid', 'bludgeoning', 'cold', 'fire', 'lightning', 'piercing',
                                            'slashing', 'thunder'}
    assert set(unit.damage_immunities) == {'necrotic', 'poison'}
    assert set(unit.condition_immunities) == {'charmed', 'exhaustion', 'grappled', 'paralyzed', 'petrified',
                                              'poisoned', 'prone', 'restrained', 'unconscious'}
    assert (unit.darkvision_feet, SPECTER.cr, SPECTER.xp, SPECTER.gear) == (60, '1', 200, ())
    assert (unit.attack_name, unit.attack_bonus, unit.damage_dice, unit.damage_die, unit.damage_type) == (
        'Life Drain', 4, 2, 6, 'necrotic')


def test_wight_matches_its_printed_block():
    unit = monster('Wight')
    assert (unit.armor_class, unit.hp_max, unit.speed_feet, unit.stat_block, unit.kind) == (14, 82, 30, 'wight', 'wight')
    assert (unit.strength, unit.dexterity, unit.constitution, unit.intelligence, unit.wisdom,
            unit.charisma) == (15, 14, 16, 10, 13, 15)
    assert unit.damage_resistances == ['necrotic'] and unit.damage_immunities == ['poison']
    assert set(unit.condition_immunities) == {'exhaustion', 'poisoned'}
    assert (WIGHT.cr, WIGHT.xp, WIGHT.gear, WIGHT.initiative) == ('3', 700, ('studded_leather',), 4)
    assert dict(WIGHT.skills) == {'perception': 3, 'stealth': 4} and WIGHT.passive_perception == 13
    sword, bow = WIGHT.attacks
    assert (sword.bonus, sword.dice, sword.die, sword.modifier, sword.damage_type, sword.rider.die) == (
        4, 1, 8, 2, 'slashing', 8)
    assert (bow.range_feet, bow.long_range_feet, bow.damage_type, bow.rider.damage_type) == (
        150, 600, 'piercing', 'necrotic')
    drain = WIGHT.save_drain
    assert (drain.ability, drain.dc, drain.dice, drain.die, drain.modifier, drain.reach_feet) == ('CON', 13, 1, 8, 2, 5)


def test_printed_saves_and_initiative():
    for block in V5_BLOCKS.values():
        for ability, score in zip(('STR', 'DEX', 'CON', 'INT', 'WIS', 'CHA'), block.scores):
            assert block.saves[ability] == ability_modifier(score)  # no proficient saves printed
    # The Wight's Initiative +4 differs from its Dex modifier; BM12 blocks print theirs.
    assert all(b.initiative == ability_modifier(b.scores[1]) for b in BLOCKS.values())
    wight = monster('Wight')
    game = arena(wight, hero(at=(9, 9)), rng=ScriptedRng([10, 10]))
    game._roll_initiative()
    assert game.initiative_counts[wight.id] == 14


def test_specter_resistances_and_immunities():
    specter = monster('Specter')
    assert [damage_after_traits(specter, 10, kind) for kind in ('slashing', 'piercing', 'bludgeoning', 'fire',
                                                                'cold', 'radiant', 'force', 'psychic')] == [
        5, 5, 5, 5, 5, 10, 10, 10]
    assert damage_after_traits(specter, 10, 'necrotic') == damage_after_traits(specter, 10, 'poison') == 0


def test_incorporeal_movement_crosses_creatures_as_difficult_terrain():
    specter = monster('Specter', at=(5, 5))
    ring = [hero(f'h{i}', at=at) for i, at in enumerate([(4, 4), (5, 4), (6, 4), (4, 5), (6, 5), (4, 6), (5, 6),
                                                        (6, 6)])]
    game = arena(specter, *ring)
    blocked, no_stand, difficult = game._move_layers(specter)
    cells = {(u.position.x, u.position.y) for u in ring}
    assert not cells & blocked and cells <= no_stand and cells <= difficult
    reach = dijkstra_reachable(game.grid, (5, 5), specter.movement_max, blocked, no_stand=no_stand,
                               difficult=difficult)
    assert (5, 2) in reach and reach[(5, 3)].cost == 3  # through a hero (2) then open ground (1)
    zombie = apply_sheet(Unit(id='z', name='Zombie', kind='zombie', controller='ai',
                              position=Vec3(x=5, y=5, z=0), facing='S'))
    del game.units[specter.id]
    game.units['z'] = zombie
    assert cells <= game._move_layers(zombie)[0]  # an ordinary creature stays boxed in


# ------------------------------------------------------------ Hit Point maximum reduction

def test_life_drain_lowers_the_maximum_by_the_damage_taken_including_temporary_hit_points():
    specter, target = monster('Specter'), hero()
    assert target.hp == target.hp_max == 12  # level-1 Ada
    target.temp_hp = 3
    game = arena(specter, target)
    taken = game._hurt(target, 7, Dice(random.Random(1)), damage_type='necrotic', source=specter)
    game._block_drain(specter, target, taken)
    # 3 Temporary HP absorb part of the 7; the maximum still drops by all 7 (player decision).
    assert (taken, target.temp_hp, target.hp, target.hp_max, target.hp_max_reduction) == (7, 0, 5, 5, 7)
    assert normal_hp_max(target) == 12
    assert any("Hit Point maximum drops by 7 to 5" in e.text for e in game.combat_log)


def test_drain_uses_damage_after_resistance_and_is_not_capped_by_remaining_hit_points():
    specter, target = monster('Specter'), hero()
    target.damage_resistances = ['necrotic']
    target.hp = 3
    game = arena(specter, target)
    taken = game._hurt(target, 9, Dice(random.Random(1)), damage_type='necrotic', source=specter)
    game._block_drain(specter, target, taken)
    # Resistance halves 9 to 4; 3 HP remained, but the full 4 lowers the maximum.
    assert taken == 4 and target.hp_max == 8 and target.hp_max_reduction == 4 and target.hp == 0


def test_a_maximum_of_zero_kills_the_creature():
    target = hero()
    target.hp = target.hp_max = 5
    assert reduce_hp_max(target, 9) == 5
    assert target.dead and (target.hp, target.hp_max, target.hp_max_reduction) == (0, 0, 5)
    assert reduce_hp_max(target, 3) == 0  # nothing further is recorded


# ------------------------------------------------------------ the Wight's actions (engine policy)

def test_wight_uses_sword_then_life_drain_in_reach_and_two_bow_shots_out_of_it():
    wight, near = monster('Wight', at=(5, 5)), hero(at=(5, 6))
    game = arena(wight, near)
    assert game._block_turn_plan(wight, [near], near) == ['necrotic_sword', 'life_drain']
    events = game._attack_events(wight, near, ['necrotic_sword', 'life_drain'])
    assert [(e.block_attack, e.multiattack) for e in events] == [('necrotic_sword', False), ('life_drain', True)]
    far = hero(at=(5, 14))
    wight.position = Vec3(x=5, y=0, z=0)
    game = arena(wight, far)
    assert game._block_turn_plan(wight, [far], far) == ['necrotic_bow', 'necrotic_bow']
    assert wight.attack_name == 'Necrotic Bow'


@pytest.mark.parametrize('save_face,expected', [(1, (6, 6, 6)), (20, (0, 12, 0))])
def test_wight_life_drain_is_a_constitution_save(save_face, expected):
    wight, target = monster('Wight', at=(5, 5)), hero(at=(5, 6))
    game = arena(wight, target, rng=ScriptedRng([save_face, 4]))  # d20, then 1d8 = 4 (+2)
    result = game._resolve_save_drain(wight, target, WIGHT.save_drain, multiattack=True)
    lost = 12 - target.hp
    assert (lost, target.hp_max, target.hp_max_reduction) == expected
    assert result.save_dc == 13 and result.save_ability == 'CON' and result.save_success is (save_face == 20)


def test_wight_life_drain_needs_a_creature_within_five_feet():
    wight, target = monster('Wight', at=(5, 5)), hero(at=(5, 8))
    game = arena(wight, target, rng=ScriptedRng([1, 4]))
    assert game._resolve_save_drain(wight, target, WIGHT.save_drain, multiattack=True) is None
    assert target.hp_max_reduction == 0


def test_necrotic_sword_and_bow_riders():
    wight = monster('Wight')
    game = arena(wight)
    game._use_block_attack(wight, 'necrotic_sword')
    assert game._block_rider(wight, Dice(ScriptedRng([5])), False) == (5, 'necrotic')
    game._use_block_attack(wight, 'necrotic_bow')
    assert game._block_rider(wight, Dice(ScriptedRng([5, 6])), True) == (11, 'necrotic')
    game._block_drain(wight, hero(), 9)  # the Wight's weapons do not drain
    assert block_for(wight) is WIGHT


def test_the_sandbox_specter_keeps_its_simplified_sheet():
    sandbox = apply_sheet(Unit(id='s', name='Specter', kind='specter', controller='ai',
                               position=Vec3(x=5, y=5, z=0), facing='S'))
    assert sandbox.stat_block == '' and block_for(sandbox) is None
    assert sandbox.damage_resistances == [] and sandbox.speed_feet == 50
    target = hero()
    game = arena(sandbox, target)
    game._block_drain(sandbox, target, 7)
    assert target.hp_max_reduction == 0  # Hollowbeck's Life Drain stays plain damage


# ------------------------------------------------------------ real seeded fights

def fight(s, until_down=False, *, counterattack=True):
    from test_district_combat_session import combat_action, drive
    from adventure import district_combat
    seen = {}
    original = district_combat.collect_aftermath

    class Down(Exception):
        pass

    def capture(ir, state, game, *, work=None):
        assert work is not None
        assert work.state is state and work.game is game
        seen['log'] = [e.text for e in game.combat_log]
        return original(ir, state, game, work=work)

    def apply(action):
        if not counterattack and isinstance(action, AttackAction):
            action = EndTurnAction()
        combat_action(s, action)
        game = s._work.game
        if game is not None:
            seen['log'] = [e.text for e in game.combat_log]
            seen['blocks'] = {u.stat_block for u in game.units.values() if u.controller == 'ai'}
            if until_down and all(u.hp <= 0 for u in game.units.values() if u.controller == 'player'):
                raise Down

    district_combat.collect_aftermath = capture
    try:
        drive(s, apply)
    except Down:
        seen['down'] = True
    finally:
        district_combat.collect_aftermath = original
    return seen


def into_ring(seed):
    s = session(seed)
    admitted(s)
    descend(s)
    clear_hall(s)
    light(s)
    go(s, 'loc.bmu2.ring')
    act(s, 'action.bmu2.attack_ring', confirmed=True)
    return s


def test_real_seeded_ring_fight_uses_the_exact_specter_and_its_drains_persist():
    s = into_ring(6)
    seen = fight(s)
    assert seen['blocks'] == {'specter'} and s.state.mode == 'explore'
    assert s.state.encounters['encounter.bmu2.ring'] == 'combat'
    assert any('Life Drain' in t and 'Hit Point maximum drops' in t for t in seen['log'])
    normal = {'ada': 28, 'ember': 26, 'dawn': 24, 'shade': 24}
    drained = []
    for key, unit in s.state.party.units.items():
        record = s.state.party.records[key]
        assert (record.hp_max, record.hp_max_reduction) == (unit.hp_max, unit.hp_max_reduction)
        assert normal_hp_max(unit) == normal[key]
        if unit.hp_max_reduction:
            drained.append(key)
            assert unit.hp <= unit.hp_max
    assert drained
    assert not s.state.salvage.get('encounter.bmu2.ring')


def test_real_seeded_castellan_fight_uses_the_wight_and_is_conceded_under_level_one_scope():
    s = session(5)
    admitted(s)
    descend(s)
    clear_hall(s)
    light(s)
    go(s, 'loc.bmu2.cistern')
    act(s, 'action.bmu2.attack_cistern', confirmed=True)
    win(s, 'encounter.bmu2.cistern')
    go(s, 'loc.bmu2.castellan')
    talk(s, 'actor.bmu2.thale')
    before, rng = s.state, s.rng_state()
    act(s, 'action.bmu2.attack_castellan', confirmed=True)
    seen = fight(s, until_down=True)
    assert seen.get('down') and 'wight' in seen['blocks']
    log = seen['log']
    assert any('with Necrotic Sword' in t for t in log)
    assert any('Constitution save against Life Drain' in t for t in log)
    offer = s.view().accept_defeat
    assert offer is not None and offer.label.id == 'bmu.choice.accept_defeat'
    s.accept_defeat(expected_revision=s.state.revision, confirmed=True)
    assert s.state.model_copy(update={'revision': 0, 'messages': []}) == before.model_copy(
        update={'revision': 0, 'messages': []})
    assert s.rng_state() == rng


def test_accept_defeat_restores_earlier_drains_with_the_checkpoint():
    """SYNTHETIC earlier drain (labelled), then a real seeded ring defeat."""
    s = session(2)
    admitted(s)
    descend(s)
    clear_hall(s)
    light(s)
    reduce_hp_max(s._work.state.party.units['ada'], 6)
    s._work.state.party.records['ada'].hp_max_reduction = 6
    s._work.state.party.records['ada'].hp_max -= 6
    s._work.state.party.records['ada'].hp = s._work.state.party.units['ada'].hp
    go(s, 'loc.bmu2.ring')
    before = s.state
    act(s, 'action.bmu2.attack_ring', confirmed=True)
    # Yield attacks so the surviving Specters can reach the concession window.
    seen = fight(s, until_down=True, counterattack=False)
    assert seen.get('down')
    s.accept_defeat(expected_revision=s.state.revision, confirmed=True)
    ada = s.state.party.units['ada']
    assert (ada.hp_max, ada.hp_max_reduction) == (22, 6)
    assert s.state.party.units == before.party.units
