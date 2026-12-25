"""Staged actual Game/action/API consumers, Rogue pp62–63 SRD_CC_v5.2.pdf.

The coordinator owns shared files. This module stages those exact source hooks
in isolated namespaces and exports their review diff under ignored tmp. It never
changes shared tracked files, fabricates a hit or replaces a damage consumer.
See NOTICE. Ordinary UI/persistence/earned acceptance remain separate gates.
"""
from __future__ import annotations

from copy import deepcopy
import difflib
import importlib
from pathlib import Path
import random
import sys

import pytest

from consumables import ConsumableStock
from grid import Grid
from models import (ArmAction, AttackAction, CastAction, CharacterRecord, DecideAction,
                    EndTurnAction, ItemStack, SelectAction, SettleCombatAction,
                    SettleMoveAction, Unit, Vec3)
from srd.dice import Dice, ScriptedRng


ROOT = Path(__file__).resolve().parents[2]


def once(source, old, new):
    assert source.count(old) == 1, old
    return source.replace(old, new, 1)


def shared_hooks():
    """Exact reviewed-base shared patch, also executable on hosted CI."""
    result = {}
    name = 'engine-backend/srd/attack.py'
    source = (ROOT / name).read_text(encoding='utf-8')
    source = once(source, '    intercepted: bool = False\n',
                  '    intercepted: bool = False\n    deferred_damage: tuple[int, int, int, bool] | None = None\n')
    source = once(source, '    critical_threshold: int = 20,\n) -> AttackResult:',
                  '    critical_threshold: int = 20,\n    defer_damage: bool = False,\n) -> AttackResult:')
    source = once(source, '        damage_faces: tuple[int, ...] = (),\n',
                  '        damage_faces: tuple[int, ...] = (),\n        deferred_damage=None,\n')
    source = once(source, '            extra_bonus=extra_bonus,\n',
                  '            extra_bonus=extra_bonus,\n            deferred_damage=deferred_damage,\n')
    source = once(source, '    n = damage_dice * 2 if critical else damage_dice\n',
                  "    if defer_damage:\n        return pack(outcome='hit', critical=critical, damage=0,\n                    deferred_damage=(damage_dice, damage_die, damage_modifier, great_weapon_fighting))\n    n = damage_dice * 2 if critical else damage_dice\n")
    result[name] = source

    name = 'engine-backend/bard_checks.py'
    source = (ROOT / name).read_text(encoding='utf-8')
    source = once(source, 'gwf=False, critical_threshold=20):',
                  'gwf=False, critical_threshold=20, defer_damage=False):')
    source = once(source, 'if hit else ()\n            if gwf:',
                  'if hit and not defer_damage else ()\n            if gwf:')
    source = once(source, "critical=hit and auto_crit, damage=max(0, sum(faces) + damage_modifier) if hit else 0, damage_faces=faces)",
                  "critical=hit and auto_crit, damage=max(0, sum(faces) + damage_modifier) if hit and not defer_damage else 0, damage_faces=faces,\n                deferred_damage=(damage_dice, damage_die, damage_modifier, gwf) if hit and defer_damage else None)")
    result[name] = source

    name = 'engine-backend/combat.py'
    source = (ROOT / name).read_text(encoding='utf-8')
    source = once(source, '    damage_modifier: int | None = None,\n) -> AttackResult:',
                  '    damage_modifier: int | None = None,\n    defer_damage: bool = False,\n) -> AttackResult:')
    source = once(source, '        great_weapon_fighting=gwf,\n',
                  '        great_weapon_fighting=gwf,\n        defer_damage=defer_damage,\n')
    source = once(source, '        damage_modifier=dmg_mod, gwf=gwf, critical_threshold=critical_threshold(attacker, kind),',
                  '        damage_modifier=dmg_mod, gwf=gwf, critical_threshold=critical_threshold(attacker, kind), defer_damage=defer_damage,')
    result[name] = source

    name = 'engine-backend/game_decisions.py'
    source = (ROOT / name).read_text(encoding='utf-8')
    source = once(source, '        data = self._decision_data\n',
                  "        data = self._decision_data\n        if data['kind'] == 'c5_cunning_strike':\n            return self._decide_c5_cunning_strike(caster, option, data, action)\n        if data['kind'] == 'c5_uncanny_dodge':\n            return self._decide_c5_uncanny_dodge(caster, option, data, action)\n")
    result[name] = source

    name = 'engine-backend/game_status.py'
    source = (ROOT / name).read_text(encoding='utf-8')
    source = once(source, '                spell = effect["spell"]\n',
                  '                spell = effect["spell"]\n                if self._tick_c5_poison_source(unit, effect, side, end=end, unit_id=unit_id):\n                    continue\n')
    result[name] = source

    name = 'engine-backend/srd/effects.py'
    source = (ROOT / name).read_text(encoding='utf-8')
    source = once(source, '        spell = effect["spell"]\n',
                  "        spell = effect[\"spell\"]\n        if spell == 'cunning_strike_poison':\n            effects.append(UnitEffectView(id=spell + ':' + effect['source'], label='Poisoned',\n                detail=f\"Cunning Strike: CON save DC {effect['dc']} at the end of each turn.\",\n                remaining_rounds=effect['rounds'], icon='cunning_strike_poison'))\n            continue\n")
    result[name] = source

    name = 'engine-backend/game.py'
    source = (ROOT / name).read_text(encoding='utf-8')
    source = once(source, 'from game_c5_casters import C5CasterMixin\n',
                  'from game_c5_casters import C5CasterMixin\nfrom game_c5_rogue import C5RogueMixin, attack_components\n')
    source = once(source, 'class GameSession(', 'class GameSession(C5RogueMixin, ')
    source = once(source, '            extra_disadvantage=mockery or dark,\n',
                  '            extra_disadvantage=mockery or dark,\n            defer_damage=self._c5_weapon_pause_needed(attacker, defender),\n')
    point = source.index('    def _finish_held_weapon(')
    line_end = source.index('\n', point)
    signature = source[point:line_end]
    names = signature.split('self, *, ', 1)[1].split('):', 1)[0].replace('horde=False', 'horde').replace('multiattack=False', 'multiattack')
    call = ', '.join(f'{name.strip()}={name.strip()}' for name in names.split(','))
    source = source[:line_end + 1] + f'        if result.deferred_damage is not None:\n            return self._start_c5_held_weapon({call})\n' + source[line_end + 1:]

    # Actual named spell attack: pause after Empowered/Cutting Words and before
    # _hurt; resume this same method with already completed rolls.
    begin = source.index('    def _finish_spell_attack(')
    end = source.index('    def _resolve_sacred_flame(', begin)
    method = source[begin:end]
    signature = method[:method.index('\n')]
    names = signature.split('self, *, ', 1)[1].split('):', 1)[0]
    call = ', '.join(f"'{name.strip()}': {name.strip()}" for name in names.split(','))
    method = once(method, 'spell_dis_reasons, target):',
                  'spell_dis_reasons, target, c5_damage_ready=False, half=False):')
    method = once(method, '        if damage_type in ELEMENTS:\n',
                  '        if damage_type in ELEMENTS and not c5_damage_ready:\n')
    roll_start = method.index('        if hit:\n')
    hurt_start = method.index('            self._hurt(target, result.damage')
    prefix = method[:roll_start]
    roll = method[roll_start:hurt_start].replace('        if hit:\n', '        if hit and not c5_damage_ready:\n', 1)
    suffix = method[hurt_start:]
    suffix = once(suffix, 'self._hurt(target, result.damage, dice, damage_type=damage_type, source=caster, spell=spell, critical=result.critical)',
                  'taken = self._hurt(target, result.damage, dice, damage_type=damage_type, source=caster, spell=spell, critical=result.critical,\n                components=attack_components([(result.damage, damage_type)], half=half))\n            if half:\n                self._push_log(\'damage\', actor=target.name, target=caster.name,\n                    text=f\'{target.name} uses Uncanny Dodge; takes {taken} damage from this attack.\', damage=taken)')
    pause = ("        if hit:\n            if not c5_damage_ready and self._offer_uncanny_dodge(target, attacker=caster, result=result,\n"
             "                components=[(result.damage, damage_type)], continuation='_finish_spell_attack',\n"
             f"                context={{{call}, 'c5_damage_ready': True}}):\n                return self.to_state()\n")
    method = prefix + roll + pause + suffix
    source = source[:begin] + method + source[end:]
    result[name] = source
    return result


