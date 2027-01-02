"""SRD 5.2.1 Tiered Merchants, Staged Barter Economy, Buyback & Enriched Inventory Projections.

Rules authority: rules/SRD_CC_v5.2.1.pdf (Equipment pp. 89–103; Magic Items pp. 204–253; see NOTICE).
Hard-locked files stay untouched; legacy `buy()` / `sell()` continue working unchanged.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
from pathlib import Path
import random
from typing import Any
from uuid import uuid4

import gear
from adventure import district_devices as devices
from adventure import district_services as services
from adventure.district_state import (
    MerchantLedgerItem,
    MerchantState,
    ShopOffer,
    ShopSale,
    ShopView,
    State,
)
from models import CharacterRecord, ItemStack
from srd.item_registry import (
    get_item,
    item_base_gp,
    item_display_name,
    item_rarity_rank,
    item_sell_gp,
    item_stats_lines,
    query_items,
)
from srd.magic_items import (
    attunement_eligibility,
    equipped_item_ids,
    new_item_stack,
)

ROUNDS_PER_DAY = 14_400  # 24h * 60m * 10 rounds/min

TIER_MIN_LEVEL: dict[int, int] = {1: 1, 2: 5, 3: 11, 4: 17}
# Calibrated against SRD 5.2.1 50% resale values (pp. 205-206):
# T1 Uncommon sell 200 gp | T2 Rare sell 2,000 gp | T3 Very Rare sell 20,000 gp | T4 Legendary sell 100,000 gp.
TIER_MERCHANT_GOLD: dict[int, int] = {1: 800, 2: 4000, 3: 25000, 4: 100000}
TIER_REFRESH_DAYS: dict[int, int] = {1: 3, 2: 4, 3: 5, 4: 7}

# Curated rotating curio window per shop_tier bucket (purely merchant/region themed).
HUB_ROTATING_WINDOW: tuple[tuple[int, int], ...] = ((1, 8), (2, 6), (3, 4), (4, 2))
TEMPLE_ROTATING_WINDOW: tuple[tuple[int, int], ...] = ((1, 3), (2, 3), (3, 2), (4, 1))
REGION_ROTATING_WINDOW: tuple[tuple[int, int], ...] = ((1, 4), (2, 3), (3, 2), (4, 1))

RARITY_MAX_STOCK: dict[str, int | None] = {
    "mundane": None,
    "common": None,
    "uncommon": 3,
    "rare": 2,
    "very_rare": 1,
    "legendary": 1,
    "artifact": 1,
}

# Default merchant tier gate by SRD 5.2.1 rarity (overridable via item.shop_tier in registry.json)
RARITY_SHOP_TIER: dict[str, int] = {
    "mundane": 1,
    "common": 1,
    "uncommon": 1,
    "rare": 2,
    "very_rare": 3,
    "legendary": 4,
    "artifact": 4,
}

# Protected quest / key / non-resellable temple supply items that merchants never buy
PROTECTED_QUEST_ITEMS: frozenset[str] = frozenset({
    "spellbook",
    "holy_symbol",
    "arcane_focus",
    "druidic_focus",
    "diamond_300gp",
})


@dataclass(frozen=True, slots=True)
class MerchantStockEntry:
    item_id: str
    tier: int = 1
    qty: int = 1
    quality: str | None = None
    override_gp: int | None = None
    max_stock: int | None = None
    rotating: bool = False


@dataclass(frozen=True, slots=True)
class MerchantProfile:
    id: str
    name: str
    subtitle: str
    portrait: str
    location_ids: tuple[str, ...]
    gold_multiplier: float = 1.0
    faction_id: str | None = None
    hub_accessible: bool = False
    region_arc: str | None = None
    query_tags: tuple[str, ...] = ()
    allowed_pools: tuple[str, ...] = ("merchant_core", "merchant_rotating")
    core_stock: tuple[MerchantStockEntry, ...] = ()
    rotating_window: tuple[tuple[int, int], ...] = HUB_ROTATING_WINDOW

    @property
    def stock(self) -> tuple[MerchantStockEntry, ...]:
        return resolved_stock(self)


def _e(
    item_id: str,
    tier: int = 1,
    *,
    qty: int = 1,
    quality: str | None = None,
    max_stock: int | None = -1,  # type: ignore[assignment]
    rotating: bool = False,
) -> MerchantStockEntry:
    meta = get_item(item_id)
    ms: int | None
    if max_stock == -1:
        ms = RARITY_MAX_STOCK.get(meta.rarity if meta else "mundane")
    else:
        ms = max_stock
    return MerchantStockEntry(
        item_id=item_id,
        tier=tier,
        qty=qty,
        quality=quality,
        max_stock=ms,
        rotating=rotating,
    )


def _entry_shop_tier(item) -> int:
    return item.shop_tier if item.shop_tier is not None else RARITY_SHOP_TIER.get(item.rarity, 1)


def _stock_sort_key(item):
    return (
        _entry_shop_tier(item),
        item_rarity_rank(item.id),
        item.category,
        item.base_gp,
        item.id,
    )


def _select_rotating_bucket(
    shop_id: str,
    tier_bucket: int,
    candidates: list,
    limit: int,
    refresh_day: int,
) -> list:
    """Deterministically roll a curated rotating curio slice for `(shop_id, tier_bucket, refresh_day)`."""
    if limit <= 0 or not candidates:
        return []
    ordered = sorted(candidates, key=lambda it: it.id)
    if len(ordered) <= limit:
        return ordered
    digest = hashlib.sha256(
        f"merchant_rotate:v1:{shop_id}:t{tier_bucket}:d{int(refresh_day)}".encode("utf-8")
    ).digest()
    rng = random.Random(int.from_bytes(digest[:8], "big"))
    pool = list(ordered)
    rng.shuffle(pool)
    return pool[:limit]


def core_pool(profile: MerchantProfile) -> list:
    """All `merchant_core` items matching `profile.query_tags` (always stocked)."""
    if not profile.query_tags or "merchant_core" not in profile.allowed_pools:
        return []
    items = query_items(merchant_tags=profile.query_tags, pools=("merchant_core",))
    items.sort(key=_stock_sort_key)
    return items


def rotating_pool(profile: MerchantProfile) -> list:
    """All pure `merchant_rotating` curios matching `profile.query_tags` (excluding `merchant_core`)."""
    if not profile.query_tags or "merchant_rotating" not in profile.allowed_pools:
        return []
    items = [
        it
        for it in query_items(merchant_tags=profile.query_tags, pools=("merchant_rotating",))
        if "merchant_core" not in it.pools
    ]
    items.sort(key=_stock_sort_key)
    return items


def resolved_stock(
    profile: MerchantProfile,
    *,
    refresh_day: int = 0,
    include_all_rotating: bool = False,
) -> tuple[MerchantStockEntry, ...]:
    """Resolve a merchant's live stock: always-available core staples + deterministic rotating curios."""
    entries: list[MerchantStockEntry] = []
    seen: set[str] = set()

    # 1) Core staples (always available for this merchant/region)
    for it in core_pool(profile):
        if it.id in seen:
            continue
        seen.add(it.id)
        entries.append(
            MerchantStockEntry(
                item_id=it.id,
                tier=_entry_shop_tier(it),
                qty=1,
                max_stock=RARITY_MAX_STOCK.get(it.rarity),
                rotating=False,
            )
        )

    # 2) Dynamic scroll staples (Temple of Thor, Thil's Emporium)
    for staple in profile.core_stock:
        if staple.item_id not in seen:
            seen.add(staple.item_id)
            entries.append(staple)

    # 3) Rotating curios (curated deterministic window per refresh_day, purely world-themed)
    rot_items = rotating_pool(profile)
    if rot_items:
        if include_all_rotating:
            selected_rot = rot_items
        else:
            window_map = dict(profile.rotating_window)
            by_tier: dict[int, list] = {}
            for it in rot_items:
                by_tier.setdefault(_entry_shop_tier(it), []).append(it)
            selected_rot = []
            for t_bucket in sorted(by_tier):
                limit = window_map.get(t_bucket, 2)
                selected_rot.extend(
                    _select_rotating_bucket(
                        profile.id,
                        t_bucket,
                        by_tier[t_bucket],
                        limit,
                        refresh_day,
                    )
                )
            selected_rot.sort(key=_stock_sort_key)

        for it in selected_rot:
            if it.id in seen:
                continue
            seen.add(it.id)
            entries.append(
                MerchantStockEntry(
                    item_id=it.id,
                    tier=_entry_shop_tier(it),
                    qty=1,
                    max_stock=RARITY_MAX_STOCK.get(it.rarity),
                    rotating=True,
                )
            )

    return tuple(entries)


