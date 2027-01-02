"""W7 remaining equipment rules: armor training, don/doff timing, and weapon draw/stow.

Rules:
- Equipment → Armor / Armor Training / Donning and Doffing / Strength / Stealth (p92)
- Rules Glossary → Armor Training / Attack [Action] (Equipping and Unequipping Weapons) (p177)
- Rules Glossary → Utilize [Action] (p191)
Source: rules/SRD_CC_v5.2.pdf; attribution in NOTICE.

Frozen `gear.py` and `srd/equipment.py` remain byte-identical; this module supplies
the additive runtime helpers consumed by `adventure/equipment.py`, `srd/character.py`,
`combat.py`, `srd/saves.py`, `srd/components.py`, `game.py`, and `adventure/world.py`.
"""

from __future__ import annotations

from collections import Counter
from typing import Any, Literal

from models import CharacterRecord, Unit, WeaponSet
from srd.classes import PACKAGES
from srd.equipment import ARMOR, ITEM_NAMES, WEAPONS
from srd.gear_pool import (
    ALL_ARMOR,
    ALL_SHIELD_IDS,
    ALL_WEAPONS,
    armor_stealth_disadv,
    armor_strength_min,
    install_runtime_hooks,
    is_shield,
    is_unarmored_attire,
    item_name as pool_item_name,
)
from srd.sheets import squares_from_speed

install_runtime_hooks()

UNTRAINED_ARMOR_CAST_REASON = (
    "Cannot cast spells while wearing armor without training."
)

# Equipment → Armor table, rules/SRD_CC_v5.2.pdf p92.
# Values are (don_minutes, doff_minutes).
ARMOR_DON_DOFF_MINUTES: dict[str, tuple[int, int]] = {
    "light": (1, 1),
    "medium": (5, 1),
    "heavy": (10, 5),
}

# Equipment → Armor table Strength column, rules/SRD_CC_v5.2.pdf p92.
ARMOR_STRENGTH_MIN: dict[str, int] = {
    "chain_mail": 13,
    "splint": 15,
    "plate": 15,
}

# Equipment → Armor table Stealth column, rules/SRD_CC_v5.2.pdf p92.
ARMOR_STEALTH_DISADVANTAGE: frozenset[str] = frozenset({
    "padded",
    "scale_mail",
    "half_plate",
    "ring_mail",
    "chain_mail",
    "splint",
    "plate",
})

SHIELD_TRAINED_CLASSES: frozenset[str] = frozenset({
    "fighter",
    "paladin",
    "barbarian",
    "cleric",
    "druid",
    "ranger",
})

HELD_LIGHT_ITEMS: frozenset[str] = frozenset({"torch", "hooded_lantern", "lamp"})

# Transient keys stored inside Unit.feature_uses to preserve BM26a SCHEMA5_UNIT_DEFAULTS.
KEY_UNTRAINED_ARMOR = "w7_untrained_armor"
KEY_UNTRAINED_SHIELD = "w7_untrained_shield"
KEY_STEALTH_DISADV = "w7_stealth_disadv"
KEY_HEAVY_SPEED_PENALTY = "w7_heavy_speed_penalty"
KEY_FREE_WEAPON_USED = "w7_free_weapon_used"


def armor_training_categories(record: CharacterRecord) -> frozenset[str]:
    """Armor categories the character has training in (SRD 5.2 Classes)."""
    training = PACKAGES[record.class_id].armor_training
    if record.class_id == "cleric" and record.divine_order == "protector":
        training = "all"
    if record.class_id == "druid" and record.primal_order == "warden":
        training = "medium"
    return {
        "none": frozenset(),
        "light": frozenset({"light"}),
        "medium": frozenset({"light", "medium"}),
        "all": frozenset({"light", "medium", "heavy"}),
    }[training]


def has_shield_training(record: CharacterRecord) -> bool:
    """True when the character's class grants Shield training (SRD 5.2 Classes)."""
    return record.class_id in SHIELD_TRAINED_CLASSES


