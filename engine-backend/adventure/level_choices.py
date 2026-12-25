"""Classes → Scholar, Expertise, Deft Explorer; rules/SRD_CC_v5.2.pdf. See NOTICE."""
from models import AdvancementChoice, Unit
from srd.wild_shape import forms_to_learn, known_forms, eligible_forms


SAME_LEVEL_CHOICE_IDS = frozenset({
    'ability_score_improvement', 'skilled', 'mastery_add', 'mastery_replace',
    'rogue_language', 'lore_skills', 'metamagic', 'metamagic_add',
    'hunters_prey', 'defensive_tactics', 'fighting_style', 'additional_fighting_style',
    'elemental_affinity', 'magical_discoveries', 'blessed_strikes', 'elemental_fury',
    'wild_shape_learn', 'warlock_invocations', 'mystic_arcanum_6', 'fiendish_resilience',
    'species_spell_ability', 'high_elf_cantrip', 'human_versatile_feat',
})

ELEMENTAL_AFFINITY_TYPES = ('acid', 'cold', 'fire', 'lightning', 'poison')
# Feats → Fighting Style Feats, rules/SRD_CC_v5.2.pdf pp. 87–88.
FIGHTING_STYLE_FEAT_LABELS = {
    'Fighting Style: Archery': 'archery',
    'Fighting Style: Defense': 'defense',
    'Fighting Style: Great Weapon Fighting': 'great_weapon_fighting',
    'Fighting Style: Two-Weapon Fighting': 'two_weapon_fighting',
}


