"""Canonical SRD 5.2.1 item & visual-asset registry loader + runtime hooks.

Rules authority: rules/SRD_CC_v5.2.1.pdf (Equipment pp. 89–103; Magic Items pp. 204–253; see NOTICE).
Hard-locked `srd/equipment.py` stays byte-identical on disk; `install_registry_hooks()`
extends `gear.py`, `srd/gear_pool.py`, and `srd/prices.py` cleanly at runtime.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from srd.c5_scrolls import SCRIBE_COSTS, SCROLL_TABLE, is_spell_scroll, scroll_display_name, scroll_spell_id
from srd.equipment import ARMOR, WEAPONS, ArmorDef, WeaponDef
from srd.spell_access import SPELLS

REGISTRY_PATH = Path(__file__).resolve().parents[2] / "content/items/registry.json"

RARITY_ORDER: dict[str, int] = {
    "mundane": 0,
    "common": 1,
    "uncommon": 2,
    "rare": 3,
    "very_rare": 4,
    "legendary": 5,
    "artifact": 6,
}

# SRD 5.2.1 p. 205–206: Spell Scroll value is 2x Scribing cost (p. 103).
SCROLL_LEVEL_VALUE_GP: dict[int, int] = {
    lvl: cost_gp * 2 for lvl, (_days, cost_gp) in SCRIBE_COSTS.items()
}


@dataclass(frozen=True, slots=True)
class RegistryItem:
    id: str
    name: str
    category: str
    slot: str | None
    rarity: str
    base_gp: int
    weight_lb: float
    srd_ref: str
    magic: bool
    consumable: bool
    stackable: bool
    requires_attunement: bool
    attunement_classes: tuple[str, ...]
    attunement_spellcaster: bool
    max_charges: int | None
    recharge_dice: str | None
    burnout_on_one: bool
    weapon: dict[str, Any] | None
    armor: dict[str, Any] | None
    shield_ac_bonus: int
    modifiers: dict[str, Any]
    granted_abilities: tuple[str, ...]
    exploration_effect: dict[str, Any] | None
    description: str
    mesh_ref: dict[str, Any]
    shader_fx: dict[str, Any]
    model_status: str
    icon_source: str
    icon_key: str
    tier: int
    shop_tier: int | None = None
    pools: tuple[str, ...] = ()
    merchant_tags: tuple[str, ...] = ()
    theme_tags: tuple[str, ...] = ()
    srd_base_weapon: str | None = None
    srd_base_armor: str | None = None


def _load_raw() -> dict[str, Any]:
    return json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))


_RAW = _load_raw()
SHADER_PRESETS: dict[str, dict[str, Any]] = dict(_RAW.get("shader_presets", {}))
ITEMS: dict[str, RegistryItem] = {}
_WEAPON_MASTERY_BASE: dict[str, str] = {}

for _row in _RAW.get("items", []):
    _w = _row.get("weapon")
    _a = _row.get("armor")
    _mref = dict(_row.get("mesh_ref") or {"kind": "none", "id": None, "keep_head": False, "hide_hair": False, "non_metallic": False})
    _mref.setdefault("keep_head", False)
    _mref.setdefault("hide_hair", False)
    _mref.setdefault("non_metallic", False)
    _srd_bw = _row.get("srd_base_weapon") or (_w.get("base_weapon") if isinstance(_w, dict) else None)
    _srd_ba = _row.get("srd_base_armor")
    if _srd_ba is None and isinstance(_a, dict):
        _srd_ba = "none" if _a.get("armor_category") == "none" else None
    _item = RegistryItem(
        id=str(_row["id"]),
        name=str(_row["name"]),
        category=str(_row["category"]),
        slot=_row.get("slot"),
        rarity=str(_row.get("rarity", "mundane")),
        base_gp=int(_row.get("base_gp", 0)),
        weight_lb=float(_row.get("weight_lb", 1.0)),
        srd_ref=str(_row.get("srd_ref", "")),
        magic=bool(_row.get("magic", False)),
        consumable=bool(_row.get("consumable", False)),
        stackable=bool(_row.get("stackable", True)),
        requires_attunement=bool(_row.get("requires_attunement", False)),
        attunement_classes=tuple(_row.get("attunement_classes", ())),
        attunement_spellcaster=bool(_row.get("attunement_spellcaster", False)),
        max_charges=_row.get("max_charges"),
        recharge_dice=_row.get("recharge_dice"),
        burnout_on_one=bool(_row.get("burnout_on_one", False)),
        weapon=_w,
        armor=_a,
        shield_ac_bonus=int(_row.get("shield_ac_bonus", 0)),
        modifiers=dict(_row.get("modifiers") or {}),
        granted_abilities=tuple(_row.get("granted_abilities") or ()),
        exploration_effect=_row.get("exploration_effect"),
        description=str(_row.get("description", "")),
        mesh_ref=_mref,
        shader_fx=dict(_row.get("shader_fx") or {"preset": "none"}),
        model_status=str(_row.get("model_status", "icon_only")),
        icon_source=str(_row.get("icon_source", "painted_2d")),
        icon_key=str(_row.get("icon_key") or _row["id"].replace(".", "_")),
        tier=int(_row.get("tier", 1)),
        shop_tier=int(_row["shop_tier"]) if _row.get("shop_tier") is not None else None,
        pools=tuple(_row.get("pools") or ()),
        merchant_tags=tuple(_row.get("merchant_tags") or ()),
        theme_tags=tuple(_row.get("theme_tags") or ()),
        srd_base_weapon=str(_srd_bw) if _srd_bw else None,
        srd_base_armor=str(_srd_ba) if _srd_ba else None,
    )
    ITEMS[_item.id] = _item
    if _item.srd_base_weapon:
        _bw = _item.srd_base_weapon.strip().lower().replace(" ", "_")
        _WEAPON_MASTERY_BASE[_item.id.lower()] = _bw
        _WEAPON_MASTERY_BASE[_item.name.strip().lower().replace(" ", "_")] = _bw
        _WEAPON_MASTERY_BASE[_item.name.strip().lower()] = _bw


def _scroll_registry_item(item_id: str) -> RegistryItem | None:
    sid = scroll_spell_id(item_id)
    if sid is None:
        return None
    info = SPELLS[sid]
    lvl = int(info["level"])
    rarity_label, dc, atk = SCROLL_TABLE.get(lvl, ("Rare", 15, 7))
    rarity_key = rarity_label.lower().replace(" ", "_")
    classes = ", ".join(c.title() for c in info.get("classes", []))
    tier = 1 if lvl <= 1 else 2 if lvl <= 3 else 3 if lvl <= 6 else 4
    return RegistryItem(
        id=item_id,
        name=scroll_display_name(item_id),
        category="scroll",
        slot=None,
        rarity=rarity_key,
        base_gp=SCROLL_LEVEL_VALUE_GP.get(lvl, 200),
        weight_lb=0.0,
        srd_ref="Magic Items -> Spell Scroll (p. 244, rules/SRD_CC_v5.2.1.pdf)",
        magic=True,
        consumable=True,
        stackable=True,
        requires_attunement=False,
        attunement_classes=(),
        attunement_spellcaster=False,
        max_charges=None,
        recharge_dice=None,
        burnout_on_one=False,
        weapon=None,
        armor=None,
        shield_ac_bonus=0,
        modifiers={},
        granted_abilities=("cast_scroll",),
        exploration_effect={"spell_scroll": sid},
        description=f"Level {lvl} Spell Scroll ({classes}; Save DC {dc}, Spell Attack +{atk}). Single use.",
        mesh_ref={"kind": "none", "id": None, "keep_head": False, "hide_hair": False, "non_metallic": False},
        shader_fx={"preset": "none"},
        model_status="icon_only",
        icon_source="scroll_composite",
        icon_key=f"scroll_{sid}",
        tier=tier,
        pools=("merchant_core", "major_hoard"),
        merchant_tags=("arcane", "divine"),
        theme_tags=("arcane",),
    )


_ITEM_ALIASES: dict[str, str] = {
    "wand_magic_missiles": "wand_of_magic_missiles",
}


def get_item(item_id: str | None) -> RegistryItem | None:
    if not item_id:
        return None
    resolved = _ITEM_ALIASES.get(item_id, item_id)
    if resolved in ITEMS:
        return ITEMS[resolved]
    if is_spell_scroll(resolved):
        return _scroll_registry_item(resolved)
    return None


def is_magic_item(item_id: str | None) -> bool:
    item = get_item(item_id)
    return bool(item and item.magic)


def is_shield_item(item_id: str | None) -> bool:
    item = get_item(item_id)
    return bool(item and item.category == "shield")


def is_weapon_item(item_id: str | None) -> bool:
    item = get_item(item_id)
    return bool(item and item.weapon is not None)


def is_armor_item(item_id: str | None) -> bool:
    item = get_item(item_id)
    return bool(item and item.armor is not None)


def mastery_base_weapon(name_or_id: str | None) -> str:
    """Resolve any registry weapon (mundane, Wave 2+, +1/+2/+3, or relic) to its SRD 5.2.1 base weapon."""
    if not name_or_id:
        return ""
    raw = str(name_or_id).strip()
    low = raw.lower()
    slug = low.replace(" ", "_")
    if slug in _WEAPON_MASTERY_BASE:
        return _WEAPON_MASTERY_BASE[slug]
    if low in _WEAPON_MASTERY_BASE:
        return _WEAPON_MASTERY_BASE[low]
    item = get_item(raw) or get_item(slug)
    if item is not None:
        if item.srd_base_weapon:
            return item.srd_base_weapon.strip().lower().replace(" ", "_")
        if item.weapon and item.weapon.get("base_weapon"):
            return str(item.weapon["base_weapon"]).strip().lower().replace(" ", "_")
    return slug


def query_items(
    *,
    merchant_tags: tuple[str, ...] | list[str] | set[str] | frozenset[str] | None = None,
    pools: tuple[str, ...] | list[str] | set[str] | frozenset[str] | None = None,
    theme_tags: tuple[str, ...] | list[str] | set[str] | frozenset[str] | None = None,
    categories: tuple[str, ...] | list[str] | set[str] | frozenset[str] | None = None,
    rarities: tuple[str, ...] | list[str] | set[str] | frozenset[str] | None = None,
    max_tier: int | None = None,
) -> list[RegistryItem]:
    """Declarative tag query over `content/items/registry.json` for merchants and Loot Director."""
    mset = set(merchant_tags) if merchant_tags is not None else None
    pset = set(pools) if pools is not None else None
    tset = set(theme_tags) if theme_tags is not None else None
    cset = set(categories) if categories is not None else None
    rset = set(rarities) if rarities is not None else None
    out: list[RegistryItem] = []
    for item in ITEMS.values():
        if pset is not None and not (pset & set(item.pools)):
            continue
        if mset is not None and not (mset & set(item.merchant_tags)):
            continue
        if tset is not None and not (tset & set(item.theme_tags)):
            continue
        if cset is not None and item.category not in cset:
            continue
        if rset is not None and item.rarity not in rset:
            continue
        if max_tier is not None and item.tier > max_tier:
            continue
        out.append(item)
    return out


def item_base_gp(item_id: str) -> int | None:
    item = get_item(item_id)
    if item is not None and item.base_gp > 0:
        return item.base_gp
    return None


def item_sell_gp(item_id: str) -> int | None:
    """50% of base value rounded down to whole gp (minimum 1 gp for items worth >= 2 gp)."""
    gp = item_base_gp(item_id)
    if gp is None or gp < 2:
        return None
    return gp // 2


def item_rarity_rank(item_id: str) -> int:
    item = get_item(item_id)
    return RARITY_ORDER.get(item.rarity if item else "mundane", 0)


def item_display_name(item_id: str, *, identified: bool = True) -> str:
    if item_id == "wand_magic_missiles":
        return "Wand of Magic Missiles" if identified else "Unidentified Magic Wand"
    item = get_item(item_id)
    if item is None:
        return item_id.replace("_", " ").title()
    if identified or not item.magic:
        return item.name
    # Unidentified magic item obscures exact properties while preserving visible form.
    kind_label = {
        "weapon": "Weapon",
        "armor": "Armor",
        "shield": "Shield",
        "potion": "Potion",
        "scroll": "Scroll",
        "wand": "Wand",
        "staff": "Staff",
        "rod": "Rod",
        "apparel": (item.slot or "Item").title(),
        "wondrous": "Curio",
    }.get(item.category, "Item")
    return f"Unidentified Magic {kind_label}"


def item_weapon_def(item_id: str | None) -> WeaponDef | None:
    if not item_id:
        return None
    if item_id in WEAPONS:
        return WEAPONS[item_id]
    item = get_item(item_id)
    if item is None or item.weapon is None:
        return None
    w = item.weapon
    return WeaponDef(
        id=item.id,
        name=item.name,
        attack_kind=w["attack_kind"],
        damage_dice=int(w["damage_dice"]),
        damage_die=int(w["damage_die"]),
        damage_type=str(w["damage_type"]),
        range_feet=int(w.get("range_feet", 5)),
        finesse=bool(w.get("finesse", False)),
        projectile_asset=w.get("projectile_asset"),
        projectile_style=w.get("projectile_style"),
        light=bool(w.get("light", False)),
        two_handed=bool(w.get("two_handed", False)),
        versatile=bool(w.get("versatile", False)),
    )


def item_armor_def(item_id: str | None) -> ArmorDef | None:
    if not item_id:
        return None
    if item_id in ARMOR:
        return ARMOR[item_id]
    item = get_item(item_id)
    if item is None or item.armor is None:
        return None
    a = item.armor
    cat = a.get("armor_category", "none")
    if cat == "none":
        return None
    return ArmorDef(
        id=item.id,
        name=item.name,
        category=cat,
        base_ac=int(a["base_ac"]),
        add_dex=bool(a.get("add_dex", True)),
        dex_max=a.get("dex_max"),
    )


def item_stats_lines(item_id: str, *, identified: bool = True) -> list[str]:
    item = get_item(item_id)
    if item is None:
        return []
    if not identified and item.magic:
        return [
            "Magic aura detected (unidentified)",
            f"Weight: {item.weight_lb:g} lb",
            "Use Identify or study during a Short Rest to reveal properties.",
        ]
    lines: list[str] = []
    if item.weapon:
        w = item.weapon
        atk_b = int(w.get("attack_bonus", 0))
        dmg_b = int(w.get("damage_bonus", 0))
        bonus_str = f" (+{atk_b} atk / +{dmg_b} dmg)" if (atk_b or dmg_b) else ""
        lines.append(f"{w['damage_dice']}d{w['damage_die']} {w['damage_type'].title()}{bonus_str}")
        if w.get("extra_damage_dice"):
            lines.append(f"+{w['extra_damage_dice']} {str(w.get('extra_damage_type', '')).title()} damage")
        props = [p for p, flag in (
            ("Finesse", w.get("finesse")), ("Light", w.get("light")),
            ("Versatile", w.get("versatile")), ("Two-Handed", w.get("two_handed")),
            ("Reach", w.get("reach")),
        ) if flag]
        if w.get("attack_kind") == "ranged_weapon":
            props.append(f"Range {w.get('range_feet', 80)} ft")
        if w.get("mastery"):
            props.append(f"{str(w['mastery']).title()} mastery")
        if props:
            lines.append(" · ".join(props))
    if item.armor:
        a = item.armor
        cat = a.get("armor_category", "none")
        if cat == "none":
            lines.append("Unarmored attire (keeps Unarmored Defense)")
        else:
            ac_txt = f"AC {a['base_ac']}" + (" + DEX" if a.get("add_dex") else "")
            if a.get("dex_max") is not None:
                ac_txt += f" (max {a['dex_max']})"
            if a.get("ac_bonus"):
                ac_txt += f" (+{a['ac_bonus']} magic)"
            lines.append(f"{cat.title()} armor · {ac_txt}")
            reqs = []
            if a.get("strength_min"):
                reqs.append(f"STR {a['strength_min']}")
            if a.get("stealth_disadvantage"):
                reqs.append("Stealth Disadvantage")
            if reqs:
                lines.append(" · ".join(reqs))
    if item.shield_ac_bonus:
        lines.append(f"Shield · +{item.shield_ac_bonus} AC")
    if item.requires_attunement:
        if item.attunement_classes:
            who = ", ".join(c.title() for c in item.attunement_classes)
            lines.append(f"Requires Attunement ({who})")
        elif item.attunement_spellcaster:
            lines.append("Requires Attunement (Spellcaster)")
        else:
            lines.append("Requires Attunement")
    if item.max_charges:
        rec = f" · regains {item.recharge_dice}/dawn" if item.recharge_dice else ""
        lines.append(f"Charges: {item.max_charges}{rec}")
    lines.append(f"Weight: {item.weight_lb:g} lb · Value: {item.base_gp:,} gp")
    return lines


# ---------------------------------------------------------------------------
# Runtime bridge extending gear.py and srd/gear_pool.py cleanly
# ---------------------------------------------------------------------------

_REGISTRY_HOOKS_INSTALLED = False


def install_registry_hooks() -> None:
    """Idempotently register all registry items with gear.py & srd/gear_pool.py."""
    global _REGISTRY_HOOKS_INSTALLED
    if _REGISTRY_HOOKS_INSTALLED:
        return
    import gear
    from srd import gear_pool as gp

    gp.install_runtime_hooks()

    for item in ITEMS.values():
        if item.id not in gear.WEIGHTS:
            gear.WEIGHTS[item.id] = item.weight_lb
        if item.id not in gear.ITEM_NAMES:
            gear.ITEM_NAMES[item.id] = item.name
        if item.id not in gp.EXTRA_WEIGHTS:
            gp.EXTRA_WEIGHTS[item.id] = item.weight_lb
        if item.base_gp > 0 and item.id not in gp.EXTRA_COSTS_GP:
            gp.EXTRA_COSTS_GP[item.id] = item.base_gp
        if item.weapon is not None and item.id not in gp.ALL_WEAPONS:
            wdef = item_weapon_def(item.id)
            if wdef is not None:
                gp.ALL_WEAPONS[item.id] = wdef
        if item.armor is not None and item.id not in gp.ALL_ARMOR:
            a = item.armor
            gp.ALL_ARMOR[item.id] = gp.PoolArmorDef(
                id=item.id,
                name=item.name,
                category=a["armor_category"],
                base_ac=int(a["base_ac"]),
                add_dex=bool(a.get("add_dex", True)),
                dex_max=a.get("dex_max"),
                strength_min=a.get("strength_min"),
                stealth_disadvantage=bool(a.get("stealth_disadvantage", False)),
                weight_lb=item.weight_lb,
                cost_gp=item.base_gp,
                outfit_3d=str(item.mesh_ref.get("id") or ""),
                srd_basis=item.srd_ref,
            )
        if item.category == "shield" and item.id not in gp.ALL_SHIELD_IDS:
            gp.ALL_SHIELD_IDS = gp.ALL_SHIELD_IDS | {item.id}
        if item.slot in {"head", "neck", "cloak", "hands", "belt", "boots", "ring"}:
            gear.APPAREL[item.id] = item.slot

    orig_options = gear.options
    orig_validate = gear.validate

    def registry_options(record, slot: str) -> list[str]:
        base = set(orig_options(record, slot))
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
            for iid in ids:
                it = get_item(iid)
                if it and it.armor is not None:
                    cat = it.armor.get("armor_category", "none")
                    if cat == "none" or cat in allowed:
                        base.add(iid)
        elif slot in {"main_hand", "off_hand"}:
            shield_ok = slot == "off_hand" and record.class_id in {
                "fighter", "paladin", "barbarian", "cleric", "druid", "ranger"
            }
            for iid in ids:
                it = get_item(iid)
                if it is None:
                    continue
                if it.weapon is not None or it.category in {"wand", "staff", "rod"}:
                    if it.slot in {"main_hand", "off_hand"}:
                        base.add(iid)
                elif shield_ok and it.category == "shield":
                    base.add(iid)
        else:
            for iid in ids:
                it = get_item(iid)
                if it and (it.slot == slot or (slot.startswith("ring_") and it.slot == "ring")):
                    base.add(iid)
        return sorted(base)

    def registry_validate(record) -> None:
        orig_validate(record)
        active = record.equipped.weapon_sets[record.equipped.active_set]
        for preset in record.equipped.weapon_sets:
            main_w = item_weapon_def(preset.main_hand)
            if main_w and main_w.two_handed and preset.off_hand:
                raise ValueError("A two-handed weapon needs both hands.")
            off_w = item_weapon_def(preset.off_hand)
            if off_w and off_w.two_handed:
                raise ValueError("Put a two-handed weapon in the main hand.")
        record.equipped.weapon = active.main_hand
        record.equipped.shield = is_shield_item(active.off_hand)

    gear.options = registry_options  # type: ignore[assignment]
    gear.validate = registry_validate  # type: ignore[assignment]
    _REGISTRY_HOOKS_INSTALLED = True


install_registry_hooks()