def is_untrained_armor(record: CharacterRecord, armor_id: str | None = None) -> bool:
    """True when the equipped (or candidate) armor lacks matching Armor Training."""
    chosen = record.equipped.armor if armor_id is None else armor_id
    if not chosen or chosen not in ALL_ARMOR or is_unarmored_attire(chosen):
        return False
    from srd.item_registry import get_item
    meta = get_item(chosen)
    if meta and meta.modifiers.get("auto_trained_armor"):
        return False
    return ALL_ARMOR[chosen].category not in armor_training_categories(record)


def is_untrained_shield(record: CharacterRecord, shield_held: bool | None = None) -> bool:
    """True when holding a Shield without Shield training (SRD 5.2 p92/p177)."""
    held = bool(record.equipped.shield) if shield_held is None else shield_held
    return held and not has_shield_training(record)


def heavy_armor_speed_penalty(record: CharacterRecord, armor_id: str | None = None) -> int:
    """Speed reduction in feet when wearing Heavy armor below its STR requirement (SRD p92)."""
    chosen = record.equipped.armor if armor_id is None else armor_id
    if not chosen:
        return 0
    from srd.magic_items import active_magic_stacks, effective_ability_scores
    from srd.item_registry import get_item
    meta = get_item(chosen)
    if meta and meta.modifiers.get("ignore_strength_min"):
        return 0
    for _st, m in active_magic_stacks(record):
        if m.modifiers.get("ignore_heavy_armor_speed_penalty"):
            return 0
    req = armor_strength_min(chosen)
    eff_str = effective_ability_scores(record)["strength"]
    if req is not None and eff_str < req:
        return 10
    return 0


def armor_stealth_disadvantage(record: CharacterRecord, armor_id: str | None = None) -> bool:
    """True when wearing armor that imposes Disadvantage on Stealth checks (SRD p92)."""
    chosen = record.equipped.armor if armor_id is None else armor_id
    from srd.item_registry import get_item
    meta = get_item(chosen)
    if meta and meta.modifiers.get("ignore_stealth_disadvantage"):
        return False
    return armor_stealth_disadv(chosen)


def armor_don_doff_reason(old_armor: str | None, new_armor: str | None) -> str:
    """Player-facing SRD 5.2 p92 timing explanation for why body armor cannot change in combat."""
    parts: list[str] = []
    if old_armor and old_armor in ALL_ARMOR:
        cat = ALL_ARMOR[old_armor].category
        if cat == "none":
            parts.append(f"changing out of {ALL_ARMOR[old_armor].name} is blocked in combat")
        else:
            _, doff_min = ARMOR_DON_DOFF_MINUTES[cat]
            parts.append(f"doffing {ALL_ARMOR[old_armor].name} takes {doff_min} min")
    if new_armor and new_armor in ALL_ARMOR:
        cat = ALL_ARMOR[new_armor].category
        if cat == "none":
            parts.append(f"changing into {ALL_ARMOR[new_armor].name} is blocked in combat")
        else:
            don_min, _ = ARMOR_DON_DOFF_MINUTES[cat]
            parts.append(f"donning {ALL_ARMOR[new_armor].name} takes {don_min} min")
    if not parts:
        return "Body armor takes 1–10 minutes to don or doff and cannot be changed in combat."
    return "Cannot change armor in combat (" + "; ".join(parts) + ")."


def armor_timing_note(armor_id: str | None) -> str:
    """Concise SRD 5.2 p92 don/doff timing note for the Equipment panel."""
    if armor_id and armor_id in ALL_ARMOR:
        armor = ALL_ARMOR[armor_id]
        if armor.category == "none":
            return f"{armor.name} (Unarmored attire): no armor training needed (changing blocked in combat). Shield: Utilize Action."
        don_m, doff_m = ARMOR_DON_DOFF_MINUTES[armor.category]
        return (
            f"{armor.name} ({armor.category.title()}): {don_m} min don / {doff_m} min doff "
            f"(blocked in combat). Shield: Utilize Action."
        )
    return "Armor don/doff: Light 1/1 min · Medium 5/1 min · Heavy 10/5 min (blocked in combat). Shield: Action."