def choices_for(unit: Unit, level: int) -> list[AdvancementChoice]:
    from srd.c1_choices import choices as c1_choices
    from srd.classes import kit_of_kind
    from srd.feature_rules import feat_at_level, feat_levels_for, has_feat
    kit = kit_of_kind(unit.kind, unit.class_kit)
    gaining = level > unit.class_level
    choices = []
    if level == unit.class_level and (forms := forms_to_learn(unit, level)):
        names = [form.label for form in forms]
        choices.append(AdvancementChoice(id='wild_shape_learn', label='Learn Wild Shape forms',
            count=len(names), options=names, recommended=names, optional=True))
    from srd.c1_support import RARE_LANGUAGES
    from srd.character import STANDARD_LANGUAGES
    if kit == 'rogue' and not unit.rogue_language:
        pool = [key for key in (*STANDARD_LANGUAGES, *RARE_LANGUAGES)
                if key not in unit.languages and key != 'thieves_cant']
        choices.append(AdvancementChoice(id='rogue_language', label="Thieves' Cant: additional language",
            count=1, options=pool, recommended=pool[:1], optional=True))
    if kit == 'bard' and level >= 3 and not unit.lore_skills:
        from srd.checks import SKILL_ABILITY
        pool = [key for key in SKILL_ABILITY if key not in unit.skills]
        choices.append(AdvancementChoice(id='lore_skills', label='College of Lore: three skills',
            count=3, options=pool, recommended=pool[:3], optional=not gaining))
    if level in feat_levels_for(kit) and not feat_at_level(unit, level):
        from srd.advancement_stats import ability_score_options
        pool = list(ability_score_options(unit))
        pool += [label for feat, label in [('alert', 'Alert'), ('savage_attacker', 'Savage Attacker')]
                 if not has_feat(unit, feat)]
        pool.append('Skilled')
        from srd.magic_initiate import eligible_level_four_labels
        pool += eligible_level_four_labels(unit)
        if max(unit.strength, unit.dexterity) >= 13 and not has_feat(unit, 'grappler'):
            pool += [f'Grappler: {score.title()} +1' for score in ('strength', 'dexterity')
                     if getattr(unit, score) < 20]
        from srd.c5_l6_12_classes import all_fighting_styles, has_fighting_style_feature
        if has_fighting_style_feature(unit, level):
            owned_styles = set(all_fighting_styles(unit))
            pool += [label for label, style_id in FIGHTING_STYLE_FEAT_LABELS.items()
                     if style_id not in owned_styles]
        choices.append(AdvancementChoice(id='ability_score_improvement',
            label=f'Level {level} feat', count=1, options=pool, recommended=pool[:1]))
        from srd.checks import SKILL_ABILITY, TOOL_ABILITY
        proficiencies = [key for key in (*SKILL_ABILITY, *TOOL_ABILITY)
                         if key not in unit.skills and key not in unit.tools]
        choices.append(AdvancementChoice(id='skilled', label='Skilled proficiencies', count=3,
            options=proficiencies, recommended=proficiencies[:3], requires_option='Skilled'))
    if level == 3 and kit == 'barbarian':
        from srd.classes import CLASS_SKILLS
        pool = [key for key in CLASS_SKILLS['barbarian'][1] if key not in unit.skills]
        choices.append(AdvancementChoice(id='primal_knowledge', label='Primal Knowledge skill',
            count=1, options=pool, recommended=pool[:1]))
    if (
        (level == 2 and kit in {'wizard', 'bard', 'ranger'})
        or (level == 6 and kit == 'rogue')
        or (level == 9 and kit in {'bard', 'ranger'})
    ):
        pool = [key for key in unit.skills if key not in unit.expertise_skills]
        if level == 2 and kit == 'wizard':
            pool = [key for key in pool if key in {'arcana', 'history', 'investigation', 'medicine', 'nature', 'religion'}]
        count = 1 if (level == 2 and kit in {'wizard', 'ranger'}) else 2
        count = min(count, len(pool))
        if count > 0:
            choices.append(AdvancementChoice(id='expertise', label='Choose skill expertise',
                count=count, options=pool, recommended=pool[:count]))
    if level == 2 and kit == 'ranger':
        from srd.character import STANDARD_LANGUAGES
        # Character Creation → Standard and Rare Languages, rules/SRD_CC_v5.2.pdf.
        rare = ('abyssal', 'celestial', 'deep_speech', 'druidic', 'infernal',
                'primordial', 'sylvan', 'thieves_cant', 'undercommon')
        pool = [key for key in (*STANDARD_LANGUAGES, *rare) if key not in unit.languages]
        choices.append(AdvancementChoice(id='languages', label='Deft Explorer languages',
            count=2, options=pool, recommended=pool[:2]))
    if kit == 'sorcerer' and unit.subclass == 'draconic_sorcery' and level >= 6 and 'elemental_affinity' not in unit.level_choices:
        choices.append(AdvancementChoice(id='elemental_affinity', label='Elemental Affinity',
            count=1, options=list(ELEMENTAL_AFFINITY_TYPES), recommended=['fire'], optional=not gaining))
    if kit == 'bard' and unit.subclass == 'college_of_lore' and level >= 6:
        from srd.abilities import ABILITIES
        from srd.magic_initiate import owned_spell_ids
        from srd.spell_access import SPELLS, magical_discoveries_pool
        known = set(owned_spell_ids(unit))
        if unit.spell_selection is not None:
            known |= set(unit.spell_selection.cantrips) | set(unit.spell_selection.prepared)
        if not unit.magical_discoveries:
            pool = magical_discoveries_pool(level, excluded=known)
            # Prefer live spells not on the Bard list so recommended never collides with Bard prepared picks.
            preferred = sorted(
                pool,
                key=lambda k: (
                    'bard' in SPELLS[k]['classes'],
                    bool(ABILITIES[k].disabled_reason) if k in ABILITIES else True,
                    -SPELLS[k]['level'],
                    k,
                ),
            )
            if len(pool) >= 2:
                choices.append(AdvancementChoice(id='magical_discoveries',
                    label='College of Lore: Magical Discoveries (two spells)',
                    count=2, options=pool, recommended=preferred[:2], optional=not gaining))
        elif gaining:
            pool = list(dict.fromkeys([*unit.magical_discoveries, *magical_discoveries_pool(level, excluded=known)]))
            if len(pool) >= 2:
                choices.append(AdvancementChoice(id='magical_discoveries_replace',
                    label='Magical Discoveries: retain two or replace one',
                    count=2, options=pool, recommended=list(unit.magical_discoveries), optional=True))
    if kit == 'cleric' and level >= 7 and 'blessed_strikes' not in unit.level_choices:
        choices.append(AdvancementChoice(id='blessed_strikes', label='Blessed Strikes',
            count=1, options=['divine_strike', 'potent_spellcasting'],
            recommended=['divine_strike'], optional=not gaining))
    if kit == 'druid' and level >= 7 and 'elemental_fury' not in unit.level_choices:
        choices.append(AdvancementChoice(id='elemental_fury', label='Elemental Fury',
            count=1, options=['potent_spellcasting', 'primal_strike'],
            recommended=['potent_spellcasting'], optional=not gaining))
    if kit == 'warlock':
        from srd.c5_warlock import (
            FIENDISH_RESILIENCE_TYPES,
            MYSTIC_ARCANUM_L6_POOL,
            eligible_invocations,
            fiendish_resilience_type,
            mystic_arcanum_l6,
            warlock_invocation_count,
            warlock_invocations,
        )
        cur_invs = warlock_invocations(unit)
        target_inv_count = warlock_invocation_count(level)
        if len(cur_invs) < target_inv_count:
            need = target_inv_count - len(cur_invs)
            pool = [i for i in eligible_invocations(unit, level, cur_invs) if i not in cur_invs]
            if len(pool) >= need:
                choices.append(AdvancementChoice(
                    id='warlock_invocations',
                    label=f'Eldritch Invocations (+{need} new)',
                    count=need,
                    options=pool,
                    recommended=pool[:need],
                    optional=not gaining,
                ))
        if level >= 10 and unit.subclass in {'fiend_patron', ''} and 'fiendish_resilience' not in unit.level_choices:
            choices.append(AdvancementChoice(
                id='fiendish_resilience',
                label='Fiendish Resilience (damage resistance)',
                count=1,
                options=list(FIENDISH_RESILIENCE_TYPES),
                recommended=['fire'],
                optional=not gaining,
            ))
        if level >= 11 and not mystic_arcanum_l6(unit):
            choices.append(AdvancementChoice(
                id='mystic_arcanum_6',
                label='Mystic Arcanum (Level 6 spell, 1/Long Rest)',
                count=1,
                options=list(MYSTIC_ARCANUM_L6_POOL),
                recommended=['eyebite'],
                optional=not gaining,
            ))
    choices.extend(c1_choices(unit, level))
    from srd.magic_initiate import advancement_choices as mi_choices
    choices.extend(mi_choices(unit, level))
    from srd.mastery import advancement_choice
    mastery = advancement_choice(unit, level)
    if mastery is not None:
        choices.append(mastery)
    return choices


