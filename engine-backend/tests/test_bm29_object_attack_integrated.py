"""Actual public owner composition; synthetic placement, never earned progress.

Shatter p161 and Breaking Objects pp177-178, rules/SRD_CC_v5.2.pdf; NOTICE.
"""
from models import ArmAction, AttackAction, CastAction, SettleCombatAction, Vec2
from game import GameSession
from test_bm29_object_attack_round import core


def test_native_weapon_target_and_hit_require_no_cabinet_binding():
    from adventure.botanical_arena import build_botanical_arena
    from combat import attack_action_id
    from test_bm29a_arena import active

    host, state = active()
    game = build_botanical_arena(host.program, state, host._work.rng,
        lambda key: host.texts[key].text)
    assert type(game) is GameSession
    assert not hasattr(game, '_authored_object_owner')
    game.deployment_pending = False
    game.rng.seed(2)
    game._roll_initiative()
    while game.initiative_ties:
        game.choose_initiative(game.initiative_ties[0])
    game.round_number = 1
    game.initiative_index = game.initiative_order.index('enemy')
    game._start_individual_turn(game.units['enemy'])
    game.bind_monster_web_state(host.program, state)
    game.rng.seed(1)
    assert game.resolve_monster_web('enemy', 'fighter').save_success is False
    web_id = next(iter(state.monster_webs))
    game.initiative_index = game.initiative_order.index('fighter')
    game._start_individual_turn(game.units['fighter'])
    game.selected_unit_id = 'fighter'
    fighter = game.units['fighter']
    held = state.party.records['fighter'].equipped.model_copy(deep=True)
    attack_id = attack_action_id(fighter.attack_name)

    aimed = game.apply(ArmAction(unit_id='fighter', action_id=attack_id))
    assert web_id in {row.unit_id for row in aimed.attackable_unit_ids}
    assert 'restrained' in fighter.conditions
    game.rng.seed(17)  # Declared diagnostic seed, actual disadvantaged strike.
    game.apply(AttackAction(unit_id='fighter', target_id=web_id, attack_id=attack_id))
    assert game._pending.disadvantage and game._pending.outcome == 'hit'
    assert state.monster_webs[web_id].hp == game.units[web_id].hp == 0
    assert game.combat_log[-1].text == 'Web is destroyed'
    assert 'restrained' not in game.units['fighter'].conditions
    game.apply(SettleCombatAction())
    assert web_id not in game.units
    assert not game.units['fighter'].action_available
    assert state.party.records['fighter'].equipped == held
    assert game.rng is host._work.rng


def test_actual_shatter_updates_cabinet_owner_and_opens_without_taking(core):
    from adventure.progression import apply_class_level
    from srd.spell_access import grant_selection

    host, state, game = core
    assert type(game) is GameSession
    caster = game.units['sorcerer']
    # Declared diagnostic spell selection; resolve the actual paid public action.
    apply_class_level(caster, 3)
    caster.spell_selection.prepared.append('shatter')
    record = state.party.records[caster.id]
    record.class_level, record.subclass = caster.class_level, caster.subclass
    record.hp, record.hp_max = caster.hp, caster.hp_max
    record.spell_selection = caster.spell_selection.model_copy(deep=True)
    grant_selection(caster)
    game._start_individual_turn(caster)
    game.selected_unit_id = caster.id
    game.rng.seed(5)
    before = caster.spell_slots_2

    game.apply(CastAction(unit_id=caster.id, ability_id='shatter',
        target=Vec2(x=5, y=10), confirm=True))

    assert caster.spell_slots_2 == before - 1
    assert state.authored_objects['object.cabinet'].hp == game.units['object.cabinet'].hp == 0
    assert state.containers['cabinet'].status == 'open'
    assert state.containers['cabinet'].opened_by == 'damage'
    assert not state.containers['cabinet'].taken
    assert game._pending.ability_id == 'shatter'
    assert game.rng is host._work.rng
