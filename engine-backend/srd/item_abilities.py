"""SRD 5.2.1 Magic-Item & Consumable Active Abilities + Combat Dispatch Resolvers.

Rules authority: rules/SRD_CC_v5.2.1.pdf (Equipment pp. 95–99; Magic Items pp. 204–253;
Thief L13 Use Magic Device p. 64; see NOTICE).
"""
from __future__ import annotations

from dataclasses import replace
from typing import Any

from models import GameState, Unit, Vec2
from srd.abilities import (
    AbilityDef,
    FULL_HP_REASON,
    NO_CONDITION_REASON,
    NO_USES_REASON,
    spellcasting_modifier,
    unit_spell_save_dc,
)
from srd.dice import Dice
from srd.saves import resolve_save
from srd.status import remove_status, sync_status


def add_status(target: Unit, *, spell: str, source: str, conditions: list[str], side: str, rounds: int) -> None:
    target.status_sources = [e for e in target.status_sources if not (e.get("spell") == spell and e.get("source") == source)]
    target.status_sources.append({
        "spell": spell,
        "source": source,
        "conditions": list(conditions),
        "side": side,
        "rounds": int(rounds),
    })
    sync_status(target)

# ---------------------------------------------------------------------------
# Item Ability Catalog (42 additive SRD 5.2.1 item abilities)
# ---------------------------------------------------------------------------

HEALING_POTION_SPECS: dict[str, tuple[str, str, int, int, int]] = {
    # ability_id: (item_id, label, dice_count, die, flat)
    "potion_greater_healing": ("potion_greater_healing", "Potion of Greater Healing", 4, 4, 4),
    "potion_superior_healing": ("potion_superior_healing", "Potion of Superior Healing", 8, 4, 8),
    "potion_supreme_healing": ("potion_supreme_healing", "Potion of Supreme Healing", 10, 4, 20),
}

RESISTANCE_POTION_TYPES: dict[str, str] = {
    "potion_of_resistance_acid": "acid",
    "potion_of_resistance_cold": "cold",
    "potion_of_resistance_fire": "fire",
    "potion_of_resistance_lightning": "lightning",
    "potion_of_resistance_poison": "poison",
}

GIANT_STRENGTH_POTION_FLOORS: dict[str, tuple[str, int]] = {
    "potion_of_hill_giant_strength": ("Hill Giant", 21),
    "potion_of_frost_giant_strength": ("Frost Giant", 23),
    "potion_of_fire_giant_strength": ("Fire Giant", 25),
}

ITEM_HEAL_IDS: frozenset[str] = frozenset({
    "potion_greater_healing",
    "potion_superior_healing",
    "potion_supreme_healing",
    "staff_healing_cure",
    "staff_healing_mass",
    "rod_resurrection_heal",
})


