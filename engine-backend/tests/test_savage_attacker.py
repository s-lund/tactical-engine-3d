"""Savage Attacker origin feat. Feats → Origin Feats, rules/SRD_CC_v5.2.pdf."""

from __future__ import annotations

from combat import apply_kind_stats
from game import GameSession, _hero
from models import AttackAction, SelectAction, SettleCombatAction, Unit, Vec3
from srd.dice import ScriptedRng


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


def test_savage_attacker_keeps_higher_weapon_dice() -> None:
    session = _bare([15, 1, 1, 6, 6])
    fighter = _hero("fighter-1", "Fighter", "fighter", (7, 10), "N")
    assert fighter.origin_feat == "savage_attacker"
    goblin = apply_kind_stats(
        Unit(
            id="spear-1",
            name="Goblin spear",
            kind="goblin_spear",
            controller="ai",
            position=Vec3(x=7, y=9, z=0),
            facing="S",
        )
    )
    goblin.hp = 40
    goblin.hp_max = 40
    session.units = {fighter.id: fighter, goblin.id: goblin}
    start_hp = goblin.hp
    session.apply(SelectAction(unit_id="fighter-1"))
    session.apply(AttackAction(unit_id="fighter-1", target_id="spear-1"))
    session.apply(SettleCombatAction())
    texts = " ".join(entry.text for entry in session.combat_log)
    assert "Savage Attacker" in texts
    assert "keeps second" in texts
    assert goblin.hp == start_hp - 15
