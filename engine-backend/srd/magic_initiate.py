"""Feats → Origin Feats → Magic Initiate, rules/SRD_CC_v5.2.pdf; see NOTICE.

Two cantrips and one always-prepared level-1 spell from Cleric, Druid, or Wizard;
casting ability INT, WIS, or CHA chosen when taking the feat; one free cast per
Long Rest plus casting with any owned spell slots; replace one chosen spell of
the same level when gaining a level; repeatable with a different spell list.

User-approved adaptations (25 November 2026):
- Forbid overlap with spells already known/prepared by the character's class or
  another Magic Initiate grant.
- At level 1, spend the free cast before spending a level-1 spell slot (matching
  Hunter's Mark and Divine Smite); explicit higher-rank selection spends that
  higher slot and preserves the free cast.
- Existing Acolyte/Sage saves lacking choices receive a nonblocking pending
  review rather than silent mutation or resource refunds.
"""
from __future__ import annotations

from collections.abc import Iterable

from models import (
    AdvancementChoice,
    MagicInitiateGrant,
    MagicInitiateListCatalog,
    SpellOptionView,
    SpellSelection,
    Unit,
)

MAGIC_INITIATE_LISTS = ("cleric", "druid", "wizard")
MAGIC_INITIATE_ABILITIES = ("intelligence", "wisdom", "charisma")
DEFAULT_ABILITY = {
    "cleric": "wisdom",
    "druid": "wisdom",
    "wizard": "intelligence",
}
FEAT_TO_LIST = {
    "magic_initiate_cleric": "cleric",
    "magic_initiate_druid": "druid",
    "magic_initiate_wizard": "wizard",
}
LIST_TO_FEAT = {value: key for key, value in FEAT_TO_LIST.items()}
LIST_TO_LABEL = {
    "cleric": "Magic Initiate (Cleric)",
    "druid": "Magic Initiate (Druid)",
    "wizard": "Magic Initiate (Wizard)",
}
LABEL_TO_LIST = {value: key for key, value in LIST_TO_LABEL.items()}


def free_use_key(spell_list: str) -> str:
    return f"magic_initiate_{spell_list}_free"


def grants_of(unit: Unit) -> list[MagicInitiateGrant]:
    raw = unit.spell_modifiers.get("magic_initiate")
    if isinstance(raw, dict):
        items = raw.get("grants")
    elif isinstance(raw, list):
        items = raw
    else:
        return []
    if not isinstance(items, list):
        return []
    return [MagicInitiateGrant.model_validate(item) for item in items]


def set_grants(unit: Unit, grants: list[MagicInitiateGrant]) -> None:
    if grants:
        unit.spell_modifiers["magic_initiate"] = {
            "grants": [grant.model_dump(mode="json") for grant in grants]
        }
    else:
        unit.spell_modifiers.pop("magic_initiate", None)


def owned_lists(unit: Unit) -> set[str]:
    lists = {grant.spell_list for grant in grants_of(unit)}
    for feat in (unit.origin_feat, unit.level_four_feat, *getattr(unit, 'advancement_feats', {}).values()):
        if feat in FEAT_TO_LIST:
            lists.add(FEAT_TO_LIST[feat])
    return lists


def pending_origin_list(unit: Unit) -> str | None:
    if unit.origin_feat not in FEAT_TO_LIST:
        return None
    spell_list = FEAT_TO_LIST[unit.origin_feat]
    if any(grant.spell_list == spell_list for grant in grants_of(unit)):
        return None
    return spell_list


def spell_ids_of(grants: Iterable[MagicInitiateGrant]) -> list[str]:
    result: list[str] = []
    for grant in grants:
        for cantrip in grant.cantrips:
            result.append(cantrip)
            if cantrip == "produce_flame":
                result.append("hurl_flame")
        result.append(grant.level_1_spell)
    return list(dict.fromkeys(result))


def owned_spell_ids(unit: Unit, *, exclude_list: str | None = None) -> set[str]:
    result: set[str] = set()
    for grant in grants_of(unit):
        if exclude_list and grant.spell_list == exclude_list:
            continue
        result.update(grant.cantrips)
        result.add(grant.level_1_spell)
    return result


def grant_for_spell(unit: Unit, spell_id: str) -> MagicInitiateGrant | None:
    for grant in grants_of(unit):
        if spell_id == grant.level_1_spell or spell_id in grant.cantrips:
            return grant
        if spell_id == "hurl_flame" and "produce_flame" in grant.cantrips:
            return grant
    return None


