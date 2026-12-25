"""TKT-117: Feats -> Origin Feats (Alert, Magic Initiate, Savage Attacker, Skilled).

Source: Feats -> Origin Feats, rules/SRD_CC_v5.2.pdf pp. 87-88; Character Origins
-> Character Backgrounds, rules/SRD_CC_v5.2.pdf. See NOTICE.
Positive and negative cases per feat, plus durable reload checks.
"""
from __future__ import annotations

import pytest

from adventure.level_choices import apply_level_choices, choices_for
from adventure.resources import advance_level, recover, recover_short_rest
from adventure.world import WorldSession
from game_damage import apply_savage_attacker
from models import (
    CharacterDraft,
    DecideAction,
    LevelUpAction,
    MagicInitiateGrant,
    WorldSnapshot,
)
from srd.attack import AttackResult
from srd.backgrounds import BACKGROUNDS
from srd.character import finalize_character, unit_from_character
from srd.checks import check_bonus
from srd.dice import Dice, ScriptedRng
from srd.magic_initiate import free_use_key, grants_of
from test_c1_mastery import setup
from test_initiative import arena


# --------------------------------------------------------------------- helpers
def _plan(unit, level, feat, **extra):
    """Recommended answers for every group, with the feat label and extras."""
    submitted = {}
    for group in choices_for(unit, level):
        if group.requires_option and group.requires_option != feat:
            continue
        submitted[group.id] = list(group.recommended)
    submitted['ability_score_improvement'] = [feat]
    submitted.update(extra)
    return submitted


def _fighter(level=3, background='soldier'):
    record = finalize_character(CharacterDraft(
        name='Origin', species_id='human', background_id=background, class_id='fighter'))
    unit = unit_from_character(record, (5, 5), 'N')
    unit.class_level = level
    return unit


def _hit(damage=3, faces=(3,), critical=False):
    return AttackResult(d20=15, d20_other=None, d20_total=19, target_ac=14, outcome='hit',
                        critical=critical, damage=damage, damage_faces=faces,
                        advantage=False, disadvantage=False)


# ------------------------------------------------------- creation sources (all)
@pytest.mark.parametrize('background,feat', [
    ('acolyte', 'magic_initiate_cleric'), ('criminal', 'alert'),
    ('sage', 'magic_initiate_wizard'), ('soldier', 'savage_attacker'),
])
def test_background_grants_its_listed_origin_feat_and_survives_record_reload(background, feat):
    assert BACKGROUNDS[background].feat == feat
    record = finalize_character(CharacterDraft(
        name='Born', species_id='human', background_id=background, class_id='fighter'))
    assert record.origin_feat == feat
    restored = type(record).model_validate_json(record.model_dump_json())
    assert restored.origin_feat == feat and restored.magic_initiate == record.magic_initiate
    assert unit_from_character(restored, (5, 5), 'N').origin_feat == feat
    assert bool(record.magic_initiate) == feat.startswith('magic_initiate')


@pytest.mark.parametrize('bogus', ['skilled', 'alert', 'savage_attacker', 'not_a_feat'])
def test_creation_rejects_origin_feat_that_is_not_the_backgrounds_grant(bogus):
    # Character Origins -> Character Backgrounds: each background lists one Origin feat.
    with pytest.raises(ValueError, match='Origin feat'):
        finalize_character(CharacterDraft(
            name='Forger', species_id='human', background_id='acolyte', class_id='fighter',
            origin_feat=bogus))


def test_creation_accepts_matching_origin_feat_echo():
    record = finalize_character(CharacterDraft(
        name='Echo', species_id='human', background_id='criminal', class_id='fighter',
        origin_feat='alert'))
    assert record.origin_feat == 'alert'


# ------------------------------------------------------------------------ Alert
def test_alert_initiative_proficiency_from_every_source_and_not_without_feat():
    game, a, b, c = arena((18, 12, 9))
    b.advancement_feats = {'8': 'alert'}  # advancement source, not the origin feat
    game._roll_initiative()
    # a (no feat): raw d20 + Dex 0. b: +proficiency. Enemy never gains it.
    assert game.initiative_counts[a.id] == 18
    assert game.initiative_counts[b.id] == 12 + b.proficiency_bonus
    assert game.initiative_counts[c.id] == 9


def test_alert_swap_not_offered_when_the_alert_hero_is_incapacitated():
    game, a, b, _ = arena((18, 12, 9))
    a.origin_feat = 'alert'
    a.conditions = ['stunned']
    game._roll_initiative()
    assert game.pending_decision is None  # "You can't make this swap if you ... [are] Incapacitated"


