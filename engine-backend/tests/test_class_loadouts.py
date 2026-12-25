"""Choice-keyed class loadouts. Sandbox defaults stay the test kits."""

from __future__ import annotations

import pytest

from combat import apply_kind_stats
from game import GameSession, _hero
from models import CastAction, SelectAction, Unit, Vec3
from srd.abilities import MAGIC_MISSILE_ONE_TARGET_REASON, granted_ability_ids_for
from srd.dice import ScriptedRng
from srd.kits import (
    CLASS_SPECS,
    SANDBOX_WIZARD,
    compose_bar,
    sandbox_loadout,
)


def _bare(rolls: list[int] | None = None) -> GameSession:
    session = GameSession(rng=ScriptedRng(rolls or [10] * 80))
    session.show_deployment_zone = False
    session.deployment_zone = frozenset()
    session._reachable = {}
    session._pending = None
    session._playback_queue = []
    session.selected_unit_id = None
    session.active_side = "player"
    session.clear_combat_log()
    return session


def _goblin(unit_id: str, x: int, y: int) -> Unit:
    return apply_kind_stats(
        Unit(
            id=unit_id,
            name="Goblin spear",
            kind="goblin_spear",
            controller="ai",
            position=Vec3(x=x, y=y, z=0),
            facing="S",
        )
    )


def test_sandbox_wizard_fills_named_loadout() -> None:
    mage = _hero("mage-1", "Mage", "mage", (7, 12), "N")
    assert mage.loadout_id == "sandbox_wizard"
    assert mage.magic_missile_split is False
    assert tuple(mage.granted_abilities) == SANDBOX_WIZARD.bar
    assert granted_ability_ids_for(mage) == SANDBOX_WIZARD.bar
    session = _bare()
    session.units = {mage.id: mage}
    hud = session.apply(SelectAction(unit_id="mage-1"))
    mm = next(item for item in hud.combat_actions if item.id == "magic_missile")
    assert "one creature" in (mm.description or "").lower()
    fighter = _hero("fighter-1", "Fighter", "fighter", (6, 12), "N")
    assert fighter.fighting_style == "defense"
    assert fighter.armor_class == 17
    cleric = _hero("cleric-1", "Cleric", "cleric", (8, 12), "N")
    assert cleric.divine_order == "protector"
    druid = _hero("druid-1", "Druid", "cleric", (5, 12), "N", class_kit="druid")
    assert druid.primal_order == "warden"
    assert druid.loadout_id == "sandbox_druid_warden"


def test_creator_can_swap_prepared_list_without_new_combat() -> None:
    session = _bare()
    mage = _hero("mage-1", "Mage", "mage", (7, 12), "N")
    mage.granted_abilities = ["fire_bolt", "detect_magic", "mage_armor"]
    session.units = {mage.id: mage}
    state = session.apply(SelectAction(unit_id="mage-1"))
    spells = [item.id for item in state.combat_actions if item.group == "spell"]
    assert spells == ["fire_bolt", "detect_magic", "mage_armor"]
    detect = next(item for item in state.combat_actions if item.id == "detect_magic")
    assert detect.enabled is False


def test_magician_primal_order_survives_sheet_apply() -> None:
    druid = apply_kind_stats(
        Unit(
            id="druid-1",
            name="Druid",
            kind="cleric",
            class_kit="druid",
            primal_order="magician",
            controller="player",
            position=Vec3(x=5, y=12, z=0),
            facing="N",
        )
    )
    assert druid.primal_order == "magician"
    assert sandbox_loadout("druid") is not None
    assert sandbox_loadout("druid").primal_order == "warden"
    assert CLASS_SPECS["druid"].primal_orders == ("warden", "magician")


def test_magic_missile_split_requires_flag() -> None:
    session = _bare([1, 1, 1])
    mage = _hero("mage-1", "Mage", "mage", (7, 12), "N")
    a = _goblin("spear-1", 7, 8)
    b = _goblin("club-1", 8, 8)
    session.units = {mage.id: mage, a.id: a, b.id: b}
    session.apply(SelectAction(unit_id="mage-1"))
    with pytest.raises(ValueError, match=MAGIC_MISSILE_ONE_TARGET_REASON):
        session.apply(
            CastAction(
                unit_id="mage-1",
                ability_id="magic_missile",
                target_ids=["spear-1", "club-1"],
            )
        )
    assert mage.spell_slots_1 == 2


def test_magic_missile_split_round_robin_when_flagged() -> None:
    """Spell Descriptions → Magic Missile, rules/SRD_CC_v5.2.pdf."""
    session = _bare([2, 3, 4])
    mage = _hero("mage-1", "Mage", "mage", (7, 12), "N")
    mage.magic_missile_split = True
    a = _goblin("spear-1", 7, 8)
    b = _goblin("club-1", 8, 8)
    session.units = {mage.id: mage, a.id: a, b.id: b}
    session.apply(SelectAction(unit_id="mage-1"))
    session.apply(
        CastAction(
            unit_id="mage-1",
            ability_id="magic_missile",
            target_ids=["spear-1", "club-1"],
        )
    )
    # 2 darts on first (2+1 + 3+1 = 7), 1 dart on second (4+1 = 5).
    assert a.hp == a.hp_max - 7
    assert b.hp == b.hp_max - 5
    assert mage.spell_slots_1 == 1


def test_archery_style_does_not_keep_defense_ac() -> None:
    """Feats → Defense vs Archery, rules/SRD_CC_v5.2.pdf. Sheet AC is Chain Mail 16."""
    defense = _hero("fighter-1", "Fighter", "fighter", (6, 12), "N")
    assert defense.fighting_style == "defense"
    assert defense.armor_class == 17
    archery = apply_kind_stats(
        Unit(
            id="fighter-2",
            name="Archer",
            kind="fighter",
            fighting_style="archery",
            controller="player",
            position=Vec3(x=6, y=12, z=0),
            facing="N",
        )
    )
    assert archery.fighting_style == "archery"
    assert archery.armor_class == 16
    assert CLASS_SPECS["fighter"].fighting_styles_live == (
        "archery",
        "defense",
        "great_weapon_fighting",
        "two_weapon_fighting",
    )
    assert CLASS_SPECS["fighter"].fighting_styles_unwired == ()
    assert "protection" not in CLASS_SPECS["fighter"].fighting_styles_unwired
    assert CLASS_SPECS["paladin"].fighting_style_extras == ("blessed_warrior",)
    assert CLASS_SPECS["ranger"].fighting_style_extras == ("druidic_warrior",)


def test_compose_bar_dedupes_for_future_creator() -> None:
    bar = compose_bar(
        cantrips=("fire_bolt", "light"),
        prepared=("mage_armor", "magic_missile"),
        always_prepared=("magic_missile",),
        features=("arcane_recovery",),
    )
    assert bar == (
        "fire_bolt",
        "light",
        "mage_armor",
        "magic_missile",
        "arcane_recovery",
    )