def _in_class_selection(unit: Unit, spell_id: str) -> bool:
    sel = unit.spell_selection
    if sel is None:
        return False
    return (
        spell_id in sel.cantrips
        or spell_id in sel.prepared
        or spell_id in sel.spellbook
        or spell_id in sel.savant
        or spell_id in sel.warrior_cantrips
    )


def ability_for_spell(unit: Unit, spell_id: str) -> str | None:
    if _in_class_selection(unit, spell_id):
        return None
    grant = grant_for_spell(unit, spell_id)
    return grant.ability if grant is not None else None


def preferred_ability(spell_list: str, scores: dict[str, int] | None) -> str:
    """Pick the highest mental ability score, tie-breaking on list default."""
    fallback = DEFAULT_ABILITY[spell_list]
    if not scores:
        return fallback
    order = (fallback, *[a for a in MAGIC_INITIATE_ABILITIES if a != fallback])
    return max(order, key=lambda key: scores.get(key, 10))


def free_use_key_for_spell(unit: Unit, spell_id: str) -> str | None:
    for grant in grants_of(unit):
        if spell_id == grant.level_1_spell:
            return free_use_key(grant.spell_list)
    return None


def free_cast_available(unit: Unit, spell_id: str) -> bool:
    key = free_use_key_for_spell(unit, spell_id)
    return key is not None and unit.feature_uses.get(key, 0) > 0


def class_spell_ids(
    selection: SpellSelection | None,
    kit: str,
    level: int,
) -> set[str]:
    from srd.spell_access import always_prepared

    spells: set[str] = set()
    if kit:
        land = selection.land if selection is not None else ()
        spells.update(always_prepared(kit, level, land))
    if selection is not None:
        spells.update(selection.cantrips)
        spells.update(selection.prepared)
        spells.update(selection.spellbook)
        spells.update(selection.savant)
        spells.update(selection.warrior_cantrips)
    return spells


def _prefer_live(pool: list[str]) -> list[str]:
    from srd.abilities import ABILITIES

    return sorted(
        pool,
        key=lambda key: (
            bool(ABILITIES[key].disabled_reason) if key in ABILITIES else True,
        ),
    )


def eligible_cantrips(spell_list: str, *, excluded: Iterable[str] = ()) -> list[str]:
    from srd.spell_access import eligible

    if spell_list not in MAGIC_INITIATE_LISTS:
        raise ValueError(f"Unsupported Magic Initiate spell list: {spell_list}")
    blocked = set(excluded)
    return [key for key in eligible(spell_list, 1, cantrip=True) if key not in blocked]


def eligible_level_1(spell_list: str, *, excluded: Iterable[str] = ()) -> list[str]:
    from srd.spell_access import eligible

    if spell_list not in MAGIC_INITIATE_LISTS:
        raise ValueError(f"Unsupported Magic Initiate spell list: {spell_list}")
    blocked = set(excluded)
    return [key for key in eligible(spell_list, 1, cantrip=False) if key not in blocked]


def recommended_grant(
    spell_list: str,
    *,
    excluded: Iterable[str] = (),
    ability: str | None = None,
) -> MagicInitiateGrant:
    cantrip_pool = _prefer_live(eligible_cantrips(spell_list, excluded=excluded))
    spell_pool = _prefer_live(eligible_level_1(spell_list, excluded=excluded))
    if len(cantrip_pool) < 2 or not spell_pool:
        raise ValueError(
            f"Not enough distinct eligible spells left on the {spell_list.title()} list for Magic Initiate."
        )
    chosen_ability = (
        ability if ability in MAGIC_INITIATE_ABILITIES else DEFAULT_ABILITY[spell_list]
    )
    return MagicInitiateGrant(
        spell_list=spell_list,  # type: ignore[arg-type]
        ability=chosen_ability,  # type: ignore[arg-type]
        cantrips=cantrip_pool[:2],
        level_1_spell=spell_pool[0],
    )


