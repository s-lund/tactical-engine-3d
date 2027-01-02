"""Combat hooks and Bonus Action command resolver for Create Undead (TKT-99).

Spell Descriptions -> Create Undead, rules/SRD_CC_v5.2.1.pdf, p. 121:
  - 1-minute cast time (night only) -> fail-closed combat ResolverEntry
    (`c5_l4_l6:create_undead`, `phase="mixin"`).
  - Bonus Action `create_undead_command` mentally commands all controlled
    Ghouls within 120 ft simultaneously (with `Skip` cancel before spend).
  - Default with no command: Ghoul takes canonical `dodge` (`_set_timed`).
  - Control expires after 24 hours (14400 rounds): Ghoul stops obeying and
    reverts to uncontrolled (`controller = "ai"`).
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from feature_choices import choose
from game_ability_dispatch import ResolverEntry
from models import DecisionOption, GameState, Unit, Vec2
from srd.spells_l4_l6.create_undead import (
    CREATE_UNDEAD_COMMAND_ID,
    CREATE_UNDEAD_COMMAND_RANGE_SQUARES,
    CREATE_UNDEAD_COMMANDS,
    CREATE_UNDEAD_ID,
)

if TYPE_CHECKING:
    from game import GameSession


def resolve_create_undead_combat(
    session: GameSession,
    caster: Unit,
    ability: Any,
    _targets: Any = (),
    *,
    aim: Vec2 | None = None,
) -> GameState:
    """Fail-closed combat resolver (1-minute casting time, night only; SRD 5.2 p. 105 & p. 121)."""
    del session, caster, ability, aim
    raise ValueError(
        "Create Undead has a 1-minute casting time (night only) and cannot be cast during combat "
        "(Longer Casting Times, rules/SRD_CC_v5.2.1.pdf, p. 105)."
    )


def _controlled_ghouls_in_range(session: GameSession, caster: Unit) -> list[Unit]:
    out: list[Unit] = []
    for unit in session.units.values():
        if unit.hp <= 0 or unit.dead or unit.controller != caster.controller:
            continue
        meta = unit.spell_modifiers.get(CREATE_UNDEAD_ID)
        if not isinstance(meta, dict):
            continue
        if str(meta.get("owner_id", "")) != caster.id or not meta.get("controlled", False):
            continue
        if int(meta.get("control_rounds_left", 0)) <= 0:
            continue
        dist = max(abs(unit.position.x - caster.position.x), abs(unit.position.y - caster.position.y))
        if dist <= CREATE_UNDEAD_COMMAND_RANGE_SQUARES:
            out.append(unit)
    return out


def resolve_create_undead_command(
    session: GameSession,
    caster: Unit,
    _ability: Any = None,
    _targets: Any = (),
    *,
    aim: Vec2 | None = None,
    command: str | None = None,
) -> GameState:
    """Bonus Action: mentally command all controlled Create Undead Ghouls within 120 ft."""
    del aim
    ghouls = _controlled_ghouls_in_range(session, caster)
    if not ghouls:
        raise ValueError("No controlled Create Undead Ghouls within 120 feet to command.")
    if not caster.bonus_available:
        raise ValueError("Commanding your Ghouls requires your Bonus Action.")

    if command is not None:
        chosen = command.strip().lower()
        if chosen not in CREATE_UNDEAD_COMMANDS:
            raise ValueError(f"Unknown command {command!r}; expected one of {CREATE_UNDEAD_COMMANDS}.")
    else:
        choice, _ = choose(
            caster,
            CREATE_UNDEAD_COMMAND_ID,
            "Command Undead Ghouls",
            "Issue a mental command to all controlled Ghouls within 120 ft (Skip cancels).",
            [
                DecisionOption(id="attack", label="Attack nearest enemy"),
                DecisionOption(id="guard", label="Guard current area"),
                DecisionOption(id="move", label="Advance"),
                DecisionOption(id="dodge", label="Dodge and avoid harm"),
            ],
        )
        if choice == "skip":
            return session.to_state()
        chosen = choice

    caster.bonus_available = False
    for ghoul in ghouls:
        ghoul.spell_modifiers[CREATE_UNDEAD_ID]["command"] = chosen
    session._push_log(
        "buff",
        actor=caster.name,
        attack_name="Command Undead Ghouls",
        text=f"{caster.name} mentally commands {len(ghouls)} Ghoul(s): {chosen.title()}.",
    )
    return session.to_state()


def on_turn_start(session: GameSession, unit: Unit) -> None:
    """If a controlled Create Undead Ghoul has no command, it takes canonical Dodge (p. 121)."""
    meta = unit.spell_modifiers.get(CREATE_UNDEAD_ID)
    if not isinstance(meta, dict) or not meta.get("controlled", False):
        return
    if unit.hp <= 0 or unit.dead:
        return
    if not meta.get("command") or meta.get("command") == "dodge":
        session._set_timed(unit, "dodge", 1)


def on_turn_end(session: GameSession, unit: Unit) -> None:
    """Tick 24-hour control clock; expire control when rounds reach 0."""
    meta = unit.spell_modifiers.get(CREATE_UNDEAD_ID)
    if not isinstance(meta, dict) or not meta.get("controlled", False):
        return
    rem = max(0, int(meta.get("control_rounds_left", 0)) - 1)
    meta["control_rounds_left"] = rem
    if rem <= 0:
        meta["controlled"] = False
        meta["command"] = None
        unit.controller = "ai"
        owner = session.units.get(str(meta.get("owner_id", "")))
        if owner is not None:
            # `Unit.spell_modifiers` is `dict[str, dict]`: older arenas may still hold a bare
            # list, but always write the `{"ids": [...]}` shape or no save can be read back.
            raw_ids = owner.spell_modifiers.get("create_undead_minion_ids")
            known = raw_ids.get("ids", []) if isinstance(raw_ids, dict) else raw_ids
            if isinstance(known, list):
                owner.spell_modifiers["create_undead_minion_ids"] = {
                    "ids": [i for i in known if i != unit.id]
                }
        session._push_log(
            "check",
            actor=unit.name,
            attack_name="Create Undead",
            text=f"24-hour Create Undead control expires: {unit.name} no longer obeys commands.",
        )


RESOLVERS: tuple[ResolverEntry, ...] = (
    ResolverEntry(
        name=f"c5_l4_l6:{CREATE_UNDEAD_ID}",
        phase="mixin",
        order=220,
        match=lambda ability: ability.id == CREATE_UNDEAD_ID,
        resolve=resolve_create_undead_combat,
        group="c5_l4_l6",
        catalog_ids=(CREATE_UNDEAD_ID,),
    ),
    ResolverEntry(
        name=f"c5_l4_l6:{CREATE_UNDEAD_COMMAND_ID}",
        phase="mixin",
        order=220,
        match=lambda ability: ability.id == CREATE_UNDEAD_COMMAND_ID,
        resolve=resolve_create_undead_command,
        group="c5_l4_l6",
        catalog_ids=(CREATE_UNDEAD_COMMAND_ID,),
    ),
)
