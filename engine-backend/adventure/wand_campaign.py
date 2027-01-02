"""Wand of Magic Missiles campaign persistence, combat wiring, and dawn recharge.

Rules authority: Magic Items -> Wand of Magic Missiles, rules/SRD_CC_v5.2.pdf, p. 248.
- 7 charges maximum; while holding it, expend 1–3 charges to cast Magic Missile.
- Regains 1d6 + 1 expended charges daily at dawn (capped at 7).
- If the last charge is expended, roll 1d20; on a 1, the wand crumbles to ashes
  and is destroyed (rolled in `game_ability_dispatch.py`, persisted here).
"""
from __future__ import annotations

import random

from models import CharacterRecord, ItemStack, Unit
from srd.dice import Dice

WAND_ITEM_ID = "wand_magic_missiles"
WAND_ITEM_IDS: frozenset[str] = frozenset({"wand_magic_missiles", "wand_of_magic_missiles"})
WAND_DISPLAY_NAME = "Wand of Magic Missiles"
WAND_MAX_CHARGES = 7
WAND_ABILITY_IDS: tuple[str, ...] = (
    "wand_magic_missiles",
    "wand_magic_missiles_2",
    "wand_magic_missiles_3",
)


def find_wand_stack(record: CharacterRecord) -> ItemStack | None:
    """Return the first carried Wand of Magic Missiles stack, if any.

    Recognizes both the Drowned Mill / Hollowbeck handover ID (`wand_magic_missiles`)
    and the SRD 5.2.1 registry / merchant ID (`wand_of_magic_missiles`).
    """
    for stack in record.carried:
        if stack.id in WAND_ITEM_IDS and stack.qty > 0 and stack.identified:
            return stack
    return None


def has_wand(record: CharacterRecord) -> bool:
    return find_wand_stack(record) is not None


def project_wand_to_unit(record: CharacterRecord, unit: Unit) -> None:
    """Grant Wand of Magic Missiles abilities and live charges to a combat `Unit`.

    Zero-op for heroes without a carried wand so existing non-wand arenas remain
    byte- and RNG-identical.
    """
    stack = find_wand_stack(record)
    if stack is None:
        return
    charges = WAND_MAX_CHARGES if stack.charges is None else max(0, min(WAND_MAX_CHARGES, int(stack.charges)))
    for ability_id in WAND_ABILITY_IDS:
        if ability_id not in unit.granted_abilities:
            unit.granted_abilities.append(ability_id)
    unit.feature_uses["wand_charges"] = charges
    unit.feature_uses["wand_destroyed"] = 0


def reconcile_wand_from_unit(record: CharacterRecord, unit: Unit) -> None:
    """Write remaining charges back to `record.carried` or remove a crumbled wand.

    Must run BEFORE `durable_copy(unit)` (which deliberately strips combat-only
    wand keys) and must run even when `unit.dead` or `unit.hp <= 0`.
    """
    stack = find_wand_stack(record)
    if stack is None:
        return
    if int(unit.feature_uses.get("wand_destroyed", 0)):
        # Remove exactly one wand copy (a wand stack never merges, qty == 1).
        if stack.qty <= 1:
            record.carried = [row for row in record.carried if row is not stack]
        else:
            stack.qty -= 1
        return
    if "wand_charges" in unit.feature_uses:
        remaining = max(0, min(WAND_MAX_CHARGES, int(unit.feature_uses["wand_charges"])))
        stack.charges = remaining


def recharge_wands_for_dawns(
    state,
    dawns: int,
    rng: random.Random | None,
    *,
    game=None,
) -> list[tuple[str, int, int]]:
    """Regain 1d6 + 1 charges per crossed dawn for every carried wand below max.

    CRITICAL: Never touches `rng` unless `dawns > 0` AND a hero actually carries
    a wand with fewer than 7 charges, preserving bit-exact RNG on all non-wand
    campaigns and combat replay fixtures.
    """
    if dawns <= 0:
        return []
    recharged: list[tuple[str, int, int]] = []
    for hero_id in sorted(state.party.records):
        record = state.party.records[hero_id]
        stack = find_wand_stack(record)
        if stack is None:
            continue
        current = WAND_MAX_CHARGES if stack.charges is None else int(stack.charges)
        if current >= WAND_MAX_CHARGES:
            continue
        if rng is None:
            raise ValueError("wand_dawn_recharge_requires_rng")
        dice = Dice(rng)
        before = current
        for _ in range(dawns):
            if current >= WAND_MAX_CHARGES:
                break
            current = min(WAND_MAX_CHARGES, current + dice.roll(1, 6) + 1)
        stack.charges = current
        if game is not None and hero_id in getattr(game, "units", {}):
            unit = game.units[hero_id]
            if not int(unit.feature_uses.get("wand_destroyed", 0)):
                unit.feature_uses["wand_charges"] = current
        recharged.append((hero_id, before, current))
    return recharged
