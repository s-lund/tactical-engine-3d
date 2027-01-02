"""SRD 5.2.1 Magic-Item Mechanics: Attunement, Charges, Identification, Passive & On-Hit Modifiers, Exploration Use.

Rules authority: rules/SRD_CC_v5.2.1.pdf (Magic Items pp. 204–253; Thief L13 Use Magic Device p. 64; see NOTICE).
Hard-locked `srd/equipment.py` stays byte-identical on disk.
"""
from __future__ import annotations

from typing import Any
from uuid import uuid4

from models import CharacterRecord, ItemStack, Unit
from srd.c5_scrolls import max_attunement_slots
from srd.c5_tier4 import has_use_magic_device
from srd.dice import Dice, ability_modifier
from srd.item_registry import (
    RegistryItem,
    get_item,
    is_shield_item,
    item_display_name,
    item_weapon_def,
)

SPELLCASTER_CLASSES = frozenset({
    "bard", "cleric", "druid", "paladin", "ranger", "sorcerer", "warlock", "wizard",
})

# Transient key stored in Unit.spell_modifiers["magic_items"] so combat.py / saves.py /
# game_ability_dispatch.py read authoritative magic-item bonuses without changing Unit schema.
UNIT_MAGIC_KEY = "magic_items"


def _roll_expr(expr: str, dice: Dice) -> int:
    """Roll simple SRD dice expressions like '2d4+2', '1d6+1', '2d8+4', '1'."""
    text = expr.strip().lower().replace(" ", "")
    if not text:
        return 0
    total = 0
    for part in text.split("+"):
        if "d" in part:
            n_s, d_s = part.split("d", 1)
            n = int(n_s) if n_s else 1
            d = int(d_s)
            total += dice.roll(n, d)
        else:
            total += int(part)
    return total


def new_item_stack(
    item_id: str,
    *,
    qty: int = 1,
    quality: str | None = None,
    identified: bool = True,
    acquired_round: int = 0,
    acquired_seq: int = 0,
    charges: int | None = None,
) -> ItemStack:
    """Construct a canonical ItemStack with initial charges and unique instance_id when non-stackable."""
    meta = get_item(item_id)
    display = meta.name if meta else item_id.replace("_", " ").title()
    needs_instance = bool(meta and (not meta.stackable or meta.max_charges or meta.requires_attunement or not identified))
    init_charges = charges if charges is not None else (meta.max_charges if meta and meta.max_charges else None)
    return ItemStack(
        id=item_id,
        name=display,
        qty=1 if needs_instance else max(1, int(qty)),
        quality=quality,  # type: ignore[arg-type]
        instance_id=str(uuid4()) if needs_instance else None,
        identified=bool(identified) if (meta and meta.magic) else True,
        attuned=False,
        charges=init_charges,
        acquired_round=int(acquired_round),
        acquired_seq=int(acquired_seq),
    )


def find_stack(
    record: CharacterRecord,
    item_id: str,
    *,
    instance_id: str | None = None,
    quality: str | None = None,
) -> ItemStack | None:
    if instance_id:
        for s in record.carried:
            if s.instance_id == instance_id and s.qty > 0:
                return s
    for s in record.carried:
        if s.id == item_id and s.qty > 0 and (quality is None or s.quality == quality):
            return s
    return None


def equipped_item_ids(record: CharacterRecord) -> set[str]:
    eq = record.equipped
    out = {
        v for v in (
            eq.head, eq.neck, eq.cloak, eq.armor, eq.hands, eq.belt, eq.boots,
            eq.ring_left, eq.ring_right,
        ) if v
    }
    if eq.weapon_sets:
        active = eq.weapon_sets[eq.active_set]
        if active.main_hand:
            out.add(active.main_hand)
        if active.off_hand:
            out.add(active.off_hand)
    else:
        if eq.weapon:
            out.add(eq.weapon)
        if eq.shield:
            out.add("shield")
    return out


def is_record_spellcaster(record: CharacterRecord, unit: Unit | None = None) -> bool:
    """SRD 5.2.1 p. 205: creature qualifies if it can cast >= 1 spell via class/species/feat."""
    if record.class_id in SPELLCASTER_CLASSES:
        return True
    if record.magic_initiate:
        return True
    if record.species_id in {"elf", "gnome", "tiefling"}:
        return True
    if unit is not None and any(getattr(unit, f"spell_slots_{r}_max", 0) > 0 for r in range(1, 10)):
        return True
    return False


