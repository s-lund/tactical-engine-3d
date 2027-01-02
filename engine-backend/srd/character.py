"""Build and spawn player-authored L1 heroes. rules/SRD_CC_v5.2.pdf.

Visualizer is a form. This module validates drafts, writes CharacterRecord
fields, and turns a record into a Unit without a second combat fork.

This work includes material from the System Reference Document 5.2.1
(“SRD 5.2.1”) by Wizards of the Coast LLC. See repo-root NOTICE.
"""

from __future__ import annotations

from uuid import uuid4

from models import (
    AbilityName,
    BackgroundAsi,
    CharacterDraft,
    CharacterOptions,
    CharacterRecord,
    ClassCatalog,
    CatalogChoice,
    EquippedGear,
    Facing,
    ItemStack,
    SpeciesCatalog,
    SpellSelection,
    BackgroundCatalog,
    Unit,
    UnitKind,
    Vec3,
)
from srd.abilities import ABILITIES
from srd.backgrounds import BACKGROUNDS
from srd.checks import KEEN_SENSES_SKILLS
from srd.classes import ALL_SKILLS, CLASS_SKILLS, PACKAGES
from srd.dice import ability_modifier
from srd.equipment import (
    ARMOR,
    CLASS_PACKAGES,
    ClassPackageDef,
    ITEM_NAMES,
    WEAPONS,
    WeaponDef,
    class_package,
)

# Starting gear packages for Monk & Warlock (SRD 5.2 pp. 49, 70), kept outside
# hash-frozen srd/equipment.py so all historical Blackmarsh freezes remain intact.
EXTRA_CLASS_PACKAGES: dict[str, tuple[ClassPackageDef, ...]] = {
    "monk": (
        ClassPackageDef(
            id="A",
            armor=None,
            shield=False,
            weapon="spear",
            gold_gp=11,
            extras=("dagger", "dagger", "dagger", "dagger", "dagger", "explorers_pack"),
        ),
        ClassPackageDef(id="B", armor=None, shield=False, weapon="spear", gold_gp=50),
    ),
    "warlock": (
        ClassPackageDef(
            id="A",
            armor="leather",
            shield=False,
            weapon="quarterstaff",
            gold_gp=15,
            extras=("dagger", "dagger", "arcane_focus", "scholars_pack"),
        ),
        ClassPackageDef(id="B", armor=None, shield=False, weapon="quarterstaff", gold_gp=100),
    ),
}


def _packages_for_class(class_id: str) -> tuple[ClassPackageDef, ...]:
    if class_id in CLASS_PACKAGES:
        return CLASS_PACKAGES[class_id]
    return EXTRA_CLASS_PACKAGES.get(class_id, ())


def _class_package(class_id: str, package_id: str) -> ClassPackageDef | None:
    found = class_package(class_id, package_id)
    if found is not None:
        return found
    for pkg in EXTRA_CLASS_PACKAGES.get(class_id, ()):
        if pkg.id == package_id:
            return pkg
    return None
from srd.kits import CLASS_SPECS, SANDBOX_BY_CLASS, compose_bar
from srd.sheets import apply_sheet, squares_from_speed
from character_art import resolve_appearance, resolve_portrait
from srd.species import SPECIES, species_speed
from srd.spell_access import eligible, grant_selection, limits, recommended, validate

ABILITY_ORDER: tuple[AbilityName, ...] = (
    "strength",
    "dexterity",
    "constitution",
    "intelligence",
    "wisdom",
    "charisma",
)

STANDARD_ARRAY = (15, 14, 13, 12, 10, 8)
POINT_BUY_POINTS = 27
POINT_BUY_COSTS: dict[int, int] = {
    8: 0,
    9: 1,
    10: 2,
    11: 3,
    12: 4,
    13: 5,
    14: 7,
    15: 9,
}

# Combatant reuse until sprite commission. class_kit still names the class.
CLASS_KIND: dict[str, UnitKind] = {
    "fighter": "fighter",
    "wizard": "mage",
    "cleric": "cleric",
    "rogue": "elf_rogue",
    "paladin": "dwarf_paladin",
    "ranger": "ranger",
    "barbarian": "barbarian",
    "monk": "monk",
    "bard": "bard",
    "sorcerer": "sorcerer",
    "warlock": "mage",
    "druid": "woodland_druid",
}

COMBAT_CLASSES = frozenset(SANDBOX_BY_CLASS)

STANDARD_LANGUAGES: tuple[str, ...] = (
    "common",
    "common_sign_language",
    "draconic",
    "dwarvish",
    "elvish",
    "giant",
    "gnomish",
    "goblin",
    "halfling",
    "orc",
)

UNWIRED_REASON: dict[str, str] = {}


def suggest_kind(species_id: str, class_id: str) -> UnitKind:
    # Commissioned elf caster appearance; class_kit still owns wizard/sorcerer mechanics.
    if species_id == "elf" and class_id in {"wizard", "sorcerer"}:
        return "elf_mage"
    return CLASS_KIND.get(class_id, "fighter")


def class_array_scores(class_id: str) -> dict[str, int]:
    pkg = PACKAGES[class_id]
    return dict(zip(ABILITY_ORDER, pkg.standard_array, strict=True))


