"""C1 Druid (Land's Aid, Wild Companion) & C2 Wave D2 (Find Familiar, Goodberry,
Feather Fall, Unseen Servant) pure SRD 5.2 rules helpers.

Canonical rules:
- Druid → Wild Companion (p. 43), Circle of the Land → Land's Aid (p. 46)
- Spell Descriptions → Feather Fall (p. 130), Find Familiar (p. 130),
  Goodberry (p. 137), Unseen Servant (p. 171)
- Rules Glossary → Falling (p. 182), Help (p. 182–183)
- Monsters / Animals → Owl (p. 354–355)
Source: rules/SRD_CC_v5.2.pdf; attribution in NOTICE.
"""

from __future__ import annotations

from collections.abc import Iterable

from combat import chebyshev_distance
from los import has_los
from models import Unit, Vec2, Vec3

WAVE_D2_SPELLS: frozenset[str] = frozenset({
    "lands_aid",
    "wild_companion",
    "find_familiar",
    "goodberry",
    "feather_fall",
    "unseen_servant",
})

WAVE_D2_FOLLOWUPS: frozenset[str] = frozenset({
    "eat_goodberry",
    "familiar_help",
    "familiar_dismiss",
    "familiar_reappear",
    "command_unseen_servant",
    "unseen_servant_dismiss",
})

WAVE_D2_AREAS: frozenset[str] = frozenset({
    "lands_aid",
})

FIND_FAMILIAR_COMBAT_REASON = (
    "Find Familiar takes 1 hour (or a Ritual) out of combat; cast it in exploration "
    "or use Druid Wild Companion."
)
FEATHER_FALL_COMBAT_REASON = (
    "Offered as a Reaction when you or a creature you can see within 60 feet falls."
)

# Spell Descriptions → Goodberry p. 137 (24 hours = 14,400 rounds).
GOODBERRY_DURATION_ROUNDS = 24 * 600
# Spell Descriptions → Unseen Servant p. 171 (1 hour = 600 rounds).
UNSEEN_SERVANT_DURATION_ROUNDS = 600
# Find Familiar p. 130: 10+ GP burning incense consumed.
FIND_FAMILIAR_INCENSE_GP = 10
# Find Familiar p. 130: 1 hour casting time (600 rounds; +10 min for Ritual).
FIND_FAMILIAR_CAST_ROUNDS = 600
# Unseen Servant p. 171: STR 2 -> carrying capacity 2 * 15 = 30 lb.
UNSEEN_SERVANT_MAX_LB = 30.0

FAMILIAR_TYPES: tuple[tuple[str, str], ...] = (
    ("fey", "Fey spirit"),
    ("celestial", "Celestial spirit"),
    ("fiend", "Fiend spirit"),
)


def lands_aid_dice(class_level: int) -> int:
    """Circle of the Land → Land's Aid p. 46: 2d6 (L3), 3d6 (L10), 4d6 (L14)."""
    if class_level >= 14:
        return 4
    if class_level >= 10:
        return 3
    return 2


def lands_aid_sphere_cells(
    origin: tuple[int, int],
    *,
    width: int,
    height: int,
    blockers: set[tuple[int, int]],
) -> list[Vec2]:
    """10-foot-radius Sphere (Chebyshev radius 2) centered on origin with LOS."""
    ox, oy = origin
    cells: list[Vec2] = []
    for x in range(max(0, ox - 2), min(width, ox + 3)):
        for y in range(max(0, oy - 2), min(height, oy + 3)):
            if (x, y) in blockers:
                continue
            if (x, y) == (ox, oy) or has_los((ox, oy), (x, y), blockers):
                cells.append(Vec2(x=x, y=y))
    return cells


def is_summon(unit: Unit | None) -> bool:
    return bool(unit is not None and unit.summon_kind in {"familiar", "unseen_servant"})


def is_familiar(unit: Unit | None) -> bool:
    return bool(unit is not None and unit.summon_kind == "familiar")


def is_unseen_servant(unit: Unit | None) -> bool:
    return bool(unit is not None and unit.summon_kind == "unseen_servant")


def active_familiar_of(owner: Unit, units: Iterable[Unit]) -> Unit | None:
    for unit in units:
        if (
            unit.summon_kind == "familiar"
            and unit.summon_owner_id == owner.id
            and unit.hp > 0
            and not unit.dead
        ):
            return unit
    return None


