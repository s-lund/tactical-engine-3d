"""Level 5 Necromancy: Reincarnate (`reincarnate`).

Canonical rules sources (`rules/SRD_CC_v5.2.pdf`; attribution in repo-root NOTICE):
- Spell Descriptions -> Reincarnate, `rules/SRD_CC_v5.2.pdf`, p. 158
- Spellcasting -> Casting a Spell -> Longer Casting Times, `rules/SRD_CC_v5.2.pdf`, p. 105
- Classes -> Druid -> Druid Spell List, `rules/SRD_CC_v5.2.pdf`, p. 45
- Character Origins -> Character Species, `rules/SRD_CC_v5.2.pdf`, pp. 83-86
- Feats -> Origin Feats, `rules/SRD_CC_v5.2.pdf`, pp. 87-88

User-approved gameplay adaptation contracts (`docs/c5-l4-l6-spell-adaptations.md`, A3 + A4):
- Permanently replaces only old species traits on the hero record and unit,
  preserving identity, class progression, non-species abilities, equipment, and
  party ownership across save/reload with zero duplicate heroes.
- Enforces the 1-hour exploration casting time (combat-restricted), <= 10-day
  time since death, Humanoid + remains/piece eligibility, and consumed rare oils
  worth 1,000+ GP.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
import random
from typing import Any

from models import CharacterRecord, CreatureSize, MagicInitiateGrant, Unit
from srd.backgrounds import BACKGROUNDS
from srd.c5_l4_l6_spells import SpellSpec, subclass_l4_l6_grants
from srd.c5_species import (
    DRACONIC_ANCESTRY_DAMAGE,
    ELVEN_LINEAGE_SPELLS,
    FIENDISH_LEGACY_RESISTANCE,
    FIENDISH_LEGACY_SPELLS,
    GNOMISH_LINEAGE_CANTRIPS,
    SPECIES_ABILITY_IDS,
    SPECIES_META_KEY,
    SPECIES_SPELL_ABILITIES,
    species_active_abilities,
    species_free_cast_key,
    sync_species_traits,
    unit_species_id,
    unit_species_lineage,
)
from srd.checks import KEEN_SENSES_SKILLS, SKILL_ABILITY, TOOL_ABILITY
from srd.classes import ALL_SKILLS, CLASS_SKILLS, kit_of_kind
from srd.dice import Dice
from srd.dying import recover_consciousness
from srd.kits import SANDBOX_BY_CLASS, compose_bar
from srd.magic_initiate import (
    FEAT_TO_LIST,
    LIST_TO_LABEL,
    MAGIC_INITIATE_ABILITIES,
    class_spell_ids,
    free_use_key,
    grants_of,
    owned_lists,
    owned_spell_ids,
    set_grants,
    spell_ids_of,
    sync_unit_grants,
    validate_grant,
)
from srd.sheets import squares_from_speed
from srd.species import SPECIES, species_darkvision, species_speed
from srd.spell_access import SPELLS, SUBCLASS_SPELLS, grant_selection
from srd.status import remove_status, sync_status

SPELL_ID = "reincarnate"
REINCARNATE_COST_GP = 1000
REINCARNATE_CAST_ROUNDS = 600  # 1 hour = 600 6-second rounds
REINCARNATE_MAX_DEATH_ROUNDS = 144_000  # 10 days = 10 * 24 * 600 rounds
REINCARNATE_OILS_ITEM_IDS: tuple[str, ...] = (
    "rare_oils_1000gp",
    "item.rare_oils_1000gp",
    "reincarnate_oils",
)
REINCARNATE_DISABLED_REASON = "Reincarnate requires a 1-hour casting time outside combat."

# Spell Descriptions -> Reincarnate (1d10 table), rules/SRD_CC_v5.2.pdf p. 158:
# 1 = Roll again; 2..10 = nine playable Character Origins species.
REINCARNATE_SPECIES_TABLE: dict[int, str] = {
    2: "dragonborn",
    3: "dwarf",
    4: "elf",
    5: "gnome",
    6: "goliath",
    7: "halfling",
    8: "human",
    9: "orc",
    10: "tiefling",
}

NO_REMAINS_TAGS: frozenset[str] = frozenset({
    "disintegrated",
    "no_remains",
    "missing_remains",
    "destroyed_body",
})

ORIGIN_FEAT_LABELS: dict[str, str] = {
    "skilled": "Skilled",
    "alert": "Alert",
    "savage_attacker": "Savage Attacker",
    "magic_initiate_cleric": LIST_TO_LABEL["cleric"],
    "magic_initiate_druid": LIST_TO_LABEL["druid"],
    "magic_initiate_wizard": LIST_TO_LABEL["wizard"],
}

# Auto-discovery exports for TKT-65 / c5_l4_l6_spells loaders
SPELL_LIST_ENTRY: dict[str, Any] = {
    "name": "Reincarnate",
    "level": 5,
    "school": "necromancy",
    "classes": ["druid"],
}
CLASS_LIST_ENTRIES: dict[str, dict[str, Any]] = {SPELL_ID: SPELL_LIST_ENTRY}
EXPLORATION_IDS: tuple[str, ...] = (SPELL_ID,)
ICON_IDS: tuple[str, ...] = (SPELL_ID,)

SPELL_SPEC = SpellSpec(
    id=SPELL_ID,
    name="Reincarnate",
    level=5,
    school="necromancy",
    srd_page=158,
    casting_time="1 hour",
    range_feet=5,
    components="V, S, M",
    material_cost_gp=REINCARNATE_COST_GP,
    material_consumed=True,
    concentration=False,
    duration_rounds=0,
    save_ability=None,
    damage_dice="",
    damage_type="",
    upcast_scaling="",
    exploration_consumer=True,
    combat_mode="exploration_only",
)

ABILITY_DEF_KWARGS: dict[str, Any] = {
    "id": SPELL_ID,
    "label": "Reincarnate",
    "kind": "spell",
    "cost": "action",
    "slot_level": 5,
    "concentration": False,
    "duration_rounds": 0,
    "range_feet": 5,
    "touch": True,
    "max_targets": 1,
    "target_filter": "ally",
    "multi_confirm": False,
    "icon": SPELL_ID,
    "delivery": "heal",
    "requires_los": False,
    "disabled_reason": REINCARNATE_DISABLED_REASON,
    "description": (
        "1 hour (1,000+ GP rare oils, consumed). Touches a dead Humanoid or a piece of one "
        "dead <= 10 days, forms a new adult body (1d10 species table; 1 rerolls), and replaces "
        "only old species traits."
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


def install_abilities(abilities: dict[str, Any], definition: Any = None) -> None:
    abilities[SPELL_ID] = make_ability_def(definition)


# ---------------------------------------------------------------------------
# 1d10 Species Table & Reroll
# ---------------------------------------------------------------------------


def roll_reincarnate_species(rng_or_dice: random.Random | Dice) -> tuple[str, tuple[int, ...]]:
    """Roll 1d10 on the Reincarnate table, rerolling every `1` (SRD 5.2 p. 158)."""
    dice = rng_or_dice if isinstance(rng_or_dice, Dice) else Dice(rng_or_dice)
    rolls: list[int] = []
    for _ in range(1000):
        face = int(dice.roll(1, 10))
        if not 1 <= face <= 10:
            raise ValueError(f"Invalid 1d10 roll for Reincarnate: {face}")
        rolls.append(face)
        if face != 1:
            return REINCARNATE_SPECIES_TABLE[face], tuple(rolls)
    raise RuntimeError("Reincarnate 1d10 rolled 1 one thousand times in a row.")


# ---------------------------------------------------------------------------
# Target Eligibility (Remains, Humanoid, <= 10 Days)
# ---------------------------------------------------------------------------


def _effective_creature_type(target: Unit, record: CharacterRecord | None = None) -> str:
    raw = str(getattr(target, "creature_type", "") or "").strip().lower()
    if "undead" in (getattr(target, "conditions", None) or ()):
        return "undead"
    if raw:
        return raw
    sp = unit_species_id(target) or (str(record.species_id).strip().lower() if record and record.species_id else "")
    if sp in SPECIES or getattr(target, "controller", "") == "player":
        return "humanoid"
    return "unknown"


def validate_reincarnate_target(
    target: Unit | None,
    *,
    elapsed_rounds: int,
    record: CharacterRecord | None = None,
) -> str | None:
    """Return an English rejection reason if `target` cannot be reincarnated, else None.

    Spell Descriptions -> Reincarnate, rules/SRD_CC_v5.2.pdf p. 158:
    - Target must be dead.
    - Must have at least a piece of remains (disintegrated / missing remains fail,
      whereas severed / partial remains succeed because a new body is formed).
    - Target must be a Humanoid (not Undead, Beast, Construct, Fiend, etc.).
    - Dead no longer than 10 days (144,000 rounds, accounting for Gentle Repose).
    """
    if target is None:
        return "Choose a dead Humanoid for Reincarnate."
    if not getattr(target, "dead", False):
        return f"{target.name} is not dead."
    conds = {str(c).strip().lower() for c in (target.conditions or ())}
    remains_state = str((target.spell_modifiers or {}).get("remains_state", "")).strip().lower()
    if (conds & NO_REMAINS_TAGS) or remains_state in NO_REMAINS_TAGS:
        return f"Reincarnate requires {target.name}'s body or at least a piece of its remains."
    ctype = _effective_creature_type(target, record)
    if ctype != "humanoid":
        return f"Reincarnate requires a dead Humanoid ({target.name} is {ctype})."
    if (target.spell_modifiers or {}).get("unwilling_soul") is True:
        return f"{target.name}'s soul is not free or willing to return."
    if target.death_round is not None:
        protected = int((target.feature_uses or {}).get("gentle_repose_protected_rounds", 0))
        dead_rounds = max(0, int(elapsed_rounds) - int(target.death_round) - max(0, protected))
        if dead_rounds > REINCARNATE_MAX_DEATH_ROUNDS:
            return f"{target.name} has been dead for more than 10 days."
    return None


# ---------------------------------------------------------------------------
# Non-species vs Species Trait Accounting
# ---------------------------------------------------------------------------


_SPECIES_USE_KEYS: frozenset[str] = frozenset({
    "breath_weapon",
    "draconic_flight",
    "stonecunning",
    "giant_ancestry",
    "large_form",
    "adrenaline_rush",
    "relentless_endurance",
    "rock_gnome_devices",
    *(species_free_cast_key(sp) for trio in ELVEN_LINEAGE_SPELLS.values() for sp in trio[1:]),
    *(species_free_cast_key(sp) for trio in FIENDISH_LEGACY_SPELLS.values() for sp in trio[1:]),
    species_free_cast_key("speak_with_animals"),
})

_SPECIES_TRANSIENT_CONDITIONS: frozenset[str] = frozenset({
    "draconic_flight",
    "stonecunning",
    "large_form",
})


def _old_species_skill_and_tools(unit: Unit, record: CharacterRecord | None) -> tuple[set[str], set[str]]:
    """Identify proficiencies granted solely by the hero's previous species."""
    old_sp = unit_species_id(unit) or (record.species_id if record else "")
    lc = dict(unit.level_choices or {})
    removed_skills: set[str] = set()
    removed_tools: set[str] = set()

    # Explicitly tracked species skills/tools from an earlier character/reincarnation
    if lc.get("species_skill"):
        removed_skills.add(lc["species_skill"])
    if lc.get("human_skill"):
        removed_skills.add(lc["human_skill"])
    if lc.get("human_skilled_picks"):
        for pick in lc["human_skilled_picks"].split(","):
            pick = pick.strip()
            if pick in SKILL_ABILITY:
                removed_skills.add(pick)
            elif pick in TOOL_ABILITY:
                removed_tools.add(pick)

    if old_sp == "elf":
        keen = lc.get("keen_senses_skill") or (record.keen_senses_skill if record else None)
        if keen:
            removed_skills.add(keen)
    elif old_sp == "human" and not lc.get("human_skill") and record is not None:
        # finalize_character appends "perception" as the default Human Skillful pick
        # after background + class skill picks when not otherwise tracked.
        bg = BACKGROUNDS.get(record.background_id)
        bg_skills = set(bg.skills) if bg else set()
        class_count = CLASS_SKILLS.get(record.class_id, (0, ()))[0]
        non_bg = [s for s in unit.skills if s not in bg_skills and s not in set(unit.lore_skills)]
        if len(non_bg) > class_count and non_bg[-1] in ALL_SKILLS:
            removed_skills.add(non_bg[-1])

    # Never strip a skill guaranteed by the character's background or Lore/Primal choices.
    protected_skills: set[str] = set(unit.lore_skills or ())
    if record is not None and record.background_id in BACKGROUNDS:
        protected_skills.update(BACKGROUNDS[record.background_id].skills)
    if lc.get("primal_knowledge"):
        protected_skills.update(p.strip() for p in lc["primal_knowledge"].split(",") if p.strip())
    removed_skills -= protected_skills

    protected_tools: set[str] = set()
    if record is not None and record.background_id in BACKGROUNDS and BACKGROUNDS[record.background_id].tool:
        protected_tools.add(BACKGROUNDS[record.background_id].tool)
    kit = kit_of_kind(unit.kind, unit.class_kit)
    if kit == "rogue":
        protected_tools.add("thieves_tools")
    elif kit == "druid":
        protected_tools.add("herbalism_kit")
    removed_tools -= protected_tools
    return removed_skills, removed_tools