def apply_background_asi(
    scores: dict[str, int], background_id: str, asi: BackgroundAsi
) -> dict[str, int]:
    bg = BACKGROUNDS[background_id]
    allowed = set(bg.abilities)
    next_scores = dict(scores)
    if asi.mode == "plus1_all":
        for key in bg.abilities:
            next_scores[key] = min(20, next_scores[key] + 1)
        return next_scores
    if asi.plus2 not in allowed or asi.plus1 not in allowed:
        raise ValueError("Background ability increases must use that background's three scores.")
    if asi.plus2 == asi.plus1:
        raise ValueError("The +2 and +1 increases must go to different abilities.")
    next_scores[asi.plus2] = min(20, next_scores[asi.plus2] + 2)
    next_scores[asi.plus1] = min(20, next_scores[asi.plus1] + 1)
    return next_scores


def resolve_scores(draft: CharacterDraft) -> dict[str, int]:
    if draft.class_id not in PACKAGES:
        raise ValueError(f"Unknown class: {draft.class_id}")
    if draft.score_method == "class_array":
        base = class_array_scores(draft.class_id)
    elif draft.score_method == "standard":
        raw = draft.scores or {}
        values = [raw.get(key) for key in ABILITY_ORDER]
        if sorted(int(v) for v in values if v is not None) != sorted(STANDARD_ARRAY):
            raise ValueError("Standard Array is 15, 14, 13, 12, 10, 8 assigned once each.")
        base = {key: int(raw[key]) for key in ABILITY_ORDER}
    elif draft.score_method == "point_buy":
        raw = draft.scores or {}
        spent = 0
        base = {}
        for key in ABILITY_ORDER:
            score = int(raw.get(key, 8))
            if score not in POINT_BUY_COSTS:
                raise ValueError("Point Buy scores must be 8–15 before background increases.")
            spent += POINT_BUY_COSTS[score]
            base[key] = score
        if spent != POINT_BUY_POINTS:
            raise ValueError(f"Point Buy must spend exactly {POINT_BUY_POINTS} points.")
    else:
        raise ValueError("Unknown score method")
    return apply_background_asi(base, draft.background_id, draft.background_asi)


def default_asi(background_id: str) -> BackgroundAsi:
    bg = BACKGROUNDS[background_id]
    return BackgroundAsi(mode="plus2_plus1", plus2=bg.abilities[0], plus1=bg.abilities[1])


def hit_points(class_id: str, constitution: int, species_id: str) -> int:
    pkg = PACKAGES[class_id]
    tough = SPECIES[species_id].toughness_hp
    return pkg.hit_die + ability_modifier(constitution) + tough


def _validate_species(draft: CharacterDraft) -> None:
    spec = SPECIES.get(draft.species_id)
    if spec is None:
        raise ValueError(f"Unknown species: {draft.species_id}")
    if draft.size not in spec.sizes:
        raise ValueError(f"{spec.name} cannot be size {draft.size}.")
    if spec.lineages:
        allowed = {item.id for item in spec.lineages}
        if not draft.lineage or draft.lineage not in allowed:
            raise ValueError(f"{spec.name} requires a lineage.")
    elif spec.ancestries:
        allowed = {item[0] for item in spec.ancestries}
        if not draft.lineage or draft.lineage not in allowed:
            raise ValueError(f"{spec.name} requires {spec.ancestry_label}.")
    elif draft.lineage:
        raise ValueError(f"{spec.name} has no lineage.")


def _validate_class_choices(draft: CharacterDraft) -> None:
    if draft.class_id not in COMBAT_CLASSES:
        raise ValueError(
            f"{PACKAGES[draft.class_id].name} has no combat kit yet."
        )
    spec = CLASS_SPECS[draft.class_id]
    loadout = SANDBOX_BY_CLASS[draft.class_id]
    if draft.fighting_style:
        if spec.fighting_style_level is None:
            raise ValueError("This class has no Fighting Style.")
        allowed = spec.fighting_styles_live + spec.fighting_style_extras
        if draft.fighting_style not in allowed:
            raise ValueError(
                UNWIRED_REASON.get(
                    draft.fighting_style,
                    "That Fighting Style is not live.",
                )
            )
    if draft.divine_order and draft.divine_order not in spec.divine_orders:
        raise ValueError("Unknown Divine Order.")
    if draft.primal_order and draft.primal_order not in spec.primal_orders:
        raise ValueError("Unknown Primal Order.")
    if draft.subclass:
        raise ValueError("Subclasses start at level 3 in this PDF.")
    if draft.granted_abilities:
        raise ValueError("Choose spells through cantrips, preparation, and spellbook; direct grants are demo-only.")
    _selected_spells(draft)


def _selected_spells(draft: CharacterDraft) -> SpellSelection:
    defaults = recommended(draft.class_id, divine_order=draft.divine_order,
                           primal_order=draft.primal_order)
    # Older clients omit all choices. Their recommended selection is persisted,
    # never interpreted as a demo. Explicit partial lists must validate in full.
    choice = defaults
    if draft.cantrips or draft.prepared or draft.spellbook:
        book = draft.spellbook
        if draft.class_id == 'wizard' and not book:
            book = recommended(draft.class_id, previous=SpellSelection(
                cantrips=draft.cantrips, prepared=draft.prepared)).spellbook
        choice = SpellSelection(cantrips=draft.cantrips, prepared=draft.prepared, spellbook=book)
    return validate(draft.class_id, 1, choice, divine_order=draft.divine_order,
                    primal_order=draft.primal_order)