def active_unseen_servant_of(owner: Unit, units: Iterable[Unit]) -> Unit | None:
    for unit in units:
        if (
            unit.summon_kind == "unseen_servant"
            and unit.summon_owner_id == owner.id
            and unit.hp > 0
            and not unit.dead
        ):
            return unit
    return None


def make_familiar_owl_unit(
    owner: Unit,
    tile: tuple[int, int],
    *,
    creature_type: str = "fey",
    unit_id: str | None = None,
) -> Unit:
    """Animals → Owl p. 354–355 & Find Familiar p. 130, rules/SRD_CC_v5.2.pdf."""
    ctype = creature_type if creature_type in {"celestial", "fey", "fiend"} else "fey"
    fid = unit_id or f"familiar-{owner.id}"
    return Unit(
        id=fid,
        name=f"{owner.name}'s Owl",
        kind="familiar_owl",
        controller="player",
        position=Vec3(x=tile[0], y=tile[1], z=0),
        facing=owner.facing,
        size="tiny",
        creature_type=ctype,
        armor_class=11,
        hp=1,
        hp_max=1,
        speed_feet=60,
        movement_max=12.0,
        movement_remaining=12.0,
        strength=3,
        dexterity=13,
        constitution=8,
        intelligence=2,
        wisdom=12,
        charisma=7,
        proficiency_bonus=2,
        skills=["perception", "stealth"],
        senses=["darkvision_120"],
        attack_name="",
        attack_kind="melee",
        attack_bonus=0,
        damage_dice=0,
        damage_die=0,
        damage_modifier=0,
        granted_abilities=["familiar_help"],
        spell_modifiers={"summon_meta": {"owner_id": owner.id, "kind": "familiar"}},
        hover_z=1,
    )


def make_unseen_servant_unit(
    owner: Unit,
    tile: tuple[int, int],
    *,
    unit_id: str | None = None,
    rounds: int = UNSEEN_SERVANT_DURATION_ROUNDS,
) -> Unit:
    """Spell Descriptions → Unseen Servant p. 171, rules/SRD_CC_v5.2.pdf."""
    sid = unit_id or f"servant-{owner.id}"
    return Unit(
        id=sid,
        name=f"{owner.name}'s Unseen Servant",
        kind="unseen_servant",
        controller="player",
        position=Vec3(x=tile[0], y=tile[1], z=0),
        facing=owner.facing,
        size="medium",
        creature_type="force",
        armor_class=10,
        hp=1,
        hp_max=1,
        speed_feet=15,
        movement_max=3.0,
        movement_remaining=0.0,
        strength=2,
        dexterity=10,
        constitution=10,
        intelligence=1,
        wisdom=1,
        charisma=1,
        proficiency_bonus=2,
        attack_name="",
        attack_kind="melee",
        attack_bonus=0,
        damage_dice=0,
        damage_die=0,
        damage_modifier=0,
        conditions=["invisible"],
        timed_conditions={"unseen_servant": rounds},
        granted_abilities=[],
        spell_modifiers={"summon_meta": {"owner_id": owner.id, "kind": "unseen_servant"}},
        sleeps=False,
    )


def familiar_can_deliver_touch(
    caster: Unit, target: Unit, units: Iterable[Unit]
) -> Unit | None:
    """Find Familiar p. 130: deliver caster's Touch spell within 100 ft via Reaction."""
    from srd.feature_rules import incapacitated

    roster = list(units)
    fam = active_familiar_of(caster, roster)
    if fam is None or not fam.reaction_available or incapacitated(fam):
        return None
    if chebyshev_distance(
        (caster.position.x, caster.position.y),
        (fam.position.x, fam.position.y),
    ) > 20:
        return None
    if chebyshev_distance(
        (fam.position.x, fam.position.y),
        (target.position.x, target.position.y),
    ) <= 1:
        return fam
    return None


def goodberry_source_for(eater: Unit, units: Iterable[Unit]) -> Unit | None:
    """Return eater if holding Goodberries, else an adjacent conscious ally with stock."""
    if eater.hp <= 0 or eater.dead or is_summon(eater):
        return None
    if eater.feature_uses.get("goodberries", 0) > 0:
        return eater
    pos = (eater.position.x, eater.position.y)
    for other in sorted(units, key=lambda u: u.id):
        if other.id == eater.id or other.controller != eater.controller:
            continue
        if other.hp <= 0 or other.dead or is_summon(other):
            continue
        if other.feature_uses.get("goodberries", 0) <= 0:
            continue
        if chebyshev_distance(pos, (other.position.x, other.position.y)) <= 1:
            return other
    return None