def test_alert_swap_rejects_forged_enemy_or_incapacitated_target_and_keeps_state():
    game, a, b, c = arena((18, 12, 9))
    a.origin_feat = 'alert'
    pending = game._roll_initiative().pending_decision
    assert [o.id for o in pending.options] == [b.id, 'skip']  # enemy never listed
    before = game.initiative_counts.copy()
    with pytest.raises(ValueError):
        game.apply(DecideAction(decision_id=pending.id, option_id=c.id))
    assert game.initiative_counts == before and game.pending_decision is not None
    # Skip leaves totals alone and finishes the roll.
    state = game.apply(DecideAction(decision_id=pending.id, option_id='skip'))
    assert state.pending_decision is None and game.initiative_counts == before


def test_alert_level_access_duplicate_prevention_and_repeat_rejection():
    unit = _fighter(level=3, background='criminal')  # origin Alert
    assert 'Alert' not in choices_for(unit, 4)[0].options
    with pytest.raises(ValueError):
        apply_level_choices(unit, 4, _plan(unit, 4, 'Alert'))
    assert unit.level_four_feat in ('', None) or unit.level_four_feat != 'alert'
    other = _fighter(level=3, background='soldier')
    apply_level_choices(other, 4, _plan(other, 4, 'Alert'))
    assert other.level_four_feat == 'alert' and other.advancement_feats['4'] == 'alert'
    other.class_level = 5  # a later feat level cannot offer it again
    assert 'Alert' not in choices_for(other, 6)[0].options


# --------------------------------------------------------------- Savage Attacker
def _savage(rolls=(6,), die=8, dice=1):
    unit = _fighter(level=3, background='soldier')
    unit.attack_kind, unit.attack_name = 'melee', 'Longsword'
    unit.damage_die, unit.damage_dice = die, dice
    defender = _fighter(level=3, background='acolyte')
    return unit, defender, Dice(ScriptedRng(list(rolls)))


def _use(unit, defender, dice, result, used, logs=None):
    return apply_savage_attacker(unit, defender, dice, result, savage_used_this_turn=used,
                                 push_log=lambda kind, **kw: (logs if logs is not None else []).append(kw['text']))


def test_savage_attacker_uses_either_roll_once_per_turn_then_resets():
    unit, target, dice = _savage(rolls=[7, 2, 5])
    used: set[str] = set()
    first = _use(unit, target, dice, _hit(3, (3,)), used)
    assert first.damage == 7 and first.damage_faces == (7,) and used == {unit.id}
    # Second weapon hit in the same turn: no second reroll, rolls untouched.
    second = _use(unit, target, dice, _hit(3, (3,)), used)
    assert second.damage == 3
    # New turn clears the set; the lower alternate roll never replaces the higher first roll.
    used.clear()
    kept = _use(unit, target, dice, _hit(6, (6,)), used)
    assert kept.damage == 6 and kept.damage_faces == (6,) and used == {unit.id}


def test_savage_attacker_critical_doubles_the_weapon_dice_and_adds_to_result():
    unit, target, dice = _savage(rolls=[8, 8], die=8, dice=1)
    result = _use(unit, target, dice, _hit(5, (2, 3), critical=True), set())
    assert result.damage_faces == (8, 8) and result.damage == 16


def test_savage_attacker_negative_cases_without_feat_without_weapon_or_with_spell():
    unit, target, dice = _savage(rolls=[8])
    used: set[str] = set()
    unit.origin_feat = ''
    assert _use(unit, target, dice, _hit(), used).damage == 3 and not used  # no feat
    unit.origin_feat = 'savage_attacker'
    unit.attack_name = 'Unarmed Strike'
    assert _use(unit, target, dice, _hit(), used).damage == 3 and not used  # not a weapon
    unit.attack_name, unit.attack_kind = 'Fire Bolt', 'spell'
    assert _use(unit, target, dice, _hit(), used).damage == 3 and not used  # spell attack
    unit.attack_kind = 'ranged_weapon'  # ranged weapon attacks are weapon attacks
    assert _use(unit, target, dice, _hit(), used).damage == 8


def test_savage_attacker_access_from_level_up_and_duplicate_prevention():
    unit = _fighter(level=3, background='criminal')
    assert 'Savage Attacker' in choices_for(unit, 4)[0].options
    apply_level_choices(unit, 4, _plan(unit, 4, 'Savage Attacker'))
    assert unit.level_four_feat == 'savage_attacker'
    unit.class_level = 5
    assert 'Savage Attacker' not in choices_for(unit, 6)[0].options
    soldier = _fighter(level=3, background='soldier')
    assert 'Savage Attacker' not in choices_for(soldier, 4)[0].options
    with pytest.raises(ValueError):
        apply_level_choices(soldier, 4, _plan(soldier, 4, 'Savage Attacker'))


# ------------------------------------------------------------------------ Skilled
def _skilled_group(unit, level):
    return next(g for g in choices_for(unit, level) if g.id == 'skilled')


