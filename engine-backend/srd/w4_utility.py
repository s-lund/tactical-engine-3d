"""W4 exploration and tactical utility spells (7 icon-ready SRD 5.2 spells).

Canonical rules: Spell Descriptions (Light p. 144, Dancing Lights p. 121,
Detect Magic p. 123, Speak with Animals p. 164, Mage Hand p. 145, Knock p. 143,
Find Traps p. 131), Spellcasting → Rituals (p. 104), Wizard → Ritual Adept
(p. 78), and Rules Glossary → Influence (p. 184), rules/SRD_CC_v5.2.pdf;
attribution in NOTICE.
"""

from __future__ import annotations

from collections.abc import Iterable

from los import has_los, occluder_cells
from models import AreaEffect, CharacterRecord, Unit, Vec2

W4_UTILITY_SPELLS: frozenset[str] = frozenset({
    "light",
    "dancing_lights",
    "detect_magic",
    "speak_with_animals",
    "mage_hand",
    "knock",
    "find_traps",
})

W4_UTILITY_FOLLOWUPS: frozenset[str] = frozenset({
    "move_dancing_lights",
    "parley_beasts",
})

W4_UTILITY_AREAS: frozenset[str] = frozenset({
    "dancing_lights",
    "move_dancing_lights",
})

# Spellcasting → Rituals, rules/SRD_CC_v5.2.pdf p. 104: +10 minutes = 100 rounds.
RITUAL_SPELLS: frozenset[str] = frozenset({
    "alarm",
    "animal_messenger",
    "augury",
    "comprehend_languages",
    "detect_magic",
    "detect_poison_and_disease",
    "find_familiar",
    "floating_disk",
    "gentle_repose",
    "identify",
    "illusory_script",
    "locate_animals_or_plants",
    "magic_mouth",
    "purify_food_and_drink",
    "speak_with_animals",
    "unseen_servant",
})
RITUAL_EXTRA_ROUNDS = 100

MAGE_HAND_MAX_WEIGHT_LB = 10.0

# Exact combat disabled reasons (preserved for existing unit tests & truthful HUD copy).
LIGHT_LIT_REASON = "No objects to light in this fight."
DANCING_LIGHTS_LIT_REASON = "No lighting combat in this fight."
DETECT_MAGIC_EMPTY_REASON = "No magic auras to sense in this fight."
MAGE_HAND_EMPTY_REASON = "No objects to manipulate in this fight."
SPEAK_ANIMALS_EMPTY_REASON = "No Beasts to talk to in this fight."
KNOCK_COMBAT_REASON = "No objects to affect in this fight."
FIND_TRAPS_COMBAT_REASON = "Cast outside combat to sense traps."

# Item aura mapping grounded in SRD 5.2 Spell Descriptions / Magic Items.
# Cure Wounds is Abjuration (p. 121); Magic Missile is Evocation (p. 146).
MAGIC_ITEM_AURAS: dict[str, tuple[str, str]] = {
    "item.wand": ("Wand of Magic Missiles", "Evocation"),
    "wand_magic_missiles": ("Wand of Magic Missiles", "Evocation"),
    "item.potion_healing": ("Potion of Healing", "Abjuration"),
    "potion_healing": ("Potion of Healing", "Abjuration"),
}

# Authored nearby-room Beast perceptions (past day, SRD 5.2 p. 164).
BEAST_PARLEY_INTEL: dict[str, list[str]] = {
    "encounter.dogs": [
        "The scavenger dogs lower their hackles and retreat to the dry sacking.",
        "Through low whines they tell of the heavy iron-banded sluice gate west, "
        "two armed men watching from stone ledges over deeper water beyond it, "
        "and a cold wet figure that hums in the wheel pit.",
    ],
    "encounter.rats": [
        "The rat swarms scatter back into the spoil heaps and let you pass.",
        "Between sharp chittering they warn of a freezing shadow hanging above "
        "the winch shaft north and caged, weeping folk penned in the gallery east.",
    ],
}


def spell_school(spell_id: str) -> str | None:
    """Return the capitalized SRD 5.2 school of magic for a spell ID, if known."""
    from srd.spell_access import SPELLS

    row = SPELLS.get(spell_id)
    if not row:
        return None
    school = row.get("school")
    return str(school).title() if school else None