# ---------------------------------------------------------------------------
# Specialized Hub Merchants + Regional Outfitters (Tag-Driven via registry.json)
# Only dynamic `spell_scroll:<spell_id>` staples live here; all items, armor,
# weapons, shields, potions, wands, staves, and future gear waves resolve via tags.
# ---------------------------------------------------------------------------

TEMPLE_SCROLL_STAPLES: tuple[MerchantStockEntry, ...] = (
    _e("spell_scroll:cure_wounds", 1), _e("spell_scroll:healing_word", 1),
    _e("spell_scroll:bless", 1), _e("spell_scroll:lesser_restoration", 1),
    _e("spell_scroll:aid", 1),
    _e("spell_scroll:revivify", 2), _e("spell_scroll:dispel_magic", 2),
    _e("spell_scroll:spirit_guardians", 2), _e("spell_scroll:mass_healing_word", 2),
    _e("spell_scroll:greater_restoration", 3), _e("spell_scroll:heal", 3),
    _e("spell_scroll:mass_cure_wounds", 3),
    _e("spell_scroll:resurrection", 4), _e("spell_scroll:holy_aura", 4),
)

EMPORIUM_SCROLL_STAPLES: tuple[MerchantStockEntry, ...] = (
    _e("spell_scroll:identify", 1), _e("spell_scroll:shield", 1),
    _e("spell_scroll:magic_missile", 1), _e("spell_scroll:mage_armor", 1),
    _e("spell_scroll:misty_step", 1), _e("spell_scroll:web", 1),
    _e("spell_scroll:fireball", 2), _e("spell_scroll:lightning_bolt", 2),
    _e("spell_scroll:fly", 2), _e("spell_scroll:counterspell", 2),
    _e("spell_scroll:haste", 2), _e("spell_scroll:dimension_door", 2),
    _e("spell_scroll:cone_of_cold", 3), _e("spell_scroll:teleport", 3),
    _e("spell_scroll:chain_lightning", 3), _e("spell_scroll:sunbeam", 3),
    _e("spell_scroll:maze", 4), _e("spell_scroll:power_word_stun", 4),
    _e("spell_scroll:meteor_swarm", 4), _e("spell_scroll:foresight", 4),
    _e("spell_scroll:wish", 4),
)

_REGION_NAMES: dict[str, tuple[str, str, str]] = {
    "castle_intrigue": ("Castle Blackmarsh Quartermaster", "Undercastle Arms & Covert Gear", "npc_hessian"),
    "dragon_mountain": ("Dragon Mountain Outfitter", "High-Pass Expedition Goods & Fire Wards", "npc_ned"),
    "western_wilds": ("Western Wilds Factor", "Borderland Salvage & Swamp Gear", "npc_tam"),
    "southern_frontier": ("Southern Frontier Outfitter", "Coastland Trade & Garrison Arms", "npc_sela"),
    "ostrobard": ("Ostrobard Steppe Trader", "Outrider Mounts, Steel & Bows", "ranger"),
    "raven": ("Ravenhold Camp Armorer", "Ironworks, Hauberks & War Supplies", "fighter"),
    "northeast_wilds": ("Northeast Wilds Woodcraft", "Elven-Crafted Bows & Trail Gear", "elf_rogue"),
    "greywoods_shire": ("Greywoods Shire Apothecary", "Hearth Wards, Blades & Tonics", "cleric"),
    "smoking_bay": ("Smoking Bay Harbor Broker", "Sea-Charted Arms & Reef Salvage", "npc_sela"),
}

HUB_TOWN_LOCATIONS: frozenset[str] = frozenset({
    "loc.bm.harbor",
    "loc.bm.temple",
    "loc.bm.inn",
    "loc.bmu.gate",
    "loc.bmu.dax",
    "loc.bmu.hub",
})