def test_skilled_requires_exactly_three_distinct_new_proficiencies():
    unit = _fighter(level=3)
    group = _skilled_group(unit, 4)
    assert group.count == 3 and group.requires_option == 'Skilled'
    assert not set(group.options) & (set(unit.skills) | set(unit.tools))
    good = ['arcana', 'flute', 'alchemists_supplies']
    for bad in (good[:2], good + ['history'], [good[0]] * 3, [unit.skills[0], 'flute', 'history'],
                ['arcana', 'flute', 'not_a_skill']):
        probe = unit.model_copy(deep=True)
        with pytest.raises(ValueError):
            apply_level_choices(probe, 4, _plan(probe, 4, 'Skilled', skilled=bad))
        assert probe.skills == unit.skills and probe.tools == unit.tools
        assert probe.level_four_feat == unit.level_four_feat
    apply_level_choices(unit, 4, _plan(unit, 4, 'Skilled', skilled=good))
    assert 'arcana' in unit.skills and {'flute', 'alchemists_supplies'} <= set(unit.tools)
    assert unit.level_four_feat == 'skilled'
    assert check_bonus(unit, 'arcana') == (unit.intelligence - 10) // 2 + unit.proficiency_bonus


def test_skilled_is_repeatable_at_a_later_feat_level_without_repeating_picks():
    unit = _fighter(level=3)
    apply_level_choices(unit, 4, _plan(unit, 4, 'Skilled', skilled=['arcana', 'flute', 'history']))
    unit.class_level = 5
    options = choices_for(unit, 6)[0].options
    assert 'Skilled' in options  # repeatable
    group = _skilled_group(unit, 6)
    assert not {'arcana', 'flute', 'history'} & set(group.options)
    apply_level_choices(unit, 6, _plan(unit, 6, 'Skilled', skilled=['nature', 'viol', 'religion']))
    assert unit.advancement_feats['4'] == 'skilled' and unit.advancement_feats['6'] == 'skilled'
    assert {'arcana', 'history', 'nature', 'religion'} <= set(unit.skills)
    assert {'flute', 'viol'} <= set(unit.tools)


def test_skilled_world_level_up_persists_through_snapshot_reload():
    record, world, unit = setup()
    advance_level(unit, 4)
    world.party_hp[unit.id] = (unit.hp, unit.hp_max)
    view = world.to_state().advancement[0]
    picks = ['arcana', 'alchemists_supplies', 'flute']
    world.apply(LevelUpAction(unit_id=unit.id, target_level=4, revision=view.revision,
                              choices={'ability_score_improvement': ['Skilled'], 'skilled': picks}))
    restored = WorldSession(party=[world.party_slots[0].record],
                            snapshot=WorldSnapshot.model_validate_json(world.snapshot().model_dump_json()))
    ru = restored._resource_units()[unit.id]
    assert ru.level_four_feat == 'skilled' and ru.advancement_feats['4'] == 'skilled'
    assert 'arcana' in ru.skills and {'alchemists_supplies', 'flute'} <= set(ru.tools)


# ----------------------------------------------------------------- Magic Initiate
def _grant(spell_list='wizard', ability='intelligence', cantrips=('fire_bolt', 'ray_of_frost'),
           spell='magic_missile'):
    return MagicInitiateGrant(spell_list=spell_list, ability=ability, cantrips=list(cantrips),
                              level_1_spell=spell)


def _sage_world():
    record = finalize_character(CharacterDraft(
        name='Sage', species_id='human', background_id='sage', class_id='fighter',
        magic_initiate=_grant()))
    world = WorldSession(party=[record])
    return record, world, world._resource_units()[record.id]


def test_magic_initiate_distinct_list_each_time_and_exhaustion():
    _, _, unit = _sage_world()
    unit.class_level = 3
    options = choices_for(unit, 4)[0].options
    assert 'Magic Initiate (Wizard)' not in options  # origin list already owned
    assert {'Magic Initiate (Cleric)', 'Magic Initiate (Druid)'} <= set(options)
    with pytest.raises(ValueError):
        apply_level_choices(unit, 4, _plan(unit, 4, 'Magic Initiate (Wizard)'))
    apply_level_choices(unit, 4, _plan(unit, 4, 'Magic Initiate (Druid)'))
    assert {g.spell_list for g in grants_of(unit)} == {'wizard', 'druid'}
    unit.class_level = 7
    options = choices_for(unit, 8)[0].options
    assert 'Magic Initiate (Druid)' not in options and 'Magic Initiate (Wizard)' not in options
    apply_level_choices(unit, 8, _plan(unit, 8, 'Magic Initiate (Cleric)'))
    unit.class_level = 11
    assert not [o for o in choices_for(unit, 12)[0].options if o.startswith('Magic Initiate')]
    # The three grants never share a spell.
    spells = [s for g in grants_of(unit) for s in (*g.cantrips, g.level_1_spell)]
    assert len(spells) == len(set(spells)) == 9
    assert unit.advancement_feats['8'] == 'magic_initiate_cleric'