def armor_warnings(record: CharacterRecord) -> list[str]:
    """Active SRD 5.2 armor/shield consequence disclosures for the hero."""
    warnings: list[str] = []
    armor_id = record.equipped.armor
    if is_untrained_armor(record):
        warnings.append(
            f"Untrained in {ALL_ARMOR[armor_id].name}: Disadvantage on STR/DEX D20 Tests; cannot cast spells."
        )
    if is_untrained_shield(record):
        warnings.append("Untrained with Shield: no +2 AC bonus.")
    if heavy_armor_speed_penalty(record):
        req = armor_strength_min(armor_id)
        warnings.append(f"{ALL_ARMOR[armor_id].name} requires STR {req}: Speed reduced by 10 ft.")
    if armor_stealth_disadvantage(record):
        warnings.append(f"{ALL_ARMOR[armor_id].name}: Disadvantage on Dexterity (Stealth) checks.")
    return warnings


def slot_option_entries(record: CharacterRecord, slot: str) -> list[dict[str, Any]]:
    """Available equipment options for `WorldSession`, allowing untrained armor & shields (SRD p92)."""
    import gear

    ids = {i.id for i in record.carried if i.qty > 0}
    if slot == "armor":
        trained = armor_training_categories(record)
        out: list[dict[str, Any]] = []
        for item_id in sorted(ids & ALL_ARMOR.keys()):
            armor = ALL_ARMOR[item_id]
            if armor.category == "none":
                out.append({
                    "id": item_id,
                    "name": armor.name,
                    "untrained": False,
                    "timing": "unarmored attire",
                })
                continue
            untrained = armor.category not in trained
            don_m, doff_m = ARMOR_DON_DOFF_MINUTES[armor.category]
            label = f"{armor.name} (Untrained)" if untrained else armor.name
            out.append({
                "id": item_id,
                "name": label,
                "untrained": untrained,
                "timing": f"{don_m}m don / {doff_m}m doff",
            })
        return out
    if slot in {"main_hand", "off_hand"}:
        from srd.item_registry import get_item
        allowed = set(ALL_WEAPONS.keys() | HELD_LIGHT_ITEMS | (ALL_SHIELD_IDS if slot == "off_hand" else set()))
        for item_id in ids:
            meta = get_item(item_id)
            if meta is not None and (meta.category in {"wand", "staff", "rod"} or meta.slot in {"main_hand", "off_hand"}):
                if meta.category == "shield" and slot != "off_hand":
                    continue
                allowed.add(item_id)
        out = []
        for item_id in sorted(ids & allowed):
            if is_shield(item_id) and not has_shield_training(record):
                out.append({
                    "id": item_id,
                    "name": f"{pool_item_name(item_id)} (Untrained — no AC)",
                    "untrained": True,
                })
            else:
                out.append({
                    "id": item_id,
                    "name": gear.name(item_id) if item_id not in ALL_WEAPONS and item_id not in ALL_SHIELD_IDS else pool_item_name(item_id),
                    "untrained": False,
                })
        return out
    return [
        {"id": item_id, "name": gear.name(item_id), "untrained": False}
        for item_id in gear.options(record, slot)
    ]


def slot_option_ids(record: CharacterRecord, slot: str) -> set[str]:
    return {entry["id"] for entry in slot_option_entries(record, slot)}


# ---------------------------------------------------------------------------
# Unit transient flags (stored in Unit.feature_uses; zero schema breakage)
# ---------------------------------------------------------------------------


def unit_untrained_armor(unit: Unit | None) -> bool:
    if unit is None:
        return False
    return bool(unit.feature_uses.get(KEY_UNTRAINED_ARMOR, 0))


def unit_untrained_shield(unit: Unit | None) -> bool:
    if unit is None:
        return False
    return bool(unit.feature_uses.get(KEY_UNTRAINED_SHIELD, 0))


def unit_stealth_disadvantage(unit: Unit | None) -> bool:
    if unit is None:
        return False
    return bool(unit.feature_uses.get(KEY_STEALTH_DISADV, 0))


