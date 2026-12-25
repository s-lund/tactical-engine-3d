"""Combat resolver and hooks for Telepathic Bond (TKT-95).

Source: Spell Descriptions → Telepathic Bond, rules/SRD_CC_v5.2.pdf, p. 168; see NOTICE.
"""
from __future__ import annotations

from typing import Any

from feature_choices import choose
from game_ability_dispatch import ResolverEntry
from models import DecisionOption, GameState, ImpactSpec, Unit, Vec2
from srd.spells_l4_l6.telepathic_bond import (
    CAST_RANGE_SQUARES,
    DURATION_ROUNDS,
    MAX_PARTICIPANTS,
    SIGNAL_FOLLOWUP_ID,
    SPELL_ID,
    TELEPATHIC_SIGNALS,
    can_communicate_in_any_language,
    validate_participants,
)


def _chebyshev(a: Unit, b: Unit) -> int:
    return max(abs(a.position.x - b.position.x), abs(a.position.y - b.position.y))


def resolve_telepathic_bond(
    session: Any,
    caster: Unit,
    ability: Any,
    targets: Any = (),
    *,
    aim: Vec2 | None = None,
) -> GameState:
    """Cast Telepathic Bond in combat (Action, L5+ slot, non-Concentration 1 hour, <=8 allies)."""
    del aim
    if not caster.action_available:
        raise ValueError("You have already used your Action this turn.")
    if targets and not (len(targets) == 1 and targets[0].id == caster.id):
        chosen = list(targets)
    else:
        # Default to caster + up to 7 willing allies within 30 ft (sorted deterministically).
        allies = [
            u for u in sorted(session.units.values(), key=lambda x: x.id)
            if u.controller == caster.controller
            and u.hp > 0
            and not u.dead
            and _chebyshev(caster, u) <= CAST_RANGE_SQUARES
        ]
        chosen = allies[:MAX_PARTICIPANTS]
    linked = validate_participants(caster, chosen, enforce_range=True)

    # Atomic spend after validation; non-Concentration so existing Concentration is preserved!
    session._spend_cast(caster, ability)

    member_ids = [u.id for u in linked]
    bond_id = f"{SPELL_ID}:{caster.id}"
    for member in linked:
        member.spell_modifiers[SPELL_ID] = {
            "active": True,
            "bond_id": bond_id,
            "caster_id": caster.id,
            "member_ids": list(member_ids),
            "rounds_left": DURATION_ROUNDS,
            "plane": str(member.spell_modifiers.get("plane", {}).get("name", "material")),
            "inbox": [],
        }
    session._disarm()
    session.show_deployment_zone = False
    names = ", ".join(u.name for u in linked)
    session._push_log(
        "spell",
        actor=caster.name,
        attack_name=ability.label,
        text=f"{caster.name} forges a 1-hour Telepathic Bond among {names}.",
    )
    session._queue_ability_playback(
        caster,
        caster,
        ability=ability,
        outcome="hit",
        impact=ImpactSpec(
            style="buff",
            asset=SPELL_ID,
            origin=Vec2(x=caster.position.x, y=caster.position.y),
            target=Vec2(x=caster.position.x, y=caster.position.y),
            tiles=[Vec2(x=u.position.x, y=u.position.y) for u in linked],
        ),
        target_ids=member_ids,
    )
    return session.to_state()