MERCHANT_PROFILES: dict[str, MerchantProfile] = {
    "shop.bmu.dax": MerchantProfile(
        id="shop.bmu.dax",
        name="Dax's Emporium",
        subtitle="Masterwork Arms, Armor & Enchanted Martial Gear",
        portrait="npc_hessian",
        location_ids=("loc.bmu.dax",),
        gold_multiplier=1.2,
        hub_accessible=True,
        query_tags=("martial", "outfitter"),
    ),
    "shop.bm.temple": MerchantProfile(
        id="shop.bm.temple",
        name="Temple of Thor",
        subtitle="Healing Potions, Tonics, Divine Relics & Scrolls",
        portrait="cleric",
        location_ids=("loc.bm.temple",),
        gold_multiplier=1.0,
        hub_accessible=True,
        query_tags=("divine", "apothecary"),
        core_stock=TEMPLE_SCROLL_STAPLES,
        rotating_window=TEMPLE_ROTATING_WINDOW,
    ),
    "shop.bm.emporium": MerchantProfile(
        id="shop.bm.emporium",
        name="Thil's Emporium of the Strange & Arcane",
        subtitle="Wands, Staves, Wondrous Curios & Spell Scrolls",
        portrait="mage",
        location_ids=("loc.bmci.emporium_arcane",),
        gold_multiplier=1.5,
        hub_accessible=True,
        query_tags=("arcane",),
        core_stock=EMPORIUM_SCROLL_STAPLES,
        rotating_window=HUB_ROTATING_WINDOW,
    ),
}

for _arc, (_rname, _rsub, _rport) in _REGION_NAMES.items():
    MERCHANT_PROFILES[f"shop.region.{_arc}"] = MerchantProfile(
        id=f"shop.region.{_arc}",
        name=_rname,
        subtitle=_rsub,
        portrait=_rport,
        location_ids=(),
        gold_multiplier=1.0,
        region_arc=_arc,
        query_tags=(f"region:{_arc}",),
        rotating_window=REGION_ROTATING_WINDOW,
    )


# ---------------------------------------------------------------------------
# Boss / Treasure Party-Fitted Major Loot (SRD 5.2.1 Loot Director)
# ---------------------------------------------------------------------------


def grant_encounter_magic_loot(
    state: State,
    encounter_id: str,
    *,
    rng: random.Random | None = None,
    recipient_hero: str | None = None,
) -> list[str]:
    """Grant deterministic, 100% party-fitted SRD 5.2.1 Major Loot for a cleared encounter."""
    from adventure.loot_director import grant_encounter_hoard

    return grant_encounter_hoard(
        state,
        encounter_id,
        rng=rng,
        recipient_hero=recipient_hero,
    )


def promote_relic_to_carried(state: State, item_id: str, hero_id: str | None = None) -> ItemStack | None:
    """Promote Blackmarsh legacy region-flag relics into real equippable ItemStack entries (idempotent)."""
    if not state.party.records:
        return None
    for rec in state.party.records.values():
        for s in rec.carried:
            if s.id == item_id and s.qty > 0:
                return s
    target_id = hero_id if hero_id in state.party.records else next(iter(state.party.records))
    rec = state.party.records[target_id]
    return acquire_item(state, rec, item_id, qty=1, identified=True)


def acquire_item(
    state: State,
    record: CharacterRecord,
    item_id: str,
    *,
    qty: int = 1,
    quality: str | None = None,
    identified: bool = True,
    charges: int | None = None,
) -> ItemStack:
    """Add an item to `record.carried` with monotonic `acquired_round` & `acquired_seq`."""
    meta = get_item(item_id)
    stackable = bool(meta.stackable) if meta else True
    if stackable and identified and charges is None and not (meta and (meta.max_charges or meta.requires_attunement)):
        for existing in record.carried:
            if existing.id == item_id and existing.quality == quality and existing.identified == identified:
                existing.qty += qty
                existing.acquired_round = state.elapsed_rounds
                existing.acquired_seq = state.next_acquired_seq
                state.next_acquired_seq += 1
                return existing
    created: ItemStack | None = None
    copies = 1 if stackable else max(1, int(qty))
    per_qty = max(1, int(qty)) if stackable else 1
    for _ in range(copies):
        seq = state.next_acquired_seq
        state.next_acquired_seq += 1
        stack = new_item_stack(
            item_id,
            qty=per_qty,
            quality=quality,
            identified=identified,
            acquired_round=state.elapsed_rounds,
            acquired_seq=seq,
            charges=charges,
        )
        record.carried.append(stack)
        created = stack
    assert created is not None
    return created


# ---------------------------------------------------------------------------
# Tier, Stock Refresh & Merchant State
# ---------------------------------------------------------------------------


def party_tier(state: State) -> int:
    max_lvl = max((r.class_level for r in state.party.records.values()), default=1)
    if max_lvl >= 17:
        return 4
    if max_lvl >= 11:
        return 3
    if max_lvl >= 5:
        return 2
    return 1