def unit_free_weapon_available(unit: Unit | None) -> bool:
    if unit is None:
        return False
    return not bool(unit.feature_uses.get(KEY_FREE_WEAPON_USED, 0))


def consume_free_weapon_interaction(unit: Unit) -> None:
    unit.feature_uses[KEY_FREE_WEAPON_USED] = 1


def reset_turn_weapon_interaction(unit: Unit) -> None:
    if KEY_FREE_WEAPON_USED in unit.feature_uses:
        unit.feature_uses[KEY_FREE_WEAPON_USED] = 0


def sync_unit_armor_state(
    record: CharacterRecord,
    unit: Unit,
    *,
    reset_movement: bool = False,
) -> None:
    """Project SRD 5.2 armor training, Stealth, and Heavy STR speed onto `Unit`."""
    old_penalty = int(unit.feature_uses.get(KEY_HEAVY_SPEED_PENALTY, 0))
    new_penalty = heavy_armor_speed_penalty(record)

    if is_untrained_armor(record):
        unit.feature_uses[KEY_UNTRAINED_ARMOR] = 1
    else:
        unit.feature_uses.pop(KEY_UNTRAINED_ARMOR, None)

    if is_untrained_shield(record):
        unit.feature_uses[KEY_UNTRAINED_SHIELD] = 1
    else:
        unit.feature_uses.pop(KEY_UNTRAINED_SHIELD, None)

    if armor_stealth_disadvantage(record):
        unit.feature_uses[KEY_STEALTH_DISADV] = 1
    else:
        unit.feature_uses.pop(KEY_STEALTH_DISADV, None)

    if new_penalty:
        unit.feature_uses[KEY_HEAVY_SPEED_PENALTY] = new_penalty
    else:
        unit.feature_uses.pop(KEY_HEAVY_SPEED_PENALTY, None)

    delta_penalty = new_penalty - old_penalty
    if delta_penalty:
        unit.speed_feet = max(5, unit.speed_feet - delta_penalty)
        unit.movement_max = squares_from_speed(unit.speed_feet)
        if reset_movement:
            unit.movement_remaining = unit.movement_max
        else:
            unit.movement_remaining = min(unit.movement_remaining, unit.movement_max)


# ---------------------------------------------------------------------------
# Combat Weapon Draw / Stow & Shield Don / Doff Economy (SRD 5.2 p92, p177, p191)
# ---------------------------------------------------------------------------


def switch_interaction_cost(
    current: WeaponSet,
    target: WeaponSet,
    *,
    free_available: bool = True,
) -> Literal["none", "free", "action"]:
    """Determine whether switching between two weapon sets is free (1 weapon) or Utilize Action.

    SRD 5.2 p92: Donning or doffing a Shield takes a Utilize Action.
    SRD 5.2 p177: Equipping OR unequipping ONE weapon is free once per turn (Attack action);
    swapping two weapons (stow + draw = 2 interactions) spends an Action (Utilize), preserving
    accepted P6 full-set preset switching.
    """
    if current.main_hand == target.main_hand and current.off_hand == target.off_hand:
        return "none"
    cur_shield = is_shield(current.off_hand) or is_shield(current.main_hand)
    tgt_shield = is_shield(target.off_hand) or is_shield(target.main_hand)
    if cur_shield != tgt_shield:
        return "action"
    cur_items = Counter(x for x in (current.main_hand, current.off_hand) if x and not is_shield(x))
    tgt_items = Counter(x for x in (target.main_hand, target.off_hand) if x and not is_shield(x))
    stows = sum((cur_items - tgt_items).values())
    draws = sum((tgt_items - cur_items).values())
    if stows + draws == 1 and free_available:
        return "free"
    return "action"


