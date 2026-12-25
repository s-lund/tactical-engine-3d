"""Giant Insect (Level 4 Conjuration, Druid) — pure SRD 5.2 specification and stat block.

Canonical source: Spell Descriptions -> Giant Insect (pp. 135-136),
rules/SRD_CC_v5.2.pdf (SRD 5.2); attribution in repo-root NOTICE.
"""
from __future__ import annotations

from typing import Any

from models import Unit, Vec3
from srd.c5_l4_l6_spells import SpellSpec

GIANT_INSECT_FORMS: tuple[str, ...] = ("centipede", "spider", "wasp")
GIANT_INSECT_FORM_LABELS: dict[str, str] = {
    "centipede": "Giant Centipede (Venomous Spew)",
    "spider": "Giant Spider (Web Bolt)",
    "wasp": "Giant Wasp (Fly 40 ft)",
}

SPELL_SPEC = SpellSpec(
    id="giant_insect",
    name="Giant Insect",
    level=4,
    school="conjuration",
    srd_page=135,
    casting_time="Action",
    range_feet=60,
    components="V, S",
    material_cost_gp=0,
    material_consumed=False,
    concentration=True,
    duration_rounds=100,
    save_ability="CON",
    damage_dice="1d6+3+level",
    damage_type="piercing",
    upcast_scaling="AC 11+slot, HP 30+10*(slot-4), Multiattack floor(slot/2), damage +slot",
    exploration_consumer=False,
    combat_mode="summon_companion",
)

CLASS_LIST_ENTRIES: dict[str, dict[str, Any]] = {
    "giant_insect": {
        "name": "Giant Insect",
        "level": 4,
        "school": "conjuration",
        "classes": ["druid"],
    },
}

FOLLOWUP_IDS: frozenset[str] = frozenset({
    "giant_insect_poison_jab",
    "giant_insect_web_bolt",
    "giant_insect_venomous_spew",
    "giant_insect_command",
})
AREA_IDS: frozenset[str] = frozenset({"giant_insect"})
CHOICE_IDS: frozenset[str] = frozenset({"giant_insect", "giant_insect_command"})


