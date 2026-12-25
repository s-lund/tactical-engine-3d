"""Paid Fear and departure custody in a source-less authored arena.

Fear p130 and Opportunity Attacks p16, rules/SRD_CC_v5.2.pdf; see NOTICE.
The initial turn and geometry are diagnostic. Cast, saves, route and playback
run through the production combat consumers.
"""
from copy import deepcopy

from game_botanical_scene_elapsed import bind_native_combat_resources, native_elapsed_transaction
from game_c5_fear import _known_risks, active_fear_sources
from game_playback import PendingMove
from models import CastAction, EndTurnAction, SettleCombatAction, SettleMoveAction, Vec2, Vec3
from test_bm32_annex_opportunity_sight import flat_battle


def test_paid_fear_executes_real_flat_turn_past_an_opportunity_risk(flat_battle):
    work = deepcopy(flat_battle._work)
    game = work.game
    caster, cleric, mover, reactor = (
        game.units[key] for key in ('sorcerer', 'cleric', 'enemy', 'fighter'))
    start, risk_exit = (5, 8), (6, 8)
    caster.position = Vec3(x=7, y=12, z=0)
    cleric.position = Vec3(x=16, y=16, z=0)
    mover.position = Vec3(x=start[0], y=start[1], z=0)
    reactor.position = Vec3(x=4, y=9, z=0)
    assert reactor.range_feet == 5 and mover.footprint_w == 3
    game.units['rogue'].position = Vec3(x=17, y=16, z=0)
    game.deployment_pending = game.show_deployment_zone = False
    game.initiative_order = [caster.id, cleric.id, mover.id, 'enemy.other', reactor.id, 'rogue']
    game.initiative_counts = {key: 20 - index for index, key in enumerate(game.initiative_order)}
    game.initiative_rolls = {key: [value] for key, value in game.initiative_counts.items()}
    game.round_number, game.initiative_index = 1, 0

    with native_elapsed_transaction(flat_battle, work):
        bind_native_combat_resources(flat_battle.program, work, game)
        # The first save rolls a 2 against the caster's actual spell DC.
        work.rng.seed(2)
        game._start_individual_turn(caster)
        game.selected_unit_id = caster.id
        slots = caster.spell_slots_3
        preview = game.apply(CastAction(unit_id=caster.id, ability_id='fear', target=Vec2(x=7, y=7)))
        assert preview.selected_target_ids == [mover.id]
        game.apply(CastAction(unit_id=caster.id, ability_id='fear', confirm=True))
        game.apply(SettleCombatAction())
        assert caster.spell_slots_3 == slots - 1 and active_fear_sources(game, mover)
        game.apply(EndTurnAction())
        assert game.active_unit_id == cleric.id

        game.apply(EndTurnAction())
        assert game.active_unit_id == mover.id and not mover.action_available
        assert game._fear_turn.actor_id == mover.id
        move = game._pending
        assert isinstance(move, PendingMove) and not move.cancellable
        assert move.path[0] == start and move.path[1] != risk_exit

        before_risk = deepcopy(game.units), work.rng.getstate()
        assert _known_risks(game, mover, start, risk_exit) == frozenset({f'oa:{reactor.id}'})
        assert (game.units, work.rng.getstate()) == before_risk
        assert reactor.reaction_available
        game.apply(SettleMoveAction())
        assert (mover.position.x, mover.position.y) != start