def validate_grant(
    grant: MagicInitiateGrant,
    *,
    excluded: Iterable[str] = (),
) -> MagicInitiateGrant:
    if grant.spell_list not in MAGIC_INITIATE_LISTS:
        raise ValueError("Magic Initiate requires the Cleric, Druid, or Wizard spell list.")
    if grant.ability not in MAGIC_INITIATE_ABILITIES:
        raise ValueError("Magic Initiate requires Intelligence, Wisdom, or Charisma.")
    blocked = set(excluded)
    all_cantrips = set(eligible_cantrips(grant.spell_list))
    all_l1 = set(eligible_level_1(grant.spell_list))
    if len(grant.cantrips) != 2 or len(set(grant.cantrips)) != 2:
        raise ValueError("Choose two different cantrips for Magic Initiate.")
    if not set(grant.cantrips) <= all_cantrips:
        raise ValueError(
            f"Choose two wired cantrips from the {grant.spell_list.title()} spell list."
        )
    if grant.level_1_spell not in all_l1:
        raise ValueError(
            f"Choose one wired level-1 spell from the {grant.spell_list.title()} spell list."
        )
    if (set(grant.cantrips) | {grant.level_1_spell}) & blocked:
        raise ValueError(
            "Magic Initiate spells cannot duplicate spells already known or prepared by this character."
        )
    return grant.model_copy(deep=True)


def catalog_options() -> dict[str, MagicInitiateListCatalog]:
    from srd.abilities import ABILITIES

    result: dict[str, MagicInitiateListCatalog] = {}
    for spell_list in MAGIC_INITIATE_LISTS:
        cantrips = [
            SpellOptionView(
                id=key,
                label=ABILITIES[key].label,
                level=0,
                description=ABILITIES[key].description,
                limitation=ABILITIES[key].disabled_reason,
            )
            for key in eligible_cantrips(spell_list)
        ]
        l1_spells = [
            SpellOptionView(
                id=key,
                label=ABILITIES[key].label,
                level=1,
                description=ABILITIES[key].description,
                limitation=ABILITIES[key].disabled_reason,
            )
            for key in eligible_level_1(spell_list)
        ]
        result[spell_list] = MagicInitiateListCatalog(
            spell_list=spell_list,  # type: ignore[arg-type]
            label=LIST_TO_LABEL[spell_list],
            default_ability=DEFAULT_ABILITY[spell_list],  # type: ignore[arg-type]
            cantrips=cantrips,
            level_1_spells=l1_spells,
            recommended=recommended_grant(spell_list),
        )
    return result


def sync_unit_grants(unit: Unit, *, initialize_free: bool = False) -> None:
    from srd.abilities import ABILITIES

    grants = grants_of(unit)
    if not grants:
        return
    extra = [key for key in spell_ids_of(grants) if key in ABILITIES]
    unit.granted_abilities = list(dict.fromkeys([*unit.granted_abilities, *extra]))
    if initialize_free:
        for grant in grants:
            unit.feature_uses.setdefault(free_use_key(grant.spell_list), 1)


def _unit_excluded_spells(unit: Unit, *, exclude_list: str | None = None) -> set[str]:
    blocked = class_spell_ids(unit.spell_selection, unit.class_kit, unit.class_level)
    blocked.update(owned_spell_ids(unit, exclude_list=exclude_list))
    return blocked


def swap_options(unit: Unit, grant: MagicInitiateGrant) -> list[str]:
    blocked = _unit_excluded_spells(unit, exclude_list=grant.spell_list)
    options: list[str] = []
    cantrip_pool = _prefer_live(
        [
            key
            for key in eligible_cantrips(grant.spell_list, excluded=blocked)
            if key not in grant.cantrips
        ]
    )
    for old in grant.cantrips:
        for replacement in cantrip_pool:
            options.append(f"{old} -> {replacement}")
    l1_pool = _prefer_live(
        [
            key
            for key in eligible_level_1(grant.spell_list, excluded=blocked)
            if key != grant.level_1_spell
        ]
    )
    for replacement in l1_pool:
        options.append(f"{grant.level_1_spell} -> {replacement}")
    return options


def eligible_level_four_labels(unit: Unit) -> list[str]:
    taken = owned_lists(unit)
    blocked = _unit_excluded_spells(unit)
    labels: list[str] = []
    for spell_list in MAGIC_INITIATE_LISTS:
        if spell_list in taken:
            continue
        if len(eligible_cantrips(spell_list, excluded=blocked)) >= 2 and eligible_level_1(
            spell_list, excluded=blocked
        ):
            labels.append(LIST_TO_LABEL[spell_list])
    return labels


