"""All nine SRD 5.2 Character Species traits & innate spells (L1–L12).

Canonical source: Character Origins → Character Species, rules/SRD_CC_v5.2.pdf
pp. 83–86; attribution in repo-root NOTICE.

All durable species build data is stored in existing `Unit.level_choices`,
`Unit.feature_uses`, and `Unit.spell_modifiers["c5_species"]` so
`Unit.model_fields` and `CharacterRecord.model_fields` remain closed
(Schema-12 byte-compatible).
"""
from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from models import Unit
from srd.dice import Dice, ability_modifier
from srd.feature_rules import incapacitated
from srd.status import remove_status, sync_status

SPECIES_META_KEY = "c5_species"

SPECIES_ABILITY_IDS: frozenset[str] = frozenset({
    "breath_weapon",
    "draconic_flight",
    "stonecunning",
    "clouds_jaunt",
    "large_form",
    "adrenaline_rush",
    "fires_burn",
    "frosts_chill",
    "hills_tumble",
    "stones_endurance",
    "storms_thunder",
})

SPECIES_ICON_IDS: tuple[str, ...] = (
    "breath_weapon",
    "draconic_flight",
    "stonecunning",
    "clouds_jaunt",
    "stones_endurance",
    "storms_thunder",
    "large_form",
    "adrenaline_rush",
)

# Character Origins → Character Species → Dragonborn, rules/SRD_CC_v5.2.pdf p. 84.
DRACONIC_ANCESTRY_DAMAGE: dict[str, str] = {
    "black": "acid",
    "copper": "acid",
    "blue": "lightning",
    "bronze": "lightning",
    "brass": "fire",
    "gold": "fire",
    "red": "fire",
    "green": "poison",
    "silver": "cold",
    "white": "cold",
}

# Character Origins → Character Species → Tiefling, rules/SRD_CC_v5.2.pdf p. 86.
FIENDISH_LEGACY_RESISTANCE: dict[str, str] = {
    "abyssal": "poison",
    "chthonic": "necrotic",
    "infernal": "fire",
}

# Elven Lineages table, rules/SRD_CC_v5.2.pdf p. 85.
# Maps lineage -> (L1 cantrip, L3 spell, L5 spell)
ELVEN_LINEAGE_SPELLS: dict[str, tuple[str, str, str]] = {
    "drow": ("dancing_lights", "faerie_fire", "darkness"),
    "high_elf": ("prestidigitation", "detect_magic", "misty_step"),
    "wood_elf": ("druidcraft", "longstrider", "pass_without_trace"),
}

# Gnomish Lineage, rules/SRD_CC_v5.2.pdf p. 85.
GNOMISH_LINEAGE_CANTRIPS: dict[str, tuple[str, ...]] = {
    "forest_gnome": ("minor_illusion",),
    "rock_gnome": ("mending", "prestidigitation"),
}

# Fiendish Legacies table, rules/SRD_CC_v5.2.pdf p. 86.
# Maps legacy -> (L1 cantrip, L3 spell, L5 spell)
FIENDISH_LEGACY_SPELLS: dict[str, tuple[str, str, str]] = {
    "abyssal": ("poison_spray", "ray_of_sickness", "hold_person"),
    "chthonic": ("chill_touch", "false_life", "ray_of_enfeeblement"),
    "infernal": ("fire_bolt", "hellish_rebuke", "darkness"),
}

SIZE_RANK: dict[str, int] = {
    "tiny": 0,
    "small": 1,
    "medium": 2,
    "large": 3,
    "huge": 4,
    "gargantuan": 5,
}

SPECIES_SPELL_ABILITIES: tuple[str, ...] = ("intelligence", "wisdom", "charisma")


# ---------------------------------------------------------------------------
# Metadata accessors (works on Unit or CharacterRecord)
# ---------------------------------------------------------------------------


def unit_species_id(actor: Any) -> str:
    """Return canonical lowercase species id from level_choices or species_id."""
    lc = getattr(actor, "level_choices", None)
    if isinstance(lc, dict) and lc.get("species_id"):
        return str(lc["species_id"]).strip().lower()
    raw = getattr(actor, "species_id", "")
    if raw:
        return str(raw).strip().lower()
    # Grandfathered sandbox Wood Elf Rogue / Elf Mage defaults if kind implies elf.
    kind = str(getattr(actor, "kind", "") or "")
    if kind in {"elf_rogue", "elf_mage"}:
        return "elf"
    return ""