@pytest.fixture(scope='module')
def staged_game():
    import bard_checks
    import combat
    import game as original_game
    import game_decisions
    import game_status
    import srd.attack as attack
    import srd.effects as effects

    if hasattr(original_game.GameSession, '_start_c5_held_weapon'):
        import game_c5_rogue
        assert 'deferred_damage' in attack.AttackResult.__dataclass_fields__
        yield original_game.GameSession, game_c5_rogue
        return

    hooks = shared_hooks()
    packet = ROOT / 'tmp/rogue-consumer-v1'
    packet.mkdir(parents=True, exist_ok=True)
    diff = ''
    for path, changed in hooks.items():
        original = (ROOT / path).read_text(encoding='utf-8')
        diff += ''.join(difflib.unified_diff(original.splitlines(True), changed.splitlines(True),
                                            fromfile='a/' + path, tofile='b/' + path))
        destination = packet / 'snapshot' / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(changed, encoding='utf-8', newline='\n')
    (packet / 'shared-hooks.patch').write_text(diff, encoding='utf-8', newline='\n')

    patch = pytest.MonkeyPatch()
    try:
        for module, path, exports in (
            (attack, 'engine-backend/srd/attack.py', ('AttackResult', 'resolve_attack')),
            (bard_checks, 'engine-backend/bard_checks.py', ('finish_attack',)),
            (combat, 'engine-backend/combat.py', ('resolve_unit_attack',)),
            (effects, 'engine-backend/srd/effects.py', ('collect_unit_effects',)),
        ):
            namespace = dict(module.__dict__)
            exec(compile(hooks[path], path, 'exec'), namespace)
            for key in exports:
                patch.setattr(module, key, namespace[key])
        # Import the consumer only after the staged retained-result type exists.
        prior = sys.modules.pop('game_c5_rogue', None)
        consumer = importlib.import_module('game_c5_rogue')
        for module, path, cls, method in (
            (game_decisions, 'engine-backend/game_decisions.py', 'DecisionMixin', '_decide'),
            (game_status, 'engine-backend/game_status.py', 'StatusAbilityMixin', '_status_tick'),
        ):
            namespace = dict(module.__dict__)
            exec(compile(hooks[path], path, 'exec'), namespace)
            patch.setattr(getattr(module, cls), method, getattr(namespace[cls], method))
        namespace = dict(original_game.__dict__)
        exec(compile(hooks['engine-backend/game.py'], 'engine-backend/game.py', 'exec'), namespace)
        yield namespace['GameSession'], consumer
    finally:
        patch.undo()
        sys.modules.pop('game_c5_rogue', None)
        if prior is not None:
            sys.modules['game_c5_rogue'] = prior