def max_attunement_for_record(record: CharacterRecord, unit: Unit | None = None) -> int:
    if unit is not None:
        return max_attunement_slots(unit)
    if record.class_id == "rogue" and record.subclass == "thief" and (record.class_level or 1) >= 13:
        return 4
    return 3


def attuned_stacks(record: CharacterRecord) -> list[ItemStack]:
    return [s for s in record.carried if s.qty > 0 and s.attuned]


def attunement_eligibility(
    record: CharacterRecord,
    stack: ItemStack,
    unit: Unit | None = None,
) -> tuple[bool, str | None]:
    """Return (can_attune, reason_if_blocked) per SRD 5.2.1 pp. 64, 205, 215."""
    meta = get_item(stack.id)
    if meta is None or not meta.requires_attunement:
        return False, "This item does not require attunement."
    if not stack.identified:
        return False, "Identify this magic item before attuning to it."
    if stack.attuned:
        return False, "Already attuned."
    limit = max_attunement_for_record(record, unit)
    current = attuned_stacks(record)
    if len(current) >= limit:
        return False, f"Attunement limit reached ({len(current)}/{limit}). Unattune another item first."
    if any(s.id == stack.id for s in current):
        return False, "Cannot attune to more than one copy of the same item."
    umd = (
        has_use_magic_device(unit)
        if unit is not None
        else (record.class_id == "rogue" and record.subclass == "thief" and (record.class_level or 1) >= 13)
    )
    if not umd:
        if meta.attunement_classes and record.class_id not in meta.attunement_classes:
            allowed = ", ".join(c.title() for c in meta.attunement_classes)
            return False, f"Requires attunement by {allowed}."
        if meta.attunement_spellcaster and not is_record_spellcaster(record, unit):
            return False, "Requires attunement by a Spellcaster."
    return True, None


def attune_item(record: CharacterRecord, item_id: str, *, instance_id: str | None = None, unit: Unit | None = None) -> str:
    stack = find_stack(record, item_id, instance_id=instance_id)
    if stack is None:
        raise ValueError("item_not_carried")
    ok, reason = attunement_eligibility(record, stack, unit)
    if not ok:
        raise ValueError(reason or "cannot_attune")
    stack.attuned = True
    return f"{record.name} attunes to {item_display_name(stack.id, identified=True)}."


def unattune_item(record: CharacterRecord, item_id: str, *, instance_id: str | None = None) -> str:
    stack = find_stack(record, item_id, instance_id=instance_id)
    if stack is None or not stack.attuned:
        raise ValueError("item_not_attuned")
    stack.attuned = False
    return f"{record.name} ends attunement to {item_display_name(stack.id, identified=True)}."


def identify_item_stack(
    owner_record: CharacterRecord,
    item_id: str,
    *,
    instance_id: str | None = None,
    method: str = "short_rest",
    identifier_name: str = "",
) -> str:
    stack = find_stack(owner_record, item_id, instance_id=instance_id)
    if stack is None:
        raise ValueError("item_not_carried")
    if stack.identified:
        raise ValueError("item_already_identified")
    stack.identified = True
    meta = get_item(stack.id)
    if meta:
        stack.name = meta.name
    who = identifier_name or owner_record.name
    how = "with Identify" if method == "spell" else "during a Short Rest study"
    return f"{who} identifies {stack.name} {how}."


def active_magic_stacks(record: CharacterRecord) -> list[tuple[ItemStack, RegistryItem]]:
    """Equipped (or carried wondrous like Pearl of Power) identified magic items whose attunement is satisfied."""
    eq_ids = equipped_item_ids(record)
    seen: set[str] = set()
    active: list[tuple[ItemStack, RegistryItem]] = []
    for stack in record.carried:
        if stack.qty <= 0 or not stack.identified:
            continue
        meta = get_item(stack.id)
        if meta is None or not meta.magic:
            continue
        if meta.requires_attunement and not stack.attuned:
            continue
        # Slotted items must be equipped in their slot; unslotted wondrous items (e.g. Pearl of Power) work while carried.
        if meta.slot is not None and stack.id not in eq_ids:
            continue
        if stack.id in seen:
            continue
        seen.add(stack.id)
        active.append((stack, meta))
    return active


