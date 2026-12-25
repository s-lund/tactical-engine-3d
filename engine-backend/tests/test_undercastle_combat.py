"""BM12 exact SRD 5.2 stat blocks and their combat behavior.

Monsters → Skeleton (p.322), Zombie (p.340), Ghoul (p.285), Cultist and Cultist
Fanatic (p.275); Spells → Command, Hold Person, Spiritual Weapon;
rules/SRD_CC_v5.2.pdf; see NOTICE. Unit-level probes place units directly
(SYNTHETIC positions/dice); real fights use the development fixture and seeds.
"""
import random

import pytest

from game import GameSession, _ai_combatant
from models import Unit, Vec3
from srd.dice import ScriptedRng, ability_modifier
from srd.monsters import BLOCKS, BY_ID, apply_block
from srd.saves import resolve_save
from srd.dice import Dice
from srd.sheets import apply_sheet
from undercastle_support import act, go, light, quartet, ready, session

KINDS = {'Skeleton': 'burial_skeleton', 'Zombie': 'zombie', 'Ghoul': 'ghoul',
         'Cultist': 'cultist', 'Cultist Fanatic': 'cultist_fanatic'}


def monster(ref, uid='m', at=(5, 5)):
    unit = apply_sheet(Unit(id=uid, name=ref, kind=KINDS[ref], controller='ai',
                            position=Vec3(x=at[0], y=at[1], z=0), facing='S'))
    return apply_block(unit, BLOCKS[ref])


def hero(uid='h', at=(5, 6), species='human'):
    from srd.character import unit_from_character
    record = next(r for r in quartet() if r.id == 'ada')
    unit = unit_from_character(record, at, 'N', unit_id=uid)
    unit.species_id = species
    return unit


def arena(*units, rng=None):
    game = GameSession(random.Random(0))
    game.reset_arena(15, 15)
    game.rng = rng or random.Random(1)
    for unit in units:
        game.units[unit.id] = unit
    return game


# ------------------------------------------------------------ stat fidelity

@pytest.mark.parametrize('ref', list(BLOCKS))
def test_block_matches_the_printed_stat_block(ref):
    block, unit = BLOCKS[ref], monster(ref)
    printed = {
        'Skeleton': (14, 13, 30, (10, 16, 15, 6, 8, 5), 'undead', ('bludgeoning',), ('poison',), 50),
        'Zombie': (8, 15, 20, (13, 6, 16, 3, 6, 5), 'undead', (), ('poison',), 50),
        'Ghoul': (12, 22, 30, (13, 15, 10, 7, 10, 6), 'undead', (), ('poison',), 200),
        'Cultist': (12, 9, 30, (11, 12, 10, 10, 11, 10), 'humanoid', (), (), 25),
        'Cultist Fanatic': (13, 44, 30, (11, 14, 12, 10, 14, 13), 'humanoid', (), (), 450),
    }[ref]
    assert (unit.armor_class, unit.hp_max, unit.speed_feet) == printed[:3]
    assert (unit.strength, unit.dexterity, unit.constitution, unit.intelligence, unit.wisdom,
            unit.charisma) == printed[3]
    assert unit.creature_type == printed[4]
    assert tuple(unit.damage_vulnerabilities) == printed[5] and tuple(unit.damage_immunities) == printed[6]
    assert block.xp == printed[7] and unit.stat_block == block.id
    # SAVE column = modifier plus proficiency only where the block shows it.
    for ability, score in zip(('STR', 'DEX', 'CON', 'INT', 'WIS', 'CHA'), printed[3]):
        extra = block.saves[ability] - ability_modifier(score)
        assert extra in {0, 2}
    assert {'Zombie': ['WIS'], 'Cultist': ['WIS'], 'Cultist Fanatic': ['WIS']}.get(ref, []) == [
        a for a in block.saves if block.saves[a] != ability_modifier(printed[3][
            ('STR', 'DEX', 'CON', 'INT', 'WIS', 'CHA').index(a)])]