def default_skills(
    class_id: str,
    background_id: str,
    species_id: str,
    *,
    keen_senses_skill: str | None = None,
) -> list[str]:
    bg = BACKGROUNDS[background_id]
    count, allowed = CLASS_SKILLS[class_id]
    picks = [skill for skill in allowed if skill not in bg.skills][:count]
    skills = list(bg.skills) + picks
    if species_id == "human" and "perception" not in skills:
        skills.append("perception")
    if species_id == "elf":
        keen = keen_senses_skill or "perception"
        if keen not in skills:
            skills.append(keen)
    return skills


def default_expertise(class_id: str, skills: list[str]) -> list[str]:
    """Classes → Rogue → Level 1: Expertise. Sleight of Hand and Stealth recommended."""
    if class_id != "rogue":
        return []
    preferred = [skill for skill in ("stealth", "sleight_of_hand") if skill in skills]
    rest = [skill for skill in skills if skill not in preferred]
    picked = (preferred + rest)[:2]
    return picked


def default_tools(background_id: str) -> list[str]:
    tool = BACKGROUNDS[background_id].tool
    return [tool] if tool else []


def _validate_skills(draft: CharacterDraft) -> None:
    bg = BACKGROUNDS[draft.background_id]
    count, allowed = CLASS_SKILLS[draft.class_id]
    skills = list(dict.fromkeys(draft.skills))
    if any(skill not in ALL_SKILLS for skill in skills):
        raise ValueError("Unknown skill.")
    for required in bg.skills:
        if required not in skills:
            raise ValueError(f"Background requires proficiency in {required}.")
    keen = draft.keen_senses_skill or "perception"
    if draft.species_id == "elf":
        if keen not in KEEN_SENSES_SKILLS:
            raise ValueError("Keen Senses is Insight, Perception, or Survival.")
        if keen not in skills:
            raise ValueError("Elf Keen Senses requires that skill.")
    class_picks = [skill for skill in skills if skill not in bg.skills]
    extra = 0
    if draft.species_id == "human":
        extra += 1
    if draft.species_id == "elf":
        extra += 1
    if len(class_picks) < count:
        raise ValueError(f"Choose {count} class skills.")
    if len(class_picks) > count + extra:
        raise ValueError("Too many skills.")
    for skill in class_picks[:count]:
        if skill not in allowed:
            raise ValueError("That skill is not on this class list.")


def _validate_expertise(draft: CharacterDraft) -> None:
    if draft.class_id != "rogue":
        if draft.expertise_skills:
            raise ValueError("Expertise is a Rogue feature at level 1.")
        return
    skills = list(dict.fromkeys(draft.skills))
    picks = list(dict.fromkeys(draft.expertise_skills))
    if not picks:
        return
    if len(picks) != 2:
        raise ValueError("Choose two Expertise skills.")
    for skill in picks:
        if skill not in skills:
            raise ValueError("Expertise must be a skill you are proficient in.")


def _granted(draft: CharacterDraft) -> list[str]:
    selected = _selected_spells(draft)
    loadout = SANDBOX_BY_CLASS[draft.class_id]
    return list(compose_bar(cantrips=tuple(selected.cantrips), prepared=tuple(selected.prepared),
                            always_prepared=loadout.always_prepared, features=loadout.features))


def _equipped(draft: CharacterDraft) -> tuple[EquippedGear, int, list[ItemStack]]:
    pack = _class_package(draft.class_id, draft.class_equipment)
    if pack is None:
        raise ValueError("Unknown equipment package.")
    gold = pack.gold_gp
    carried: list[ItemStack] = []
    if pack.armor:
        carried.append(ItemStack(id=pack.armor, name=ITEM_NAMES[pack.armor]))
    if pack.shield:
        carried.append(ItemStack(id="shield", name="Shield"))
    if pack.weapon:
        carried.append(ItemStack(id=pack.weapon, name=ITEM_NAMES.get(pack.weapon, pack.weapon)))
    for extra in pack.extras:
        carried.append(ItemStack(id=extra, name=ITEM_NAMES.get(extra, extra)))
    bg = BACKGROUNDS[draft.background_id]
    if draft.background_equipment == "B":
        gold += bg.equipment_b_gp
    else:
        for item_id in bg.equipment_a:
            carried.append(ItemStack(id=item_id, name=ITEM_NAMES.get(item_id, item_id)))
    weapon = pack.weapon if pack.weapon in WEAPONS else None
    armor = pack.armor if pack.armor in ARMOR else None
    return EquippedGear(armor=armor, shield=pack.shield, weapon=weapon), gold, carried


