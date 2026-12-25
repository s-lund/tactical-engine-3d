"""Hide, Invisible, Search. Rules Glossary, rules/SRD_CC_v5.2.pdf."""

from __future__ import annotations

from combat import apply_kind_stats, hit_chance
from game import GameSession, _hero, _scenery_prop
from models import (
    CastAction,
    HideAction,
    SearchAction,
    SelectAction,
    Unit,
    Vec3,
)
from srd.abilities import legal_targets, get_ability
from srd.dice import ScriptedRng
from srd.hide import can_attempt_hide, concealed_from_player, has_hide_condition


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


def _tree(x: int, y: int) -> Unit:
    return _scenery_prop("pine-1", "Pine", "pine_tree", (x, y))


def test_hide_refused_when_enemy_has_los() -> None:
    session = _bare()
    rogue = _hero("rogue-1", "Elf Rogue", "elf_rogue", (7, 10), "N")
    goblin = _goblin("spear-1", 7, 6)
    session.units = {rogue.id: rogue, goblin.id: goblin}
    ok, reason = can_attempt_hide(rogue, session.units.values())
    assert ok is False
    assert reason is not None
    assert "see" in reason.lower()


def test_hide_dc_15_grants_invisible() -> None:
    session = _bare([20])
    rogue = _hero("rogue-1", "Elf Rogue", "elf_rogue", (7, 10), "N")
    pine = _tree(7, 8)
    goblin = _goblin("spear-1", 7, 6)
    session.units = {rogue.id: rogue, pine.id: pine, goblin.id: goblin}
    session.apply(SelectAction(unit_id="rogue-1"))
    session.apply(HideAction(unit_id="rogue-1"))
    assert has_hide_condition(rogue)
    assert "invisible" in rogue.conditions
    assert rogue.stealth_dc == 20 + 7
    assert rogue.action_available is False


def test_hide_failure_does_not_grant_invisible() -> None:
    session = _bare([1])
    rogue = _hero("rogue-1", "Elf Rogue", "elf_rogue", (7, 10), "N")
    pine = _tree(7, 8)
    goblin = _goblin("spear-1", 7, 6)
    session.units = {rogue.id: rogue, pine.id: pine, goblin.id: goblin}
    session.apply(SelectAction(unit_id="rogue-1"))
    session.apply(HideAction(unit_id="rogue-1"))
    assert has_hide_condition(rogue) is False
    assert rogue.action_available is False


def test_fire_bolt_breaks_hide() -> None:
    session = _bare([12, 12, 8, 8, 8, 8])
    mage = _hero("mage-1", "Mage", "mage", (7, 10), "N")
    goblin = _goblin("spear-1", 7, 8)
    session.units = {mage.id: mage, goblin.id: goblin}
    from srd.hide import apply_hide_success

    apply_hide_success(mage, 20)
    session.apply(SelectAction(unit_id="mage-1"))
    session.apply(
        CastAction(
            unit_id="mage-1",
            ability_id="fire_bolt",
            target_id="spear-1",
        )
    )
    assert has_hide_condition(mage) is False


def test_thaumaturgy_breaks_hide() -> None:
    session = _bare([20])
    cleric = _hero("cleric-1", "Cleric", "cleric", (7, 10), "N")
    pine = _tree(7, 8)
    goblin = _goblin("spear-1", 7, 6)
    session.units = {cleric.id: cleric, pine.id: pine, goblin.id: goblin}
    session.apply(SelectAction(unit_id="cleric-1"))
    session.apply(HideAction(unit_id="cleric-1"))
    assert has_hide_condition(cleric)
    cleric.action_available = True
    session.apply(CastAction(unit_id="cleric-1", ability_id="thaumaturgy"))
    assert has_hide_condition(cleric) is False


def test_search_finds_hidden() -> None:
    session = _bare([20])
    fighter = _hero("fighter-1", "Fighter", "fighter", (8, 12), "N")
    pine = _tree(7, 8)
    goblin = _goblin("spear-1", 7, 6)
    session.units = {fighter.id: fighter, pine.id: pine, goblin.id: goblin}
    from srd.hide import apply_hide_success

    apply_hide_success(goblin, 15)
    session.apply(SelectAction(unit_id="fighter-1"))
    session.apply(SearchAction(unit_id="fighter-1"))
    assert fighter.id in goblin.revealed_to


def test_passive_perception_finds_when_los() -> None:
    session = _bare()
    fighter = _hero("fighter-1", "Fighter", "fighter", (8, 10), "N")
    goblin = _goblin("spear-1", 8, 6)
    session.units = {fighter.id: fighter, goblin.id: goblin}
    from srd.hide import apply_hide_success

    apply_hide_success(goblin, 10)
    assert fighter.id not in goblin.revealed_to
    session._notice_hidden_units()
    assert fighter.id in goblin.revealed_to


def test_concealed_from_player_until_found() -> None:
    session = _bare()
    rogue = _hero("rogue-1", "Elf Rogue", "elf_rogue", (7, 10), "N")
    pine = _tree(7, 8)
    goblin = _goblin("spear-1", 7, 6)
    session.units = {rogue.id: rogue, pine.id: pine, goblin.id: goblin}
    from srd.hide import apply_hide_success

    apply_hide_success(goblin, 1)
    state = session.to_state()
    viewed = next(unit for unit in state.units if unit.id == "spear-1")
    assert viewed.concealed is True
    assert concealed_from_player(goblin, session.units.values()) is True


def test_sacred_flame_drops_unseen_target() -> None:
    session = _bare()
    cleric = _hero("cleric-1", "Cleric", "cleric", (7, 10), "N")
    pine = _tree(7, 8)
    goblin = _goblin("spear-1", 7, 6)
    session.units = {cleric.id: cleric, pine.id: pine, goblin.id: goblin}
    from srd.hide import apply_hide_success

    apply_hide_success(goblin, 20)
    ability = get_ability("sacred_flame")
    targets = legal_targets(cleric, ability, session.units.values())
    assert [unit.id for unit in targets] == []


def test_attacks_against_hidden_have_disadvantage() -> None:
    fighter = _hero("fighter-1", "Fighter", "fighter", (7, 10), "N")
    pine = _tree(7, 8)
    goblin = _goblin("spear-1", 7, 6)
    visible = goblin.model_copy(
        update={"conditions": [], "stealth_dc": None, "revealed_to": []}
    )
    from srd.hide import apply_hide_success

    apply_hide_success(goblin, 20)
    roster_hidden = [fighter, pine, goblin]
    roster_visible = [fighter, pine, visible]
    hidden_chance = hit_chance(fighter, goblin, roster_hidden)
    visible_chance = hit_chance(fighter, visible, roster_visible)
    assert hidden_chance < visible_chance


def test_place_hide_demo_conceals_goblin() -> None:
    session = GameSession(rng=ScriptedRng([10] * 40))
    session.reset()
    session.place_hide_demo()
    state = session.to_state()
    goblin = next(unit for unit in state.units if unit.id == "spear-1")
    assert goblin.concealed is True
    hide = next(item for item in state.combat_actions if item.id == "hide")
    search = next(item for item in state.combat_actions if item.id == "search")
    assert search.enabled is True
    assert hide.id == "hide"
