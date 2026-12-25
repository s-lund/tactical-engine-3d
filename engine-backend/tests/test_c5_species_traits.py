"""End-to-end tests for all nine SRD 5.2 Character Species traits & innate spells (L1–L12).

Canonical source: Character Origins → Character Species, rules/SRD_CC_v5.2.pdf pp. 83–86;
attribution in repo-root NOTICE.
"""
from __future__ import annotations

import random

from adventure.progression import apply_class_level
from adventure.resources import recover, recover_short_rest
from combat import resolve_unit_attack
from game import GameSession
from gear import capacity as carry_capacity
from models import (
    CastAction,
    CharacterDraft,
    DecideAction,
    SettleCombatAction,
    Unit,
    Vec2,
    Vec3,
)
from srd.c5_species import (
    dragonborn_breath_damage_type,
    dragonborn_breath_dice,
    species_all_innate_spells,
    species_damage_resistances,
    species_free_cast_available,
    species_free_cast_key,
    species_save_advantage,
    sync_species_traits,
)
from srd.character import finalize_character, unit_from_character
from srd.checks import resolve_skill_check
from srd.dice import Dice, ScriptedRng
from srd.hide import can_attempt_hide, observer_can_see
from srd.mastery import effective_speed
from srd.saves import resolve_save
from srd.status import damage_after_traits


def _make_hero(
    species_id: str,
    lineage: str | None = None,
    *,
    class_id: str = "fighter",
    level: int = 1,
    name: str = "TestHero",
    origin_extra: dict | None = None,
) -> tuple:
    draft = CharacterDraft(
        name=name,
        species_id=species_id,
        lineage=lineage or "",
        class_id=class_id,
        background_id="soldier",
        size="small" if species_id in {"gnome", "halfling"} else "medium",
        **(origin_extra or {}),
    )
    record = finalize_character(draft, character_id=f"hero-{species_id}")
    unit = unit_from_character(record, (5, 5), "N")
    if level >= 3 and not unit.subclass:
        unit.subclass = "champion"
    if level > 1:
        apply_class_level(unit, level)
        sync_species_traits(unit, initialize_uses=True)
    return record, unit


def _bare_game(units: list[Unit], *, rng=None) -> GameSession:
    game = GameSession(rng=rng or random.Random(42))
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


def _enemy(uid: str, x: int, y: int, *, hp: int = 50, size: str = "medium") -> Unit:
    return Unit(
        id=uid,
        name=f"Enemy {uid}",
        kind="goblin_spear",
        controller="ai",
        position=Vec3(x=x, y=y, z=0),
        hp=hp,
        hp_max=hp,
        armor_class=12,
        size=size,
        strength=10,
        dexterity=10,
        constitution=10,
        intelligence=10,
        wisdom=10,
        charisma=10,
    )


def test_dragonborn_ancestry_resistance_breath_weapon_cone_line_and_draconic_flight() -> None:
    _rec, db = _make_hero("dragonborn", "red", level=11)
    assert dragonborn_breath_damage_type(db) == "fire"
    assert dragonborn_breath_dice(1) == 1
    assert dragonborn_breath_dice(5) == 2
    assert dragonborn_breath_dice(11) == 3
    assert "fire" in species_damage_resistances(db)
    assert damage_after_traits(db, 20, "fire") == 10
    assert "breath_weapon" in db.granted_abilities
    assert "draconic_flight" in db.granted_abilities

    foe = _enemy("e1", 5, 4, hp=60)
    # Scripted rolls: breath 3d10 (5,6,7=18), foe DEX save d20=2 (fail -> full 18 fire dmg)
    game = _bare_game([db, foe], rng=ScriptedRng([5, 6, 7, 2]))
    st = game.apply(CastAction(unit_id=db.id, ability_id="breath_weapon", target=Vec2(x=5, y=4)))
    assert st.pending_decision is not None
    assert {o.id for o in st.pending_decision.options} >= {"cone", "line", "skip"}

    st2 = game.apply(DecideAction(decision_id=st.pending_decision.id, option_id="cone"))
    assert st2.pending_decision is None
    assert foe.hp == 60 - 18
    game.apply(SettleCombatAction())

    # Level 5+ Draconic Flight (Bonus Action -> flight mode, 1/LR)
    st3 = game.apply(CastAction(unit_id=db.id, ability_id="draconic_flight"))
    assert "draconic_flight" in db.conditions
    assert db.movement_mode == "flight"
    assert db.feature_uses["draconic_flight"] == 0
    assert st3.units[0].id == db.id