def effective_ability_scores(record: CharacterRecord) -> dict[str, int]:
    """Base scores with active SRD 5.2.1 ability-floor magic items (Gauntlets, Belts, Amulet, Headband, Thunderous Greatclub)."""
    scores = {
        "strength": int(record.strength),
        "dexterity": int(record.dexterity),
        "constitution": int(record.constitution),
        "intelligence": int(record.intelligence),
        "wisdom": int(record.wisdom),
        "charisma": int(record.charisma),
    }
    for _stack, meta in active_magic_stacks(record):
        floors = meta.modifiers.get("ability_floor")
        if isinstance(floors, dict):
            for ab, floor_val in floors.items():
                if ab in scores:
                    scores[ab] = max(scores[ab], int(floor_val))
    return scores


def magic_ac_bonus(record: CharacterRecord) -> int:
    """Additional AC from magic armor (+1..+3), magic shields (+1..+3 above base +2), Cloak/Ring of Protection, Bracers of Defense, Staff of Power."""
    bonus = 0
    eq = record.equipped
    armor_id = eq.armor
    if armor_id:
        ameta = get_item(armor_id)
        if ameta and ameta.armor:
            astack = find_stack(record, armor_id)
            if astack and astack.identified and (not ameta.requires_attunement or astack.attuned):
                bonus += int(ameta.armor.get("ac_bonus", 0))
    # Active off-hand magic shield bonus above standard Shield's +2 (already applied in srd/character.py armor_class)
    off_id = eq.weapon_sets[eq.active_set].off_hand if eq.weapon_sets else ("shield" if eq.shield else None)
    if off_id and is_shield_item(off_id):
        from srd.w7_equipment import has_shield_training
        if has_shield_training(record):
            smeta = get_item(off_id)
            sstack = find_stack(record, off_id)
            if smeta and smeta.shield_ac_bonus > 2 and sstack and sstack.identified and (not smeta.requires_attunement or sstack.attuned):
                bonus += smeta.shield_ac_bonus - 2
    unarmored = not armor_id or (get_item(armor_id) is not None and (get_item(armor_id).armor or {}).get("armor_category") == "none")
    no_shield = not (off_id and is_shield_item(off_id))
    for _stack, meta in active_magic_stacks(record):
        bonus += int(meta.modifiers.get("ac_bonus", 0))
        if unarmored and no_shield:
            bonus += int(meta.modifiers.get("unarmored_ac_bonus", 0))
    return bonus


def active_weapon_magic_bonus(record: CharacterRecord, weapon_id: str | None) -> tuple[int, int, dict[str, Any]]:
    """Return (attack_bonus, damage_bonus, extra_spec) for an equipped weapon."""
    if not weapon_id:
        return 0, 0, {}
    meta = get_item(weapon_id)
    if meta is None or meta.weapon is None or not meta.magic:
        return 0, 0, {}
    stack = find_stack(record, weapon_id)
    if stack is None or not stack.identified:
        return 0, 0, {}
    if meta.requires_attunement and not stack.attuned:
        return 0, 0, {}
    w = meta.weapon
    return int(w.get("attack_bonus", 0)), int(w.get("damage_bonus", 0)), dict(w)


