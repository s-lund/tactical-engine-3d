"""Feats → Grappler, rules/SRD_CC_v5.2.pdf; see NOTICE."""
import pytest
from models import DecideAction
from test_mastery import weapon_battle, strike
from srd.grapple import apply_grapple, drag_surcharge
from srd.status import attack_flags
from srd.mastery import turn_start


def unarmed():
    game, hero, enemy = weapon_battle('club', [15, 1, 15, 1] * 20)
    hero.level_four_feat = 'grappler'
    hero.attack_name = 'Unarmed Strike'
    hero.weapon_properties = []
    hero.damage_dice, hero.damage_die, hero.damage_modifier = 0, 1, 4
    hero.free_hands = 1
    hero.mastery_weapons = []
    return game, hero, enemy


def test_hit_then_optional_grapple_does_not_spend_another_action():
    game, hero, enemy = unarmed()
    old = enemy.hp
    choice = strike(game, hero, enemy).pending_decision
    assert choice.label == 'Grappler: Punch and Grab'
    assert enemy.hp == old - 4 and 'grappled' not in enemy.conditions
    assert not hero.action_available and hero.bonus_available
    game.apply(DecideAction(decision_id=choice.id, option_id='use'))
    assert 'grappled' in enemy.conditions
    assert hero.bonus_available and hero.reaction_available
    assert 'punch_and_grab' in hero.mastery_used
    assert attack_flags(hero, enemy, game.units.values())[0]
    hero.dragging = True
    assert drag_surcharge(hero, game.units.values()) == 0
    turn_start(game.units.values(), hero)
    assert 'punch_and_grab' not in hero.mastery_used


def test_skip_retains_once_per_turn_use_and_invalid_choice_is_atomic():
    game, hero, enemy = unarmed()
    choice = strike(game, hero, enemy).pending_decision
    before = game.to_state().model_dump()
    with pytest.raises(ValueError):
        game.apply(DecideAction(decision_id=choice.id, option_id='use', allocations={enemy.id: 1}))
    assert game.to_state().model_dump() == before
    game.apply(DecideAction(decision_id=choice.id, option_id='skip'))
    assert 'grappled' not in enemy.conditions
    assert 'punch_and_grab' not in hero.mastery_used


def test_no_punch_and_grab_on_weapon_or_opportunity_hit():
    game, hero, enemy = unarmed()
    hero.attack_name = 'Club'
    hero.damage_dice, hero.damage_die = 1, 4
    assert strike(game, hero, enemy).pending_decision is None
    game, hero, enemy = unarmed()
    game._resolve_held_weapon(hero.id, enemy.id, opportunity=True)
    assert game.pending_decision is None


def test_advantage_is_source_owned_and_larger_creature_still_costs_extra():
    game, hero, enemy = unarmed()
    enemy.size = 'large'
    apply_grapple(hero, enemy, game.units.values(), dc=13, free_hands=1)
    hero.dragging = True
    assert drag_surcharge(hero, game.units.values()) == 1
    other = hero.model_copy(deep=True, update={'id': 'other'})
    assert not attack_flags(other, enemy, [hero, other, enemy])[0]


def test_feat_prerequisite_stat_gain_and_no_healing():
    from adventure.level_choices import choices_for, apply_level_choices
    _, hero, _ = unarmed()
    hero.level_four_feat = ''
    hero.class_level = 3
    hero.dexterity = 15
    before = hero.hp
    apply_level_choices(hero, 4, {'ability_score_improvement': ['Grappler: Dexterity +1']})
    assert hero.dexterity == 16 and hero.level_four_feat == 'grappler' and hero.hp == before
    hero.level_four_feat = ''
    hero.strength = hero.dexterity = 12
    assert not any(option.startswith('Grappler') for option in choices_for(hero, 4)[0].options)


# ---------------------------------------------------------------------------
# TKT-118: Comprehensive ASI & Grappler verification
# Canonical source: Feats → General Feats, rules/SRD_CC_v5.2.pdf p. 87.
# ---------------------------------------------------------------------------

