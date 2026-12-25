"""Blackmarsh Viz Economy, Slotless Casting, Crafting & 2410 Pillar Resonance.

Source authority (Blackmarsh by Robert S. Conley, 2011, CC BY 4.0):
- ``Blackmarsh_Ver_11.rtf.txt`` L43–46:
  * Viz is magic in physical form (spring water, newly bloomed flower,
    iridescent rock, moonlit seashells, sealed imperial crates).
  * Casting with Viz: consumes ``N`` Viz to cast a level-``N`` spell without
    losing/expending a spell slot (1 Viz for L1, 2 for L2, 3 for L3, etc.).
  * Crafting valuation: 1 Viz is worth **100 GP** toward magic item creation.
- ``Blackmarsh_Ver_11.rtf.txt`` L133 (Rumor 7):
  * *"Lord Mazardan of Olden Hold is offering 1,000 GP for any viz brought to
    him (partially False, he will offer 200 GP)."*
- ``Blackmarsh_Ver_11.rtf.txt`` L250–259 (Castle Blackmarsh Establishments):
  * ``6) The Viz Club``: exclusive explorers' hall; quarterly high-value magic
    item auctions; 1,000 GP entrance fee for non-members.
  * ``8) Emporium of the Strange and Arcane`` (Thil the Cowled): magic items up
    to 1,000 GP (80%) and up to 5,000 GP (20%).
- ``Blackmarsh_Ver_11.rtf.txt`` L386 & ``SOURCE_REVIEW.md`` L78:
  * ``2410`` Six 20-ft carved black pillars on a shallow bank with Viz
    compartments — progressive resonance tiers below are explicitly labeled
    Blackmarsh/X1 adaptations.

Rules attribution: ``rules/SRD_CC_v5.2.pdf`` (see repo-root ``NOTICE``).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

VIZ_CRAFT_VALUE_GP = 100       # RTF L46: 1 Viz = 100 gp toward magic item creation
MAZARDAN_OFFER_GP = 200        # RTF L133: actual price offered by Lord Mazardan
MAZARDAN_RUMORED_GP = 1000     # RTF L133: exaggerated rumored price (partially false)
VIZ_CLUB_ENTRY_FEE_GP = 1000   # RTF L259: non-member auction entrance fee
MAX_PILLAR_VIZ = 6             # RTF L386: six carved black pillars at hex 2410

VizForm = Literal[
    "spring_water",
    "bloomed_flower",
    "iridescent_rock",
    "moonlit_seashell",
    "imperial_crate",
    "barnacle_crystal",
    "crystalline_shard",
    "azure_pearl",
]

Nat = Annotated[int, Field(strict=True, ge=0)]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


@dataclass(frozen=True, slots=True)
class VizCraftItemSpec:
    """A maritime/arcane item craftable or commissioned via Viz (100 gp/Viz) + gold."""

    item_id: str
    name: str
    gp_value: int
    category: Literal["potion", "scroll", "weapon", "wondrous"]
    requires_viz_club: bool
    summary: str
    combat_condition: str | None = None
    spell_id: str | None = None
    consumable: bool = True


# Curated Smoking Bay L8–12 crafting & Viz Club commission catalog (SRD 5.2 compatible).
VIZ_CRAFT_CATALOG: dict[str, VizCraftItemSpec] = {
    "potion_water_breathing": VizCraftItemSpec(
        item_id="potion_water_breathing",
        name="Draught of Water Breathing (Party Vial)",
        gp_value=200,
        category="potion",
        requires_viz_club=False,
        summary="Grants the party 24-hour underwater respiration (SRD 5.2 Water Breathing p. 173).",
        combat_condition="water_breathing",
        consumable=True,
    ),
    "scroll_water_breathing": VizCraftItemSpec(
        item_id="scroll_water_breathing",
        name="Spell Scroll: Water Breathing (L3)",
        gp_value=300,
        category="scroll",
        requires_viz_club=False,
        summary="Single-use L3 Water Breathing scroll (Druid/Ranger/Sorcerer/Wizard).",
        spell_id="water_breathing",
        consumable=True,
    ),
    "scroll_freedom_of_movement": VizCraftItemSpec(
        item_id="scroll_freedom_of_movement",
        name="Spell Scroll: Freedom of Movement (L4)",
        gp_value=500,
        category="scroll",
        requires_viz_club=False,
        summary="Negates underwater movement/weapon impediments and Whelm/Constrict grapples.",
        spell_id="freedom_of_movement",
        consumable=True,
    ),
    "trident_of_the_reef_plus1": VizCraftItemSpec(
        item_id="trident_of_the_reef_plus1",
        name="Reef-Forged +1 Trident (Piercing)",
        gp_value=600,
        category="weapon",
        requires_viz_club=False,
        summary="Piercing +1 maritime weapon unimpeded underwater (SRD 5.2 p. 16).",
        combat_condition="magic_weapon",
        consumable=False,
    ),
    "scroll_cone_of_cold": VizCraftItemSpec(
        item_id="scroll_cone_of_cold",
        name="Spell Scroll: Cone of Cold (L5)",
        gp_value=800,
        category="scroll",
        requires_viz_club=False,
        summary="L5 Cold blast (triggers Water Elemental Freeze -20 ft Speed, SRD 5.2 p. 334).",
        spell_id="cone_of_cold",
        consumable=True,
    ),
    "scroll_greater_restoration": VizCraftItemSpec(
        item_id="scroll_greater_restoration",
        name="Spell Scroll: Greater Restoration (L5)",
        gp_value=800,
        category="scroll",
        requires_viz_club=False,
        summary="Clears Exhaustion, curses, or petrification (SRD 5.2 p. 138).",
        spell_id="greater_restoration",
        consumable=True,
    ),
    "cloak_of_the_tides": VizCraftItemSpec(
        item_id="cloak_of_the_tides",
        name="Cloak of the Tides (Swim 40 ft & Water Breathing)",
        gp_value=1200,
        category="wondrous",
        requires_viz_club=True,
        summary="Viz Club / Azure-grade diving cloak granting 40 ft Swim Speed and underwater breathing.",
        combat_condition="cloak_of_the_tides",
        consumable=False,
    ),
    "pearl_of_viz_power": VizCraftItemSpec(
        item_id="pearl_of_viz_power",
        name="Viz-Bound Pearl of Power (Recover L3 Slot)",
        gp_value=1500,
        category="wondrous",
        requires_viz_club=True,
        summary="Viz Club auction relic: restores one spent spell slot up to Level 3 once per Long Rest.",
        consumable=False,
    ),
}


@dataclass(frozen=True, slots=True)
class PillarResonanceTier:
    """Explicitly labeled adaptation for 2410 Six Submerged Viz Pillars (RTF L386)."""

    tier: int
    required_viz: int
    title: str
    effect_summary: str
    calms_bay_currents: bool = False
    grants_water_breathing_blessing: bool = False
    weakens_maelstrom_0909: bool = False
    maps_crystalline_fault_2714: bool = False
    disrupts_skeleton_lattice_2714: bool = False


PILLAR_RESONANCE_TIERS: tuple[PillarResonanceTier, ...] = (
    PillarResonanceTier(
        tier=1,
        required_viz=2,
        title="Tidal Harmony (2/6 Pillars)",
        effect_summary=(
            "Calms Smoking Bay surface swells and infuses the party with a 24-hour "
            "Water Breathing & 40-ft Swim Speed tidal blessing."
        ),
        calms_bay_currents=True,
        grants_water_breathing_blessing=True,
    ),
    PillarResonanceTier(
        tier=2,
        required_viz=4,
        title="Vortex Counter-Harmonic (4/6 Pillars)",
        effect_summary=(
            "Disrupts the 0909 Maelstrom outer surge (removing rough-water pull) and "
            "reveals the seabed faultline feeding the 2714 Crystalline Skeleton."
        ),
        calms_bay_currents=True,
        grants_water_breathing_blessing=True,
        weakens_maelstrom_0909=True,
        maps_crystalline_fault_2714=True,
    ),
    PillarResonanceTier(
        tier=3,
        required_viz=6,
        title="Imperial Abyssal Resonance (6/6 Pillars)",
        effect_summary=(
            "Full Bright Empire six-pillar harmonic: permanently fractures the 2714 "
            "Crystalline Skeleton's rebuilding lattice (halting completion & lowering its CR) "
            "and strips the 0909 Maelstrom's lair surge."
        ),
        calms_bay_currents=True,
        grants_water_breathing_blessing=True,
        weakens_maelstrom_0909=True,
        maps_crystalline_fault_2714=True,
        disrupts_skeleton_lattice_2714=True,
    ),
)


class VizLedger(_Strict):
    """Durable, Schema-13-sidecar-compatible ledger of collected & spent Viz."""

    total_viz: Nat = 0
    by_form: dict[str, Nat] = Field(default_factory=dict)
    claimed_sources: list[str] = Field(default_factory=list)
    spent_spell_casts: Nat = 0
    spent_spell_viz: Nat = 0
    spent_craft_viz: Nat = 0
    sold_viz: Nat = 0
    gold_earned_from_viz: Nat = 0
    pillars_infused: Annotated[int, Field(strict=True, ge=0, le=MAX_PILLAR_VIZ)] = 0
    viz_club_member: bool = False
    viz_club_invited: bool = False
    crafted_items: list[str] = Field(default_factory=list)
    consumable_stock: dict[str, Nat] = Field(default_factory=dict)
    permanent_items: list[str] = Field(default_factory=list)
    pillar_blessing_until_round: Nat = 0


def viz_cost_for_spell_level(spell_level: int) -> int:
    """RTF L46: 1 Viz for L1 spell, 2 for L2, 3 for L3, ..., N for LN."""
    if not isinstance(spell_level, int) or spell_level < 1 or spell_level > 9:
        raise ValueError(f"invalid_viz_spell_level:{spell_level}")
    return spell_level


def grant_viz(
    ledger: VizLedger,
    *,
    source_id: str,
    amount: int,
    form: VizForm,
) -> tuple[VizLedger, int]:
    """Atomically credit physical Viz from an explicit source_id (idempotent once-only)."""
    if amount <= 0:
        raise ValueError("viz_grant_amount_must_be_positive")
    if source_id in ledger.claimed_sources:
        return ledger, 0
    by_form = dict(ledger.by_form)
    by_form[form] = int(by_form.get(form, 0)) + amount
    updated = ledger.model_copy(
        update={
            "total_viz": ledger.total_viz + amount,
            "by_form": by_form,
            "claimed_sources": [*ledger.claimed_sources, source_id],
        }
    )
    return updated, amount


def _deduct_viz(ledger: VizLedger, amount: int) -> dict[str, int]:
    """Deterministically deduct `amount` Viz across stored forms (raises if insufficient)."""
    if amount <= 0:
        raise ValueError("viz_spend_amount_must_be_positive")
    if ledger.total_viz < amount:
        raise ValueError(f"insufficient_viz:have={ledger.total_viz},need={amount}")
    by_form = dict(ledger.by_form)
    remaining = amount
    for key in sorted(by_form.keys()):
        if remaining <= 0:
            break
        have = int(by_form[key])
        take = min(have, remaining)
        if take > 0:
            by_form[key] = have - take
            remaining -= take
        if by_form[key] == 0:
            del by_form[key]
    return by_form


def spend_viz_for_spell(
    ledger: VizLedger,
    *,
    spell_level: int,
    spell_id: str,
) -> tuple[VizLedger, int]:
    """Consume N Viz to cast a level-N spell without expending a spell slot (RTF L46)."""
    cost = viz_cost_for_spell_level(spell_level)
    if not spell_id:
        raise ValueError("spell_id_required")
    by_form = _deduct_viz(ledger, cost)
    updated = ledger.model_copy(
        update={
            "total_viz": ledger.total_viz - cost,
            "by_form": by_form,
            "spent_spell_casts": ledger.spent_spell_casts + 1,
            "spent_spell_viz": ledger.spent_spell_viz + cost,
        }
    )
    return updated, cost


def sell_viz_to_mazardan(ledger: VizLedger, *, amount: int) -> tuple[VizLedger, int, str]:
    """Sell Viz to Lord Mazardan's factor at actual 200 gp/Viz (Rumor 7 partial truth)."""
    if amount <= 0:
        raise ValueError("viz_sale_amount_must_be_positive")
    by_form = _deduct_viz(ledger, amount)
    gp_earned = amount * MAZARDAN_OFFER_GP
    updated = ledger.model_copy(
        update={
            "total_viz": ledger.total_viz - amount,
            "by_form": by_form,
            "sold_viz": ledger.sold_viz + amount,
            "gold_earned_from_viz": ledger.gold_earned_from_viz + gp_earned,
        }
    )
    note = (
        f"Sold {amount} Viz to Lord Mazardan's Oldan Hold factor for {gp_earned:,} gp "
        f"({MAZARDAN_OFFER_GP} gp/Viz — confirming Rumor 7's 1,000 gp figure is exaggerated)."
    )
    return updated, gp_earned, note