def sync_magic_items_to_unit(record: CharacterRecord, unit: Unit) -> None:
    """Project all active magic-item passives, weapon extras, charges, and granted item abilities onto `unit`."""
    scores = effective_ability_scores(record)
    for ab, val in scores.items():
        if val > int(getattr(unit, ab, 10)):
            setattr(unit, ab, val)

    # Re-apply CON floor to HP max if Amulet of Health raised CON above base!
    con_diff = ability_modifier(scores["constitution"]) - ability_modifier(record.constitution)
    if con_diff > 0:
        bonus_hp = con_diff * max(1, record.class_level or 1)
        unit.hp_max = record.hp_max + bonus_hp
        unit.hp = min(unit.hp_max, max(0, record.hp + bonus_hp))

    # Apply Darkvision bonus (Goggles of Night, SRD 5.2.1 p. 224)
    for _stack, meta in active_magic_stacks(record):
        dv_b = int(meta.modifiers.get("darkvision_bonus_feet", 0))
        if dv_b:
            unit.darkvision_feet = (unit.darkvision_feet or 0) + dv_b

    # Apply magic weapon atk/dmg & collect on-hit effects
    atk_b, dmg_b, wspec = active_weapon_magic_bonus(record, record.equipped.weapon)
    if atk_b or dmg_b:
        unit.attack_bonus += atk_b
        unit.melee_attack = unit.attack_bonus
        unit.damage_modifier += dmg_b
        unit.melee_damage += dmg_b

    # Aggregate passive modifiers across all active magic items
    save_bonus = 0
    spell_atk_bonus = 0
    spell_dc_bonus = 0
    ignore_half_cover_spells = False
    initiative_adv = False
    stealth_adv = False
    perception_adv = False
    spell_save_adv = False
    spell_atk_disadv_against = False
    negate_crits = False
    displacement = False
    ignore_dt = False
    magic_freedom = False
    water_breathing = False
    swim_speed = 0
    min_speed = 0
    ignore_heavy_pen = False
    death_save_floor = 0
    double_hit_die = False
    skill_bonuses: dict[str, int] = {}
    item_charges: dict[str, int] = {}

    for stack, meta in active_magic_stacks(record):
        mods = meta.modifiers
        save_bonus += int(mods.get("save_bonus", 0))
        spell_atk_bonus += int(mods.get("spell_attack_bonus", 0))
        spell_dc_bonus += int(mods.get("spell_save_dc_bonus", 0))
        if mods.get("ignore_half_cover_spells"):
            ignore_half_cover_spells = True
        if mods.get("initiative_advantage"):
            initiative_adv = True
        if mods.get("stealth_advantage"):
            stealth_adv = True
        if mods.get("perception_advantage"):
            perception_adv = True
        if mods.get("spell_save_advantage"):
            spell_save_adv = True
        if mods.get("spell_attack_disadvantage_against"):
            spell_atk_disadv_against = True
        if mods.get("negate_critical_hits"):
            negate_crits = True
        if mods.get("displacement"):
            displacement = True
        if mods.get("ignore_difficult_terrain"):
            ignore_dt = True
        if mods.get("magic_freedom"):
            magic_freedom = True
        if mods.get("water_breathing"):
            water_breathing = True
        swim_speed = max(swim_speed, int(mods.get("swim_speed_feet", 0)))
        min_speed = max(min_speed, int(mods.get("min_speed_feet", 0)))
        if mods.get("ignore_heavy_armor_speed_penalty"):
            ignore_heavy_pen = True
        death_save_floor = max(death_save_floor, int(mods.get("death_save_floor", 0)))
        if mods.get("double_hit_die_healing"):
            double_hit_die = True
        for res in mods.get("resistances", ()):
            if res not in unit.damage_resistances:
                unit.damage_resistances.append(res)
        for imm in mods.get("immunities", ()):
            if imm not in unit.damage_immunities:
                unit.damage_immunities.append(imm)
        for cimm in mods.get("condition_immunities", ()):
            if cimm not in unit.condition_immunities:
                unit.condition_immunities.append(cimm)
        for sk, sval in (mods.get("skill_bonus") or {}).items():
            skill_bonuses[sk] = skill_bonuses.get(sk, 0) + int(sval)
        if meta.max_charges:
            chg = stack.charges if stack.charges is not None else meta.max_charges
            item_charges[stack.id] = chg
        for abil_id in meta.granted_abilities:
            if abil_id not in unit.granted_abilities:
                unit.granted_abilities = [*unit.granted_abilities, abil_id]
            if meta.max_charges:
                unit.feature_uses[f"item_charges:{stack.id}"] = item_charges[stack.id]
                if abil_id == "wand_magic_missiles":
                    # Mirror charges into wand_charges so the wand_magic_missiles resolver works for shop-bought wands too.
                    unit.feature_uses["wand_charges"] = item_charges[stack.id]
                    unit.feature_uses.setdefault("wand_destroyed", 0)
                    for tier_id in ("wand_magic_missiles_2", "wand_magic_missiles_3"):
                        if tier_id not in unit.granted_abilities:
                            unit.granted_abilities = [*unit.granted_abilities, tier_id]

    # Project carried consumable potions/items into unit.feature_uses & granted_abilities
    consumable_counts: dict[str, int] = {}
    for stack in record.carried:
        if stack.qty <= 0:
            continue
        meta = get_item(stack.id)
        if meta is None or not meta.consumable or meta.category == "scroll":
            continue
        if meta.magic and not stack.identified:
            continue
        consumable_counts[stack.id] = consumable_counts.get(stack.id, 0) + stack.qty
        for abil_id in meta.granted_abilities:
            if abil_id == "potion_healing":
                unit.feature_uses["potion_healing"] = consumable_counts[stack.id]
            else:
                unit.feature_uses[f"item_qty:{stack.id}"] = consumable_counts[stack.id]
            if abil_id not in unit.granted_abilities:
                unit.granted_abilities = [*unit.granted_abilities, abil_id]

    if min_speed > unit.speed_feet:
        from srd.sheets import squares_from_speed
        unit.speed_feet = min_speed
        sq = squares_from_speed(unit.speed_feet)
        unit.movement_max = sq
        unit.movement_remaining = sq
    if water_breathing and "water_breathing" not in unit.conditions:
        unit.conditions.append("water_breathing")
    if swim_speed >= 40 and "cloak_of_the_tides" not in unit.conditions:
        unit.conditions.append("cloak_of_the_tides")

    summary: dict[str, Any] = {}
    if save_bonus:
        summary["save_bonus"] = save_bonus
    if spell_atk_bonus:
        summary["spell_attack_bonus"] = spell_atk_bonus
    if spell_dc_bonus:
        summary["spell_save_dc_bonus"] = spell_dc_bonus
    if ignore_half_cover_spells:
        summary["ignore_half_cover_spells"] = True
    if initiative_adv:
        summary["initiative_advantage"] = True
    if stealth_adv:
        summary["stealth_advantage"] = True
    if perception_adv:
        summary["perception_advantage"] = True
    if spell_save_adv:
        summary["spell_save_advantage"] = True
    if spell_atk_disadv_against:
        summary["spell_attack_disadvantage_against"] = True
    if negate_crits:
        summary["negate_critical_hits"] = True
    if displacement:
        summary["displacement"] = True
    if ignore_dt:
        summary["ignore_difficult_terrain"] = True
    if magic_freedom:
        summary["magic_freedom"] = True
    if ignore_heavy_pen:
        summary["ignore_heavy_armor_speed_penalty"] = True
    if death_save_floor:
        summary["death_save_floor"] = death_save_floor
    if double_hit_die:
        summary["double_hit_die_healing"] = True
    if skill_bonuses:
        summary["skill_bonus"] = skill_bonuses
    if wspec.get("extra_damage_dice") or wspec.get("slayer_dice"):
        summary["weapon_on_hit"] = {
            "extra_damage_dice": wspec.get("extra_damage_dice"),
            "extra_damage_type": wspec.get("extra_damage_type"),
            "flame_tongue": bool(wspec.get("flame_tongue")),
            "slayer_types": list(wspec.get("slayer_types") or ()),
            "slayer_dice": wspec.get("slayer_dice"),
        }
    if summary:
        unit.spell_modifiers = {**(unit.spell_modifiers or {}), UNIT_MAGIC_KEY: summary}
    elif isinstance(unit.spell_modifiers, dict) and UNIT_MAGIC_KEY in unit.spell_modifiers:
        mods_copy = dict(unit.spell_modifiers)
        mods_copy.pop(UNIT_MAGIC_KEY, None)
        unit.spell_modifiers = mods_copy


