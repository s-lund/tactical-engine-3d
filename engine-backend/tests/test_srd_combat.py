from __future__ import annotations

from combat import apply_kind_stats, hit_chance
from game import GameSession, _hero
from models import AttackAction, SelectAction, SettleCombatAction, Unit, Vec3
from srd.attack import estimated_hit_chance, resolve_attack
from srd.dice import Dice, ScriptedRng, ability_modifier
from srd.sheets import SHEETS, apply_sheet


def _bare_session(rolls: list[int] | None = None) -> GameSession:
    session = GameSession(rng=ScriptedRng(rolls or [10, 4, 4, 4, 4]))
    session.show_deployment_zone = False
    session.deployment_zone = frozenset()
    session._reachable = {}
    session._pending = None
    session._playback_queue = []
    session.selected_unit_id = None
    session.active_side = "player"
    return session


def _goblin(unit_id: str, kind: str, x: int, y: int) -> Unit:
    return apply_kind_stats(
        Unit(
            id=unit_id,
            name=unit_id,
            kind=kind,  # type: ignore[arg-type]
            controller="ai",
            position=Vec3(x=x, y=y, z=0),
            facing="S",
        )
    )


def test_ability_modifiers_match_srd_table() -> None:
    assert ability_modifier(1) == -5
    assert ability_modifier(8) == -1
    assert ability_modifier(10) == 0
    assert ability_modifier(15) == 2
    assert ability_modifier(17) == 3
    assert ability_modifier(20) == 5


def test_nat_20_hits_high_ac_and_doubles_dice() -> None:
    result = resolve_attack(
        Dice(ScriptedRng([20, 2, 3])),
        attack_bonus=0,
        target_ac=30,
        damage_dice=1,
        damage_die=6,
        damage_modifier=4,
    )
    assert result.outcome == "hit"
    assert result.critical is True
    assert result.damage == 2 + 3 + 4


def test_nat_1_misses_low_ac() -> None:
    result = resolve_attack(
        Dice(ScriptedRng([1])),
        attack_bonus=20,
        target_ac=5,
        damage_dice=1,
        damage_die=6,
        damage_modifier=4,
    )
    assert result.outcome == "miss"
    assert result.critical is False
    assert result.damage == 0


def test_total_equal_ac_hits_one_below_misses() -> None:
    hit = resolve_attack(
        Dice(ScriptedRng([10, 3])),
        attack_bonus=5,
        target_ac=15,
        damage_dice=1,
        damage_die=6,
        damage_modifier=0,
    )
    miss = resolve_attack(
        Dice(ScriptedRng([9])),
        attack_bonus=5,
        target_ac=15,
        damage_dice=1,
        damage_die=6,
        damage_modifier=0,
    )
    assert hit.outcome == "hit"
    assert hit.damage == 3
    assert miss.outcome == "miss"


def test_hit_chance_counts_nat_20_and_nat_1() -> None:
    # +5 vs AC 15: faces 10–20 hit except 1 is already miss. 10–19 = 10 faces + nat 20
    # already in 10–20 → 11 faces = 55%.
    assert estimated_hit_chance(5, 15) == 55
    assert estimated_hit_chance(0, 30) == 5  # only nat 20
    assert estimated_hit_chance(20, 1) == 95  # everything but nat 1


def test_advantage_disadvantage_probability_and_cancellation() -> None:
    """SRD 5.2 Playing the Game → Advantage/Disadvantage."""
    assert estimated_hit_chance(5, 15, disadvantage=True) == 30
    assert estimated_hit_chance(5, 15, advantage=True) == 80
    assert (
        estimated_hit_chance(5, 15, advantage=True, disadvantage=True)
        == estimated_hit_chance(5, 15)
    )


def test_advantage_and_disadvantage_cancel_to_one_roll() -> None:
    """SRD 5.2 Playing the Game → Advantage/Disadvantage."""
    result = resolve_attack(
        Dice(ScriptedRng([15, 6])),
        attack_bonus=0,
        target_ac=15,
        damage_dice=1,
        damage_die=6,
        damage_modifier=0,
        advantage=True,
        disadvantage=True,
    )
    assert result.d20 == 15
    assert result.d20_other is None
    assert result.outcome == "hit"
    assert result.damage == 6
    assert result.disadvantage is False
    assert result.advantage is False


def test_disadvantage_keeps_lower_face_and_records_the_other() -> None:
    """SRD 5.2 Playing the Game → Advantage/Disadvantage."""
    result = resolve_attack(
        Dice(ScriptedRng([18, 10, 4])),
        attack_bonus=5,
        target_ac=12,
        damage_dice=1,
        damage_die=10,
        damage_modifier=0,
        disadvantage=True,
    )
    assert result.d20 == 10
    assert result.d20_other == 18
    assert result.d20_total == 15
    assert result.disadvantage is True
    assert result.advantage is False
    assert result.outcome == "hit"


def test_disadvantage_kept_natural_20_is_still_a_critical_hit() -> None:
    """SRD 5.2 Playing the Game → Advantage/Disadvantage and Critical Hits."""
    result = resolve_attack(
        Dice(ScriptedRng([20, 20, 2, 3])),
        attack_bonus=0,
        target_ac=30,
        damage_dice=1,
        damage_die=6,
        damage_modifier=4,
        disadvantage=True,
    )
    assert result.d20 == 20
    assert result.d20_other == 20
    assert result.d20_total == 20
    assert result.outcome == "hit"
    assert result.critical is True
    assert result.disadvantage is True
    assert result.advantage is False
    assert result.damage == 2 + 3 + 4