def _retained_skills_and_tools(unit: Unit, record: CharacterRecord | None) -> tuple[list[str], list[str]]:
    rem_s, rem_t = _old_species_skill_and_tools(unit, record)
    skills = [s for s in unit.skills if s not in rem_s]
    tools = [t for t in unit.tools if t not in rem_t]
    return skills, tools


def _non_species_owned_feats(unit: Unit, record: CharacterRecord | None) -> set[str]:
    feats: set[str] = set()
    origin = unit.origin_feat or (record.origin_feat if record else "")
    if origin:
        feats.add(origin)
    if unit.level_four_feat:
        feats.add(unit.level_four_feat)
    for lv, val in (unit.advancement_feats or {}).items():
        if lv != "4" and val:
            feats.add(val)
    lc = unit.level_choices or {}
    if "lessons_of_the_first_ones" in str(lc.get("warlock_invocations", "")):
        feats.add("alert")
    return feats


def _non_species_magic_initiate_grants(unit: Unit) -> list[MagicInitiateGrant]:
    lc = unit.level_choices or {}
    human_mi_list = lc.get("human_magic_initiate_list", "")
    return [g for g in grants_of(unit) if g.spell_list != human_mi_list]


def _non_species_owned_ability_ids(unit: Unit, record: CharacterRecord | None) -> set[str]:
    """Return all ability/spell IDs owned by class, subclass, discoveries, or non-species feats."""
    kit = kit_of_kind(unit.kind, unit.class_kit)
    owned: set[str] = set()
    if kit in SANDBOX_BY_CLASS:
        loadout = SANDBOX_BY_CLASS[kit]
        owned.update(loadout.always_prepared)
        owned.update(loadout.features)
    sel = unit.spell_selection
    if sel is not None:
        owned.update(class_spell_ids(sel, kit, unit.class_level))
        owned.update(sel.cantrips)
        owned.update(sel.prepared)
        owned.update(sel.warrior_cantrips)
    owned.update(SUBCLASS_SPELLS.get(kit, ()))
    land = str((unit.level_choices or {}).get("circle_land_type", "") or "")
    owned.update(subclass_l4_l6_grants(kit, unit.subclass, unit.class_level, land_type=land))
    owned.update(unit.magical_discoveries or ())
    owned.update(spell_ids_of(_non_species_magic_initiate_grants(unit)))
    if kit == "monk":
        from srd.c5_monk import monk_granted_abilities
        owned.update(monk_granted_abilities(unit.class_level, unit.subclass))
    elif kit == "warlock":
        from srd.c5_warlock import warlock_granted_abilities
        owned.update(warlock_granted_abilities(unit))
    # Any non-species ability currently on granted_abilities (such as L2+ class features,
    # Channel Divinity, Wild Resurgence, Cunning Action, Action Surge, item/scroll grants)
    # that is NOT in the old species active ability set stays preserved!
    old_species_set = set(species_active_abilities(unit)) | set(SPECIES_ABILITY_IDS)
    old_human_mi_list = (unit.level_choices or {}).get("human_magic_initiate_list", "")
    old_human_mi_spells = (
        set(spell_ids_of([g for g in grants_of(unit) if g.spell_list == old_human_mi_list]))
        if old_human_mi_list
        else set()
    )
    for aid in unit.granted_abilities:
        if aid not in old_species_set and aid not in old_human_mi_spells:
            owned.add(aid)
    return owned


