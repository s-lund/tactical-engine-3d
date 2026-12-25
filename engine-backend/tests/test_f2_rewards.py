"""F2 feature evidence, not F5 journey acceptance.

Wand of Magic Missiles / Magic Missile / Rogue → Fast Hands,
rules/SRD_CC_v5.2.pdf; SRD-derived material: see NOTICE.
"""
import random

import pytest

from adventure.catalog import load_adventure
from adventure.resources import ROUNDS_PER_HOUR, advance_level, durable_copy
from adventure.level_choices import apply_level_choices
from adventure.world import WorldSession
from models import AttackAction, CastAction, CharacterDraft, DecideAction, EndTurnAction, SettleCombatAction, SpellSelection, WorldSnapshot
from parties import begin_adventure, new_party
from srd.abilities import granted_ability_ids_for, get_ability, slot_detail
from srd.character import finalize_character
from srd.dice import Dice, ScriptedRng
from srd.spell_access import apply_choices
from test_focused_party_contract import CONTRACT
from turn_helpers import world_turn


def quartet():
    records = [finalize_character(CharacterDraft.model_validate(m['draft'])) for m in CONTRACT['members']]
    w = begin_adventure(new_party('F2 quartet', records), 'hollowbeck')
    w.rng = random.Random(1616)
    w.game.rng = random.Random(1616)
    for unit, member in zip(w._resource_units().values(), CONTRACT['members']):
        for level in (2, 3):
            apply_level_choices(unit, level, member['advancement'][str(level)]['choices'])
            advance_level(unit, level)
            step = member['advancement'][str(level)]
            if 'spells' in step:
                apply_choices(unit, SpellSelection.model_validate(step['spells']), unit.spell_choice_revision)
        unit.hp = unit.hp_max
        w.party_hp[unit.id] = (unit.hp, unit.hp_max)
    return w


def start(w, bearer_id):
    w.game.rng = random.Random(1616)
    w._start_combat(w.ir.encounter('encounter.row_skeletons'))
    w.game.confirm_deployment()
    world_turn(w, bearer_id)
    bearer = w.game.units[bearer_id]
    enemy = next(u for u in w.game.units.values() if u.controller == 'ai')
    enemy.position.x, enemy.position.y = bearer.position.x, bearer.position.y - 2
    enemy.hp = enemy.hp_max = 500
    return bearer, enemy


def win(w):
    w.game.rng = random.Random(1616)
    if w.game.deployment_pending:
        w.game.confirm_deployment()
    fighter = next(u for u in w.game.units.values() if u.controller == 'player')
    world_turn(w, fighter.id)
    if not w.game.units[fighter.id].action_available:
        w.apply(EndTurnAction())
        world_turn(w, fighter.id)
        fighter = w.game.units[fighter.id]
    enemy = next(u for u in w.game.units.values() if u.controller == 'ai')
    enemy.hp = 1
    enemy.position.x, enemy.position.y = fighter.position.x, fighter.position.y - 1
    w.game.units = {i: u for i, u in w.game.units.items() if u.controller == 'player' or i == enemy.id}
    class MaximumRolls(random.Random):
        def randint(self, a, b):
            return b
    w.game.rng = MaximumRolls(1616)
    w.apply(AttackAction(unit_id=fighter.id, target_id=enemy.id))
    settle(w)
    assert w.mode == 'explore'


def settle(w):
    for _ in range(30):
        if w.game.pending_decision:
            w.apply(DecideAction(decision_id=w.game.pending_decision.id, option_id='skip'))
        elif w.game.to_state().playback:
            w.apply(SettleCombatAction())
        else:
            return
    pytest.fail('Unsettled fixture')


@pytest.mark.parametrize('kit', ['fighter', 'rogue', 'cleric', 'sorcerer'])
@pytest.mark.parametrize('charges', [1, 2, 3])
def test_quartet_bearer_casts_with_one_stock_and_no_slots(kit, charges):
    w = quartet()
    w._grant_item('item.wand')
    hero = next(u for u in w._resource_units().values() if u.class_kit == kit)
    w.do(f'wand:bearer:{hero.id}')
    bearer, enemy = start(w, hero.id)
    assert sum('wand_charges' in u.feature_uses for u in w.game.units.values()) == 1
    slots = (bearer.spell_slots_1, bearer.spell_slots_2)
    ability = 'wand_magic_missiles' + (f'_{charges}' if charges > 1 else '')
    if kit == 'rogue':
        ability = 'fast_hands_' + ability
    assert ability in granted_ability_ids_for(bearer)
    assert slot_detail(bearer, get_ability(ability)).startswith('Bonus Action' if kit == 'rogue' else 'Action')
    w.apply(CastAction(unit_id=hero.id, ability_id=ability, target_id=enemy.id))
    settle(w)
    bearer, enemy = w.game.units[bearer.id], w.game.units[enemy.id]
    assert enemy.hp < 500
    assert w.wand_charges == bearer.feature_uses['wand_charges'] == 7 - charges
    assert (bearer.spell_slots_1, bearer.spell_slots_2) == slots
    assert bearer.action_available == (kit == 'rogue')
    assert bearer.bonus_available == (kit != 'rogue')
    w._apply_item_abilities()
    assert bearer.feature_uses['wand_charges'] == 7 - charges
    with pytest.raises(ValueError, match='exploration'):
        w.do(f'wand:bearer:{next(s.id for s in w.party_slots if s.id != hero.id)}')
    for u in w.game.units.values():
        if u.controller == 'player' and u.id != hero.id:
            assert not any('wand_magic_missiles' in a for a in granted_ability_ids_for(u))
    assert not any('wand_magic_missiles' in a for a in durable_copy(bearer).granted_abilities)