def unlock_viz_club_access(
    ledger: VizLedger,
    *,
    party_gp: int,
    by_invitation: bool = False,
) -> tuple[VizLedger, int, str]:
    """Unlock Castle Blackmarsh Viz Club auction/commission access (RTF L250/259)."""
    if ledger.viz_club_member:
        return ledger, 0, "Already admitted to The Viz Club."
    if by_invitation:
        if not ledger.viz_club_invited:
            raise ValueError("viz_club_invitation_not_earned")
        updated = ledger.model_copy(update={"viz_club_member": True})
        return updated, 0, "Admitted to The Viz Club by explorer invitation (1,000 gp fee waived)."
    if party_gp < VIZ_CLUB_ENTRY_FEE_GP:
        raise ValueError(
            f"insufficient_gp_for_viz_club:have={party_gp},need={VIZ_CLUB_ENTRY_FEE_GP}"
        )
    updated = ledger.model_copy(update={"viz_club_member": True})
    return (
        updated,
        VIZ_CLUB_ENTRY_FEE_GP,
        f"Paid {VIZ_CLUB_ENTRY_FEE_GP:,} gp non-member entrance fee to The Viz Club.",
    )


def craft_or_commission_with_viz(
    ledger: VizLedger,
    *,
    item_id: str,
    viz_to_spend: int,
    party_gp: int,
) -> tuple[VizLedger, int, int, VizCraftItemSpec]:
    """Craft or commission a catalog item using Viz (100 gp/Viz) plus gold top-up.

    Returns ``(updated_ledger, viz_spent, gp_spent, item_spec)``.
    """
    spec = VIZ_CRAFT_CATALOG.get(item_id)
    if spec is None:
        raise ValueError(f"unknown_viz_craft_item:{item_id}")
    if spec.requires_viz_club and not ledger.viz_club_member:
        raise ValueError(f"viz_club_membership_required:{item_id}")
    if not spec.consumable and item_id in ledger.permanent_items:
        raise ValueError(f"permanent_item_already_owned:{item_id}")
    if viz_to_spend < 0:
        raise ValueError("negative_viz_spend")

    max_useful_viz = (spec.gp_value + VIZ_CRAFT_VALUE_GP - 1) // VIZ_CRAFT_VALUE_GP
    actual_viz = min(viz_to_spend, max_useful_viz)
    viz_credit_gp = actual_viz * VIZ_CRAFT_VALUE_GP
    gp_needed = max(0, spec.gp_value - viz_credit_gp)
    if actual_viz > ledger.total_viz:
        raise ValueError(f"insufficient_viz:have={ledger.total_viz},need={actual_viz}")
    if party_gp < gp_needed:
        raise ValueError(f"insufficient_gp:have={party_gp},need={gp_needed}")

    by_form = _deduct_viz(ledger, actual_viz) if actual_viz > 0 else dict(ledger.by_form)
    consumables = dict(ledger.consumable_stock)
    permanents = list(ledger.permanent_items)
    if spec.consumable:
        consumables[item_id] = int(consumables.get(item_id, 0)) + 1
    else:
        permanents.append(item_id)

    updated = ledger.model_copy(
        update={
            "total_viz": ledger.total_viz - actual_viz,
            "by_form": by_form,
            "spent_craft_viz": ledger.spent_craft_viz + actual_viz,
            "crafted_items": [*ledger.crafted_items, item_id],
            "consumable_stock": consumables,
            "permanent_items": permanents,
        }
    )
    return updated, actual_viz, gp_needed, spec