def item_magic_aura(item_id: str, srd_ref: str | None = None) -> tuple[str, str] | None:
    """Return (display_label, school) for an authored magical item, or None."""
    if item_id in MAGIC_ITEM_AURAS:
        return MAGIC_ITEM_AURAS[item_id]
    if srd_ref:
        ref = srd_ref.strip().lower()
        if "wand of magic missiles" in ref:
            return ("Wand of Magic Missiles", "Evocation")
        if "potion of healing" in ref:
            return ("Potion of Healing", "Abjuration")
    return None


def unit_ability_ids_readonly(unit: Unit) -> tuple[str, ...]:
    """Read-only ability ID lookup without mutating `unit` (safe inside refusal/action-list paths)."""
    from srd.abilities import ABILITIES, granted_ability_ids

    if unit.granted_abilities:
        return tuple(ability_id for ability_id in unit.granted_abilities if ability_id in ABILITIES)
    return granted_ability_ids(unit.kind, unit.class_kit)


def can_cast_ritual(
    unit: Unit,
    spell_id: str,
    record: CharacterRecord | None = None,
) -> bool:
    """Spellcasting → Rituals (p. 104) & Wizard → Ritual Adept (p. 78), SRD 5.2."""
    if spell_id not in RITUAL_SPELLS:
        return False

    if spell_id in unit_ability_ids_readonly(unit):
        return True
    # Wizard Level 1: Ritual Adept — cast any Ritual spell in spellbook without preparing it.
    if unit.class_kit == "wizard":
        sel = unit.spell_selection or (record.spell_selection if record is not None else None)
        if sel is not None:
            return spell_id in (sel.spellbook or []) or spell_id in (sel.savant or [])
    return False


def is_light_active(unit: Unit) -> bool:
    return "light" in unit.conditions or any(
        e.get("spell") == "light" for e in unit.status_sources
    )


def is_dancing_lights_active(unit: Unit) -> bool:
    return (
        "dancing_lights" in unit.conditions
        or unit.concentrating_ability == "dancing_lights"
        or any(a.ability_id == "dancing_lights" for a in unit.area_effects)
    )


def is_speak_with_animals_active(unit: Unit) -> bool:
    return "speak_with_animals" in unit.conditions or any(
        e.get("spell") == "speak_with_animals" for e in unit.status_sources
    )


def is_detect_magic_active(unit: Unit) -> bool:
    return (
        "detect_magic" in unit.conditions
        or unit.concentrating_ability == "detect_magic"
        or any(e.get("spell") == "detect_magic" for e in unit.status_sources)
    )


def unit_magical_light_label(unit: Unit) -> str | None:
    """Return a short label if this unit currently provides magical illumination."""
    if unit.hp <= 0 or unit.dead:
        return None
    from srd.w4_survival import is_continual_flame_lit

    if is_continual_flame_lit(unit):
        return "Continual Flame"
    if is_light_active(unit):
        return "Light"
    if is_dancing_lights_active(unit):
        return "Dancing Lights"
    if "produce_flame" in unit.conditions:
        return "Produce Flame"
    if "flame_blade" in unit.conditions:
        return "Flame Blade"
    if unit.sacred_weapon and unit.timed_conditions.get("sacred_weapon"):
        return "Sacred Weapon"
    return None


def dancing_lights_area_for(caster: Unit) -> AreaEffect | None:
    if caster.concentrating_ability != "dancing_lights":
        return None
    return next((a for a in caster.area_effects if a.ability_id == "dancing_lights"), None)


def dancing_lights_cells(
    origin: tuple[int, int],
    *,
    width: int,
    height: int,
    blockers: set[tuple[int, int]],
) -> list[Vec2]:
    """Dancing Lights p. 121: 10-ft radius (2 squares) of Dim Light around origin."""
    ox, oy = origin
    cells: list[Vec2] = []
    for x in range(width):
        for y in range(height):
            if max(abs(x - ox), abs(y - oy)) <= 2 and (x, y) not in blockers:
                if (x, y) == origin or has_los(origin, (x, y), blockers):
                    cells.append(Vec2(x=x, y=y))
    return cells


