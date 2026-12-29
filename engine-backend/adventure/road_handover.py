"""Castle-gate barge handover: bag sorting, coin rounding, Long Rest, and memory.

Rules authority:
  - Rules Glossary -> Long Rest, rules/SRD_CC_v5.2.pdf, p. 185 (at least 1 HP to
    benefit; 16-hour minimum interval before the next Long Rest).
  - Magic Items -> Wand of Magic Missiles, rules/SRD_CC_v5.2.pdf, p. 248.
  - Coin Values & Carrying Capacity, rules/SRD_CC_v5.2.pdf; see repository NOTICE.
"""
from __future__ import annotations

import random

import gear
from adventure import district_state as d
from adventure.resources import ROUNDS_PER_HOUR, durable_copy, recover
from adventure.road_memory import KeepsakeRecord, RoadMemory, build_road_memory, collect_party_road_stops
from adventure.wand_campaign import WAND_DISPLAY_NAME, WAND_ITEM_ID, WAND_MAX_CHARGES
from models import CharacterRecord, ItemStack, SavedParty, StashItem, Unit
from srd.carried_light import consume, projection, quantity
from srd.character import unit_from_character

BARGE_TRAVEL_HOURS = 16
BARGE_REST_HOURS = 8
BARGE_TOTAL_ROUNDS = (BARGE_TRAVEL_HOURS + BARGE_REST_HOURS) * ROUNDS_PER_HOUR
POTION_STASH_LIMIT = 4
POTION_WEIGHT_LB = 0.5
WAND_WEIGHT_LB = 1.0
HOLY_SYMBOL_WEIGHT_LB = 1.0

KEEPSAKE_SPECS: dict[str, tuple[str, str, str]] = {
    "item.ledger": ("Mill Crossing Ledger", "item.ledger", "drowned_mill"),
    "item.foremans_seal": ("Foreman's Seal", "item.foremans_seal", "drowned_mill"),
    "item.sphere": ("Grey Sphere", "item.sphere", "hollowbeck"),
}

CURRENCY_ITEM_GP: dict[str, int] = {
    "item.silver_sixty": 6,
    "item.grave_goods_40gp": 40,
    "item.vale_purse": 35,
}

DEFAULT_ITEM_NAMES: dict[str, str] = {
    "item.ration": "Travel Ration",
    "item.pry_bar": "Pry Bar",
    "item.strongbox_key": "Strongbox Key",
    "item.wheel_key": "Wheel Key",
    "item.crypt_key": "Crypt Key",
    "item.crowbar": "Crowbar",
    "item.lantern": "Lantern",
    "item.burial_ledger": "Burial Ledger",
    "item.pen_key": "Pen Key",
    "item.holy_symbol": "Silver Holy Symbol",
    "item.potion_healing": "Potion of Healing",
    "item.wand": WAND_DISPLAY_NAME,
    "item.ledger": "Mill Crossing Ledger",
    "item.foremans_seal": "Foreman's Seal",
    "item.sphere": "Grey Sphere",
}


def party_needs_handover(saved: SavedParty, store=None) -> bool:
    """True when a party carries shared items, loose coins, a wand, or road history."""
    if saved.money_cp % 100 != 0:
        return True
    if any(qty > 0 for qty in saved.inventory.values()):
        return True
    if saved.wand_charges > 0 or saved.wand_bearer_id:
        return True
    if saved.road_progress is not None and (
        saved.road_progress.entered_via_road or bool(saved.road_progress.completed_stops)
    ):
        return True
    if any(sid in ("drowned_mill", "hollowbeck") for sid in saved.adventure_history):
        return True
    if store is not None and collect_party_road_stops(saved, store):
        return True
    return False