def unit_magic_meta(unit: Unit | None) -> dict[str, Any]:
    if unit is None or not isinstance(unit.spell_modifiers, dict):
        return {}
    raw = unit.spell_modifiers.get(UNIT_MAGIC_KEY)
    return raw if isinstance(raw, dict) else {}


def roll_magic_weapon_extra_damage(
    attacker: Unit,
    defender: Unit,
    dice: Dice,
    *,
    critical: bool = False,
) -> list[tuple[int, str]]:
    """Return list of (raw_amount, damage_type) extra magic-weapon damage chunks on hit."""
    on_hit = unit_magic_meta(attacker).get("weapon_on_hit")
    if not isinstance(on_hit, dict):
        return []
    chunks: list[tuple[int, str]] = []
    # Flame Tongue only adds 2d6 Fire while ignited (Bonus Action toggle; defaults to lit when equipped in showcase or toggled on)
    if on_hit.get("extra_damage_dice") and on_hit.get("extra_damage_type"):
        if not on_hit.get("flame_tongue") or attacker.feature_uses.get("flame_tongue_lit", 0) > 0:
            dmg = _roll_expr(str(on_hit["extra_damage_dice"]), dice)
            if critical:
                dmg += _roll_expr(str(on_hit["extra_damage_dice"]), dice)
            chunks.append((dmg, str(on_hit["extra_damage_type"])))
    if on_hit.get("slayer_dice") and on_hit.get("slayer_types"):
        dtype = str(getattr(defender, "creature_type", "") or "").lower()
        if dtype in {t.lower() for t in on_hit["slayer_types"]}:
            dmg = _roll_expr(str(on_hit["slayer_dice"]), dice)
            if critical:
                dmg += _roll_expr(str(on_hit["slayer_dice"]), dice)
            chunks.append((dmg, attacker.damage_type))
    return chunks