def test_saves_use_the_printed_save_column():
    zombie = monster('Zombie')
    assert resolve_save(Dice(ScriptedRng([10])), score=zombie.wisdom, dc=10, ability='WIS',
                        target=zombie).total == 10  # Wis 6 (-2) but SAVE +0
    fanatic = monster('Cultist Fanatic')
    assert resolve_save(Dice(ScriptedRng([10])), score=fanatic.wisdom, dc=10, ability='WIS',
                        target=fanatic).total == 14


def test_legacy_sandbox_sheets_are_unchanged():
    legacy = _ai_combatant('s', 'Skeleton', 'skeleton', (1, 1), 'S')
    assert not legacy.stat_block and legacy.attack_name == 'Shortsword'
    assert legacy.damage_vulnerabilities == [] and legacy.hp_max == 13
    ghoul = _ai_combatant('g', 'Ghoul', 'ghoul', (1, 1), 'S')
    assert not ghoul.stat_block and ghoul.attack_name == 'Claw'


def test_skeleton_takes_its_bow_at_range_and_sword_up_close():
    skeleton, target = monster('Skeleton', at=(1, 1)), hero(at=(12, 12))
    game = arena(skeleton, target)
    assert game._block_turn_plan(skeleton, [target], target) == 1 and skeleton.attack_name == 'Shortbow'
    assert skeleton.range_feet == 80
    game._restore_block_profile(skeleton)
    skeleton.position = Vec3(x=11, y=12, z=0)
    assert game._block_turn_plan(skeleton, [target], target) == 1 and skeleton.attack_name == 'Shortsword'


# ------------------------------------------------------------ traits

def test_undead_fortitude_save_keeps_one_hit_point():
    zombie = monster('Zombie')
    game = arena(zombie, rng=ScriptedRng([20]))
    # 16 damage from 15 HP: DC 5 + 16 = 21; natural 20 + Con save 3 = 23.
    game._hurt(zombie, 16, Dice(game.rng), damage_type='slashing')
    assert zombie.hp == 1 and not zombie.dead


@pytest.mark.parametrize('kind,critical', [('radiant', False), ('slashing', True)])
def test_undead_fortitude_never_against_radiant_or_critical(kind, critical):
    zombie = monster('Zombie')
    game = arena(zombie, rng=ScriptedRng([20]))
    game._hurt(zombie, 20, Dice(game.rng), damage_type=kind, critical=critical)
    assert zombie.hp == 0 and zombie.dead


def test_failed_fortitude_save_destroys_the_zombie():
    zombie = monster('Zombie')
    game = arena(zombie, rng=ScriptedRng([1]))
    game._hurt(zombie, 20, Dice(game.rng), damage_type='slashing')
    assert zombie.dead


def test_skeleton_is_vulnerable_to_bludgeoning_and_immune_to_poison():
    skeleton = monster('Skeleton')
    game = arena(skeleton)
    game._hurt(skeleton, 5, Dice(random.Random(1)), damage_type='bludgeoning')
    assert skeleton.hp == 3
    game._hurt(skeleton, 5, Dice(random.Random(1)), damage_type='poison')
    assert skeleton.hp == 3


@pytest.mark.parametrize('attack,faces,critical,expected', [
    ('Bite', [4], False, (4, 'necrotic')), ('Bite', [4, 5], True, (9, 'necrotic')),
    ('Ritual Sickle', [], False, (1, 'necrotic')), ('Pact Blade', [3, 6], False, (9, 'necrotic'))])
def test_necrotic_riders(attack, faces, critical, expected):
    ref = {'Bite': 'Ghoul', 'Ritual Sickle': 'Cultist', 'Pact Blade': 'Cultist Fanatic'}[attack]
    unit = monster(ref)
    game = arena(unit)
    if attack == 'Bite':
        game._use_block_attack(unit, 'bite')
    assert game._block_rider(unit, Dice(ScriptedRng(faces)), critical) == expected


