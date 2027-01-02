"""Level 7–9 SRD 5.2 spells package exports, dynamic follow-ups, and enablement guards.

Canonical authority: Spell Descriptions (pp. 108–175), rules/SRD_CC_v5.2.pdf;
verbatim CC-BY-4.0 attribution in repo-root NOTICE.
"""
from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from combat import chebyshev_distance
from srd.spells_l7_l9.catalog import (
    ANTIPATHY_CREATURE_TYPES,
    DIVINE_WORD_BANISH_TYPES,
    L7_L9_AREAS,
    L7_L9_CHOICE_IDS,
    L7_L9_EXPLORATION_SPELLS,
    L7_L9_FOLLOWUPS,
    L7_L9_ICON_IDS,
    L7_L9_SPELL_LISTS,
    L7_L9_SPELL_SPECS,
    L7_L9_SPELLS,
    L7_SPELLS,
    L8_SPELLS,
    L9_SPELLS,
    LONG_CAST_REASONS,
    PRISMATIC_LAYERS,
    install_l7_l9_abilities,
)

__all__ = [
    "ANTIPATHY_CREATURE_TYPES",
    "DIVINE_WORD_BANISH_TYPES",
    "L7_L9_AREAS",
    "L7_L9_CHOICE_IDS",
    "L7_L9_EXPLORATION_SPELLS",
    "L7_L9_FOLLOWUPS",
    "L7_L9_ICON_IDS",
    "L7_L9_SPELL_LISTS",
    "L7_L9_SPELL_SPECS",
    "L7_L9_SPELLS",
    "L7_SPELLS",
    "L8_SPELLS",
    "L9_SPELLS",
    "LONG_CAST_REASONS",
    "PRISMATIC_LAYERS",
    "dynamic_followups",
    "in_antimagic_field",
    "install_l7_l9_abilities",
    "is_protected_by_holy_aura",
    "l7_l9_disabled_reason",
    "unit_in_area",
]


def unit_in_area(unit: Any, area: Any) -> bool:
    u_cells = set(unit.occupied_cells())
    return bool(u_cells & {(t.x, t.y) for t in area.tiles})


def in_antimagic_field(unit: Any, units: Iterable[Any]) -> bool:
    """Antimagic Field p. 109: True if `unit` stands inside any active Antimagic Field."""
    if unit is None or getattr(unit, "dead", False):
        return False
    u_cells = set(unit.occupied_cells())
    for src in units:
        if getattr(src, "dead", False) or getattr(src, "hp", 0) <= 0:
            continue
        for area in getattr(src, "area_effects", ()):
            if area.ability_id == "antimagic_field":
                if u_cells & {(t.x, t.y) for t in area.tiles}:
                    return True
    return False


def is_protected_by_holy_aura(unit: Any, units: Iterable[Any]) -> tuple[bool, Any | None]:
    """Holy Aura p. 141: True + caster if `unit` is a designated ally inside an active 30-ft Holy Aura."""
    if unit is None or getattr(unit, "dead", False) or getattr(unit, "controller", "") == "scenery":
        return False, None
    u_cells = set(unit.occupied_cells())
    for src in units:
        if getattr(src, "dead", False) or getattr(src, "hp", 0) <= 0:
            continue
        if src.controller != unit.controller:
            continue
        for area in getattr(src, "area_effects", ()):
            if area.ability_id == "holy_aura":
                if u_cells & {(t.x, t.y) for t in area.tiles}:
                    return True, src
    return False, None


def dynamic_followups(unit: Any) -> tuple[str, ...]:
    """Surface context-sensitive L7–L9 follow-up controls on the caster or affected units."""
    out: list[str] = []
    active_areas = {a.ability_id for a in getattr(unit, "area_effects", ())}
    conc = getattr(unit, "concentrating_ability", "")
    conds = set(getattr(unit, "conditions", ()))
    mods = getattr(unit, "spell_modifiers", {}) or {}
    if conc == "arcane_sword" and "arcane_sword" in active_areas:
        out.append("arcane_sword_strike")
    if conc == "conjure_celestial" and "conjure_celestial" in active_areas:
        cc_meta = mods.get("conjure_celestial") or {}
        if not cc_meta.get("moved_this_turn"):
            out.append("conjure_celestial_move")
    if conc == "delayed_blast_fireball" and "delayed_blast_fireball" in active_areas:
        out.append("delayed_blast_fireball_detonate")
    if conc == "dominate_monster" and getattr(unit, "concentration_target_ids", None):
        out.append("dominate_monster_command")
    if conc == "incendiary_cloud" and "incendiary_cloud" in active_areas:
        out.append("incendiary_cloud_steer")
    if mods.get("delayed_blast_bead_nearby"):
        out.append("delayed_blast_fireball_throw")
    if "earthquake_buried" in conds:
        out.append("earthquake_escape")
    if "maze_banished" in conds:
        out.append("maze_escape")
    if mods.get("prismatic_wall_counter_available"):
        out.append("prismatic_wall_strike")
    if "tsunami_caught" in conds:
        out.append("tsunami_swim")
    return tuple(dict.fromkeys(out))