def _non_species_resistances(unit: Unit, old_species: str, old_lineage: str) -> list[str]:
    old_sp_res: set[str] = set()
    if old_species == "dragonborn" and old_lineage in DRACONIC_ANCESTRY_DAMAGE:
        old_sp_res.add(DRACONIC_ANCESTRY_DAMAGE[old_lineage])
    elif old_species == "dwarf":
        old_sp_res.add("poison")
    elif old_species == "tiefling" and old_lineage in FIENDISH_LEGACY_RESISTANCE:
        old_sp_res.add("fire" if old_lineage == "infernal" else FIENDISH_LEGACY_RESISTANCE[old_lineage])

    non_sp_sources: set[str] = set()
    lc = unit.level_choices or {}
    if lc.get("elemental_affinity"):
        non_sp_sources.add(lc["elemental_affinity"])
    if lc.get("fiendish_resilience"):
        non_sp_sources.add(lc["fiendish_resilience"])
    if "heroes_feast" in (unit.conditions or ()) or "heroes_feast" in (unit.spell_modifiers or {}):
        non_sp_sources.add("poison")
    if "aura_of_life" in (unit.conditions or ()):
        non_sp_sources.add("necrotic")
    if "protection_from_poison" in (unit.conditions or ()):
        non_sp_sources.add("poison")

    kept: list[str] = []
    for res in unit.damage_resistances:
        if res not in old_sp_res or res in non_sp_sources:
            if res not in kept:
                kept.append(res)
    return kept


