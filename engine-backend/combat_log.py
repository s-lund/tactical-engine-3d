"""Human-readable combat log lines. Backend-owned; the visualizer paints text."""

from __future__ import annotations

from models import CombatLogEntry, CombatLogKind, Unit
from srd.dice import ability_modifier

_ABILITY_ATTRS: dict[str, str] = {
    "STR": "strength",
    "DEX": "dexterity",
    "CON": "constitution",
    "INT": "intelligence",
    "WIS": "wisdom",
    "CHA": "charisma",
}


def signed(value: int) -> str:
    return f"+{value}" if value >= 0 else str(value)


def faces_text(faces: list[int]) -> str:
    if not faces:
        return "0"
    return "+".join(str(face) for face in faces)


def attack_verb(attacker: Unit) -> tuple[CombatLogKind, str]:
    if attacker.attack_kind == "ranged_spell":
        return "spell", f"{attacker.name} casts {attacker.attack_name} at"
    return "attack", f"{attacker.name} attacks"


def _ability_order(attacker: Unit) -> tuple[str, ...]:
    if attacker.attack_kind == "ranged_spell":
        return ("INT", "WIS", "CHA", "STR", "DEX", "CON")
    if attacker.attack_kind == "ranged_weapon" or "finesse" in attacker.weapon_properties:
        return ("DEX", "STR", "CON", "INT", "WIS", "CHA")
    return ("STR", "DEX", "CON", "INT", "WIS", "CHA")


def format_attack_bonus(attacker: Unit, attack_bonus: int) -> str:
    """Show +N, and ability+PB when those two numbers are the attack bonus."""
    if attack_bonus == attacker.attack_bonus:
        pb = attacker.proficiency_bonus
        for label in _ability_order(attacker):
            mod = ability_modifier(getattr(attacker, _ABILITY_ATTRS[label]))
            if mod + pb == attack_bonus:
                return f"{signed(attack_bonus)} ({label} {signed(mod)}, PB {signed(pb)})"
    return signed(attack_bonus)


def format_d20_faces(
    d20: int,
    d20_other: int | None,
    *,
    paired: bool,
) -> str:
    if paired and d20_other is not None:
        return f"2d20 {d20}/{d20_other} keep {d20}"
    return f"d20 {d20}"


def format_attack_line(
    attacker: Unit,
    defender: Unit,
    *,
    d20: int,
    attack_bonus: int,
    d20_total: int,
    target_ac: int,
    hit: bool,
    critical: bool,
    d20_other: int | None = None,
    advantage: bool = False,
    disadvantage: bool = False,
    disadvantage_reason: str | None = None,
    extra_bonus: int = 0,
) -> tuple[CombatLogKind, str]:
    kind, prefix = attack_verb(attacker)
    weapon = attacker.attack_name or "Attack"
    if kind == "spell":
        lead = f"{prefix} {defender.name}"
    else:
        lead = f"{prefix} {defender.name} with {weapon}"
    if critical:
        result = "critical hit"
    elif hit:
        result = "hit"
    else:
        result = "miss"
    faces = format_d20_faces(
        d20, d20_other, paired=advantage or disadvantage
    )
    bonus = format_attack_bonus(attacker, attack_bonus)
    if extra_bonus:
        math = (
            f"{faces} {bonus} {signed(extra_bonus)} Bless = {d20_total} "
            f"vs AC {target_ac}"
        )
    else:
        math = f"{faces} {bonus} = {d20_total} vs AC {target_ac}"
    notes: list[str] = []
    if d20 == 1:
        notes.append("natural 1")
    if disadvantage:
        if disadvantage_reason:
            notes.append(f"Disadvantage ({disadvantage_reason})")
        else:
            notes.append("Disadvantage")
    if advantage:
        notes.append("Advantage")
    note = f" · {' · '.join(notes)}" if notes else ""
    text = f"{lead} — {result}\n{math}{note}"
    return kind, text


def format_damage_line(
    attacker: Unit,
    *,
    faces: list[int],
    modifier: int,
    total: int,
    critical: bool,
    name: str | None = None,
    die: int | None = None,
    damage_type: str | None = None,
) -> str:
    n = len(faces)
    die = attacker.damage_die if die is None else die
    name = name or attacker.attack_name or "Damage"
    dtype = attacker.damage_type if damage_type is None else damage_type
    dice_expr = f"{n}d{die}" if n else f"0d{die}"
    rolled = faces_text(faces)
    crit = " (critical)" if critical else ""
    suffix = f" {dtype}" if dtype else ""
    if modifier:
        dice_expr = f"{dice_expr}{signed(modifier)}"
        return (
            f"{name} {dice_expr} = {rolled}{signed(modifier)} = {total}"
            f"{suffix}{crit}"
        )
    if n <= 1:
        return f"{name} {dice_expr} = {rolled}{suffix}{crit}"
    return f"{name} {dice_expr} = {rolled} = {total}{suffix}{crit}"