def test_ghoul_claw_paralyzes_until_the_end_of_the_targets_next_turn():
    ghoul, target = monster('Ghoul'), hero()
    game = arena(ghoul, target)
    game.active_side = 'enemy'  # the ghoul's turn
    game._use_block_attack(ghoul, 'claw')
    game._block_on_hit(ghoul, target, Dice(ScriptedRng([1])))
    assert {'paralyzed', 'incapacitated'} <= set(target.conditions)
    game._status_tick('ai', end=True, unit_id=ghoul.id)
    game._status_tick('ai', unit_id=ghoul.id)
    assert 'paralyzed' in target.conditions  # the ghoul's turn boundaries do not end it
    game._status_tick('player', end=True, unit_id=target.id)
    assert 'paralyzed' not in target.conditions


@pytest.mark.parametrize('species,undead', [('elf', False), ('human', True)])
def test_claw_spares_elves_and_undead(species, undead):
    ghoul, target = monster('Ghoul'), hero(species=species)
    if undead:
        target.creature_type = 'undead'  # SYNTHETIC target type
    game = arena(ghoul, target)
    game._use_block_attack(ghoul, 'claw')
    game._block_on_hit(ghoul, target, Dice(ScriptedRng([1])))
    assert 'paralyzed' not in target.conditions


def test_ghoul_claws_first_then_multiattacks_a_paralyzed_target():
    ghoul, target = monster('Ghoul'), hero()
    game = arena(ghoul, target)
    assert game._block_turn_plan(ghoul, [target], target) == 1 and ghoul.attack_name == 'Claw'
    target.conditions.append('paralyzed')
    assert game._block_turn_plan(ghoul, [target], target) == 2 and ghoul.attack_name == 'Bite'
    events = game._attack_events(ghoul, target, 2)
    assert [e.multiattack for e in events] == [False, True]


def test_fanatic_casts_through_the_existing_resolvers_and_spends_daily_uses():
    fanatic, a, b = monster('Cultist Fanatic', at=(7, 2)), hero('a', (7, 9)), hero('b', (9, 10))
    game = arena(fanatic, a, b, rng=ScriptedRng([1] * 60))
    game.active_side = 'enemy'
    game.active_unit_id = fanatic.id
    block = BLOCKS['Cultist Fanatic']
    assert game._block_spells(fanatic, block, [a, b]) is True  # Hold Person with the Action
    assert fanatic.feature_uses['block:hold_person'] == 0
    assert fanatic.concentrating_ability == 'hold_person'
    assert 'paralyzed' in a.conditions
    # Concentrating: the next turn uses Command at range instead (Spiritual
    # Weapon would end Hold Person's concentration).
    fanatic.action_available = fanatic.bonus_available = True
    assert game._block_spells(fanatic, block, [a, b]) is True
    assert fanatic.feature_uses['block:command'] == 1
    assert b.pending_command.get('command') == 'grovel' or a.pending_command.get('command') == 'grovel'
    game._end_concentration(fanatic.id)
    fanatic.action_available = fanatic.bonus_available = True
    game._block_spells(fanatic, block, [a, b])
    assert fanatic.concentrating_ability == 'spiritual_weapon'
    assert fanatic.feature_uses['block:spiritual_weapon'] == 1


# ------------------------------------------------------------ real fights

def into(s, room, attack):
    ready(s)
    go(s, 'loc.bmu.stair')
    go(s, 'loc.bmu.ossuary')
    light(s)
    if room != 'loc.bmu.ossuary':
        from undercastle_support import win
        act(s, 'action.bmu.attack_ossuary', confirmed=True)
        win(s, 'encounter.bmu.ossuary')
        go(s, room)
    act(s, attack, confirmed=True)


def fought(s, room, attack):
    """Drive a real seeded fight with backend intents; return its combat log."""
    from adventure import district_combat
    from test_district_combat_session import drive
    seen = {}
    original = district_combat.collect_aftermath

    def capture(ir, state, game, *, work=None):
        assert work is not None
        assert work.state is state and work.game is game
        seen['log'] = [e.text for e in game.combat_log]
        seen['blocks'] = {u.stat_block for u in game.units.values() if u.controller == 'ai'}
        return original(ir, state, game, work=work)

    district_combat.collect_aftermath = capture
    try:
        into(s, room, attack)
        drive(s)
    finally:
        district_combat.collect_aftermath = original
    return seen