# ---------------------------------------------------------------------------
# Required Species Choices & Strict Validation
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class ReincarnateChoiceOption:
    id: str
    label: str


@dataclass(frozen=True, slots=True)
class ReincarnateChoicePrompt:
    key: str
    label: str
    options: tuple[ReincarnateChoiceOption, ...]


@dataclass(frozen=True, slots=True)
class ReincarnateValidatedChoices:
    species_id: str
    size: CreatureSize
    lineage: str | None
    species_spell_ability: str | None
    keen_senses_skill: str | None
    high_elf_cantrip: str | None
    human_skill: str | None
    human_versatile_feat: str | None
    human_skilled_picks: tuple[str, ...]
    human_magic_initiate: MagicInitiateGrant | None


def _wizard_cantrip_options() -> tuple[ReincarnateChoiceOption, ...]:
    rows = [
        ReincarnateChoiceOption(sid, str(meta["name"]))
        for sid, meta in SPELLS.items()
        if int(meta["level"]) == 0 and "wizard" in meta.get("classes", [])
    ]
    rows.sort(key=lambda r: (0 if r.id == "prestidigitation" else 1, r.label))
    return tuple(rows)


def _eligible_keen_senses(retained_skills: list[str]) -> tuple[str, ...]:
    unheld = tuple(s for s in KEEN_SENSES_SKILLS if s not in retained_skills)
    return unheld if unheld else KEEN_SENSES_SKILLS


def _eligible_human_skills(retained_skills: list[str]) -> tuple[str, ...]:
    unheld = tuple(s for s in ALL_SKILLS if s not in retained_skills)
    return unheld if unheld else ALL_SKILLS


def _eligible_human_origin_feats(unit: Unit, record: CharacterRecord | None) -> tuple[str, ...]:
    owned = _non_species_owned_feats(unit, record)
    non_sp_mi_lists = {g.spell_list for g in _non_species_magic_initiate_grants(unit)}
    for feat in owned:
        if feat in FEAT_TO_LIST:
            non_sp_mi_lists.add(FEAT_TO_LIST[feat])
    out: list[str] = ["skilled"]  # Skilled is repeatable & SRD-recommended (p. 86, p. 88).
    for feat in ("alert", "savage_attacker"):
        if feat not in owned:
            out.append(feat)
    for feat, sp_list in FEAT_TO_LIST.items():
        if sp_list not in non_sp_mi_lists:
            out.append(feat)
    return tuple(out)


def _eligible_skilled_pool(retained_skills: list[str], retained_tools: list[str], already_picked: tuple[str, ...]) -> tuple[str, ...]:
    held = set(retained_skills) | set(retained_tools) | set(already_picked)
    pool = [s for s in ALL_SKILLS if s not in held] + [t for t in TOOL_ABILITY if t not in held]
    return tuple(pool)


def _eligible_mi_cantrips(spell_list: str, excluded: set[str], already: tuple[str, ...] = ()) -> tuple[str, ...]:
    taken = excluded | set(already)
    return tuple(
        sorted(
            sid
            for sid, meta in SPELLS.items()
            if int(meta["level"]) == 0 and spell_list in meta.get("classes", []) and sid not in taken
        )
    )


def _eligible_mi_level1(spell_list: str, excluded: set[str]) -> tuple[str, ...]:
    return tuple(
        sorted(
            sid
            for sid, meta in SPELLS.items()
            if int(meta["level"]) == 1 and spell_list in meta.get("classes", []) and sid not in excluded
        )
    )


def _non_species_mi_excluded_spells(unit: Unit) -> set[str]:
    kit = kit_of_kind(unit.kind, unit.class_kit)
    excl: set[str] = set()
    if unit.spell_selection is not None:
        excl.update(class_spell_ids(unit.spell_selection, kit, unit.class_level))
    for grant in _non_species_magic_initiate_grants(unit):
        excl.update(grant.cantrips)
        excl.add(grant.level_1_spell)
    return excl


