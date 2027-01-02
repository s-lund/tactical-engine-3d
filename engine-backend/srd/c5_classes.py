"""Level 5 class features across all ten SRD 5.2 classes.

Canonical rules (rules/SRD_CC_v5.2.pdf; attribution in NOTICE):
- Barbarian → Extra Attack / Fast Movement (p. 28)
- Bard → Bardic Inspiration d8 (p. 31) / Font of Inspiration (p. 32)
- Druid → Wild Resurgence (p. 43)
- Fighter → Extra Attack / Tactical Shift (p. 48)
- Paladin → Extra Attack / Faithful Steed (p. 55); Find Steed / Otherworldly Steed (pp. 130–131)
- Ranger → Extra Attack (p. 59); Favored Enemy 3 uses (p. 58)
- Wizard → Memorize Spell (p. 79); Arcane Recovery budget 3 (p. 78)
"""
from __future__ import annotations

from models import Unit, Vec2, Vec3
from srd.classes import kit_of_kind
from srd.feature_rules import incapacitated, is_subclass


EXTRA_ATTACK_BUILDS: dict[str, str] = {
    "fighter": "champion",
    "barbarian": "berserker",
    "paladin": "devotion",
    "ranger": "hunter",
}

STEED_TYPES: tuple[str, ...] = ("celestial", "fey", "fiend")

STEED_DAMAGE_TYPE: dict[str, str] = {
    "celestial": "radiant",
    "fey": "psychic",
    "fiend": "necrotic",
}

STEED_BONUS_ABILITY: dict[str, str] = {
    "celestial": "steed_healing_touch",
    "fey": "steed_fey_step",
    "fiend": "steed_fell_glare",
}


def extra_attack_limit(unit: Unit, *, haste_action: bool = False) -> int:
    """Own-turn Attack action strike capacity across all ten classes.

    - Fighter p. 48, Barbarian p. 28, Paladin p. 55, Ranger p. 59: 2 at level 5+.
    - Haste p. 139: extra Haste action allows one weapon attack only.
    - Slow p. 163: slowed creature can make only one attack if it takes Attack.
    """
    if haste_action or "slowed" in unit.conditions:
        return 1
    from srd.wild_shape import active_form
    form = active_form(unit)
    if form is not None and form.id == "black_bear":
        return 2  # Animals → Black Bear → Multiattack, rules/SRD_CC_v5.2.pdf.
    if unit.class_level < 5:
        return 1
    kit = kit_of_kind(unit.kind, unit.class_kit)
    required_sub = EXTRA_ATTACK_BUILDS.get(kit)
    if required_sub and is_subclass(unit, kit, required_sub):
        if kit == "fighter" and unit.class_level >= 20:
            return 4  # Fighter → Level 20: Three Extra Attacks, rules/SRD_CC_v5.2.pdf p48.
        if kit == "fighter" and unit.class_level >= 11:
            return 3  # Fighter → Level 11: Two Extra Attacks, rules/SRD_CC_v5.2.pdf p48.
        return 2
    return 1


def fast_movement_bonus_squares(unit: Unit) -> int:
    """Barbarian → Level 5: Fast Movement, rules/SRD_CC_v5.2.pdf p. 28.

    +10 feet (+2 grid squares) while not wearing Heavy armor.
    """
    kit = kit_of_kind(unit.kind, unit.class_kit)
    if kit == "barbarian" and unit.class_level >= 5 and unit.armor_category != "heavy":
        return 2
    return 0


def bardic_inspiration_die(level: int) -> int:
    """Bard Features table, rules/SRD_CC_v5.2.pdf p. 31: d6 → d8 (L5) → d10 (L10) → d12 (L15)."""
    if level >= 15:
        return 12
    if level >= 10:
        return 10
    if level >= 5:
        return 8
    return 6


def available_slot_ranks(unit: Unit) -> list[int]:
    """Return all spell slot ranks (1–9) with at least one unexpended slot."""
    return [rank for rank in (1, 2, 3, 4, 5, 6, 7, 8, 9) if getattr(unit, f"spell_slots_{rank}", 0) > 0]


