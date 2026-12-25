"""End-to-end tests for SRD 5.2 Monk (Warrior of the Open Hand) & Warlock (Fiend Patron) L1–L12 + 6 new spells.

Canonical sources (rules/SRD_CC_v5.2.pdf; attribution in repo-root NOTICE):
- Classes → Monk & Warrior of the Open Hand (pp. 49–52)
- Classes → Warlock, Eldritch Invocations & Fiend Patron (pp. 70–76)
- Spell Descriptions: Eldritch Blast (p. 127), Hellish Rebuke (p. 140), Hex (p. 140),
  Phantasmal Force (pp. 151–152), Contact Other Plane (p. 119), Geas (p. 135).
"""
from __future__ import annotations

import random

from adventure.advancement import preview
from adventure.progression import XP_TO_LEVEL, apply_class_level
from adventure.resources import recover, recover_short_rest
from adventure.world import WorldSession
from combat import effective_ac, is_dodging
from game import GameSession
from models import (
    CastAction,
    CharacterDraft,
    DecideAction,
    LevelUpAction,
    SettleCombatAction,
    Unit,
    Vec2,
    Vec3,
    WorldDoAction,
)
from srd.c5_l6_12_classes import evasion_applies, l6_12_extra_attack_limit
from srd.c5_monk import (
    apply_monk_martial_arts_to_unit,
    focus_point_capacity,
    martial_arts_die,
    monk_flurry_strike_count,
    monk_granted_abilities,
    monk_unarmored_ac,
    recover_monk_long_rest,
)
from srd.c5_warlock import (
    eldritch_blast_beams,
    eldritch_blast_range_feet,
    pact_slot_profile,
    recover_warlock_long_rest,
    set_warlock_invocations,
    sync_warlock_traits,
)
from srd.character import finalize_character, unit_from_character
from srd.checks import resolve_skill_check
from srd.dice import Dice, ScriptedRng
from srd.hide import observer_can_see
from srd.mastery import effective_speed
from srd.saves import resolve_save
from srd.spell_access import SPELLS


def _create_monk(name: str = "Kael", species: str = "human", lineage: str = ""):
    draft = CharacterDraft(
        name=name,
        species_id=species,
        lineage=lineage,
        class_id="monk",
        background_id="acolyte",
    )
    return finalize_character(draft, character_id="hero-monk")


def _create_warlock(name: str = "Vesper", species: str = "tiefling", lineage: str = "infernal"):
    draft = CharacterDraft(
        name=name,
        species_id=species,
        lineage=lineage,
        class_id="warlock",
        background_id="sage",
    )
    return finalize_character(draft, character_id="hero-warlock")


def _enemy(uid: str, x: int, y: int, *, hp: int = 80, ac: int = 12) -> Unit:
    return Unit(
        id=uid,
        name=f"Foe {uid}",
        kind="goblin_spear",
        controller="ai",
        position=Vec3(x=x, y=y, z=0),
        hp=hp,
        hp_max=hp,
        armor_class=ac,
        strength=10,
        dexterity=10,
        constitution=10,
        intelligence=10,
        wisdom=10,
        charisma=10,
    )


def _bare_game(units: list[Unit], *, rng=None) -> GameSession:
    game = GameSession(rng=rng or random.Random(7))
    game.units = {u.id: u for u in units}
    game.deployment_pending = False
    game.show_deployment_zone = False
    game.initiative_order = [u.id for u in units]
    game.initiative_counts = {u.id: 20 - idx for idx, u in enumerate(units)}
    game.initiative_rolls = {u.id: [20 - idx] for idx, u in enumerate(units)}
    game.active_unit_id = units[0].id
    game.active_side = "player"
    game.selected_unit_id = units[0].id
    for u in units:
        u.action_available = True
        u.bonus_available = True
        u.reaction_available = True
        u.movement_remaining = effective_speed(u)
    return game


def _auto_advance_to(record, target_level: int) -> WorldSession:
    """Advance a CharacterRecord step-by-step via the real WorldSession advancement pipeline."""
    world = WorldSession(party=[record], rng=random.Random(13))
    world.hero_xp = {record.id: XP_TO_LEVEL[target_level]}
    for lvl in range(record.class_level + 1, target_level + 1):
        view = next(item for item in world.to_state().advancement if item.unit_id == record.id)
        choices: dict[str, list[str]] = {}
        for g in view.choices:
            if g.optional and not g.recommended:
                continue
            if g.requires_option and g.requires_option not in choices.get("ability_score_improvement", []):
                continue
            choices[g.id] = list(g.recommended) if g.recommended else list(g.options[: g.count])
        world.apply(
            LevelUpAction(
                unit_id=record.id,
                target_level=lvl,
                revision=view.revision,
                selection=view.spells.recommended.model_copy(deep=True) if view.spells else None,
                choices=choices,
            )
        )
    return world