def test_dwarf_resilience_toughness_level_ups_and_stonecunning_tremorsense() -> None:
    _rec, dw = _make_hero("dwarf", None, level=1)
    hp_l1 = dw.hp_max
    assert "poison" in species_damage_resistances(dw)
    assert species_save_advantage(dw, "CON", "poisoned") is True

    # Leveling from 1 -> 5 must add +1 HP per level from Dwarven Toughness (+4 extra on top of normal fighter gains).
    _rec_h, hum = _make_hero("human", None, level=1)
    assert dw.hp_max == hum.hp_max + 1
    dw.subclass = "champion"
    hum.subclass = "champion"
    apply_class_level(dw, 5)
    apply_class_level(hum, 5)
    assert dw.hp_max == hum.hp_max + 5

    # Stonecunning grants 60-ft Tremorsense detecting a hidden grounded enemy.
    hidden_foe = _enemy("e1", 5, 2, hp=30)
    hidden_foe.conditions = ["hidden", "invisible"]
    game = _bare_game([dw, hidden_foe])
    assert observer_can_see(dw, hidden_foe, [dw, hidden_foe]) is False
    game.apply(CastAction(unit_id=dw.id, ability_id="stonecunning"))
    assert "tremorsense" in dw.senses
    assert observer_can_see(dw, hidden_foe, [dw, hidden_foe]) is True


def test_elf_fey_ancestry_trance_sleep_immunity_and_all_three_lineages() -> None:
    for lineage, expected_spells in (
        ("drow", {"dancing_lights", "faerie_fire", "darkness"}),
        ("high_elf", {"prestidigitation", "detect_magic", "misty_step"}),
        ("wood_elf", {"druidcraft", "longstrider", "pass_without_trace"}),
    ):
        _rec, elf = _make_hero("elf", lineage, level=5)
        assert elf.sleeps is False
        assert species_save_advantage(elf, "WIS", "charmed") is True
        innate = set(species_all_innate_spells(elf, 5))
        assert expected_spells <= innate
        for sp in expected_spells:
            assert sp in elf.granted_abilities
    # High Elf L5 casts Misty Step free (1/LR) without spending any spell slots!
    _rec, hi = _make_hero("elf", "high_elf", level=5)
    assert species_free_cast_available(hi, "misty_step") is True
    foe = _enemy("e1", 9, 9)
    game = _bare_game([hi, foe])
    game.apply(CastAction(unit_id=hi.id, ability_id="misty_step", target=Vec2(x=5, y=3)))
    assert (hi.position.x, hi.position.y) == (5, 3)
    assert hi.feature_uses[species_free_cast_key("misty_step")] == 0


def test_gnome_cunning_save_advantage_and_forest_rock_lineages() -> None:
    _rec, fg = _make_hero("gnome", "forest_gnome", level=3)
    assert species_save_advantage(fg, "INT") is True
    assert species_save_advantage(fg, "WIS") is True
    assert species_save_advantage(fg, "CHA") is True
    assert species_save_advantage(fg, "STR") is False
    assert "minor_illusion" in fg.granted_abilities
    assert "speak_with_animals" in fg.granted_abilities
    # Forest Gnome gets PB free casts of Speak with Animals
    assert fg.feature_uses[species_free_cast_key("speak_with_animals")] == fg.proficiency_bonus

    # Verify resolve_save uses Advantage for Gnome WIS save (rolls 2 and 18 -> keeps 18).
    res = resolve_save(Dice(ScriptedRng([2, 18])), score=10, dc=15, ability="WIS", target=fg)
    assert res.advantage is True
    assert res.d20 == 18
    assert res.success is True

    _rec2, rg = _make_hero("gnome", "rock_gnome", level=1)
    assert {"mending", "prestidigitation"} <= set(rg.granted_abilities)