def font_of_inspiration_reason(unit: Unit) -> str | None:
    """Bard → Level 5: Font of Inspiration, rules/SRD_CC_v5.2.pdf p. 32."""
    if unit.class_kit != "bard" or unit.class_level < 5:
        return "Requires Bard level 5."
    if incapacitated(unit):
        return "Cannot use Font of Inspiration while incapacitated."
    from adventure.resources import feature_capacity
    cap = feature_capacity(unit).get("bardic", max(1, (unit.charisma - 10) // 2))
    current = unit.feature_uses.get("bardic", 0)
    if current >= cap:
        return "Bardic Inspiration uses are already full."
    if not available_slot_ranks(unit):
        return "Requires an expended Bardic Inspiration use and an available spell slot."
    return None


def wild_resurgence_shape_reason(unit: Unit, *, used_this_turn: bool = False) -> str | None:
    """Druid → Level 5: Wild Resurgence (slot → Wild Shape), rules/SRD_CC_v5.2.pdf p. 43."""
    if unit.class_kit != "druid" or unit.class_level < 5:
        return "Requires Druid level 5."
    if incapacitated(unit):
        return "Cannot use Wild Resurgence while incapacitated."
    if used_this_turn:
        return "Wild Resurgence (slot to Wild Shape) can only be used once per turn."
    if unit.feature_uses.get("wild_shape", 0) > 0:
        return "Available only when you have no Wild Shape uses left."
    if not available_slot_ranks(unit):
        return "Requires an available spell slot."
    return None


def wild_resurgence_slot_reason(unit: Unit) -> str | None:
    """Druid → Level 5: Wild Resurgence (Wild Shape → L1 slot), rules/SRD_CC_v5.2.pdf p. 43."""
    if unit.class_kit != "druid" or unit.class_level < 5:
        return "Requires Druid level 5."
    if incapacitated(unit):
        return "Cannot use Wild Resurgence while incapacitated."
    if unit.feature_uses.get("wild_resurgence_slot_used", 0):
        return "Already used once since your last Long Rest."
    if unit.feature_uses.get("wild_shape", 0) <= 0:
        return "No Wild Shape uses remaining."
    return None


def active_steed_of(owner_id: str, units: dict[str, Unit]) -> Unit | None:
    for unit in units.values():
        if unit.summon_owner_id == owner_id and unit.summon_kind == "steed" and unit.hp > 0 and not unit.dead:
            return unit
    return None


def steed_spawn_tiles(
    caster: Unit,
    grid,
    occupied: set[tuple[int, int]],
    void_tiles: set[tuple[int, int]] | None = None,
    *,
    range_squares: int = 6,
) -> list[tuple[int, int]]:
    """Unoccupied 2×2 Large origins within 30 feet (6 squares) of caster."""
    from combat import chebyshev_distance
    blocked = set(occupied) | set(void_tiles or ())
    origin = (caster.position.x, caster.position.y)
    tiles: list[tuple[int, int]] = []
    for x in range(grid.width - 1):
        for y in range(grid.height - 1):
            cells = {(x + ox, y + oy) for ox in range(2) for oy in range(2)}
            if any(not grid.is_walkable(cx, cy, blocked) for cx, cy in cells):
                continue
            if min(chebyshev_distance(origin, cell) for cell in cells) <= range_squares:
                tiles.append((x, y))
    return tiles


def make_steed_unit(
    caster: Unit,
    origin: tuple[int, int],
    *,
    steed_type: str = "celestial",
    slot_level: int = 2,
    bonus_used: bool = False,
) -> Unit:
    """Construct Otherworldly Steed (Find Steed, rules/SRD_CC_v5.2.pdf pp. 130–131)."""
    from srd.abilities import spellcasting_modifier
    stype = steed_type if steed_type in STEED_TYPES else "celestial"
    rank = max(2, int(slot_level))
    atk_bonus = caster.proficiency_bonus + spellcasting_modifier(caster)
    hp_max = 5 + 10 * rank
    ac = 10 + rank
    bonus_id = STEED_BONUS_ABILITY[stype]
    label = f"{stype.title()} Steed"
    steed = Unit(
        id=f"steed:{caster.id}",
        name=label,
        kind="otherworldly_steed",
        controller=caster.controller,
        position=Vec3(x=origin[0], y=origin[1], z=0),
        facing=caster.facing,
        size="large",
        footprint_w=2,
        footprint_h=2,
        class_kit="steed",
        class_level=1,
        proficiency_bonus=caster.proficiency_bonus,
        strength=18,
        dexterity=12,
        constitution=14,
        intelligence=6,
        wisdom=12,
        charisma=8,
        hp=hp_max,
        hp_max=hp_max,
        armor_class=ac,
        speed_feet=60,
        movement_max=12,
        movement_remaining=12,
        attack_name="Otherworldly Slam",
        attack_bonus=atk_bonus,
        melee_attack=atk_bonus,
        damage_dice=1,
        damage_die=8,
        damage_modifier=rank,
        damage_type=STEED_DAMAGE_TYPE[stype],
        creature_type=stype,
        granted_abilities=[bonus_id],
        feature_uses={"steed_bonus": 0 if bonus_used else 1},
        spell_modifiers={"steed_meta": {"slot_level": rank, "steed_type": stype, "owner_spell_dc": 8 + atk_bonus}},
    )
    steed.summon_owner_id = caster.id
    steed.summon_kind = "steed"
    return steed


def install_c5_class_abilities(abilities: dict, definition) -> None:
    """Register Level 5 class feature and Faithful Steed abilities."""
    abilities["font_of_inspiration"] = definition(
        id="font_of_inspiration",
        label="Font of Inspiration",
        kind="class_feature",
        cost="free",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=0,
        touch=False,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon="font_of_inspiration",
        delivery="buff",
        description="No Action. Expend a spell slot to regain one expended use of Bardic Inspiration.",
    )
    abilities["wild_resurgence_shape"] = definition(
        id="wild_resurgence_shape",
        label="Wild Resurgence (Wild Shape)",
        kind="class_feature",
        cost="free",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=0,
        touch=False,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon="wild_resurgence",
        delivery="buff",
        description="No Action (1/turn). When you have no Wild Shape uses left, expend a spell slot to regain one use.",
    )
    abilities["wild_resurgence_slot"] = definition(
        id="wild_resurgence_slot",
        label="Wild Resurgence (L1 Slot)",
        kind="class_feature",
        cost="free",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=0,
        touch=False,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon="wild_resurgence",
        delivery="buff",
        description="No Action (1/Long Rest). Expend one Wild Shape use to gain a level 1 spell slot.",
    )
    abilities["find_steed"] = definition(
        id="find_steed",
        label="Find Steed",
        kind="spell",
        cost="action",
        slot_level=2,
        concentration=False,
        duration_rounds=0,
        range_feet=30,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="find_steed",
        delivery="buff",
        description="Action. Summon an Otherworldly Steed (Celestial, Fey, or Fiend) in an unoccupied 2×2 space within 30 ft. Faithful Steed grants 1 free cast per Long Rest.",
    )
    abilities["steed_healing_touch"] = definition(
        id="steed_healing_touch",
        label="Healing Touch",
        kind="class_feature",
        cost="bonus",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=5,
        touch=True,
        max_targets=1,
        target_filter="ally_or_self",
        multi_confirm=False,
        icon="find_steed",
        delivery="heal",
        description="Bonus Action (1/Long Rest). Touch a creature within 5 ft to restore 2d8 + spell level Hit Points.",
    )
    abilities["steed_fey_step"] = definition(
        id="steed_fey_step",
        label="Fey Step",
        kind="class_feature",
        cost="bonus",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=60,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="misty_step",
        delivery="buff",
        description="Bonus Action (1/Long Rest). Teleport to an unoccupied 2×2 space within 60 ft.",
    )
    abilities["steed_fell_glare"] = definition(
        id="steed_fell_glare",
        label="Fell Glare",
        kind="class_feature",
        cost="bonus",
        slot_level=0,
        concentration=False,
        duration_rounds=2,
        range_feet=60,
        touch=False,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon="fear",
        delivery="buff",
        save_ability="WIS",
        requires_seen=True,
        description="Bonus Action (1/Long Rest). One creature you can see within 60 ft makes a Wisdom save or is Frightened until the end of your next turn.",
    )