def _validate_base_party(saved: SavedParty) -> tuple[dict[str, CharacterRecord], dict[str, Unit]]:
    records = {row.id: row.model_copy(deep=True) for row in saved.members}
    if len(records) != len(saved.members) or not records:
        raise ValueError("Choose distinct saved heroes for this expedition.")
    if saved.combatants and set(saved.combatants) != set(records):
        raise ValueError("The saved party has incomplete durable resources; its original record was preserved.")
    if saved.adventure_history and not saved.combatants:
        raise ValueError("This experienced party has no resource checkpoint; it cannot be reconstructed safely.")
    units = (
        {key: durable_copy(value) for key, value in saved.combatants.items()}
        if saved.combatants
        else {key: unit_from_character(row, (0, 0), "N", unit_id=key) for key, row in records.items()}
    )
    from srd.spells_l4_l6.magic_jar import new_adventure, state as jar_state

    for key, record in records.items():
        unit = units[key]
        if jar_state(unit):
            raise ValueError(f"{record.name}’s soul is outside their body. End Magic Jar before this expedition.")
        new_adventure(unit)
        if (
            unit.id != key
            or unit.controller != "player"
            or unit.class_kit != record.class_id
            or unit.class_level != record.class_level
            or unit.hp != record.hp
            or unit.hp_max != record.hp_max
            or unit.hp_max_reduction != record.hp_max_reduction
        ):
            raise ValueError("Saved hero and resource records disagree; the original party was preserved.")
    if not any(u.hp > 0 and not u.dead for u in units.values()):
        raise ValueError("No hero is conscious to make the journey to Castle Blackmarsh. Load an earlier save.")
    if any({"searing_smite", "acid_arrow"} & set(u.conditions) for u in units.values()):
        raise ValueError("Resolve ongoing combat damage before boarding the barge.")
    return records, units


def _hero_item_label(saved: SavedParty, item_id: str) -> str:
    return saved.item_names.get(item_id) or DEFAULT_ITEM_NAMES.get(
        item_id, item_id.removeprefix("item.").replace("_", " ").title()
    )


