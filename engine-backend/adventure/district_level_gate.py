"""Runtime confirmed party-level gate for Blackmarsh district predicates.

Kept separate from frozen ``adventure/candidate_v6_validation.py`` so v7
invariant trace hashes stay byte-identical while runtime district gates support
all 12 SRD 5.2 classes and C5 L5–L12 progression caps.

Rules baseline: Character Advancement and class Spellcasting,
rules/SRD_CC_v5.2.pdf; see repository NOTICE.
"""
from __future__ import annotations

_CASTER_KITS = frozenset({
    'bard',
    'cleric',
    'druid',
    'paladin',
    'ranger',
    'sorcerer',
    'warlock',
    'wizard',
})


def confirmed_party_level(party, level: int = 5) -> bool:
    """Read the real portable bag; no construction, XP grants or resource mutation."""
    from adventure.progression import advancement_cap
    from models import CharacterRecord, Unit
    from srd.magic_initiate import owned_spell_ids
    from srd.spell_access import validate

    if type(level) is not int or level != 5:
        raise ValueError('Only the reviewed confirmed level-five predicate is available.')
    units, records = party.units, party.records
    if not 1 <= len(units) <= 4 or set(units) != set(records):
        return False
    for key, unit in units.items():
        record = records[key]
        if (
            not isinstance(unit, Unit)
            or not isinstance(record, CharacterRecord)
            or key != unit.id
            or key != record.id
            or advancement_cap(unit) < 5
            or unit.class_level < 5
            or record.class_level < 5
            or unit.class_level != record.class_level
            or unit.proficiency_bonus < 3
            or record.class_id != unit.class_kit
            or record.subclass != unit.subclass
            or not unit.level_four_feat
            or unit.level_four_feat != record.level_four_feat
        ):
            return False
        fields = (
            'strength', 'dexterity', 'constitution', 'intelligence', 'wisdom', 'charisma',
            'skills', 'tools', 'expertise_skills', 'languages', 'lore_skills', 'rogue_language',
            'mastery_weapons', 'metamagic_choices', 'hunters_prey', 'style_choice_level',
            'fighting_style', 'divine_order', 'primal_order',
        )
        if any(getattr(unit, field) != getattr(record, field) for field in fields):
            return False
        if unit.class_kit == 'sorcerer':
            from srd.c1_choices import METAMAGIC
            expected_mm = 6 if unit.class_level >= 17 else (4 if unit.class_level >= 10 else 2)
            if (
                len(unit.metamagic_choices) != expected_mm
                or len(set(unit.metamagic_choices)) != expected_mm
                or not set(unit.metamagic_choices) <= set(METAMAGIC)
            ):
                return False
        if unit.class_kit == 'rogue' and not unit.rogue_language:
            return False
        if unit.class_kit == 'bard' and len(unit.lore_skills) != 3:
            return False
        if unit.class_kit == 'ranger' and not unit.hunters_prey:
            return False
        if unit.class_kit in _CASTER_KITS:
            if (
                unit.spell_selection is None
                or unit.spell_selection_level != unit.class_level
                or record.spell_selection_level != record.class_level
                or unit.spell_selection != record.spell_selection
            ):
                return False
            try:
                validate(
                    unit.class_kit,
                    unit.class_level,
                    unit.spell_selection,
                    divine_order=unit.divine_order,
                    primal_order=unit.primal_order,
                    fighting_style=unit.fighting_style,
                    excluded_spells=owned_spell_ids(unit),
                    magical_discoveries=unit.magical_discoveries,
                )
            except ValueError:
                return False
    return True