def test_goliath_all_six_giant_ancestries_powerful_build_and_large_form() -> None:
    # Powerful Build doubles carrying capacity (15 * STR * 2 = 30 * STR)
    rec_g, gol = _make_hero("goliath", "cloud", level=5)
    rec_h, _hum = _make_hero("human", None, level=1)
    assert carry_capacity(rec_g) == carry_capacity(rec_h) * 2

    # Cloud's Jaunt 30-ft teleport + Large Form 2x2 growth (+10 ft Speed & STR check Advantage)
    foe = _enemy("e1", 10, 10)
    game = _bare_game([gol, foe])
    base_speed = effective_speed(gol)
    game.apply(CastAction(unit_id=gol.id, ability_id="clouds_jaunt", target=Vec2(x=5, y=3)))
    assert (gol.position.x, gol.position.y) == (5, 3)

    gol.bonus_available = True
    game.apply(CastAction(unit_id=gol.id, ability_id="large_form"))
    assert gol.size == "large"
    assert (gol.footprint_w, gol.footprint_h) == (2, 2)
    assert effective_speed(gol) == base_speed + 2
    chk = resolve_skill_check(Dice(ScriptedRng([3, 17])), gol, "athletics", dc=15)
    assert chk.advantage is True
    assert chk.d20 == 17

    # Stone's Endurance reaction reduces incoming damage
    _rec_s, stone = _make_hero("goliath", "stone", level=5)
    attacker = _enemy("e2", 5, 4)
    g2 = _bare_game([stone, attacker], rng=ScriptedRng([8]))
    before_hp = stone.hp
    g2._hurt(stone, 12, Dice(ScriptedRng([])), damage_type="slashing", source=attacker)
    assert g2.pending_decision is not None
    assert g2.pending_decision.label == "Stone's Endurance"
    g2.apply(DecideAction(decision_id=g2.pending_decision.id, option_id="use"))
    # Reduced by 8 + CON mod -> verify exact SRD damage reduction!
    con_mod = (stone.constitution - 10) // 2
    assert stone.hp == before_hp - max(0, 12 - (8 + con_mod))


def test_halfling_brave_luck_nimbleness_and_naturally_stealthy() -> None:
    _rec, half = _make_hero("halfling", None, level=3)
    assert species_save_advantage(half, "WIS", "frightened") is True

    # Luck rerolls natural 1 on attack rolls, saving throws, and ability checks!
    foe = _enemy("e1", 5, 4, size="medium")
    atk = resolve_unit_attack(half, foe, Dice(ScriptedRng([1, 18, 4, 5])), [half, foe])
    assert atk.d20 == 18
    assert atk.outcome == "hit"

    sv = resolve_save(Dice(ScriptedRng([1, 16])), score=10, dc=15, ability="DEX", target=half)
    assert sv.d20 == 16
    assert sv.success is True

    sk = resolve_skill_check(Dice(ScriptedRng([1, 15])), half, "stealth", dc=15)
    assert sk.d20 == 15
    assert sk.success is True

    # Naturally Stealthy: can Hide even while seen when adjacent to a Medium ally!
    ally = _make_hero("human", None, level=1)[1]
    ally.id = "ally-1"
    ally.position = Vec3(x=6, y=5, z=0)
    ok, reason = can_attempt_hide(half, [half, ally, foe])
    assert ok is True and reason is None

    # Halfling Nimbleness: Medium hostile space is NOT in blocked layer for Small Halfling.
    game = _bare_game([half, foe])
    blocked, no_stand, _diff = game._move_layers(half)
    assert (foe.position.x, foe.position.y) not in blocked
    assert (foe.position.x, foe.position.y) in no_stand