def _make_item_abilities() -> dict[str, AbilityDef]:
    defs: dict[str, AbilityDef] = {}

    # 1) Healing Potion tiers (Magic Items -> Potion of Healing, p. 236, rules/SRD_CC_v5.2.1.pdf)
    for aid, (iid, label, nd, die, flat) in HEALING_POTION_SPECS.items():
        defs[aid] = AbilityDef(
            id=aid,
            label=label,
            kind="item",
            cost="bonus",
            slot_level=0,
            concentration=False,
            duration_rounds=0,
            range_feet=5,
            touch=True,
            max_targets=1,
            target_filter="ally_or_self",
            multi_confirm=False,
            icon=iid,
            delivery="heal",
            requires_los=False,
            resource=f"item_qty:{iid}",
            resource_cost=1,
            description=f"Bonus Action. Drink or administer to an adjacent ally: regain {nd}d{die} + {flat} Hit Points.",
        )

    # 2) Resistance Potions (p. 236, rules/SRD_CC_v5.2.1.pdf)
    for aid, dmg_type in RESISTANCE_POTION_TYPES.items():
        defs[aid] = AbilityDef(
            id=aid,
            label=f"Potion of {dmg_type.title()} Resistance",
            kind="item",
            cost="bonus",
            slot_level=0,
            concentration=False,
            duration_rounds=600,
            range_feet=0,
            touch=False,
            max_targets=1,
            target_filter="self",
            multi_confirm=False,
            icon=aid,
            delivery="buff",
            requires_los=False,
            resource=f"item_qty:{aid}",
            resource_cost=1,
            description=f"Bonus Action. Gain Resistance to {dmg_type.title()} damage for 1 hour.",
        )

    # 3) Potions of Giant Strength (p. 235, rules/SRD_CC_v5.2.1.pdf)
    for aid, (giant_label, floor_val) in GIANT_STRENGTH_POTION_FLOORS.items():
        defs[aid] = AbilityDef(
            id=aid,
            label=f"Potion of {giant_label} Strength",
            kind="item",
            cost="bonus",
            slot_level=0,
            concentration=False,
            duration_rounds=600,
            range_feet=0,
            touch=False,
            max_targets=1,
            target_filter="self",
            multi_confirm=False,
            icon=aid,
            delivery="buff",
            requires_los=False,
            resource=f"item_qty:{aid}",
            resource_cost=1,
            description=f"Bonus Action. Your Strength becomes {floor_val} for 1 hour (if lower).",
        )

    # 4) Other Potions, Elixirs & Mundane Consumables (pp. 95–97, 220, 235–236, rules/SRD_CC_v5.2.1.pdf)
    defs.update({
        "drink_antitoxin": AbilityDef(
            id="drink_antitoxin",
            label="Drink Antitoxin",
            kind="item",
            cost="bonus",
            slot_level=0,
            concentration=False,
            duration_rounds=600,
            range_feet=0,
            touch=False,
            max_targets=1,
            target_filter="self",
            multi_confirm=False,
            icon="antitoxin",
            delivery="buff",
            requires_los=False,
            resource="item_qty:antitoxin",
            resource_cost=1,
            description="Bonus Action. Advantage on saving throws to avoid or end the Poisoned condition for 1 hour.",
        ),
        "throw_holy_water": AbilityDef(
            id="throw_holy_water",
            label="Throw Holy Water",
            kind="item",
            cost="action",
            slot_level=0,
            concentration=False,
            duration_rounds=0,
            range_feet=20,
            touch=False,
            max_targets=1,
            target_filter="hostile",
            multi_confirm=False,
            icon="holy_water",
            delivery="projectile",
            projectile_asset="mage_bolt",
            save_ability="DEX",
            requires_los=True,
            resource="item_qty:holy_water",
            resource_cost=1,
            description="Action (20 ft). Target makes a Dexterity save or takes 2d8 Radiant damage if Fiend or Undead.",
        ),
        "elixir_of_health": AbilityDef(
            id="elixir_of_health",
            label="Elixir of Health",
            kind="item",
            cost="bonus",
            slot_level=0,
            concentration=False,
            duration_rounds=0,
            range_feet=5,
            touch=True,
            max_targets=1,
            target_filter="ally_or_self",
            multi_confirm=False,
            icon="elixir_of_health",
            delivery="heal",
            requires_los=False,
            resource="item_qty:elixir_of_health",
            resource_cost=1,
            description="Bonus Action. Ends Blinded, Deafened, Paralyzed, and Poisoned on yourself or an adjacent ally.",
        ),
        "potion_of_heroism": AbilityDef(
            id="potion_of_heroism",
            label="Potion of Heroism",
            kind="item",
            cost="bonus",
            slot_level=0,
            concentration=False,
            duration_rounds=600,
            range_feet=0,
            touch=False,
            max_targets=1,
            target_filter="self",
            multi_confirm=False,
            icon="potion_of_heroism",
            delivery="buff",
            requires_los=False,
            resource="item_qty:potion_of_heroism",
            resource_cost=1,
            description="Bonus Action. Gain 10 Temporary HP and Bless (no Concentration) for 1 hour.",
        ),
        "potion_of_invisibility": AbilityDef(
            id="potion_of_invisibility",
            label="Potion of Invisibility",
            kind="item",
            cost="bonus",
            slot_level=0,
            concentration=False,
            duration_rounds=600,
            range_feet=0,
            touch=False,
            max_targets=1,
            target_filter="self",
            multi_confirm=False,
            icon="potion_of_invisibility",
            delivery="buff",
            requires_los=False,
            resource="item_qty:potion_of_invisibility",
            resource_cost=1,
            description="Bonus Action. Become Invisible for 1 hour (ends early if you attack, deal damage, or cast a spell).",
        ),
        "potion_of_invulnerability": AbilityDef(
            id="potion_of_invulnerability",
            label="Potion of Invulnerability",
            kind="item",
            cost="bonus",
            slot_level=0,
            concentration=False,
            duration_rounds=10,
            range_feet=0,
            touch=False,
            max_targets=1,
            target_filter="self",
            multi_confirm=False,
            icon="potion_of_invulnerability",
            delivery="buff",
            requires_los=False,
            resource="item_qty:potion_of_invulnerability",
            resource_cost=1,
            description="Bonus Action. Gain Resistance to all damage for 1 minute.",
        ),
        "potion_of_speed": AbilityDef(
            id="potion_of_speed",
            label="Potion of Speed",
            kind="item",
            cost="bonus",
            slot_level=0,
            concentration=False,
            duration_rounds=10,
            range_feet=0,
            touch=False,
            max_targets=1,
            target_filter="self",
            multi_confirm=False,
            icon="potion_of_speed",
            delivery="buff",
            requires_los=False,
            resource="item_qty:potion_of_speed",
            resource_cost=1,
            description="Bonus Action. Gain Haste (+2 AC, doubled Speed, Advantage on DEX saves, extra action; no Concentration) for 1 minute.",
        ),
        "potion_of_flying": AbilityDef(
            id="potion_of_flying",
            label="Potion of Flying",
            kind="item",
            cost="bonus",
            slot_level=0,
            concentration=False,
            duration_rounds=600,
            range_feet=0,
            touch=False,
            max_targets=1,
            target_filter="self",
            multi_confirm=False,
            icon="potion_of_flying",
            delivery="buff",
            requires_los=False,
            resource="item_qty:potion_of_flying",
            resource_cost=1,
            description="Bonus Action. Gain a Fly Speed equal to your Speed and hover for 1 hour.",
        ),
        "potion_of_vitality": AbilityDef(
            id="potion_of_vitality",
            label="Potion of Vitality",
            kind="item",
            cost="bonus",
            slot_level=0,
            concentration=False,
            duration_rounds=0,
            range_feet=0,
            touch=False,
            max_targets=1,
            target_filter="self",
            multi_confirm=False,
            icon="potion_of_vitality",
            delivery="heal",
            requires_los=False,
            resource="item_qty:potion_of_vitality",
            resource_cost=1,
            description="Bonus Action. Removes Exhaustion and Poisoned; Hit Dice roll maximum for 24 hours.",
        ),
        "potion_of_water_breathing": AbilityDef(
            id="potion_of_water_breathing",
            label="Potion of Water Breathing",
            kind="item",
            cost="bonus",
            slot_level=0,
            concentration=False,
            duration_rounds=14400,
            range_feet=0,
            touch=False,
            max_targets=1,
            target_filter="self",
            multi_confirm=False,
            icon="potion_of_water_breathing",
            delivery="buff",
            requires_los=False,
            resource="item_qty:potion_of_water_breathing",
            resource_cost=1,
            description="Bonus Action. Breathe underwater for 24 hours.",
        ),

        # 5) Equipped Magic-Item Toggles & Activations (pp. 214–253, rules/SRD_CC_v5.2.1.pdf)
        "flame_tongue_toggle": AbilityDef(
            id="flame_tongue_toggle",
            label="Flame Tongue: Ignite / Extinguish",
            kind="item",
            cost="bonus",
            slot_level=0,
            concentration=False,
            duration_rounds=0,
            range_feet=0,
            touch=False,
            max_targets=1,
            target_filter="self",
            multi_confirm=False,
            icon="flame_tongue_longsword",
            delivery="buff",
            requires_los=False,
            description="Bonus Action. Speak command word to ignite (+2d6 Fire on hit, 40 ft Bright Light) or extinguish your Flame Tongue.",
        ),
        "boots_of_speed_click": AbilityDef(
            id="boots_of_speed_click",
            label="Boots of Speed: Click Heels",
            kind="item",
            cost="bonus",
            slot_level=0,
            concentration=False,
            duration_rounds=100,
            range_feet=0,
            touch=False,
            max_targets=1,
            target_filter="self",
            multi_confirm=False,
            icon="boots_of_speed",
            delivery="buff",
            requires_los=False,
            description="Bonus Action. Click heels to double your Speed and impose Disadvantage on Opportunity Attacks against you (toggle).",
        ),
        "winged_boots_fly": AbilityDef(
            id="winged_boots_fly",
            label="Winged Boots: Fly",
            kind="item",
            cost="action",
            slot_level=0,
            concentration=False,
            duration_rounds=600,
            range_feet=0,
            touch=False,
            max_targets=1,
            target_filter="self",
            multi_confirm=False,
            icon="winged_boots",
            delivery="buff",
            requires_los=False,
            resource="item_charges:winged_boots",
            resource_cost=1,
            description="Action (1 charge). Gain a 30-foot Fly Speed for 1 hour.",
        ),
        "cloak_invisibility_activate": AbilityDef(
            id="cloak_invisibility_activate",
            label="Cloak of Invisibility",
            kind="item",
            cost="action",
            slot_level=0,
            concentration=False,
            duration_rounds=600,
            range_feet=0,
            touch=False,
            max_targets=1,
            target_filter="self",
            multi_confirm=False,
            icon="cloak_of_invisibility",
            delivery="buff",
            requires_los=False,
            resource="item_charges:cloak_of_invisibility",
            resource_cost=1,
            description="Action (1 charge). Pull the hood up to become Invisible for 1 hour.",
        ),
        "pearl_of_power_recover": AbilityDef(
            id="pearl_of_power_recover",
            label="Pearl of Power",
            kind="item",
            cost="action",
            slot_level=0,
            concentration=False,
            duration_rounds=0,
            range_feet=0,
            touch=False,
            max_targets=1,
            target_filter="self",
            multi_confirm=False,
            icon="pearl_of_power",
            delivery="buff",
            requires_los=False,
            resource="item_charges:pearl_of_power",
            resource_cost=1,
            description="Action (1/dawn). Regain one expended spell slot of level 3 or lower.",
        ),
        "javelin_of_lightning_bolt": AbilityDef(
            id="javelin_of_lightning_bolt",
            label="Javelin of Lightning: Bolt",
            kind="item",
            cost="action",
            slot_level=0,
            concentration=False,
            duration_rounds=0,
            range_feet=120,
            touch=False,
            max_targets=1,
            target_filter="hostile",
            multi_confirm=False,
            icon="javelin_of_lightning",
            delivery="projectile",
            projectile_asset="mage_bolt",
            save_ability="DEX",
            requires_los=True,
            resource="item_charges:javelin_of_lightning",
            resource_cost=1,
            description="Action (1/dawn, 120 ft). Hurl as a 5-ft line of lightning: DC 13 DEX save or 4d6 Lightning damage (half on save), plus ranged javelin attack on target.",
        ),
        "circlet_scorching_ray": AbilityDef(
            id="circlet_scorching_ray",
            label="Circlet of Blasting: Scorching Ray",
            kind="item",
            cost="action",
            slot_level=0,
            concentration=False,
            duration_rounds=0,
            range_feet=120,
            touch=False,
            max_targets=1,
            target_filter="hostile",
            multi_confirm=False,
            icon="circlet_of_blasting",
            delivery="projectile",
            projectile_asset="fire_bolt",
            requires_los=True,
            resource="item_charges:circlet_of_blasting",
            resource_cost=1,
            description="Action (1/dawn, 120 ft). Fire 3 scorching rays (+5 to hit, 2d6 Fire each).",
        ),
        "hat_disguise_self": AbilityDef(
            id="hat_disguise_self",
            label="Hat of Disguise",
            kind="item",
            cost="action",
            slot_level=0,
            concentration=False,
            duration_rounds=600,
            range_feet=0,
            touch=False,
            max_targets=1,
            target_filter="self",
            multi_confirm=False,
            icon="hat_of_disguise",
            delivery="buff",
            requires_los=False,
            description="Action. Cast Disguise Self at will while wearing the hat.",
        ),
        "helm_comprehend_languages": AbilityDef(
            id="helm_comprehend_languages",
            label="Helm: Comprehend Languages",
            kind="item",
            cost="action",
            slot_level=0,
            concentration=False,
            duration_rounds=600,
            range_feet=0,
            touch=False,
            max_targets=1,
            target_filter="self",
            multi_confirm=False,
            icon="helm_of_comprehending_languages",
            delivery="buff",
            requires_los=False,
            description="Action. Cast Comprehend Languages at will (1 hour).",
        ),
        "helm_detect_thoughts": AbilityDef(
            id="helm_detect_thoughts",
            label="Helm: Detect Thoughts",
            kind="item",
            cost="action",
            slot_level=0,
            concentration=True,
            duration_rounds=10,
            range_feet=30,
            touch=False,
            max_targets=1,
            target_filter="self",
            multi_confirm=False,
            icon="helm_of_telepathy",
            delivery="buff",
            requires_los=False,
            resource="item_charges:helm_of_telepathy",
            resource_cost=1,
            description="Action (1 charge). Cast Detect Thoughts (save DC 13) from the Helm of Telepathy.",
        ),
        "helm_suggestion": AbilityDef(
            id="helm_suggestion",
            label="Helm: Suggestion",
            kind="item",
            cost="action",
            slot_level=0,
            concentration=True,
            duration_rounds=4800,
            range_feet=30,
            touch=False,
            max_targets=1,
            target_filter="hostile",
            multi_confirm=False,
            icon="helm_of_telepathy",
            delivery="sound",
            save_ability="WIS",
            requires_los=True,
            resource="item_charges:helm_of_telepathy",
            resource_cost=1,
            description="Action (1 charge, 30 ft). Target makes a DC 13 Wisdom save or is Charmed and redirected.",
        ),

        # 6) Wands, Staves & Rods (pp. 242, 245–251, rules/SRD_CC_v5.2.1.pdf)
        "wand_web": AbilityDef(
            id="wand_web",
            label="Wand of Web",
            kind="item",
            cost="action",
            slot_level=0,
            concentration=True,
            duration_rounds=600,
            range_feet=60,
            touch=False,
            max_targets=1,
            target_filter="hostile",
            multi_confirm=False,
            icon="wand_of_web",
            delivery="projectile",
            projectile_asset="mage_bolt",
            save_ability="DEX",
            requires_los=True,
            resource="item_charges:wand_of_web",
            resource_cost=1,
            description="Action (1 charge, 60 ft). Cast Web (DC 13 DEX save or Restrained in a 20-ft area).",
        ),
        "wand_fireballs": AbilityDef(
            id="wand_fireballs",
            label="Wand of Fireballs",
            kind="item",
            cost="action",
            slot_level=0,
            concentration=False,
            duration_rounds=0,
            range_feet=150,
            touch=False,
            max_targets=1,
            target_filter="hostile",
            multi_confirm=False,
            icon="wand_of_fireballs",
            delivery="projectile",
            projectile_asset="fireball",
            save_ability="DEX",
            requires_los=True,
            resource="item_charges:wand_of_fireballs",
            resource_cost=1,
            description="Action (1 charge, 150 ft). Cast Fireball centered on target (20-ft radius, DC 15 DEX save, 8d6 Fire, half on save).",
        ),
        "wand_lightning_bolts": AbilityDef(
            id="wand_lightning_bolts",
            label="Wand of Lightning Bolts",
            kind="item",
            cost="action",
            slot_level=0,
            concentration=False,
            duration_rounds=0,
            range_feet=100,
            touch=False,
            max_targets=1,
            target_filter="hostile",
            multi_confirm=False,
            icon="wand_of_lightning_bolts",
            delivery="projectile",
            projectile_asset="mage_bolt",
            save_ability="DEX",
            requires_los=True,
            resource="item_charges:wand_of_lightning_bolts",
            resource_cost=1,
            description="Action (1 charge, 100 ft). Cast Lightning Bolt (5-ft line, DC 15 DEX save, 8d6 Lightning, half on save).",
        ),
        "staff_healing_cure": AbilityDef(
            id="staff_healing_cure",
            label="Staff of Healing: Cure Wounds",
            kind="item",
            cost="action",
            slot_level=0,
            concentration=False,
            duration_rounds=0,
            range_feet=5,
            touch=True,
            max_targets=1,
            target_filter="ally_or_self",
            multi_confirm=False,
            icon="staff_of_healing",
            delivery="heal",
            requires_los=False,
            resource="item_charges:staff_of_healing",
            resource_cost=1,
            description="Action (1 charge). Cast Cure Wounds (2d8 + spellcasting mod HP).",
        ),
        "staff_healing_restoration": AbilityDef(
            id="staff_healing_restoration",
            label="Staff of Healing: Lesser Restoration",
            kind="item",
            cost="action",
            slot_level=0,
            concentration=False,
            duration_rounds=0,
            range_feet=5,
            touch=True,
            max_targets=1,
            target_filter="ally_or_self",
            multi_confirm=False,
            icon="staff_of_healing",
            delivery="heal",
            requires_los=False,
            resource="item_charges:staff_of_healing",
            resource_cost=2,
            description="Action (2 charges). Cast Lesser Restoration (ends Blinded, Deafened, Paralyzed, or Poisoned).",
        ),
        "staff_healing_mass": AbilityDef(
            id="staff_healing_mass",
            label="Staff of Healing: Mass Cure Wounds",
            kind="item",
            cost="action",
            slot_level=0,
            concentration=False,
            duration_rounds=0,
            range_feet=60,
            touch=False,
            max_targets=1,
            target_filter="self",
            multi_confirm=False,
            icon="staff_of_healing",
            delivery="heal",
            requires_los=False,
            resource="item_charges:staff_of_healing",
            resource_cost=5,
            description="Action (5 charges). Cast Mass Cure Wounds (up to 6 allies within 30 ft regain 5d8 + spellcasting mod HP).",
        ),
        "staff_power_magic_missile": AbilityDef(
            id="staff_power_magic_missile",
            label="Staff of Power: Magic Missile",
            kind="item",
            cost="action",
            slot_level=0,
            concentration=False,
            duration_rounds=0,
            range_feet=120,
            touch=False,
            max_targets=1,
            target_filter="hostile",
            multi_confirm=False,
            icon="staff_of_power",
            delivery="projectile",
            projectile_asset="mage_bolt",
            requires_los=True,
            resource="item_charges:staff_of_power",
            resource_cost=1,
            description="Action (1 charge, 120 ft). Cast Magic Missile (3 darts dealing 1d4+1 Force each).",
        ),
        "staff_power_fireball": AbilityDef(
            id="staff_power_fireball",
            label="Staff of Power: Fireball (5th)",
            kind="item",
            cost="action",
            slot_level=0,
            concentration=False,
            duration_rounds=0,
            range_feet=150,
            touch=False,
            max_targets=1,
            target_filter="hostile",
            multi_confirm=False,
            icon="staff_of_power",
            delivery="projectile",
            projectile_asset="fireball",
            save_ability="DEX",
            requires_los=True,
            resource="item_charges:staff_of_power",
            resource_cost=5,
            description="Action (5 charges, 150 ft). Cast 5th-level Fireball centered on target (20-ft radius, 10d6 Fire, half on save).",
        ),
        "staff_power_cone_of_cold": AbilityDef(
            id="staff_power_cone_of_cold",
            label="Staff of Power: Cone of Cold",
            kind="item",
            cost="action",
            slot_level=0,
            concentration=False,
            duration_rounds=0,
            range_feet=60,
            touch=False,
            max_targets=1,
            target_filter="hostile",
            multi_confirm=False,
            icon="staff_of_power",
            delivery="projectile",
            projectile_asset="mage_bolt",
            save_ability="CON",
            requires_los=True,
            resource="item_charges:staff_of_power",
            resource_cost=5,
            description="Action (5 charges, 60 ft). Cast Cone of Cold (8d8 Cold damage in a 60-ft cone toward target, half on CON save).",
        ),
        "rod_resurrection_heal": AbilityDef(
            id="rod_resurrection_heal",
            label="Rod of Resurrection: Heal",
            kind="item",
            cost="action",
            slot_level=0,
            concentration=False,
            duration_rounds=0,
            range_feet=60,
            touch=False,
            max_targets=1,
            target_filter="ally_or_self",
            multi_confirm=False,
            icon="rod_of_resurrection",
            delivery="heal",
            requires_los=True,
            resource="item_charges:rod_of_resurrection",
            resource_cost=1,
            description="Action (1 charge, 60 ft). Cast Heal: target regains 70 HP and ends Blinded, Deafened, and Poisoned.",
        ),
    })
    return defs