def format_sneak_line(
    *,
    applied: bool,
    dice_count: int,
    faces: list[int],
    reason: str,
    critical: bool,
) -> str:
    if not applied:
        return f"Sneak Attack did not apply ({reason})"
    n = len(faces) if faces else dice_count
    rolled = faces_text(faces)
    crit = " (critical)" if critical and n > dice_count else ""
    return f"Sneak Attack {n}d6 = {rolled} ({reason}){crit}"


def format_downed_line(unit: Unit) -> str:
    if unit.kind in {'monster_web', 'authored_object'}:
        return f"{unit.name} is destroyed"
    return f"{unit.name} is down"


def format_end_turn_line() -> str:
    return "End Turn"


def format_save_line(
    caster: Unit,
    target: Unit,
    *,
    ability_name: str,
    save_ability: str,
    d20: int,
    modifier: int,
    extra: int,
    total: int,
    dc: int,
    success: bool,
    damage: int,
    damage_type: str,
    faces: list[int],
    d20_other: int | None = None,
    advantage: bool = False,
    disadvantage: bool = False,
    damage_modifier: int = 0,
) -> tuple[str, str]:
    """Return (spell line, optional damage line)."""
    result = "succeeds" if success else "fails"
    extra_txt = f"{signed(extra)} Bless" if extra else ""
    faces_txt = (
        format_d20_faces(d20, d20_other, paired=True)
        if (advantage or disadvantage)
        else f"d20 {d20}"
    )
    notes: list[str] = []
    if advantage:
        notes.append("Advantage")
    if disadvantage:
        notes.append("Disadvantage")
    note = f" · {' · '.join(notes)}" if notes else ""
    math = f"{faces_txt} {signed(modifier)}{(' ' + extra_txt) if extra_txt else ''} = {total} vs DC {dc}{note}"
    spell = (
        f"{caster.name} casts {ability_name} at {target.name} — "
        f"{save_ability} save {result}\n{math}"
    )
    if success or damage <= 0:
        return spell, ""
    rolled = faces_text(faces)
    n = len(faces)
    die = 8
    if damage_modifier:
        mod_txt = signed(damage_modifier)
        dmg = f"{ability_name} {n}d{die}{mod_txt} = {rolled} {mod_txt} = {damage} {damage_type}"
    elif n <= 1:
        dmg = f"{ability_name} {n}d{die} = {rolled} {damage_type}"
    else:
        dmg = f"{ability_name} {n}d{die} = {rolled} = {damage} {damage_type}"
    return spell, dmg


def format_heal_line(
    caster: Unit,
    target: Unit,
    *,
    ability_name: str,
    die: int,
    faces: list[int],
    modifier: int,
    total: int,
) -> tuple[str, str]:
    spell = f"{caster.name} casts {ability_name} on {target.name}"
    n = len(faces)
    rolled = faces_text(faces)
    rolled_total = sum(faces) + modifier
    result = f"{total} HP" if total == rolled_total else f"{rolled_total} rolled; {total} HP restored"
    if modifier:
        heal = (
            f"{ability_name} {n}d{die}{signed(modifier)} = {rolled}{signed(modifier)} "
            f"= {result}"
        )
    else:
        heal = f"{ability_name} {n}d{die} = {rolled} = {result}"
    return spell, heal


def format_ability_line(actor: Unit, target: Unit, ability_name: str) -> str:
    return f"{actor.name} uses {ability_name} on {target.name}"


def format_buff_line(
    caster: Unit,
    targets: list[Unit],
    *,
    ability_name: str,
) -> str:
    names = ", ".join(target.name for target in targets)
    if not names:
        return f"{caster.name} casts {ability_name}"
    return f"{caster.name} casts {ability_name} on {names}"


def format_sound_line(caster: Unit, ability_name: str) -> str:
    return (
        f"{caster.name} casts {ability_name} — "
        "a rumble of thunder sounds nearby"
    )


def format_check_line(
    actor: Unit,
    *,
    skill: str,
    d20: int,
    modifier: int,
    total: int,
    dc: int,
    success: bool,
    extra_bonus: int = 0,
) -> str:
    """English skill/tool check. Playing the Game → D20 Tests."""
    label = skill.replace("_", " ").title().replace("Of", "of")
    outcome = "success" if success else "failure"
    note = f" · Guidance {extra_bonus:+d}" if extra_bonus else ""
    return (
        f"{actor.name} {label} d20 {d20}{modifier:+d} = {total} vs DC {dc} "
        f"({outcome}){note}."
    )


def entry(
    seq: int,
    kind: CombatLogKind,
    *,
    actor: str,
    text: str,
    target: str | None = None,
    **fields: object,
) -> CombatLogEntry:
    payload: dict[str, object] = {
        "seq": seq,
        "kind": kind,
        "actor": actor,
        "target": target,
        "text": text,
    }
    payload.update(fields)
    return CombatLogEntry.model_validate(payload)