def finalize_character(draft: CharacterDraft, character_id: str | None = None) -> CharacterRecord:
    name = draft.name.strip()
    if not name:
        raise ValueError("Name is required.")
    if draft.background_id not in BACKGROUNDS:
        raise ValueError(f"Unknown background: {draft.background_id}")
    if draft.class_id not in PACKAGES:
        raise ValueError(f"Unknown class: {draft.class_id}")
    if not draft.background_asi.plus2 and draft.background_asi.mode == "plus2_plus1":
        draft = draft.model_copy(update={"background_asi": default_asi(draft.background_id)})
    _validate_species(draft)
    _validate_class_choices(draft)
    if draft.class_skills is not None:
        # Character Creation → Note Proficiencies, rules/SRD_CC_v5.2.pdf.
        # Class picks and automatic origin grants have separate input ownership.
        picks = draft.class_skills
        count, allowed = CLASS_SKILLS[draft.class_id]
        bg_skills = list(BACKGROUNDS[draft.background_id].skills)
        if picks:
            if len(picks) != count or len(set(picks)) != count:
                raise ValueError(f"Choose {count} different class skills.")
            if any(skill not in allowed or skill in bg_skills for skill in picks):
                raise ValueError("Choose class skills not already granted by your background.")
            skills = bg_skills + picks
            if draft.species_id == "human":
                skills.append("perception")
            elif draft.species_id == "elf":
                skills.append(draft.keen_senses_skill or "perception")
        else:
            skills = default_skills(draft.class_id, draft.background_id, draft.species_id,
                                    keen_senses_skill=draft.keen_senses_skill)
        draft = draft.model_copy(update={"skills": list(dict.fromkeys(skills))})
    if not draft.skills:
        draft = draft.model_copy(
            update={
                "skills": default_skills(
                    draft.class_id,
                    draft.background_id,
                    draft.species_id,
                    keen_senses_skill=draft.keen_senses_skill,
                )
            }
        )
    _validate_skills(draft)
    if not draft.expertise_skills:
        draft = draft.model_copy(
            update={"expertise_skills": default_expertise(draft.class_id, draft.skills)}
        )
    _validate_expertise(draft)
    scores = resolve_scores(draft)
    selected_spells = _selected_spells(draft)
    # Character Origins -> Character Backgrounds, rules/SRD_CC_v5.2.pdf: a background grants
    # exactly its listed Origin feat; clients may echo it but never substitute another.
    background = BACKGROUNDS[draft.background_id]
    feat = background.feat
    if draft.origin_feat and draft.origin_feat != feat:
        raise ValueError(f"The {background.name} background grants the {background.feat_name} Origin feat.")
    from srd.magic_initiate import (
        FEAT_TO_LIST,
        class_spell_ids,
        preferred_ability,
        recommended_grant,
        spell_ids_of,
        validate_grant,
    )
    mi_grants = []
    if feat in FEAT_TO_LIST:
        expected_list = FEAT_TO_LIST[feat]
        excluded = class_spell_ids(selected_spells, draft.class_id, 1)
        if draft.magic_initiate is not None:
            if draft.magic_initiate.spell_list != expected_list:
                raise ValueError(f"This background grants Magic Initiate ({expected_list.title()}).")
            mi_grants = [validate_grant(draft.magic_initiate, excluded=excluded)]
        else:
            from srd.spell_access import SUBCLASS_SPELLS
            default_excluded = excluded | set(SUBCLASS_SPELLS.get(draft.class_id, ()))
            mi_grants = [
                recommended_grant(
                    expected_list,
                    excluded=default_excluded,
                    ability=preferred_ability(expected_list, scores),
                )
            ]
    elif draft.magic_initiate is not None:
        raise ValueError("This background does not grant Magic Initiate.")
    granted = list(dict.fromkeys([*_granted(draft), *spell_ids_of(mi_grants)]))
    equipped, gold, carried = _equipped(draft)
    from srd.mastery import choose as choose_mastery
    masteries = choose_mastery(draft.class_id, draft.mastery_weapons, equipped.weapon or '')
    loadout = SANDBOX_BY_CLASS[draft.class_id]
    hp = hit_points(draft.class_id, scores["constitution"], draft.species_id)
    languages = list(draft.languages or ["common", "elvish", "dwarvish"])
    if draft.class_id == "rogue" and "thieves_cant" not in languages:
        languages.append("thieves_cant")
    # Classes → Druid → Level 1: Druidic p. 42, rules/SRD_CC_v5.2.pdf.
    if draft.class_id == "druid" and "druidic" not in languages:
        languages.append("druidic")
    if draft.rogue_language:
        from srd.c1_support import RARE_LANGUAGES
        if draft.class_id != 'rogue' or draft.rogue_language in languages or draft.rogue_language not in (*STANDARD_LANGUAGES, *RARE_LANGUAGES):
            raise ValueError('Choose one additional Rogue language from the Standard or Rare languages.')
        languages.append(draft.rogue_language)
    level_choices: dict[str, str] = {}
    if draft.class_id == "warlock":
        level_choices["warlock_invocations"] = "pact_of_the_blade"
    return CharacterRecord(
        light_state={'supplies_checked': True},
        rogue_language=draft.rogue_language,
        mastery_weapons=masteries,
        level_choices=level_choices,
        id=character_id or str(uuid4()),
        name=name,
        species_id=draft.species_id,
        lineage=draft.lineage,
        size=draft.size,
        background_id=draft.background_id,
        background_asi=draft.background_asi,
        origin_feat=feat,
        class_id=draft.class_id,
        score_method=draft.score_method,
        strength=scores["strength"],
        dexterity=scores["dexterity"],
        constitution=scores["constitution"],
        intelligence=scores["intelligence"],
        wisdom=scores["wisdom"],
        charisma=scores["charisma"],
        skills=list(dict.fromkeys(draft.skills)),
        expertise_skills=list(dict.fromkeys(draft.expertise_skills)),
        tools=list(dict.fromkeys([*default_tools(draft.background_id),
            *(['thieves_tools'] if draft.class_id == 'rogue' else []),
            *(['herbalism_kit'] if draft.class_id == 'druid' else [])])),
        keen_senses_skill=(
            (draft.keen_senses_skill or "perception") if draft.species_id == "elf" else None
        ),
        languages=languages,
        kind=resolve_appearance(draft, suggest_kind(draft.species_id, draft.class_id)),
        portrait=resolve_portrait(draft.portrait),
        art_prompt=draft.art_prompt.strip(),
        look=draft.look,
        loadout_id=draft.loadout_id or loadout.id,
        granted_abilities=granted,
        spell_selection=selected_spells,
        divine_order=draft.divine_order or loadout.divine_order,
        primal_order=draft.primal_order or loadout.primal_order,
        fighting_style=draft.fighting_style or loadout.fighting_style,
        subclass="",
        magic_missile_split=(
            draft.magic_missile_split
            or loadout.magic_missile_split
            or draft.class_id in {"wizard", "sorcerer"}
            or any(g.level_1_spell == "magic_missile" for g in mi_grants)
        ),
        equipped=equipped,
        carried=carried,
        gold_gp=gold,
        hp_max=hp,
        hp=hp,
        magic_initiate=mi_grants,
    )


