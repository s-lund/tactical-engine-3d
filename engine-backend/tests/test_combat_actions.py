from __future__ import annotations

from game import GameSession, _hero
from models import AttackAction, DeselectAction, SelectAction, Unit, Vec3
from srd.sheets import apply_sheet


def _bare() -> GameSession:
    session = GameSession()
    session.show_deployment_zone = False
    session.deployment_zone = frozenset()
    session._reachable = {}
    session._pending = None
    session._playback_queue = []
    session.selected_unit_id = None
    session.active_side = "player"
    return session


def _enemy(unit_id: str, x: int, y: int) -> Unit:
    return apply_sheet(
        Unit(
            id=unit_id,
            name="Goblin spear",
            kind="goblin_spear",
            controller="ai",
            position=Vec3(x=x, y=y, z=0),
            facing="S",
        )
    )


def test_selected_fighter_emits_one_greatsword_attack() -> None:
    session = _bare()
    fighter = _hero("fighter-1", "Fighter", "fighter", (7, 12), "N")
    session.units = {fighter.id: fighter}
    state = session.apply(SelectAction(unit_id="fighter-1"))
    assert state.move_info is not None
    assert "Click a highlighted tile to walk" in state.move_info.label
    action = next(item for item in state.combat_actions if item.group == "attack")
    assert action.id == "greatsword"
    assert action.group == "attack"
    assert action.label == "Greatsword"
    assert action.enabled is True
    assert action.reason is None
    dash = next(item for item in state.combat_actions if item.group == "dash")
    assert dash.id == "dash"
    assert dash.label == "Dash"
    assert dash.enabled is True
    assert dash.reason is None


def test_spent_action_disables_attack_with_english_reason() -> None:
    session = _bare()
    fighter = _hero("fighter-1", "Fighter", "fighter", (7, 12), "N")
    fighter.action_available = False
    session.units = {fighter.id: fighter}
    state = session.apply(SelectAction(unit_id="fighter-1"))
    action = next(item for item in state.combat_actions if item.group == "attack")
    assert action.enabled is False
    assert action.reason == "You already used your Action this turn."
    dash = next(item for item in state.combat_actions if item.group == "dash")
    assert dash.enabled is False
    assert dash.reason == "You already used your Action this turn."


def test_deselect_clears_selection_and_bar_contract() -> None:
    session = _bare()
    fighter = _hero("fighter-1", "Fighter", "fighter", (7, 12), "N")
    session.units = {fighter.id: fighter}
    session.apply(SelectAction(unit_id="fighter-1"))
    state = session.apply(DeselectAction())
    assert state.selected_unit_id is None
    assert state.reachable_tiles == []
    assert state.move_info is None
    assert state.combat_actions == []


def test_wizard_fire_bolt_is_a_spell_not_an_attack() -> None:
    session = _bare()
    mage = _hero("mage-1", "Mage", "mage", (8, 12), "N")
    session.units = {mage.id: mage}
    state = session.apply(SelectAction(unit_id="mage-1"))
    attacks = [item for item in state.combat_actions if item.group == "attack"]
    spells = [item for item in state.combat_actions if item.group == "spell"]
    assert attacks == []
    assert spells[0].id == "fire_bolt"
    assert [item.id for item in spells] == [
        "fire_bolt",
        "light",
        "mage_hand",
        "mage_armor",
        "magic_missile",
        "sleep",
        "thunderwave",
    ]
    assert spells[0].label == "Fire Bolt"
    assert spells[0].icon == "fire_bolt"
    assert spells[0].group == "spell"


def test_attack_rejects_unknown_attack_id() -> None:
    session = _bare()
    fighter = _hero("fighter-1", "Fighter", "fighter", (5, 5), "N")
    goblin = _enemy("spear-1", 5, 4)
    session.units = {fighter.id: fighter, goblin.id: goblin}
    session.apply(SelectAction(unit_id="fighter-1"))
    try:
        session.apply(
            AttackAction(
                unit_id="fighter-1",
                target_id="spear-1",
                attack_id="fire_bolt",
            )
        )
        raise AssertionError("wrong attack_id should fail")
    except ValueError as exc:
        assert "not available" in str(exc)