ITEM_ABILITIES: dict[str, AbilityDef] = _make_item_abilities()


def item_ability_detail(unit: Unit, ability: AbilityDef) -> str | None:
    if ability.id == "flame_tongue_toggle":
        lit = unit.feature_uses.get("flame_tongue_lit", 0) > 0
        return "Bonus Action · Ablaze (+2d6 Fire)" if lit else "Bonus Action · Unlit"
    if ability.id == "boots_of_speed_click":
        on = "boots_of_speed" in unit.conditions
        return "Bonus Action · Active (2× Speed)" if on else "Bonus Action · Inactive"
    if ability.resource and ability.resource.startswith("item_qty:"):
        left = unit.feature_uses.get(ability.resource, 0)
        econ = "Bonus Action" if ability.cost == "bonus" else "Action"
        noun = "vial" if left == 1 else "vials"
        return f"{econ} · {left} {noun} left"
    if ability.resource and ability.resource.startswith("item_charges:"):
        left = unit.feature_uses.get(ability.resource, 0)
        econ = "Bonus Action" if ability.cost == "bonus" else "Action"
        return f"{econ} · Cost {ability.resource_cost} · {left} chg left"
    return None


def item_ability_enablement_reason(caster: Unit, ability: AbilityDef, units: list[Unit]) -> str | None:
    """No-op hybrid refusals before spend (per ability-creation skill contract)."""
    if ability.id == "pearl_of_power_recover":
        has_spent = any(
            getattr(caster, f"spell_slots_{r}_max", 0) > getattr(caster, f"spell_slots_{r}", 0)
            for r in (1, 2, 3)
        )
        if not has_spent:
            return "No expended spell slot of level 3 or lower."
    if ability.id == "staff_healing_mass":
        injured = [
            u for u in units
            if u.controller == caster.controller and not u.dead and u.hp < u.hp_max
            and max(abs(u.position.x - caster.position.x), abs(u.position.y - caster.position.y)) <= 6
        ]
        if not injured:
            return FULL_HP_REASON
    if ability.id in {"elixir_of_health", "staff_healing_restoration"}:
        curable = {"blinded", "deafened", "paralyzed", "poisoned"}
        allies = [
            u for u in units
            if u.controller == caster.controller and not u.dead
            and max(abs(u.position.x - caster.position.x), abs(u.position.y - caster.position.y)) <= 1
            and bool(curable & set(u.conditions))
        ]
        if not allies:
            return NO_CONDITION_REASON
    if ability.id == "potion_of_vitality":
        if "poisoned" not in caster.conditions and getattr(caster, "exhaustion", 0) <= 0:
            # Vitality also grants max Hit Die for 24h, so allow even when healthy; never block!
            return None
    return None