def test_asi_and_grappler_level_ability_thresholds_splits_and_cap():
    """Feats → Ability Score Improvement & Grappler, rules/SRD_CC_v5.2.pdf p. 87."""
    from adventure.level_choices import apply_level_choices, choices_for
    from srd.advancement_stats import ability_score_options, apply_ability_score_improvement
    from models import Unit, Vec3

    # Level < 4 cannot take ASI or Grappler.
    low = Unit(id='h', name='Hero', kind='fighter', class_kit='fighter', controller='player',
               position=Vec3(x=0, y=0), class_level=2, strength=16, dexterity=14)
    assert not any(g.id == 'ability_score_improvement' for g in choices_for(low, 3))
    before_low = low.model_dump()
    with pytest.raises(ValueError, match='level 4'):
        apply_ability_score_improvement(low, 'Strength +2', attained_level=3)
    with pytest.raises(ValueError):
        apply_level_choices(low, 3, {'ability_score_improvement': ['Strength +2']})
    assert low.model_dump() == before_low

    # Legal point splits: 6 single +2 and 15 split +1/+1 = 21 when all scores <= 18.
    base = Unit(id='h', name='Hero', kind='fighter', class_kit='fighter', controller='player',
                position=Vec3(x=0, y=0), class_level=3,
                strength=16, dexterity=14, constitution=14, intelligence=10, wisdom=10, charisma=10)
    opts = ability_score_options(base)
    assert len(opts) == 21
    assert opts['Strength +2'] == {'strength': 2}
    assert opts['Strength +1 / Constitution +1'] == {'strength': 1, 'constitution': 1}

    # Cap at 20: score 19 blocks +2 but allows +1/+1 and Grappler +1; score 20 blocks both.
    capped = base.model_copy(deep=True, update={'strength': 19, 'dexterity': 20})
    cap_opts = ability_score_options(capped)
    assert 'Strength +2' not in cap_opts
    assert 'Strength +1 / Constitution +1' in cap_opts
    assert not any('Dexterity' in label for label in cap_opts)
    feat_opts = next(g.options for g in choices_for(capped, 4) if g.id == 'ability_score_improvement')
    assert 'Grappler: Strength +1' in feat_opts
    assert 'Grappler: Dexterity +1' not in feat_opts

    # Grappler prerequisite: STR >= 13 OR DEX >= 13 (either suffices; both < 13 disqualifies).
    dex_only = base.model_copy(deep=True, update={'strength': 10, 'dexterity': 13})
    dex_opts = next(g.options for g in choices_for(dex_only, 4) if g.id == 'ability_score_improvement')
    assert 'Grappler: Strength +1' in dex_opts and 'Grappler: Dexterity +1' in dex_opts
    neither = base.model_copy(deep=True, update={'strength': 12, 'dexterity': 12})
    neither_opts = next(g.options for g in choices_for(neither, 4) if g.id == 'ability_score_improvement')
    assert not any(o.startswith('Grappler:') for o in neither_opts)


def test_asi_repeatable_grappler_non_repeatable_and_forged_choices_atomic():
    """Feats → General Feats (Repeatable rules), rules/SRD_CC_v5.2.pdf p. 87."""
    from adventure.level_choices import apply_level_choices, choices_for
    from models import Unit, Vec3

    fighter = Unit(id='f', name='Fighter', kind='fighter', class_kit='fighter', controller='player',
                   position=Vec3(x=0, y=0), class_level=3, strength=15, dexterity=14, constitution=15,
                   hp=20, hp_max=28, attack_bonus=4, damage_modifier=2,
                   feature_uses={'second_wind': 1, 'action_surge': 0})

    # Forged choices cannot alter character.
    for forged in (
        {'ability_score_improvement': ['Strength +3']},
        {'ability_score_improvement': ['Strength +1']},
        {'ability_score_improvement': ['Strength +1 / Strength +1']},
        {'ability_score_improvement': ['Grappler: Constitution +1']},
        {'ability_score_improvement': ['Strength +2', 'Dexterity +2']},
        {'ability_score_improvement': ['Strength +2'], 'forged_group': ['x']},
    ):
        snap = fighter.model_dump()
        with pytest.raises(ValueError):
            apply_level_choices(fighter, 4, forged)
        assert fighter.model_dump() == snap

    # L4: ASI (+1/+1) recalculates derived stats without restoring spent resources.
    apply_level_choices(fighter, 4, {'ability_score_improvement': ['Strength +1 / Constitution +1']})
    assert fighter.strength == 16 and fighter.constitution == 16
    assert fighter.attack_bonus == 5 and fighter.damage_modifier == 3
    assert fighter.hp_max == 31 and fighter.hp == 23  # +3 retroactive HP, 8 damage preserved
    assert fighter.feature_uses == {'second_wind': 1, 'action_surge': 0}
    assert fighter.level_four_feat == 'ability_score_improvement'
    # Cannot repeat feat at the same level.
    assert not any(g.id == 'ability_score_improvement' for g in choices_for(fighter, 4))

    # L6 (Fighter): ASI is repeatable; take ASI again.
    fighter.class_level = 5
    l6_opts = next(g.options for g in choices_for(fighter, 6) if g.id == 'ability_score_improvement')
    assert 'Strength +2' in l6_opts and 'Grappler: Strength +1' in l6_opts
    apply_level_choices(fighter, 6, {'ability_score_improvement': ['Strength +2']})
    assert fighter.strength == 18 and fighter.advancement_feats['6'] == 'ability_score_improvement'

    # L8 (Fighter): take Grappler once.
    fighter.class_level = 7
    apply_level_choices(fighter, 8, {'ability_score_improvement': ['Grappler: Strength +1']})
    assert fighter.strength == 19 and fighter.advancement_feats['8'] == 'grappler'

    # L12 (Fighter): Grappler is NOT repeatable, ASI still repeatable (up to cap 20).
    fighter.class_level = 11
    l12_opts = next(g.options for g in choices_for(fighter, 12) if g.id == 'ability_score_improvement')
    assert not any(o.startswith('Grappler:') for o in l12_opts)
    assert 'Strength +2' not in l12_opts  # 19 + 2 > 20
    assert 'Strength +1 / Dexterity +1' in l12_opts
    snap12 = fighter.model_dump()
    with pytest.raises(ValueError):
        apply_level_choices(fighter, 12, {'ability_score_improvement': ['Grappler: Strength +1']})
    assert fighter.model_dump() == snap12