def unit_species_lineage(actor: Any) -> str:
    """Return canonical lowercase lineage / ancestry id (e.g. 'drow', 'red', 'stone', 'infernal')."""
    lc = getattr(actor, "level_choices", None)
    if isinstance(lc, dict) and lc.get("species_lineage"):
        return str(lc["species_lineage"]).strip().lower()
    raw = getattr(actor, "lineage", None)
    if raw:
        return str(raw).strip().lower()
    kind = str(getattr(actor, "kind", "") or "")
    if kind == "elf_rogue":
        return "wood_elf"
    if kind == "elf_mage":
        return "high_elf"
    return ""


def species_spell_ability(actor: Any) -> str:
    """Return INT/WIS/CHA chosen for Elven/Gnomish Lineage or Fiendish Legacy."""
    lc = getattr(actor, "level_choices", None)
    if isinstance(lc, dict):
        chosen = str(lc.get("species_spell_ability", "")).strip().lower()
        if chosen in SPECIES_SPELL_ABILITIES:
            return chosen
    # Sensible default matching the character's casting ability or highest mental score.
    cast_ab = str(getattr(actor, "spellcasting_ability", "") or "").strip().lower()
    if cast_ab in SPECIES_SPELL_ABILITIES:
        return cast_ab
    sp = unit_species_id(actor)
    if sp == "tiefling":
        return "charisma"
    if sp == "gnome":
        return "intelligence"
    best = max(
        SPECIES_SPELL_ABILITIES,
        key=lambda ab: int(getattr(actor, ab, 10) or 10),
    )
    return best


def _meta(unit: Unit) -> dict[str, Any]:
    raw = unit.spell_modifiers.get(SPECIES_META_KEY)
    return dict(raw) if isinstance(raw, dict) else {}


def _set_meta(unit: Unit, **updates: Any) -> dict[str, Any]:
    data = _meta(unit)
    for k, v in updates.items():
        if v is None:
            data.pop(k, None)
        else:
            data[k] = v
    if data:
        unit.spell_modifiers[SPECIES_META_KEY] = data
    else:
        unit.spell_modifiers.pop(SPECIES_META_KEY, None)
    return data


# ---------------------------------------------------------------------------
# Innate spells & free-cast tracking (Elven, Gnomish, Tiefling)
# ---------------------------------------------------------------------------


def species_innate_cantrips(actor: Any) -> list[str]:
    """Return cantrip ids granted by the character's species at level 1+."""
    sp = unit_species_id(actor)
    lin = unit_species_lineage(actor)
    if sp == "elf" and lin in ELVEN_LINEAGE_SPELLS:
        if lin == "high_elf":
            lc = getattr(actor, "level_choices", None) or {}
            custom = str(lc.get("high_elf_cantrip", "")).strip()
            return [custom or "prestidigitation"]
        return [ELVEN_LINEAGE_SPELLS[lin][0]]
    if sp == "gnome" and lin in GNOMISH_LINEAGE_CANTRIPS:
        return list(GNOMISH_LINEAGE_CANTRIPS[lin])
    if sp == "tiefling":
        out = ["thaumaturgy"]
        if lin in FIENDISH_LEGACY_SPELLS:
            out.append(FIENDISH_LEGACY_SPELLS[lin][0])
        return list(dict.fromkeys(out))
    return []


def species_innate_leveled_spells(actor: Any, level: int | None = None) -> list[str]:
    """Return always-prepared leveled spells granted by species at `level`."""
    sp = unit_species_id(actor)
    lin = unit_species_lineage(actor)
    lvl = int(level if level is not None else getattr(actor, "class_level", 1) or 1)
    out: list[str] = []
    if sp == "elf" and lin in ELVEN_LINEAGE_SPELLS:
        _, l3, l5 = ELVEN_LINEAGE_SPELLS[lin]
        if lvl >= 3:
            out.append(l3)
        if lvl >= 5:
            out.append(l5)
    elif sp == "gnome" and lin == "forest_gnome":
        out.append("speak_with_animals")
    elif sp == "tiefling" and lin in FIENDISH_LEGACY_SPELLS:
        _, l3, l5 = FIENDISH_LEGACY_SPELLS[lin]
        if lvl >= 3:
            out.append(l3)
        if lvl >= 5:
            out.append(l5)
    return out


