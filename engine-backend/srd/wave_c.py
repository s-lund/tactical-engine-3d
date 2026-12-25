"""C2 Wave C cantrips and Level 1 combat spells.

Canonical rules: Spell Descriptions, rules/SRD_CC_v5.2.pdf; attribution in NOTICE.
Wave C covers: resistance, shillelagh, true_strike, bane, divine_favor,
expeditious_retreat, grease, hideous_laughter, ice_knife, longstrider,
and sanctuary, plus the expeditious_dash follow-up Bonus Action.
"""

from __future__ import annotations

from models import Unit, Vec2

WAVE_C_SPELLS: frozenset[str] = frozenset({
    "resistance",
    "shillelagh",
    "true_strike",
    "bane",
    "divine_favor",
    "expeditious_retreat",
    "grease",
    "hideous_laughter",
    "ice_knife",
    "longstrider",
    "sanctuary",
})

WAVE_C_FOLLOWUPS: frozenset[str] = frozenset({
    "expeditious_dash",
})

WAVE_C_AREAS: frozenset[str] = frozenset({
    "grease",
})

# Spell Descriptions → Resistance p158, rules/SRD_CC_v5.2.pdf.
RESISTANCE_DAMAGE_TYPES: tuple[str, ...] = (
    "acid",
    "bludgeoning",
    "cold",
    "fire",
    "lightning",
    "necrotic",
    "piercing",
    "poison",
    "radiant",
    "slashing",
    "thunder",
)

# Non-area damaging spells blocked by Sanctuary WIS save (Spell Descriptions →
# Sanctuary p159, rules/SRD_CC_v5.2.pdf: "targets the warded creature with an
# attack roll or a damaging spell ... doesn't protect ... from areas of effect").
SANCTUARY_DAMAGING_SPELLS: frozenset[str] = frozenset({
    "fire_bolt",
    "ray_of_frost",
    "chill_touch",
    "poison_spray",
    "shocking_grasp",
    "sacred_flame",
    "sorcerous_burst",
    "starry_wisp",
    "vicious_mockery",
    "true_strike",
    "hurl_flame",
    "guiding_bolt",
    "magic_missile",
    "chromatic_orb",
    "ray_of_sickness",
    "inflict_wounds",
    "ice_knife",
    "scorching_ray",
    "acid_arrow",
    "mind_spike",
    "flame_blade_attack",
    "spiritual_weapon",
    "searing_smite",
    "divine_smite",
    "shining_smite",
    "ensnaring_strike",
    "divine_spark_necrotic",
    "heat_metal",
    "heat_metal_burn",
})


def shillelagh_die(level: int) -> tuple[int, int]:
    """Shillelagh p162 Cantrip Upgrade: d8 -> d10 (L5) -> d12 (L11) -> 2d6 (L17)."""
    if level >= 17:
        return (2, 6)
    if level >= 11:
        return (1, 12)
    if level >= 5:
        return (1, 10)
    return (1, 8)


def true_strike_extra_dice(level: int) -> int:
    """True Strike p170 Cantrip Upgrade: +1d6 (L5), +2d6 (L11), +3d6 (L17) Radiant."""
    if level >= 17:
        return 3
    if level >= 11:
        return 2
    if level >= 5:
        return 1
    return 0


def is_shillelagh_weapon(unit: Unit) -> bool:
    """True when unit currently holds a Club or Quarterstaff (not dropped/shifted)."""
    if unit.dropped_weapon or unit.wild_shape_backup:
        return False
    name = (unit.attack_name or "").strip().lower()
    if name in {"club", "quarterstaff"}:
        return True
    wid = (unit.equipped_weapon_id or "").strip().lower()
    if wid in {"club", "quarterstaff"} or wid.startswith(("club:", "quarterstaff:")):
        return True
    return False


def shillelagh_active(unit: Unit) -> dict | None:
    """Return active Shillelagh source if still holding the imbued Club/Quarterstaff."""
    from srd.status import active_sources

    if not is_shillelagh_weapon(unit):
        return None
    for effect in active_sources(unit):
        if effect.get("spell") != "shillelagh":
            continue
        expected_id = effect.get("weapon_id") or ""
        expected_name = (effect.get("weapon") or "").strip().lower()
        if unit.equipment_managed and expected_id:
            if unit.equipped_weapon_id != expected_id:
                continue
        elif expected_name and (unit.attack_name or "").strip().lower() != expected_name:
            continue
        return effect
    return None