def _weapon_weight_lb(unit: Unit) -> float:
    import gear

    if unit.equipped_weapon_id and unit.equipped_weapon_id in gear.WEIGHTS:
        return float(gear.WEIGHTS[unit.equipped_weapon_id])
    # Fallback by attack name for diagnostic units without equipment_managed.
    slug = unit.attack_name.strip().lower().replace(" ", "_")
    if slug in gear.WEIGHTS:
        return float(gear.WEIGHTS[slug])
    return 3.0


def mage_hand_targets(game, caster: Unit) -> list[Unit]:
    """Mage Hand p. 145: retrieve a dropped item (<=10 lb) for an ally/self within 30 ft."""
    if caster.hp <= 0 or caster.dead:
        return []
    origin = (caster.position.x, caster.position.y)
    blockers = occluder_cells(
        (u for u in game.units.values() if u.controller == "scenery"),
        caster.id,
        "",
    )
    results: list[Unit] = []
    for unit in game.units.values():
        if unit.controller != caster.controller or unit.hp <= 0 or unit.dead:
            continue
        has_retrievable = False
        if unit.dropped_weapon and _weapon_weight_lb(unit) <= MAGE_HAND_MAX_WEIGHT_LB:
            drop_pt = (
                (unit.dropped_weapon_at.x, unit.dropped_weapon_at.y)
                if unit.dropped_weapon_at is not None
                else (unit.position.x, unit.position.y)
            )
            if (
                max(abs(drop_pt[0] - origin[0]), abs(drop_pt[1] - origin[1])) <= 6
                and max(abs(unit.position.x - origin[0]), abs(unit.position.y - origin[1])) <= 6
                and (drop_pt == origin or has_los(origin, drop_pt, blockers))
            ):
                has_retrievable = True
        if not has_retrievable and unit.dropped_held_items:
            import gear

            for held in unit.dropped_held_items:
                if float(gear.WEIGHTS.get(held.item_id, 2.0)) > MAGE_HAND_MAX_WEIGHT_LB:
                    continue
                drop_pt = (
                    (held.position.x, held.position.y)
                    if held.position is not None
                    else (unit.position.x, unit.position.y)
                )
                if (
                    max(abs(drop_pt[0] - origin[0]), abs(drop_pt[1] - origin[1])) <= 6
                    and max(abs(unit.position.x - origin[0]), abs(unit.position.y - origin[1])) <= 6
                    and (drop_pt == origin or has_los(origin, drop_pt, blockers))
                ):
                    has_retrievable = True
                    break
        if has_retrievable:
            results.append(unit)
    return results