def armor_class(record: CharacterRecord) -> int | None:
    import srd.item_registry  # noqa: F401
    from srd.gear_pool import ALL_ARMOR, is_unarmored_attire
    from srd.magic_items import effective_ability_scores, magic_ac_bonus

    scores = effective_ability_scores(record)
    armor_id = record.equipped.armor
    dex = ability_modifier(scores["dexterity"])
    if armor_id is None or is_unarmored_attire(armor_id):
        from srd.w7_equipment import has_shield_training
        ac = 10 + dex
        if record.class_id == 'barbarian':
            ac += ability_modifier(scores["constitution"])
        elif record.class_id == 'monk' and not record.equipped.shield:
            ac += ability_modifier(scores["wisdom"])
        if record.equipped.shield and has_shield_training(record):
            ac += 2
        return ac + magic_ac_bonus(record)
    if armor_id and armor_id in ALL_ARMOR:
        armor = ALL_ARMOR[armor_id]
        ac = armor.base_ac
        if armor.add_dex:
            bonus = dex if armor.dex_max is None else max(min(dex, armor.dex_max), -5)
            # Negative DEX still applies; max 2 is a cap on the bonus, not a floor.
            if armor.dex_max is not None:
                bonus = min(dex, armor.dex_max)
            ac += bonus
        from srd.w7_equipment import has_shield_training
        if record.equipped.shield and has_shield_training(record):
            ac += 2
        has_defense = (
            (record.fighting_style == "defense" and record.class_level >= (1 if record.class_id == 'fighter' else 2))
            or (record.class_id == "fighter" and record.subclass == "champion" and record.class_level >= 7
                and record.level_choices.get("additional_fighting_style") == "defense")
            or record.level_four_feat == "defense"
            or "defense" in record.advancement_feats.values()
        )
        if has_defense:
            ac += 1
        return ac + magic_ac_bonus(record)
    return None


def _dax_copies(record: CharacterRecord, item: str | None) -> int:
    return sum(s.qty for s in record.carried if s.id == item and getattr(s, 'quality', None) == 'dax')


def weapon_properties(weapon: WeaponDef) -> list[str]:
    """Derive Unit.weapon_properties directly from canonical WeaponDef flags."""
    props: list[str] = []
    if weapon.finesse:
        props.append("finesse")
    if weapon.light:
        props.append("light")
    if weapon.two_handed:
        props.append("two_handed")
    if weapon.versatile:
        props.append("versatile")
    return props