def test_monk_creator_to_level_12_advancement_stats_and_evasion() -> None:
    rec = _create_monk()
    assert rec.class_id == "monk"
    assert rec.class_level == 1
    _auto_advance_to(rec, 12)
    assert rec.class_level == 12
    assert rec.subclass == "warrior_of_the_open_hand"

    u = unit_from_character(rec, (5, 5), "N")
    assert u.class_level == 12
    assert u.armor_category == "none"
    assert effective_ac(u) == monk_unarmored_ac(u)
    assert martial_arts_die(1) == 6
    assert martial_arts_die(5) == 8
    assert martial_arts_die(11) == 10
    assert focus_point_capacity(12) == 12
    assert u.feature_uses["focus_points"] == 12
    assert l6_12_extra_attack_limit(u) == 2
    assert evasion_applies(u, save_ability="DEX", half_on_save=True) is True
    # Unarmored Movement at L12 adds +20 ft (+4 squares -> 10 squares total for 30-ft Human)
    assert effective_speed(u) >= 10


def test_monk_flurry_open_hand_stunning_strike_deflect_patient_defense_wholeness_and_self_restoration() -> None:
    rec = _create_monk()
    u = unit_from_character(rec, (5, 5), "N")
    u.dexterity = 20
    u.wisdom = 18
    u.subclass = "warrior_of_the_open_hand"
    apply_class_level(u, 11)
    u.granted_abilities = list(dict.fromkeys([*u.granted_abilities, *monk_granted_abilities(11, "warrior_of_the_open_hand")]))
    apply_monk_martial_arts_to_unit(u)
    recover_monk_long_rest(u)
    assert monk_flurry_strike_count(u) == 3

    foe = _enemy("e1", 5, 4, hp=120, ac=10)
    # 3 Flurry hits: (d20=15, dmg=6), (d20=16, dmg=7), (d20=17, dmg=8), then Open Hand Topple DEX save d20=2 (fail -> Prone),
    # then Stunning Strike CON save d20=18 (pass -> Speed halved + Advantage on next attack!).
    game = _bare_game([u, foe], rng=ScriptedRng([15, 6, 16, 7, 17, 8, 2, 18]))
    st = game.apply(CastAction(unit_id=u.id, ability_id="flurry_of_blows", target_id=foe.id))
    assert u.feature_uses["focus_points"] == 10
    # 3 strikes with +5 DEX each = (6+5)+(7+5)+(8+5) = 36 Force damage!
    assert foe.hp == 120 - 36
    # L11 Fleet Step also granted free Dash movement!
    assert u.movement_remaining > effective_speed(u)

    # Settle Flurry combat playback so the queued Open Hand Technique decision becomes visible!
    st = game.apply(SettleCombatAction())
    assert st.pending_decision is not None
    assert st.pending_decision.label == "Open Hand Technique"
    st2 = game.apply(DecideAction(decision_id=st.pending_decision.id, option_id="topple"))
    assert "prone" in foe.conditions
    # Next offered decision: Stunning Strike!
    assert st2.pending_decision is not None
    assert st2.pending_decision.label == "Stunning Strike"
    foe_speed_before = effective_speed(foe)
    st3 = game.apply(DecideAction(decision_id=st2.pending_decision.id, option_id="use"))
    assert st3.pending_decision is None
    assert u.feature_uses["focus_points"] == 9
    assert "stunning_strike_grazed" in foe.conditions
    assert effective_speed(foe) == foe_speed_before // 2
    assert foe.guiding_bolt_advantage_sides >= 1

    # Patient Defense (1 FP -> Disengage + Dodge + L10 Heightened Focus 2d10 Temp HP)
    u.bonus_available = True
    game.rng = ScriptedRng([7, 8])
    st4 = game.apply(CastAction(unit_id=u.id, ability_id="patient_defense"))
    assert st4.pending_decision is not None
    game.apply(DecideAction(decision_id=st4.pending_decision.id, option_id="focus"))
    assert "disengage" in u.conditions
    assert is_dodging(u) is True
    assert u.temp_hp == 15

    # Wholeness of Body (L6 Open Hand Bonus Action heal)
    u.bonus_available = True
    u.hp = u.hp_max - 20
    game.rng = ScriptedRng([6])
    game.apply(CastAction(unit_id=u.id, ability_id="wholeness_of_body"))
    assert u.hp == u.hp_max - 20 + 6 + 4  # 1d10(6) + WIS(+4)

    # Self-Restoration (L10) clears Frightened at end of turn
    u.conditions.append("frightened")
    game._monk_end_of_turn(u)
    assert "frightened" not in u.conditions

    # Deflect Attacks Reaction reduces incoming slashing damage & redirects when reduced to 0!
    u.reaction_available = True
    hp_pre = u.hp
    game.rng = ScriptedRng([10, 2, 8, 7])  # deflect 1d10=10 (+5 DEX +11 lvl = 26 >= 10), redirect DEX save=2 (fail), 2d10=(8,7)
    game._monk_on_attack_damage_reaction(u, foe, 10, "slashing", attack_kind="melee")
    assert game.pending_decision is not None
    assert game.pending_decision.label == "Deflect Attacks"
    u.hp -= 10
    st_red = game.apply(DecideAction(decision_id=game.pending_decision.id, option_id="use"))
    assert u.hp == hp_pre
    assert st_red.pending_decision is not None
    assert st_red.pending_decision.label == "Redirect Deflected Attack"
    foe_hp_pre = foe.hp
    game.apply(DecideAction(decision_id=st_red.pending_decision.id, option_id=foe.id))
    assert foe.hp == foe_hp_pre - (8 + 7 + 5)

    # Slow Fall (L4) reduces fall damage by 5 × Monk level
    u.reaction_available = True
    assert game._monk_slow_fall_reduce(u, 40) == 0
    assert u.reaction_available is False

    # Short Rest restores all Focus Points!
    recover_short_rest(u)
    assert u.feature_uses["focus_points"] == 11