def combat_magic_auras(game, caster: Unit) -> list[str]:
    """Detect Magic p. 123: sense magical effects & visible auras within 30 ft (6 sq)."""
    origin = (caster.position.x, caster.position.y)
    blockers = occluder_cells(
        (u for u in game.units.values() if u.controller == "scenery"),
        caster.id,
        "",
    )
    findings: list[str] = []
    unseen_schools: set[str] = set()

    for unit in game.units.values():
        if unit.controller == "scenery" or unit.dead:
            continue
        dist = max(abs(unit.position.x - origin[0]), abs(unit.position.y - origin[1]))
        if dist > 6:
            continue
        pos = (unit.position.x, unit.position.y)
        if pos != origin and not has_los(origin, pos, blockers):
            continue
        from srd.epic_boons import blindsight_range_squares, has_truesight_to
        is_hidden_invisible = (
            unit.controller != caster.controller
            and ("invisible" in unit.conditions or "hidden" in unit.conditions)
            and "see_invisibility" not in caster.conditions
            and not has_truesight_to(caster, unit)
            and dist > blindsight_range_squares(caster)
        )
        # Collect spell effects on this unit
        seen_spells: list[str] = []
        for src in unit.status_sources:
            sp = src.get("spell")
            if not sp or sp == "detect_magic":
                continue
            school = spell_school(sp)
            if school:
                if is_hidden_invisible:
                    unseen_schools.add(school)
                else:
                    label = sp.replace("_", " ").title()
                    entry = f"{label} ({school})"
                    if entry not in seen_spells:
                        seen_spells.append(entry)
        for cond in unit.conditions:
            if cond in ("detect_magic", "invisible", "hidden", "prone", "grappled",
                        "restrained", "poisoned", "blinded", "deafened", "frightened",
                        "paralyzed", "stunned", "unconscious", "incapacitated",
                        "charmed", "dodge", "disengage", "rage", "reckless_attack",
                        "drowning"):
                continue
            school = spell_school(cond)
            if school:
                if is_hidden_invisible:
                    unseen_schools.add(school)
                else:
                    label = cond.replace("_", " ").title()
                    entry = f"{label} ({school})"
                    if entry not in seen_spells:
                        seen_spells.append(entry)
        if "invisible" in unit.conditions and is_hidden_invisible:
            unseen_schools.add("Illusion")
        # Carried magic items (wand / healing potion) on visible units
        if not is_hidden_invisible:
            if unit.feature_uses.get("wand_charges", 0) > 0:
                seen_spells.append("Wand of Magic Missiles (Evocation)")
            if unit.feature_uses.get("potion_healing", 0) > 0:
                seen_spells.append("Potion of Healing (Abjuration)")
        if seen_spells:
            findings.append(f"{unit.name}: {', '.join(seen_spells)}")

    # Persistent spell areas within 30 ft
    for unit in game.units.values():
        for area in unit.area_effects:
            school = spell_school(area.ability_id)
            if not school:
                continue
            in_range = any(
                max(abs(t.x - origin[0]), abs(t.y - origin[1])) <= 6
                for t in (area.tiles or [area.origin])
            )
            if in_range:
                label = area.ability_id.replace("_", " ").title()
                findings.append(f"Area: {label} ({school})")

    if unseen_schools:
        schools = ", ".join(sorted(unseen_schools))
        findings.append(
            f"Unseen magical presence within 30 ft ({schools}; no visible aura)."
        )
    return findings


def combat_wild_beasts(units: Iterable[Unit]) -> list[Unit]:
    """Return living hostile Beasts in the combat encounter."""
    return [
        u
        for u in units
        if u.controller == "ai"
        and not u.bystander
        and not u.dead
        and u.hp > 0
        and not u.surrendered
        and u.creature_type == "beast"
    ]


def beast_parley_status(game, caster: Unit) -> tuple[bool, str | None]:
    """Check whether Speak with Animals → Parley with Beasts is legal right now."""
    if not is_speak_with_animals_active(caster):
        return False, "Cast Speak with Animals first."
    beasts = combat_wild_beasts(game.units.values())
    if not beasts:
        return False, SPEAK_ANIMALS_EMPTY_REASON
    if getattr(game, "w4_beast_parley_attempted", False):
        return False, "Already attempted to parley with these Beasts."
    # Check if any Beast in this encounter has already been injured or killed.
    all_beasts = [
        u for u in game.units.values()
        if u.controller == "ai" and not u.bystander and u.creature_type == "beast"
    ]
    if any(b.hp < b.hp_max or b.dead for b in all_beasts):
        return False, "Wounded Beasts will not parley."
    # Check if non-Beast hostile allies are fighting alongside them (e.g., mixed cultist fight).
    other_hostiles = [
        u for u in game.units.values()
        if u.controller == "ai" and not u.bystander and not u.dead and u.hp > 0
        and not u.surrendered and u.creature_type != "beast"
    ]
    if other_hostiles:
        return False, "Hostile non-Beast enemies remain in the fight."
    return True, None