def combat_hand_actions(
    record: CharacterRecord,
    unit: Unit | None,
    *,
    base_reason: str | None,
    can_use_action: bool,
) -> list[dict[str, Any]]:
    """Build backend-owned combat Draw / Stow / Shield controls for the selected hero."""
    import gear

    if unit is None:
        return []
    gear.normalize(record)
    active = record.equipped.weapon_sets[record.equipped.active_set]
    free_avail = unit_free_weapon_available(unit)
    weapon_cost: Literal["free", "action"] = "free" if free_avail else "action"
    weapon_affordable = free_avail or can_use_action
    weapon_reason = base_reason or (None if weapon_affordable else "Free draw/stow and Action already spent.")
    shield_reason = base_reason or (None if can_use_action else "Action already spent.")

    lit_item = record.light_state.get("lit")
    actions: list[dict[str, Any]] = []

    # 1) Stow held weapons (main_hand / off_hand, excluding shields and lit carried lights)
    same_both = bool(active.main_hand and active.main_hand == active.off_hand)
    for hand_key, hand_tag in (("main_hand", "main"), ("off_hand", "off-hand")):
        held = getattr(active, hand_key)
        if not held or is_shield(held):
            continue
        hand_suffix = f" · {hand_tag}" if same_both else ""
        if held == lit_item:
            actions.append({
                "id": f"gear:stow:{record.id}:{hand_key}",
                "label": f"Stow {gear.name(held)}{hand_suffix}",
                "cost": weapon_cost,
                "enabled": False,
                "reason": "Extinguish the held light before stowing it.",
            })
            continue
        cost_tag = "Free" if weapon_cost == "free" else "Action"
        actions.append({
            "id": f"gear:stow:{record.id}:{hand_key}",
            "label": f"Stow {gear.name(held)}{hand_suffix} ({cost_tag})",
            "cost": weapon_cost,
            "enabled": weapon_reason is None,
            "reason": weapon_reason,
        })

    # 2) Shield Don / Doff (Utilize Action, SRD p92)
    carried_counts = Counter()
    for stack in record.carried:
        if stack.qty > 0:
            carried_counts[stack.id] += stack.qty

    if is_shield(active.off_hand):
        actions.append({
            "id": f"gear:shield:{record.id}:doff",
            "label": f"Doff {pool_item_name(active.off_hand)} (Action)",
            "cost": "action",
            "enabled": shield_reason is None,
            "reason": shield_reason,
        })
    elif not active.off_hand:
        main_w = ALL_WEAPONS.get(active.main_hand)
        two_h = bool(main_w and main_w.two_handed)
        don_reason = shield_reason or ("Stow two-handed weapon before donning a Shield." if two_h else None)
        untrained_suffix = " · Untrained" if not has_shield_training(record) else ""
        for shield_id in sorted(sid for sid in carried_counts if carried_counts[sid] > 0 and is_shield(sid)):
            action_id = (
                f"gear:shield:{record.id}:don"
                if shield_id == "shield"
                else f"gear:shield:{record.id}:don:{shield_id}"
            )
            actions.append({
                "id": action_id,
                "label": f"Don {pool_item_name(shield_id)} (Action{untrained_suffix})",
                "cost": "action",
                "enabled": don_reason is None,
                "reason": don_reason,
            })

    # 3) Draw a carried weapon into an empty hand (free once/turn, else Utilize Action)
    equipped_now = Counter(x for x in (active.main_hand, active.off_hand) if x)
    main_w = ALL_WEAPONS.get(active.main_hand)
    main_two_handed = bool(main_w and main_w.two_handed)
    open_hand: Literal["main_hand", "off_hand"] | None = None
    if not active.main_hand:
        open_hand = "main_hand"
    elif not active.off_hand and not main_two_handed:
        open_hand = "off_hand"

    if open_hand is not None:
        cost_tag = "Free" if weapon_cost == "free" else "Action"
        for weapon_id in sorted(ALL_WEAPONS):
            if carried_counts[weapon_id] <= equipped_now[weapon_id]:
                continue
            wdef = ALL_WEAPONS[weapon_id]
            if wdef.two_handed and (open_hand != "main_hand" or active.off_hand):
                continue
            actions.append({
                "id": f"gear:draw:{record.id}:{open_hand}:{weapon_id}",
                "label": f"Draw {wdef.name} ({cost_tag})",
                "cost": weapon_cost,
                "enabled": weapon_reason is None,
                "reason": weapon_reason,
            })

    return actions
