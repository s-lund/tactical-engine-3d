"""District bridge probes, including real seeded engine combat.

Synthetic aftermath/guard cases explicitly alter units and are not player
journeys. Reused rules: Combat / Dropping to 0 Hit Points, Monsters → Bandits,
rules/SRD_CC_v5.2.pdf; attribution in NOTICE.
"""
from pathlib import Path
import random

import pytest

from adventure.candidate import ExactCreature
from adventure.district_combat import build_arena, collect_aftermath, refresh_equipment, resolved
from adventure.district_state import Party, State
from adventure.loader import load_candidate
from models import (AttackAction, CharacterDraft, ConfirmDeploymentAction,
                    DecideAction, EndTurnAction, InitiativeOrderAction, MoveAction,
                    ItemStack, SettleCombatAction, SettleMoveAction, StashItem)
from srd.character import finalize_character, unit_from_character


ROOT = Path(__file__).resolve().parents[2]


def setup(run=1):
    ir = load_candidate(ROOT / f'docs/adventures/blackmarsh/imports/v2/run-{run:02}/candidate.yaml')
    records = [finalize_character(CharacterDraft(name=f'Hero {i}', species_id='human',
                background_id='soldier', class_id='fighter'), character_id=f'hero-{i}')
               for i in range(4)]
    units = [unit_from_character(r, (0, 0), 'N') for r in records]
    encounter = ir.encounters[0]
    state = State(instance_id='test', package_id=ir.id, location=encounter.location,
                  mode='combat', active_encounter=encounter.id,
                  party=Party(records={r.id: r for r in records}, units={u.id: u for u in units}),
                  quests={q.id: q.initial for q in ir.quests}, flags={f.id: f.initial for f in ir.flags},
                  encounters={e.id: 'unresolved' for e in ir.encounters},
                  actor_outcomes={a.id: 'alive' for a in ir.actors})
    return ir, state


def start(ir, state, seed=7):
    return build_arena(ir, state, random.Random(seed), lambda key: key)


def settle(game):
    for _ in range(100):
        view = game.to_state()
        if view.playback:
            game.apply(SettleMoveAction() if view.playback.kind == 'move' else SettleCombatAction())
        elif view.pending_decision:
            game.apply(DecideAction(decision_id=view.pending_decision.id, option_id='skip'))
        else:
            return
    pytest.fail('Combat playback did not settle')


@pytest.mark.parametrize('run', range(1, 6))
def test_accepted_imports_use_authored_arena_and_unspent_rng(run):
    ir, state = setup(run)
    first = next(iter(state.party.units.values()))
    first.hp -= 3
    first.feature_uses['second_wind'] = 0
    rng = random.Random(91)
    before_rng = rng.getstate()
    before_state = state.model_dump()
    game = build_arena(ir, state, rng, lambda key: 'Name: ' + key)
    encounter = ir.encounters[0]
    assert rng.getstate() == before_rng
    assert state.model_dump() == before_state
    assert game.deployment_pending
    assert (game.grid.width, game.grid.height) == (encounter.width, encounter.height)
    assert game.encounter == encounter.deployment and game.approach == encounter.approach
    assert game.units[first.id].hp == first.hp
    assert game.units[first.id].feature_uses['second_wind'] == 0
    for actor in encounter.combatants:
        unit = game.units[actor.actor]
        assert (unit.position.x, unit.position.y, unit.facing) == (actor.x, actor.y, actor.facing)
        assert (unit.kind, unit.hp, unit.armor_class, unit.attack_bonus) == ('bandit_short_sword', 11, 12, 3)
        assert unit.recoverable_gear == actor.recoverable_gear
    assert not game.surrender_trigger and not game.cover_tiles
    assert not resolved(game)


def test_seeded_real_combat_finishes_without_fixture_victory_or_reward():
    """Real deployment, Initiative, movement, attacks and settled enemy playback."""
    ir, state = setup()
    game = start(ir, state)
    game.apply(ConfirmDeploymentAction())
    for _ in range(350):
        settle(game)
        if resolved(game):
            break
        view = game.to_state()
        if view.initiative_ties:
            game.apply(InitiativeOrderAction(unit_ids=view.initiative_ties[0]))
            continue
        hero = game.units[game.active_unit_id]
        assert hero.controller == 'player'
        if view.attackable_unit_ids and hero.action_available:
            game.apply(AttackAction(unit_id=hero.id, target_id=view.attackable_unit_ids[0].unit_id))
        elif view.reachable_tiles and hero.movement_remaining > 0:
            enemies = game._living('ai')
            distance = lambda p: min(max(abs(p.x-u.position.x), abs(p.y-u.position.y)) for u in enemies)
            tile = min(view.reachable_tiles, key=distance)
            if distance(tile) < distance(hero.position):
                game.apply(MoveAction(unit_id=hero.id, target=tile))
            else:
                game.apply(EndTurnAction())
        else:
            game.apply(EndTurnAction())
    assert resolved(game) and not game.combat_wiped
    assert game.combat_log and game.round_number >= 1
    expected_hp = {uid: game.units[uid].hp for uid in state.party.units}
    collect_aftermath(ir, state, game)
    assert state.mode == 'explore'
    assert {uid: u.hp for uid, u in state.party.units.items()} == expected_hp
    assert state.party.currency_gp == 0 and not state.claimed_rewards
    assert all(r.xp == 0 for r in state.party.records.values())
    assert state.encounters[ir.encounters[0].id] == 'unresolved'
    assert state.salvage[ir.encounters[0].id] == {'leather': 2, 'shortsword': 2}