def summon_spawn_tiles(
    caster: Unit,
    max_squares: int,
    grid,
    occupied: set[tuple[int, int]],
    *,
    blockers: set[tuple[int, int]] | None = None,
) -> list[Vec2]:
    """Unoccupied walkable tiles within `max_squares` of caster with optional LOS."""
    cx, cy = caster.position.x, caster.position.y
    tiles: list[Vec2] = []
    for x in range(max(0, cx - max_squares), min(grid.width, cx + max_squares + 1)):
        for y in range(max(0, cy - max_squares), min(grid.height, cy + max_squares + 1)):
            if (x, y) == (cx, cy) or (x, y) in occupied:
                continue
            if not grid.is_walkable(x, y, occupied):
                continue
            if blockers is not None and not has_los((cx, cy), (x, y), blockers):
                continue
            tiles.append(Vec2(x=x, y=y))
    return tiles


def unseen_servant_command_tiles(
    caster: Unit,
    servant: Unit,
    grid,
    occupied: set[tuple[int, int]],
) -> list[Vec2]:
    """Unseen Servant p. 171: move up to 15 ft (3 sq), staying within 60 ft (12 sq) of caster."""
    sx, sy = servant.position.x, servant.position.y
    cx, cy = caster.position.x, caster.position.y
    tiles: list[Vec2] = []
    for x in range(max(0, sx - 3), min(grid.width, sx + 4)):
        for y in range(max(0, sy - 3), min(grid.height, sy + 4)):
            if chebyshev_distance((cx, cy), (x, y)) > 12:
                continue
            if (x, y) != (sx, sy) and (x, y) in occupied:
                continue
            if not grid.is_walkable(x, y, occupied - {(sx, sy)}):
                continue
            tiles.append(Vec2(x=x, y=y))
    return tiles


def has_familiar_help_advantage(attacker: Unit, defender: Unit) -> bool:
    """Help [Action] p. 183: ally gains Advantage on next attack roll vs distracted enemy."""
    if attacker.controller == defender.controller:
        return False
    for entry in defender.status_sources:
        if entry.get("spell") == "familiar_help":
            if entry.get("side") == attacker.controller and entry.get("source") != attacker.id:
                return True
    return False


def consume_familiar_help_advantage(attacker: Unit, defender: Unit) -> bool:
    """Consume the first matching familiar Help distraction on an ally's attack roll."""
    from srd.status import sync_status

    if attacker.controller == defender.controller:
        return False
    for idx, entry in enumerate(defender.status_sources):
        if (
            entry.get("spell") == "familiar_help"
            and entry.get("side") == attacker.controller
            and entry.get("source") != attacker.id
        ):
            defender.status_sources.pop(idx)
            sync_status(defender)
            return True
    return False