def species_all_innate_spells(actor: Any, level: int | None = None) -> list[str]:
    return list(dict.fromkeys([
        *species_innate_cantrips(actor),
        *species_innate_leveled_spells(actor, level),
    ]))


def species_free_cast_key(spell_id: str) -> str:
    return f"species_spell_{spell_id}"


def species_free_cast_capacity(actor: Any, spell_id: str) -> int:
    """Return max free casts per Long Rest for a species-granted leveled spell."""
    if spell_id not in species_innate_leveled_spells(actor):
        return 0
    if unit_species_id(actor) == "gnome" and unit_species_lineage(actor) == "forest_gnome" and spell_id == "speak_with_animals":
        return max(2, int(getattr(actor, "proficiency_bonus", 2) or 2))
    return 1


def species_free_cast_available(unit: Unit, spell_id: str) -> bool:
    """True when `unit` has an unused species free cast of `spell_id`."""
    if spell_id not in species_innate_leveled_spells(unit):
        return False
    return int(unit.feature_uses.get(species_free_cast_key(spell_id), 0)) > 0


def consume_species_free_cast(unit: Unit, spell_id: str) -> bool:
    """Spend one species free cast of `spell_id` if available."""
    key = species_free_cast_key(spell_id)
    if species_free_cast_available(unit, spell_id):
        unit.feature_uses[key] = max(0, int(unit.feature_uses.get(key, 0)) - 1)
        return True
    return False


def species_ability_for_spell(unit: Unit, spell_id: str) -> str | None:
    """Return species spellcasting ability if `spell_id` is solely a species spell."""
    if spell_id not in species_all_innate_spells(unit):
        return None
    sel = unit.spell_selection
    if sel is not None and (
        spell_id in sel.cantrips
        or spell_id in sel.prepared
        or spell_id in sel.spellbook
        or spell_id in sel.savant
        or spell_id in sel.warrior_cantrips
    ):
        return None
    return species_spell_ability(unit)


# ---------------------------------------------------------------------------
# Passive & rule queries (resistances, saves, sleep immunity, Luck, sizing)
# ---------------------------------------------------------------------------


def species_damage_resistances(unit: Unit) -> set[str]:
    """Passive damage resistances granted by species traits (SRD 5.2 pp. 84, 86)."""
    sp = unit_species_id(unit)
    lin = unit_species_lineage(unit)
    out: set[str] = set()
    if sp == "dragonborn" and lin in DRACONIC_ANCESTRY_DAMAGE:
        out.add(DRACONIC_ANCESTRY_DAMAGE[lin])
    elif sp == "dwarf":
        out.add("poison")
    elif sp == "tiefling" and lin in FIENDISH_LEGACY_RESISTANCE:
        out.add(FIENDISH_LEGACY_RESISTANCE[lin])
    return out


def species_save_advantage(unit: Unit, ability: str, condition: str | None = None) -> bool:
    """True if species trait grants Advantage on this saving throw (SRD pp. 84–86)."""
    sp = unit_species_id(unit)
    if sp == "dwarf" and condition == "poisoned":
        return True
    if sp == "elf" and condition == "charmed":
        return True
    if sp == "gnome" and ability in {"INT", "WIS", "CHA"}:
        return True
    if sp == "halfling" and condition == "frightened":
        return True
    return False


def species_immune_magical_sleep(unit: Unit) -> bool:
    """Elf → Trance, rules/SRD_CC_v5.2.pdf p. 85: magic can't put you to sleep."""
    return unit_species_id(unit) == "elf" or not getattr(unit, "sleeps", True)


def is_halfling(unit: Any) -> bool:
    return unit_species_id(unit) == "halfling"