def test_warlock_creator_to_level_12_pact_magic_and_six_new_spells() -> None:
    # Verify all 6 newly added SRD 5.2 spells exist in SPELLS with exact Warlock membership.
    for sid in ("eldritch_blast", "hex", "hellish_rebuke", "phantasmal_force", "contact_other_plane", "geas"):
        assert sid in SPELLS
    assert "warlock" in SPELLS["eldritch_blast"]["classes"]
    assert "warlock" in SPELLS["hex"]["classes"]
    assert "warlock" in SPELLS["hellish_rebuke"]["classes"]
    assert {"bard", "sorcerer", "wizard"} <= set(SPELLS["phantasmal_force"]["classes"])

    rec = _create_warlock()
    assert rec.class_id == "warlock"
    _auto_advance_to(rec, 12)
    assert rec.class_level == 12
    assert rec.subclass == "fiend_patron"

    wl = unit_from_character(rec, (5, 8), "N")
    assert pact_slot_profile(12) == (3, 5)
    assert wl.spell_slots_5_max == 3
    assert wl.spell_slots_5 == 3
    assert eldritch_blast_beams(1) == 1
    assert eldritch_blast_beams(5) == 2
    assert eldritch_blast_beams(11) == 3

    # Verify Short Rest recovers Pact Magic slots!
    wl.spell_slots_5 = 1
    recover_short_rest(wl)
    assert wl.spell_slots_5 == 3