def test_magic_initiate_second_grant_rejects_overlapping_spells_and_partial_choices():
    _, _, unit = _sage_world()
    unit.class_level = 3
    taken = grants_of(unit)[0]
    plan = _plan(unit, 4, 'Magic Initiate (Cleric)')
    partial = {k: v for k, v in plan.items() if k != 'magic_initiate_cleric_spell'}
    with pytest.raises(ValueError):
        apply_level_choices(unit.model_copy(deep=True), 4, partial)
    # Class/other-grant overlap and wrong-list spells are not offered, so they are rejected.
    group_ids = {g.id: g for g in choices_for(unit, 4)}
    assert not set(taken.cantrips) & set(group_ids['magic_initiate_druid_cantrips'].options)
    wrong = dict(plan, magic_initiate_cleric_spell=['magic_missile'])
    with pytest.raises(ValueError):
        apply_level_choices(unit.model_copy(deep=True), 4, wrong)


def test_magic_initiate_spell_change_one_per_grant_per_new_level_and_no_refund():
    record, world, unit = _sage_world()
    unit.feature_uses[free_use_key('wizard')] = 0
    world.hero_xp = {unit.id: 300}
    view = world.to_state().advancement[0]
    swap = next(g for g in view.choices if g.id == 'magic_initiate_swap_wizard')
    assert swap.count == 1 and swap.optional
    assert all(' -> ' in o for o in swap.options)
    # Only spells from the chosen (Wizard) list, and one replacement per level.
    from srd.spell_access import eligible
    wizard = set(eligible('wizard', 1, cantrip=True)) | set(eligible('wizard', 1, cantrip=False))
    assert all(o.split(' -> ')[1] in wizard for o in swap.options)
    bad = {'magic_initiate_swap_wizard': ['fire_bolt -> cure_wounds']}  # Cleric spell
    with pytest.raises(ValueError):
        probe = unit.model_copy(deep=True)
        apply_level_choices(probe, 2, bad)
    cantrip_swap = next(o for o in swap.options if o.startswith('ray_of_frost -> '))
    world.apply(LevelUpAction(unit_id=unit.id, target_level=2, revision=view.revision,
                              choices={'magic_initiate_swap_wizard': [cantrip_swap]}))
    after = world._resource_units()[unit.id]
    assert 'ray_of_frost' not in grants_of(after)[0].cantrips
    assert after.feature_uses[free_use_key('wizard')] == 0  # swap never refunds the free cast
    # No Spell Change is offered when the review is not for a newly gained level.
    again = world.to_state().advancement
    assert not again or all(g.id != 'magic_initiate_swap_wizard' for v in again for g in v.choices)


def test_magic_initiate_free_cast_recharge_for_every_grant_on_long_rest_only():
    record, world, unit = _sage_world()
    unit.class_level = 3
    apply_level_choices(unit, 4, _plan(unit, 4, 'Magic Initiate (Druid)'))
    keys = [free_use_key('wizard'), free_use_key('druid')]
    assert [unit.feature_uses[k] for k in keys] == [1, 1]
    for key in keys:
        unit.feature_uses[key] = 0
    recover_short_rest(unit)
    assert [unit.feature_uses[k] for k in keys] == [0, 0]
    recover(unit, unit_from_character(record, (5, 5), 'N'))
    assert [unit.feature_uses[k] for k in keys] == [1, 1]


def test_origin_feats_survive_world_snapshot_reload_together():
    record, world, unit = _sage_world()
    world.hero_xp = {unit.id: 300}
    v = world.to_state().advancement[0]
    world.apply(LevelUpAction(unit_id=unit.id, target_level=2, revision=v.revision, choices={}))
    restored = WorldSession(party=[world.party_slots[0].record],
                            snapshot=WorldSnapshot.model_validate_json(world.snapshot().model_dump_json()))
    ru = restored._resource_units()[unit.id]
    assert ru.origin_feat == 'magic_initiate_wizard'
    assert [g.model_dump() for g in grants_of(ru)] == [g.model_dump() for g in grants_of(unit)]
    assert ru.feature_uses[free_use_key('wizard')] == 1


def test_character_api_rejects_a_substituted_origin_feat_with_a_player_readable_400():
    from fastapi.testclient import TestClient

    import main
    client = TestClient(main.app)
    body = {'name': 'Forger', 'species_id': 'human', 'background_id': 'acolyte',
            'class_id': 'fighter', 'origin_feat': 'skilled'}
    response = client.post('/characters', json=body)
    assert response.status_code == 400
    assert 'Magic Initiate (Cleric)' in response.json()['detail']