def l7_l9_disabled_reason(caster: Any, ability: Any, units: Iterable[Any]) -> str | None:
    """Backend-owned enablement checks for L7–L9 spells & condition suppressors."""
    unit_list = list(units)
    aid = ability.id
    conds = set(getattr(caster, "conditions", ()))
    is_magic_or_spell = ability.kind in {"spell", "cantrip"} or aid in {
        "cast_scroll", "wish",
    }

    # Befuddlement p. 112: target can't cast spells or take the Magic action.
    if "befuddlement" in conds and is_magic_or_spell:
        return "Befuddlement prevents casting spells or taking the Magic action."

    # Resurrection p. 158: reviving a creature dead >= 365 days blocks spellcasting until Long Rest.
    if "resurrection_taxed" in conds and ability.kind in {"spell", "cantrip"}:
        return "Exhausted by Resurrection; you cannot cast spells until you finish a Long Rest."

    # Antimagic Field p. 109: no one can cast spells or take Magic actions inside the aura.
    if is_magic_or_spell and in_antimagic_field(caster, unit_list):
        return "Antimagic Field suppresses spellcasting and Magic actions here."

    # Hybrid no-op checks (SKILL.md): refuse guaranteed no-ops before spend!
    if aid == "mass_heal":
        from srd.hide import observer_can_see
        injured = [
            u for u in unit_list
            if u.controller == caster.controller
            and not u.dead
            and u.hp < u.hp_max
            and "healing_blocked" not in u.conditions
            and min(chebyshev_distance(c1, c2) for c1 in caster.occupied_cells() for c2 in u.occupied_cells()) <= 12
            and observer_can_see(caster, u, unit_list)
        ]
        if not injured:
            return "No injured visible creature within 60 feet can regain Hit Points."

    if aid == "power_word_heal":
        from srd.hide import observer_can_see
        curable = {"charmed", "frightened", "paralyzed", "poisoned", "stunned", "prone"}
        valid = [
            u for u in unit_list
            if u.controller == caster.controller
            and not u.dead
            and min(chebyshev_distance(c1, c2) for c1 in caster.occupied_cells() for c2 in u.occupied_cells()) <= 12
            and observer_can_see(caster, u, unit_list)
            and (
                (u.hp < u.hp_max and "healing_blocked" not in u.conditions)
                or bool(curable & set(u.conditions))
            )
        ]
        if not valid:
            return "No visible ally within 60 feet needs healing or condition removal."

    if aid == "divine_word":
        foes = [
            u for u in unit_list
            if u.controller in ("player", "ai")
            and u.controller != caster.controller
            and not u.dead
            and u.hp > 0
            and not u.surrendered
            and min(chebyshev_distance(c1, c2) for c1 in caster.occupied_cells() for c2 in u.occupied_cells()) <= 6
        ]
        if not foes:
            return "No hostile creature within 30 feet."

    if aid == "arcane_sword_strike":
        if caster.concentrating_ability != "arcane_sword":
            return "No active Arcane Sword to move."

    if aid == "conjure_celestial_move":
        if caster.concentrating_ability != "conjure_celestial":
            return "No active Conjure Celestial pillar to move."
        if (caster.spell_modifiers.get("conjure_celestial") or {}).get("moved_this_turn"):
            return "You already moved the Celestial pillar this turn."

    if aid == "delayed_blast_fireball_detonate":
        if caster.concentrating_ability != "delayed_blast_fireball":
            return "No active Delayed Blast Fireball bead to detonate."

    return None