def apply_level_choices(unit: Unit, level: int, submitted: dict[str, list[str]]) -> None:
    from srd.feature_rules import record_feat_at_level
    from srd.magic_initiate import LABEL_TO_LIST, apply_advancement as apply_mi, same_level_choice_ids
    groups = choices_for(unit, level)
    if level == unit.class_level:
        allowed_same = SAME_LEVEL_CHOICE_IDS | same_level_choice_ids()
        groups = [group for group in groups if group.id in allowed_same]
        for group in groups:
            if not group.requires_option:
                group.optional = True
    chosen_feat = submitted.get('ability_score_improvement', [])
    required = {group.id for group in groups if not group.optional
                and (not group.requires_option or group.requires_option in chosen_feat)}
    if not required <= set(submitted) or not set(submitted) <= {group.id for group in groups}:
        raise ValueError('Complete the class feature choices for this level.')
    optional_ids = {group.id for group in groups if group.optional}
    submitted = {k: v for k, v in submitted.items() if v or k not in optional_ids}
    for group in groups:
        if group.id not in submitted:
            continue
        values = submitted[group.id]
        if len(values) != group.count or len(set(values)) != len(values) or not set(values) <= set(group.options):
            raise ValueError(f'{group.label}: choose {group.count} distinct eligible options.')
        if group.id == 'mastery_replace' and unit.class_kit in {'fighter', 'barbarian'}:
            if len(set(unit.mastery_weapons) - set(values)) > 1:
                raise ValueError('Fighters and Barbarians can replace only one mastery after a Long Rest.')
        if group.id == 'magical_discoveries_replace':
            if len(set(unit.magical_discoveries) - set(values)) > 1:
                raise ValueError('Replace at most one Magical Discoveries spell when gaining a Bard level.')
    from srd.c1_choices import apply as apply_c1
    apply_c1(unit, level, submitted)
    if unit.class_kit == 'druid' and level >= 2:
        if level > unit.class_level:
            unit.wild_shape_forms = [form.id for form in eligible_forms(level)]
        elif 'wild_shape_learn' in submitted:
            names = submitted['wild_shape_learn']
            unit.wild_shape_forms = [form.id for form in known_forms(unit)] + [
                form.id for form in forms_to_learn(unit, level) if form.label in names]
    if 'rogue_language' in submitted:
        unit.rogue_language = submitted['rogue_language'][0]
        unit.languages = list(dict.fromkeys([*unit.languages, 'thieves_cant', unit.rogue_language]))
    if 'lore_skills' in submitted:
        unit.lore_skills = list(submitted['lore_skills'])
        unit.skills = list(dict.fromkeys(unit.skills + unit.lore_skills))
    if 'expertise' in submitted:
        unit.expertise_skills = list(dict.fromkeys(unit.expertise_skills + submitted['expertise']))
    if 'languages' in submitted:
        unit.languages = list(dict.fromkeys(unit.languages + submitted['languages']))
    if 'primal_knowledge' in submitted:
        unit.skills = list(dict.fromkeys(unit.skills + submitted['primal_knowledge']))
    if 'elemental_affinity' in submitted:
        chosen_elem = submitted['elemental_affinity'][0]
        unit.level_choices = {**unit.level_choices, 'elemental_affinity': chosen_elem}
        if chosen_elem not in unit.damage_resistances:
            unit.damage_resistances = [*unit.damage_resistances, chosen_elem]
    for disc_key in ('magical_discoveries', 'magical_discoveries_replace'):
        if disc_key in submitted:
            unit.magical_discoveries = list(submitted[disc_key])
            from srd.spell_access import grant_selection
            grant_selection(unit)
    if 'blessed_strikes' in submitted:
        unit.level_choices = {**unit.level_choices, 'blessed_strikes': submitted['blessed_strikes'][0]}
    if 'elemental_fury' in submitted:
        unit.level_choices = {**unit.level_choices, 'elemental_fury': submitted['elemental_fury'][0]}
    if 'warlock_invocations' in submitted:
        from srd.c5_warlock import set_warlock_invocations, sync_warlock_traits, warlock_invocations
        set_warlock_invocations(unit, [*warlock_invocations(unit), *submitted['warlock_invocations']])
        sync_warlock_traits(unit)
    if 'fiendish_resilience' in submitted:
        res = submitted['fiendish_resilience'][0]
        unit.level_choices = {**unit.level_choices, 'fiendish_resilience': res}
        if res not in unit.damage_resistances:
            unit.damage_resistances = [*unit.damage_resistances, res]
    if 'mystic_arcanum_6' in submitted:
        arc = submitted['mystic_arcanum_6'][0]
        unit.level_choices = {**unit.level_choices, 'mystic_arcanum_6': arc}
        unit.feature_uses.setdefault('mystic_arcanum_6', 1)
        from srd.c5_warlock import sync_warlock_traits
        sync_warlock_traits(unit)
    if 'species_spell_ability' in submitted:
        unit.level_choices = {**unit.level_choices, 'species_spell_ability': submitted['species_spell_ability'][0]}
    if 'high_elf_cantrip' in submitted:
        unit.level_choices = {**unit.level_choices, 'high_elf_cantrip': submitted['high_elf_cantrip'][0]}
        from srd.c5_species import sync_species_traits
        sync_species_traits(unit)
    if 'human_versatile_feat' in submitted:
        unit.level_choices = {**unit.level_choices, 'human_versatile_feat': submitted['human_versatile_feat'][0]}
    if 'ability_score_improvement' in submitted:
        from srd.advancement_stats import apply_ability_score_improvement
        choice = submitted['ability_score_improvement'][0]
        if choice in {'Alert', 'Savage Attacker'}:
            record_feat_at_level(unit, level, choice.lower().replace(' ', '_'))
        elif choice == 'Skilled':
            from srd.checks import SKILL_ABILITY
            unit.skills += [key for key in submitted['skilled'] if key in SKILL_ABILITY]
            unit.tools += [key for key in submitted['skilled'] if key not in SKILL_ABILITY]
            record_feat_at_level(unit, level, 'skilled')
        elif choice.startswith('Grappler: '):
            from srd.advancement_stats import apply_increases
            apply_increases(unit, {choice.split(': ')[1].split()[0].lower(): 1})
            record_feat_at_level(unit, level, 'grappler')
        elif choice in FIGHTING_STYLE_FEAT_LABELS:
            from srd.c5_l6_12_classes import has_fighting_style, has_fighting_style_feature
            style_id = FIGHTING_STYLE_FEAT_LABELS[choice]
            if not has_fighting_style_feature(unit, level):
                raise ValueError('Fighting Style feats require the Fighting Style feature.')
            if has_fighting_style(unit, style_id):
                raise ValueError('You already have that Fighting Style feat.')
            had_def = has_fighting_style(unit, 'defense')
            record_feat_at_level(unit, level, style_id)
            if unit.armor_category != 'none' and style_id == 'defense' and not had_def:
                unit.armor_class += 1
                if unit.melee_defense:
                    unit.melee_defense += 1
        elif choice in LABEL_TO_LIST:
            pass
        else:
            apply_ability_score_improvement(unit, choice, attained_level=level)
            record_feat_at_level(unit, level, 'ability_score_improvement')
    apply_mi(unit, level, submitted)
    if 'mastery_add' in submitted:
        unit.mastery_weapons = [*unit.mastery_weapons, *submitted['mastery_add']]
    if 'mastery_replace' in submitted:
        unit.mastery_weapons = list(submitted['mastery_replace'])
        unit.mastery_rest_pending = False