def halfling_luck_reroll(actor: Any, face: int, dice: Dice) -> tuple[int, bool]:
    """Halfling → Luck (p. 86): reroll natural 1 on a D20 Test once, must use new roll."""
    if face == 1 and is_halfling(actor):
        return dice.d20(), True
    return face, False


def halfling_can_pass_through(mover: Unit, occupant: Unit) -> bool:
    """Halfling → Halfling Nimbleness (p. 86): move through space of any larger creature."""
    if not is_halfling(mover):
        return False
    return SIZE_RANK.get(occupant.size, 2) > SIZE_RANK.get(mover.size, 1)


def halfling_naturally_stealthy(hider: Unit, units: Iterable[Unit]) -> bool:
    """Halfling → Naturally Stealthy (p. 86): Hide when adjacent to a larger creature."""
    if not is_halfling(hider):
        return False
    h_rank = SIZE_RANK.get(hider.size, 1)
    from srd.grapple import distance as fp_dist
    for other in units:
        if other.id == hider.id or other.hp <= 0 or other.controller == "scenery":
            continue
        if SIZE_RANK.get(other.size, 2) > h_rank and fp_dist(hider, other) <= 1:
            return True
    return False


def goliath_powerful_build(actor: Any) -> bool:
    """Goliath → Powerful Build (p. 86): Adv on Grapple escape; 2× carry capacity."""
    return unit_species_id(actor) == "goliath"


def has_stonecunning_tremorsense(unit: Unit) -> bool:
    """Dwarf → Stonecunning (p. 84): Tremorsense 60 ft while active."""
    return "stonecunning" in unit.conditions or "tremorsense" in unit.senses


def dragonborn_breath_dice(level: int) -> int:
    """Dragonborn → Breath Weapon (p. 84): 1d10, L5 2d10, L11 3d10, L17 4d10."""
    if level >= 17:
        return 4
    if level >= 11:
        return 3
    if level >= 5:
        return 2
    return 1


def dragonborn_breath_damage_type(unit: Unit) -> str:
    return DRACONIC_ANCESTRY_DAMAGE.get(unit_species_lineage(unit), "fire")


def dragonborn_breath_dc(unit: Unit) -> int:
    """DC 8 + CON mod + Proficiency Bonus (p. 84)."""
    return 8 + ability_modifier(unit.constitution) + unit.proficiency_bonus


def species_speed_bonus_squares(unit: Unit) -> int:
    """Goliath Large Form (+10 ft = +2 squares, p. 86)."""
    return 2 if "large_form" in unit.conditions else 0


# ---------------------------------------------------------------------------
# Synchronization, resource capacity, and rest recovery
# ---------------------------------------------------------------------------


def species_feature_capacity(unit: Unit) -> dict[str, int]:
    """Return max uses of all species limited-use resources for `unit`."""
    sp = unit_species_id(unit)
    lin = unit_species_lineage(unit)
    pb = max(2, int(unit.proficiency_bonus or 2))
    lvl = max(1, int(unit.class_level or 1))
    caps: dict[str, int] = {}
    if sp == "dragonborn":
        caps["breath_weapon"] = pb
        if lvl >= 5:
            caps["draconic_flight"] = 1
    elif sp == "dwarf":
        caps["stonecunning"] = pb
    elif sp == "goliath":
        if lin in {"cloud", "fire", "frost", "hill", "stone", "storm"}:
            caps["giant_ancestry"] = pb
        if lvl >= 5:
            caps["large_form"] = 1
    elif sp == "orc":
        caps["adrenaline_rush"] = pb
        caps["relentless_endurance"] = 1
    for spell_id in species_innate_leveled_spells(unit, lvl):
        caps[species_free_cast_key(spell_id)] = species_free_cast_capacity(unit, spell_id)
    return caps


def species_active_abilities(unit: Unit) -> list[str]:
    """Active HUD ability ids granted directly by species traits."""
    sp = unit_species_id(unit)
    lin = unit_species_lineage(unit)
    lvl = max(1, int(unit.class_level or 1))
    out: list[str] = []
    if sp == "dragonborn":
        out.append("breath_weapon")
        if lvl >= 5:
            out.append("draconic_flight")
    elif sp == "dwarf":
        out.append("stonecunning")
    elif sp == "goliath":
        if lin == "cloud":
            out.append("clouds_jaunt")
        if lvl >= 5:
            out.append("large_form")
    elif sp == "orc":
        out.append("adrenaline_rush")
    out.extend(species_all_innate_spells(unit, lvl))
    return list(dict.fromkeys(out))