def encounter(staged_game, rolls, *, rogue_defender=False, kit=False):
    from game import _hero
    cls, _ = staged_game
    game = cls(random.Random(7))
    game._clear_arena_hooks()
    game.grid = Grid(width=8, height=8)
    rogue = _hero('rogue', 'Thief', 'elf_rogue', (3, 3), 'N')
    rogue.class_kit, rogue.class_level, rogue.subclass = 'rogue', 5, 'thief'
    rogue.hp = rogue.hp_max = 100
    rogue.armor_class = 10
    rogue.mastery_weapons = []
    rogue.origin_feat = ''
    target = Unit(id='enemy', name='Target', kind='goblin_spear', controller='ai',
        position=Vec3(x=3, y=2, z=0), facing='N', hp=200, hp_max=200,
        armor_class=10, attack_bonus=5, damage_dice=1, damage_die=6,
        damage_modifier=0, attack_name='Spear', damage_type='piercing',
        weapon_properties=[], movement_max=6, movement_remaining=6)
    game.units = {rogue.id: rogue, target.id: target}
    game.selected_unit_id = rogue.id
    game.active_side = 'enemy' if rogue_defender else 'player'
    game.initiative_order = [target.id, rogue.id] if rogue_defender else [rogue.id, target.id]
    game.initiative_counts = {rogue.id: 12, target.id: 6}
    game.initiative_rolls = {rogue.id: [12], target.id: [6]}
    game.active_unit_id = game.initiative_order[0]
    game.initiative_index = 0
    game.deployment_pending = False
    game.rng = ScriptedRng(rolls)
    record = CharacterRecord(id=rogue.id, name=rogue.name, class_id='rogue',
        species_id='elf', background_id='criminal',
        class_level=5, subclass='thief', kind='elf_rogue', tools=['poisoners_kit'],
        carried=[ItemStack(id='poisoners_kit', name="Poisoner's Kit")] if kit else [])
    game.consumable_stock = ConsumableStock({}, [record])
    return game, rogue, target, record


def choose(game, choice):
    return game.apply(DecideAction(decision_id=game.pending_decision.id, option_id=choice))


def attack(game, rogue, target):
    return game.apply(AttackAction(unit_id=rogue.id, target_id=target.id))