def _plan_handover(
    saved: SavedParty,
    store=None,
    *,
    wand_bearer_id: str | None = None,
    allow_wand: bool = True,
) -> dict:
    """Compute a complete, side-effect-free handover plan."""
    records, units = _validate_base_party(saved)
    member_order = [m.id for m in saved.members]
    living_ids = [hid for hid in member_order if units[hid].hp > 0 and not units[hid].dead]
    unconscious_ids = [hid for hid in member_order if hid not in living_ids]

    # Gold rounding (DESIGN §7: silver & copper rounded up to the next whole gold piece).
    extra_currency_gp = 0
    for item_id, qty in sorted(saved.inventory.items()):
        if qty > 0 and item_id in CURRENCY_ITEM_GP:
            extra_currency_gp += CURRENCY_ITEM_GP[item_id] * qty
    total_cp = int(saved.money_cp) + extra_currency_gp * 100
    gold_before = total_cp // 100
    remainder_cp = total_cp % 100
    gold_after = (total_cp + 99) // 100 if total_cp > 0 else 0

    for record in records.values():
        record.gold_gp = 0
    records[sorted(records)[0]].gold_gp = gold_after

    # Track tentative weights per hero as items are assigned.
    tentative_weight = {hid: gear.weight(records[hid]) for hid in member_order}
    tentative_stash_count = {hid: len(records[hid].stash) for hid in member_order}

    eaten_on_barge: list[dict] = []
    potions_assigned: list[dict] = []
    carried_transfers: list[dict] = []
    keepsakes: list[KeepsakeRecord] = []
    left_behind: list[dict] = []
    blockers: list[str] = []

    # Wand of Magic Missiles handling.
    has_shared_wand = saved.inventory.get("item.wand", 0) > 0 or saved.wand_charges > 0
    wand_charges = max(0, min(WAND_MAX_CHARGES, int(saved.wand_charges))) if has_shared_wand else 0
    if has_shared_wand and wand_charges == 0 and saved.inventory.get("item.wand", 0) > 0:
        # A 0-charge surviving wand still has 0/7 charges and recharges at dawn.
        wand_charges = 0
    resolved_wand_bearer: str | None = None
    needs_wand_bearer_choice = False
    wand_plan: dict | None = None

    if has_shared_wand:
        if not allow_wand:
            blockers.append(
                "This party carries the Wand of Magic Missiles, which is not yet enabled in the campaign."
            )
        else:
            candidate = wand_bearer_id if wand_bearer_id is not None else saved.wand_bearer_id
            if candidate is not None and candidate in living_ids:
                resolved_wand_bearer = candidate
            elif wand_bearer_id is not None:
                blockers.append("Choose a conscious hero in this party to carry the Wand of Magic Missiles.")
            else:
                needs_wand_bearer_choice = True

            if resolved_wand_bearer is not None:
                if tentative_weight[resolved_wand_bearer] + WAND_WEIGHT_LB > gear.capacity(records[resolved_wand_bearer]):
                    blockers.append(
                        f"{records[resolved_wand_bearer].name} cannot carry the {WAND_DISPLAY_NAME} (over carrying capacity)."
                    )
                else:
                    tentative_weight[resolved_wand_bearer] += WAND_WEIGHT_LB
            wand_plan = {
                "name": WAND_DISPLAY_NAME,
                "charges": wand_charges,
                "max_charges": WAND_MAX_CHARGES,
                "bearer_id": resolved_wand_bearer,
                "bearer_name": records[resolved_wand_bearer].name if resolved_wand_bearer else None,
            }

    # Sort all shared inventory items cleanly.
    for item_id, qty in sorted(saved.inventory.items()):
        if qty <= 0:
            continue
        if item_id in CURRENCY_ITEM_GP or item_id == "item.wand":
            continue
        label = _hero_item_label(saved, item_id)
        if item_id == "item.ration":
            eaten_on_barge.append({"id": item_id, "name": label, "qty": qty, "note": "Eaten on the barge"})
        elif item_id in KEEPSAKE_SPECS:
            k_name, icon_id, source_story = KEEPSAKE_SPECS[item_id]
            keepsakes.append(
                KeepsakeRecord(id=item_id, name=k_name, icon_id=icon_id, source_story=source_story)
            )
        elif item_id == "item.potion_healing":
            assigned_per_hero: dict[str, int] = {}
            overflow = 0
            # Round-robin across living heroes first, then any remaining hero with stash space.
            order = [*living_ids, *unconscious_ids]
            cursor = 0
            for _ in range(qty):
                placed = False
                for step in range(len(order)):
                    hid = order[(cursor + step) % len(order)]
                    if (
                        tentative_stash_count[hid] < POTION_STASH_LIMIT
                        and tentative_weight[hid] + POTION_WEIGHT_LB <= gear.capacity(records[hid])
                    ):
                        tentative_stash_count[hid] += 1
                        tentative_weight[hid] += POTION_WEIGHT_LB
                        assigned_per_hero[hid] = assigned_per_hero.get(hid, 0) + 1
                        cursor = (cursor + step + 1) % len(order)
                        placed = True
                        break
                if not placed:
                    overflow += 1
            for hid in member_order:
                count = assigned_per_hero.get(hid, 0)
                if count:
                    potions_assigned.append(
                        {"hero_id": hid, "hero_name": records[hid].name, "qty": count}
                    )
            if overflow:
                left_behind.append(
                    {
                        "id": item_id,
                        "name": "Potion of Healing",
                        "qty": overflow,
                        "note": "No free potion stash space (max 4 per hero)",
                    }
                )
        elif item_id == "item.holy_symbol":
            # Prefer a living Cleric or Paladin, then any living hero with 1 lb capacity.
            preferred = sorted(
                living_ids,
                key=lambda hid: (0 if records[hid].class_id in {"cleric", "paladin"} else 1, member_order.index(hid)),
            )
            placed_count = 0
            for _ in range(qty):
                carrier = next(
                    (
                        hid
                        for hid in preferred
                        if tentative_weight[hid] + HOLY_SYMBOL_WEIGHT_LB <= gear.capacity(records[hid])
                    ),
                    None,
                )
                if carrier is not None:
                    tentative_weight[carrier] += HOLY_SYMBOL_WEIGHT_LB
                    placed_count += 1
                    carried_transfers.append(
                        {
                            "id": "holy_symbol",
                            "name": gear.name("holy_symbol"),
                            "qty": 1,
                            "hero_id": carrier,
                            "hero_name": records[carrier].name,
                            "note": "Carried into personal gear",
                        }
                    )
            if qty - placed_count > 0:
                left_behind.append(
                    {
                        "id": item_id,
                        "name": label,
                        "qty": qty - placed_count,
                        "note": "Over carrying capacity",
                    }
                )
        else:
            left_behind.append({"id": item_id, "name": label, "qty": qty, "note": "Left behind before departure"})

    memory = build_road_memory(saved, store, keepsakes, arrived_by_barge=True)
    day_before = saved.elapsed_rounds // BARGE_TOTAL_ROUNDS + 1
    day_after = (saved.elapsed_rounds + BARGE_TOTAL_ROUNDS) // BARGE_TOTAL_ROUNDS + 1

    outcome_notes: list[str] = []
    if memory.mill_played:
        if memory.mill_running:
            outcome_notes.append("Ashgate Mill: wheel turning again; flour goes downriver on the barge.")
        else:
            outcome_notes.append("Ashgate Mill: visited, wheel still silent.")
    if memory.hollowbeck_played:
        label_map = {
            "saved": "Hollowbeck: Vale stopped and prisoners brought home.",
            "vale_stopped": "Hollowbeck: Corrin Vale stopped in the mine.",
            "bargain": "Hollowbeck: bargain struck with Corrin Vale.",
            "left_alone": "Hollowbeck: left while Corrin Vale remained in the mine.",
            "abandoned": "Hollowbeck: work abandoned before the mine was settled.",
            "too_late": "Hollowbeck: six days ran out; the shaft opened.",
            "none": "Hollowbeck: visited without taking the work.",
        }
        outcome_notes.append(label_map[memory.hollowbeck_outcome])

    return {
        "records": records,
        "units": units,
        "living_ids": living_ids,
        "unconscious_ids": unconscious_ids,
        "gold_before": gold_before,
        "remainder_cp": remainder_cp,
        "gold_after": gold_after,
        "eaten_on_barge": eaten_on_barge,
        "potions_assigned": potions_assigned,
        "carried_transfers": carried_transfers,
        "wand_plan": wand_plan,
        "needs_wand_bearer_choice": needs_wand_bearer_choice,
        "keepsakes": keepsakes,
        "left_behind": left_behind,
        "memory": memory,
        "outcome_notes": outcome_notes,
        "day_before": day_before,
        "day_after": day_after,
        "blockers": blockers,
    }