def unit_from_character(
    record: CharacterRecord,
    tile: tuple[int, int],
    facing: Facing,
    unit_id: str | None = None,
) -> Unit:
    """apply_sheet for kit features, then overlay the stored hero."""

    x, y = tile
    # These classes have no dedicated KIT_SHEETS entry. Keep their original
    # base for initialization, independent of the selected player artwork.
    base_kind = {"monk": "elf_rogue", "warlock": "mage"}.get(record.class_id, record.kind)
    unit = apply_sheet(
        Unit(
            id=unit_id or record.id,
            name=record.name,
            kind=base_kind,
            class_kit=record.class_id,
            loadout_id=record.loadout_id,
            granted_abilities=list(record.granted_abilities),
            divine_order=record.divine_order,
            primal_order=record.primal_order,
            fighting_style=record.fighting_style,
            subclass=record.subclass,
            languages=list(record.languages),
            magic_missile_split=(
                record.magic_missile_split
                or record.class_id in {"wizard", "sorcerer"}
                or any(g.level_1_spell == "magic_missile" for g in record.magic_initiate)
            ),
            controller="player",
            position=Vec3(x=x, y=y, z=0),
            facing=facing,
            size=record.size,
        )
    )
    import srd.item_registry  # noqa: F401
    from srd.magic_items import active_weapon_magic_bonus, effective_ability_scores, sync_magic_items_to_unit
    eff_scores = effective_ability_scores(record)
    unit.kind = record.kind
    unit.portrait = record.portrait
    unit.strength = eff_scores["strength"]
    unit.dexterity = eff_scores["dexterity"]
    unit.constitution = eff_scores["constitution"]
    unit.intelligence = eff_scores["intelligence"]
    unit.wisdom = eff_scores["wisdom"]
    unit.charisma = eff_scores["charisma"]
    # Classes → Bard → Bardic Inspiration, rules/SRD_CC_v5.2.pdf: uses equal Charisma modifier (min 1).
    if "bardic" in unit.feature_uses:
        unit.feature_uses["bardic"] = max(1, ability_modifier(unit.charisma))
    unit.skills = list(record.skills)
    unit.expertise_skills = list(record.expertise_skills)
    unit.tools = list(record.tools)
    # Core Rogue & Druid Traits, rules/SRD_CC_v5.2.pdf; repair legacy class access too.
    if record.class_id == 'rogue' and 'thieves_tools' not in unit.tools:
        unit.tools.append('thieves_tools')
    if record.class_id == 'druid' and 'herbalism_kit' not in unit.tools:
        unit.tools.append('herbalism_kit')
    unit.familiar_state = dict(record.familiar_state)
    unit.origin_feat = record.origin_feat
    unit.interaction_tools = any(item.id == "thieves_tools" and item.qty > 0 for item in record.carried)
    unit.lore_skills = list(record.lore_skills)
    unit.metamagic_choices = record.metamagic_choices
    unit.hunters_prey = record.hunters_prey
    unit.style_choice_level = record.style_choice_level
    unit.rogue_language = record.rogue_language
    from srd.c1_choices import sync
    sync(unit)
    if record.class_id == "rogue" and "thieves_cant" not in unit.languages:
        unit.languages.append("thieves_cant")
    if record.class_id == "druid" and "druidic" not in unit.languages:
        unit.languages.append("druidic")
    unit.level_four_feat = record.level_four_feat
    unit.advancement_feats = dict(record.advancement_feats)
    unit.level_choices = dict(record.level_choices)
    if record.species_id and not unit.level_choices.get("species_id"):
        unit.level_choices["species_id"] = record.species_id
    if record.lineage and not unit.level_choices.get("species_lineage"):
        unit.level_choices["species_lineage"] = record.lineage
    unit.magical_discoveries = list(record.magical_discoveries)
    if elem := unit.level_choices.get('elemental_affinity'):
        if elem not in unit.damage_resistances:
            unit.damage_resistances.append(elem)
    unit.draconic_hp_levels = record.draconic_hp_levels
    unit.speed_feet = species_speed(record.species_id, record.lineage)
    unit.mastery_weapons = list(record.mastery_weapons)
    unit.wild_shape_forms = None if record.wild_shape_forms is None else list(record.wild_shape_forms)
    unit.free_hands = max(0, 2 - int(bool(record.equipped.weapon)) - int(record.equipped.shield))
    unit.size = record.size
    # Character Origins → Elf → Trance, rules/SRD_CC_v5.2.pdf.
    unit.sleeps = record.species_id != "elf"
    unit.save_advantages = {
        "elf": ["charmed"],
        "dwarf": ["poisoned"],
        "gnome": ["INT", "WIS", "CHA"],
        "halfling": ["frightened"],
    }.get(record.species_id, [])
    if record.species_id == "dwarf" and "poison" not in unit.damage_resistances:
        unit.damage_resistances.append("poison")
    squares = squares_from_speed(unit.speed_feet)
    unit.movement_max = squares
    unit.movement_remaining = squares
    unit.hp_max = record.hp_max
    unit.hp_max_reduction = record.hp_max_reduction
    unit.hp = max(0, min(record.hp, record.hp_max))
    from srd.gear_pool import ALL_ARMOR, ALL_WEAPONS

    ac = armor_class(record)
    unit.armor_category = ALL_ARMOR[record.equipped.armor].category if record.equipped.armor in ALL_ARMOR else 'none'
    if ac is not None:
        unit.armor_class = ac
        unit.melee_defense = ac
    weapon_id = record.equipped.weapon
    if not weapon_id:
        # Rules Glossary → Unarmed Strike (Damage), rules/SRD_CC_v5.2.1.pdf.
        modifier = ability_modifier(eff_scores["strength"])
        unit.attack_name, unit.attack_kind = 'Unarmed Strike', 'melee'
        unit.attack_bonus = unit.proficiency_bonus + modifier
        unit.damage_dice, unit.damage_die = 0, 1
        unit.damage_modifier, unit.damage_type = 1 + modifier, 'bludgeoning'
        unit.range_feet, unit.weapon_properties = 5, []
        unit.melee_attack, unit.melee_damage = unit.attack_bonus, unit.damage_modifier
    if weapon_id and weapon_id in ALL_WEAPONS:
        weapon = ALL_WEAPONS[weapon_id]
        if weapon.finesse:
            ability = max(
                ability_modifier(eff_scores["strength"]),
                ability_modifier(eff_scores["dexterity"]),
            )
        elif weapon.attack_kind == "ranged_weapon":
            ability = ability_modifier(eff_scores["dexterity"])
        else:
            ability = ability_modifier(eff_scores["strength"])
        unit.attack_name = weapon.name
        unit.attack_kind = weapon.attack_kind
        unit.attack_bonus = unit.proficiency_bonus + ability
        unit.damage_dice = weapon.damage_dice
        unit.damage_die = weapon.damage_die
        unit.damage_modifier = ability
        unit.damage_type = weapon.damage_type
        unit.range_feet = weapon.range_feet
        unit.projectile_asset = weapon.projectile_asset
        unit.projectile_style = weapon.projectile_style  # type: ignore[assignment]
        unit.weapon_properties = weapon_properties(weapon)
        unit.melee_attack = unit.attack_bonus
        unit.melee_damage = ability
        if _dax_copies(record, weapon_id) >= 1:
            # BM12 Dax quality: +1 to attack rolls with that weapon (non-magical,
            # declared adaptation; equipped copies use Dax-quality stacks first).
            unit.attack_bonus += 1
            unit.melee_attack = unit.attack_bonus
    previous = record.spell_selection
    if previous is None:
        previous = SpellSelection(
            cantrips=[a for a in record.granted_abilities if a in eligible(record.class_id, 1, cantrip=True)],
            prepared=[a for a in record.granted_abilities if a in eligible(record.class_id, 1)],
        )
        previous = recommended(record.class_id, previous=previous,
                               divine_order=record.divine_order, primal_order=record.primal_order)
    from adventure.progression import apply_class_level
    apply_class_level(unit, record.class_level)
    unit.hp_max, unit.hp = record.hp_max, max(0, min(record.hp, record.hp_max))
    unit.draconic_hp_levels = record.draconic_hp_levels
    from srd.feature_rules import sync_subclass_passives
    sync_subclass_passives(unit)
    unit.spell_selection = previous.model_copy(deep=True)
    unit.spell_selection_level = record.spell_selection_level
    from srd.magic_initiate import set_grants, sync_unit_grants
    if record.magic_initiate:
        set_grants(unit, record.magic_initiate)
    grant_selection(unit)
    sync_unit_grants(unit, initialize_free=True)
    unit.equipped_weapon_id = record.equipped.weapon or ""
    from srd.species import species_darkvision
    from srd.carried_light import projection, torch_profile
    from gear import normalize
    normalize(record)
    unit.darkvision_feet = species_darkvision(record.species_id, record.lineage)
    unit.carried_light = projection(record)
    if weapon_id in {'torch', 'hooded_lantern', 'lamp'}:
        # Unlit improvised-item attacks are outside the F4 supported contract.
        unit.attack_name, unit.attack_kind = 'Unarmed Strike', 'melee'
        unit.attack_bonus = unit.proficiency_bonus + ability_modifier(record.strength)
        unit.damage_dice, unit.damage_die = 0, 1
        unit.damage_modifier, unit.damage_type = 1 + ability_modifier(record.strength), 'bludgeoning'
        unit.range_feet, unit.weapon_properties = 5, []
        if weapon_id == 'torch' and unit.carried_light.get('item') == 'torch':
            for key, value in torch_profile(unit).items():
                setattr(unit, key, value)
    active_hands = record.equipped.weapon_sets[record.equipped.active_set]
    unit.free_hands = 2 - int(bool(active_hands.main_hand)) - int(bool(active_hands.off_hand))
    if ALL_WEAPONS.get(weapon_id) and ALL_WEAPONS[weapon_id].two_handed:
        unit.free_hands = 0
    unit.carried_weapon_ids = [item.id for item in record.carried if item.id in ALL_WEAPONS and item.qty > 0]
    if record.equipped.weapon_sets:
        unit.equipment_managed = True
        off_id = record.equipped.weapon_sets[record.equipped.active_set].off_hand
        off = ALL_WEAPONS.get(off_id)
        main = ALL_WEAPONS.get(record.equipped.weapon)
        if off and main and off.light and main.light:
            mod = max(ability_modifier(eff_scores["strength"]), ability_modifier(eff_scores["dexterity"])) if off.finesse else ability_modifier(eff_scores["strength"])
            dax = _dax_copies(record, off_id) >= (2 if off_id == record.equipped.weapon else 1)
            off_atk_b, off_dmg_b, _ = active_weapon_magic_bonus(record, off_id)
            unit.offhand_profile = dict(equipped_weapon_id=off_id, attack_name=off.name, attack_kind=off.attack_kind,
                attack_bonus=unit.proficiency_bonus + mod + int(dax) + off_atk_b, damage_dice=off.damage_dice,
                damage_die=off.damage_die, damage_modifier=mod + off_dmg_b, damage_type=off.damage_type,
                range_feet=off.range_feet, weapon_properties=weapon_properties(off))
    from srd.w7_equipment import sync_unit_armor_state
    sync_unit_armor_state(record, unit, reset_movement=True)
    if record.class_id == "warlock":
        unit.spellcasting_ability = "charisma"
    from srd.c5_species import sync_species_traits
    from srd.c5_monk import apply_monk_martial_arts_to_unit, monk_granted_abilities, monk_feature_capacity
    from srd.c5_warlock import sync_warlock_traits
    from srd.c5_scrolls import project_record_scrolls_to_unit
    sync_species_traits(unit, initialize_uses=True)
    if record.class_id == "monk":
        for aid in monk_granted_abilities(unit.class_level, unit.subclass):
            if aid not in unit.granted_abilities:
                unit.granted_abilities = [*unit.granted_abilities, aid]
        for k, cap in monk_feature_capacity(unit).items():
            unit.feature_uses.setdefault(k, cap)
        apply_monk_martial_arts_to_unit(unit)
    if record.class_id == "warlock":
        sync_warlock_traits(unit)
    from srd.c5_tier4 import sync_tier4_traits
    sync_tier4_traits(unit)
    project_record_scrolls_to_unit(record, unit)
    sync_magic_items_to_unit(record, unit)
    return unit