def _line_occupants(origin: tuple[int, int], aim: tuple[int, int], units: list[Unit], length_sq: int) -> list[Unit]:
    """Creatures along the 5-ft wide line from origin through aim up to length_sq squares."""
    ox, oy = origin
    dx, dy = aim[0] - ox, aim[1] - oy
    dist = max(1.0, (dx * dx + dy * dy) ** 0.5)
    ux, uy = dx / dist, dy / dist
    hits: list[Unit] = []
    for u in units:
        if u.dead or u.hp <= 0 or u.controller not in ("player", "ai"):
            continue
        rx, ry = u.position.x - ox, u.position.y - oy
        proj = rx * ux + ry * uy
        if proj <= 0.25 or proj > length_sq + 0.5:
            continue
        perp = abs(rx * uy - ry * ux)
        if perp <= 0.75:
            hits.append(u)
    return hits


def _cone_occupants(origin: tuple[int, int], aim: tuple[int, int], units: list[Unit], length_sq: int) -> list[Unit]:
    """Creatures inside a 60-ft cone (width == distance from origin) from origin toward aim."""
    ox, oy = origin
    dx, dy = aim[0] - ox, aim[1] - oy
    dist = max(1.0, (dx * dx + dy * dy) ** 0.5)
    ux, uy = dx / dist, dy / dist
    hits: list[Unit] = []
    for u in units:
        if u.dead or u.hp <= 0 or u.controller not in ("player", "ai"):
            continue
        rx, ry = u.position.x - ox, u.position.y - oy
        proj = rx * ux + ry * uy
        if proj <= 0.25 or proj > length_sq + 0.5:
            continue
        perp = abs(rx * uy - ry * ux)
        if perp <= proj * 0.55:
            hits.append(u)
    return hits