def next_required_reincarnate_choice(
    species_id: str,
    unit: Unit,
    record: CharacterRecord | None = None,
    choices: Mapping[str, Any] | None = None,
) -> ReincarnateChoicePrompt | None:
    """Return the next backend-driven choice prompt needed for `species_id`, or None when complete."""
    if species_id not in SPECIES:
        raise ValueError(f"Unknown Reincarnate species: {species_id}")
    spec = SPECIES[species_id]
    data = dict(choices or {})
    retained_skills, retained_tools = _retained_skills_and_tools(unit, record)

    # 1. Size choice (Human & Tiefling: Medium or Small; SRD p. 86)
    if len(spec.sizes) > 1 and "size" not in data:
        return ReincarnateChoicePrompt(
            key="size",
            label=f"Choose {spec.name} Size",
            options=tuple(ReincarnateChoiceOption(sz, sz.title()) for sz in spec.sizes),
        )

    # 2. Lineage / Ancestry choice (Dragonborn, Elf, Gnome, Goliath, Tiefling)
    if spec.lineages and "lineage" not in data:
        return ReincarnateChoicePrompt(
            key="lineage",
            label=f"Choose {spec.name} Lineage",
            options=tuple(ReincarnateChoiceOption(item.id, item.name) for item in spec.lineages),
        )
    if spec.ancestries and "lineage" not in data:
        return ReincarnateChoicePrompt(
            key="lineage",
            label=f"Choose {spec.ancestry_label}",
            options=tuple(ReincarnateChoiceOption(aid, aname) for aid, aname in spec.ancestries),
        )

    # 3. Innate spellcasting ability (Elf, Gnome, Tiefling: INT, WIS, CHA)
    if species_id in {"elf", "gnome", "tiefling"} and "species_spell_ability" not in data:
        return ReincarnateChoicePrompt(
            key="species_spell_ability",
            label=f"Choose {spec.name} Spellcasting Ability",
            options=tuple(ReincarnateChoiceOption(ab, ab.title()) for ab in SPECIES_SPELL_ABILITIES),
        )

    # 4. Elf Keen Senses skill (Insight, Perception, or Survival; SRD p. 85)
    if species_id == "elf" and "keen_senses_skill" not in data:
        opts = _eligible_keen_senses(retained_skills)
        return ReincarnateChoicePrompt(
            key="keen_senses_skill",
            label="Choose Elf Keen Senses Skill",
            options=tuple(ReincarnateChoiceOption(sk, sk.replace("_", " ").title()) for sk in opts),
        )

    # 5. Human Skillful (+1 skill) & Versatile (+1 Origin feat) (SRD p. 86)
    if species_id == "human":
        if "human_skill" not in data:
            opts = _eligible_human_skills(retained_skills)
            return ReincarnateChoicePrompt(
                key="human_skill",
                label="Choose Human Skillful Proficiency",
                options=tuple(ReincarnateChoiceOption(sk, sk.replace("_", " ").title()) for sk in opts),
            )
        after_human_skill = [*retained_skills, str(data["human_skill"])]
        if "human_versatile_feat" not in data:
            feats = _eligible_human_origin_feats(unit, record)
            return ReincarnateChoicePrompt(
                key="human_versatile_feat",
                label="Choose Human Versatile Origin Feat",
                options=tuple(ReincarnateChoiceOption(f, ORIGIN_FEAT_LABELS[f]) for f in feats),
            )
        vfeat = str(data["human_versatile_feat"])
        if vfeat == "skilled" and "human_skilled_picks" not in data:
            picked_so_far: list[str] = []
            for idx in (1, 2, 3):
                k = f"human_skilled_pick_{idx}"
                if k not in data:
                    pool = _eligible_skilled_pool(after_human_skill, retained_tools, tuple(picked_so_far))
                    return ReincarnateChoicePrompt(
                        key=k,
                        label=f"Choose Skilled Proficiency ({idx}/3)",
                        options=tuple(ReincarnateChoiceOption(p, p.replace("_", " ").title()) for p in pool),
                    )
                picked_so_far.append(str(data[k]))
        elif vfeat in FEAT_TO_LIST and "human_magic_initiate" not in data:
            sp_list = FEAT_TO_LIST[vfeat]
            excl = _non_species_mi_excluded_spells(unit)
            if "human_mi_ability" not in data:
                return ReincarnateChoicePrompt(
                    key="human_mi_ability",
                    label=f"Choose {ORIGIN_FEAT_LABELS[vfeat]} Spellcasting Ability",
                    options=tuple(ReincarnateChoiceOption(ab, ab.title()) for ab in MAGIC_INITIATE_ABILITIES),
                )
            if "human_mi_cantrip_1" not in data:
                c1_opts = _eligible_mi_cantrips(sp_list, excl)
                return ReincarnateChoicePrompt(
                    key="human_mi_cantrip_1",
                    label=f"Choose {ORIGIN_FEAT_LABELS[vfeat]} Cantrip (1/2)",
                    options=tuple(ReincarnateChoiceOption(s, str(SPELLS[s]["name"])) for s in c1_opts),
                )
            c1 = str(data["human_mi_cantrip_1"])
            if "human_mi_cantrip_2" not in data:
                c2_opts = _eligible_mi_cantrips(sp_list, excl, (c1,))
                return ReincarnateChoicePrompt(
                    key="human_mi_cantrip_2",
                    label=f"Choose {ORIGIN_FEAT_LABELS[vfeat]} Cantrip (2/2)",
                    options=tuple(ReincarnateChoiceOption(s, str(SPELLS[s]["name"])) for s in c2_opts),
                )
            if "human_mi_spell_1" not in data:
                l1_opts = _eligible_mi_level1(sp_list, excl)
                return ReincarnateChoicePrompt(
                    key="human_mi_spell_1",
                    label=f"Choose {ORIGIN_FEAT_LABELS[vfeat]} Level 1 Spell",
                    options=tuple(ReincarnateChoiceOption(s, str(SPELLS[s]["name"])) for s in l1_opts),
                )

    return None


_ALLOWED_CHOICE_KEYS: frozenset[str] = frozenset({
    "size",
    "lineage",
    "species_spell_ability",
    "keen_senses_skill",
    "high_elf_cantrip",
    "human_skill",
    "human_versatile_feat",
    "human_skilled_picks",
    "human_skilled_pick_1",
    "human_skilled_pick_2",
    "human_skilled_pick_3",
    "human_magic_initiate",
    "human_mi_ability",
    "human_mi_cantrip_1",
    "human_mi_cantrip_2",
    "human_mi_spell_1",
})