def test_real_seeded_pens_fight_uses_the_exact_ghoul():
    s = session(seed=1)
    seen = fought(s, 'loc.bmu.pens', 'action.bmu.attack_pens')
    assert s.state.mode == 'explore' and s.state.encounters['encounter.bmu.pens'] == 'combat'
    assert seen['blocks'] == {'ghoul'}
    assert any('with Claw' in t for t in seen['log'])
    assert any('Constitution save against the Claw' in t for t in seen['log'])
    assert 'encounter.bmu.pens' not in s.state.salvage or not any(s.state.salvage['encounter.bmu.pens'].values())


def test_real_seeded_chapel_fight_uses_fanatic_spells_and_riders():
    s = session(seed=1)
    seen = fought(s, 'loc.bmu.chapel', 'action.bmu.attack_loyalists')
    assert s.state.mode == 'explore' and s.state.encounters['encounter.bmu.loyalists'] == 'combat'
    assert seen['blocks'] == {'cultist', 'cultist_fanatic'}
    log = seen['log']
    assert any('Hold Person' in t for t in log) and any('Command' in t for t in log)
    assert any('extra Necrotic damage' in t for t in log)


def test_lost_fight_is_conceded_with_accept_defeat():
    from models import (ConfirmDeploymentAction, DecideAction, EndTurnAction,
                        InitiativeOrderAction, SettleCombatAction, SettleMoveAction)
    from test_district_combat_session import combat_action
    s = session(seed=2)
    ready(s)
    go(s, 'loc.bmu.stair')
    go(s, 'loc.bmu.ossuary')
    light(s)
    before, rng = s.state, s.rng_state()
    act(s, 'action.bmu.attack_ossuary', confirmed=True)
    assert s.view().accept_defeat is None  # heroes still stand
    with pytest.raises(ValueError, match='accept_defeat_unavailable'):
        s.accept_defeat(expected_revision=s.state.revision, confirmed=True)
    # Yield player turns through real backend intents until enemies down every hero.
    for _ in range(300):
        view = s.combat_state()
        assert view is not None
        if view.deployment_pending:
            action = ConfirmDeploymentAction()
        elif view.playback:
            action = SettleMoveAction() if view.playback.kind == 'move' else SettleCombatAction()
        elif view.pending_decision:
            action = DecideAction(decision_id=view.pending_decision.id, option_id='skip')
        elif view.initiative_ties:
            action = InitiativeOrderAction(unit_ids=view.initiative_ties[0])
        else:
            action = EndTurnAction()
        combat_action(s, action)
        if s._work.game and all(u.hp <= 0 for u in s._work.game.units.values() if u.controller == 'player'):
            break
    assert s.state.mode == 'combat' and all(u.hp <= 0 for u in s._work.game.units.values()
                                            if u.controller == 'player')
    offer = s.view().accept_defeat
    assert offer.label.id == 'bmu.choice.accept_defeat'
    assert offer.confirmation.id == 'bmu.warning.accept_defeat'
    with pytest.raises(ValueError, match='confirmation_required'):
        s.accept_defeat(expected_revision=s.state.revision)
    s.accept_defeat(expected_revision=s.state.revision, confirmed=True)
    after = s.state
    assert after.model_copy(update={'revision': 0, 'messages': []}) == before.model_copy(
        update={'revision': 0, 'messages': []})
    assert s.rng_state() == rng


def test_opening_fights_never_offer_accept_defeat():
    s = session(seed=4)
    go(s, 'loc.bm.temple')
    talk_accept = s.talk('actor.bm.mara', expected_revision=s.state.revision)
    assert talk_accept is not None
    act(s, 'action.bm.accept_survey')
    go(s, 'loc.bm.harbor')
    go(s, 'loc.bm.landing')
    act(s, 'action.bm.attack_scavengers', confirmed=True)
    game = s._work.game
    for uid in s.state.party.units:  # SYNTHETIC: every hero at 0 HP but stable
        game.units[uid].hp, game.units[uid].stable = 0, True
    assert s.view().accept_defeat is None
    with pytest.raises(ValueError, match='accept_defeat_unavailable'):
        s.accept_defeat(expected_revision=s.state.revision, confirmed=True)
