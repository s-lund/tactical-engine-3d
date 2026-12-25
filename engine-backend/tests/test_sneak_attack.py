"""Sneak Attack. SRD 5.2 Classes → Rogue → Level 1: Sneak Attack; Rogue Features.

The sandbox uses the defender's flank or rear arc alongside effective Advantage.
"""

from __future__ import annotations

from combat import apply_kind_stats
from game import GameSession, _hero
from models import AttackAction, SelectAction, SettleCombatAction, Unit, Vec3
from srd.dice import ScriptedRng
from srd.sneak import (
    evaluate_sneak,
    relative_arc,
    sneak_dice_count,
    weapon_allows_sneak,
)


def _bare(rolls: list[int]) -> GameSession:
    session = GameSession(rng=ScriptedRng(rolls))
    session.show_deployment_zone = False
    session.deployment_zone = frozenset()
    session._reachable = {}
    session._pending = None
    session._playback_queue = []
    session.selected_unit_id = None
    session.active_side = "player"
    session.clear_combat_log()
    return session


def _goblin(x: int, y: int, *, facing: str = "N") -> Unit:
    return apply_kind_stats(
        Unit(
            id="spear-1",
            name="Goblin spear",
            kind="goblin_spear",
            controller="ai",
            position=Vec3(x=x, y=y, z=0),
            facing=facing,  # type: ignore[arg-type]
        )
    )


def _strike(session: GameSession, rogue: Unit, goblin: Unit) -> None:
    session.units = {rogue.id: rogue, goblin.id: goblin}
    session.apply(SelectAction(unit_id="rogue-1"))
    session.apply(AttackAction(unit_id="rogue-1", target_id="spear-1"))


def test_sneak_dice_scale_on_odd_levels() -> None:
    """Rogue Features table: 1st=1d6, 2nd=1d6, 3rd=2d6, … 20th=10d6."""
    assert sneak_dice_count(1) == 1
    assert sneak_dice_count(2) == 1
    assert sneak_dice_count(3) == 2
    assert sneak_dice_count(5) == 3
    assert sneak_dice_count(20) == 10


def test_facing_arcs_match_eight_dir_ring() -> None:
    assert relative_arc("N", "N") == "front"
    assert relative_arc("N", "NE") == "front"
    assert relative_arc("N", "NW") == "front"
    assert relative_arc("N", "E") == "flank"
    assert relative_arc("N", "W") == "flank"
    assert relative_arc("N", "S") == "behind"
    assert relative_arc("N", "SE") == "behind"
    assert relative_arc("N", "SW") == "behind"
    assert relative_arc("NE", "SW") == "behind"
    assert relative_arc("NE", "NW") == "flank"


def test_dagger_is_finesse_weapon() -> None:
    rogue = _hero("rogue-1", "Elf Rogue", "elf_rogue", (5, 6), "N")
    fighter = _hero("fighter-1", "Fighter", "fighter", (5, 6), "N")
    mage = _hero("mage-1", "Mage", "mage", (5, 6), "N")
    assert weapon_allows_sneak(rogue) is True
    assert weapon_allows_sneak(fighter) is False
    assert weapon_allows_sneak(mage) is False


def test_sneak_also_triggers_on_advantage() -> None:
    """PDF Advantage clause is additive to the sandbox flank/behind trigger."""
    rogue = _hero("rogue-1", "Elf Rogue", "elf_rogue", (5, 4), "S")
    goblin = _goblin(5, 5, facing="N")
    from_front = evaluate_sneak(
        rogue,
        goblin,
        defender_facing=goblin.facing,
        already_used=False,
    )
    assert from_front.applied is False
    with_adv = evaluate_sneak(
        rogue,
        goblin,
        defender_facing=goblin.facing,
        already_used=False,
        advantage=True,
    )
    assert with_adv.applied is True
    assert with_adv.reason == "advantage"


def test_sneak_applies_from_behind() -> None:
    # d20 15 + 5 = 20 vs AC 15 hit; dagger 1d4=2 +3; sneak 1d6=4
    session = _bare([15, 2, 4])
    rogue = _hero("rogue-1", "Elf Rogue", "elf_rogue", (5, 6), "N")
    goblin = _goblin(5, 5, facing="N")
    start_hp = goblin.hp
    _strike(session, rogue, goblin)
    sneak = next(item for item in session.combat_log if item.kind == "sneak")
    assert sneak.sneak_applied is True
    assert sneak.sneak_reason == "behind"
    assert sneak.sneak_faces == [4]
    assert sneak.text == "Sneak Attack 1d6 = 4 (behind)"
    assert goblin.hp == start_hp - (2 + 3 + 4)


