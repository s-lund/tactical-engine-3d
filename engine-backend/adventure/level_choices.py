"""Classes → Scholar, Expertise, Deft Explorer; rules/SRD_CC_v5.2.pdf. See NOTICE."""
from models import AdvancementChoice, Unit
from srd.wild_shape import forms_to_learn, known_forms, eligible_forms


SAME_LEVEL_CHOICE_IDS = frozenset({
    'ability_score_improvement', 'skilled', 'mastery_add', 'mastery_replace',
    'rogue_language', 'lore_skills', 'metamagic', 'metamagic_add',
    'hunters_prey', 'defensive_tactics', 'fighting_style', 'additional_fighting_style',
    'elemental_affinity', 'magical_discoveries', 'blessed_strikes', 'elemental_fury',
    'wild_shape_learn', 'warlock_invocations', 'mystic_arcanum_6', 'mystic_arcanum_7',
    'mystic_arcanum_8', 'mystic_arcanum_9', 'fiendish_resilience',
    'spell_mastery_1', 'spell_mastery_2', 'spell_mastery_replace', 'signature_spells',
    'species_spell_ability', 'high_elf_cantrip', 'human_versatile_feat',
})

# Feats → Epic Boon Feats (Prerequisite: Level 19+), rules/SRD_CC_v5.2.pdf p. 88.
EPIC_BOON_SPECS: dict[str, tuple[str, tuple[str, ...], bool]] = {
    # feat_id -> (display_label, allowed_abilities, requires_spellcasting_feature)
    'boon_of_combat_prowess': ('Boon of Combat Prowess', ('strength', 'dexterity', 'constitution', 'intelligence', 'wisdom', 'charisma'), False),
    'boon_of_dimensional_travel': ('Boon of Dimensional Travel', ('strength', 'dexterity', 'constitution', 'intelligence', 'wisdom', 'charisma'), False),
    'boon_of_fate': ('Boon of Fate', ('strength', 'dexterity', 'constitution', 'intelligence', 'wisdom', 'charisma'), False),
    'boon_of_irresistible_offense': ('Boon of Irresistible Offense', ('strength', 'dexterity'), False),
    'boon_of_spell_recall': ('Boon of Spell Recall', ('intelligence', 'wisdom', 'charisma'), True),
    'boon_of_the_night_spirit': ('Boon of the Night Spirit', ('strength', 'dexterity', 'constitution', 'intelligence', 'wisdom', 'charisma'), False),
    'boon_of_truesight': ('Boon of Truesight', ('strength', 'dexterity', 'constitution', 'intelligence', 'wisdom', 'charisma'), False),
}
EPIC_BOON_LABEL_TO_ID: dict[str, str] = {spec[0]: fid for fid, spec in EPIC_BOON_SPECS.items()}
CLASS_RECOMMENDED_EPIC_BOON: dict[str, tuple[str, str]] = {
    'barbarian': ('boon_of_irresistible_offense', 'strength'),
    'bard': ('boon_of_spell_recall', 'charisma'),
    'cleric': ('boon_of_fate', 'wisdom'),
    'druid': ('boon_of_dimensional_travel', 'wisdom'),
    'fighter': ('boon_of_combat_prowess', 'strength'),
    'monk': ('boon_of_irresistible_offense', 'dexterity'),
    'paladin': ('boon_of_truesight', 'charisma'),
    'ranger': ('boon_of_dimensional_travel', 'dexterity'),
    'rogue': ('boon_of_the_night_spirit', 'dexterity'),
    'sorcerer': ('boon_of_dimensional_travel', 'charisma'),
    'warlock': ('boon_of_fate', 'charisma'),
    'wizard': ('boon_of_spell_recall', 'intelligence'),
}
SPELLCASTING_FEATURE_CLASSES: frozenset[str] = frozenset({
    'bard', 'cleric', 'druid', 'paladin', 'ranger', 'sorcerer', 'wizard',
})


def _eligible_spell_mastery_pool(unit: Unit, spell_level: int) -> list[str]:
    """Wizard Level 18: Spell Mastery (p. 79) — L1/L2 Action spell in spellbook."""
    from srd.abilities import ABILITIES
    from srd.spell_access import SPELLS, eligible
    if unit.spell_selection is not None and unit.spell_selection.spellbook:
        source = [sid for sid in unit.spell_selection.spellbook if sid in SPELLS]
    else:
        source = eligible('wizard', max(18, unit.class_level))
    pool = [
        sid for sid in source
        if SPELLS[sid]['level'] == spell_level
        and sid in ABILITIES
        and ABILITIES[sid].cost == 'action'
    ]
    if not pool:
        pool = [sid for sid in eligible('wizard', max(18, unit.class_level))
                if SPELLS[sid]['level'] == spell_level and sid in ABILITIES and ABILITIES[sid].cost == 'action']
    pool.sort(key=lambda sid: (bool(ABILITIES[sid].disabled_reason), sid))
    return list(dict.fromkeys(pool))