@pytest.mark.parametrize('level', [3, 5])
@pytest.mark.parametrize('source,cancellation', [
    ('steady_aim', None), ('steady_aim', 'poisoned'), ('guiding_bolt', None),
    ('steady_aim', 'untrained_armor'), ('guiding_bolt', 'heat_metal_disadv'),
])
def test_front_weapon_preview_and_hit_use_effective_advantage(staged_game, level, source, cancellation):
    """Sneak Attack, Steady Aim, Cunning Strike and Advantage/Disadvantage, SRD_CC_v5.2.pdf."""
    from combat import attack_action_id
    from srd.w7_equipment import KEY_UNTRAINED_ARMOR

    cancelled = cancellation is not None
    rolls = [15] if cancelled else [15, 2]
    game, rogue, target, _ = encounter(staged_game, rolls + [3, 4, 5, 1])
    rogue.class_level = level
    target.facing = 'S'
    if cancellation == 'untrained_armor':
        rogue.feature_uses[KEY_UNTRAINED_ARMOR] = 1
    elif cancellation is not None:
        rogue.conditions.append(cancellation)
    if source == 'steady_aim':
        game.apply(CastAction(unit_id=rogue.id, ability_id=source))
        assert rogue.steady_aim
    else:
        target.guiding_bolt_advantage_sides = 1

    view = game.apply(ArmAction(unit_id=rogue.id, action_id=attack_action_id(rogue.attack_name)))
    preview = next(row for row in view.attackable_unit_ids if row.unit_id == target.id)
    assert preview.sneak_applied == (not cancelled)
    assert [effect.id for effect in preview.implicit_effects] == ([] if cancelled else ['sneak_attack'])
    assert not preview.disadvantage
    attack(game, rogue, target)

    if level == 5 and not cancelled:
        assert game.pending_decision.label == 'Cunning Strike'
        assert target.hp == 200 and game.rng._rolls == [3, 4, 5, 1]
        choose(game, 'cunning_strike_trip')
        assert 'prone' in target.conditions
    else:
        assert game.pending_decision is None
    attack_row = next(row for row in game.combat_log if row.kind == 'attack')
    sneak = next(row for row in game.combat_log if row.kind == 'sneak')
    assert attack_row.hit and attack_row.advantage == (not cancelled)
    assert attack_row.d20_other == (None if cancelled else 2)
    assert sneak.sneak_reason == ('not flanking/behind' if cancelled else 'advantage')
    assert sneak.sneak_faces == ([] if cancelled else [4, 5])
    assert not rogue.steady_aim and target.guiding_bolt_advantage_sides == 0


@pytest.mark.parametrize('choice,faces', [('skip', [4, 4, 4]),
                                       ('cunning_strike_trip', [4, 4]),
                                       ('cunning_strike_withdraw', [4, 4])])
def test_real_hit_pauses_before_every_damage_die_and_commits_once(staged_game, choice, faces):
    game, rogue, target, record = encounter(staged_game, [15, 2, 4, 4, 4, 1] + [1] * 20)
    attack(game, rogue, target)
    pending = game.pending_decision.id
    assert game.pending_decision.label == 'Cunning Strike'
    assert len([o for o in game.pending_decision.options if o.id == 'skip']) == 1
    assert game.rng._rolls[:5] == [2, 4, 4, 4, 1]
    assert target.hp == 200 and rogue.action_available and not game._sneak_used_this_turn
    assert game.to_state().pending_decision.id == pending
    with pytest.raises(ValueError):
        game.apply(EndTurnAction())
    choose(game, choice)
    sneak = next(row for row in game.combat_log if row.kind == 'sneak')
    assert sneak.sneak_faces == faces
    assert target.hp == 200 - (2 + rogue.damage_modifier + sum(faces))
    assert not rogue.action_available and rogue.id in game._sneak_used_this_turn
    if choice == 'cunning_strike_trip':
        assert 'prone' in target.conditions
    if choice == 'cunning_strike_withdraw':
        assert game._decision_data['award'].feature == choice
    before = target.hp, deepcopy(record.carried), list(game.rng._rolls)
    with pytest.raises(ValueError):
        game.apply(DecideAction(decision_id=pending, option_id=choice))
    assert before == (target.hp, record.carried, game.rng._rolls)


def test_critical_cost_removes_original_die_before_doubling(staged_game):
    game, rogue, target, _ = encounter(staged_game, [20, 2, 3, 4, 4, 4, 4, 1] + [1] * 10)
    attack(game, rogue, target)
    assert game.rng._rolls[0] == 2
    choose(game, 'cunning_strike_trip')
    row = next(row for row in game.combat_log if row.kind == 'sneak')
    assert row.sneak_faces == [4, 4, 4, 4]
    assert game._pending.critical
    assert target.hp == 200 - (2 + 3 + rogue.damage_modifier + 16)


def test_personal_carried_kit_is_actual_authority_and_revalidated(staged_game):
    game, rogue, target, record = encounter(staged_game, [15, 2, 4, 4, 1] + [1] * 15)
    game.consumable_stock.shared['poisoners_kit'] = 5
    game.consumable_stock.characters['other'] = record.model_copy(update={
        'id': 'other', 'carried': [ItemStack(id='poisoners_kit', name='Kit')]})
    attack(game, rogue, target)
    assert 'cunning_strike_poison' not in {o.id for o in game.pending_decision.options}
    game, rogue, target, record = encounter(staged_game, [15, 2, 4, 4, 1] + [1] * 15, kit=True)
    attack(game, rogue, target)
    assert 'cunning_strike_poison' in {o.id for o in game.pending_decision.options}
    record.carried.clear()
    before = target.hp, list(game.rng._rolls), rogue.action_available
    with pytest.raises(ValueError, match='no longer available'):
        choose(game, 'cunning_strike_poison')
    assert before == (target.hp, game.rng._rolls, rogue.action_available)
    assert game.pending_decision is not None