def validate_reincarnate_choices(
    species_id: str,
    unit: Unit,
    record: CharacterRecord | None = None,
    choices: Mapping[str, Any] | None = None,
) -> ReincarnateValidatedChoices:
    """Strictly validate all required choices for `species_id` before any mutation."""
    if species_id not in SPECIES:
        raise ValueError(f"Unknown Reincarnate species: {species_id}")
    spec = SPECIES[species_id]
    data = dict(choices or {})
    unknown_keys = set(data) - _ALLOWED_CHOICE_KEYS
    if unknown_keys:
        raise ValueError(f"Unknown Reincarnate choice key(s): {', '.join(sorted(unknown_keys))}")

    retained_skills, retained_tools = _retained_skills_and_tools(unit, record)

    # 1. Size
    if len(spec.sizes) > 1:
        if "size" not in data:
            raise ValueError(f"{spec.name} requires choosing a size ({', '.join(spec.sizes)}).")
        size_raw = str(data["size"]).strip().lower()
        if size_raw not in spec.sizes:
            raise ValueError(f"{spec.name} cannot be size {data['size']!r}.")
        size: CreatureSize = size_raw  # type: ignore[assignment]
    else:
        fixed_size = spec.sizes[0]
        if "size" in data and data["size"] is not None and str(data["size"]).strip().lower() != fixed_size:
            raise ValueError(f"{spec.name} is always size {fixed_size}.")
        size = fixed_size

    # 2. Lineage / Ancestry
    lineage: str | None = None
    if spec.lineages:
        allowed_lin = {item.id for item in spec.lineages}
        lin_raw = str(data.get("lineage", "") or "").strip().lower()
        if lin_raw not in allowed_lin:
            raise ValueError(f"{spec.name} requires a valid lineage ({', '.join(sorted(allowed_lin))}).")
        lineage = lin_raw
    elif spec.ancestries:
        allowed_anc = {aid for aid, _ in spec.ancestries}
        anc_raw = str(data.get("lineage", "") or "").strip().lower()
        if anc_raw not in allowed_anc:
            raise ValueError(f"{spec.name} requires a valid {spec.ancestry_label}.")
        lineage = anc_raw
    elif data.get("lineage") not in (None, ""):
        raise ValueError(f"{spec.name} does not use a lineage or ancestry choice.")

    # 3. Species spellcasting ability
    spell_ab: str | None = None
    if species_id in {"elf", "gnome", "tiefling"}:
        ab_raw = str(data.get("species_spell_ability", "") or "").strip().lower()
        if ab_raw not in SPECIES_SPELL_ABILITIES:
            raise ValueError(f"{spec.name} requires choosing intelligence, wisdom, or charisma.")
        spell_ab = ab_raw
    elif data.get("species_spell_ability") not in (None, ""):
        raise ValueError(f"{spec.name} has no innate species spellcasting ability choice.")

    # 4. Elf Keen Senses & High Elf cantrip
    keen_skill: str | None = None
    high_elf_cantrip: str | None = None
    if species_id == "elf":
        allowed_keen = _eligible_keen_senses(retained_skills)
        keen_raw = str(data.get("keen_senses_skill", "") or "").strip().lower()
        if keen_raw not in KEEN_SENSES_SKILLS:
            raise ValueError("Elf Keen Senses requires insight, perception, or survival.")
        if keen_raw not in allowed_keen:
            raise ValueError(f"{unit.name} is already proficient in {keen_raw}; choose {', '.join(allowed_keen)}.")
        keen_skill = keen_raw
        if lineage == "high_elf":
            raw_cantrip = data.get("high_elf_cantrip")
            if raw_cantrip in (None, ""):
                high_elf_cantrip = "prestidigitation"
            else:
                cid = str(raw_cantrip).strip().lower()
                meta = SPELLS.get(cid)
                if meta is None or int(meta["level"]) != 0 or "wizard" not in meta.get("classes", []):
                    raise ValueError(f"High Elf cantrip must be a Wizard cantrip, got {raw_cantrip!r}.")
                high_elf_cantrip = cid
        elif data.get("high_elf_cantrip") not in (None, ""):
            raise ValueError("Only a High Elf chooses a Wizard cantrip.")
    else:
        if data.get("keen_senses_skill") not in (None, ""):
            raise ValueError("Only an Elf chooses a Keen Senses skill.")
        if data.get("high_elf_cantrip") not in (None, ""):
            raise ValueError("Only a High Elf chooses a Wizard cantrip.")

    # 5. Human Skillful & Versatile
    human_skill: str | None = None
    human_feat: str | None = None
    skilled_picks: tuple[str, ...] = ()
    human_mi: MagicInitiateGrant | None = None
    if species_id == "human":
        allowed_hskills = _eligible_human_skills(retained_skills)
        hs_raw = str(data.get("human_skill", "") or "").strip().lower()
        if hs_raw not in ALL_SKILLS:
            raise ValueError("Human Skillful requires choosing one valid skill proficiency.")
        if hs_raw not in allowed_hskills:
            raise ValueError(f"{unit.name} is already proficient in {hs_raw}; choose an unlearned skill.")
        human_skill = hs_raw
        after_hskill = [*retained_skills, human_skill]

        allowed_feats = _eligible_human_origin_feats(unit, record)
        vf_raw = str(data.get("human_versatile_feat", "") or "").strip().lower()
        if vf_raw not in ORIGIN_FEAT_LABELS:
            raise ValueError("Human Versatile requires choosing a valid Origin feat.")
        if vf_raw not in allowed_feats:
            raise ValueError(f"{ORIGIN_FEAT_LABELS[vf_raw]} is already owned and cannot be taken twice.")
        human_feat = vf_raw

        if human_feat == "skilled":
            raw_picks = data.get("human_skilled_picks")
            if raw_picks is None:
                step_picks = [data.get(f"human_skilled_pick_{i}") for i in (1, 2, 3)]
                if any(p is None for p in step_picks):
                    raise ValueError("Skilled requires 3 distinct skill or tool proficiencies.")
                picks_list = [str(p).strip().lower() for p in step_picks]
            elif isinstance(raw_picks, str):
                picks_list = [p.strip().lower() for p in raw_picks.split(",") if p.strip()]
            else:
                picks_list = [str(p).strip().lower() for p in raw_picks]
            if len(picks_list) != 3 or len(set(picks_list)) != 3:
                raise ValueError("Skilled requires 3 distinct skill or tool proficiencies.")
            held = set(after_hskill) | set(retained_tools)
            for p in picks_list:
                if p not in SKILL_ABILITY and p not in TOOL_ABILITY:
                    raise ValueError(f"Unknown skill or tool for Skilled: {p!r}.")
                if p in held:
                    raise ValueError(f"{unit.name} already has proficiency in {p}.")
            skilled_picks = tuple(picks_list)
        elif any(k in data for k in ("human_skilled_picks", "human_skilled_pick_1", "human_skilled_pick_2", "human_skilled_pick_3")):
            raise ValueError("Skilled proficiencies only apply when Human Versatile selects Skilled.")

        if human_feat in FEAT_TO_LIST:
            sp_list = FEAT_TO_LIST[human_feat]
            excl = _non_species_mi_excluded_spells(unit)
            raw_mi = data.get("human_magic_initiate")
            if raw_mi is not None:
                candidate = (
                    raw_mi
                    if isinstance(raw_mi, MagicInitiateGrant)
                    else MagicInitiateGrant.model_validate(raw_mi)
                )
            else:
                ab = data.get("human_mi_ability")
                c1 = data.get("human_mi_cantrip_1")
                c2 = data.get("human_mi_cantrip_2")
                s1 = data.get("human_mi_spell_1")
                if not all((ab, c1, c2, s1)):
                    raise ValueError(f"{ORIGIN_FEAT_LABELS[human_feat]} requires ability, 2 cantrips, and 1 level-1 spell.")
                candidate = MagicInitiateGrant(
                    spell_list=sp_list,  # type: ignore[arg-type]
                    ability=str(ab).strip().lower(),  # type: ignore[arg-type]
                    cantrips=[str(c1).strip().lower(), str(c2).strip().lower()],
                    level_1_spell=str(s1).strip().lower(),
                )
            if candidate.spell_list != sp_list:
                raise ValueError(f"Expected {ORIGIN_FEAT_LABELS[human_feat]} grant for list {sp_list!r}.")
            human_mi = validate_grant(candidate, excluded=excl)
        elif any(k in data for k in ("human_magic_initiate", "human_mi_ability", "human_mi_cantrip_1", "human_mi_cantrip_2", "human_mi_spell_1")):
            raise ValueError("Magic Initiate choices only apply when Human Versatile selects Magic Initiate.")
    else:
        human_only = {
            "human_skill",
            "human_versatile_feat",
            "human_skilled_picks",
            "human_skilled_pick_1",
            "human_skilled_pick_2",
            "human_skilled_pick_3",
            "human_magic_initiate",
            "human_mi_ability",
            "human_mi_cantrip_1",
            "human_mi_cantrip_2",
            "human_mi_spell_1",
        }
        if any(data.get(k) not in (None, "") for k in human_only):
            raise ValueError("Human Skillful and Versatile choices apply only to Human reincarnation.")

    return ReincarnateValidatedChoices(
        species_id=species_id,
        size=size,
        lineage=lineage,
        species_spell_ability=spell_ab,
        keen_senses_skill=keen_skill,
        high_elf_cantrip=high_elf_cantrip,
        human_skill=human_skill,
        human_versatile_feat=human_feat,
        human_skilled_picks=skilled_picks,
        human_magic_initiate=human_mi,
    )


