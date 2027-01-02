"""Level 6 Abjuration: Contingency (`contingency`, TKT-98).

Canonical rules sources (`rules/SRD_CC_v5.2.1.pdf`; attribution in repo-root NOTICE):
- Spell Descriptions -> Contingency, `rules/SRD_CC_v5.2.1.pdf`, p. 119
- Spellcasting -> Casting a Spell -> Longer Casting Times, `rules/SRD_CC_v5.2.1.pdf`, p. 105
- Classes -> Wizard -> Wizard Spell List, `rules/SRD_CC_v5.2.1.pdf`, p. 79

User-approved gameplay adaptation contracts (`docs/c5-l4-l6-spell-adaptations.md`, A2 + A4):
- Uses an explicit backend-supported trigger menu (`CONTINGENCY_TRIGGERS`) with no
  free-form text parsing, carried seamlessly between exploration and combat on the
  single campaign world clock (`144,000` rounds = 10 days).
- Requires the non-consumed 1,500+ GP gem-encrusted personal statuette on the
  caster's person (ending `Contingency` immediately if removed), commits both the
  L6+ `Contingency` slot and the L1-L5 contingent spell slot together, allows at
  most one active `Contingency` per caster (recasting replaces the old one), and
  fires the contingent spell only on the caster, at most once, when triggered.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from uuid import uuid4

from models import CharacterRecord, Unit
from srd.c5_l4_l6_spells import L4_L6_SPELL_SPECS, SpellSpec, get_spell_slots, set_spell_slots
from srd.spell_access import SPELLS

SPELL_ID = "contingency"
CONTINGENCY_COST_GP = 1500
CONTINGENCY_CAST_ROUNDS = 100  # 10 minutes = 100 6-second rounds
CONTINGENCY_DURATION_ROUNDS = 144_000  # 10 days = 10 * 24 * 600 rounds
CONTINGENCY_MAX_CONTINGENT_LEVEL = 5

STATUETTE_ITEM_IDS: tuple[str, ...] = (
    "contingency_statuette_1500gp",
    "item.contingency_statuette_1500gp",
)
STATUETTE_MOD_KEY = "contingency_statuette"
CONTINGENCY_MOD_KEY = "contingency"
CONTINGENCY_ENDED_MOD_KEY = "contingency_last_ended"

CONTINGENCY_DISABLED_REASON = (
    "Contingency has a 10-minute casting time and cannot be cast during combat "
    "(Longer Casting Times, rules/SRD_CC_v5.2.1.pdf, p. 105)."
)

SPELL_LIST_ENTRY: dict[str, Any] = {
    "name": "Contingency",
    "level": 6,
    "school": "abjuration",
    "classes": ["wizard"],
}
CLASS_LIST_ENTRIES: dict[str, dict[str, Any]] = {SPELL_ID: SPELL_LIST_ENTRY}
EXPLORATION_IDS: tuple[str, ...] = (SPELL_ID,)
ICON_IDS: tuple[str, ...] = (SPELL_ID,)

SPELL_SPEC = SpellSpec(
    id=SPELL_ID,
    name="Contingency",
    level=6,
    school="abjuration",
    srd_page=119,
    casting_time="10 minutes",
    range_feet=0,
    components="V, S, M",
    material_cost_gp=CONTINGENCY_COST_GP,
    material_consumed=False,
    concentration=False,
    duration_rounds=CONTINGENCY_DURATION_ROUNDS,
    save_ability=None,
    damage_dice="",
    damage_type="",
    upcast_scaling="",
    exploration_consumer=True,
    combat_mode="exploration_only",
)

ABILITY_DEF_KWARGS: dict[str, Any] = {
    "id": SPELL_ID,
    "label": "Contingency",
    "kind": "spell",
    "cost": "action",
    "slot_level": 6,
    "concentration": False,
    "duration_rounds": CONTINGENCY_DURATION_ROUNDS,
    "range_feet": 0,
    "touch": False,
    "max_targets": 0,
    "target_filter": "self",
    "multi_confirm": False,
    "icon": SPELL_ID,
    "delivery": "buff",
    "requires_los": False,
    "disabled_reason": CONTINGENCY_DISABLED_REASON,
    "description": (
        "10 minutes (1,500+ GP personal statuette focus on your person). Expends both a L6+ "
        "slot and a L1-L5 slot to store an Action spell that can target you, firing once on "
        "you alone when the chosen trigger occurs within 10 days."
    ),
}


def make_ability_def(definition: Any = None) -> Any:
    if definition is None:
        from srd.abilities import AbilityDef as cls
    else:
        cls = definition
    return cls(**ABILITY_DEF_KWARGS)


def __getattr__(name: str) -> Any:
    if name == "ABILITY_DEF":
        val = make_ability_def()
        globals()["ABILITY_DEF"] = val
        return val
    if name == "ABILITY_DEFS":
        val = (make_ability_def(),)
        globals()["ABILITY_DEFS"] = val
        return val
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def install_abilities(abilities: dict[str, Any], definition: Any) -> None:
    abilities[SPELL_ID] = make_ability_def(definition)


@dataclass(frozen=True)
class ContingencyTriggerDef:
    id: str
    label: str
    description: str


# Explicit backend-supported trigger catalog (Adaptation A2; SRD 5.2 p. 119).
CONTINGENCY_TRIGGERS: dict[str, ContingencyTriggerDef] = {
    "on_damaged": ContingencyTriggerDef(
        id="on_damaged",
        label="When I take damage",
        description="Fires immediately after you take 1 or more Hit Points of damage.",
    ),
    "hp_half_or_below": ContingencyTriggerDef(
        id="hp_half_or_below",
        label="When my HP drops to 50% or lower",
        description="Fires immediately when your Hit Points are at or below half your Hit Point maximum.",
    ),
    "hp_quarter_or_below": ContingencyTriggerDef(
        id="hp_quarter_or_below",
        label="When my HP drops to 25% or lower",
        description="Fires immediately when your Hit Points are at or below one quarter of your Hit Point maximum.",
    ),
    "combat_starts": ContingencyTriggerDef(
        id="combat_starts",
        label="When combat begins",
        description="Fires immediately upon entering combat / at the start of your first turn.",
    ),
    "turn_start_engaged": ContingencyTriggerDef(
        id="turn_start_engaged",
        label="When I start my turn within 5 ft of an enemy",
        description="Fires at the start of your turn when a hostile creature is within 5 feet.",
    ),
    "charmed_or_frightened": ContingencyTriggerDef(
        id="charmed_or_frightened",
        label="When I am Charmed or Frightened",
        description="Fires immediately when you have the Charmed or Frightened condition.",
    ),
    "restrained_or_grappled": ContingencyTriggerDef(
        id="restrained_or_grappled",
        label="When I am Restrained or Grappled",
        description="Fires immediately when you have the Restrained or Grappled condition.",
    ),
    "engulfed_in_water": ContingencyTriggerDef(
        id="engulfed_in_water",
        label="When I am engulfed or submerged in water",
        description="Fires immediately when you enter deep/flooded water or become submerged (SRD p. 119 example).",
    ),
}

# Spells whose `AbilityDef.cost == 'action'` for HUD display, but whose canonical SRD 5.2
# casting time is longer than 1 Action or whose target is an object/corpse/sensor rather than self.
NON_ACTION_CASTING_TIME_SPELLS: frozenset[str] = frozenset({
    "alarm",
    "augury",
    "awaken",
    "clairvoyance",
    "commune",
    "commune_with_nature",
    "contact_other_plane",
    "contingency",
    "create_undead",
    "creation",
    "dream",
    "fabricate",
    "find_familiar",
    "find_steed",
    "find_the_path",
    "forbiddance",
    "geas",
    "glyph_of_warding",
    "guards_and_wards",
    "hallow",
    "hallucinatory_terrain",
    "heroes_feast",
    "illusory_script",
    "instant_summons",
    "legend_lore",
    "magic_circle",
    "magic_jar",
    "magic_mouth",
    "move_earth",
    "phantom_steed",
    "planar_ally",
    "planar_binding",
    "prayer_of_healing",
    "private_sanctum",
    "raise_dead",
    "reincarnate",
    "scrying",
    "symbol",
    "teleportation_circle",
    "tiny_hut",
    "wind_walk",
})

NON_SELF_TARGET_SPELLS: frozenset[str] = frozenset({
    "arcane_eye",
    "arcane_lock",
    "continual_flame",
    "detect_magic",
    "detect_thoughts",
    "divination",
    "floating_disk",
    "gentle_repose",
    "identify",
    "knock",
    "locate_creature",
    "locate_object",
    "revivify",
    "rope_trick",
    "secret_chest",
    "sending",
    "speak_with_dead",
})

SELF_TARGETABLE_FILTERS: frozenset[str] = frozenset({
    "self",
    "ally_or_self",
    "ally",
    "creature",
    "any",
})


@dataclass
class ContingencyState:
    """Single active Contingency stored on a caster (SRD 5.2 p. 119)."""

    contingency_id: str
    caster_id: str
    contingent_spell_id: str
    contingent_slot_level: int
    contingency_slot_level: int
    trigger_id: str
    created_round: int
    expires_round: int
    spell_mode: str = ""

    @classmethod
    def create(
        cls,
        *,
        caster_id: str,
        contingent_spell_id: str,
        contingent_slot_level: int,
        contingency_slot_level: int,
        trigger_id: str,
        created_round: int,
        spell_mode: str = "",
    ) -> ContingencyState:
        return cls(
            contingency_id=str(uuid4()),
            caster_id=caster_id,
            contingent_spell_id=contingent_spell_id,
            contingent_slot_level=int(contingent_slot_level),
            contingency_slot_level=int(contingency_slot_level),
            trigger_id=trigger_id,
            created_round=int(created_round),
            expires_round=int(created_round) + CONTINGENCY_DURATION_ROUNDS,
            spell_mode=str(spell_mode or ""),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "contingency_id": self.contingency_id,
            "caster_id": self.caster_id,
            "contingent_spell_id": self.contingent_spell_id,
            "contingent_slot_level": int(self.contingent_slot_level),
            "contingency_slot_level": int(self.contingency_slot_level),
            "trigger_id": self.trigger_id,
            "created_round": int(self.created_round),
            "expires_round": int(self.expires_round),
            "spell_mode": self.spell_mode,
        }

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> ContingencyState:
        return cls(
            contingency_id=str(raw["contingency_id"]),
            caster_id=str(raw["caster_id"]),
            contingent_spell_id=str(raw["contingent_spell_id"]),
            contingent_slot_level=int(raw["contingent_slot_level"]),
            contingency_slot_level=int(raw.get("contingency_slot_level", 6)),
            trigger_id=str(raw["trigger_id"]),
            created_round=int(raw["created_round"]),
            expires_round=int(raw["expires_round"]),
            spell_mode=str(raw.get("spell_mode") or ""),
        )


def unit_knows_spell_for_slot_cast(caster: Unit, spell_id: str) -> bool:
    """True when `caster` has `spell_id` prepared or granted as a castable spell."""
    sel = caster.spell_selection
    if sel is not None and spell_id in (sel.prepared or ()):
        return True
    if spell_id in (caster.granted_abilities or ()):
        return True
    for grant in getattr(caster, "magic_initiate", ()) or ():
        if getattr(grant, "level_1_spell", "") == spell_id:
            return True
    return False


def validate_contingent_spell(
    caster: Unit,
    spell_id: str,
    *,
    contingent_slot_level: int | None = None,
) -> tuple[int, str | None]:
    """Validate that `spell_id` is an eligible contingent spell for `caster` (SRD 5.2 p. 119).

    Returns `(base_spell_level, error_reason)`. `error_reason` is `None` when legal.
    """
    if spell_id == SPELL_ID:
        return 6, "Contingency is level 6 (10-minute casting time) and cannot store itself."

    meta = SPELLS.get(spell_id)
    from srd.abilities import ABILITIES

    ability = ABILITIES.get(spell_id)
    spec = L4_L6_SPELL_SPECS.get(spell_id)

    base_level: int | None = None
    if meta is not None:
        base_level = int(meta.get("level", 0))
    elif spec is not None:
        base_level = int(spec.level)
    elif ability is not None and ability.kind == "spell":
        base_level = int(ability.slot_level or 0)

    if base_level is None or ability is None or ability.kind not in {"spell", "cantrip"}:
        return 0, f"Unknown spell: {spell_id!r}."
    if ability.kind == "cantrip" or base_level <= 0:
        return 0, "Contingency requires a slotted spell of level 1 to 5 (cantrips cannot expend a spell slot)."
    if base_level > CONTINGENCY_MAX_CONTINGENT_LEVEL:
        return base_level, f"{ability.label} is level {base_level}; Contingency only accepts spells of level 5 or lower."

    if contingent_slot_level is not None:
        if contingent_slot_level < base_level:
            return base_level, f"{ability.label} requires at least a level {base_level} spell slot."
        if contingent_slot_level > CONTINGENCY_MAX_CONTINGENT_LEVEL:
            return base_level, "The contingent spell must be cast at level 5 or lower."

    if not unit_knows_spell_for_slot_cast(caster, spell_id):
        return base_level, f"{caster.name} does not have {ability.label} prepared."

    if ability.cost != "action":
        return base_level, f"{ability.label} has casting time '{ability.cost}', not an Action."
    if ability.disabled_reason or spell_id in NON_ACTION_CASTING_TIME_SPELLS:
        return base_level, f"{ability.label} does not have a 1-Action casting time."
    if spec is not None and spec.casting_time.lower() != "action":
        return base_level, f"{ability.label} has casting time '{spec.casting_time}', not an Action."

    if ability.target_filter not in SELF_TARGETABLE_FILTERS or spell_id in NON_SELF_TARGET_SPELLS:
        return base_level, f"{ability.label} cannot target you directly."

    return base_level, None


def eligible_contingent_spells(caster: Unit) -> list[str]:
    """Return sorted spell IDs that `caster` can legally store inside Contingency."""
    candidates: set[str] = set()
    if caster.spell_selection is not None:
        candidates.update(caster.spell_selection.prepared or ())
    candidates.update(caster.granted_abilities or ())
    for grant in getattr(caster, "magic_initiate", ()) or ():
        l1 = getattr(grant, "level_1_spell", "")
        if l1:
            candidates.add(l1)
    out = [
        sid
        for sid in sorted(candidates)
        if validate_contingent_spell(caster, sid)[1] is None
    ]
    return out


def available_contingent_ranks(caster: Unit, base_level: int) -> list[int]:
    """Return available spell slot ranks in `[base_level..5]` for the contingent spell."""
    return [
        r
        for r in range(max(1, int(base_level)), CONTINGENCY_MAX_CONTINGENT_LEVEL + 1)
        if get_spell_slots(caster, r) > 0
    ]


def commit_dual_contingency_slots(
    caster: Unit,
    *,
    contingent_base_level: int,
    requested_contingent_rank: int | None = None,
) -> tuple[int, int]:
    """Atomically verify and expend BOTH the L6+ Contingency slot and the L1-L5 contingent slot.

    Returns `(contingency_rank_spent, contingent_rank_spent)`. Mutates nothing on failure.
    """
    if get_spell_slots(caster, 6) <= 0:
        raise ValueError("Contingency requires an available level 6 spell slot.")

    avail_c = available_contingent_ranks(caster, contingent_base_level)
    if requested_contingent_rank is not None:
        if requested_contingent_rank < contingent_base_level or requested_contingent_rank > CONTINGENCY_MAX_CONTINGENT_LEVEL:
            raise ValueError(
                f"Contingent spell slot rank must be between {contingent_base_level} and {CONTINGENCY_MAX_CONTINGENT_LEVEL}."
            )
        if requested_contingent_rank not in avail_c:
            raise ValueError(f"No level {requested_contingent_rank} spell slot available for the contingent spell.")
        chosen_c = int(requested_contingent_rank)
    else:
        if not avail_c:
            raise ValueError(
                f"No level {contingent_base_level}-{CONTINGENCY_MAX_CONTINGENT_LEVEL} spell slot available for the contingent spell."
            )
        chosen_c = avail_c[0]

    # Both slots confirmed present -> expend both together.
    set_spell_slots(caster, 6, get_spell_slots(caster, 6) - 1)
    set_spell_slots(caster, chosen_c, get_spell_slots(caster, chosen_c) - 1)
    return 6, chosen_c


def statuette_on_person(caster: Unit, record: CharacterRecord | None = None) -> bool:
    """True when the 1,500+ GP personal statuette is carried on `caster`'s person."""
    if record is not None:
        carried = any(s.id in STATUETTE_ITEM_IDS and s.qty > 0 for s in record.carried)
        caster.spell_modifiers[STATUETTE_MOD_KEY] = {"on_person": carried}
        return carried
    meta = caster.spell_modifiers.get(STATUETTE_MOD_KEY)
    if isinstance(meta, dict):
        return bool(meta.get("on_person", False))
    return False


def set_statuette_on_person(
    caster: Unit,
    on_person: bool,
    *,
    record: CharacterRecord | None = None,
) -> None:
    """Update whether `caster` carries the 1,500+ GP personal statuette on their person."""
    from models import ItemStack

    caster.spell_modifiers[STATUETTE_MOD_KEY] = {"on_person": bool(on_person)}
    if record is not None:
        has_stack = any(s.id in STATUETTE_ITEM_IDS and s.qty > 0 for s in record.carried)
        if on_person and not has_stack:
            record.carried.append(
                ItemStack(
                    id=STATUETTE_ITEM_IDS[0],
                    name="Gem-Encrusted Personal Statuette (1,500 gp)",
                    qty=1,
                )
            )
        elif not on_person and has_stack:
            record.carried = [s for s in record.carried if s.id not in STATUETTE_ITEM_IDS]