def sync_species_traits(unit: Unit, *, initialize_uses: bool = False) -> None:
    """Sync passive traits, innate spells, active buttons, and uses onto `unit`."""
    sp = unit_species_id(unit)
    if not sp:
        return
    # Keep Unit.species_id untouched (exclude=True arena-only identity; BM persistence contract).
    if species_immune_magical_sleep(unit):
        unit.sleeps = False
    for r in species_damage_resistances(unit):
        if r not in unit.damage_resistances:
            unit.damage_resistances = [*unit.damage_resistances, r]
    # Add species active buttons & innate spells onto granted_abilities without duplicates.
    for aid in species_active_abilities(unit):
        if aid not in unit.granted_abilities:
            unit.granted_abilities = [*unit.granted_abilities, aid]
    # Initialize missing limited-use keys when spawning or advancing.
    caps = species_feature_capacity(unit)
    for key, cap in caps.items():
        if key not in unit.feature_uses or initialize_uses:
            unit.feature_uses[key] = cap
        elif unit.feature_uses[key] > cap:
            unit.feature_uses[key] = cap
    # Human Resourceful (p. 86): starts with Heroic Inspiration on fresh creation/Long Rest.
    if sp == "human" and initialize_uses and "heroic_inspiration" not in unit.feature_uses:
        unit.feature_uses["heroic_inspiration"] = 1


def recover_species_short_rest(unit: Unit) -> None:
    """Short Rest species recovery (Orc Adrenaline Rush, SRD 5.2 p. 86)."""
    if unit.dead or unit.hp <= 0:
        return
    if unit_species_id(unit) == "orc":
        unit.feature_uses["adrenaline_rush"] = max(2, int(unit.proficiency_bonus or 2))


def recover_species_long_rest(unit: Unit) -> None:
    """Long Rest species recovery across all 9 species (SRD 5.2 pp. 84–86)."""
    if unit.dead or unit.hp <= 0:
        return
    caps = species_feature_capacity(unit)
    for key, cap in caps.items():
        unit.feature_uses[key] = cap
    if unit_species_id(unit) == "human":
        unit.feature_uses["heroic_inspiration"] = 1