def _eligible_signature_spells_pool(unit: Unit) -> list[str]:
    """Wizard Level 20: Signature Spells (p. 79) — two L3 spells in spellbook."""
    from srd.abilities import ABILITIES
    from srd.spell_access import SPELLS, eligible
    if unit.spell_selection is not None and unit.spell_selection.spellbook:
        source = [sid for sid in unit.spell_selection.spellbook if sid in SPELLS]
    else:
        source = eligible('wizard', 20)
    pool = [sid for sid in source if SPELLS[sid]['level'] == 3]
    if len(pool) < 2:
        pool = list(dict.fromkeys([*pool, *[sid for sid in eligible('wizard', 20) if SPELLS[sid]['level'] == 3]]))
    pool.sort(key=lambda sid: (bool(ABILITIES[sid].disabled_reason) if sid in ABILITIES else True, sid))
    return pool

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
        recommended_feat = pool[:1]
        if level >= 19:
            # Feats → Epic Boon Feats (Prerequisite: Level 19+), rules/SRD_CC_v5.2.pdf p. 88.
            boon_options: list[str] = []
            for boon_id, (boon_label, abilities, needs_casting) in EPIC_BOON_SPECS.items():
                if has_feat(unit, boon_id):
                    continue
                if needs_casting and kit not in SPELLCASTING_FEATURE_CLASSES:
                    continue
                for score in abilities:
                    if getattr(unit, score) < 30:
                        boon_options.append(f'{boon_label}: {score.title()} +1')
            rec_pair = CLASS_RECOMMENDED_EPIC_BOON.get(kit)
            if rec_pair:
                rec_label = f'{EPIC_BOON_SPECS[rec_pair[0]][0]}: {rec_pair[1].title()} +1'
                if rec_label in boon_options:
                    boon_options.remove(rec_label)
                    boon_options.insert(0, rec_label)
            if boon_options:
                pool = [*boon_options, *pool]
                recommended_feat = boon_options[:1]
        choices.append(AdvancementChoice(id='ability_score_improvement',
            label=f'Level {level} feat', count=1, options=pool, recommended=recommended_feat))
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
            MYSTIC_ARCANUM_POOLS,
            MYSTIC_ARCANUM_UNLOCK_LEVEL,
            eligible_invocations,
            fiendish_resilience_type,
            mystic_arcanum_spell,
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
        arcanum_recs = {6: 'eyebite', 7: 'finger_of_death', 8: 'dominate_monster', 9: 'power_word_kill'}
        for rank, unlock in MYSTIC_ARCANUM_UNLOCK_LEVEL.items():
            if level >= unlock and not mystic_arcanum_spell(unit, rank):
                pool = list(MYSTIC_ARCANUM_POOLS[rank])
                rec = arcanum_recs[rank] if arcanum_recs[rank] in pool else pool[0]
                choices.append(AdvancementChoice(
                    id=f'mystic_arcanum_{rank}',
                    label=f'Mystic Arcanum (Level {rank} spell, 1/Long Rest)',
                    count=1,
                    options=pool,
                    recommended=[rec],
                    optional=not gaining,
                ))
        if gaining:
            replace_opts = ['keep']
            for rank, unlock in MYSTIC_ARCANUM_UNLOCK_LEVEL.items():
                cur_arc = mystic_arcanum_spell(unit, rank)
                if cur_arc and unit.class_level >= unlock:
                    for alt in MYSTIC_ARCANUM_POOLS[rank]:
                        if alt != cur_arc:
                            replace_opts.append(f'{rank}:{alt}')
            if len(replace_opts) > 1:
                choices.append(AdvancementChoice(
                    id='mystic_arcanum_replace',
                    label='Mystic Arcanum: optionally replace one spell',
                    count=1,
                    options=replace_opts,
                    recommended=['keep'],
                    optional=True,
                ))
    if kit == 'wizard':
        if level >= 18:
            if not unit.level_choices.get('spell_mastery_1'):
                pool1 = _eligible_spell_mastery_pool(unit, 1)
                if pool1:
                    choices.append(AdvancementChoice(
                        id='spell_mastery_1',
                        label='Spell Mastery (Level 1 Action spell, at will)',
                        count=1,
                        options=pool1,
                        recommended=pool1[:1],
                        optional=not gaining,
                    ))
            if not unit.level_choices.get('spell_mastery_2'):
                pool2 = _eligible_spell_mastery_pool(unit, 2)
                if pool2:
                    choices.append(AdvancementChoice(
                        id='spell_mastery_2',
                        label='Spell Mastery (Level 2 Action spell, at will)',
                        count=1,
                        options=pool2,
                        recommended=pool2[:1],
                        optional=not gaining,
                    ))
            if (unit.spell_modifiers.get('spell_mastery_rest_pending') or {}).get('pending'):
                cur1 = unit.level_choices.get('spell_mastery_1', '')
                cur2 = unit.level_choices.get('spell_mastery_2', '')
                rep_opts = ['keep']
                for sid in _eligible_spell_mastery_pool(unit, 1):
                    if sid != cur1:
                        rep_opts.append(f'1:{sid}')
                for sid in _eligible_spell_mastery_pool(unit, 2):
                    if sid != cur2:
                        rep_opts.append(f'2:{sid}')
                if len(rep_opts) > 1:
                    choices.append(AdvancementChoice(
                        id='spell_mastery_replace',
                        label='Spell Mastery: replace one mastered spell after Long Rest',
                        count=1,
                        options=rep_opts,
                        recommended=['keep'],
                        optional=True,
                    ))
        if level >= 20 and not unit.level_choices.get('signature_spells'):
            pool3 = _eligible_signature_spells_pool(unit)
            if len(pool3) >= 2:
                choices.append(AdvancementChoice(
                    id='signature_spells',
                    label='Signature Spells (two Level 3 spells, 1 free/Short or Long Rest each)',
                    count=2,
                    options=pool3,
                    recommended=pool3[:2],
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
    for rank in (6, 7, 8, 9):
        key = f'mystic_arcanum_{rank}'
        if key in submitted:
            arc = submitted[key][0]
            unit.level_choices = {**unit.level_choices, key: arc}
            unit.feature_uses.setdefault(key, 1)
            from srd.c5_warlock import sync_warlock_traits
            sync_warlock_traits(unit)
    if 'mystic_arcanum_replace' in submitted:
        choice = submitted['mystic_arcanum_replace'][0]
        if choice != 'keep' and ':' in choice:
            rank_str, alt_spell = choice.split(':', 1)
            key = f'mystic_arcanum_{rank_str}'
            unit.level_choices = {**unit.level_choices, key: alt_spell}
            from srd.c5_warlock import sync_warlock_traits
            sync_warlock_traits(unit)
    for sm_key in ('spell_mastery_1', 'spell_mastery_2'):
        if sm_key in submitted:
            unit.level_choices = {**unit.level_choices, sm_key: submitted[sm_key][0]}
            from srd.spell_access import grant_selection
            grant_selection(unit)
    if 'spell_mastery_replace' in submitted:
        choice = submitted['spell_mastery_replace'][0]
        if choice != 'keep' and ':' in choice:
            rank_str, alt_spell = choice.split(':', 1)
            unit.level_choices = {**unit.level_choices, f'spell_mastery_{rank_str}': alt_spell}
            from srd.spell_access import grant_selection
            grant_selection(unit)
        unit.spell_modifiers.pop('spell_mastery_rest_pending', None)
    if 'signature_spells' in submitted:
        unit.level_choices = {**unit.level_choices, 'signature_spells': ','.join(submitted['signature_spells'])}
        unit.feature_uses.setdefault('signature_spell_1', 1)
        unit.feature_uses.setdefault('signature_spell_2', 1)
        from srd.spell_access import grant_selection
        grant_selection(unit)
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
        elif ': ' in choice and choice.split(': ', 1)[0] in EPIC_BOON_LABEL_TO_ID:
            from srd.advancement_stats import apply_increases
            from srd.epic_boons import sync_epic_boon_traits, validate_epic_boon_pick
            boon_label, stat_part = choice.split(': ', 1)
            boon_id = EPIC_BOON_LABEL_TO_ID[boon_label]
            stat_key = stat_part.split()[0].lower()
            validate_epic_boon_pick(unit, level, boon_id, stat_key)
            apply_increases(unit, {stat_key: 1}, cap=30)
            record_feat_at_level(unit, level, boon_id)
            if boon_id == 'boon_of_irresistible_offense':
                unit.level_choices = {**unit.level_choices, 'boon_irresistible_ability': stat_key}
            sync_epic_boon_traits(unit)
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