def synthetic_terminal(game, ir):
    """Forced actor changes for boundary tests, never journey acceptance."""
    game.apply(ConfirmDeploymentAction())
    settle(game)
    for actor in ir.encounters[0].combatants:
        game.units[actor.actor].hp = 0
        game.units[actor.actor].dead = True
    game._check_combat_over()


def test_synthetic_dead_only_salvage_and_spent_stash():
    ir, state = setup()
    uid = next(iter(state.party.units))
    state.party.records[uid].stash.append(StashItem(id='item.potion_healing', name='Potion', type='potion'))
    game = start(ir, state)
    game.consumable_stock.spend(uid)
    assert state.party.records[uid].stash  # independent arena projection
    synthetic_terminal(game, ir)
    unconscious = game.units[ir.encounters[0].combatants[1].actor]
    unconscious.dead = False
    unconscious.conditions.append('unconscious')
    collect_aftermath(ir, state, game)
    assert state.actor_outcomes[unconscious.id] == 'unconscious'
    assert state.salvage[ir.encounters[0].id] == {'leather': 1, 'shortsword': 1}
    assert not state.party.records[uid].stash
    with pytest.raises(ValueError, match='No active'):
        collect_aftermath(ir, state, game)


@pytest.mark.parametrize('blocker', ['deployment', 'unfinished', 'playback', 'decision', 'wrong_arena'])
def test_synthetic_aftermath_guards_leave_state_unchanged(blocker):
    ir, state = setup()
    game = start(ir, state)
    if blocker != 'deployment':
        synthetic_terminal(game, ir)
    if blocker == 'unfinished':
        game.units[ir.encounters[0].combatants[0].actor].hp = 11
    elif blocker == 'playback':
        game._playback_queue.append(object())
    elif blocker == 'decision':
        game._decision_queue.append(object())
    elif blocker == 'wrong_arena':
        game.arena_encounter_id = 'other'
    before = state.model_dump()
    with pytest.raises(ValueError):
        collect_aftermath(ir, state, game)
    assert state.model_dump() == before


def test_synthetic_wipe_records_defeat_without_salvage_reward_or_resurrection():
    ir, state = setup()
    game = start(ir, state)
    game.apply(ConfirmDeploymentAction())
    settle(game)
    for uid in state.party.units:
        game.units[uid].hp = 0
        game.units[uid].dead = True
    game._check_combat_over()
    assert resolved(game)
    collect_aftermath(ir, state, game)
    assert state.mode == 'defeated'
    assert all(u.dead and u.hp == 0 for u in state.party.units.values())
    assert not state.salvage and not state.claimed_rewards
    assert state.encounters[ir.encounters[0].id] == 'unresolved'


def test_synthetic_named_sheet_and_different_grid_and_entry_edge():
    ir, state = setup()
    # A typed synthetic consumer probe; does not alter any accepted import file.
    encounter = ir.encounters[0]
    encounter.width, encounter.height, encounter.approach = 19, 11, 'E'
    encounter.combatants[0].creature = ExactCreature(kind='srd', srd_ref='Skeleton')
    encounter.combatants[0].x, encounter.combatants[0].y = 2, 2
    encounter.combatants[0].facing = 'W'
    game = start(ir, state)
    unit = game.units[encounter.combatants[0].actor]
    assert unit.kind == 'burial_skeleton' and unit.facing == 'W'
    assert (game.grid.width, game.grid.height, game.approach) == (19, 11, 'E')
    assert all(x >= 16 for x, y in game.deployment_zone)
    encounter.combatants[0].creature = ExactCreature(kind='srd', srd_ref='Bandit')
    with pytest.raises(ValueError):
        start(ir, state)  # An adapted loadout never aliases the exact PDF name.


def test_synthetic_downed_party_waits_for_real_engine_death_resolution():
    ir, state = setup()
    game = start(ir, state)
    game.apply(ConfirmDeploymentAction())
    settle(game)
    for uid in state.party.units:
        game.units[uid].hp = 0
        game.units[uid].dead = False
    game._check_combat_over()
    assert not game.combat_over and not resolved(game)
    before = state.model_dump()
    with pytest.raises(ValueError):
        collect_aftermath(ir, state, game)
    assert state.model_dump() == before


def test_synthetic_owned_torch_projection_refresh_preserves_resources():
    ir, state = setup()
    uid = next(iter(state.party.units))
    record = state.party.records[uid]
    record.carried.append(ItemStack(id='torch', name='Torch'))
    record.equipped.weapon_sets[record.equipped.active_set].off_hand = 'torch'
    record.light_state = {'lit': 'torch', 'fuel': {'torch': 1}}
    game = start(ir, state)
    assert game.units[uid].carried_light['item'] == 'torch'
    game.units[uid].hp = 2
    game.units[uid].feature_uses['second_wind'] = 0
    # Clock services own burnout; emulate its committed record changes here.
    record.carried = [i for i in record.carried if i.id != 'torch']
    record.equipped.weapon_sets[record.equipped.active_set].off_hand = None
    record.light_state = {'fuel': {'torch': 0}}
    refresh_equipment(state, game)
    assert not game.units[uid].carried_light
    assert 'torch' not in game.units[uid].carried_weapon_ids
    assert game.units[uid].hp == 2 and game.units[uid].feature_uses['second_wind'] == 0