def test_derived_values_monk_ranger_warlock_and_summary_after_reload():
    """Verify derived attack/resource updates and post-reload level-up summary."""
    from adventure.advancement import preview
    from adventure.resources import advance_level
    from adventure.world import WorldSession
    from models import CharacterDraft, LevelUpAction, Unit, Vec3, WorldSnapshot
    from srd.advancement_stats import apply_ability_score_improvement, apply_increases
    from srd.character import finalize_character, unit_from_character

    # Monk: DEX ASI / Grappler +1 DEX updates Unarmed Strike attack & damage; WIS updates wholeness_of_body.
    monk = Unit(id='m', name='Monk', kind='fighter', class_kit='monk', subclass='warrior_of_the_open_hand',
                controller='player', position=Vec3(x=0, y=0), class_level=6,
                strength=10, dexterity=15, wisdom=15, armor_category='none',
                attack_name='Unarmed Strike', attack_kind='melee',
                attack_bonus=5, damage_modifier=2, weapon_properties=[],
                feature_uses={'wholeness_of_body': 0, 'focus_points': 1})
    apply_increases(monk, {'dexterity': 1})
    assert monk.dexterity == 16 and monk.attack_bonus == 6 and monk.damage_modifier == 3
    assert monk.feature_uses['focus_points'] == 1
    apply_ability_score_improvement(monk, 'Wisdom +2', attained_level=8)
    assert monk.wisdom == 17 and monk.feature_uses['wholeness_of_body'] == 1  # +1 cap without refunding spent 2

    # Ranger L10 Tireless & Fiend Warlock L6 Dark One's Own Luck scale without refunding spent uses.
    ranger = Unit(id='r', name='Ranger', kind='ranger', class_kit='ranger', controller='player',
                  position=Vec3(x=0, y=0), class_level=10, wisdom=15, feature_uses={'tireless': 0})
    apply_ability_score_improvement(ranger, 'Wisdom +2', attained_level=12)
    assert ranger.feature_uses['tireless'] == 1
    warlock = Unit(id='w', name='Warlock', kind='mage', class_kit='warlock', subclass='fiend_patron',
                   controller='player', position=Vec3(x=0, y=0), class_level=6, charisma=15,
                   feature_uses={'dark_ones_own_luck': 0})
    apply_ability_score_improvement(warlock, 'Charisma +2', attained_level=8)
    assert warlock.feature_uses['dark_ones_own_luck'] == 1

    # WorldSession level-up to L4 with Grappler -> reload -> summary & character reflect Grappler and stats.
    record = finalize_character(CharacterDraft(name='Brawler', species_id='human',
                                               background_id='soldier', class_id='fighter'))
    world = WorldSession(party=[record])
    unit = world._resource_units()[record.id]
    advance_level(unit, 3)
    unit.fighting_style = 'defense'
    unit.style_choice_level = 1
    unit.mastery_weapons = ['longsword', 'club', 'dagger', 'spear']
    unit.strength = 15
    unit.feature_uses['second_wind'] = 0
    world.party_xp = 2700  # Level 4
    world._apply_levels()
    view = world.to_state().advancement[0]
    assert view.ready and view.target_level == 4
    world.apply(LevelUpAction(unit_id=unit.id, target_level=4, revision=view.revision,
                              choices={'ability_score_improvement': ['Grappler: Strength +1']}))
    saved = WorldSnapshot.model_validate_json(world.snapshot().model_dump_json())
    restored = WorldSession(party=[record], snapshot=saved)
    restored_unit = restored._resource_units()[record.id]
    assert restored_unit.strength == 16
    assert restored_unit.level_four_feat == 'grappler'
    assert restored_unit.advancement_feats.get('4') == 'grappler'
    assert restored_unit.feature_uses['second_wind'] == 1  # +1 cap at L4; spent 2 stay spent
    summary = preview(restored_unit, 4, 2700, 1, True)
    assert not summary.ready
    assert 'Level 4 feat: Grappler' in summary.gains