def preview_handover(
    saved: SavedParty,
    store=None,
    *,
    wand_bearer_id: str | None = None,
    allow_wand: bool = True,
):
    """Build a strict `HandoverPreview` for UI confirmation before departure."""
    import campaign_api_models as m

    try:
        plan = _plan_handover(saved, store, wand_bearer_id=wand_bearer_id, allow_wand=allow_wand)
    except ValueError as exc:
        return m.HandoverPreview(
            party_id=saved.id,
            party_name=saved.name,
            party_revision=saved.revision,
            can_depart=False,
            blockers=[str(exc)],
            gold_before_gp=saved.money_cp // 100,
            remainder_cp=saved.money_cp % 100,
            gold_after_gp=(saved.money_cp + 99) // 100 if saved.money_cp > 0 else 0,
            day_before=saved.elapsed_rounds // BARGE_TOTAL_ROUNDS + 1,
            day_after=(saved.elapsed_rounds + BARGE_TOTAL_ROUNDS) // BARGE_TOTAL_ROUNDS + 1,
        )

    records = plan["records"]
    living_choices = [m.Choice(id=hid, name=records[hid].name) for hid in plan["living_ids"]]
    can_depart = not plan["blockers"] and not plan["needs_wand_bearer_choice"]

    wand_view = None
    if plan["wand_plan"] is not None:
        wp = plan["wand_plan"]
        wand_view = m.HandoverWandView(
            name=wp["name"],
            charges=wp["charges"],
            max_charges=wp["max_charges"],
            bearer_id=wp["bearer_id"],
            bearer_name=wp["bearer_name"],
            needs_bearer_choice=plan["needs_wand_bearer_choice"],
        )

    return m.HandoverPreview(
        party_id=saved.id,
        party_name=saved.name,
        party_revision=saved.revision,
        can_depart=can_depart,
        blockers=list(plan["blockers"]),
        gold_before_gp=plan["gold_before"],
        remainder_cp=plan["remainder_cp"],
        gold_after_gp=plan["gold_after"],
        day_before=plan["day_before"],
        day_after=plan["day_after"],
        rested_heroes=[records[hid].name for hid in plan["living_ids"]],
        unrested_heroes=[records[hid].name for hid in plan["unconscious_ids"]],
        potions=[m.HandoverPotionAssignment(**row) for row in plan["potions_assigned"]],
        carried_items=[m.HandoverCarriedItem(**row) for row in plan["carried_transfers"]],
        wand=wand_view,
        wand_bearer_choices=living_choices if plan["wand_plan"] is not None else [],
        keepsakes=[
            m.KeepsakeView(id=k.id, name=k.name, icon_id=k.icon_id, source_story=k.source_story)
            for k in plan["keepsakes"]
        ],
        eaten_on_barge=[m.HandoverItemNote(**row) for row in plan["eaten_on_barge"]],
        left_behind=[m.HandoverItemNote(**row) for row in plan["left_behind"]],
        outcomes=list(plan["outcome_notes"]),
    )