def active_pillar_tier(pillars_infused: int) -> PillarResonanceTier | None:
    """Return the highest active 2410 Six Submerged Pillars resonance tier."""
    best: PillarResonanceTier | None = None
    for tier in PILLAR_RESONANCE_TIERS:
        if pillars_infused >= tier.required_viz:
            best = tier
    return best


def infuse_submerged_pillar(
    ledger: VizLedger,
    *,
    count: int = 1,
    current_round: int = 0,
    blessing_duration_rounds: int = 14_400,
) -> tuple[VizLedger, PillarResonanceTier | None]:
    """Insert ``count`` Viz into the 2410 Six Submerged Viz Pillars (max 6 total)."""
    if count <= 0:
        raise ValueError("pillar_infuse_count_must_be_positive")
    slots_left = MAX_PILLAR_VIZ - ledger.pillars_infused
    if slots_left <= 0:
        raise ValueError("all_six_pillars_already_infused")
    actual = min(count, slots_left)
    by_form = _deduct_viz(ledger, actual)
    new_total = ledger.pillars_infused + actual
    tier = active_pillar_tier(new_total)
    blessing_until = ledger.pillar_blessing_until_round
    if tier is not None and tier.grants_water_breathing_blessing:
        blessing_until = max(blessing_until, current_round + blessing_duration_rounds)
    updated = ledger.model_copy(
        update={
            "total_viz": ledger.total_viz - actual,
            "by_form": by_form,
            "pillars_infused": new_total,
            "pillar_blessing_until_round": blessing_until,
        }
    )
    return updated, tier