def test_poison_dexterity_dc_source_lifetime_repeat_save_and_immunity(staged_game):
    game, rogue, target, record = encounter(staged_game, [15, 2, 4, 4, 1, 20] + [1] * 20, kit=True)
    rogue.dexterity, rogue.proficiency_bonus = 18, 3
    attack(game, rogue, target)
    choose(game, 'cunning_strike_poison')
    effect = next(e for e in target.status_sources if e['spell'] == 'cunning_strike_poison')
    assert effect['dc'] == 15 and effect['rounds'] == 10 and effect['source'] == rogue.id
    assert record.carried[0].qty == 1 and 'poisoned' in target.conditions
    target.status_sources.append(dict(effect, source='another', dc=100))
    game._status_tick('ai', end=True, unit_id=target.id)
    assert {e['source'] for e in target.status_sources if e['spell'] == 'cunning_strike_poison'} == {'another'}
    assert 'poisoned' in target.conditions
    target.status_sources = [dict(effect)]
    for _ in range(9):
        game._status_tick('player', unit_id=rogue.id)
    assert target.status_sources[0]['rounds'] == 1
    game._status_tick('player', unit_id=rogue.id)
    assert not target.status_sources and 'poisoned' not in target.conditions
    game, rogue, target, _ = encounter(staged_game, [15, 2, 4, 4, 1], kit=True)
    target.condition_immunities = ['poisoned']
    attack(game, rogue, target)
    choose(game, 'cunning_strike_poison')
    assert not target.status_sources and game.rng._rolls == [1]
    assert next(r for r in game.combat_log if r.kind == 'sneak').sneak_faces == [4, 4]


@pytest.mark.parametrize('condition', ['incapacitated', 'unconscious'])
def test_stale_cunning_use_refuses_before_damage_or_resources(staged_game, condition):
    game, rogue, target, _ = encounter(staged_game, [15, 2, 4, 4, 1])
    attack(game, rogue, target)
    rogue.conditions.append(condition)
    before = target.hp, list(game.rng._rolls), rogue.action_available
    with pytest.raises(ValueError):
        choose(game, 'cunning_strike_trip')
    assert before == (target.hp, game.rng._rolls, rogue.action_available)


@pytest.mark.parametrize('choice,expected', [('use', 98), ('skip', 95)])
def test_real_uncanny_waits_after_roll_then_halves_once(staged_game, choice, expected):
    game, rogue, target, _ = encounter(staged_game, [15, 5] + [1] * 15, rogue_defender=True)
    game._queue_combat_intent(target.id, rogue.id)
    assert game.pending_decision.label == 'Uncanny Dodge'
    assert rogue.hp == 100 and game.rng._rolls[0] == 1
    pending, remaining = game.pending_decision.id, list(game.rng._rolls)
    state = choose(game, choice)
    assert rogue.hp == expected and rogue.reaction_available == (choice == 'skip')
    assert game.rng._rolls == remaining and state.playback.d20 == 15
    with pytest.raises(ValueError):
        game.apply(DecideAction(decision_id=pending, option_id=choice))
    assert rogue.hp == expected


@pytest.mark.parametrize('kind', ['reaction', 'blinded', 'hidden', 'dead'])
def test_uncanny_use_revalidates_reaction_sight_and_life(staged_game, kind):
    game, rogue, target, _ = encounter(staged_game, [15, 5] + [1] * 15, rogue_defender=True)
    game._queue_combat_intent(target.id, rogue.id)
    if kind == 'reaction':
        rogue.reaction_available = False
    elif kind == 'blinded':
        rogue.conditions.append('blinded')
    elif kind == 'hidden':
        target.conditions.extend(['hidden', 'invisible'])
    else:
        rogue.dead = True
    before = rogue.hp, list(game.rng._rolls)
    with pytest.raises(ValueError):
        choose(game, 'use')
    assert before == (rogue.hp, game.rng._rolls)


def test_completed_dead_attacker_still_permits_dodge(staged_game):
    game, rogue, target, _ = encounter(staged_game, [15, 5] + [1] * 15, rogue_defender=True)
    game._queue_combat_intent(target.id, rogue.id)
    target.dead = True
    choose(game, 'use')
    assert rogue.hp == 98 and not rogue.reaction_available


