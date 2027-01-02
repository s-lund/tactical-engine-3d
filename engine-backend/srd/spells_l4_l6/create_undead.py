"""Create Undead (Level 6 Necromancy — Cleric, Warlock [Mystic Arcanum], Wizard).

Spell Descriptions -> Create Undead, rules/SRD_CC_v5.2.1.pdf, p. 121.
Longer Casting Times, rules/SRD_CC_v5.2.1.pdf, p. 105: Casting Time is 1 minute
(10 rounds), so combat casting is restricted; cast in exploration at night.
  - Range: 10 feet; Components: V, S, M (one 150+ GP black onyx stone per corpse)
  - Duration: Instantaneous (control lasts 24 hours = 14400 rounds; recast before
    expiry to reassert control over up to 3 [L6], 4 [L7], 5 [L8], 6 [L9] Ghouls).
  - Targets: Up to 3 Medium or Small Humanoid corpses at L6 -> pinned Ghoul stat block.
  - Combat command: Bonus Action mentally commands controlled Ghouls within 120 ft;
    default with no command is canonical Dodge and avoid harm.
"""
from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

from models import Unit, Vec3
from srd.c5_l4_l6_spells import SpellSpec
from srd.sheets import SHEETS, apply_sheet

CREATE_UNDEAD_ID = "create_undead"
CREATE_UNDEAD_COMMAND_ID = "create_undead_command"
CREATE_UNDEAD_CAST_ROUNDS = 10  # 1 minute
CREATE_UNDEAD_CONTROL_ROUNDS = 14400  # 24 hours
CREATE_UNDEAD_COMMAND_RANGE_FEET = 120
CREATE_UNDEAD_COMMAND_RANGE_SQUARES = 24
CREATE_UNDEAD_ONYX_COST_GP = 150
CREATE_UNDEAD_ELIGIBLE_SIZES: frozenset[str] = frozenset({"small", "medium"})
CREATE_UNDEAD_COMMANDS: tuple[str, ...] = ("attack", "guard", "move", "dodge")

SPELL_SPEC = SpellSpec(
    id=CREATE_UNDEAD_ID,
    name="Create Undead",
    level=6,
    school="necromancy",
    srd_page=121,
    casting_time="1 minute",
    range_feet=10,
    components="V, S, M",
    material_cost_gp=CREATE_UNDEAD_ONYX_COST_GP,
    material_consumed=False,
    concentration=False,
    duration_rounds=0,
    save_ability=None,
    damage_dice="",
    damage_type="",
    upcast_scaling="L7: 4 Ghouls; L8: 5 Ghouls (or 2 Ghasts/Wights); L9: 6 Ghouls (or 3 Ghasts/Wights or 2 Mummies)",
    exploration_consumer=True,
    combat_mode="restricted_1m",
)

CLASS_LIST_ENTRIES: dict[str, dict[str, Any]] = {
    CREATE_UNDEAD_ID: {
        "name": "Create Undead",
        "level": 6,
        "school": "necromancy",
        "classes": ["cleric", "warlock", "wizard"],
    },
}

EXPLORATION_IDS: tuple[str, ...] = (CREATE_UNDEAD_ID,)
FOLLOWUP_IDS: tuple[str, ...] = (CREATE_UNDEAD_COMMAND_ID,)
CHOICE_IDS: tuple[str, ...] = (CREATE_UNDEAD_COMMAND_ID,)


@dataclass(frozen=True)
class CorpseCandidate:
    """Corpse descriptor validated before animating with Create Undead."""

    corpse_id: str
    creature_type: str = "humanoid"
    size: str = "medium"
    alive: bool = False


def build_ability_defs(definition: Any) -> dict[str, Any]:
    """Build combat-restricted Create Undead and Bonus Action command AbilityDefs."""
    return {
        CREATE_UNDEAD_ID: definition(
            id=CREATE_UNDEAD_ID,
            label="Create Undead",
            kind="spell",
            cost="action",
            slot_level=6,
            concentration=False,
            duration_rounds=0,
            range_feet=10,
            touch=False,
            max_targets=3,
            target_filter="self",
            multi_confirm=False,
            icon=CREATE_UNDEAD_ID,
            delivery="buff",
            requires_los=False,
            disabled_reason=(
                "Casting Time is 1 minute (nighttime only) — cast in exploration "
                "(Longer Casting Times, rules/SRD_CC_v5.2.1.pdf, p. 105)."
            ),
            description=(
                "1 minute (night only, 150 GP onyx per corpse). Animate up to 3 Medium or "
                "Small Humanoid corpses as Ghouls under your control for 24 hours."
            ),
        ),
        CREATE_UNDEAD_COMMAND_ID: definition(
            id=CREATE_UNDEAD_COMMAND_ID,
            label="Command Undead Ghouls",
            kind="spell",
            cost="bonus",
            slot_level=0,
            concentration=False,
            duration_rounds=0,
            range_feet=CREATE_UNDEAD_COMMAND_RANGE_FEET,
            touch=False,
            max_targets=0,
            target_filter="self",
            multi_confirm=False,
            icon=CREATE_UNDEAD_ID,
            delivery="buff",
            requires_los=False,
            description=(
                "Bonus Action. Mentally command your Create Undead Ghouls within 120 feet "
                "(Attack, Guard, Move, or Dodge). Without orders they take the Dodge action."
            ),
        ),
    }


