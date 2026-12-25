"""Guidance cantrip. Spell Descriptions → Guidance, rules/SRD_CC_v5.2.pdf."""

from __future__ import annotations

from game import GameSession, _hero
from models import CastAction, HideAction, SelectAction, SettleCombatAction, Unit, Vec3
from combat import apply_kind_stats
from srd.dice import ScriptedRng
from srd.hide import has_hide_condition


def _bare(rolls: list[int] | None = None) -> GameSession:
    session = GameSession(rng=ScriptedRng(rolls or [20] * 40))
    session.show_deployment_zone = False
    session.deployment_zone = frozenset()
    session._reachable = {}
    session._pending = None
    session._playback_queue = []
    session.selected_unit_id = None
    session.active_side = "player"
    session.clear_combat_log()
    return session


def _goblin(x: int, y: int) -> Unit:
    return apply_kind_stats(
        Unit(
            id="spear-1",
            name="Goblin spear",
            kind="goblin_spear",
            controller="ai",
            position=Vec3(x=x, y=y, z=0),
            facing="S",
        )
    )


def test_guidance_requires_skill() -> None:
    session = _bare()
    cleric = _hero("cleric-1", "Cleric", "cleric", (8, 12), "N")
    rogue = _hero("rogue-1", "Elf Rogue", "elf_rogue", (7, 12), "N")
    session.units = {cleric.id: cleric, rogue.id: rogue}
    session.apply(SelectAction(unit_id="cleric-1"))
    state = session.apply(
        CastAction(
            unit_id="cleric-1",
            ability_id="guidance",
            target_id="rogue-1",
        )
    )
    assert cleric.action_available is True
    assert "stealth" in state.skill_choices
    assert state.selected_target_ids == ["rogue-1"]


def test_guidance_adds_d4_to_hide() -> None:
    from game import _scenery_prop

    session = _bare([4, 10])
    cleric = _hero("cleric-1", "Cleric", "cleric", (8, 12), "N")
    rogue = _hero("rogue-1", "Elf Rogue", "elf_rogue", (8, 11), "N")
    pine = _scenery_prop("pine-1", "Pine", "pine_tree", (8, 8))
    goblin = _goblin(8, 6)
    session.units = {
        cleric.id: cleric,
        rogue.id: rogue,
        pine.id: pine,
        goblin.id: goblin,
    }
    session.apply(SelectAction(unit_id="cleric-1"))
    session.apply(
        CastAction(
            unit_id="cleric-1",
            ability_id="guidance",
            target_id="rogue-1",
            skill="stealth",
        )
    )
    session.apply(SettleCombatAction())
    session.apply(SelectAction(unit_id="rogue-1"))
    session.apply(HideAction(unit_id="rogue-1"))
    assert has_hide_condition(rogue)
    # d20 10 + stealth 7 + Guidance 4 = 21
    assert rogue.stealth_dc == 21
    texts = " ".join(entry.text for entry in session.combat_log)
    assert "Guidance" in texts