def giant_insect_stats(slot_level: int) -> dict[str, int]:
    """Return scaled Giant Insect stat block values for `slot_level` (p. 136)."""
    rank = max(4, int(slot_level))
    return {
        "slot_level": rank,
        "ac": 11 + rank,
        "hp_max": 30 + 10 * (rank - 4),
        "attacks": max(2, rank // 2),
        "damage_bonus": 3 + rank,
    }


def make_giant_insect_unit(
    caster: Unit,
    origin: tuple[int, int],
    *,
    form: str = "centipede",
    slot_level: int = 4,
) -> Unit:
    """Construct the Large Giant Insect stat block Unit (SRD 5.2 pp. 135-136)."""
    from srd.abilities import spellcasting_modifier, unit_spell_save_dc

    chosen = form if form in GIANT_INSECT_FORMS else "centipede"
    scaled = giant_insect_stats(slot_level)
    rank = scaled["slot_level"]
    spell_atk = caster.proficiency_bonus + spellcasting_modifier(caster, "giant_insect")
    spell_dc = unit_spell_save_dc(caster, "giant_insect")
    granted = ["giant_insect_poison_jab"]
    if chosen == "spider":
        granted.append("giant_insect_web_bolt")
    elif chosen == "centipede":
        granted.append("giant_insect_venomous_spew")

    unit = Unit(
        id=f"giant_insect_{caster.id}",
        name=f"Giant Insect ({chosen.title()})",
        kind="giant_spider_natural",
        controller=caster.controller,
        position=Vec3(x=origin[0], y=origin[1], z=0),
        facing=caster.facing,
        size="large",
        footprint_w=2,
        footprint_h=2,
        creature_type="beast",
        class_kit="summon",
        class_level=rank,
        proficiency_bonus=caster.proficiency_bonus,
        hp=scaled["hp_max"],
        hp_max=scaled["hp_max"],
        armor_class=scaled["ac"],
        melee_defense=scaled["ac"],
        speed_feet=40,
        movement_max=8.0,
        movement_remaining=8.0,
        darkvision_feet=60,
        strength=17,
        dexterity=13,
        constitution=15,
        intelligence=4,
        wisdom=14,
        charisma=3,
        attack_name="Poison Jab",
        attack_kind="melee",
        attack_bonus=spell_atk,
        melee_attack=spell_atk,
        damage_dice=1,
        damage_die=6,
        damage_modifier=scaled["damage_bonus"],
        melee_damage=scaled["damage_bonus"],
        damage_type="piercing",
        range_feet=10,
        granted_abilities=granted,
        summon_owner_id=caster.id,
    )
    unit.spell_modifiers["giant_insect_meta"] = {
        "owner_id": caster.id,
        "form": chosen,
        "slot_level": rank,
        "attacks": scaled["attacks"],
        "damage_bonus": scaled["damage_bonus"],
        "owner_spell_atk": spell_atk,
        "owner_spell_dc": spell_dc,
        "climb_speed_feet": 40,
        "fly_speed_feet": 40 if chosen == "wasp" else 0,
        "spider_climb": True,
        "command": "",
    }
    if chosen == "wasp":
        unit.conditions = [*unit.conditions, "flying_capable"]
    return unit


def install_abilities(abilities: dict[str, Any], definition: Any) -> None:
    """Register Giant Insect and its form-specific actions and verbal command."""
    abilities["giant_insect"] = definition(
        id="giant_insect",
        label="Giant Insect",
        kind="spell",
        cost="action",
        slot_level=4,
        concentration=True,
        duration_rounds=100,
        range_feet=60,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="giant_insect",
        delivery="buff",
        requires_los=True,
        requires_seen=True,
        description=(
            "Action. Concentration, 10 min. Summon a Large Giant Centipede, Spider, "
            "or Wasp in an unoccupied space you can see within 60 ft (AC 11+level, "
            "HP 30+10/level above 4, Multiattack floor(level/2))."
        ),
    )
    abilities["giant_insect_poison_jab"] = definition(
        id="giant_insect_poison_jab",
        label="Poison Jab (Multiattack)",
        kind="class_feature",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=10,
        touch=False,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon="giant_insect",
        delivery="attack",
        requires_los=True,
        requires_seen=False,
        description=(
            "Action. Multiattack (floor(spell level/2) attacks). Melee spell attack, "
            "reach 10 ft: 1d6+3+spell level Piercing plus 1d4 Poison damage."
        ),
    )
    abilities["giant_insect_web_bolt"] = definition(
        id="giant_insect_web_bolt",
        label="Web Bolt (Multiattack)",
        kind="class_feature",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=60,
        touch=False,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon="giant_insect",
        delivery="attack",
        requires_los=True,
        requires_seen=False,
        description=(
            "Action (Spider only). Multiattack (floor(spell level/2) attacks). Ranged "
            "spell attack, range 60 ft: 1d10+3+spell level Bludgeoning damage and "
            "reduces target Speed to 0 until the start of the insect's next turn."
        ),
    )
    abilities["giant_insect_venomous_spew"] = definition(
        id="giant_insect_venomous_spew",
        label="Venomous Spew",
        kind="class_feature",
        cost="bonus",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=10,
        touch=False,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon="giant_insect",
        delivery="save",
        save_ability="CON",
        requires_los=True,
        requires_seen=True,
        description=(
            "Bonus Action (Centipede only). One creature you can see within 10 ft "
            "makes a CON save vs caster DC or is Poisoned until the start of the "
            "insect's next turn."
        ),
    )
    abilities["giant_insect_command"] = definition(
        id="giant_insect_command",
        label="Command Giant Insect",
        kind="class_feature",
        cost="free",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=0,
        touch=False,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon="giant_insect",
        delivery="buff",
        requires_los=False,
        requires_seen=False,
        description=(
            "No action required. Issue a verbal command to your Giant Insect "
            "(Attack or Dodge/Avoid Danger). Without a command, it takes Dodge and "
            "avoids danger on its turn."
        ),
    )


def granted_followups(unit: Any) -> tuple[str, ...]:
    out: list[str] = []
    if getattr(unit, "concentrating_ability", None) == "giant_insect":
        out.append("giant_insect_command")
    meta = (getattr(unit, "spell_modifiers", None) or {}).get("giant_insect_meta")
    if isinstance(meta, dict):
        out.append("giant_insect_poison_jab")
        form = meta.get("form")
        if form == "spider":
            out.append("giant_insect_web_bolt")
        elif form == "centipede":
            out.append("giant_insect_venomous_spew")
    return tuple(out)