def _campaign_day(state: State) -> int:
    return max(0, int(state.elapsed_rounds) // ROUNDS_PER_DAY)


def _profile_for(shop_id: str, program=None) -> MerchantProfile:
    if shop_id in MERCHANT_PROFILES:
        return MERCHANT_PROFILES[shop_id]
    # Dynamic fallback for fixture-defined shops (e.g. non-Blackmarsh adventures)
    return MerchantProfile(
        id=shop_id,
        name=shop_id.replace(".", " ").replace("_", " ").title(),
        subtitle="Local Outfitter & Trader",
        portrait="npc_hessian",
        location_ids=(),
    )


def _base_stock_map(profile: MerchantProfile, *, refresh_day: int = 0) -> dict[str, int]:
    stock: dict[str, int] = {}
    for entry in resolved_stock(profile, refresh_day=refresh_day):
        if entry.max_stock is not None:
            stock[entry.item_id] = entry.max_stock
    return stock


def ensure_merchant_state(state: State, shop_id: str, program=None) -> tuple[MerchantState, int, int]:
    """Ensure `state.merchants[shop_id]` exists & refreshes when elapsed days >= interval.

    Returns (merchant_state, gold_max_gp, refresh_in_days).
    """
    profile = _profile_for(shop_id, program)
    tier = party_tier(state)
    gold_max = max(100, round(TIER_MERCHANT_GOLD[tier] * profile.gold_multiplier))
    interval = TIER_REFRESH_DAYS[tier]
    today = _campaign_day(state)

    mstate = state.merchants.get(shop_id)
    if mstate is None:
        mstate = MerchantState(
            gold_gp=gold_max,
            last_refresh_day=today,
            stock=_base_stock_map(profile, refresh_day=today),
            buyback=[],
        )
        state.merchants[shop_id] = mstate
    elif today - mstate.last_refresh_day >= interval:
        mstate.gold_gp = gold_max
        mstate.last_refresh_day = today
        mstate.stock = _base_stock_map(profile, refresh_day=today)
    else:
        # Ensure newly added finite-stock items appear even on migrated Schema-15 saves
        for item_id, max_qty in _base_stock_map(profile, refresh_day=mstate.last_refresh_day).items():
            mstate.stock.setdefault(item_id, max_qty)

    days_since = max(0, today - mstate.last_refresh_day)
    refresh_in = max(1, interval - days_since)
    return mstate, gold_max, refresh_in


_CATALOG_DIR = Path(__file__).resolve().parents[2] / "assets" / "sprites" / "items" / "catalog"
_AVAILABLE_ICON_KEYS: frozenset[str] = (
    frozenset(p.stem for p in _CATALOG_DIR.glob("*.png")) if _CATALOG_DIR.is_dir() else frozenset()
)

# Fallback icons for mundane starting packs, tools, ammo, and legacy IDs that share
# an existing 2D catalog sprite (guarantees zero 404 requests and zero blank tiles).
_ICON_ALIASES: dict[str, str] = {
    "item.potion_healing": "item_potion_healing",
    "oil": "oil_flask",
    "amulet": "amulet_of_health",
    "neck": "amulet_of_health",
    "holy_symbol": "amulet_of_health",
    "ring": "ring_of_protection",
    "belt": "belt_of_hill_giant_strength",
    "boots": "boots_of_elvenkind",
    "cloak": "cloak_traveler",
    "gloves": "gloves_of_thievery",
    "hands": "gloves_of_thievery",
    "head": "helm_kettle",
    "helmet": "helm_kettle",
    "robe": "isle_wizard_robe",
    "travelers_clothes": "padded",
    "arcane_focus": "staff_orrery",
    "druidic_focus": "staff_blossom",
    "arrows": "shortbow",
    "quiver": "bow_woodland",
    "boat_hook": "spear_hunting",
    "book_history": "scroll_generic",
    "book_prayers": "scroll_generic",
    "spellbook": "scroll_generic",
    "parchment": "scroll_generic",
    "ink": "scroll_generic",
    "ink_pen": "scroll_generic",
    "calligraphers_supplies": "scroll_generic",
    "candle": "torch",
    "tinderbox": "lamp",
    "burglars_pack": "thieves_tools",
    "burglars_pack_remainder": "thieves_tools",
    "dungeoneers_pack": "trail_rations",
    "dungeoneers_pack_remainder": "rope",
    "entertainers_pack": "beret_feathered",
    "explorers_pack": "trail_rations",
    "explorers_pack_remainder": "rope",
    "priests_pack": "holy_water",
    "priests_pack_remainder": "trail_rations",
    "scholars_pack": "scroll_generic",
    "pouch": "bead_of_nourishment",
    "gaming_set": "sending_stones",
    "musical_instrument": "staff_blossom",
    "herbalism_kit": "healers_kit",
}

_CATEGORY_ICON_FALLBACK: dict[str, str] = {
    "weapon": "longsword",
    "armor": "chain_mail",
    "shield": "shield",
    "potion": "item_potion_healing",
    "consumable": "alchemists_fire",
    "scroll": "scroll_generic",
    "wand": "wand_of_magic_missiles",
    "staff": "quarterstaff",
    "rod": "rod_of_resurrection",
    "apparel": "cloak_traveler",
    "wondrous": "amulet_of_health",
    "gear": "trail_rations",
}


def _icon_url(icon_key: str, category: str = "gear") -> str:
    if icon_key in _AVAILABLE_ICON_KEYS:
        return f"/assets/sprites/items/catalog/{icon_key}.png"
    aliased = _ICON_ALIASES.get(icon_key) or _ICON_ALIASES.get(icon_key.replace(".", "_"))
    if aliased and aliased in _AVAILABLE_ICON_KEYS:
        return f"/assets/sprites/items/catalog/{aliased}.png"
    if icon_key.startswith("scroll_") and "scroll_generic" in _AVAILABLE_ICON_KEYS:
        return "/assets/sprites/items/catalog/scroll_generic.png"
    fallback = _CATEGORY_ICON_FALLBACK.get(category, "trail_rations")
    if fallback in _AVAILABLE_ICON_KEYS:
        return f"/assets/sprites/items/catalog/{fallback}.png"
    return f"/assets/sprites/items/catalog/{icon_key}.png"


def _fixture_shop(program, shop_id: str):
    if program is None:
        return None
    return next((s for s in getattr(program, "shops", ()) if s.id == shop_id), None)


def _offer_price(state: State, item_id: str, qty: int = 1, *, faction_id: str | None = None, override_gp: int | None = None) -> int:
    if override_gp is not None:
        base = override_gp
    else:
        bp = item_base_gp(item_id)
        base = (bp if bp is not None else 10) * max(1, qty)
    return services.vendor_price_gp(state, base, faction_id=faction_id)


def _sell_value(item_id: str) -> int | None:
    if item_id in PROTECTED_QUEST_ITEMS:
        return None
    # Honor legacy prices first for mundane equipment, then SRD 5.2.1 registry 50% pricing (incl. magic items!)
    legacy = devices.sale_price(item_id)
    if legacy is not None:
        return legacy
    return item_sell_gp(item_id)


def _is_stack_sellable(record: CharacterRecord, stack: ItemStack) -> tuple[bool, int | None, str | None]:
    if stack.qty <= 0:
        return False, None, "Not carried."
    if stack.attuned:
        return False, None, "Unattune this item before selling."
    if record.light_state.get("lit") == stack.id:
        return False, None, "Extinguish lit gear before selling."
    if stack.id in PROTECTED_QUEST_ITEMS:
        return False, None, "Protected class or quest gear."
    price = _sell_value(stack.id)
    if price is None or price <= 0:
        return False, None, "No merchant resale value."
    avail = devices.saleable(record, stack.id, stack.quality)
    if avail < 1:
        return False, None, "Unequip this item before selling."
    return True, price, None


def _build_offer_row(
    state: State,
    *,
    offer_id: str,
    item_id: str,
    qty: int,
    quality: str | None,
    price_gp: int,
    display_name: str,
    tier_req: int,
    cur_tier: int,
    stock_remaining: int | None,
    max_stock: int | None,
    is_buyback: bool = False,
    rotating: bool = False,
    instance_id: str | None = None,
    identified: bool = True,
    charges: int | None = None,
) -> ShopOffer:
    meta = get_item(item_id)
    locked_reason = (
        f"Unlocks at Party Tier {tier_req} (Level {TIER_MIN_LEVEL[tier_req]}+)."
        if not is_buyback and tier_req > cur_tier
        else None
    )
    if stock_remaining is not None and stock_remaining <= 0 and locked_reason is None:
        locked_reason = "Out of stock until merchant restocks."
    icon_key = meta.icon_key if meta else item_id.replace(".", "_")
    resolved_charges = charges if charges is not None else (meta.max_charges if (meta and meta.max_charges) else None)
    return ShopOffer(
        id=offer_id,
        item=item_id,
        qty=qty,
        quality=quality,  # type: ignore[arg-type]
        price_gp=price_gp,
        name=display_name,
        category=meta.category if meta else "gear",
        slot=meta.slot if meta else None,
        rarity=(meta.rarity if (meta and identified) else ("uncommon" if meta and meta.magic else "mundane")),
        weight_lb=(meta.weight_lb if meta else devices.unit_weight(item_id)) * qty,
        stock=stock_remaining,
        max_stock=max_stock,
        locked_reason=locked_reason,
        from_buyback=is_buyback,
        rotating=rotating,
        instance_id=instance_id,
        identified=identified,
        requires_attunement=bool(meta and meta.requires_attunement and identified),
        charges=resolved_charges,
        max_charges=meta.max_charges if (meta and identified) else None,
        icon_key=icon_key,
        icon_url=_icon_url(icon_key, meta.category if meta else "gear"),
        description=(meta.description if identified else "Unidentified magic item. Use Identify or study during a Short Rest.") if meta else "",
        stats_lines=item_stats_lines(item_id, identified=identified),
        shader_fx=dict(meta.shader_fx) if meta else {},
        mesh_ref=dict(meta.mesh_ref) if meta else {},
        model_status=meta.model_status if meta else "icon_only",
    )


def resolve_active_shop_id(state: State, program, *, requested_shop_id: str | None = None, active_arc: str | None = None) -> str | None:
    if requested_shop_id and (requested_shop_id in MERCHANT_PROFILES or _fixture_shop(program, requested_shop_id) is not None):
        return requested_shop_id
    if active_arc and active_arc != "none":
        reg_id = f"shop.region.{active_arc}"
        if reg_id in MERCHANT_PROFILES:
            return reg_id
    # Match fixture shop at current location first
    if program is not None:
        fshop = next((s for s in getattr(program, "shops", ()) if s.location == state.location), None)
        if fshop is not None:
            return fshop.id
    # Match hub profile by location
    for pid, prof in MERCHANT_PROFILES.items():
        if state.location in prof.location_ids:
            return pid
    return None


def hub_merchants_at_location(state: State, program, *, active_arc: str | None = None) -> list[dict[str, str]]:
    """Return selectable merchants accessible from the party's current location/arc."""
    if active_arc and active_arc != "none":
        reg_id = f"shop.region.{active_arc}"
        if reg_id in MERCHANT_PROFILES:
            p = MERCHANT_PROFILES[reg_id]
            return [{"id": p.id, "name": p.name, "subtitle": p.subtitle, "portrait_url": p.portrait}]
        return []
    out: list[dict[str, str]] = []
    seen: set[str] = set()
    # Put location-native merchant first (e.g. Temple of Thor when at loc.bm.temple)
    ordered = sorted(
        MERCHANT_PROFILES.values(),
        key=lambda p: (0 if state.location in p.location_ids else 1, p.id),
    )
    for prof in ordered:
        if state.location in prof.location_ids or (prof.hub_accessible and state.location in HUB_TOWN_LOCATIONS):
            if prof.id not in seen:
                seen.add(prof.id)
                out.append({"id": prof.id, "name": prof.name, "subtitle": prof.subtitle, "portrait_url": prof.portrait})
    if not out and program is not None:
        fshop = next((s for s in getattr(program, "shops", ()) if s.location == state.location), None)
        if fshop is not None:
            p = _profile_for(fshop.id, program)
            out.append({"id": p.id, "name": p.name, "subtitle": p.subtitle, "portrait_url": p.portrait})
    return out


def project_merchant_view(
    state: State,
    program,
    *,
    shop_id: str | None = None,
    active_arc: str | None = None,
    text_fn=None,
) -> ShopView | None:
    """Project full BG3-style ShopView (fixture offers + tiered SRD 5.2.1 catalog + buyback + finite gold)."""
    if state.mode != "explore":
        return None
    resolved_id = resolve_active_shop_id(state, program, requested_shop_id=shop_id, active_arc=active_arc)
    if resolved_id is None:
        return None
    profile = _profile_for(resolved_id, program)
    cur_tier = party_tier(state)
    # Use a read-safe copy if merchant doesn't exist yet so pure projection never mutates live state
    mstate_live = state.merchants.get(resolved_id)
    if mstate_live is None:
        probe = state.model_copy(deep=True)
        mstate, gold_max, refresh_in = ensure_merchant_state(probe, resolved_id, program)
    else:
        interval = TIER_REFRESH_DAYS[cur_tier]
        gold_max = max(100, round(TIER_MERCHANT_GOLD[cur_tier] * profile.gold_multiplier))
        today = _campaign_day(state)
        if today - mstate_live.last_refresh_day >= interval:
            probe = state.model_copy(deep=True)
            mstate, gold_max, refresh_in = ensure_merchant_state(probe, resolved_id, program)
        else:
            mstate = mstate_live
            refresh_in = max(1, interval - max(0, today - mstate.last_refresh_day))

    offers: list[ShopOffer] = []
    seen_offer_ids: set[str] = set()
    seen_fixture_items: set[str] = set()

    # 1) Preserve existing fixture offers byte-compatibly (e.g. Dax quality gear)
    fshop = _fixture_shop(program, resolved_id)
    if fshop is not None:
        for o in devices.shop_offers(program, fshop, state=state):
            oid = str(o["offer"])
            seen_offer_ids.add(oid)
            seen_fixture_items.add(str(o["item"]))
            disp = text_fn(o["name"]).text if (text_fn and o["name"]) else gear.name(o["item"])
            offers.append(
                _build_offer_row(
                    state,
                    offer_id=oid,
                    item_id=o["item"],
                    qty=o["qty"],
                    quality=o["quality"],
                    price_gp=o["price_gp"],
                    display_name=disp,
                    tier_req=1,
                    cur_tier=cur_tier,
                    stock_remaining=None,
                    max_stock=None,
                )
            )

    # 2) Tiered SRD 5.2.1 catalog offers (core staples + deterministic rotating curio window)
    for entry in resolved_stock(profile, refresh_day=mstate.last_refresh_day):
        oid = entry.item_id
        if oid in seen_offer_ids or entry.item_id in seen_fixture_items:
            continue
        meta = get_item(entry.item_id)
        if meta is None:
            continue
        seen_offer_ids.add(oid)
        stock_rem = mstate.stock.get(entry.item_id, entry.max_stock) if entry.max_stock is not None else None
        price_gp = _offer_price(state, entry.item_id, entry.qty, faction_id=profile.faction_id, override_gp=entry.override_gp)
        offers.append(
            _build_offer_row(
                state,
                offer_id=oid,
                item_id=entry.item_id,
                qty=entry.qty,
                quality=entry.quality,
                price_gp=price_gp,
                display_name=meta.name,
                tier_req=entry.tier,
                cur_tier=cur_tier,
                stock_remaining=stock_rem,
                max_stock=entry.max_stock,
                rotating=entry.rotating,
            )
        )

    # 3) Buyback queue (sold items persisted on this merchant)
    buyback: list[ShopOffer] = []
    for idx, row in enumerate(mstate.buyback):
        bb_id = row.instance_id or f"{row.id}:{idx}"
        disp = item_display_name(row.id, identified=row.identified)
        buyback.append(
            _build_offer_row(
                state,
                offer_id=f"buyback:{bb_id}",
                item_id=row.id,
                qty=row.qty,
                quality=row.quality,
                price_gp=row.sell_price_gp,
                display_name=disp,
                tier_req=1,
                cur_tier=cur_tier,
                stock_remaining=row.qty,
                max_stock=row.qty,
                is_buyback=True,
                instance_id=row.instance_id,
                identified=row.identified,
                charges=row.charges,
            )
        )

    # 4) Saleable party stacks across all 4 heroes (mundane + unwanted magic items!)
    sales: list[ShopSale] = []
    for hero_id, record in state.party.records.items():
        for stack in record.carried:
            if stack.qty <= 0:
                continue
            ok, price, _reason = _is_stack_sellable(record, stack)
            if not ok or price is None:
                continue
            avail = 1 if stack.instance_id else devices.saleable(record, stack.id, stack.quality)
            if avail < 1:
                continue
            meta = get_item(stack.id)
            icon_key = meta.icon_key if meta else stack.id.replace(".", "_")
            sales.append(
                ShopSale(
                    hero=hero_id,
                    item=stack.id,
                    name=item_display_name(stack.id, identified=stack.identified),
                    quality=stack.quality,
                    price_gp=price,
                    available=avail,
                    instance_id=stack.instance_id,
                    category=meta.category if meta else "gear",
                    rarity=meta.rarity if meta else "mundane",
                    weight_lb=meta.weight_lb if meta else devices.unit_weight(stack.id),
                    icon_key=icon_key,
                    icon_url=_icon_url(icon_key, meta.category if meta else "gear"),
                    identified=stack.identified,
                    attuned=stack.attuned,
                    acquired_round=stack.acquired_round,
                    acquired_seq=stack.acquired_seq,
                )
            )

    return ShopView(
        id=resolved_id,
        offers=offers,
        sales=sales,
        merchant_name=profile.name,
        merchant_title=profile.subtitle,
        portrait_url=profile.portrait,
        faction_id=profile.faction_id,
        gold_gp=mstate.gold_gp,
        max_gold_gp=gold_max,
        days_until_refresh=refresh_in,
        party_tier=cur_tier,
        tier_label=f"Tier {cur_tier}",
        buyback=buyback,
        supports_barter=True,
    )


# ---------------------------------------------------------------------------
# Atomic Staged Barter Cart Execution
# ---------------------------------------------------------------------------


def execute_barter(
    state: State,
    program,
    shop_id: str,
    buyer_hero: str,
    buy_lines: list[Any],
    sell_lines: list[Any],
    *,
    active_arc: str | None = None,
) -> str:
    """Atomically execute a BG3-style Staged Barter Cart (buys + sells + net gold delta)."""
    if state.mode != "explore":
        raise ValueError("barter_requires_exploration")
    if not buy_lines and not sell_lines:
        raise ValueError("empty_barter_cart")
    if buyer_hero not in state.party.records or not services.eligible(state, buyer_hero):
        raise ValueError("eligible_selected_hero_required")

    # Verify shop is accessible from here
    accessible = {m["id"] for m in hub_merchants_at_location(state, program, active_arc=active_arc)}
    if shop_id not in accessible:
        raise ValueError("shop_not_here")

    profile = _profile_for(shop_id, program)
    cur_tier = party_tier(state)
    mstate, _gold_max, _refresh_in = ensure_merchant_state(state, shop_id, program)

    # Index all live offers & buyback entries
    fshop = _fixture_shop(program, shop_id)
    fixture_map: dict[str, dict[str, Any]] = {}
    if fshop is not None:
        for o in devices.shop_offers(program, fshop, state=state):
            fixture_map[str(o["offer"])] = o
    catalog_map: dict[str, MerchantStockEntry] = {
        e.item_id: e for e in resolved_stock(profile, refresh_day=mstate.last_refresh_day)
    }
    buyback_map: dict[str, MerchantLedgerItem] = {
        f"buyback:{row.instance_id or f'{row.id}:{idx}'}": row
        for idx, row in enumerate(mstate.buyback)
    }

    # --- Phase 1: Validate all sell lines ---
    validated_sells: list[tuple[str, ItemStack, int, int]] = []  # (hero_id, stack, qty, unit_price)
    total_sell_gp = 0
    freed_weight_by_hero: dict[str, float] = {}
    sell_consumed: dict[tuple[str, str, str | None, str | None], int] = {}

    for line in sell_lines:
        h_id = line.hero
        qty = max(1, int(line.qty))
        rec = state.party.records.get(h_id)
        if rec is None or not services.eligible(state, h_id):
            raise ValueError("eligible_selected_hero_required")
        stack = None
        if line.instance_id:
            stack = next((s for s in rec.carried if s.instance_id == line.instance_id and s.qty > 0), None)
        else:
            stack = next((s for s in rec.carried if s.id == line.item and s.quality == line.quality and s.qty > 0 and not s.attuned), None)
        if stack is None:
            raise ValueError("item_not_carried")
        ok, price, reason = _is_stack_sellable(rec, stack)
        if not ok or price is None:
            raise ValueError(reason or "not_saleable")
        key = (h_id, stack.id, stack.quality, stack.instance_id)
        already = sell_consumed.get(key, 0)
        avail = 1 if stack.instance_id else devices.saleable(rec, stack.id, stack.quality)
        if already + qty > avail:
            raise ValueError("item_equipped_or_missing")
        sell_consumed[key] = already + qty
        total_sell_gp += price * qty
        meta = get_item(stack.id)
        wt = meta.weight_lb if meta else devices.unit_weight(stack.id)
        freed_weight_by_hero[h_id] = freed_weight_by_hero.get(h_id, 0.0) + wt * qty
        validated_sells.append((h_id, stack, qty, price))

    # --- Phase 2: Validate all buy lines ---
    validated_buys: list[dict[str, Any]] = []
    total_buy_gp = 0
    added_weight = 0.0
    stock_requested: dict[str, int] = {}
    buyback_used: set[str] = set()

    for line in buy_lines:
        oid = getattr(line, "offer", None) or getattr(line, "offer_id", "")
        qty = max(1, int(line.qty))
        is_bb = bool(getattr(line, "from_buyback", False) or getattr(line, "is_buyback", False)) or oid.startswith("buyback:")
        if is_bb:
            bb_key = oid if oid.startswith("buyback:") else f"buyback:{oid}"
            row = buyback_map.get(bb_key)
            if row is None or bb_key in buyback_used or qty > row.qty:
                raise ValueError("not_in_stock")
            buyback_used.add(bb_key)
            price = row.sell_price_gp * qty
            meta = get_item(row.id)
            wt = (meta.weight_lb if meta else devices.unit_weight(row.id)) * qty
            total_buy_gp += price
            added_weight += wt
            validated_buys.append({
                "kind": "buyback",
                "buyback_row": row,
                "item_id": row.id,
                "qty": qty,
                "quality": row.quality,
                "identified": row.identified,
                "charges": row.charges,
                "price_gp": price,
            })
        elif oid in fixture_map:
            fo = fixture_map[oid]
            price = fo["price_gp"] * qty
            wt = devices.unit_weight(fo["item"]) * fo["qty"] * qty
            total_buy_gp += price
            added_weight += wt
            validated_buys.append({
                "kind": "fixture",
                "item_id": fo["item"],
                "qty": fo["qty"] * qty,
                "quality": fo["quality"],
                "identified": True,
                "charges": None,
                "price_gp": price,
            })
        elif oid in catalog_map:
            entry = catalog_map[oid]
            if entry.tier > cur_tier:
                raise ValueError(f"Unlocks at Party Tier {entry.tier} (Level {TIER_MIN_LEVEL[entry.tier]}+).")
            if entry.max_stock is not None:
                rem = mstate.stock.get(entry.item_id, entry.max_stock)
                want = stock_requested.get(entry.item_id, 0) + qty
                if want > rem:
                    raise ValueError("insufficient_merchant_stock")
                stock_requested[entry.item_id] = want
            unit_price = _offer_price(state, entry.item_id, entry.qty, faction_id=profile.faction_id, override_gp=entry.override_gp)
            price = unit_price * qty
            meta = get_item(entry.item_id)
            wt = (meta.weight_lb if meta else devices.unit_weight(entry.item_id)) * entry.qty * qty
            total_buy_gp += price
            added_weight += wt
            validated_buys.append({
                "kind": "catalog",
                "item_id": entry.item_id,
                "qty": entry.qty * qty,
                "quality": entry.quality,
                "identified": True,
                "charges": None,
                "price_gp": price,
                "has_finite_stock": entry.max_stock is not None,
                "units_bought": qty,
            })
        else:
            raise ValueError("not_in_stock")

    # --- Phase 3: Validate gold purses & carrying capacity ---
    net_player_pays = total_buy_gp - total_sell_gp
    if net_player_pays > 0:
        if state.party.currency_gp < net_player_pays:
            raise ValueError("insufficient_gold")
    elif net_player_pays < 0:
        merchant_owes = -net_player_pays
        if mstate.gold_gp < merchant_owes:
            raise ValueError(f"{profile.name} only has {mstate.gold_gp} gp available (needs {merchant_owes} gp).")

    net_buyer_wt = added_weight - freed_weight_by_hero.get(buyer_hero, 0.0)
    if net_buyer_wt > 0 and not devices._fits(state, program, buyer_hero, net_buyer_wt):
        raise ValueError("no_capacity")

    # --- Phase 4: Commit atomically ---
    touched_heroes: set[str] = {buyer_hero}

    for h_id, stack, qty, unit_price in validated_sells:
        rec = state.party.records[h_id]
        touched_heroes.add(h_id)
        if stack.instance_id:
            rec.carried = [s for s in rec.carried if s.instance_id != stack.instance_id]
        else:
            devices.remove_units(rec, stack.id, qty, stack.quality)
        mstate.buyback.append(
            MerchantLedgerItem(
                id=stack.id,
                name=item_display_name(stack.id, identified=stack.identified),
                qty=qty,
                quality=stack.quality,
                instance_id=stack.instance_id or str(uuid4()),
                identified=stack.identified,
                charges=stack.charges,
                sell_price_gp=unit_price,
            )
        )

    buyer_rec = state.party.records[buyer_hero]
    for b in validated_buys:
        if b["kind"] == "buyback":
            row: MerchantLedgerItem = b["buyback_row"]
            row.qty -= b["qty"]
            mstate.buyback = [x for x in mstate.buyback if x.qty > 0]
            acquire_item(
                state,
                buyer_rec,
                b["item_id"],
                qty=b["qty"],
                quality=b["quality"],
                identified=b["identified"],
                charges=b["charges"],
            )
        else:
            if b.get("has_finite_stock"):
                mstate.stock[b["item_id"]] = max(0, mstate.stock.get(b["item_id"], 0) - b["units_bought"])
            acquire_item(state, buyer_rec, b["item_id"], qty=b["qty"], quality=b["quality"], identified=True)

    # Settle net gold between party purse and merchant purse
    if net_player_pays > 0:
        devices.pay(state, net_player_pays)
        mstate.gold_gp += net_player_pays
    elif net_player_pays < 0:
        merchant_owes = -net_player_pays
        mstate.gold_gp -= merchant_owes
        devices.receive(state, buyer_hero, merchant_owes)

    for h_id in touched_heroes:
        rec = state.party.records[h_id]
        gear.validate(rec)
        gear.apply_stats(rec, state.party.units[h_id], rec)

    bought_n = sum(b["qty"] for b in validated_buys)
    sold_n = sum(q for _, _, q, _ in validated_sells)
    if net_player_pays > 0:
        delta_txt = f"paid {net_player_pays:,} gp"
    elif net_player_pays < 0:
        delta_txt = f"received {-net_player_pays:,} gp"
    else:
        delta_txt = "even barter (0 gp)"
    return f"Traded with {profile.name}: bought {bought_n}, sold {sold_n} ({delta_txt})."


# ---------------------------------------------------------------------------
# Enriched Equipment & Carried Row Projection
# ---------------------------------------------------------------------------


def hero_equipped_visual(record: CharacterRecord) -> dict[str, Any]:
    """Build Godot 3D HeroStand / try-on visual descriptor for all equipped visible slots."""
    gear.normalize(record)
    active_set = record.equipped.weapon_sets[record.equipped.active_set]
    slots = {
        "armor": record.equipped.armor,
        "head": record.equipped.head,
        "cloak": record.equipped.cloak,
        "main_hand": active_set.main_hand,
        "off_hand": active_set.off_hand,
    }
    out: dict[str, Any] = {}
    for slot_name, iid in slots.items():
        if not iid:
            out[slot_name] = None
            continue
        meta = get_item(iid)
        out[slot_name] = {
            "item_id": iid,
            "mesh_ref": dict(meta.mesh_ref) if meta else {"kind": "none", "id": None, "hide_hair": False},
            "shader_fx": dict(meta.shader_fx) if meta else {"preset": "none"},
            "rarity": meta.rarity if meta else "mundane",
        }
    return out


def build_carried_row(record: CharacterRecord, stack: ItemStack, *, unit=None) -> dict[str, Any]:
    """Build full enriched dict matching `campaign_api_models.Carried`."""
    meta = get_item(stack.id) or (get_item("wand_of_magic_missiles") if stack.id == "wand_magic_missiles" else None)
    eq_ids = equipped_item_ids(record)
    can_att, att_reason = attunement_eligibility(record, stack, unit) if (meta and meta.requires_attunement) else (False, None)
    ok_sell, sell_gp, _ = _is_stack_sellable(record, stack)
    icon_key = meta.icon_key if meta else stack.id.replace(".", "_")
    can_use = bool(
        meta
        and stack.identified
        and (meta.consumable or meta.id in {"pearl_of_power", "pearl_of_viz_power"})
        and (not meta.requires_attunement or stack.attuned)
        and meta.category != "scroll"
    )
    display_name = item_display_name(stack.id, identified=stack.identified) if (meta or stack.id == "wand_magic_missiles") else (stack.name or item_display_name(stack.id, identified=stack.identified))
    return {
        "id": stack.id,
        "name": display_name,
        "qty": stack.qty,
        "weight": meta.weight_lb if meta else devices.unit_weight(stack.id),
        "quality": stack.quality,
        "instance_id": stack.instance_id,
        "category": meta.category if meta else "gear",
        "slot": meta.slot if meta else None,
        "rarity": (meta.rarity if (meta and stack.identified) else ("uncommon" if meta and meta.magic else "mundane")),
        "base_gp": meta.base_gp if (meta and stack.identified) else 0,
        "sell_gp": sell_gp if ok_sell else None,
        "icon_key": icon_key,
        "icon_url": _icon_url(icon_key, meta.category if meta else "gear"),
        "description": (meta.description if stack.identified else "Unidentified magic item. Use Identify or study during a Short Rest.") if meta else "",
        "stats_lines": item_stats_lines(stack.id, identified=stack.identified),
        "magic": bool(meta and meta.magic),
        "identified": stack.identified,
        "requires_attunement": bool(meta and meta.requires_attunement and stack.identified),
        "attuned": stack.attuned,
        "can_attune": can_att,
        "attune_reason": att_reason,
        "charges": stack.charges,
        "max_charges": meta.max_charges if (meta and stack.identified) else None,
        "consumable": bool(meta and meta.consumable),
        "can_use": can_use,
        "acquired_round": stack.acquired_round,
        "acquired_seq": stack.acquired_seq,
        "shader_fx": dict(meta.shader_fx) if meta else {},
        "mesh_ref": dict(meta.mesh_ref) if meta else {},
        "model_status": meta.model_status if meta else "icon_only",
        "equipped": stack.id in eq_ids,
    }