def choose_preferred_damage_type(defender: Unit, preferred: str, normal: str) -> str:
    """Auto-pick Radiant (True Strike) or Force (Shillelagh), falling back to normal
    if the target is immune or resistant to the preferred type (unless equally
    immune/resistant to normal). User adaptation choice for C2 Wave C.
    """
    pref = preferred.lower()
    norm = (normal or "bludgeoning").lower()
    imm = set(defender.damage_immunities)
    res = set(defender.damage_resistances)
    pref_blocked = pref in imm or "all" in imm
    norm_blocked = norm in imm or "all" in imm
    if pref_blocked and not norm_blocked:
        return norm
    pref_resisted = pref in res or "all" in res or "warding_bond" in defender.conditions
    norm_resisted = norm in res or "all" in res or "warding_bond" in defender.conditions
    if pref_resisted and not norm_resisted:
        return norm
    return pref


def grease_square_cells(
    origin: tuple[int, int], *, width: int, height: int, blockers: set[tuple[int, int]], void_tiles: set[tuple[int, int]]
) -> list[Vec2]:
    """Grease p137: 10-ft square (2x2 tiles) on the ground, clipped to map."""
    ox, oy = origin
    cells: list[Vec2] = []
    for dx in (0, 1):
        for dy in (0, 1):
            x, y = ox + dx, oy + dy
            if 0 <= x < width and 0 <= y < height:
                if (x, y) not in blockers and (x, y) not in void_tiles:
                    cells.append(Vec2(x=x, y=y))
    return cells


def sanctuary_warded(unit: Unit) -> dict | None:
    """Return active Sanctuary status source on unit, if any."""
    from srd.status import active_sources

    for effect in active_sources(unit):
        if effect.get("spell") == "sanctuary":
            return effect
    return None


def resistance_source(unit: Unit) -> dict | None:
    """Return active Resistance status source on unit, if any."""
    from srd.status import active_sources

    for effect in active_sources(unit):
        if effect.get("spell") == "resistance":
            return effect
    return None


def has_hideous_laughter(unit: Unit) -> bool:
    """Hideous Laughter p140: target cannot end the Prone condition on itself."""
    from srd.status import active_sources

    return any(e.get("spell") == "hideous_laughter" for e in active_sources(unit))


def longstrider_speed_bonus(unit: Unit) -> int:
    """Longstrider p146: +10 ft Speed (+2 squares)."""
    return 2 if "longstrider" in unit.conditions else 0


