"""Real paid casts freeze pre-damage height; original playback presentation.

Shatter/Fly/Falling, rules/SRD_CC_v5.2.pdf; attribution NOTICE.
Diagnostic HP/placement/rolls do not represent earned progression.
"""
from copy import deepcopy

from models import CastAction, DecideAction, SelectAction, SettleMoveAction, FlightMoveAction, Vec2
from srd.dice import ScriptedRng
from srd.spell_access import grant_selection
from test_bm29a_flight_consumers import cast, ready, settle
from test_bm29a_spell_volume_consumers import airborne_party


def test_air_cone_impact_has_actual_recipient_height_without_floor_paint():
    game, caster, target = airborne_party(15)
    game._start_individual_turn(caster)
    game.apply(SelectAction(unit_id=caster.id))
    game.apply(FlightMoveAction(unit_id=caster.id,target={
        'x':11,'y':12,'height_feet':15}))
    game.apply(SettleMoveAction())
    before = deepcopy((game.units,game.rng.getstate()))
    game.apply(CastAction(unit_id=caster.id,ability_id='burning_hands',
                         target=Vec2(x=14,y=12)))
    assert before == (game.units,game.rng.getstate())
    state = game.apply(CastAction(unit_id=caster.id,ability_id='burning_hands',
                                 target=Vec2(x=14,y=12),confirm=True))
    assert state.playback.impact.tiles == []
    assert [(p.x,p.y,p.height_feet) for p in state.playback.impact.points] == [(12,12,15)]
    assert state.playback.impact.origin_height_feet == 15
    assert state.playback.impact.target_height_feet == 15
    assert not hasattr(game,'_measured_playback_origins')


def test_lethal_actual_cast_keeps_original_air_impact_after_source_loss_fall():
    game, caster, _ = ready()
    cast(game,caster,caster.id)
    settle(game)
    game._start_individual_turn(caster)
    game.apply(SelectAction(unit_id=caster.id))
    game.apply(FlightMoveAction(unit_id=caster.id,target={
        'x':caster.position.x,'y':caster.position.y,'height_feet':10}))
    game.apply(SettleMoveAction())
    caster.hp = 1
    # Explicit diagnostic selection of this ordinary SRD Sorcerer spell.
    # This is not a claim that the fixture earned its level/selection journey.
    caster.spell_selection.prepared.append('shatter')
    game.consumable_stock.characters[caster.id].spell_selection = caster.spell_selection.model_copy(deep=True)
    grant_selection(caster)
    game.rng = ScriptedRng([1]+[4]*100)
    state = game.apply(CastAction(unit_id=caster.id,ability_id='shatter',
                         target=Vec2(x=caster.position.x,y=caster.position.y),confirm=True))
    assert caster.hp == 0 and caster.concentrating_ability == ''
    assert caster.movement_mode == 'ground' and caster.flight_altitude_feet == 0
    assert state.foot_heights_feet[caster.id] == 0
    assert state.playback.impact.origin_height_feet == 10
    assert (caster.position.x,caster.position.y,10) in {
        (p.x,p.y,p.height_feet) for p in state.playback.impact.points}
    assert not hasattr(game,'_measured_playback_origins')


def test_air_projectile_freezes_actual_origin_and_floor_recipient():
    game, caster, _ = ready()
    cast(game,caster,caster.id)
    settle(game)
    game._start_individual_turn(caster)
    game.apply(SelectAction(unit_id=caster.id))
    game.apply(FlightMoveAction(unit_id=caster.id,target={
        'x':caster.position.x,'y':caster.position.y,'height_feet':15}))
    game.apply(SettleMoveAction())
    target = game.units['enemy']
    game.rng = ScriptedRng([15]+[3]*100)
    state = game.apply(CastAction(unit_id=caster.id,ability_id='sorcerous_burst',
                                 target_id=target.id,confirm=True))
    assert state.pending_decision.label == 'Sorcerous Burst'
    state = game.apply(DecideAction(decision_id=state.pending_decision.id,option_id='fire'))
    assert state.playback.projectile.origin_height_feet == 15
    assert state.playback.projectile.target_height_feet == 0
    assert state.playback.projectile.miss_end_height_feet == 0
    assert not hasattr(game,'_measured_playback_origins')
