"""HUD presentation: effects list, ability descriptions, sneak preview.

Spell Descriptions and Classes → Rogue in rules/SRD_CC_v5.2.pdf.
"""

from __future__ import annotations

from combat import apply_kind_stats, effective_ac
from game import GameSession, _hero
from models import ArmAction, CastAction, SelectAction, SettleCombatAction, Unit, Vec3
from srd.abilities import DASH_DESCRIPTION
from srd.dice import ScriptedRng


def _bare(rolls: list[int] | None = None) -> GameSession:
    session = GameSession(rng=ScriptedRng(rolls or [10] * 40))
    session.show_deployment_zone = False
    session.deployment_zone = frozenset()
    session._reachable = {}
    session._pending = None
    session._playback_queue = []
    session.selected_unit_id = None
    session.active_side = "player"
    session.clear_combat_log()
    return session


def _goblin(unit_id: str, x: int, y: int, *, facing: str = "S") -> Unit:
    return apply_kind_stats(
        Unit(
            id=unit_id,
            name="Goblin spear",
            kind="goblin_spear",
            controller="ai",
            position=Vec3(x=x, y=y, z=0),
            facing=facing,  # type: ignore[arg-type]
        )
    )


def _effect_ids(unit: Unit) -> list[str]:
    return [item.id for item in unit.effects]


def test_shield_of_faith_lists_effect_on_target() -> None:
    """Spell Descriptions → Shield of Faith, rules/SRD_CC_v5.2.pdf."""
    session = _bare()
    cleric = _hero("cleric-1", "Cleric", "cleric", (8, 12), "N")
    session.units = {cleric.id: cleric}
    session.apply(SelectAction(unit_id="cleric-1"))
    session.apply(
        CastAction(
            unit_id="cleric-1",
            ability_id="shield_of_faith",
            target_id="cleric-1",
        )
    )
    state = session.apply(SettleCombatAction())
    viewed = next(item for item in state.units if item.id == "cleric-1")
    assert "shield_of_faith" in _effect_ids(viewed)
    sof = next(item for item in viewed.effects if item.id == "shield_of_faith")
    assert sof.label == "Shield of Faith"
    assert "+2 AC" in sof.detail
    assert sof.remaining_rounds == 100
    assert sof.icon == "shield_of_faith"
    assert effective_ac(cleric) == cleric.armor_class + 2
    assert "cleric-1" not in sof.detail
    assert "cleric-1" not in sof.label


def test_bless_lists_effect_on_targets() -> None:
    """Spell Descriptions → Bless, rules/SRD_CC_v5.2.pdf."""
    session = _bare()
    cleric = _hero("cleric-1", "Cleric", "cleric", (8, 12), "N")
    fighter = _hero("fighter-1", "Fighter", "fighter", (7, 12), "N")
    session.units = {cleric.id: cleric, fighter.id: fighter}
    session.apply(SelectAction(unit_id="cleric-1"))
    session.apply(
        CastAction(
            unit_id="cleric-1",
            ability_id="bless",
            target_ids=["fighter-1"],
            confirm=True,
        )
    )
    state = session.apply(SettleCombatAction())
    fighter_view = next(item for item in state.units if item.id == "fighter-1")
    cleric_view = next(item for item in state.units if item.id == "cleric-1")
    bless = next(item for item in fighter_view.effects if item.id == "bless")
    assert bless.label == "Bless"
    assert "1d4" in bless.detail
    assert bless.remaining_rounds == 10
    concentrating = next(
        item for item in cleric_view.effects if item.id == "bless"
    )
    assert concentrating.label.startswith("Concentrating")
    assert concentrating.remaining_rounds == 10