# ---------------------------------------------------------------------------
# Surgical Species Replacement & Revival (AC2)
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class ReincarnateOutcome:
    hero_id: str
    hero_name: str
    old_species_id: str
    old_lineage: str
    new_species_id: str
    new_lineage: str | None
    new_size: CreatureSize
    hp_max_before: int
    hp_max_after: int
    removed_abilities: tuple[str, ...]
    added_abilities: tuple[str, ...]


def apply_reincarnate_species(
    unit: Unit,
    record: CharacterRecord | None = None,
    *,
    new_species_id: str,
    choices: Mapping[str, Any] | None = None,
) -> ReincarnateOutcome:
    """Replace ONLY old species traits with `new_species_id` and revive `unit` in its new body.

    Validates all choices before any mutation so an invalid choice leaves both
    `unit` and `record` completely untouched.
    """
    validated = validate_reincarnate_choices(new_species_id, unit, record, choices)

    old_species = unit_species_id(unit) or (record.species_id if record else "")
    old_lineage = unit_species_lineage(unit) or ((record.lineage or "") if record else "")
    hp_max_before = int(unit.hp_max)
    abilities_before = tuple(unit.granted_abilities)

    # 1. Recompute base HP maximum cleanly: restore any pre-death HP-max drain on
    #    the newly formed body and apply only the Dwarven Toughness (+1/level) delta.
    unreduced_hp_max = max(1, int(unit.hp_max) + max(0, int(unit.hp_max_reduction)))
    old_tough = (SPECIES[old_species].toughness_hp if old_species in SPECIES else 0) * max(1, int(unit.class_level))
    new_tough = SPECIES[validated.species_id].toughness_hp * max(1, int(unit.class_level))
    new_hp_max = max(1, unreduced_hp_max + (new_tough - old_tough))

    # 2. Strip old species skills, tools, feats, Magic Initiate grant, abilities, uses & resistances.
    retained_skills, retained_tools = _retained_skills_and_tools(unit, record)
    non_sp_abilities = _non_species_owned_ability_ids(unit, record)
    non_sp_mi_grants = _non_species_magic_initiate_grants(unit)
    retained_resistances = _non_species_resistances(unit, old_species, old_lineage)

    old_lc = dict(unit.level_choices or {})
    old_human_mi_list = old_lc.get("human_magic_initiate_list", "")
    if old_human_mi_list:
        unit.feature_uses.pop(free_use_key(old_human_mi_list), None)
    for k in _SPECIES_USE_KEYS:
        unit.feature_uses.pop(k, None)
    if old_species == "human" and validated.species_id != "human":
        unit.feature_uses.pop("heroic_inspiration", None)

    for cond in _SPECIES_TRANSIENT_CONDITIONS:
        remove_status(unit, spell=cond)
        unit.timed_conditions.pop(cond, None)
    unit.conditions = [c for c in unit.conditions if c not in _SPECIES_TRANSIENT_CONDITIONS]
    unit.spell_modifiers.pop(SPECIES_META_KEY, None)

    # Clean species keys from level_choices while preserving every class/feat choice.
    for sp_key in (
        "species_id",
        "species_lineage",
        "species_spell_ability",
        "keen_senses_skill",
        "high_elf_cantrip",
        "species_skill",
        "human_skill",
        "human_versatile_feat",
        "human_skilled_picks",
        "human_magic_initiate_list",
    ):
        old_lc.pop(sp_key, None)

    # 3. Install new species metadata and choices.
    old_lc["species_id"] = validated.species_id
    if validated.lineage:
        old_lc["species_lineage"] = validated.lineage
    if validated.species_spell_ability:
        old_lc["species_spell_ability"] = validated.species_spell_ability
    if validated.keen_senses_skill:
        old_lc["keen_senses_skill"] = validated.keen_senses_skill
        old_lc["species_skill"] = validated.keen_senses_skill
    if validated.high_elf_cantrip:
        old_lc["high_elf_cantrip"] = validated.high_elf_cantrip
    if validated.human_skill:
        old_lc["human_skill"] = validated.human_skill
        old_lc["species_skill"] = validated.human_skill
    if validated.human_versatile_feat:
        old_lc["human_versatile_feat"] = validated.human_versatile_feat
    if validated.human_skilled_picks:
        old_lc["human_skilled_picks"] = ",".join(validated.human_skilled_picks)

    new_mi_grants = list(non_sp_mi_grants)
    if validated.human_magic_initiate is not None:
        old_lc["human_magic_initiate_list"] = validated.human_magic_initiate.spell_list
        new_mi_grants.append(validated.human_magic_initiate)

    unit.level_choices = old_lc

    # Update skills, tools, and preserve valid Rogue Expertise (drop expertise only if its underlying skill was a lost species-only skill).
    new_skills = list(retained_skills)
    new_tools = list(retained_tools)
    if validated.keen_senses_skill and validated.keen_senses_skill not in new_skills:
        new_skills.append(validated.keen_senses_skill)
    if validated.human_skill and validated.human_skill not in new_skills:
        new_skills.append(validated.human_skill)
    for pick in validated.human_skilled_picks:
        if pick in SKILL_ABILITY and pick not in new_skills:
            new_skills.append(pick)
        elif pick in TOOL_ABILITY and pick not in new_tools:
            new_tools.append(pick)
    unit.skills = list(dict.fromkeys(new_skills))
    unit.tools = list(dict.fromkeys(new_tools))
    unit.expertise_skills = [sk for sk in unit.expertise_skills if sk in unit.skills]

    # Update size, base speed, darkvision, sleep immunity, save advantages, resistances.
    unit.size = validated.size
    unit.speed_feet = species_speed(validated.species_id, validated.lineage)
    squares = squares_from_speed(unit.speed_feet)
    unit.movement_max = squares
    unit.movement_remaining = squares
    unit.darkvision_feet = species_darkvision(validated.species_id, validated.lineage)
    unit.sleeps = validated.species_id != "elf"
    unit.save_advantages = list({
        "elf": ["charmed"],
        "dwarf": ["poisoned"],
        "gnome": ["INT", "WIS", "CHA"],
        "halfling": ["frightened"],
    }.get(validated.species_id, []))
    unit.damage_resistances = retained_resistances

    # Rebuild granted_abilities from preserved non-species abilities + new Magic Initiate + new species abilities.
    unit.granted_abilities = [aid for aid in abilities_before if aid in non_sp_abilities]
    for aid in sorted(non_sp_abilities):
        if aid not in unit.granted_abilities:
            # Keep deterministic order for any class/selection grants not yet on bar.
            pass
    set_grants(unit, new_mi_grants)
    grant_selection(unit)
    sync_unit_grants(unit, initialize_free=False)
    if validated.human_magic_initiate is not None:
        unit.feature_uses[free_use_key(validated.human_magic_initiate.spell_list)] = 1

    # Revive the hero in the newly formed body BEFORE sync_species_traits initializes uses.
    unit.dead = False
    unit.death_round = None
    unit.death_cause = "unknown"
    unit.hp_max_reduction = 0
    unit.hp_max = new_hp_max
    unit.hp = new_hp_max
    remove_status(unit, spell="zero_hp")
    remove_status(unit, spell="gentle_repose")
    remove_status(unit, condition="poisoned")
    unit.conditions = [c for c in unit.conditions if c not in {"poisoned", "dead", "zero_hp", "gentle_repose"}]
    unit.feature_uses.pop("gentle_repose_protected_rounds", None)
    recover_consciousness(unit)
    sync_status(unit)

    sync_species_traits(unit, initialize_uses=True)
    if validated.species_id == "human":
        unit.feature_uses["heroic_inspiration"] = 1

    # Sync CharacterRecord & armor/speed coupling when a durable record is present.
    if record is not None:
        record.species_id = validated.species_id
        record.lineage = validated.lineage
        record.size = validated.size
        record.keen_senses_skill = validated.keen_senses_skill if validated.species_id == "elf" else None
        if record.class_id in {"wizard", "sorcerer"} and record.kind in {"mage", "elf_mage"} and not record.art_prompt:
            new_kind = "elf_mage" if validated.species_id == "elf" else "mage"
            record.kind = new_kind  # type: ignore[assignment]
            unit.kind = new_kind  # type: ignore[assignment]
        from srd.w7_equipment import sync_unit_armor_state
        sync_unit_armor_state(record, unit, reset_movement=True)
        kit = kit_of_kind(unit.kind, unit.class_kit)
        if kit == "monk":
            from srd.c5_monk import apply_monk_martial_arts_to_unit
            apply_monk_martial_arts_to_unit(unit)
        record.hp_max = unit.hp_max
        record.hp = unit.hp
        record.hp_max_reduction = 0
        record.skills = list(unit.skills)
        record.tools = list(unit.tools)
        record.expertise_skills = list(unit.expertise_skills)
        record.granted_abilities = list(unit.granted_abilities)
        record.level_choices = dict(unit.level_choices)
        record.magic_initiate = grants_of(unit)

    after_set = set(unit.granted_abilities)
    before_set = set(abilities_before)
    removed = tuple(a for a in abilities_before if a not in after_set)
    added = tuple(a for a in unit.granted_abilities if a not in before_set)
    return ReincarnateOutcome(
        hero_id=unit.id,
        hero_name=unit.name,
        old_species_id=old_species,
        old_lineage=old_lineage,
        new_species_id=validated.species_id,
        new_lineage=validated.lineage,
        new_size=validated.size,
        hp_max_before=hp_max_before,
        hp_max_after=unit.hp_max,
        removed_abilities=removed,
        added_abilities=added,
    )