def install(catalog: dict, cls) -> None:
    """Register C1 Druid (Land's Aid, Wild Companion) & C2 Wave D2 abilities."""
    catalog["lands_aid"] = cls(
        id="lands_aid",
        label="Land's Aid",
        kind="class_feature",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=60,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="lands_aid",
        delivery="column",
        description=(
            "Magic action. Expend a use of Wild Shape. 60 ft, 10-ft-radius Sphere: "
            "each enemy makes a Constitution save (2d6 Necrotic, half on success) and "
            "one chosen ally in the area regains 2d6 Hit Points."
        ),
        save_ability="CON",
        requires_los=True,
        resource="wild_shape",
        resource_cost=1,
    )
    catalog["wild_companion"] = cls(
        id="wild_companion",
        label="Wild Companion",
        kind="class_feature",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=10,
        touch=False,
        max_targets=0,
        target_filter="empty_tile",
        multi_confirm=False,
        icon="wild_companion",
        delivery="buff",
        description=(
            "Magic action. Expend a use of Wild Shape or a level 1+ spell slot to summon "
            "a Fey Owl familiar (no Material component; disappears on Long Rest)."
        ),
        requires_los=False,
        disabled_reason=None,
    )
    catalog["find_familiar"] = cls(
        id="find_familiar",
        label="Find Familiar",
        kind="spell",
        cost="action",
        slot_level=1,
        concentration=False,
        duration_rounds=0,
        range_feet=10,
        touch=False,
        max_targets=0,
        target_filter="empty_tile",
        multi_confirm=False,
        icon="find_familiar",
        delivery="buff",
        description=(
            "1 hour or Ritual (exploration; 10 GP incense). Summon a Celestial, Fey, or Fiend "
            "Owl familiar (Flyby, Help action, delivers Touch spells via Reaction)."
        ),
        requires_los=False,
    )
    catalog["goodberry"] = cls(
        id="goodberry",
        label="Goodberry",
        kind="spell",
        cost="action",
        slot_level=1,
        concentration=False,
        duration_rounds=GOODBERRY_DURATION_ROUNDS,
        range_feet=0,
        touch=False,
        max_targets=1,
        target_filter="self",
        multi_confirm=False,
        icon="goodberry",
        delivery="heal",
        description=(
            "Action. Conjure 10 magical berries lasting 24 hours. Any conscious creature "
            "can spend a Bonus Action to eat one berry to regain 1 Hit Point."
        ),
        requires_los=False,
    )
    catalog["eat_goodberry"] = cls(
        id="eat_goodberry",
        label="Eat Goodberry",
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
        icon="goodberry",
        delivery="heal",
        description="Bonus Action. Eat one magical Goodberry to regain 1 Hit Point.",
        requires_los=False,
    )
    catalog["feather_fall"] = cls(
        id="feather_fall",
        label="Feather Fall",
        kind="spell",
        cost="reaction",
        slot_level=1,
        concentration=False,
        duration_rounds=10,
        range_feet=60,
        touch=False,
        max_targets=5,
        target_filter="none",
        multi_confirm=False,
        icon="feather_fall",
        delivery="buff",
        description=(
            "Reaction when you or a creature you can see within 60 feet falls. "
            "Up to five falling creatures descend safely and take no falling damage."
        ),
        requires_los=True,
        requires_seen=True,
    )
    catalog["unseen_servant"] = cls(
        id="unseen_servant",
        label="Unseen Servant",
        kind="spell",
        cost="action",
        slot_level=1,
        concentration=False,
        duration_rounds=UNSEEN_SERVANT_DURATION_ROUNDS,
        range_feet=60,
        touch=False,
        max_targets=0,
        target_filter="empty_tile",
        multi_confirm=False,
        icon="unseen_servant",
        delivery="buff",
        description=(
            "Action or Ritual (1 hour, 60 ft). Create an Invisible Medium force (AC 10, 1 HP, STR 2). "
            "Command it as a Bonus Action to move 15 ft and interact with objects within 60 ft."
        ),
        requires_los=True,
    )
    catalog["command_unseen_servant"] = cls(
        id="command_unseen_servant",
        label="Command Servant",
        kind="class_feature",
        cost="bonus",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=60,
        touch=False,
        max_targets=0,
        target_filter="empty_tile",
        multi_confirm=False,
        icon="unseen_servant",
        delivery="sound",
        description=(
            "Bonus Action. Command your Unseen Servant to move up to 15 ft (within 60 ft of you) "
            "and retrieve dropped gear or tend adjacent flames."
        ),
        requires_los=False,
    )
    catalog["unseen_servant_dismiss"] = cls(
        id="unseen_servant_dismiss",
        label="Dismiss Servant",
        kind="class_feature",
        cost="free",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=0,
        touch=False,
        max_targets=1,
        target_filter="self",
        multi_confirm=False,
        icon="unseen_servant",
        delivery="sound",
        description="Dismiss your Unseen Servant.",
        requires_los=False,
    )
    catalog["familiar_help"] = cls(
        id="familiar_help",
        label="Help (Distract)",
        kind="class_feature",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=1,
        range_feet=5,
        touch=True,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon="help",
        delivery="buff",
        description=(
            "Action. Distract an enemy within 5 feet: the next attack roll made by an ally "
            "against it before the start of your next turn has Advantage."
        ),
        requires_los=False,
    )
    catalog["familiar_dismiss"] = cls(
        id="familiar_dismiss",
        label="Dismiss Familiar",
        kind="class_feature",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=0,
        touch=False,
        max_targets=1,
        target_filter="self",
        multi_confirm=False,
        icon="find_familiar",
        delivery="sound",
        description="Magic action. Temporarily dismiss your familiar to its pocket dimension.",
        requires_los=False,
    )
    catalog["familiar_reappear"] = cls(
        id="familiar_reappear",
        label="Summon Familiar Back",
        kind="class_feature",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=30,
        touch=False,
        max_targets=0,
        target_filter="empty_tile",
        multi_confirm=False,
        icon="find_familiar",
        delivery="buff",
        description="Magic action. Cause your dismissed familiar to reappear in an unoccupied space within 30 feet.",
        requires_los=False,
    )