def advancement_choices(unit: Unit, level: int) -> list[AdvancementChoice]:
    choices: list[AdvancementChoice] = []
    gaining = level > unit.class_level
    blocked = _unit_excluded_spells(unit)

    # Nonblocking legacy backfill for saved Acolyte / Sage characters lacking choices.
    origin_list = pending_origin_list(unit)
    if origin_list is not None:
        cantrip_pool = _prefer_live(eligible_cantrips(origin_list, excluded=blocked))
        l1_pool = _prefer_live(eligible_level_1(origin_list, excluded=blocked))
        if len(cantrip_pool) >= 2 and l1_pool:
            label = LIST_TO_LABEL[origin_list]
            choices.append(
                AdvancementChoice(
                    id="magic_initiate_origin_ability",
                    label=f"{label}: spellcasting ability",
                    count=1,
                    options=list(MAGIC_INITIATE_ABILITIES),
                    recommended=[DEFAULT_ABILITY[origin_list]],
                    optional=True,
                )
            )
            choices.append(
                AdvancementChoice(
                    id="magic_initiate_origin_cantrips",
                    label=f"{label}: two cantrips",
                    count=2,
                    options=cantrip_pool,
                    recommended=cantrip_pool[:2],
                    optional=True,
                )
            )
            choices.append(
                AdvancementChoice(
                    id="magic_initiate_origin_spell",
                    label=f"{label}: level 1 spell",
                    count=1,
                    options=l1_pool,
                    recommended=l1_pool[:1],
                    optional=True,
                )
            )

    # Feat-level conditional Magic Initiate groups (L4/L6/L8/L10/L12 per class; one per unowned list).
    from srd.classes import kit_of_kind
    from srd.feature_rules import feat_at_level, feat_levels_for
    kit = kit_of_kind(unit.kind, unit.class_kit)
    if level in feat_levels_for(kit) and not feat_at_level(unit, level):
        taken = owned_lists(unit)
        for spell_list in MAGIC_INITIATE_LISTS:
            if spell_list in taken:
                continue
            cantrip_pool = _prefer_live(eligible_cantrips(spell_list, excluded=blocked))
            l1_pool = _prefer_live(eligible_level_1(spell_list, excluded=blocked))
            if len(cantrip_pool) < 2 or not l1_pool:
                continue
            label = LIST_TO_LABEL[spell_list]
            choices.append(
                AdvancementChoice(
                    id=f"magic_initiate_{spell_list}_ability",
                    label=f"{label}: spellcasting ability",
                    count=1,
                    options=list(MAGIC_INITIATE_ABILITIES),
                    recommended=[DEFAULT_ABILITY[spell_list]],
                    requires_option=label,
                )
            )
            choices.append(
                AdvancementChoice(
                    id=f"magic_initiate_{spell_list}_cantrips",
                    label=f"{label}: two cantrips",
                    count=2,
                    options=cantrip_pool,
                    recommended=cantrip_pool[:2],
                    requires_option=label,
                )
            )
            choices.append(
                AdvancementChoice(
                    id=f"magic_initiate_{spell_list}_spell",
                    label=f"{label}: level 1 spell",
                    count=1,
                    options=l1_pool,
                    recommended=l1_pool[:1],
                    requires_option=label,
                )
            )

    # Spell Change: on gaining a new level, optionally replace one spell per MI grant.
    if gaining:
        for grant in grants_of(unit):
            swaps = swap_options(unit, grant)
            if swaps:
                choices.append(
                    AdvancementChoice(
                        id=f"magic_initiate_swap_{grant.spell_list}",
                        label=f"{LIST_TO_LABEL[grant.spell_list]}: replace one spell (optional)",
                        count=1,
                        options=swaps,
                        recommended=[],
                        optional=True,
                    )
                )

    return choices


def same_level_choice_ids() -> set[str]:
    ids = {
        "magic_initiate_origin_ability",
        "magic_initiate_origin_cantrips",
        "magic_initiate_origin_spell",
    }
    for spell_list in MAGIC_INITIATE_LISTS:
        ids.update(
            {
                f"magic_initiate_{spell_list}_ability",
                f"magic_initiate_{spell_list}_cantrips",
                f"magic_initiate_{spell_list}_spell",
            }
        )
    return ids