def _sphere_occupants(center: tuple[int, int], units: list[Unit], radius_sq: int) -> list[Unit]:
    cx, cy = center
    hits: list[Unit] = []
    for u in units:
        if u.dead or u.hp <= 0 or u.controller not in ("player", "ai"):
            continue
        if max(abs(u.position.x - cx), abs(u.position.y - cy)) <= radius_sq:
            hits.append(u)
    return hits


def resolve_item_ability(session: Any, caster: Unit, ability: AbilityDef, targets: list[Unit]) -> GameState | None:
    """Resolve any SRD 5.2.1 item ability registered in ITEM_ABILITIES."""
    aid = ability.id
    if aid not in ITEM_ABILITIES:
        return None
    dice = Dice(session.rng)

    # 1) Healing Potion Tiers & Staff of Healing Cure Wounds (session._resolve_heal calls _spend_cast itself)
    if aid in HEALING_POTION_SPECS:
        _iid, _lbl, nd, die, flat = HEALING_POTION_SPECS[aid]
        return session._resolve_heal(caster, ability, targets[0], dice_count=nd, die=die, add_mod=False, extra=flat)
    if aid == "staff_healing_cure":
        return session._resolve_heal(caster, ability, targets[0], dice_count=2, die=8, add_mod=True, extra=0)

    # All other item abilities spend action/bonus/charge/qty cleanly via session._spend_cast
    session._spend_cast(caster, ability)

    # 2) Resistance Potions
    if aid in RESISTANCE_POTION_TYPES:
        dmg_type = RESISTANCE_POTION_TYPES[aid]
        if dmg_type not in caster.damage_resistances:
            caster.damage_resistances.append(dmg_type)
        session._disarm()
        session._push_log("buff", actor=caster.name, text=f"{caster.name} drinks {ability.label} ({dmg_type.title()} Resistance for 1 hour).")
        return session.to_state()

    # 3) Giant Strength Potions
    if aid in GIANT_STRENGTH_POTION_FLOORS:
        _lbl, floor_val = GIANT_STRENGTH_POTION_FLOORS[aid]
        if floor_val > caster.strength:
            caster.strength = floor_val
        session._disarm()
        session._push_log("buff", actor=caster.name, text=f"{caster.name} drinks {ability.label} (Strength becomes {caster.strength} for 1 hour).")
        return session.to_state()

    # 4) Consumables & Potions
    if aid == "drink_antitoxin":
        add_status(caster, spell="antitoxin", source=caster.id, conditions=["protection_from_poison"], side=caster.controller, rounds=600)
        session._disarm()
        session._push_log("buff", actor=caster.name, text=f"{caster.name} drinks Antitoxin (Advantage on saves vs Poisoned for 1 hour).")
        return session.to_state()

    if aid == "throw_holy_water":
        tgt = targets[0]
        dc = 8 + caster.proficiency_bonus + (caster.dexterity - 10) // 2
        res = resolve_save(dice, score=tgt.dexterity, dc=dc, ability="DEX", target=tgt, source=caster, units=list(session.units.values()))
        ctype = str(getattr(tgt, "creature_type", "") or "").lower()
        if not res.success and ctype in {"fiend", "undead"}:
            dmg = dice.roll(2, 8)
            taken = session._hurt(tgt, dmg, dice, damage_type="radiant", source=caster)
            session._push_log("spell", actor=caster.name, text=f"{caster.name} throws Holy Water at {tgt.name} (DC {dc} DEX fail): {taken} Radiant damage.")
        elif not res.success:
            session._push_log("spell", actor=caster.name, text=f"{caster.name} splashes Holy Water on {tgt.name} (no effect on non-Fiend/Undead).")
        else:
            session._push_log("spell", actor=caster.name, text=f"{tgt.name} dodges {caster.name}'s Holy Water (DC {dc} DEX save succeeded).")
        session._disarm()
        return session.to_state()

    if aid in {"elixir_of_health", "staff_healing_restoration"}:
        tgt = targets[0]
        curable = {"blinded", "deafened", "paralyzed", "poisoned"}
        cleared = [c for c in curable if c in tgt.conditions]
        tgt.conditions = [c for c in tgt.conditions if c not in curable]
        tgt.status_sources = [e for e in tgt.status_sources if not (curable & set(e.get("conditions", ())))]
        session._disarm()
        what = ", ".join(c.title() for c in cleared) or "conditions"
        session._push_log("buff", actor=caster.name, text=f"{caster.name} uses {ability.label} on {tgt.name}, ending {what}.")
        return session.to_state()

    if aid == "potion_of_heroism":
        caster.temp_hp = max(caster.temp_hp, 10)
        add_status(caster, spell="potion_of_heroism", source=caster.id, conditions=["blessed"], side=caster.controller, rounds=600)
        session._disarm()
        session._push_log("buff", actor=caster.name, text=f"{caster.name} drinks Potion of Heroism (+10 Temp HP and Bless for 1 hour).")
        return session.to_state()

    if aid == "potion_of_invisibility":
        add_status(caster, spell="invisibility", source=caster.id, conditions=["invisible"], side=caster.controller, rounds=600)
        session._disarm()
        session._push_log("buff", actor=caster.name, text=f"{caster.name} drinks Potion of Invisibility and vanishes from sight.")
        return session.to_state()

    if aid == "potion_of_invulnerability":
        for dtype in ("acid", "bludgeoning", "cold", "fire", "force", "lightning", "necrotic", "piercing", "poison", "psychic", "radiant", "slashing", "thunder"):
            if dtype not in caster.damage_resistances:
                caster.damage_resistances.append(dtype)
        add_status(caster, spell="potion_of_invulnerability", source=caster.id, conditions=["invulnerable_potion"], side=caster.controller, rounds=10)
        session._disarm()
        session._push_log("buff", actor=caster.name, text=f"{caster.name} drinks Potion of Invulnerability (Resistance to all damage for 1 minute).")
        return session.to_state()

    if aid == "potion_of_speed":
        add_status(caster, spell="potion_of_speed", source=caster.id, conditions=["hasted"], side=caster.controller, rounds=10)
        caster.movement_max *= 2
        caster.movement_remaining += caster.movement_max / 2
        caster.extra_action = True
        session._disarm()
        session._push_log("buff", actor=caster.name, text=f"{caster.name} drinks Potion of Speed (Hasted for 1 minute, no Concentration).")
        return session.to_state()

    if aid == "potion_of_flying":
        add_status(caster, spell="potion_of_flying", source=caster.id, conditions=["flying"], side=caster.controller, rounds=600)
        caster.fly_speed_feet = max(caster.fly_speed_feet, caster.speed_feet)
        session._disarm()
        session._push_log("buff", actor=caster.name, text=f"{caster.name} drinks Potion of Flying (Fly Speed {caster.fly_speed_feet} ft for 1 hour).")
        return session.to_state()

    if aid == "potion_of_vitality":
        caster.conditions = [c for c in caster.conditions if c != "poisoned"]
        if hasattr(caster, "exhaustion"):
            caster.exhaustion = 0
        caster.feature_uses["vitality_max_hd"] = 1
        session._disarm()
        session._push_log("buff", actor=caster.name, text=f"{caster.name} drinks Potion of Vitality (Exhaustion & Poisoned cleared; max Hit Dice for 24h).")
        return session.to_state()

    if aid == "potion_of_water_breathing":
        if "water_breathing" not in caster.conditions:
            caster.conditions.append("water_breathing")
        session._disarm()
        session._push_log("buff", actor=caster.name, text=f"{caster.name} drinks Potion of Water Breathing (24 hours).")
        return session.to_state()

    # 5) Equipment Activations & Toggles
    if aid == "flame_tongue_toggle":
        was_lit = caster.feature_uses.get("flame_tongue_lit", 0) > 0
        caster.feature_uses["flame_tongue_lit"] = 0 if was_lit else 1
        session._disarm()
        msg = (
            f"{caster.name} extinguishes their Flame Tongue."
            if was_lit
            else f"{caster.name} speaks the command word — flames erupt along their Flame Tongue (+2d6 Fire damage, 40 ft Bright Light)!"
        )
        session._push_log("buff", actor=caster.name, text=msg)
        return session.to_state()

    if aid == "boots_of_speed_click":
        was_on = "boots_of_speed" in caster.conditions
        if was_on:
            remove_status(caster, spell="boots_of_speed")
            caster.movement_max = max(1, caster.movement_max / 2)
            caster.movement_remaining = min(caster.movement_remaining, caster.movement_max)
            session._push_log("buff", actor=caster.name, text=f"{caster.name} clicks their Boots of Speed off.")
        else:
            add_status(caster, spell="boots_of_speed", source=caster.id, conditions=["boots_of_speed"], side=caster.controller, rounds=100)
            caster.movement_max *= 2
            caster.movement_remaining += caster.movement_max / 2
            session._push_log("buff", actor=caster.name, text=f"{caster.name} clicks their Boots of Speed (Speed doubled; Opportunity Attacks have Disadvantage).")
        session._disarm()
        return session.to_state()

    if aid == "winged_boots_fly":
        add_status(caster, spell="winged_boots", source=caster.id, conditions=["flying"], side=caster.controller, rounds=600)
        caster.fly_speed_feet = max(caster.fly_speed_feet, 30)
        session._disarm()
        session._push_log("buff", actor=caster.name, text=f"{caster.name} activates Winged Boots (Fly Speed 30 ft for 1 hour).")
        return session.to_state()

    if aid == "cloak_invisibility_activate":
        add_status(caster, spell="cloak_of_invisibility", source=caster.id, conditions=["invisible"], side=caster.controller, rounds=600)
        session._disarm()
        session._push_log("buff", actor=caster.name, text=f"{caster.name} pulls up the Cloak of Invisibility hood and vanishes.")
        return session.to_state()

    if aid == "pearl_of_power_recover":
        for rank in (3, 2, 1):
            mx = getattr(caster, f"spell_slots_{rank}_max", 0)
            cur = getattr(caster, f"spell_slots_{rank}", 0)
            if mx > 0 and cur < mx:
                setattr(caster, f"spell_slots_{rank}", cur + 1)
                session._disarm()
                session._push_log("buff", actor=caster.name, text=f"{caster.name} activates Pearl of Power and regains a Level {rank} spell slot.")
                return session.to_state()
        session._disarm()
        return session.to_state()

    if aid == "javelin_of_lightning_bolt":
        tgt = targets[0]
        origin = (caster.position.x, caster.position.y)
        aim = (tgt.position.x, tgt.position.y)
        line_units = [u for u in _line_occupants(origin, aim, list(session.units.values()), 24) if u.id != caster.id]
        if tgt not in line_units and tgt.hp > 0:
            line_units.append(tgt)
        for u in line_units:
            if u.id == tgt.id:
                continue
            res = resolve_save(dice, score=u.dexterity, dc=13, ability="DEX", target=u, source=caster, units=list(session.units.values()))
            raw = dice.roll(4, 6)
            dmg = raw // 2 if res.success else raw
            taken = session._hurt(u, dmg, dice, damage_type="lightning", source=caster)
            session._push_log("spell", actor=caster.name, text=f"Javelin of Lightning arcs through {u.name} (DC 13 DEX {'pass' if res.success else 'fail'}): {taken} Lightning damage.")
        # Target takes ranged javelin attack + 4d6 Lightning on hit
        from combat import resolve_unit_attack
        atk_res = resolve_unit_attack(caster, tgt, dice, session.units.values(), attack_kind="ranged_weapon", damage_dice=1, damage_die=6)
        if atk_res.outcome == "hit":
            bolt = dice.roll(8 if atk_res.critical else 4, 6)
            taken = session._hurt(tgt, atk_res.damage + bolt, dice, damage_type="lightning", source=caster, critical=atk_res.critical,
                                  components=[(atk_res.damage, "piercing"), (bolt, "lightning")])
            session._push_log("spell", actor=caster.name, text=f"{caster.name}'s Javelin of Lightning strikes {tgt.name} for {taken} damage ({atk_res.damage} piercing + {bolt} lightning)!")
        else:
            session._push_log("spell", actor=caster.name, text=f"{caster.name}'s Javelin of Lightning misses {tgt.name}.")
        session._disarm()
        return session.to_state()

    if aid == "circlet_scorching_ray":
        tgt = targets[0]
        from combat import resolve_unit_attack
        total_taken = 0
        hits = 0
        for _ray in range(3):
            if tgt.hp <= 0 or tgt.dead:
                break
            res = resolve_unit_attack(caster, tgt, dice, session.units.values(), attack_kind="ranged_spell", attack_bonus=5, damage_dice=2, damage_die=6, damage_modifier=0)
            if res.outcome == "hit":
                hits += 1
                total_taken += session._hurt(tgt, res.damage, dice, damage_type="fire", source=caster, critical=res.critical)
        session._push_log("spell", actor=caster.name, text=f"{caster.name}'s Circlet of Blasting fires 3 Scorching Rays at {tgt.name}: {hits}/3 hit for {total_taken} Fire damage.")
        session._disarm()
        return session.to_state()

    if aid in {"hat_disguise_self", "helm_comprehend_languages", "helm_detect_thoughts"}:
        cond = {"hat_disguise_self": "disguised", "helm_comprehend_languages": "comprehend_languages", "helm_detect_thoughts": "detect_thoughts"}[aid]
        add_status(caster, spell=aid, source=caster.id, conditions=[cond], side=caster.controller, rounds=ability.duration_rounds or 10)
        session._disarm()
        session._push_log("buff", actor=caster.name, text=f"{caster.name} activates {ability.label}.")
        return session.to_state()

    if aid == "helm_suggestion":
        tgt = targets[0]
        res = resolve_save(dice, score=tgt.wisdom, dc=13, ability="WIS", target=tgt, condition="charmed", source=caster, units=list(session.units.values()))
        if not res.success:
            add_status(tgt, spell="suggestion", source=caster.id, conditions=["charmed"], side=caster.controller, rounds=10)
            session._push_log("spell", actor=caster.name, text=f"{caster.name}'s Helm of Telepathy Suggestion charms {tgt.name} (DC 13 WIS fail).")
        else:
            session._push_log("spell", actor=caster.name, text=f"{tgt.name} resists {caster.name}'s Suggestion (DC 13 WIS pass).")
        session._disarm()
        return session.to_state()

    # 6) Wands, Staves & Rods
    if aid == "wand_web":
        tgt = targets[0]
        occ = _sphere_occupants((tgt.position.x, tgt.position.y), list(session.units.values()), 2)
        for u in occ:
            res = resolve_save(dice, score=u.dexterity, dc=13, ability="DEX", target=u, condition="restrained", source=caster, units=list(session.units.values()))
            if not res.success:
                add_status(u, spell="web", source=caster.id, conditions=["restrained"], side=caster.controller, rounds=10)
                session._push_log("spell", actor=caster.name, text=f"{u.name} is Restrained by {caster.name}'s Wand of Web (DC 13 DEX fail).")
            else:
                session._push_log("spell", actor=caster.name, text=f"{u.name} avoids {caster.name}'s Wand of Web (DC 13 DEX pass).")
        session._disarm()
        return session.to_state()

    if aid in {"wand_fireballs", "staff_power_fireball"}:
        tgt = targets[0]
        dc = 15 if aid == "wand_fireballs" else unit_spell_save_dc(caster, "fireball")
        nd = 8 if aid == "wand_fireballs" else 10
        raw = dice.roll(nd, 6)
        occ = _sphere_occupants((tgt.position.x, tgt.position.y), list(session.units.values()), 4)
        for u in occ:
            res = resolve_save(dice, score=u.dexterity, dc=dc, ability="DEX", target=u, source=caster, units=list(session.units.values()))
            dmg = raw // 2 if res.success else raw
            taken = session._hurt(u, dmg, dice, damage_type="fire", source=caster)
            session._push_log("spell", actor=caster.name, text=f"{ability.label} scorches {u.name} (DC {dc} DEX {'pass' if res.success else 'fail'}): {taken} Fire damage.")
        session._disarm()
        return session.to_state()

    if aid == "wand_lightning_bolts":
        tgt = targets[0]
        raw = dice.roll(8, 6)
        occ = _line_occupants((caster.position.x, caster.position.y), (tgt.position.x, tgt.position.y), list(session.units.values()), 20)
        if tgt not in occ and tgt.hp > 0:
            occ.append(tgt)
        for u in occ:
            if u.id == caster.id:
                continue
            res = resolve_save(dice, score=u.dexterity, dc=15, ability="DEX", target=u, source=caster, units=list(session.units.values()))
            dmg = raw // 2 if res.success else raw
            taken = session._hurt(u, dmg, dice, damage_type="lightning", source=caster)
            session._push_log("spell", actor=caster.name, text=f"Wand of Lightning Bolts hits {u.name} (DC 15 DEX {'pass' if res.success else 'fail'}): {taken} Lightning damage.")
        session._disarm()
        return session.to_state()

    if aid == "staff_power_cone_of_cold":
        tgt = targets[0]
        dc = unit_spell_save_dc(caster, "cone_of_cold")
        raw = dice.roll(8, 8)
        occ = _cone_occupants((caster.position.x, caster.position.y), (tgt.position.x, tgt.position.y), list(session.units.values()), 12)
        if tgt not in occ and tgt.hp > 0:
            occ.append(tgt)
        for u in occ:
            if u.id == caster.id:
                continue
            res = resolve_save(dice, score=u.constitution, dc=dc, ability="CON", target=u, source=caster, units=list(session.units.values()))
            dmg = raw // 2 if res.success else raw
            taken = session._hurt(u, dmg, dice, damage_type="cold", source=caster)
            session._push_log("spell", actor=caster.name, text=f"Staff of Power Cone of Cold chills {u.name} (DC {dc} CON {'pass' if res.success else 'fail'}): {taken} Cold damage.")
        session._disarm()
        return session.to_state()

    if aid == "staff_power_magic_missile":
        tgt = targets[0]
        total = sum(dice.roll(1, 4) + 1 for _ in range(3))
        taken = session._hurt(tgt, total, dice, damage_type="force", source=caster)
        session._push_log("spell", actor=caster.name, text=f"{caster.name}'s Staff of Power fires 3 Magic Missiles at {tgt.name} for {taken} Force damage.")
        session._disarm()
        return session.to_state()

    if aid == "staff_healing_cure":
        return session._resolve_heal(caster, ability, targets[0], dice_count=2, die=8, add_mod=True, extra=0)

    if aid == "staff_healing_mass":
        mod = spellcasting_modifier(caster, "cure_wounds")
        raw = dice.roll(5, 8) + mod
        allies = [
            u for u in session.units.values()
            if u.controller == caster.controller and not u.dead and u.hp < u.hp_max
            and max(abs(u.position.x - caster.position.x), abs(u.position.y - caster.position.y)) <= 6
        ][:6]
        for ally in allies:
            before = ally.hp
            ally.hp = min(ally.hp_max, max(0, ally.hp) + max(1, raw))
            session._push_log("heal", actor=caster.name, text=f"{caster.name}'s Staff of Healing restores {ally.hp - before} HP to {ally.name} ({ally.hp}/{ally.hp_max}).")
        session._disarm()
        return session.to_state()

    if aid == "rod_resurrection_heal":
        tgt = targets[0]
        before = tgt.hp
        tgt.hp = min(tgt.hp_max, max(0, tgt.hp) + 70)
        curable = {"blinded", "deafened", "poisoned"}
        tgt.conditions = [c for c in tgt.conditions if c not in curable]
        session._disarm()
        session._push_log("heal", actor=caster.name, text=f"{caster.name}'s Rod of Resurrection casts Heal on {tgt.name}, restoring {tgt.hp - before} HP ({tgt.hp}/{tgt.hp_max}).")
        return session.to_state()

    return None