def test_warlock_eldritch_blast_hex_phantasmal_force_invocations_and_fiend_features() -> None:
    rec = _create_warlock()
    wl = unit_from_character(rec, (5, 8), "N")
    wl.charisma = 20
    wl.subclass = "fiend_patron"
    apply_class_level(wl, 12)
    set_warlock_invocations(
        wl,
        [
            "pact_of_the_blade", "agonizing_blast", "repelling_blast", "eldritch_spear",
            "devils_sight", "eldritch_mind", "thirsting_blade", "devouring_blade",
        ],
    )
    wl.level_choices = {**wl.level_choices, "fiendish_resilience": "cold", "mystic_arcanum_6": "eyebite"}
    wl.granted_abilities = list(dict.fromkeys([*wl.granted_abilities, "eldritch_blast", "hex", "phantasmal_force", "geas", "eyebite", "magical_cunning", "fiendish_resilience", "pact_of_the_blade"]))
    sync_warlock_traits(wl)
    recover_warlock_long_rest(wl)

    # Eldritch Spear extends Eldritch Blast range to 120 + 30*12 = 480 ft!
    assert eldritch_blast_range_feet(wl) == 480
    # Devouring Blade grants 3 weapon attacks per Attack action!
    assert l6_12_extra_attack_limit(wl) == 3
    # Eldritch Mind grants Advantage on Concentration saves!
    conc_sv = resolve_save(Dice(ScriptedRng([3, 17])), score=14, dc=15, ability="CON", condition="concentration", target=wl)
    assert conc_sv.advantage is True and conc_sv.d20 == 17

    foe = _enemy("e1", 5, 5, hp=100, ac=12)
    # Devil's Sight sees through unlit darkness within 120 ft!
    wl.unlit_cells = {(5, 5)}
    assert observer_can_see(wl, foe, [wl, foe]) is True

    # Cast Hex (Bonus Action) -> choose STR checks -> enemy has Disadvantage on Athletics!
    game = _bare_game([wl, foe], rng=ScriptedRng([15, 7, 4, 16, 8, 5, 14, 6, 3]))
    st_hex = game.apply(CastAction(unit_id=wl.id, ability_id="hex", target_id=foe.id))
    assert st_hex.pending_decision is not None
    game.apply(DecideAction(decision_id=st_hex.pending_decision.id, option_id="STR"))
    assert "hexed" in foe.conditions
    assert wl.spell_slots_5 == 2
    chk = resolve_skill_check(Dice(ScriptedRng([18, 4])), foe, "athletics", dc=15)
    assert chk.disadvantage is True and chk.d20 == 4

    # Cast Eldritch Blast (3 beams at L12 + Agonizing +5 CHA + Hex +1d6 + Repelling push 10 ft per hit!)
    game.apply(CastAction(unit_id=wl.id, ability_id="eldritch_blast", target_id=foe.id))
    # Beam 1: d20=15 hit, 1d10=7+5=12 force + 1d6=4 nec = 16
    # Beam 2: d20=16 hit, 1d10=8+5=13 force + 1d6=5 nec = 18
    # Beam 3: d20=14 hit, 1d10=6+5=11 force + 1d6=3 nec = 14 -> Total = 48 damage!
    assert foe.hp == 100 - 48
    assert foe.position.y < 5  # pushed north by Repelling Blast!

    # Magical Cunning regains ceil(3/2) = 2 Pact slots (capped at max 3 -> 2 -> 3)!
    wl.action_available = True
    game._pending = None
    game._playback_queue = []
    game.apply(CastAction(unit_id=wl.id, ability_id="magical_cunning"))
    assert wl.spell_slots_5 == 3

    # Dark One's Blessing grants CHA(+5) + Level(12) = 17 Temp HP when foe drops to 0 HP!
    wl.temp_hp = 0
    foe.hp = 1
    game._hurt(foe, 10, Dice(ScriptedRng([])), damage_type="force", source=wl)
    assert foe.hp == 0
    assert wl.temp_hp == 17

    # Phantasmal Force (L2 Illusion) deals 2d8 Psychic on failed INT save + ticks 2d8 Psychic on caster's turn!
    foe2 = _enemy("e2", 6, 5, hp=60, ac=12)
    game.units[foe2.id] = foe2
    wl.action_available = True
    wl.leveled_spell_this_turn = False
    game._spell_slot_turn.reset()
    game.rng = ScriptedRng([3, 6, 7])  # INT save d20=3 (fail), initial 2d8=(6,7)=13
    game.apply(CastAction(unit_id=wl.id, ability_id="phantasmal_force", target_id=foe2.id))
    assert "phantasmal_force" in foe2.conditions
    assert foe2.hp == 60 - 13
    game.rng = ScriptedRng([5, 4])  # turn-start tick 2d8=(5,4)=9
    game._warlock_tick_phantasmal_force(wl)
    assert foe2.hp == 60 - 13 - 9

    # Exploration Contact Patron (Warlock L9): auto-succeeds Contact Other Plane without a slot!
    world = WorldSession(party=[rec], rng=random.Random(11))
    units = world._resource_units()
    w_unit = units[rec.id]
    w_unit.class_level = 12
    w_unit.feature_uses["contact_patron"] = 1
    if "contact_other_plane" not in w_unit.granted_abilities:
        w_unit.granted_abilities.append("contact_other_plane")
    for step in ("open:patron", "confirm"):
        world.apply(WorldDoAction(action_id=f"spell-w5:contact_other_plane:{rec.id}:{step}"))
    assert w_unit.feature_uses["contact_patron"] == 0
    assert any("Contact Patron" in line for line in world.log)