@pytest.mark.parametrize('components,traits,expected', [
    ([(5, 'fire')], {'damage_vulnerabilities': ['fire']}, 4),
    ([(3, 'fire'), (3, 'fire')], {'damage_vulnerabilities': ['fire']}, 6),
    ([(5, 'fire'), (5, 'poison')], {'damage_vulnerabilities': ['fire'], 'damage_resistances': ['poison']}, 5),
    ([(5, 'fire')], {'damage_resistances': ['fire'], 'damage_vulnerabilities': ['fire']}, 2),
])
def test_reviewed_typed_aggregation_before_traits_real_single_hurt(staged_game, components, traits, expected):
    game, rogue, target, _ = encounter(staged_game, [1] * 20, rogue_defender=True)
    _, consumer = staged_game
    for key, value in traits.items():
        setattr(rogue, key, value)
    taken = game._hurt(rogue, 0, Dice(game.rng), source=target,
                       components=consumer.attack_components(components, half=True))
    assert taken == expected and rogue.hp == 100 - expected


def test_temp_hp_concentration_and_real_damage_at_zero_once(staged_game):
    game, rogue, target, _ = encounter(staged_game, [15, 5, 1] + [1] * 12, rogue_defender=True)
    rogue.temp_hp = 1
    rogue.concentrating_ability = 'bless'
    rogue.concentration_target_ids = [rogue.id]
    game._queue_combat_intent(target.id, rogue.id)
    choose(game, 'use')
    assert rogue.hp == 99 and rogue.temp_hp == 0
    assert not rogue.concentrating_ability and game.rng._rolls == [1] * 12
    game, rogue, target, _ = encounter(staged_game, [15, 5] + [1] * 12, rogue_defender=True)
    rogue.hp = 1
    game._queue_combat_intent(target.id, rogue.id)
    choose(game, 'use')
    assert rogue.hp == 0 and not rogue.dead and rogue.death_failures == 0


def test_shield_converted_miss_never_rolls_damage_or_spends_sneak(staged_game):
    game, rogue, target, _ = encounter(staged_game, [10, 2, 4, 4, 4] + [1] * 12)
    target.controller = 'player'
    rogue.controller = 'ai'
    target.class_kit = 'wizard'
    target.granted_abilities = ['shield']
    target.spell_slots_1 = 1
    target.armor_class = 13
    game.active_side = 'enemy'
    game._queue_combat_intent(rogue.id, target.id)
    assert game.pending_decision.label == 'Shield'
    assert game.rng._rolls[0] == 2
    choose(game, 'use_1')
    assert target.hp == 200 and game.rng._rolls[0] == 2
    assert not game._sneak_used_this_turn and not target.reaction_available
    assert not any(row.kind == 'sneak' for row in game.combat_log)


def test_real_named_spell_attack_dodge_and_save_damage_exclusion(staged_game):
    from srd.abilities import get_ability
    game, rogue, target, _ = encounter(staged_game, [15, 5] + [1] * 20, rogue_defender=True)
    target.class_kit = 'wizard'
    target.intelligence = 16
    target.spellcasting_ability = 'intelligence'
    target.position.y = 0
    game._resolve_ability(target, get_ability('fire_bolt'), [rogue])
    assert game.pending_decision.label == 'Uncanny Dodge' and rogue.hp == 100
    choose(game, 'use')
    assert rogue.hp == 98 and not rogue.reaction_available
    game, rogue, target, _ = encounter(staged_game, [1, 5] + [1] * 20, rogue_defender=True)
    target.class_kit = 'cleric'
    target.wisdom = 16
    target.spellcasting_ability = 'wisdom'
    game._resolve_ability(target, get_ability('sacred_flame'), [rogue])
    assert game.pending_decision is None and rogue.reaction_available and rogue.hp < 100


def test_withdraw_uses_real_award_no_ordinary_resources_or_opportunity(staged_game):
    game, rogue, target, _ = encounter(staged_game, [15, 2, 4, 4] + [1] * 20)
    ordinary, bonus, reaction = rogue.movement_remaining, rogue.bonus_available, target.reaction_available
    attack(game, rogue, target)
    choose(game, 'cunning_strike_withdraw')
    game.apply(SettleCombatAction())
    option = next(o for o in game.pending_decision.options if o.target is not None and o.target.y == 5)
    choose(game, option.id)
    assert game._pending.movement_kind == 'feature' and game._pending.award.feature == 'cunning_strike_withdraw'
    remaining = list(game.rng._rolls)
    game.apply(SettleMoveAction())
    assert rogue.position.y == 5 and rogue.movement_remaining == ordinary and rogue.bonus_available == bonus
    assert target.reaction_available == reaction and game.rng._rolls == remaining