def test_sneak_flag_true_behind_false_in_front() -> None:
    """Classes → Rogue → Sneak Attack; sandbox flank/behind trigger."""
    session = _bare()
    rogue = _hero("rogue-1", "Elf Rogue", "elf_rogue", (5, 6), "N")
    behind = _goblin("spear-1", 5, 5, facing="N")
    front = _goblin("spear-2", 5, 7, facing="N")
    session.units = {rogue.id: rogue, behind.id: behind, front.id: front}
    session.apply(SelectAction(unit_id="rogue-1"))
    state = session.apply(ArmAction(unit_id="rogue-1", action_id="dagger"))
    by_id = {item.unit_id: item for item in state.attackable_unit_ids}
    assert by_id["spear-1"].sneak_applied is True
    assert any(item.id == "sneak_attack" for item in by_id["spear-1"].implicit_effects)
    assert by_id["spear-1"].implicit_effects[0].label == "Sneak Attack"
    assert by_id["spear-2"].sneak_applied is False
    assert by_id["spear-2"].implicit_effects == []


def test_sneak_flag_absent_until_weapon_armed() -> None:
    session = _bare()
    rogue = _hero("rogue-1", "Elf Rogue", "elf_rogue", (5, 6), "N")
    goblin = _goblin("spear-1", 5, 5, facing="N")
    session.units = {rogue.id: rogue, goblin.id: goblin}
    session.apply(SelectAction(unit_id="rogue-1"))
    state = session.to_state()
    first = next(item for item in state.attackable_unit_ids)
    assert first.sneak_applied is False
    assert first.implicit_effects == []


def test_combat_action_descriptions_present() -> None:
    """Spell Descriptions / Playing the Game → Actions / Equipment → Weapons."""
    session = _bare()
    cleric = _hero("cleric-1", "Cleric", "cleric", (8, 12), "N")
    mage = _hero("mage-1", "Mage", "mage", (7, 12), "N")
    session.units = {cleric.id: cleric, mage.id: mage}
    cleric_state = session.apply(SelectAction(unit_id="cleric-1"))
    by_id = {item.id: item for item in cleric_state.combat_actions}
    assert by_id["mace"].description == "Melee 1d6 Bludgeoning."
    assert "Sap" not in (by_id["mace"].description or "")
    assert by_id["dash"].description == DASH_DESCRIPTION
    assert "60 ft" in (by_id["sacred_flame"].description or "")
    assert "Dexterity" in (by_id["sacred_flame"].description or "")
    assert "Bonus Action" in (by_id["shield_of_faith"].description or "")
    assert "+2 AC" in (by_id["shield_of_faith"].description or "")
    assert "Concentration" in (by_id["bless"].description or "")
    assert "skill check" in (by_id["guidance"].description or "")
    mage_state = session.apply(SelectAction(unit_id="mage-1"))
    fire = next(item for item in mage_state.combat_actions if item.id == "fire_bolt")
    assert "ranged spell attack" in (fire.description or "").lower()
    assert "1d10" in (fire.description or "")
    assert "120" in (fire.description or "")


def test_dagger_description_is_finesse_not_sneak_button() -> None:
    session = _bare()
    rogue = _hero("rogue-1", "Elf Rogue", "elf_rogue", (5, 6), "N")
    session.units = {rogue.id: rogue}
    state = session.apply(SelectAction(unit_id="rogue-1"))
    dagger = next(item for item in state.combat_actions if item.id == "dagger")
    assert dagger.description == "Melee 1d4 Piercing. Finesse."
    assert all(item.id != "sneak_attack" for item in state.combat_actions)


def test_sneak_preview_demo_has_mixed_flags() -> None:
    session = GameSession(rng=ScriptedRng([10] * 40))
    session.reset()
    session.place_sneak_preview_demo()
    state = session.to_state()
    assert state.selected_unit_id == "rogue-1"
    assert state.armed_action_id == "dagger"
    flags = {item.unit_id: item.sneak_applied for item in state.attackable_unit_ids}
    assert True in flags.values()
    assert False in flags.values()
    rogue = next(item for item in state.units if item.id == "rogue-1")
    assert (rogue.position.x, rogue.position.y) != (7, 13)