def test_authored_acquisition_transfer_checkpoint_and_next_adventure(tmp_path):
    from persist import JsonStore
    from parties import save_world
    w = quartet()
    w._start_combat(w.ir.encounter('encounter.vale'))
    win(w)  # Seeded combat/aftermath proof, not an unassisted journey.
    assert w.inventory['item.wand'] == 1 and w.wand_charges == 7
    assert w.to_state().world.wand.bearer_id is None
    ids = [s.id for s in w.party_slots]
    w.do(f'wand:bearer:{ids[0]}')
    bearer, enemy = start(w, ids[0])
    w.apply(CastAction(unit_id=bearer.id, ability_id='wand_magic_missiles_3', target_id=enemy.id))
    settle(w)
    win(w)
    assert w.wand_charges == 4
    for uid in ids[1:]:
        w.do(f'wand:bearer:{uid}')
        assert w.wand_charges == 4 and w.inventory['item.wand'] == 1
    store = JsonStore(tmp_path)
    store.put_party(w.saved_party)
    save = save_world(store, w, 'f2-save', 'hollowbeck')
    disk = JsonStore(tmp_path)
    loaded = disk.get_save(save.id)
    restored = WorldSession(ir=w.ir, party=loaded.party_snapshot.members, snapshot=loaded.world)
    assert restored.wand_bearer_id == ids[-1] and restored.wand_charges == 4
    carried = begin_adventure(disk.get_party(w.saved_party.id), 'drowned_mill')
    assert carried.wand_bearer_id == ids[-1] and carried.wand_charges == 4
    carried._start_combat(carried.ir.encounter('encounter.dogs'))
    assert carried.game.units[ids[-1]].feature_uses['wand_charges'] == 4
    assert sum('wand_charges' in u.feature_uses for u in carried.game.units.values()) == 1


@pytest.mark.parametrize('roll', [1, 2])
def test_last_charge_destruction_or_dawn_recovery_persists(roll):
    w = quartet()
    w._grant_item('item.wand')
    uid = w.party_slots[1].id
    w.do(f'wand:bearer:{uid}')
    w.wand_charges = 1
    bearer, enemy = start(w, uid)
    w.game.rng = ScriptedRng([4, 4, 4, roll] + [20] * 100)
    w.apply(CastAction(unit_id=uid, ability_id='wand_magic_missiles', target_id=enemy.id))
    settle(w)
    assert w.wand_charges == 0
    assert bool(w.inventory.get('item.wand')) == (roll != 1)
    assert w.game.units[enemy.id].hp < 500  # Last charge still resolves, including decision replay.
    win(w)
    w = WorldSession(ir=w.ir, party=[s.record for s in w.party_slots],
                     snapshot=WorldSnapshot.model_validate_json(w.snapshot().model_dump_json()))
    w.elapsed_rounds = 24 * ROUNDS_PER_HOUR - 1
    w.dice = Dice(ScriptedRng([6] * 100))
    w._elapse(1)
    assert w.wand_charges == (7 if roll != 1 else 0)
    if roll == 1:
        assert w.wand_bearer_id is None and w.to_state().world.wand is None
        from parties import capture
        saved = capture(w, new_party('Destroyed wand', [s.record for s in w.party_slots]), 'destroyed')
        carried = begin_adventure(saved, 'drowned_mill')
        assert carried.wand_charges == 0 and carried.wand_bearer_id is None
        assert 'item.wand' not in carried.inventory
        w._grant_item('item.wand')
        assert w.wand_charges == 7 and w.wand_bearer_id is None


def test_repeat_reward_and_legacy_unassigned_stock_never_refill():
    w = quartet()
    w._grant_item('item.wand')
    w.wand_charges = 2
    w.do(f'wand:bearer:{w.party_slots[0].id}')
    w._grant_item('item.wand')
    assert w.inventory['item.wand'] == 1 and w.wand_charges == 2
    raw = w.snapshot().model_dump()
    raw.pop('wand_bearer_id')
    restored = WorldSession(ir=w.ir, party=[s.record for s in w.party_slots], snapshot=WorldSnapshot.model_validate(raw))
    assert restored.wand_bearer_id is None and restored.wand_charges == 2
    restored._start_combat(restored.ir.encounter('encounter.row_skeletons'))
    assert all('wand_charges' not in u.feature_uses for u in restored.game.units.values())


def test_missing_wand_and_unknown_bearer_rejected_without_mutation():
    w = quartet()
    with pytest.raises(ValueError):
        w.do(f'wand:bearer:{w.party_slots[0].id}')
    w._grant_item('item.wand')
    with pytest.raises(ValueError):
        w.do('wand:bearer:missing')
    assert w.wand_bearer_id is None and w.wand_charges == 7


@pytest.mark.parametrize('scenario', ['drowned_mill', 'hollowbeck'])
def test_curated_rewards_have_quartet_owners(scenario):
    import gear
    w = quartet()
    w.ir = load_adventure(scenario)
    for container in w.ir.containers:
        if not container.gear_pool:
            continue
        w._cache_reward(container)
        source = w.equipment_state['sources'].get('cache.' + container.id)
        assert source and source['items']
        for item in source['items']:
            # A meaningful cache reward must be equipable by at least one hero.
            from models import ItemStack
            records = [s.record.model_copy(deep=True) for s in w.party_slots]
            for record in records:
                record.carried.append(ItemStack(id=item, name=gear.name(item), qty=1))
            assert any(item in gear.options(r, slot) for r in records
                       for slot in (*gear.BODY_SLOTS, 'main_hand', 'off_hand'))