def test_fighter_sheet_matches_locked_pregen() -> None:
    unit = apply_sheet(
        Unit(
            id="fighter-1",
            name="Fighter",
            kind="fighter",
            controller="player",
            position=Vec3(x=0, y=0, z=0),
        )
    )
    sheet = SHEETS["fighter"]
    assert unit.strength == 17
    assert unit.constitution == 14
    assert unit.armor_class == 17
    assert unit.hp_max == 12
    assert unit.attack_name == "Greatsword"
    assert unit.attack_bonus == 5
    assert unit.damage_dice == 2
    assert unit.damage_die == 6
    assert unit.damage_modifier == 3
    assert unit.movement_max == 6.0
    assert unit.action_available is True
    assert sheet.speed_feet == 30


def test_wizard_fire_bolt_and_cleric_mace() -> None:
    mage = apply_sheet(
        Unit(
            id="mage-1",
            name="Mage",
            kind="mage",
            controller="player",
            position=Vec3(x=0, y=0, z=0),
        )
    )
    cleric = apply_sheet(
        Unit(
            id="cleric-1",
            name="Cleric",
            kind="cleric",
            controller="player",
            position=Vec3(x=0, y=0, z=0),
        )
    )
    assert mage.attack_name == "Fire Bolt"
    assert mage.intelligence == 17
    assert mage.armor_class == 11
    assert mage.hp_max == 8
    assert mage.range_feet == 120
    assert mage.projectile_asset == "fire_bolt"
    assert cleric.attack_name == "Mace"
    assert cleric.wisdom == 17
    assert cleric.armor_class == 14
    assert cleric.hp_max == 10


def test_bandit_short_sword_uses_srd_bandit_body() -> None:
    unit = apply_sheet(
        Unit(
            id="bandit-1",
            name="Bandit",
            kind="bandit_short_sword",
            controller="ai",
            position=Vec3(x=5, y=5, z=0),
            facing="S",
        )
    )
    sheet = SHEETS["bandit_short_sword"]
    assert unit.armor_class == 12
    assert unit.hp_max == 11
    assert unit.attack_name == "Shortsword"
    assert unit.attack_bonus == 3
    assert unit.damage_dice == 1
    assert unit.damage_die == 6
    assert unit.damage_modifier == 1
    assert unit.damage_type == "piercing"
    assert unit.weapon_properties == ["finesse", "light"]
    assert sheet.dexterity == 12
    assert sheet.speed_feet == 30


def test_elf_rogue_sheet_matches_wood_elf_criminal() -> None:
    """Classes → Rogue, Character Origins → Elf, Character Backgrounds → Criminal."""
    from srd.classes import ROGUE
    from srd.species import ELF_WOOD

    unit = apply_sheet(
        Unit(
            id="rogue-1",
            name="Elf Rogue",
            kind="elf_rogue",
            controller="player",
            position=Vec3(x=0, y=0, z=0),
        )
    )
    assert unit.strength == 12
    assert unit.dexterity == 17
    assert unit.constitution == 14
    assert unit.intelligence == 14
    assert unit.armor_class == 14
    assert unit.hp_max == 10
    assert unit.attack_name == "Dagger"
    assert unit.attack_bonus == 5
    assert unit.damage_dice == 1
    assert unit.damage_die == 4
    assert unit.damage_modifier == 3
    assert unit.weapon_properties == ["finesse", "light"]
    assert unit.class_level == 1
    assert unit.speed_feet == ELF_WOOD.speed_feet == 35
    assert unit.movement_max == 7.0
    assert unit.size == "medium"
    assert ROGUE.standard_array == (12, 15, 13, 14, 10, 8)



def test_goblin_shaman_is_warrior_body_with_wisdom_and_starry_wisp() -> None:
    shaman = _goblin("shaman-1", "goblin_shaman", 0, 0)
    warrior = _goblin("spear-1", "goblin_spear", 0, 0)
    assert shaman.dexterity == warrior.dexterity == 15
    assert shaman.hp_max == warrior.hp_max == 10
    assert shaman.wisdom == 14
    assert warrior.wisdom == 8
    assert shaman.armor_class == 13
    assert warrior.armor_class == 15
    assert shaman.attack_name == "Starry Wisp"
    assert shaman.range_feet == 60
    assert shaman.attack_bonus == 4


def test_attack_consumes_the_action_not_speed() -> None:
    session = _bare_session([1])
    fighter = _hero("fighter-1", "Fighter", "fighter", (5, 5), "N")
    goblin = _goblin("spear-1", "goblin_spear", 5, 4)
    start_mp = fighter.movement_remaining
    session.units = {fighter.id: fighter, goblin.id: goblin}
    session.apply(SelectAction(unit_id="fighter-1"))
    attacked = session.apply(AttackAction(unit_id="fighter-1", target_id="spear-1"))
    playback = attacked.playback
    assert playback is not None and playback.kind == "combat"
    assert playback.d20 == 1
    assert playback.outcome == "miss"
    assert fighter.action_available is False
    assert fighter.movement_remaining == start_mp
    session.apply(SettleCombatAction())
    session.apply(SelectAction(unit_id="fighter-1"))
    try:
        session.apply(AttackAction(unit_id="fighter-1", target_id="spear-1"))
        raise AssertionError("second attack should fail without an Action")
    except ValueError as exc:
        assert "Cannot attack" in str(exc)


def test_hud_hit_chance_uses_d20_math() -> None:
    fighter = _hero("fighter-1", "Fighter", "fighter", (5, 5), "N")
    goblin = _goblin("spear-1", "goblin_spear", 5, 4)
    assert hit_chance(fighter, goblin) == estimated_hit_chance(5, 15)
