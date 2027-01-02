"""District adapters for existing advancement and spell-choice rules.

Character Advancement and class Spellcasting, rules/SRD_CC_v5.2.pdf; see NOTICE.
No new progression rules, grants or disk fields: the portable records own XP and
the matching durable units own spent resources and pending choice revisions.
"""
from __future__ import annotations

from copy import deepcopy

from adventure.advancement import preview
from adventure.level_choices import apply_level_choices
from adventure.progression import level_for_xp
from adventure.resources import advance_level
from models import LevelUpAction, LevelUpView, SpellChoiceView, SpellChoicesAction
from srd.spell_access import apply_choices, pending_view


def _preview(state, unit, *, allow_confirm: bool | None = None) -> LevelUpView:
    xp = state.party.records[unit.id].xp
    can_confirm = (state.mode == 'explore') if allow_confirm is None else allow_confirm
    return preview(unit, level_for_xp(xp, 1), xp, 1, can_confirm)


def advancement_views(session, state=None) -> list[LevelUpView]:
    """Each hero spends only their own earned XP; no legacy quest-level gate."""
    state = session.state if state is None else state
    allow_confirm = state.mode == 'explore' and getattr(session, '_arc_combat', None) is None
    return [_preview(state, unit, allow_confirm=allow_confirm) for unit in state.party.units.values()]


def spell_choice_views(session, state=None) -> list[SpellChoiceView]:
    state = session.state if state is None else state
    if state.mode != 'explore' or getattr(session, '_arc_combat', None) is not None:
        return []
    return [view for unit in state.party.units.values()
            if (view := pending_view(unit)) is not None]


def _sync_record(state, unit) -> None:
    """Mirror changed build fields without reconstructing inventory/resources."""
    record = state.party.records[unit.id]
    for field in (
        'class_level', 'hp', 'hp_max', 'hp_max_reduction', 'spell_selection', 'spell_selection_level',
        'granted_abilities', 'skills', 'tools', 'expertise_skills', 'languages',
        'lore_skills', 'rogue_language', 'mastery_weapons', 'wild_shape_forms', 'metamagic_choices',
        'hunters_prey', 'hunter_rest_pending', 'style_choice_level', 'fighting_style',
        'level_four_feat', 'advancement_feats', 'level_choices', 'magical_discoveries',
        'draconic_hp_levels', 'subclass',
        'strength', 'dexterity', 'constitution', 'intelligence', 'wisdom', 'charisma',
    ):
        setattr(record, field, deepcopy(unit.wild_shape_backup.get(field, getattr(unit, field))))
    from srd.magic_initiate import grants_of
    record.magic_initiate = grants_of(unit)


def level_up(state, action: LevelUpAction) -> None:
    if state.mode != 'explore':
        raise ValueError('advancement_requires_exploration')
    unit = state.party.units.get(action.unit_id)
    if unit is None:
        raise ValueError('advancement_party_member_required')
    view = _preview(state, unit)
    if not view.can_confirm:
        raise ValueError('advancement_not_ready')
    if action.target_level != view.target_level or action.revision != view.revision:
        raise ValueError('stale_advancement_review')
    if view.target_level == unit.class_level and not action.choices:
        raise ValueError('pending_advancement_choice_required')
    upgraded = unit.model_copy(deep=True)
    apply_level_choices(upgraded, view.target_level, action.choices)
    advance_level(upgraded, view.target_level)
    if view.spells is not None:
        if action.selection is None:
            raise ValueError('advancement_spell_selection_required')
        submitted_spells = action.selection
        if (
            upgraded.fighting_style not in {'blessed_warrior', 'druidic_warrior'}
            and submitted_spells.warrior_cantrips
        ):
            submitted_spells = submitted_spells.model_copy(update={'warrior_cantrips': []})
        from srd.spell_access import reconcile_newly_always_prepared
        submitted_spells = reconcile_newly_always_prepared(unit, upgraded, submitted_spells, view.target_level)
        apply_choices(
            upgraded,
            submitted_spells,
            action.revision,
            allow_deferred_warrior=not view.spells.warrior_options,
        )
    elif action.selection is not None:
        raise ValueError('advancement_has_no_spell_selection')
    else:
        upgraded.spell_choice_revision += 1
    if view.target_level > unit.class_level or view.spells is not None:
        upgraded.spell_rest_pending = False
    state.party.units[unit.id] = upgraded
    _sync_record(state, upgraded)


def choose_spells(state, action: SpellChoicesAction) -> None:
    if state.mode != 'explore':
        raise ValueError('spell_choices_require_exploration')
    unit = state.party.units.get(action.unit_id)
    if unit is None:
        raise ValueError('spell_choices_party_member_required')
    apply_choices(unit, action.selection, action.revision)
    _sync_record(state, unit)