def test_sneak_applies_from_flank() -> None:
    session = _bare([15, 2, 5])
    rogue = _hero("rogue-1", "Elf Rogue", "elf_rogue", (6, 5), "W")
    goblin = _goblin(5, 5, facing="N")
    _strike(session, rogue, goblin)
    sneak = next(item for item in session.combat_log if item.kind == "sneak")
    assert sneak.sneak_applied is True
    assert sneak.sneak_reason == "flanking"
    assert sneak.sneak_faces == [5]


def test_sneak_does_not_apply_from_front() -> None:
    session = _bare([15, 2])
    rogue = _hero("rogue-1", "Elf Rogue", "elf_rogue", (5, 4), "S")
    goblin = _goblin(5, 5, facing="N")
    start_hp = goblin.hp
    _strike(session, rogue, goblin)
    sneak = next(item for item in session.combat_log if item.kind == "sneak")
    assert sneak.sneak_applied is False
    assert sneak.sneak_reason == "not flanking/behind"
    assert "not flanking/behind" in sneak.text
    assert goblin.hp == start_hp - (2 + 3)


def test_sneak_once_per_turn() -> None:
    session = _bare([15, 2, 4, 15, 3])
    rogue = _hero("rogue-1", "Elf Rogue", "elf_rogue", (5, 6), "N")
    goblin = _goblin(5, 5, facing="N")
    goblin.hp = 40
    goblin.hp_max = 40
    _strike(session, rogue, goblin)
    session.apply(SettleCombatAction())
    goblin.facing = "N"
    rogue.action_available = True
    session.apply(SelectAction(unit_id="rogue-1"))
    session.apply(AttackAction(unit_id="rogue-1", target_id="spear-1"))
    sneaks = [item for item in session.combat_log if item.kind == "sneak"]
    assert sneaks[0].sneak_applied is True
    assert sneaks[1].sneak_applied is False
    assert sneaks[1].sneak_reason == "already used this turn"


def test_sandbox_rogue_level_1_is_one_d6() -> None:
    rogue = _hero("rogue-1", "Elf Rogue", "elf_rogue", (5, 6), "N")
    goblin = _goblin(5, 5, facing="N")
    check = evaluate_sneak(
        rogue, goblin, defender_facing="N", already_used=False
    )
    assert rogue.class_level == 1
    assert sneak_dice_count(rogue.class_level) == 1
    assert check.applied is True
    assert check.dice_count == 1


def test_sneak_dice_follow_class_level() -> None:
    session = _bare([15, 2, 1, 2, 3])
    rogue = _hero("rogue-1", "Elf Rogue", "elf_rogue", (5, 6), "N")
    rogue.class_level = 5
    goblin = _goblin(5, 5, facing="N")
    _strike(session, rogue, goblin)
    sneak = next(item for item in session.combat_log if item.kind == "sneak")
    assert sneak.sneak_applied is True
    assert sneak.sneak_dice == 3
    assert sneak.sneak_faces == [1, 2, 3]
    assert sneak.text.startswith("Sneak Attack 3d6 = 1+2+3")


def test_sneak_requires_finesse_or_ranged_weapon() -> None:
    session = _bare([15, 2])
    rogue = _hero("rogue-1", "Elf Rogue", "elf_rogue", (5, 6), "N")
    rogue.weapon_properties = []
    goblin = _goblin(5, 5, facing="N")
    _strike(session, rogue, goblin)
    sneak = next(item for item in session.combat_log if item.kind == "sneak")
    assert sneak.sneak_applied is False
    assert sneak.sneak_reason == "needs Finesse or a ranged weapon"


def test_fighter_does_not_log_sneak() -> None:
    session = _bare([15, 4, 4, 1, 1])
    fighter = _hero("fighter-1", "Fighter", "fighter", (5, 6), "N")
    goblin = _goblin(5, 5, facing="N")
    session.units = {fighter.id: fighter, goblin.id: goblin}
    session.apply(SelectAction(unit_id="fighter-1"))
    session.apply(AttackAction(unit_id="fighter-1", target_id="spear-1"))
    assert all(item.kind != "sneak" for item in session.combat_log)


def test_critical_doubles_sneak_dice() -> None:
    """Playing the Game → Damage and Healing → Critical Hits."""
    session = _bare([20, 2, 3, 4, 5])
    rogue = _hero("rogue-1", "Elf Rogue", "elf_rogue", (5, 6), "N")
    goblin = _goblin(5, 5, facing="N")
    _strike(session, rogue, goblin)
    sneak = next(item for item in session.combat_log if item.kind == "sneak")
    assert sneak.sneak_applied is True
    assert sneak.sneak_faces == [4, 5]
    assert "2d6" in sneak.text