def install(catalog: dict, cls) -> None:
    """Register the 7 W4 utility spells + 2 combat follow-up controls."""
    catalog["light"] = cls(
        id="light",
        label="Light",
        kind="cantrip",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=600,
        range_feet=5,
        touch=True,
        max_targets=1,
        target_filter="ally_or_self",
        multi_confirm=False,
        icon="light",
        delivery="buff",
        description=(
            "Action. Touch one willing ally's or your own worn/carried object: "
            "sheds Bright Light in a 20-ft radius and Dim Light for 20 ft beyond "
            "for 1 hour without occupying a hand. Ends if cast again."
        ),
        requires_los=False,
    )
    catalog["dancing_lights"] = cls(
        id="dancing_lights",
        label="Dancing Lights",
        kind="cantrip",
        cost="action",
        slot_level=0,
        concentration=True,
        duration_rounds=10,
        range_feet=120,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="dancing_lights",
        delivery="buff",
        description=(
            "Action. 120 ft. Create hovering lights shedding 10-ft-radius Dim Light. "
            "Move up to 60 ft as a Bonus Action on later turns. Concentration, up to 1 minute."
        ),
        requires_los=True,
    )
    catalog["move_dancing_lights"] = cls(
        id="move_dancing_lights",
        label="Move Dancing Lights",
        kind="class_feature",
        cost="bonus",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=120,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="dancing_lights",
        delivery="buff",
        description=(
            "Bonus Action. Move your Dancing Lights up to 60 ft to a visible point within 120 ft."
        ),
        requires_los=True,
    )
    catalog["detect_magic"] = cls(
        id="detect_magic",
        label="Detect Magic",
        kind="spell",
        cost="action",
        slot_level=1,
        concentration=True,
        duration_rounds=100,
        range_feet=30,
        touch=False,
        max_targets=1,
        target_filter="self",
        multi_confirm=False,
        icon="detect_magic",
        delivery="buff",
        description=(
            "Action (or 10-min Ritual in exploration). Sense magical effects within 30 ft "
            "and learn the school of visible auras; blocked by thin lead, stone, or metal. "
            "Concentration, up to 10 minutes."
        ),
        requires_los=False,
    )
    catalog["speak_with_animals"] = cls(
        id="speak_with_animals",
        label="Speak with Animals",
        kind="spell",
        cost="action",
        slot_level=1,
        concentration=False,
        duration_rounds=100,
        range_feet=0,
        touch=False,
        max_targets=1,
        target_filter="self",
        multi_confirm=False,
        icon="speak_with_animals",
        delivery="buff",
        description=(
            "Action (or 10-min Ritual in exploration). For 10 minutes you comprehend and "
            "speak with Beasts, unlocking Parley with Beasts (SRD Influence check) to calm "
            "undamaged wild Beasts and learn what they perceived nearby."
        ),
        requires_los=False,
    )
    catalog["parley_beasts"] = cls(
        id="parley_beasts",
        label="Parley with Beasts",
        kind="class_feature",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=0,
        touch=False,
        max_targets=1,
        target_filter="self",
        multi_confirm=False,
        icon="speak_with_animals",
        delivery="buff",
        description=(
            "Action (Speak with Animals). Make a DC 15 Animal Handling or Persuasion check "
            "(Advantage if offering rations) to calm undamaged wild Beasts and learn what "
            "they perceived nearby."
        ),
        requires_los=False,
    )
    catalog["mage_hand"] = cls(
        id="mage_hand",
        label="Mage Hand",
        kind="cantrip",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=10,
        range_feet=30,
        touch=False,
        max_targets=1,
        target_filter="ally_or_self",
        multi_confirm=False,
        icon="mage_hand",
        delivery="buff",
        description=(
            "Action. 30 ft. Spectral floating hand manipulates unlocked containers safely "
            "at range in exploration or retrieves a dropped light item (up to 10 lb) in combat."
        ),
        requires_los=True,
    )
    catalog["knock"] = cls(
        id="knock",
        label="Knock",
        kind="spell",
        cost="action",
        slot_level=2,
        concentration=False,
        duration_rounds=0,
        range_feet=60,
        touch=False,
        max_targets=0,
        target_filter="none",
        multi_confirm=False,
        icon="knock",
        delivery="sound",
        description=(
            "Action (exploration). 60 ft. Unlocks one mundane lock or unsticks a jammed gate "
            "with a loud knock audible up to 300 feet away."
        ),
        requires_los=False,
    )
    catalog["find_traps"] = cls(
        id="find_traps",
        label="Find Traps",
        kind="spell",
        cost="action",
        slot_level=2,
        concentration=False,
        duration_rounds=0,
        range_feet=120,
        touch=False,
        max_targets=0,
        target_filter="none",
        multi_confirm=False,
        icon="find_traps",
        delivery="buff",
        description=(
            "Action (exploration). 120 ft. Sense the presence and general nature of constructed "
            "traps in line of sight (does not reveal exact location or natural hazards)."
        ),
        requires_los=False,
    )