@pytest.mark.parametrize('change', ['position', 'speed', 'occupancy', 'incapacitated'])
def test_withdraw_revalidates_actual_award_before_use(staged_game, change):
    game, rogue, target, _ = encounter(staged_game, [15, 2, 4, 4] + [1] * 20)
    attack(game, rogue, target)
    choose(game, 'cunning_strike_withdraw')
    game.apply(SettleCombatAction())
    option = next(o for o in game.pending_decision.options if o.target is not None and o.target.y == 5)
    if change == 'position':
        rogue.position.x += 1
    elif change == 'speed':
        rogue.conditions.append('restrained')
    elif change == 'occupancy':
        blocker = target.model_copy(deep=True, update={'id': 'blocker', 'position': Vec3(x=option.target.x, y=option.target.y, z=0)})
        game.units[blocker.id] = blocker
    else:
        rogue.conditions.append('incapacitated')
    before = rogue.position.model_copy(), rogue.movement_remaining, rogue.bonus_available
    with pytest.raises(ValueError):
        choose(game, option.id)
    assert before == (rogue.position, rogue.movement_remaining, rogue.bonus_available)


def test_pending_rolled_choice_deepcopy_and_http_refresh_resume(staged_game, monkeypatch, tmp_path):
    from fastapi.testclient import TestClient
    import main
    from persist import JsonStore, set_store
    game, rogue, target, _ = encounter(staged_game, [15, 2, 4, 4, 4] + [1] * 12)
    monkeypatch.setattr(main, 'session', game)
    monkeypatch.setattr(main, 'world_session', None)
    monkeypatch.setattr(main, 'campaign_session', None)
    set_store(JsonStore(tmp_path))
    try:
        with TestClient(main.app) as client:
            response = client.post('/game/action', json={'action': {'type': 'attack', 'unit_id': rogue.id, 'target_id': target.id}})
            assert response.status_code == 200, response.text
            pending = response.json()['pending_decision']['id']
            assert client.get('/game/state').json()['pending_decision']['id'] == pending
            copied = deepcopy(game)
            choose(copied, 'skip')
            assert copied.units[target.id].hp == 200 - (2 + rogue.damage_modifier + 12)
            assert target.hp == 200
            response = client.post('/game/action', json={'action': {'type': 'decide', 'decision_id': pending, 'option_id': 'skip'}})
            assert response.status_code == 200, response.text
            before = target.hp, list(game.rng._rolls)
            response = client.post('/game/action', json={'action': {'type': 'decide', 'decision_id': pending, 'option_id': 'skip'}})
            assert response.status_code == 400
            assert before == (target.hp, game.rng._rolls)
    finally:
        set_store(None)


def test_actual_spider_typed_rider_rolls_before_dodge_and_uses_defenses_once(staged_game):
    from srd.monsters_v6 import GIANT_SPIDER, apply_v6_block
    game, rogue, spider, _ = encounter(staged_game, [15, 4, 2, 3, 6], rogue_defender=True)
    apply_v6_block(spider, GIANT_SPIDER)
    spider.kind = 'giant_spider_natural'
    rogue.damage_vulnerabilities = ['piercing']
    rogue.damage_resistances = ['poison']
    game._queue_combat_intent(spider.id, rogue.id)
    assert game.pending_decision.label == 'Uncanny Dodge' and game.rng._rolls == [6]
    assert game._decision_data['attack'].components == [(7, 'piercing'), (0, 'force'), (5, 'poison')]
    choose(game, 'use')
    # Piercing 7 ->3 ->vulnerability6; Poison5 ->2 ->resistance1.
    assert rogue.hp == 93 and game.rng._rolls == [6]


def test_actual_attack_life_drain_uses_post_dodge_taken_amount_once(staged_game):
    from srd.monsters_v5 import SPECTER, apply_v5_block
    game, rogue, specter, _ = encounter(staged_game, [15, 2, 3, 6], rogue_defender=True)
    apply_v5_block(specter, SPECTER)
    specter.kind = 'specter'
    game._queue_combat_intent(specter.id, rogue.id)
    assert game.pending_decision.label == 'Uncanny Dodge'
    choose(game, 'use')
    assert rogue.hp == rogue.hp_max == 98 and rogue.hp_max_reduction == 2
    assert game.rng._rolls == [6]
    assert len([r for r in game.combat_log if 'maximum drops' in r.text]) == 1


def test_real_off_turn_sneak_cost_uses_one_reaction_and_one_turn_boundary(staged_game):
    game, rogue, target, _ = encounter(staged_game, [15, 2, 4, 4, 1, 6])
    game._sneak_used_this_turn.add(rogue.id)
    game._start_individual_turn(target)
    assert rogue.id not in game._sneak_used_this_turn
    game._try_resolve_combat(rogue.id, target.id, opportunity=True)
    assert game.pending_decision.label == 'Cunning Strike'
    choose(game, 'cunning_strike_trip')
    assert rogue.action_available and rogue.bonus_available and not rogue.reaction_available
    assert rogue.id in game._sneak_used_this_turn and game.rng._rolls == [6]
    from srd.opportunity import can_make_opportunity
    assert not can_make_opportunity(rogue)
    assert game._shield_slots(rogue) == []