def apply_advancement(
    unit: Unit,
    level: int,
    submitted: dict[str, list[str]],
) -> None:
    origin_keys = {
        "magic_initiate_origin_ability",
        "magic_initiate_origin_cantrips",
        "magic_initiate_origin_spell",
    }
    present_origin = origin_keys & set(submitted)
    if present_origin:
        if present_origin != origin_keys:
            raise ValueError(
                "Complete Magic Initiate ability, two cantrips, and level-1 spell together."
            )
        origin_list = pending_origin_list(unit)
        if origin_list is None:
            raise ValueError("Origin Magic Initiate choices are already completed.")
        grant = validate_grant(
            MagicInitiateGrant(
                spell_list=origin_list,  # type: ignore[arg-type]
                ability=submitted["magic_initiate_origin_ability"][0],  # type: ignore[arg-type]
                cantrips=list(submitted["magic_initiate_origin_cantrips"]),
                level_1_spell=submitted["magic_initiate_origin_spell"][0],
            ),
            excluded=_unit_excluded_spells(unit),
        )
        updated = [*grants_of(unit), grant]
        set_grants(unit, updated)
        unit.feature_uses.setdefault(free_use_key(grant.spell_list), 1)
        sync_unit_grants(unit)

    # Apply level-up Spell Change swaps (never refunds a spent free cast).
    grants = grants_of(unit)
    changed = False
    for index, grant in enumerate(grants):
        swap_key = f"magic_initiate_swap_{grant.spell_list}"
        if not submitted.get(swap_key):
            continue
        raw_swap = submitted[swap_key][0]
        if " -> " not in raw_swap:
            raise ValueError("Choose a valid Magic Initiate spell replacement.")
        old_spell, new_spell = raw_swap.split(" -> ", 1)
        blocked = _unit_excluded_spells(unit, exclude_list=grant.spell_list)
        if old_spell in grant.cantrips:
            new_cantrips = [
                new_spell if item == old_spell else item for item in grant.cantrips
            ]
            replacement = validate_grant(
                MagicInitiateGrant(
                    spell_list=grant.spell_list,
                    ability=grant.ability,
                    cantrips=new_cantrips,
                    level_1_spell=grant.level_1_spell,
                ),
                excluded=blocked,
            )
        elif old_spell == grant.level_1_spell:
            replacement = validate_grant(
                MagicInitiateGrant(
                    spell_list=grant.spell_list,
                    ability=grant.ability,
                    cantrips=list(grant.cantrips),
                    level_1_spell=new_spell,
                ),
                excluded=blocked,
            )
        else:
            raise ValueError("Choose one of your existing Magic Initiate spells to replace.")
        grants[index] = replacement
        changed = True
    if changed:
        set_grants(unit, grants)
        from srd.spell_access import grant_selection

        if unit.spell_selection is not None:
            grant_selection(unit)
        else:
            sync_unit_grants(unit)

    # Level 4 Magic Initiate feat selection.
    chosen_feat = submitted.get("ability_score_improvement", [])
    if chosen_feat and chosen_feat[0] in LABEL_TO_LIST:
        spell_list = LABEL_TO_LIST[chosen_feat[0]]
        if spell_list in owned_lists(unit):
            raise ValueError(
                "Magic Initiate can only be taken again with a different spell list."
            )
        ability_key = f"magic_initiate_{spell_list}_ability"
        cantrips_key = f"magic_initiate_{spell_list}_cantrips"
        spell_key = f"magic_initiate_{spell_list}_spell"
        if not ({ability_key, cantrips_key, spell_key} <= set(submitted)):
            raise ValueError(
                f"Complete {LIST_TO_LABEL[spell_list]} ability, cantrips, and level-1 spell."
            )
        grant = validate_grant(
            MagicInitiateGrant(
                spell_list=spell_list,  # type: ignore[arg-type]
                ability=submitted[ability_key][0],  # type: ignore[arg-type]
                cantrips=list(submitted[cantrips_key]),
                level_1_spell=submitted[spell_key][0],
            ),
            excluded=_unit_excluded_spells(unit),
        )
        updated = [*grants_of(unit), grant]
        set_grants(unit, updated)
        from srd.feature_rules import record_feat_at_level
        record_feat_at_level(unit, level, LIST_TO_FEAT[spell_list])
        unit.feature_uses.setdefault(free_use_key(grant.spell_list), 1)
        from srd.spell_access import grant_selection

        if unit.spell_selection is not None:
            grant_selection(unit)
        else:
            sync_unit_grants(unit)