def spend_item_charges(
    record: CharacterRecord,
    unit: Unit,
    item_id: str,
    cost: int,
    dice: Dice,
    *,
    instance_id: str | None = None,
) -> tuple[bool, int, bool]:
    """Spend `cost` charges from a magic item.

    Honors Thief Rogue L13 Use Magic Device (SRD 5.2.1 p. 64): roll 1d6; on a 6, charges
    are NOT expended. Returns (preserved_by_umd, remaining_charges, burned_out).
    """
    stack = find_stack(record, item_id, instance_id=instance_id)
    meta = get_item(item_id)
    if stack is None or meta is None or not meta.max_charges:
        raise ValueError("charged_item_unavailable")
    current = stack.charges if stack.charges is not None else meta.max_charges
    if current < cost:
        raise ValueError("insufficient_charges")
    if has_use_magic_device(unit) and dice.roll(1, 6) == 6:
        unit.feature_uses[f"item_charges:{item_id}"] = current
        return True, current, False
    remaining = max(0, current - cost)
    stack.charges = remaining
    unit.feature_uses[f"item_charges:{item_id}"] = remaining
    burned_out = False
    if remaining == 0 and meta.burnout_on_one and dice.d20() == 1:
        burned_out = True
        stack.qty = 0
        stack.attuned = False
        record.carried = [s for s in record.carried if s.qty > 0]
        unit.feature_uses.pop(f"item_charges:{item_id}", None)
    return False, remaining, burned_out


def recharge_items_at_dawn(
    records: dict[str, CharacterRecord],
    units: dict[str, Unit],
    dice: Dice,
    *,
    skip_ids: frozenset[str] = frozenset(),
) -> list[str]:
    """SRD 5.2.1 p. 206: recharge carried charged items daily at dawn / Long Rest."""
    notes: list[str] = []
    for hero_id, record in records.items():
        unit = units.get(hero_id)
        for stack in record.carried:
            if stack.qty <= 0 or stack.id in skip_ids:
                continue
            meta = get_item(stack.id)
            if meta is None or not meta.max_charges or not meta.recharge_dice:
                continue
            before = stack.charges if stack.charges is not None else meta.max_charges
            if before >= meta.max_charges:
                continue
            regained = _roll_expr(meta.recharge_dice, dice)
            after = min(meta.max_charges, before + regained)
            stack.charges = after
            if unit is not None:
                unit.feature_uses[f"item_charges:{stack.id}"] = after
            notes.append(f"{record.name}'s {meta.name} regains {after - before} charge(s) ({after}/{meta.max_charges}).")
    return notes


