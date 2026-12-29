"""SRD 5.2 equipment costs in copper pieces, for candidate-v2 shops (BM12).

Equipment → Coins (1 GP = 100 CP), Weapons, Armor, Tools and Adventuring Gear
tables, rules/SRD_CC_v5.2.pdf; see NOTICE. Only engine item kinds that a v2 shop
may stock or buy are listed. `None` means the SRD gives no single price (Holy
Symbol: "Varies"), so it can be neither bought nor sold here. Weights live in
gear.WEIGHTS; `DISTRICT_WEIGHTS` adds items that table does not list.
"""
from __future__ import annotations

GP = 100

# Weapons table (Simple/Martial Melee and Ranged).
WEAPON_COST_CP: dict[str, int] = {
    'club': 10, 'dagger': 2 * GP, 'handaxe': 5 * GP, 'javelin': 50, 'mace': 5 * GP,
    'quarterstaff': 20, 'sickle': 1 * GP, 'spear': 1 * GP, 'light_crossbow': 25 * GP,
    'shortbow': 25 * GP, 'flail': 10 * GP, 'greataxe': 30 * GP, 'greatsword': 50 * GP,
    'longsword': 15 * GP, 'scimitar': 25 * GP, 'shortsword': 10 * GP, 'longbow': 50 * GP,
}
# Armor table.
ARMOR_COST_CP: dict[str, int] = {
    'leather': 10 * GP, 'studded_leather': 45 * GP, 'chain_shirt': 50 * GP,
    'chain_mail': 75 * GP, 'shield': 10 * GP,
}
# Tools and Adventuring Gear. Iron Spikes and Torches are priced per bundle below.
GEAR_COST_CP: dict[str, int | None] = {
    'thieves_tools': 25 * GP, 'healers_kit': 5 * GP, 'holy_symbol': None,
    'rope': 1 * GP,  # Adventuring Gear p95 / Rope p99, SRD_CC_v5.2.pdf.
}
# Magic Items → Potion of Healing (Common), Wand of Magic Missiles (Uncommon); Spellcasting Services pricing context.
MAGIC_ITEMS = frozenset({'item.potion_healing', 'wand_magic_missiles'})

COST_CP: dict[str, int | None] = {**WEAPON_COST_CP, **ARMOR_COST_CP, **GEAR_COST_CP}

# Bundles: one purchase grants `quantity` of `item`. Spikes, Iron (1 GP, 5 lb.)
# come in bundles of ten; Torch is 1 CP each, sold here in packs of five.
BUNDLES: dict[str, tuple[str, int, int]] = {
    'iron_spikes_10': ('iron_spikes', 10, 1 * GP),
    'torches_5': ('torch', 5, 5),
}
# Per-unit weights for items absent from gear.WEIGHTS (Spikes, Iron: 5 lb. / 10).
DISTRICT_WEIGHTS: dict[str, float] = {'iron_spikes': 0.5}


def buy_price_gp(cost_cp: int, percent: int) -> int:
    """Whole-gp price: ceil(cost × percent / 100). Exact integer arithmetic."""
    return -(-cost_cp * percent // (100 * GP))


def sell_price_gp(cost_cp: int) -> int:
    """Selling Equipment: half the cost, rounded down to whole gp."""
    return cost_cp // (2 * GP)


__all__ = ['BUNDLES', 'COST_CP', 'DISTRICT_WEIGHTS', 'GP', 'MAGIC_ITEMS', 'buy_price_gp',
           'sell_price_gp']