def _choice(id: str, name: str, selectable: bool = True, reason: str | None = None) -> CatalogChoice:
    return CatalogChoice(id=id, name=name, selectable=selectable, reason=reason)


def character_options() -> CharacterOptions:
    species = []
    for spec in SPECIES.values():
        species.append(
            SpeciesCatalog(
                id=spec.id,
                name=spec.name,
                speed_feet=spec.speed_feet,
                sizes=list(spec.sizes),
                darkvision_feet=spec.darkvision_feet,
                lineages=[_choice(item.id, item.name) for item in spec.lineages],
                ancestries=[_choice(aid, aname) for aid, aname in spec.ancestries],
                ancestry_label=spec.ancestry_label,
            )
        )
    backgrounds = [
        BackgroundCatalog(
            id=bg.id,
            name=bg.name,
            abilities=list(bg.abilities),
            feat=bg.feat,
            feat_name=bg.feat_name,
            feat_wired=bg.feat_wired,
            skills=list(bg.skills),
            tool=bg.tool,
            tool_name=ITEM_NAMES.get(bg.tool, bg.tool.replace("_", " ").title()),
            equipment_a=list(bg.equipment_a),
            equipment_a_names=[
                ITEM_NAMES.get(item_id, item_id.replace("_", " ").title())
                for item_id in bg.equipment_a
            ],
            equipment_b_gp=bg.equipment_b_gp,
        )
        for bg in BACKGROUNDS.values()
    ]
    classes: list[ClassCatalog] = []
    from srd.mastery import capacity as mastery_capacity, eligible as mastery_options, choose as mastery_choose
    for class_id, pkg in PACKAGES.items():
        selectable = class_id in COMBAT_CLASSES
        spec = CLASS_SPECS.get(class_id)
        loadout = SANDBOX_BY_CLASS.get(class_id)
        skill_count, skill_list = CLASS_SKILLS.get(class_id, (0, ()))
        fighting: list[CatalogChoice] = []
        if spec:
            for style in spec.fighting_styles_live:
                fighting.append(_choice(style, style.replace("_", " ").title()))
            for style in spec.fighting_styles_unwired:
                fighting.append(
                    _choice(
                        style,
                        style.replace("_", " ").title(),
                        selectable=False,
                        reason=UNWIRED_REASON.get(style, "Not live."),
                    )
                )
            for extra in spec.fighting_style_extras:
                fighting.append(
                    _choice(extra, extra.replace("_", " ").title())
                )
        classes.append(
            ClassCatalog(
                mastery_count=mastery_capacity(class_id),
                mastery_options=mastery_options(class_id),
                mastery_recommended=mastery_choose(class_id, None),
                id=class_id,
                name=pkg.name,
                selectable=selectable,
                reason=None if selectable else "Combat kit not wired yet.",
                hit_die=pkg.hit_die,
                standard_array=list(pkg.standard_array),
                suggested_scores=dict(zip(ABILITY_ORDER, pkg.standard_array)),
                skill_count=skill_count,
                skill_list=list(skill_list),
                equipment_packages=[item.id for item in _packages_for_class(class_id)],
                equipment_details=[{
                    "id": item.id,
                    "items": [ITEM_NAMES.get(key, key.replace("_", " ").title()) for key in
                              ([item.armor] if item.armor else []) +
                              (["shield"] if item.shield else []) + ([item.weapon] if item.weapon else []) + list(item.extras)],
                    "gold_gp": item.gold_gp,
                } for item in _packages_for_class(class_id)],
                cantrip_count=spec.cantrip_count if spec else 0,
                prepare_count=spec.prepare_count if spec else 0,
                live_cantrips=eligible(class_id, 1, cantrip=True) if loadout else [],
                live_prepared=eligible(class_id, 1) if loadout else [],
                default_cantrips=recommended(class_id).cantrips if loadout else [],
                default_prepared=recommended(class_id).prepared if loadout else [],
                default_spellbook=recommended(class_id).spellbook if loadout else [],
                spellbook_count=limits(class_id, 1)[2] if loadout else 0,
                divine_orders=[
                    _choice(
                        order,
                        order.title(),
                        selectable=order != "thaumaturge" or True,
                        reason=UNWIRED_REASON.get(order) if order == "thaumaturge" else None,
                    )
                    for order in (spec.divine_orders if spec else ())
                ],
                primal_orders=[
                    _choice(
                        order,
                        order.title(),
                        selectable=True,
                        reason=UNWIRED_REASON.get(order),
                    )
                    for order in (spec.primal_orders if spec else ())
                ],
                fighting_styles=fighting,
                magic_missile_split=class_id in {"wizard", "sorcerer"},
                default_loadout_id=loadout.id if loadout else "",
                suggested_kind=CLASS_KIND.get(class_id, "fighter"),
                expertise_count=2 if class_id == "rogue" else 0,
            )
        )
    from srd.c1_support import RARE_LANGUAGES
    from srd.magic_initiate import catalog_options
    return CharacterOptions(
        rogue_languages=list((*STANDARD_LANGUAGES, *RARE_LANGUAGES)),
        abilities=list(ABILITY_ORDER),
        skills=list(ALL_SKILLS),
        keen_senses_skills=list(KEEN_SENSES_SKILLS),
        score_methods=[
            _choice("point_buy", "Point Buy (27 points)"),
        ],
        point_buy_points=POINT_BUY_POINTS,
        point_buy_costs=POINT_BUY_COSTS,
        standard_array=list(STANDARD_ARRAY),
        languages=list(STANDARD_LANGUAGES),
        species=species,
        backgrounds=backgrounds,
        classes=classes,
        magic_initiate_options=catalog_options(),
    )


SCENARIOS = (
    {
        "id": "drowned_mill",
        "title": "The Drowned Mill of Ashgate",
        "kind": "adventure",
        "summary": "A flooded mill, a trapped scavenger, and something in the wheel pit.",
        "playable": True,
    },
    {
        "id": "hollowbeck",
        "title": "The Hollowbeck Digging",
        "kind": "adventure",
        "summary": "A village hub, missing people, and a mine that is not on the map until you earn it.",
        "playable": True,
    },
    {
        "id": "sandbox",
        "title": "Combat sandbox",
        "kind": "sandbox",
        "summary": "Goblin warband on a 15×15 grid. Training, not a campaign.",
        "playable": True,
    },
)