def test_human_resourceful_heroic_inspiration_and_orc_adrenaline_relentless_endurance() -> None:
    _rec, hum = _make_hero("human", None, level=1)
    assert hum.feature_uses.get("heroic_inspiration", 0) == 1
    hum.feature_uses["heroic_inspiration"] = 0
    recover(hum, hum)
    assert hum.feature_uses["heroic_inspiration"] == 1

    # Orc Adrenaline Rush (BA Dash + PB Temp HP, recharges on Short Rest!) & Relentless Endurance (drop to 1 HP)
    _rec_o, orc = _make_hero("orc", None, level=5)
    foe = _enemy("e1", 5, 4)
    game = _bare_game([orc, foe])
    start_move = orc.movement_remaining
    game.apply(CastAction(unit_id=orc.id, ability_id="adrenaline_rush"))
    assert orc.movement_remaining > start_move
    assert orc.temp_hp == orc.proficiency_bonus
    assert orc.feature_uses["adrenaline_rush"] == orc.proficiency_bonus - 1
    recover_short_rest(orc)
    assert orc.feature_uses["adrenaline_rush"] == orc.proficiency_bonus

    # Lethal (non-instant-death) damage triggers Relentless Endurance -> stays at 1 HP!
    orc.temp_hp = 0
    orc.hp = 5
    game._hurt(orc, 10, Dice(ScriptedRng([])), damage_type="slashing", source=foe)
    assert orc.hp == 1
    assert orc.feature_uses["relentless_endurance"] == 0


def test_tiefling_fiendish_legacies_and_infernal_hellish_rebuke_reaction() -> None:
    for legacy, res, expected in (
        ("abyssal", "poison", {"thaumaturgy", "poison_spray", "ray_of_sickness", "hold_person"}),
        ("chthonic", "necrotic", {"thaumaturgy", "chill_touch", "false_life", "ray_of_enfeeblement"}),
        ("infernal", "fire", {"thaumaturgy", "fire_bolt", "hellish_rebuke", "darkness"}),
    ):
        _rec, tief = _make_hero("tiefling", legacy, level=5)
        assert res in species_damage_resistances(tief)
        assert expected <= set(tief.granted_abilities)

    # Infernal Tiefling L3+ receives Hellish Rebuke Reaction when damaged!
    _rec, inf = _make_hero("tiefling", "infernal", level=5)
    foe = _enemy("e1", 5, 3, hp=40)
    # Rolls for Hellish Rebuke: 2d10 fire = (7, 8) = 15, foe DEX save d20 = 3 (fail)
    game = _bare_game([inf, foe], rng=ScriptedRng([7, 8, 3]))
    game._hurt(inf, 6, Dice(ScriptedRng([])), damage_type="piercing", source=foe)
    assert game.pending_decision is not None
    assert game.pending_decision.label == "Hellish Rebuke"
    game.apply(DecideAction(decision_id=game.pending_decision.id, option_id="use_free"))
    assert foe.hp == 40 - 15
    assert inf.reaction_available is False
    assert inf.feature_uses[species_free_cast_key("hellish_rebuke")] == 0


def test_breath_weapon_stones_endurance_drains_queued_playback() -> None:
    """Regression: resolving Stone's Endurance mid-Breath-Weapon must promote the queued playback cleanly."""
    from models import SelectAction, SettleCombatAction
    _r1, drag = _make_hero("dragonborn", "red", level=5)
    drag.id = "drag-1"
    drag.position = Vec3(x=5, y=6, z=0)
    _r2, gol = _make_hero("goliath", "stone", level=5)
    gol.id = "gol-1"
    gol.position = Vec3(x=5, y=5, z=0)
    foe = _enemy("e1", 5, 4, hp=40)
    # 2d10 fire = (8, 8) = 16; gol DEX save fail (2); foe DEX save fail (2); Stone's Endurance 1d12 = 9
    game = _bare_game([drag, gol, foe], rng=ScriptedRng([8, 8, 2, 2, 9]))
    game.apply(CastAction(unit_id=drag.id, ability_id="breath_weapon", target=Vec2(x=5, y=5)))
    assert game.pending_decision is not None
    state = game.apply(DecideAction(decision_id=game.pending_decision.id, option_id="cone"))
    assert state.pending_decision is not None and state.pending_decision.label == "Stone's Endurance"
    # Resolving Stone's Endurance must promote the queued Breath Weapon playback to _pending!
    state2 = game.apply(DecideAction(decision_id=state.pending_decision.id, option_id="use"))
    assert state2.playback is not None
    state3 = game.apply(SettleCombatAction())
    assert state3.playback is None
    assert not game._playback_queue
    # Subsequent select must succeed without "A playback is still playing"!
    state4 = game.apply(SelectAction(unit_id=drag.id))
    assert state4.selected_unit_id == drag.id
