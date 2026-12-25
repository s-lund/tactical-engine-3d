"""W5; Magic Missile / Wand of Magic Missiles, rules/SRD_CC_v5.2.pdf."""
import pytest

from adventure.world import WorldSession
from game import _hero
from models import CastAction, SelectAction, SettleCombatAction
from srd.abilities import get_ability, enablement, is_magic_action, granted_ability_ids_for
from srd.dice import ScriptedRng
from test_l2_features import _bare, _goblin


def wand_case(charges, left=7, destruction=20):
    game = _bare([4] * (charges + 2) + [destruction] + [10] * 30)
    mage = _hero('mage-1', 'Mage', 'mage', (7, 12), 'N')
    mage.granted_abilities = ['wand_magic_missiles']
    mage.feature_uses['wand_charges'] = left
    target = _goblin('target', 7, 8)
    target.hp = target.hp_max = 100
    game.units = {mage.id: mage, target.id: target}
    game.apply(SelectAction(unit_id=mage.id))
    aid = 'wand_magic_missiles' + (f'_{charges}' if charges > 1 else '')
    return game, mage, target, aid


@pytest.mark.parametrize('charges', [1, 2, 3])
def test_wand_charge_choices_damage_and_slot_free_spend(charges):
    game, mage, target, aid = wand_case(charges)
    slots = (mage.spell_slots_1, mage.spell_slots_2)
    assert aid in granted_ability_ids_for(mage)
    assert is_magic_action(get_ability(aid))
    armed = game.apply(CastAction(unit_id=mage.id, ability_id=aid))
    assert armed.attackable_unit_ids
    assert all(t.hit_chance == 100 and not t.disadvantage for t in armed.attackable_unit_ids)
    game.apply(CastAction(unit_id=mage.id, ability_id=aid, target_id=target.id))
    game.apply(SettleCombatAction())
    assert target.hp == 100 - (charges + 2) * 5
    assert mage.feature_uses['wand_charges'] == 7 - charges
    assert not mage.action_available
    assert (mage.spell_slots_1, mage.spell_slots_2) == slots


@pytest.mark.parametrize('charges', [2, 3])
def test_wand_insufficient_or_invalid_cast_never_spends(charges):
    game, mage, target, aid = wand_case(charges, left=charges - 1)
    assert not enablement(mage, get_ability(aid), game.units.values())[0]
    with pytest.raises(ValueError, match='charges'):
        game.apply(CastAction(unit_id=mage.id, ability_id=aid, target_id=target.id))
    assert mage.feature_uses['wand_charges'] == charges - 1
    mage.feature_uses['wand_charges'] = 7
    with pytest.raises(ValueError, match='Unknown unit'):
        game.apply(CastAction(unit_id=mage.id, ability_id=aid, target_id='missing'))
    assert mage.feature_uses['wand_charges'] == 7 and mage.action_available
    # Arming and cancelling are presentation only.
    game.apply(CastAction(unit_id=mage.id, ability_id=aid))
    game._disarm()
    assert mage.feature_uses['wand_charges'] == 7 and mage.action_available


@pytest.mark.parametrize('charges', [1, 2, 3])
@pytest.mark.parametrize('roll', [1, 2])
def test_last_charge_destruction_keeps_successful_cast(charges, roll):
    game, mage, target, aid = wand_case(charges, left=charges, destruction=roll)
    game.apply(CastAction(unit_id=mage.id, ability_id=aid, target_id=target.id))
    game.apply(SettleCombatAction())
    assert target.hp == 100 - (charges + 2) * 5
    assert mage.feature_uses['wand_charges'] == 0
    assert bool(mage.feature_uses.get('wand_destroyed')) == (roll == 1)
    assert ('wand_magic_missiles' in granted_ability_ids_for(mage)) == (roll != 1)


@pytest.mark.parametrize('ending', ['flag.kessel_dead', 'flag.kessel_departed'])
@pytest.mark.parametrize('help_flag', [None, 'flag.wren_fed', 'flag.promised_wren'])
def test_mill_epilogues_are_conditional_once_and_persist(ending, help_flag):
    world = WorldSession(rng=ScriptedRng([20] * 80))
    world.flags.update(['flag.knows_kessel', ending])
    if help_flag:
        world.flags.add(help_flag)
    world._set_flag('flag.wheel_running')
    assert world.quest_rewarded and world.currency == 80
    chosen = [v.text for v in world.ir.completion_vignettes
              if all(f in world.flags for f in v.requires_flags)
              and not any(f in world.flags for f in v.excludes_flags)]
    assert len(chosen) == 3
    snapshot = world.snapshot()
    for text in chosen:
        assert text in str(snapshot.model_dump())
    restored = WorldSession(snapshot=snapshot)
    before = restored.snapshot().model_dump()
    restored._refresh_quest()
    assert restored.snapshot().model_dump() == before
    assert world.ir.location('loc.loft').contains == []


def test_authored_wren_food_and_ledger_are_visible():
    world = WorldSession(rng=ScriptedRng([20] * 80))
    world.do('talk:actor.wren')
    assert "Don't come closer" in world.to_state().world.dialogue.text
    world.do('dialogue:opt.offer_food')
    assert 'flag.wren_fed' in world.flags
    world._grant_item('item.ledger')
    world.do('read:item.ledger')
    assert 'Home Mooring' in world.to_state().world.document_text


def test_burial_ledger_restores_source_knowledge_and_persists():
    from adventure.loader import load_hollowbeck
    world = WorldSession(ir=load_hollowbeck(), rng=ScriptedRng([20] * 80))
    world._grant_item('item.burial_ledger')
    assert 'know.merle_fenn' not in world.knowledge
    world.dialogue_actor = 'actor.vale'
    world.dialogue_node = 'node.vale_offer'
    option = next(a for a in world._dialogue_actions() if a.id == 'dialogue:opt.name_the_dead')
    assert not option.enabled
    with pytest.raises(ValueError, match='not learned'):
        world._choose_dialogue('opt.name_the_dead')
    world.dialogue_actor = world.dialogue_node = None
    world.do('read:item.burial_ledger')
    assert 'know.merle_fenn' in world.knowledge
    restored = WorldSession(ir=load_hollowbeck(), snapshot=world.snapshot())
    assert 'know.merle_fenn' in restored.knowledge
    restored.dialogue_actor = 'actor.vale'
    restored.dialogue_node = 'node.vale_offer'
    option = next(a for a in restored._dialogue_actions() if a.id == 'dialogue:opt.name_the_dead')
    assert option.enabled