def install(catalog: dict, cls) -> None:
    """Register the 11 Wave C spells and dynamic Expeditious Dash follow-up.

    Canonical rules: Spell Descriptions, rules/SRD_CC_v5.2.pdf; see NOTICE.
    """
    catalog["resistance"] = cls(
        id="resistance",
        label="Resistance",
        kind="cantrip",
        cost="action",
        slot_level=0,
        concentration=True,
        duration_rounds=10,
        range_feet=5,
        touch=True,
        max_targets=1,
        target_filter="ally_or_self",
        multi_confirm=False,
        icon="resistance",
        delivery="buff",
        description=(
            "Action. Touch one willing creature and choose a damage type. "
            "Once per turn when it takes damage of that type, reduce the total damage by 1d4. "
            "Concentration, up to 1 minute."
        ),
        requires_los=False,
    )
    catalog["shillelagh"] = cls(
        id="shillelagh",
        label="Shillelagh",
        kind="cantrip",
        cost="bonus",
        slot_level=0,
        concentration=False,
        duration_rounds=10,
        range_feet=0,
        touch=False,
        max_targets=1,
        target_filter="self",
        multi_confirm=False,
        icon="shillelagh",
        delivery="buff",
        description=(
            "Bonus Action. Imbue a held Club or Quarterstaff for 1 minute (no Concentration): "
            "use your spellcasting ability for melee attacks and damage, damage die becomes d8 "
            "(d10 at L5), and damage can be Force or normal."
        ),
        requires_los=False,
    )
    catalog["true_strike"] = cls(
        id="true_strike",
        label="True Strike",
        kind="cantrip",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=5,
        touch=False,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon="true_strike",
        delivery="melee",
        description=(
            "Action (no Verbal component). Make one attack with your equipped weapon using your "
            "spellcasting ability for attack and damage rolls, dealing Radiant or normal damage "
            "(+1d6 Radiant at level 5)."
        ),
        requires_los=True,
    )
    catalog["bane"] = cls(
        id="bane",
        label="Bane",
        kind="spell",
        cost="action",
        slot_level=1,
        concentration=True,
        duration_rounds=10,
        range_feet=30,
        touch=False,
        max_targets=3,
        target_filter="hostile",
        multi_confirm=True,
        icon="bane",
        delivery="buff",
        description=(
            "Action. 30 ft. Up to three visible creatures make a Charisma save or subtract 1d4 "
            "from attack rolls and saving throws. Concentration, up to 1 minute. "
            "+1 creature per slot level above 1."
        ),
        save_ability="CHA",
        requires_los=True,
        requires_seen=True,
    )
    catalog["divine_favor"] = cls(
        id="divine_favor",
        label="Divine Favor",
        kind="spell",
        cost="bonus",
        slot_level=1,
        concentration=False,
        duration_rounds=10,
        range_feet=0,
        touch=False,
        max_targets=1,
        target_filter="self",
        multi_confirm=False,
        icon="divine_favor",
        delivery="buff",
        description=(
            "Bonus Action. For 1 minute (no Concentration), your weapon attacks deal an extra "
            "1d4 Radiant damage on a hit."
        ),
        requires_los=False,
    )
    catalog["expeditious_retreat"] = cls(
        id="expeditious_retreat",
        label="Expeditious Retreat",
        kind="spell",
        cost="bonus",
        slot_level=1,
        concentration=True,
        duration_rounds=100,
        range_feet=0,
        touch=False,
        max_targets=1,
        target_filter="self",
        multi_confirm=False,
        icon="expeditious_retreat",
        delivery="buff",
        description=(
            "Bonus Action. Immediately take the Dash action, and while concentrating (up to "
            "10 minutes) you may take Dash as a Bonus Action on later turns."
        ),
        requires_los=False,
    )
    catalog["expeditious_dash"] = cls(
        id="expeditious_dash",
        label="Expeditious Dash",
        kind="class_feature",
        cost="bonus",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=0,
        touch=False,
        max_targets=1,
        target_filter="self",
        multi_confirm=False,
        icon="expeditious_retreat",
        delivery="buff",
        description=(
            "Bonus Action (Expeditious Retreat). Take the Dash action to add your current Speed "
            "in movement this turn."
        ),
        requires_los=False,
    )
    catalog["grease"] = cls(
        id="grease",
        label="Grease",
        kind="spell",
        cost="action",
        slot_level=1,
        concentration=False,
        duration_rounds=10,
        range_feet=60,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="grease",
        delivery="buff",
        description=(
            "Action. 60 ft. Nonflammable 10-ft square of Difficult Terrain for 1 minute "
            "(no Concentration). Creatures in the area on cast, entry, or turn end make a "
            "Dexterity save or fall Prone."
        ),
        save_ability="DEX",
        requires_los=True,
    )
    catalog["hideous_laughter"] = cls(
        id="hideous_laughter",
        label="Hideous Laughter",
        kind="spell",
        cost="action",
        slot_level=1,
        concentration=True,
        duration_rounds=10,
        range_feet=30,
        touch=False,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon="hideous_laughter",
        delivery="buff",
        description=(
            "Action. 30 ft. Visible creature makes a Wisdom save or is Prone and Incapacitated "
            "(cannot stand up). Repeats save at turn end and on damage (with Advantage). "
            "Concentration, 1 minute. +1 creature per slot level above 1."
        ),
        save_ability="WIS",
        requires_los=True,
        requires_seen=True,
    )
    catalog["ice_knife"] = cls(
        id="ice_knife",
        label="Ice Knife",
        kind="spell",
        cost="action",
        slot_level=1,
        concentration=False,
        duration_rounds=0,
        range_feet=60,
        touch=False,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon="ice_knife",
        delivery="projectile",
        projectile_asset="mage_bolt",
        description=(
            "Action (no Verbal component). 60 ft. Ranged spell attack for 1d10 Piercing; "
            "hit or miss, the shard explodes: target and creatures within 5 ft make a Dexterity "
            "save or take 2d6 Cold damage (+1d6 per slot level above 1)."
        ),
        save_ability="DEX",
        requires_los=True,
    )
    catalog["longstrider"] = cls(
        id="longstrider",
        label="Longstrider",
        kind="spell",
        cost="action",
        slot_level=1,
        concentration=False,
        duration_rounds=600,
        range_feet=5,
        touch=True,
        max_targets=1,
        target_filter="ally_or_self",
        multi_confirm=False,
        icon="longstrider",
        delivery="buff",
        description=(
            "Action. Touch one creature: its Speed increases by 10 feet for 1 hour "
            "(no Concentration). +1 creature per slot level above 1."
        ),
        requires_los=False,
    )
    catalog["sanctuary"] = cls(
        id="sanctuary",
        label="Sanctuary",
        kind="spell",
        cost="bonus",
        slot_level=1,
        concentration=False,
        duration_rounds=10,
        range_feet=30,
        touch=False,
        max_targets=1,
        target_filter="ally_or_self",
        multi_confirm=False,
        icon="sanctuary",
        delivery="buff",
        description=(
            "Bonus Action. 30 ft. Ward one creature for 1 minute (no Concentration): attackers "
            "and damaging spells targeting it must pass a Wisdom save or choose a new target / "
            "lose the attack or spell. Ends if the warded creature attacks, casts a spell, or deals damage."
        ),
        requires_los=True,
    )