def test_declined_withdraw_never_refunds_die_and_later_hit_does_not_keep_dodge(staged_game):
    game, rogue, target, _ = encounter(staged_game, [15, 2, 4, 4, 6])
    attack(game, rogue, target)
    choose(game, 'cunning_strike_withdraw')
    damage = target.hp
    game.apply(SettleCombatAction())
    choose(game, 'skip')
    assert target.hp == damage and game.pending_decision is None and rogue.id in game._sneak_used_this_turn
    assert game.rng._rolls == [6]
    from game_playback import PendingCombat
    from srd.monsters_v5 import WIGHT, apply_v5_block
    game, rogue, target, _ = encounter(staged_game, [15, 3, 2, 15, 3, 2, 6], rogue_defender=True)
    apply_v5_block(target, WIGHT)
    target.kind = 'wight'
    game._queue_combat_intent(target.id, rogue.id)
    choose(game, 'use')
    game._enqueue(PendingCombat(attacker_id=target.id, defender_id=rogue.id,
                               multiattack=True, block_attack='necrotic_sword'))
    game.apply(SettleCombatAction())
    assert game.pending_decision is None and rogue.hp == 90 and game.rng._rolls == [6]


def test_real_magic_missile_automatic_damage_never_offers_dodge(staged_game):
    from srd.abilities import get_ability
    game, rogue, target, _ = encounter(staged_game, [2, 2, 2, 6], rogue_defender=True)
    target.class_kit = 'wizard'
    target.spell_slots_1 = 1
    game._resolve_ability(target, get_ability('magic_missile'), [rogue])
    assert game.pending_decision is None and rogue.reaction_available
    assert rogue.hp < 100


def test_dead_post_attack_target_gets_no_trip_save_or_status(staged_game):
    game, rogue, target, _ = encounter(staged_game, [15, 2, 4, 4, 6])
    target.hp = 1
    attack(game, rogue, target)
    choose(game, 'cunning_strike_trip')
    assert target.dead and all(e['spell'] == 'zero_hp' for e in target.status_sources)
    assert game.rng._rolls == [6]


def test_withdraw_later_playback_revalidates_award_and_discovery_stop(staged_game):
    game, rogue, target, _ = encounter(staged_game, [15, 2, 4, 4, 6])
    attack(game, rogue, target)
    choose(game, 'cunning_strike_withdraw')
    game.apply(SettleCombatAction())
    option = next(o for o in game.pending_decision.options if o.target is not None and o.target.y == 5)
    choose(game, option.id)
    pending = game._pending
    rogue.conditions.append('restrained')
    origin = rogue.position.model_copy()
    game.apply(SettleMoveAction())
    assert rogue.position == origin and pending.award.spent == 0
    assert game.rng._rolls == [6]


def test_bard_final_damage_adjustment_precedes_retained_uncanny_choice(staged_game):
    from game import _hero
    game, rogue, target, _ = encounter(staged_game, [15, 5, 4, 6])
    bard = _hero('bard', 'Lore Bard', 'fighter', (6, 6), 'N')
    bard.class_kit, bard.class_level, bard.subclass = 'bard', 3, 'college_of_lore'
    bard.feature_uses['bardic'] = 1
    game.units[bard.id] = bard
    game.apply(EndTurnAction())
    assert game.pending_decision.label == 'Cutting Words' and 'successful attack' in game.pending_decision.detail
    choose(game, 'skip')
    assert game.pending_decision.label == 'Cutting Words' and 'damage roll 5' in game.pending_decision.detail
    choose(game, 'use')
    assert game.pending_decision.label == 'Uncanny Dodge' and 'Rolled damage: 1' in game.pending_decision.detail
    assert not game.units[bard.id].reaction_available and game.units[bard.id].feature_uses['bardic'] == 0
    choose(game, 'use')
    assert game.units[rogue.id].hp == 100 and game.rng._rolls == [6]


def test_spell_attack_keeps_original_typed_damage_through_source_change(staged_game):
    from srd.abilities import get_ability
    game, rogue, target, _ = encounter(staged_game, [15, 5, 6], rogue_defender=True)
    target.class_kit = 'sorcerer'
    target.charisma = 16
    target.spellcasting_ability = 'charisma'
    target.position.y = 0
    target.spell_modifiers['fire_bolt'] = {'damage_type': 'cold'}
    rogue.damage_vulnerabilities = ['cold']
    # Resume the actual spell-attack resolver after an already retained cast
    # modifier. A fresh cast calls metamagic.begin and deliberately clears it.
    game._resolve_spell_attack(target, get_ability('fire_bolt'), rogue,
        damage_dice=1, damage_die=10, damage_type='fire', damage_modifier=0,
        spend=False)
    assert game._decision_data['attack'].components == [(5, 'cold')]
    target.spell_modifiers['fire_bolt']['damage_type'] = 'fire'
    choose(game, 'use')
    assert rogue.hp == 96 and game.rng._rolls == [6]
