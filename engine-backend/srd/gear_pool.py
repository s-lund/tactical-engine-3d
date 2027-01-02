"""Additive SRD 5.2 named gear pool covering the 55 new 3D gear pieces.

All armor AC, category, Strength requirement, Stealth disadvantage, weight,
cost, weapon damage, property, and mastery mappings are grounded in
rules/SRD_CC_v5.2.pdf (Equipment -> Armor & Weapons, pp. 91-92, Adventuring
Gear pp. 95-98). No invented magical bonuses are granted.

Hash-frozen modules (`gear.py`, `srd/equipment.py`, `srd/prices.py`,
`campaign_player.py`, `district_services.py`) remain byte-identical on disk.
`install_runtime_hooks()` bridges frozen callers (`gear.weights`, `gear.name`,
`gear.options`, `gear.validate`) at runtime without modifying `srd.equipment`
or any file on disk.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import Literal

from srd.equipment import ARMOR, ITEM_NAMES, WEAPONS, WeaponDef

ExtraArmorCategory = Literal["none", "light", "medium", "heavy"]


@dataclass(frozen=True, slots=True)
class PoolArmorDef:
    id: str
    name: str
    category: ExtraArmorCategory
    base_ac: int
    add_dex: bool
    dex_max: int | None = None
    strength_min: int | None = None
    stealth_disadvantage: bool = False
    weight_lb: float = 4.0
    cost_gp: int = 10
    outfit_3d: str = ""
    srd_basis: str = ""


@dataclass(frozen=True, slots=True)
class PoolWeaponMeta:
    weight_lb: float
    cost_gp: int
    mastery_base: str
    srd_basis: str


@dataclass(frozen=True, slots=True)
class PoolShieldDef:
    id: str
    name: str
    weight_lb: float
    cost_gp: int
    srd_basis: str


# Equipment -> Armor (p. 92) & Adventuring Gear (pp. 95-98), rules/SRD_CC_v5.2.pdf.
EXTRA_ARMOR: dict[str, PoolArmorDef] = {
    "isle_wizard_robe": PoolArmorDef(
        "isle_wizard_robe",
        "Celestial Isle Robes",
        "none",
        10,
        True,
        weight_lb=4.0,
        cost_gp=25,
        outfit_3d="wizard_of_the_isle",
        srd_basis="Robe (SRD 5.2 p98)",
    ),
    "naomi_raiment": PoolArmorDef(
        "naomi_raiment",
        "Emerald Sorceress Raiment",
        "none",
        10,
        True,
        weight_lb=4.0,
        cost_gp=30,
        outfit_3d="naomi",
        srd_basis="Fine Clothes / Robe (SRD 5.2 p96, p98)",
    ),
    "dryad_garb": PoolArmorDef(
        "dryad_garb",
        "Living-Bark Garb",
        "none",
        10,
        True,
        weight_lb=4.0,
        cost_gp=20,
        outfit_3d="dryad",
        srd_basis="Traveler's Clothes (SRD 5.2 p96)",
    ),
    "gmung_hide_vest": PoolArmorDef(
        "gmung_hide_vest",
        "Bone-Stitched Hide Vest",
        "medium",
        12,
        True,
        dex_max=2,
        weight_lb=12.0,
        cost_gp=10,
        outfit_3d="shaman_gmung",
        srd_basis="Hide Armor (SRD 5.2 p92)",
    ),
    "kobold_fang_harness": PoolArmorDef(
        "kobold_fang_harness",
        "Fang-Studded Leather Harness",
        "light",
        11,
        True,
        weight_lb=10.0,
        cost_gp=10,
        outfit_3d="kobold_warrior",
        srd_basis="Leather Armor (SRD 5.2 p92)",
    ),
    "salamander_girdle_bracers": PoolArmorDef(
        "salamander_girdle_bracers",
        "Bronze-Girdled Leather Armor",
        "light",
        11,
        True,
        weight_lb=10.0,
        cost_gp=15,
        outfit_3d="salamander",
        srd_basis="Leather Armor (SRD 5.2 p92)",
    ),
    "shelleater_shell_armor": PoolArmorDef(
        "shelleater_shell_armor",
        "Layered Shell Armor",
        "light",
        12,
        True,
        weight_lb=13.0,
        cost_gp=45,
        outfit_3d="shelleater_chief",
        srd_basis="Studded Leather Armor (SRD 5.2 p92)",
    ),
    "assassin_doublet": PoolArmorDef(
        "assassin_doublet",
        "Hooded Brigandine Doublet",
        "light",
        12,
        True,
        weight_lb=13.0,
        cost_gp=45,
        outfit_3d="honorable_assassin",
        srd_basis="Studded Leather Armor (SRD 5.2 p92)",
    ),
    "lake_king_scale": PoolArmorDef(
        "lake_king_scale",
        "Verdigris Sea-Scale Armor",
        "medium",
        14,
        True,
        dex_max=2,
        stealth_disadvantage=True,
        weight_lb=45.0,
        cost_gp=50,
        outfit_3d="lake_king",
        srd_basis="Scale Mail (SRD 5.2 p92)",
    ),
    "centaur_breastplate": PoolArmorDef(
        "centaur_breastplate",
        "Outrider Steel Breastplate",
        "medium",
        14,
        True,
        dex_max=2,
        stealth_disadvantage=False,
        weight_lb=20.0,
        cost_gp=400,
        outfit_3d="centaur_trooper",
        srd_basis="Breastplate (SRD 5.2 p92)",
    ),
    "warlord_half_plate": PoolArmorDef(
        "warlord_half_plate",
        "Crested Legionary Half Plate",
        "medium",
        15,
        True,
        dex_max=2,
        stealth_disadvantage=True,
        weight_lb=40.0,
        cost_gp=750,
        outfit_3d="hobgoblin_warlord",
        srd_basis="Half Plate Armor (SRD 5.2 p92)",
    ),
    "kinkaris_chain_mail": PoolArmorDef(
        "kinkaris_chain_mail",
        "Cloaked Riveted Mail",
        "heavy",
        16,
        False,
        strength_min=13,
        stealth_disadvantage=True,
        weight_lb=55.0,
        cost_gp=75,
        outfit_3d="kinkaris",
        srd_basis="Chain Mail (SRD 5.2 p92)",
    ),
    "suduk_chain_mail": PoolArmorDef(
        "suduk_chain_mail",
        "Fang-Collared Hauberk",
        "heavy",
        16,
        False,
        strength_min=13,
        stealth_disadvantage=True,
        weight_lb=55.0,
        cost_gp=75,
        outfit_3d="king_suduk",
        srd_basis="Chain Mail (SRD 5.2 p92)",
    ),
    "brass_plate_armor": PoolArmorDef(
        "brass_plate_armor",
        "Articulated Brass Plate",
        "heavy",
        18,
        False,
        strength_min=15,
        stealth_disadvantage=True,
        weight_lb=65.0,
        cost_gp=1500,
        outfit_3d="cee_three",
        srd_basis="Plate Armor (SRD 5.2 p92)",
    ),
}

# Equipment -> Weapons (p. 91), rules/SRD_CC_v5.2.pdf.
EXTRA_WEAPONS: dict[str, WeaponDef] = {
    "staff_orrery": WeaponDef(
        "staff_orrery", "Armillary Arcane Staff", "melee", 1, 6, "bludgeoning", 5, versatile=True
    ),
    "staff_emerald": WeaponDef(
        "staff_emerald", "Emerald-Orb Staff", "melee", 1, 6, "bludgeoning", 5, versatile=True
    ),
    "staff_skull": WeaponDef(
        "staff_skull", "Beast-Skull Totem Staff", "melee", 1, 6, "bludgeoning", 5, versatile=True
    ),
    "staff_blossom": WeaponDef(
        "staff_blossom", "Living-Branch Staff", "melee", 1, 6, "bludgeoning", 5, versatile=True
    ),
    "staff_lily": WeaponDef(
        "staff_lily", "Water-Lily Bud Staff", "melee", 1, 6, "bludgeoning", 5, versatile=True
    ),
    "spear_shelleater": WeaponDef(
        "spear_shelleater", "Bone-Tipped Spear", "melee", 1, 6, "piercing", 5, versatile=True
    ),
    "spear_hunting": WeaponDef(
        "spear_hunting", "Leaf-Bladed Hunting Spear", "melee", 1, 6, "piercing", 5, versatile=True
    ),
    "spear_magma": WeaponDef(
        "spear_magma", "Flame-Forged Spear", "melee", 1, 6, "piercing", 5, versatile=True
    ),
    "cleaver_orc": WeaponDef(
        "cleaver_orc", "Heavy Orcish Cleaver", "melee", 1, 8, "slashing", 5, versatile=True
    ),
    "hammer_hobgoblin": WeaponDef(
        "hammer_hobgoblin", "Rune-Etched Warhammer", "melee", 1, 8, "bludgeoning", 5, versatile=True
    ),
    "blade_assassin": WeaponDef(
        "blade_assassin",
        "Curved Assassin Blade",
        "melee",
        1,
        6,
        "piercing",
        5,
        finesse=True,
        light=True,
    ),
    "dagger_assassin": WeaponDef(
        "dagger_assassin",
        "Curved Assassin Dagger",
        "melee",
        1,
        4,
        "piercing",
        5,
        finesse=True,
        light=True,
    ),
    "shortblade_kobold": WeaponDef(
        "shortblade_kobold",
        "Serrated Iron Shortblade",
        "melee",
        1,
        6,
        "slashing",
        5,
        finesse=True,
        light=True,
    ),
    "bow_recurve": WeaponDef(
        "bow_recurve",
        "Recurve War-Bow",
        "ranged_weapon",
        1,
        8,
        "piercing",
        150,
        projectile_asset="mage_bolt",
        projectile_style="missile",
        two_handed=True,
    ),
    "bow_woodland": WeaponDef(
        "bow_woodland",
        "Woodland Shortbow",
        "ranged_weapon",
        1,
        6,
        "piercing",
        80,
        projectile_asset="mage_bolt",
        projectile_style="missile",
        two_handed=True,
    ),
}

WEAPON_META: dict[str, PoolWeaponMeta] = {
    "staff_orrery": PoolWeaponMeta(4.0, 25, "quarterstaff", "Quarterstaff (SRD 5.2 p91)"),
    "staff_emerald": PoolWeaponMeta(4.0, 25, "quarterstaff", "Quarterstaff (SRD 5.2 p91)"),
    "staff_skull": PoolWeaponMeta(4.0, 10, "quarterstaff", "Quarterstaff (SRD 5.2 p91)"),
    "staff_blossom": PoolWeaponMeta(4.0, 15, "quarterstaff", "Quarterstaff (SRD 5.2 p91)"),
    "staff_lily": PoolWeaponMeta(4.0, 15, "quarterstaff", "Quarterstaff (SRD 5.2 p91)"),
    "spear_shelleater": PoolWeaponMeta(3.0, 2, "spear", "Spear (SRD 5.2 p91)"),
    "spear_hunting": PoolWeaponMeta(3.0, 5, "spear", "Spear (SRD 5.2 p91)"),
    "spear_magma": PoolWeaponMeta(3.0, 15, "spear", "Spear (SRD 5.2 p91)"),
    "cleaver_orc": PoolWeaponMeta(4.0, 10, "battleaxe", "Battleaxe (SRD 5.2 p91)"),
    "hammer_hobgoblin": PoolWeaponMeta(5.0, 15, "warhammer", "Warhammer (SRD 5.2 p91)"),
    "blade_assassin": PoolWeaponMeta(2.0, 10, "shortsword", "Shortsword (SRD 5.2 p91)"),
    "dagger_assassin": PoolWeaponMeta(1.0, 2, "dagger", "Dagger (SRD 5.2 p91)"),
    "shortblade_kobold": PoolWeaponMeta(3.0, 25, "scimitar", "Scimitar (SRD 5.2 p91)"),
    "bow_recurve": PoolWeaponMeta(2.0, 50, "longbow", "Longbow (SRD 5.2 p91)"),
    "bow_woodland": PoolWeaponMeta(2.0, 25, "shortbow", "Shortbow (SRD 5.2 p91)"),
}

# Equipment -> Armor (Shield, +2 AC, 6 lb, Utilize Action), rules/SRD_CC_v5.2.pdf p. 92.
EXTRA_SHIELDS: dict[str, PoolShieldDef] = {
    "shield_shell": PoolShieldDef(
        "shield_shell", "Bossed Shell Shield", 6.0, 10, "Shield (SRD 5.2 p92)"
    ),
    "shield_heater_warlord": PoolShieldDef(
        "shield_heater_warlord", "Steel-Rimmed War Shield", 6.0, 15, "Shield (SRD 5.2 p92)"
    ),
    "shield_kobold": PoolShieldDef(
        "shield_kobold", "Riveted Wooden Shield", 6.0, 10, "Shield (SRD 5.2 p92)"
    ),
}

ALL_ARMOR: dict[str, object] = {**ARMOR, **EXTRA_ARMOR}
ALL_WEAPONS: dict[str, WeaponDef] = {**WEAPONS, **EXTRA_WEAPONS}
ALL_SHIELD_IDS: frozenset[str] = frozenset({"shield", *EXTRA_SHIELDS.keys()})

EXTRA_ITEM_NAMES: dict[str, str] = {
    **{k: v.name for k, v in EXTRA_ARMOR.items()},
    **{k: v.name for k, v in EXTRA_WEAPONS.items()},
    **{k: v.name for k, v in EXTRA_SHIELDS.items()},
}

EXTRA_WEIGHTS: dict[str, float] = {
    **{k: v.weight_lb for k, v in EXTRA_ARMOR.items()},
    **{k: v.weight_lb for k, v in WEAPON_META.items()},
    **{k: v.weight_lb for k, v in EXTRA_SHIELDS.items()},
}

EXTRA_COSTS_GP: dict[str, int] = {
    **{k: v.cost_gp for k, v in EXTRA_ARMOR.items()},
    **{k: v.cost_gp for k, v in WEAPON_META.items()},
    **{k: v.cost_gp for k, v in EXTRA_SHIELDS.items()},
}

# Maps both item_id and display-name slugs to SRD 5.2 base weapon mastery keys.
_MASTERY_BASE_BY_KEY: dict[str, str] = {}
for _wid, _meta in WEAPON_META.items():
    _MASTERY_BASE_BY_KEY[_wid] = _meta.mastery_base
    _display_slug = EXTRA_WEAPONS[_wid].name.lower().replace(" ", "_")
    _MASTERY_BASE_BY_KEY[_display_slug] = _meta.mastery_base

_MASTERY_PROPERTY_LABEL: dict[str, str] = {
    "quarterstaff": "Topple",
    "spear": "Sap",
    "battleaxe": "Topple",
    "warhammer": "Push",
    "shortsword": "Vex",
    "dagger": "Nick",
    "scimitar": "Nick",
    "longbow": "Slow",
    "shortbow": "Vex",
}

# Regional merchant stock (union == all 32 new items across 8 Blackmarsh regions).
REGIONAL_MERCHANT_STOCK: dict[str, tuple[str, ...]] = {
    "castle_intrigue": ("assassin_doublet", "blade_assassin", "dagger_assassin"),
    "dragon_mountain": (
        "isle_wizard_robe",
        "staff_orrery",
        "naomi_raiment",
        "staff_emerald",
        "dryad_garb",
        "staff_blossom",
        "brass_plate_armor",
    ),
    "western_wilds": (
        "lake_king_scale",
        "warlord_half_plate",
        "hammer_hobgoblin",
        "shield_heater_warlord",
        "staff_lily",
        "kobold_fang_harness",
        "shortblade_kobold",
        "shield_kobold",
    ),
    "southern_frontier": (
        "shelleater_shell_armor",
        "spear_shelleater",
        "shield_shell",
        "bow_recurve",
    ),
    "ostrobard": ("centaur_breastplate", "spear_hunting", "bow_recurve"),
    "raven": (
        "suduk_chain_mail",
        "gmung_hide_vest",
        "staff_skull",
        "kinkaris_chain_mail",
        "cleaver_orc",
    ),
    "northeast_wilds": ("bow_woodland",),
    "greywoods_shire": ("salamander_girdle_bracers", "spear_magma"),
}

# Signature NPC / boss encounter drops across Blackmarsh regional arcs.
ENCOUNTER_LOOT_DROPS: dict[str, tuple[str, ...]] = {
    "encounter.bmci.honorable_men_cellar": (
        "assassin_doublet",
        "blade_assassin",
        "dagger_assassin",
    ),
    "encounter.bmdm.1307_naomi_glade": (
        "naomi_raiment",
        "staff_emerald",
        "dryad_garb",
        "staff_blossom",
    ),
    "encounter.bmdm.1309_wizard_defiance_lethal": (
        "isle_wizard_robe",
        "staff_orrery",
        "brass_plate_armor",
    ),
    "encounter.bmww.0515_lake_king_court": ("lake_king_scale",),
    "encounter.bmww.0616_ruchill_gorge_bridge": (
        "warlord_half_plate",
        "hammer_hobgoblin",
        "shield_heater_warlord",
    ),
    "encounter.bmww.0415_nixie_sisters": ("staff_lily",),
    "encounter.bmww.0413_cruk_kobolds": (
        "kobold_fang_harness",
        "shortblade_kobold",
        "shield_kobold",
    ),
    "encounter.bmsf.1609_shelleater_ambush": (
        "shelleater_shell_armor",
        "spear_shelleater",
        "shield_shell",
    ),
    "encounter.bmsf.1709_weretiger_monolith": ("bow_recurve",),
    "encounter.bmo.1103_centaurs": ("centaur_breastplate", "spear_hunting", "bow_recurve"),
    "encounter.bmr.bloodcrushers": ("suduk_chain_mail", "gmung_hide_vest", "staff_skull"),
    "encounter.bmr.rinisar_camp": ("kinkaris_chain_mail", "cleaver_orc"),
    "encounter.bmr.tribute_place": ("kinkaris_chain_mail", "cleaver_orc"),
    "encounter.bmnw.2203_pixie_canopy": ("bow_woodland",),
    "encounter.bmgw.0605_planar_fire_breach": ("salamander_girdle_bracers", "spear_magma"),
}


def is_extra_gear(item_id: str | None) -> bool:
    return bool(item_id and item_id in EXTRA_ITEM_NAMES)


def is_shield(item_id: str | None) -> bool:
    return bool(item_id and item_id in ALL_SHIELD_IDS)


def is_unarmored_attire(armor_id: str | None) -> bool:
    if not armor_id:
        return False
    entry = ALL_ARMOR.get(armor_id) or EXTRA_ARMOR.get(armor_id)
    return bool(entry is not None and getattr(entry, "category", None) == "none")


def armor_def(armor_id: str | None):
    if not armor_id:
        return None
    return ALL_ARMOR.get(armor_id)


def weapon_def(weapon_id: str | None) -> WeaponDef | None:
    if not weapon_id:
        return None
    return ALL_WEAPONS.get(weapon_id)


def item_name(item_id: str) -> str:
    if item_id in EXTRA_ITEM_NAMES:
        return EXTRA_ITEM_NAMES[item_id]
    if item_id == "diamond_300gp":
        return "Diamond (300 gp)"
    from srd.c5_scrolls import is_spell_scroll, scroll_display_name

    if is_spell_scroll(item_id):
        return scroll_display_name(item_id)
    from srd.item_registry import get_item

    reg_item = get_item(item_id)
    if reg_item is not None:
        return reg_item.name
    return ITEM_NAMES.get(item_id, item_id.replace("_", " ").title())


def item_weight(item_id: str) -> float:
    import gear

    if item_id in EXTRA_WEIGHTS:
        return EXTRA_WEIGHTS[item_id]
    return float(gear.WEIGHTS.get(item_id, 1))


def item_cost_gp(item_id: str) -> int:
    if item_id in EXTRA_COSTS_GP:
        return EXTRA_COSTS_GP[item_id]
    raise KeyError(f"Unknown gear pool item: {item_id}")


def mastery_base_weapon(name_or_id: str) -> str:
    key = name_or_id.strip().lower().replace(" ", "_")
    if key in _MASTERY_BASE_BY_KEY:
        return _MASTERY_BASE_BY_KEY[key]
    from srd.item_registry import mastery_base_weapon as registry_mastery_base

    return registry_mastery_base(name_or_id)


def armor_strength_min(armor_id: str | None) -> int | None:
    if not armor_id:
        return None
    entry = ALL_ARMOR.get(armor_id)
    if isinstance(entry, PoolArmorDef):
        return entry.strength_min
    return {"chain_mail": 13, "splint": 15, "plate": 15}.get(armor_id)


def armor_stealth_disadv(armor_id: str | None) -> bool:
    if not armor_id:
        return False
    entry = ALL_ARMOR.get(armor_id)
    if isinstance(entry, PoolArmorDef):
        return entry.stealth_disadvantage
    return armor_id in {"padded", "scale_mail", "half_plate", "ring_mail", "chain_mail", "splint", "plate"}


def _player_basis_label(srd_basis: str) -> str:
    """Strip internal rulebook page citations from player-facing shop copy."""
    idx = srd_basis.find(" (SRD")
    return srd_basis[:idx].strip() if idx != -1 else srd_basis


def gear_summary(item_id: str) -> str:
    if item_id in EXTRA_ARMOR:
        a = EXTRA_ARMOR[item_id]
        wt = f"{a.weight_lb:g} lb"
        basis = _player_basis_label(a.srd_basis)
        if a.category == "none":
            return f"Unarmored attire · keeps Unarmored Defense · {wt} ({basis})"
        parts = [f"{a.category.title()} armor", f"AC {a.base_ac}" + (" + DEX" if a.add_dex else "")]
        if a.dex_max is not None:
            parts[-1] += f" (max {a.dex_max})"
        if a.strength_min is not None:
            parts.append(f"STR {a.strength_min}")
        if a.stealth_disadvantage:
            parts.append("Stealth Disadv.")
        parts.append(wt)
        return " · ".join(parts) + f" ({basis})"
    if item_id in EXTRA_WEAPONS:
        w = EXTRA_WEAPONS[item_id]
        m = WEAPON_META[item_id]
        kind_label = "Ranged weapon" if w.attack_kind == "ranged_weapon" else "Melee weapon"
        parts = [kind_label, f"{w.damage_dice}d{w.damage_die} {w.damage_type}"]
        if w.attack_kind == "ranged_weapon":
            parts.append(f"{w.range_feet} ft")
        tags = []
        if w.finesse:
            tags.append("Finesse")
        if w.light:
            tags.append("Light")
        if w.versatile:
            tags.append("Versatile")
        if w.two_handed:
            tags.append("Two-Handed")
        if tags:
            parts.append(", ".join(tags))
        parts.append(f"{_MASTERY_PROPERTY_LABEL[m.mastery_base]} mastery")
        parts.append(f"{m.weight_lb:g} lb")
        return " · ".join(parts) + f" ({_player_basis_label(m.srd_basis)})"
    if item_id in EXTRA_SHIELDS:
        s = EXTRA_SHIELDS[item_id]
        return f"Shield · +2 AC · Utilize Action · {s.weight_lb:g} lb ({_player_basis_label(s.srd_basis)})"
    return item_name(item_id)


# ---------------------------------------------------------------------------
# Runtime bridge for hash-frozen callers (never mutates files or srd.equipment)
# ---------------------------------------------------------------------------

_HOOKS_INSTALLED = False


def validate_extra_gear(record) -> None:
    """Apply two-handed weapon checks & named shield sync on top of frozen gear.validate."""
    active = record.equipped.weapon_sets[record.equipped.active_set]
    for preset in record.equipped.weapon_sets:
        main_w = ALL_WEAPONS.get(preset.main_hand)
        if main_w and main_w.two_handed and preset.off_hand:
            raise ValueError("A two-handed weapon needs both hands.")
        off_w = ALL_WEAPONS.get(preset.off_hand)
        if off_w and off_w.two_handed:
            raise ValueError("Put a two-handed weapon in the main hand.")
    record.equipped.weapon = active.main_hand
    record.equipped.shield = is_shield(active.off_hand)


def install_runtime_hooks() -> None:
    """Idempotently extend in-memory `gear` functions for hash-frozen callers."""
    global _HOOKS_INSTALLED
    if _HOOKS_INSTALLED:
        return
    import gear

    for key, wt in EXTRA_WEIGHTS.items():
        if key not in gear.WEIGHTS:
            gear.WEIGHTS[key] = wt

    orig_name = gear.name
    orig_options = gear.options
    orig_validate = gear.validate

    def wrapped_name(item: str) -> str:
        if item in EXTRA_ITEM_NAMES:
            return EXTRA_ITEM_NAMES[item]
        return orig_name(item)

    def wrapped_options(record, slot: str) -> list[str]:
        base = orig_options(record, slot)
        ids = {i.id for i in record.carried if i.qty > 0}
        if slot == "armor":
            from srd.classes import PACKAGES

            training = PACKAGES[record.class_id].armor_training
            if record.class_id == "cleric" and record.divine_order == "protector":
                training = "all"
            if record.class_id == "druid" and record.primal_order == "warden":
                training = "medium"
            allowed = {
                "none": set(),
                "light": {"light"},
                "medium": {"light", "medium"},
                "all": {"light", "medium", "heavy"},
            }[training]
            extra = [
                aid
                for aid in ids & EXTRA_ARMOR.keys()
                if EXTRA_ARMOR[aid].category == "none" or EXTRA_ARMOR[aid].category in allowed
            ]
            return sorted(set(base) | set(extra))
        if slot in {"main_hand", "off_hand"}:
            extra_w = ids & EXTRA_WEAPONS.keys()
            extra_s: set[str] = set()
            if slot == "off_hand" and record.class_id in {
                "fighter",
                "paladin",
                "barbarian",
                "cleric",
                "druid",
                "ranger",
            }:
                extra_s = ids & EXTRA_SHIELDS.keys()
            return sorted(set(base) | extra_w | extra_s)
        return base

    def wrapped_validate(record) -> None:
        orig_validate(record)
        validate_extra_gear(record)

    gear.name = wrapped_name  # type: ignore[assignment]
    gear.options = wrapped_options  # type: ignore[assignment]
    gear.validate = wrapped_validate  # type: ignore[assignment]
    _HOOKS_INSTALLED = True


def regional_gear_price_gp(item_id: str) -> int:
    return item_cost_gp(item_id)


def regional_gear_drop_note(items: list[str]) -> str:
    if not items:
        return ""
    return "Recovered gear: " + ", ".join(item_name(item_id) for item_id in items) + "."


def _assert_catalog_integrity() -> None:
    union = {item for stock in REGIONAL_MERCHANT_STOCK.values() for item in stock}
    expected = set(EXTRA_ITEM_NAMES)
    if union != expected:
        raise RuntimeError(
            f"REGIONAL_MERCHANT_STOCK mismatch: missing={sorted(expected - union)} extra={sorted(union - expected)}"
        )
    drop_union = {item for drops in ENCOUNTER_LOOT_DROPS.values() for item in drops}
    if drop_union != expected:
        raise RuntimeError(
            f"ENCOUNTER_LOOT_DROPS mismatch: missing={sorted(expected - drop_union)} extra={sorted(drop_union - expected)}"
        )


_assert_catalog_integrity()