def send_combat_telepathic_signal(
    session: Any,
    sender: Unit,
    *,
    signal_id: str = "regroup",
) -> list[str]:
    """Deliver a telepathic preset signal to bonded members on the same plane regardless of language."""
    if signal_id not in TELEPATHIC_SIGNALS:
        raise ValueError(f"Unknown Telepathic Bond signal: {signal_id}")
    meta = sender.spell_modifiers.get(SPELL_ID)
    if not isinstance(meta, dict) or not meta.get("active") or int(meta.get("rounds_left", 0)) <= 0:
        raise ValueError(f"{sender.name} is not linked by an active Telepathic Bond.")
    sender_plane = str(meta.get("plane", "material")).strip().lower()
    member_ids = set(meta.get("member_ids", []))
    delivered: list[str] = []
    msg = TELEPATHIC_SIGNALS[signal_id]
    for uid in sorted(member_ids):
        if uid == sender.id:
            continue
        recipient = session.units.get(uid)
        if recipient is None or recipient.dead or recipient.hp <= 0:
            continue
        rmeta = recipient.spell_modifiers.get(SPELL_ID)
        if not isinstance(rmeta, dict) or not rmeta.get("active"):
            continue
        rplane = str(rmeta.get("plane", "material")).strip().lower()
        if rplane != sender_plane:
            continue  # SRD p. 168: cannot extend to other planes of existence.
        rmeta.setdefault("inbox", []).append(
            {"from_id": sender.id, "from_name": sender.name, "signal_id": signal_id, "text": msg}
        )
        delivered.append(uid)
    session._push_log(
        "spell",
        actor=sender.name,
        attack_name="Telepathic Bond",
        text=f"{sender.name} sends telepathic signal ({msg}) to {len(delivered)} bonded ally(ies).",
    )
    return delivered


def resolve_telepathic_bond_signal(
    session: Any,
    sender: Unit,
    ability: Any,
    _targets: Any = (),
    *,
    aim: Vec2 | None = None,
    signal_id: str | None = None,
) -> GameState:
    del ability, aim
    if not sender.bonus_available:
        raise ValueError("You already used your Bonus Action this turn.")
    meta = sender.spell_modifiers.get(SPELL_ID)
    if not isinstance(meta, dict) or not meta.get("active") or int(meta.get("rounds_left", 0)) <= 0:
        raise ValueError(f"{sender.name} is not linked by an active Telepathic Bond.")
    chosen_signal = signal_id
    if chosen_signal is None:
        options = [DecisionOption(id=sid, label=text) for sid, text in TELEPATHIC_SIGNALS.items()]
        chosen_signal, _ = choose(
            sender,
            SIGNAL_FOLLOWUP_ID,
            "Telepathic Bond: send signal",
            "Choose a telepathic signal to send to bonded allies (Skip cancels before spending).",
            options,
        )
        if chosen_signal in {None, "skip"}:
            return session.to_state()
    send_combat_telepathic_signal(session, sender, signal_id=chosen_signal)
    sender.bonus_available = False
    session._disarm()
    return session.to_state()


def on_turn_end(session: Any, unit: Unit) -> None:
    """Decrement 1-hour Telepathic Bond timer on caster's turn end and clear when expired."""
    meta = unit.spell_modifiers.get(SPELL_ID)
    if not isinstance(meta, dict) or not meta.get("active"):
        return
    if meta.get("caster_id") != unit.id:
        return
    nxt = max(0, int(meta.get("rounds_left", 0)) - 1)
    for u in session.units.values():
        um = u.spell_modifiers.get(SPELL_ID)
        if isinstance(um, dict) and um.get("bond_id") == meta.get("bond_id"):
            if nxt <= 0:
                u.spell_modifiers.pop(SPELL_ID, None)
            else:
                um["rounds_left"] = nxt


RESOLVERS: tuple[ResolverEntry, ...] = (
    ResolverEntry(
        name=f"c5_l4_l6:{SPELL_ID}",
        phase="mixin",
        order=220,
        match=lambda ability: ability.id == SPELL_ID,
        resolve=resolve_telepathic_bond,
        group="c5_l4_l6",
        catalog_ids=(SPELL_ID,),
    ),
    ResolverEntry(
        name=f"c5_l4_l6:{SIGNAL_FOLLOWUP_ID}",
        phase="mixin",
        order=220,
        match=lambda ability: ability.id == SIGNAL_FOLLOWUP_ID,
        resolve=resolve_telepathic_bond_signal,
        group="c5_l4_l6",
        catalog_ids=(SIGNAL_FOLLOWUP_ID,),
    ),
)

__all__ = [
    "RESOLVERS",
    "can_communicate_in_any_language",
    "on_turn_end",
    "resolve_telepathic_bond",
    "resolve_telepathic_bond_signal",
    "send_combat_telepathic_signal",
]