def species_summary_lines(actor: Any) -> list[str]:
    """Human-readable passive/active trait summary for CharacterSummary / LevelUpPanel."""
    sp = unit_species_id(actor)
    lin = unit_species_lineage(actor)
    lvl = max(1, int(getattr(actor, "class_level", 1) or 1))
    if sp == "dragonborn":
        dtype = DRACONIC_ANCESTRY_DAMAGE.get(lin, "fire").title()
        dice_n = dragonborn_breath_dice(lvl)
        lines = [
            f"Draconic Ancestry ({lin.title() or 'Red'}): {dtype} Resistance and {dice_n}d10 {dtype} Breath Weapon (15-ft Cone or 30-ft Line, PB/Long Rest).",
        ]
        if lvl >= 5:
            lines.append("Draconic Flight: Bonus Action spectral wings (Fly Speed = Speed for 10 minutes, 1/Long Rest).")
        return lines
    if sp == "dwarf":
        return [
            "Dwarven Resilience: Poison Resistance and Advantage on saves against Poisoned.",
            "Dwarven Toughness: +1 maximum HP per level.",
            "Stonecunning: Bonus Action Tremorsense 60 ft on stone for 10 minutes (PB/Long Rest).",
        ]
    if sp == "elf":
        spells = ", ".join(s.replace("_", " ").title() for s in species_all_innate_spells(actor, lvl))
        return [
            "Fey Ancestry & Trance: Advantage on saves against Charmed; magic cannot put you to sleep.",
            f"Elven Lineage ({lin.replace('_', ' ').title() or 'High Elf'}, {species_spell_ability(actor).title()}): {spells}.",
        ]
    if sp == "gnome":
        spells = ", ".join(s.replace("_", " ").title() for s in species_all_innate_spells(actor, lvl))
        return [
            "Gnomish Cunning: Advantage on Intelligence, Wisdom, and Charisma saving throws.",
            f"Gnomish Lineage ({lin.replace('_', ' ').title() or 'Forest Gnome'}, {species_spell_ability(actor).title()}): {spells}.",
        ]
    if sp == "goliath":
        anc_names = {
            "cloud": "Cloud's Jaunt (Bonus Action 30-ft teleport)",
            "fire": "Fire's Burn (+1d10 Fire on weapon hit)",
            "frost": "Frost's Chill (+1d6 Cold and −10 ft Speed on weapon hit)",
            "hill": "Hill's Tumble (knock Large or smaller Prone on weapon hit)",
            "stone": "Stone's Endurance (Reaction reduce damage by 1d12 + CON)",
            "storm": "Storm's Thunder (Reaction deal 1d8 Thunder within 60 ft when damaged)",
        }
        lines = [
            f"Giant Ancestry ({anc_names.get(lin, lin.title())}, PB/Long Rest) and Powerful Build (Advantage on Grapple escape, 2× carrying capacity).",
        ]
        if lvl >= 5:
            lines.append("Large Form: Bonus Action grow to Large (2×2) for 10 minutes (+10 ft Speed, Advantage on Strength checks, 1/Long Rest).")
        return lines
    if sp == "halfling":
        return [
            "Brave (Advantage vs Frightened), Luck (reroll natural 1 on D20 Tests), Halfling Nimbleness, and Naturally Stealthy.",
        ]
    if sp == "human":
        return [
            "Resourceful (Heroic Inspiration after every Long Rest), Skillful (+1 skill), and Versatile (+1 Origin feat).",
        ]
    if sp == "orc":
        return [
            "Adrenaline Rush (Bonus Action Dash + PB Temp HP, PB/Short or Long Rest) and Relentless Endurance (drop to 1 HP instead of 0, 1/Long Rest).",
        ]
    if sp == "tiefling":
        res = FIENDISH_LEGACY_RESISTANCE.get(lin, "fire").title()
        spells = ", ".join(s.replace("_", " ").title() for s in species_all_innate_spells(actor, lvl))
        return [
            f"Fiendish Legacy ({lin.title() or 'Infernal'}, {species_spell_ability(actor).title()}): {res} Resistance; {spells}.",
        ]
    return []


# ---------------------------------------------------------------------------
# Catalog registration (install_c5_species_abilities)
# ---------------------------------------------------------------------------