def use_exploration_item(
    state,
    hero_id: str,
    item_id: str,
    dice: Dice,
    *,
    target_id: str | None = None,
    instance_id: str | None = None,
) -> str:
    """Use a potion, elixir, Pearl of Power, or consumable out of combat."""
    record = state.party.records.get(hero_id)
    unit = state.party.units.get(hero_id)
    if record is None or unit is None or unit.hp <= 0 or unit.dead:
        raise ValueError("hero_unavailable")
    stack = find_stack(record, item_id, instance_id=instance_id)
    meta = get_item(item_id)
    if stack is None or meta is None:
        raise ValueError("item_not_carried")
    if meta.magic and not stack.identified:
        raise ValueError("identify_before_use")
    if meta.requires_attunement and not stack.attuned:
        raise ValueError("attune_before_use")
    tgt_id = target_id or hero_id
    tgt_unit = state.party.units.get(tgt_id)
    tgt_rec = state.party.records.get(tgt_id)
    if tgt_unit is None or tgt_rec is None or tgt_unit.dead:
        raise ValueError("target_unavailable")

    eff = meta.exploration_effect or {}
    if meta.id in {"pearl_of_power", "pearl_of_viz_power"}:
        preserved, rem, _ = spend_item_charges(record, unit, stack.id, 1, dice, instance_id=stack.instance_id)
        recovered_rank = None
        for rank in (3, 2, 1):
            mx = getattr(unit, f"spell_slots_{rank}_max", 0)
            cur = getattr(unit, f"spell_slots_{rank}", 0)
            if mx > 0 and cur < mx:
                setattr(unit, f"spell_slots_{rank}", cur + 1)
                recovered_rank = rank
                break
        if recovered_rank is None:
            # Refund charge if no expended slot <= L3
            if not preserved:
                stack.charges = rem + 1
                unit.feature_uses[f"item_charges:{stack.id}"] = stack.charges
            raise ValueError("no_spent_slot_to_recover")
        return f"{record.name} uses {meta.name} and regains a Level {recovered_rank} spell slot."

    if not meta.consumable:
        raise ValueError("item_not_usable_in_explore")

    # Consume 1 copy
    stack.qty -= 1
    record.carried = [s for s in record.carried if s.qty > 0]
    if meta.id == "item.potion_healing":
        unit.feature_uses["potion_healing"] = sum(s.qty for s in record.carried if s.id == "item.potion_healing")
    else:
        unit.feature_uses[f"item_qty:{meta.id}"] = sum(s.qty for s in record.carried if s.id == meta.id)

    if "heal_dice" in eff:
        healed = _roll_expr(str(eff["heal_dice"]), dice)
        before = tgt_unit.hp
        tgt_unit.hp = min(tgt_unit.hp_max, tgt_unit.hp + healed)
        tgt_rec.hp = tgt_unit.hp
        if before == 0 and tgt_unit.hp > 0:
            tgt_unit.conditions = [c for c in tgt_unit.conditions if c not in {"unconscious", "dying"}]
        return f"{record.name} uses {meta.name} on {tgt_rec.name}, restoring {tgt_unit.hp - before} HP ({tgt_unit.hp}/{tgt_unit.hp_max})."

    if "clear_conditions" in eff or eff.get("clear_exhaustion"):
        cleared = [c for c in eff.get("clear_conditions", ()) if c in tgt_unit.conditions]
        tgt_unit.conditions = [c for c in tgt_unit.conditions if c not in set(eff.get("clear_conditions", ()))]
        if eff.get("clear_exhaustion"):
            tgt_unit.exhaustion = 0
        detail = ", ".join(c.title() for c in cleared) or "afflictions"
        return f"{record.name} uses {meta.name} on {tgt_rec.name}, clearing {detail}."

    if "temp_hp" in eff:
        tgt_unit.temp_hp = max(tgt_unit.temp_hp, int(eff["temp_hp"]))
        if eff.get("bless") and "blessed" not in tgt_unit.conditions:
            tgt_unit.conditions.append("blessed")
        return f"{record.name} drinks {meta.name}, gaining {eff['temp_hp']} Temporary HP and Bless."

    if "resistance" in eff:
        r = str(eff["resistance"])
        if r not in tgt_unit.damage_resistances:
            tgt_unit.damage_resistances.append(r)
        return f"{record.name} drinks {meta.name}, gaining {r.title()} Resistance for 1 hour."

    if "strength_floor" in eff:
        fl = int(eff["strength_floor"])
        tgt_unit.strength = max(tgt_unit.strength, fl)
        return f"{record.name} drinks {meta.name}, raising Strength to {tgt_unit.strength} for 1 hour."

    if "condition" in eff:
        cond = str(eff["condition"])
        if cond not in tgt_unit.conditions:
            tgt_unit.conditions.append(cond)
        return f"{record.name} drinks {meta.name} ({cond.replace('_', ' ').title()})."

    if meta.id == "bead_of_nourishment":
        return f"{record.name} eats a Bead of Nourishment (1 full day of rations)."

    return f"{record.name} uses {meta.name}."