def _apply_barge_passage_and_rest(
    records: dict[str, CharacterRecord],
    units: dict[str, Unit],
    living_ids: list[str],
    elapsed_rounds: int,
) -> tuple[int, int]:
    """Advance +16h travel + 8h Long Rest (+14,400 rounds total) per SRD 5.2 p. 185.

    Always satisfies the 16-hour interval before the next Long Rest. Only heroes
    starting with >= 1 HP recover; lit torches/lanterns burn down cleanly.
    """
    for hero_id, record in records.items():
        item = record.light_state.get("lit")
        if item:
            fuel = record.light_state.setdefault("fuel", {})
            fuel[item] = max(0, fuel.get(item, 0) - BARGE_TOTAL_ROUNDS)
            if fuel[item] == 0:
                record.light_state.pop("lit", None)
                if item == "torch" and quantity(record, item):
                    consume(record, item)
                    if not quantity(record, item):
                        gear.normalize(record)
                        for preset in record.equipped.weapon_sets:
                            if preset.main_hand == item:
                                preset.main_hand = None
                            if preset.off_hand == item:
                                preset.off_hand = None
                        gear.validate(record)
                        gear.apply_stats(record, units[hero_id], record)
        units[hero_id].carried_light = projection(record)

    from srd.mastery import capacity as mastery_capacity

    for hero_id, unit in units.items():
        unit.concentrating_ability = ""
        unit.concentration_rounds_left = 0
        unit.concentration_target_ids = []
        if unit.wild_shape_backup:
            # Leave Wild Shape before resting (matches district_services.rest).
            backup = unit.wild_shape_backup
            unit.wild_shape_backup = None
            unit.timed_conditions.pop("wild_shape", None)
            unit.conditions = [c for c in unit.conditions if c != "wild_shape"]
            for field in ("armor_class", "melee_defense", "speed_squares", "attack_name", "attack_bonus", "damage_die", "damage_modifier"):
                if field in backup:
                    setattr(unit, field, backup[field])
            gear.apply_stats(records[hero_id], unit, records[hero_id])

    for hero_id in living_ids:
        unit = units[hero_id]
        if unit.hp <= 0 or unit.dead:
            continue
        recover(unit, unit.model_copy(deep=True))
        if mastery_capacity(unit.class_kit, unit.class_level):
            unit.mastery_rest_pending = True
            unit.spell_choice_revision += 1
        if unit.spell_selection is not None and unit.class_kit in {"wizard", "cleric", "druid", "paladin", "ranger"}:
            unit.spell_rest_pending = True
            unit.spell_choice_revision += 1

    for hero_id, record in records.items():
        unit = units[hero_id]
        record.hp, record.hp_max = unit.hp, unit.hp_max
        record.hp_max_reduction = unit.hp_max_reduction

    final_elapsed = elapsed_rounds + BARGE_TOTAL_ROUNDS
    return final_elapsed, final_elapsed


def prepare_handover_party(
    saved: SavedParty,
    store=None,
    *,
    wand_bearer_id: str | None = None,
    allow_wand: bool = True,
) -> tuple[d.Party, RoadMemory, int, int]:
    """Produce an independent campaign `d.Party`, `RoadMemory`, and post-barge clock.

    Never mutates `saved` or any existing save on disk.
    """
    plan = _plan_handover(saved, store, wand_bearer_id=wand_bearer_id, allow_wand=allow_wand)
    if plan["blockers"]:
        raise ValueError(plan["blockers"][0])
    if plan["needs_wand_bearer_choice"]:
        raise ValueError("Choose which hero carries the Wand of Magic Missiles before boarding the barge.")

    records: dict[str, CharacterRecord] = plan["records"]
    units: dict[str, Unit] = plan["units"]

    # Apply planned potions into hero stashes.
    for row in plan["potions_assigned"]:
        rec = records[row["hero_id"]]
        for _ in range(row["qty"]):
            rec.stash.append(
                StashItem(id="item.potion_healing", name="Potion of Healing", type="consumable")
            )

    # Apply planned personal carried items (e.g. Hollowbeck holy_symbol).
    for row in plan["carried_transfers"]:
        rec = records[row["hero_id"]]
        existing = next((s for s in rec.carried if s.id == row["id"] and s.quality is None and s.charges is None), None)
        if existing is not None:
            existing.qty += row["qty"]
        else:
            rec.carried.append(ItemStack(id=row["id"], name=row["name"], qty=row["qty"]))

    # Run the +1 day barge trip and SRD 5.2 Long Rest BEFORE placing the wand, so
    # the wand arrives with the exact charges confirmed in the handover list.
    final_elapsed, final_last_rest = _apply_barge_passage_and_rest(
        records, units, plan["living_ids"], saved.elapsed_rounds
    )

    if plan["wand_plan"] is not None:
        wp = plan["wand_plan"]
        bearer = records[wp["bearer_id"]]
        bearer.carried.append(
            ItemStack(
                id=WAND_ITEM_ID,
                name=WAND_DISPLAY_NAME,
                qty=1,
                charges=wp["charges"],
            )
        )

    party = d.Party(
        records=records,
        units=units,
        currency_gp=plan["gold_after"],
        xp_remainder=saved.xp_remainder,
    )
    return party, plan["memory"], final_elapsed, final_last_rest