def install_c5_species_abilities(abilities_map: dict, ability_cls) -> None:
    """Register active SRD 5.2 species abilities into `srd.abilities.ABILITIES`."""
    specs = [
        ability_cls(
            id="breath_weapon",
            label="Breath Weapon",
            kind="class_feature",
            cost="action",
            slot_level=0,
            concentration=False,
            duration_rounds=0,
            range_feet=30,
            touch=False,
            max_targets=0,
            target_filter="area",
            multi_confirm=False,
            icon="breath_weapon",
            delivery="column",
            save_ability="DEX",
            resource="breath_weapon",
            resource_cost=1,
            description=(
                "Dragonborn trait (SRD 5.2 p. 84). Replaces one Attack or spends your Action: "
                "exhale a 15-ft Cone or 30-ft Line (5 ft wide) of ancestry energy. "
                "DEX save (DC 8 + CON + PB): 1d10 (2d10 L5, 3d10 L11) damage, half on success."
            ),
        ),
        ability_cls(
            id="draconic_flight",
            label="Draconic Flight",
            kind="class_feature",
            cost="bonus",
            slot_level=0,
            concentration=False,
            duration_rounds=100,
            range_feet=0,
            touch=False,
            max_targets=0,
            target_filter="self",
            multi_confirm=False,
            icon="draconic_flight",
            delivery="buff",
            resource="draconic_flight",
            resource_cost=1,
            description=(
                "Dragonborn Level 5 trait (SRD 5.2 p. 84). Bonus Action: sprout spectral wings "
                "for 10 minutes, gaining a Fly Speed equal to your Speed (1/Long Rest)."
            ),
        ),
        ability_cls(
            id="stonecunning",
            label="Stonecunning",
            kind="class_feature",
            cost="bonus",
            slot_level=0,
            concentration=False,
            duration_rounds=100,
            range_feet=0,
            touch=False,
            max_targets=0,
            target_filter="self",
            multi_confirm=False,
            icon="stonecunning",
            delivery="buff",
            resource="stonecunning",
            resource_cost=1,
            description=(
                "Dwarf trait (SRD 5.2 p. 84). Bonus Action: gain Tremorsense 60 ft for 10 minutes "
                "on stone surfaces, detecting Hidden and Invisible grounded creatures (PB/Long Rest)."
            ),
        ),
        ability_cls(
            id="clouds_jaunt",
            label="Cloud's Jaunt",
            kind="class_feature",
            cost="bonus",
            slot_level=0,
            concentration=False,
            duration_rounds=0,
            range_feet=30,
            touch=False,
            max_targets=0,
            target_filter="empty_tile",
            multi_confirm=False,
            icon="clouds_jaunt",
            delivery="buff",
            resource="giant_ancestry",
            resource_cost=1,
            description=(
                "Goliath Giant Ancestry (SRD 5.2 p. 85). Bonus Action: magically teleport up to "
                "30 feet to an unoccupied space you can see (PB/Long Rest)."
            ),
        ),
        ability_cls(
            id="large_form",
            label="Large Form",
            kind="class_feature",
            cost="bonus",
            slot_level=0,
            concentration=False,
            duration_rounds=100,
            range_feet=0,
            touch=False,
            max_targets=0,
            target_filter="self",
            multi_confirm=False,
            icon="large_form",
            delivery="buff",
            resource="large_form",
            resource_cost=1,
            description=(
                "Goliath Level 5 trait (SRD 5.2 p. 86). Bonus Action: grow to Large size (2×2) "
                "for 10 minutes, gaining +10 ft Speed and Advantage on Strength checks (1/Long Rest)."
            ),
        ),
        ability_cls(
            id="adrenaline_rush",
            label="Adrenaline Rush",
            kind="class_feature",
            cost="bonus",
            slot_level=0,
            concentration=False,
            duration_rounds=0,
            range_feet=0,
            touch=False,
            max_targets=0,
            target_filter="self",
            multi_confirm=False,
            icon="adrenaline_rush",
            delivery="buff",
            resource="adrenaline_rush",
            resource_cost=1,
            description=(
                "Orc trait (SRD 5.2 p. 86). Bonus Action: take the Dash action and gain Temporary "
                "Hit Points equal to your Proficiency Bonus (PB/Short or Long Rest)."
            ),
        ),
    ]
    for spec in specs:
        abilities_map[spec.id] = spec


def species_disabled_reason(caster: Unit, ability, units: Iterable[Unit]) -> str | None:
    """Return contextual unavailability reason for species abilities, or None if usable."""
    aid = ability.id
    if aid == "breath_weapon":
        if unit_species_id(caster) != "dragonborn":
            return "Breath Weapon requires a Dragonborn."
    elif aid == "draconic_flight":
        if unit_species_id(caster) != "dragonborn" or caster.class_level < 5:
            return "Draconic Flight requires a Level 5+ Dragonborn."
        if "draconic_flight" in caster.conditions:
            return "Draconic Flight is already active."
    elif aid == "stonecunning":
        if unit_species_id(caster) != "dwarf":
            return "Stonecunning requires a Dwarf."
    elif aid == "clouds_jaunt":
        if unit_species_id(caster) != "goliath" or unit_species_lineage(caster) != "cloud":
            return "Cloud's Jaunt requires a Cloud Giant Ancestry Goliath."
    elif aid == "large_form":
        if unit_species_id(caster) != "goliath" or caster.class_level < 5:
            return "Large Form requires a Level 5+ Goliath."
        if "large_form" in caster.conditions:
            return "Large Form is already active."
    elif aid == "adrenaline_rush":
        if unit_species_id(caster) != "orc":
            return "Adrenaline Rush requires an Orc."
    return None
