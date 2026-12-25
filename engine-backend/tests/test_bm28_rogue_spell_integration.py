"""Production L2 attack and poison-clock integration.

Uncanny Dodge, Cunning Strike: Poison, Acid Arrow and Spiritual Weapon,
rules/SRD_CC_v5.2.pdf; see NOTICE. Diagnostic actors are not earned acceptance.
"""
from copy import deepcopy

import pytest

from game import GameSession, _hero
from models import CharacterRecord
from srd.abilities import get_ability
from test_bm27_rogue_consumers import encounter, choose


@pytest.mark.parametrize('spell,rolls,initial', [
    ('acid_arrow', [15, 2, 3, 4, 1, 2, 3, 6], 10),
    ('spiritual_weapon', [15, 7, 6], 7),
])
@pytest.mark.parametrize('choice', ['use', 'skip'])
def test_actual_l2_hit_retains_damage_and_single_reaction(spell, rolls, initial, choice):
    game, rogue, caster, _ = encounter((GameSession, None), rolls, rogue_defender=True)
    caster.class_kit = 'wizard' if spell == 'acid_arrow' else 'cleric'
    caster.class_level, caster.wisdom, caster.intelligence = 5, 10, 10
    caster.spell_slots_2 = 1
    if spell == 'acid_arrow':
        caster.position.y = 1  # Outside the adjacent ranged-disadvantage rule.
    game._resolve_ability(caster, get_ability(spell), [rogue])
    assert game.pending_decision.label == 'Uncanny Dodge'
    assert rogue.hp == 100 and caster.spell_slots_2 == 0
    attack = game._decision_data['attack']
    assert attack.components == [(initial, 'acid' if spell == 'acid_arrow' else 'force')]
    retained = deepcopy(game.rng._rolls)
    choose(game, choice)
    expected = initial // 2 if choice == 'use' else initial
    assert rogue.hp == 100 - expected
    assert rogue.reaction_available == (choice == 'skip')
    assert game.rng._rolls == retained and caster.spell_slots_2 == 0
    if spell == 'acid_arrow':
        # Later damage is an independent timed effect, not that attack roll.
        game._end_turn_conditions(rogue)
        assert rogue.hp == 100 - expected - 5
        assert game.pending_decision is None and game.rng._rolls == [6]


def test_acid_arrow_pending_hit_pins_type_and_later_source_metadata():
    game, rogue, caster, _ = encounter((GameSession, None), [15, 2, 3, 4, 1, 2, 3, 6], rogue_defender=True)
    caster.class_kit, caster.class_level, caster.spell_slots_2 = 'wizard', 5, 1
    caster.position.y = 1
    rogue.damage_resistances = ['acid']
    game._resolve_ability(caster, get_ability('acid_arrow'), [rogue])
    assert game._decision_data['attack'].components == [(10, 'acid')]
    retained = deepcopy(game._decision_data['attack'].context['retained_modifiers'])
    caster.metamagic_cast = {'option': 'transmuted', 'damage_type': 'fire'}
    caster.spell_modifiers['acid_arrow'] = {'damage_type': 'fire'}
    choose(game, 'use')
    assert rogue.hp == 98  # 10 ->5 ->Acid resistance2.
    assert rogue.timed_spell_modifiers['acid_arrow'] == retained
    game._end_turn_conditions(rogue)
    assert rogue.hp == 96 and game.rng._rolls == [6]


@pytest.mark.parametrize('missing', [True, False])
def test_actual_round_boundary_expires_poison_without_source_turns(missing):
    game, source, target, _ = encounter((GameSession, None), [1] * 30)
    target.conditions.extend(['poisoned', 'paralyzed', 'incapacitated'])
    target.status_sources = [dict(spell='cunning_strike_poison', source=source.id,
        side='player', conditions=['poisoned'], rounds=2, dc=100)]
    survivor = _hero('survivor', 'Survivor', 'fighter', (6, 6), 'N')
    game.units[survivor.id] = survivor
    game.consumable_stock.characters[survivor.id] = CharacterRecord(
        id=survivor.id, name=survivor.name, kind=survivor.kind,
        class_id='fighter', species_id='human', background_id='soldier')
    game.initiative_order = [source.id, target.id, survivor.id]
    game.initiative_counts[survivor.id] = 1
    game.initiative_rolls[survivor.id] = [1]
    if missing:
        game.units.pop(source.id)
    else:
        source.dead, source.hp = True, 0
    game.initiative_index = 2
    game.active_unit_id = survivor.id
    before = list(game.rng._rolls)
    game._advance_initiative()
    assert target.status_sources[0]['rounds'] == 1 and 'poisoned' in target.conditions
    game._advance_initiative()
    assert not target.status_sources and 'poisoned' not in target.conditions
    # One actual target-end CON retry precedes expiry; expiry rolls nothing.
    assert game.rng._rolls == before[1:]


def test_actual_quiet_elapse_expires_poison_from_absent_source_once():
    from adventure.district_state import Party, State
    from adventure.district_services import elapse
    game, rogue, _, record = encounter((GameSession, None), [1] * 30)
    rogue.status_sources = [dict(spell='cunning_strike_poison', source='departed',
        side='ai', conditions=['poisoned'], rounds=2, dc=100)]
    rogue.conditions.append('poisoned')
    # Explicit diagnostic State8; no death event or earned journey is claimed.
    state = State(instance_id='quiet-poison-diagnostic', package_id='quiet-poison-diagnostic',
        location='diagnostic-room', party=Party(units={rogue.id: rogue}, records={rogue.id: record}),
        quests={}, flags={}, encounters={}, actor_outcomes={}, native_corpse_stamps={},
        scene_positions={}, native_scene_receipts={})
    assert state.party.units[rogue.id] is rogue and state.party.records[rogue.id] is record
    before = list(game.rng._rolls)
    elapse(state, 1, game.rng)
    assert rogue.status_sources[0]['rounds'] == 1 and 'poisoned' in rogue.conditions
    elapse(state, 1, game.rng)
    assert not rogue.status_sources and 'poisoned' not in rogue.conditions
    assert state.elapsed_rounds == 2 and state.native_corpse_stamps == {}
    assert state.scene_positions == state.native_scene_receipts == {}
    assert game.rng._rolls == before[1:]  # One actual CON retry; expiry rolls nothing.
    assert state.party.units[rogue.id] is rogue and state.party.records[rogue.id] is record