def install_abilities(abilities: dict[str, Any], definition: Any) -> None:
    """Auto-discovery hook for srd.spells_l4_l6."""
    abilities.update(build_ability_defs(definition))


def granted_followups(unit: Unit) -> Iterable[str]:
    """Grant Bonus Action command while `unit` has active Create Undead Ghouls."""
    minions = unit.spell_modifiers.get("create_undead_minion_ids")
    if isinstance(minions, dict) and minions.get("ids"):
        return FOLLOWUP_IDS
    if isinstance(minions, list) and minions:
        return FOLLOWUP_IDS
    return ()


def create_undead_target_limit(slot_level: int, form: str = "ghoul") -> int:
    """Max corpses animated or creatures reasserted by slot level (SRD 5.2 p. 121)."""
    rank = max(6, int(slot_level))
    kind = form.strip().lower()
    if kind == "ghoul":
        return 3 + (rank - 6)  # L6:3, L7:4, L8:5, L9:6
    if kind in {"ghast", "wight"}:
        if rank >= 9:
            return 3
        if rank >= 8:
            return 2
        return 0
    if kind == "mummy":
        return 2 if rank >= 9 else 0
    return 0


def validate_create_undead_cast(
    corpses: list[CorpseCandidate],
    *,
    is_night: bool,
    slot_level: int = 6,
    available_gp: int = 0,
    onyx_stones: int = 0,
    used_corpse_ids: set[str] | frozenset[str] = frozenset(),
) -> int:
    """Validate SRD 5.2 p. 121 nighttime, corpse eligibility, limit, and 150 GP onyx requirement.

    Returns the GP cost to deduct if paying with GP (0 if covered by onyx stones).
    """
    if not is_night:
        raise ValueError("Create Undead can only be cast at night.")
    if not corpses:
        raise ValueError("Choose at least one eligible Medium or Small Humanoid corpse.")
    limit = create_undead_target_limit(slot_level, "ghoul")
    if len(corpses) > limit:
        raise ValueError(
            f"Create Undead at level {slot_level} can animate at most {limit} Ghouls; got {len(corpses)}."
        )
    seen: set[str] = set()
    for c in corpses:
        if c.corpse_id in seen:
            raise ValueError(f"Duplicate corpse target {c.corpse_id!r}.")
        seen.add(c.corpse_id)
        if c.corpse_id in used_corpse_ids:
            raise ValueError(f"Corpse {c.corpse_id!r} has already been animated and cannot be reused.")
        if c.alive:
            raise ValueError(f"{c.corpse_id!r} is alive; Create Undead targets corpses only.")
        if (c.creature_type or "").strip().lower() != "humanoid":
            raise ValueError(
                f"Create Undead requires a Humanoid corpse; got {c.creature_type!r}."
            )
        if (c.size or "").strip().lower() not in CREATE_UNDEAD_ELIGIBLE_SIZES:
            raise ValueError(
                f"Create Undead requires a Medium or Small Humanoid corpse; got {c.size!r}."
            )
    needed_stones = max(0, len(corpses) - max(0, int(onyx_stones)))
    gp_needed = needed_stones * CREATE_UNDEAD_ONYX_COST_GP
    if available_gp < gp_needed:
        raise ValueError(
            f"Create Undead requires one 150 GP black onyx stone per corpse "
            f"({gp_needed} GP needed, {available_gp} GP available)."
        )
    return gp_needed


def build_ghoul_unit(
    ghoul_id: str,
    owner: Unit,
    position: Vec3,
    *,
    source_corpse_id: str,
    control_rounds_left: int = CREATE_UNDEAD_CONTROL_ROUNDS,
) -> Unit:
    """Build a controlled Ghoul Unit from the pinned SRD 5.2 `_GHOUL` stat block."""
    ghoul = apply_sheet(
        Unit(
            id=ghoul_id,
            name=f"{owner.name}'s Ghoul",
            kind="ghoul",
            controller=owner.controller,
            position=position,
        )
    )
    # Monster stat block: Ghoul, rules/SRD_CC_v5.2.1.pdf (Immunities: Poison; Charmed, Exhaustion, Poisoned; Darkvision 60 ft.).
    ghoul.damage_immunities = ["poison"]
    ghoul.condition_immunities = ["charmed", "exhaustion", "poisoned"]
    ghoul.darkvision_feet = 60
    ghoul.sleeps = False
    ghoul.spell_modifiers[CREATE_UNDEAD_ID] = {
        "owner_id": owner.id,
        "source_corpse_id": source_corpse_id,
        "control_rounds_left": int(control_rounds_left),
        "command": None,
        "controlled": int(control_rounds_left) > 0,
    }
    return ghoul