def test_punch_and_grab_once_per_turn_and_negative_cases():
    """Feats → Grappler → Punch and Grab, rules/SRD_CC_v5.2.pdf p. 87."""
    # Once per turn: even if target resists the grapple save, benefit is spent for the turn (Action Surge second attack).
    from models import SettleCombatAction
    game, hero, enemy = unarmed()
    hero.extra_action = True
    enemy.hp = enemy.hp_max = 40
    # First hit (roll 15), enemy rolls 20 on save to resist, second hit (roll 15).
    game.rng = type(game.rng)([15, 20, 15, 1, 15, 1] * 10)
    choice = strike(game, hero, enemy).pending_decision
    assert choice is not None and choice.label == 'Grappler: Punch and Grab'
    game.apply(DecideAction(decision_id=choice.id, option_id='use'))
    while game.to_state().playback is not None:
        game.apply(SettleCombatAction())
    assert 'grappled' not in enemy.conditions  # resisted save
    assert 'punch_and_grab' in hero.mastery_used
    # Second Unarmed Strike hit on same turn must NOT offer Punch and Grab again.
    assert strike(game, hero, enemy).pending_decision is None

    # Miss does NOT offer Punch and Grab.
    game, hero, enemy = unarmed()
    game.rng = type(game.rng)([1, 1, 1, 1] * 10)
    assert strike(game, hero, enemy).pending_decision is None

    # Attacker without Grappler does NOT get Punch and Grab.
    game, hero, enemy = unarmed()
    hero.level_four_feat = ''
    assert strike(game, hero, enemy).pending_decision is None

    # Target too large (Huge vs Medium) does NOT offer Punch and Grab.
    game, hero, enemy = unarmed()
    enemy.size = 'huge'
    assert strike(game, hero, enemy).pending_decision is None

    # No free hands does NOT offer Punch and Grab.
    game, hero, enemy = unarmed()
    hero.free_hands = 0
    assert strike(game, hero, enemy).pending_decision is None

    # Target immune to grappled does NOT offer Punch and Grab.
    game, hero, enemy = unarmed()
    enemy.condition_immunities = ['grappled']
    assert strike(game, hero, enemy).pending_decision is None

    # Target already grappled by attacker does NOT offer Punch and Grab.
    game, hero, enemy = unarmed()
    apply_grapple(hero, enemy, game.units.values(), dc=13, free_hands=1)
    assert strike(game, hero, enemy).pending_decision is None

    # Target killed by the Unarmed Strike does NOT offer Punch and Grab.
    game, hero, enemy = unarmed()
    enemy.hp = 1
    assert strike(game, hero, enemy).pending_decision is None


def test_grappler_attack_advantage_and_fast_wrestler_size_matrix():
    """Feats → Grappler → Attack Advantage & Fast Wrestler, rules/SRD_CC_v5.2.pdf p. 87."""
    game, hero, enemy = unarmed()
    # Not grappled -> no advantage.
    assert not attack_flags(hero, enemy, [hero, enemy])[0]

    # Grappled by attacker without Grappler -> no advantage.
    plain = hero.model_copy(deep=True, update={'id': 'plain', 'level_four_feat': '', 'advancement_feats': {}})
    apply_grapple(plain, enemy, [plain, enemy], dc=13, free_hands=1)
    assert not attack_flags(plain, enemy, [plain, enemy])[0]
    # Grappler attacking creature grappled by someone else -> no advantage.
    assert not attack_flags(hero, enemy, [plain, hero, enemy])[0]

    # Fast Wrestler size matrix for Medium Grappler vs non-Grappler.
    for size, expected_grappler, expected_plain in (
        ('tiny', 0, 0),
        ('small', 0, 1),
        ('medium', 0, 1),
        ('large', 1, 1),
    ):
        g, h, e = unarmed()
        e.size = size
        apply_grapple(h, e, g.units.values(), dc=13, free_hands=1)
        h.dragging = True
        assert drag_surcharge(h, g.units.values()) == expected_grappler
        h.level_four_feat = ''
        assert drag_surcharge(h, g.units.values()) == expected_plain
        h.dragging = False
        assert drag_surcharge(h, g.units.values()) == 0

    # Small Grappler: Small is free (0), Medium (larger) costs extra (1).
    g, h, e = unarmed()
    h.size = 'small'
    e.size = 'small'
    apply_grapple(h, e, g.units.values(), dc=13, free_hands=1)
    h.dragging = True
    assert drag_surcharge(h, g.units.values()) == 0
    e.size = 'medium'
    assert drag_surcharge(h, g.units.values()) == 1
