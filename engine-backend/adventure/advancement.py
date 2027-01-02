"""Review/commit projections. Level Advancement, rules/SRD_CC_v5.2.pdf; see NOTICE."""

from adventure.progression import MAX_ADVANCEMENT_LEVEL, XP_TO_LEVEL, advancement_cap, xp_each
from adventure.resources import advance_level
from models import LevelUpView, Unit
from srd.classes import kit_of_kind
from srd.spell_access import pending_view
from srd.wild_shape import forms_to_learn, known_forms


def preview(unit: Unit, earned_level: int, party_xp: int, party_size: int, can_confirm: bool,
            *, level_cap: int | None = None) -> LevelUpView:
    from adventure.level_choices import SAME_LEVEL_CHOICE_IDS, choices_for
    from srd.feature_rules import feat_at_level, feat_levels_for, missing_feat_level
    from srd.mastery import advancement_choice
    natural_cap = advancement_cap(unit)
    cap = min(natural_cap, level_cap) if level_cap is not None else natural_cap
    kit = kit_of_kind(unit.kind, unit.class_kit)
    # Resolve any attained feat level (L4, L6 Fighter, L8, L10 Rogue, L12) before advancing further.
    earlier_feat = missing_feat_level(unit, unit.class_level) is not None
    gaining_level = unit.class_level < min(cap, earned_level) and not earlier_feat
    target = min(cap, unit.class_level + 1) if gaining_level else unit.class_level
    feature_pending = (
        kit == 'rogue' and not unit.rogue_language
        or kit == 'bard' and unit.class_level >= 3 and not unit.lore_skills
        or kit == 'sorcerer' and unit.subclass == 'draconic_sorcery' and unit.class_level >= 6 and 'elemental_affinity' not in unit.level_choices
        or kit == 'bard' and unit.subclass == 'college_of_lore' and unit.class_level >= 6 and not unit.magical_discoveries
        or kit == 'cleric' and unit.class_level >= 7 and 'blessed_strikes' not in unit.level_choices
        or kit == 'druid' and unit.class_level >= 7 and 'elemental_fury' not in unit.level_choices
        or kit == 'warlock' and unit.class_level >= 10 and unit.subclass == 'fiend_patron' and 'fiendish_resilience' not in unit.level_choices
        or kit == 'warlock' and unit.class_level >= 11 and 'mystic_arcanum_6' not in unit.level_choices
        or kit == 'warlock' and unit.class_level >= 13 and 'mystic_arcanum_7' not in unit.level_choices
        or kit == 'warlock' and unit.class_level >= 15 and 'mystic_arcanum_8' not in unit.level_choices
        or kit == 'warlock' and unit.class_level >= 17 and 'mystic_arcanum_9' not in unit.level_choices
        or kit == 'wizard' and unit.class_level >= 18 and (
            not unit.level_choices.get('spell_mastery_1')
            or not unit.level_choices.get('spell_mastery_2')
            or bool((unit.spell_modifiers.get('spell_mastery_rest_pending') or {}).get('pending'))
        )
        or kit == 'wizard' and unit.class_level >= 20 and not unit.level_choices.get('signature_spells')
    )
    from srd.c1_choices import choices as c1_choices
    from srd.magic_initiate import grants_of as mi_grants, pending_origin_list, same_level_choice_ids, LIST_TO_LABEL
    feature_pending |= bool(c1_choices(unit, unit.class_level))
    feature_pending |= pending_origin_list(unit) is not None
    feature_pending |= bool(forms_to_learn(unit, unit.class_level))
    ready = feature_pending or gaining_level or earlier_feat or advancement_choice(unit, unit.class_level) is not None
    view = LevelUpView(unit_id=unit.id, name=unit.name,
        class_id=kit, current_level=unit.class_level,
        target_level=target, revision=unit.spell_choice_revision,
        xp=xp_each(party_xp, party_size), next_level_xp=XP_TO_LEVEL.get(unit.class_level + 1) if unit.class_level < cap else None,
        ready=ready, can_confirm=ready and can_confirm)
    if not can_confirm:
        view.reason = 'Finish combat before leveling up.'
    elif unit.class_level >= cap and not ready:
        view.reason = (f'Level {cap} is the current adventure level limit. Further XP is retained.' if cap == MAX_ADVANCEMENT_LEVEL or cap < natural_cap
                       else 'Level 5+ currently supports the twelve accepted SRD subclasses. Further XP is retained.')
    if target in feat_levels_for(kit) and ready and not feat_at_level(unit, target):
        if target >= 19:
            view.limitations.append('Available feats include the seven SRD 5.2 Epic Boon feats (raising one score up to 30) plus Ability Score Improvement and General/Origin feats.')
        else:
            view.limitations.append('Available feats include Ability Score Improvement, Alert, Savage Attacker, Skilled, Magic Initiate (distinct spell list) and qualifying Grappler options.')
    from srd.spells_l4_l6.magic_jar import other_body
    if ready and other_body(unit):
        view.can_confirm = False
        view.reason = 'Return to your normal form before leveling up.'
        return view
    if not ready:
        view.gains = [f'Maximum HP {unit.hp_max}']
        view.gains += class_features(view.class_id, unit.class_level)
        for grant in mi_grants(unit):
            cantrips = ', '.join(key.replace('_', ' ').title() for key in grant.cantrips)
            spell = grant.level_1_spell.replace('_', ' ').title()
            view.gains.append(f'{LIST_TO_LABEL[grant.spell_list]} ({grant.ability.title()}): {cantrips}; {spell} (1 free/Long Rest).')
        # Feats → General Feats / Origin Feats, rules/SRD_CC_v5.2.pdf p. 87: surface recorded feats in summary.
        feat_entries = dict(unit.advancement_feats)
        if unit.level_four_feat and '4' not in feat_entries:
            feat_entries['4'] = unit.level_four_feat
        for lv_str in sorted(feat_entries, key=int):
            feat_key = feat_entries[lv_str]
            if feat_key and not feat_key.startswith('magic_initiate'):
                view.gains.append(f'Level {lv_str} feat: {feat_key.replace("_", " ").title()}')
        from srd.feature_rules import is_subclass
        if is_subclass(unit, 'sorcerer', 'draconic_sorcery'):
            from combat import effective_ac
            view.gains.append(f'Draconic Resilience: +{unit.class_level} maximum HP; current Armor Class {effective_ac(unit)}.')
        if is_subclass(unit, 'cleric', 'life_domain'):
            view.gains.append('Disciple of Life: slotted healing spells restore 2 + slot level additional HP on the casting turn.')
        if unit.expertise_skills:
            view.gains.append('Expertise: ' + ', '.join(key.replace('_', ' ').title() for key in unit.expertise_skills))
        if kit == 'bard' and unit.class_level >= 3 and unit.lore_skills:
            view.gains.append('Lore skills: ' + ', '.join(key.replace('_', ' ').title() for key in unit.lore_skills))
        if kit == 'bard' and unit.magical_discoveries:
            view.gains.append('Magical Discoveries: ' + ', '.join(key.replace('_', ' ').title() for key in unit.magical_discoveries))
        if kit == 'sorcerer' and unit.metamagic_choices:
            view.gains.append('Metamagic: ' + ', '.join(key.replace('_', ' ').title() for key in unit.metamagic_choices))
        if elem := unit.level_choices.get('elemental_affinity'):
            view.gains.append('Elemental Affinity: ' + elem.title())
        if bs := unit.level_choices.get('blessed_strikes'):
            view.gains.append('Blessed Strikes: ' + bs.replace('_', ' ').title())
        if ef := unit.level_choices.get('elemental_fury'):
            view.gains.append('Elemental Fury: ' + ef.replace('_', ' ').title())
        if style2 := unit.level_choices.get('additional_fighting_style'):
            view.gains.append('Additional Fighting Style: ' + style2.replace('_', ' ').title())
        if kit == 'ranger' and unit.hunters_prey:
            view.gains.append("Hunter's Prey: " + unit.hunters_prey.replace('_', ' ').title())
        if dt := unit.level_choices.get('defensive_tactics'):
            view.gains.append('Defensive Tactics: ' + dt.replace('_', ' ').title())
        if unit.languages:
            view.gains.append('Languages: ' + ', '.join(key.replace('_', ' ').title() for key in unit.languages))
        if forms := known_forms(unit):
            view.gains.append('Known Wild Shape forms — ' + ', '.join(form.label for form in forms))
        from srd.c5_species import species_summary_lines
        view.gains.extend(species_summary_lines(unit))
        if invs := unit.level_choices.get('warlock_invocations'):
            view.gains.append('Eldritch Invocations: ' + ', '.join(i.replace('_', ' ').title() for i in invs.split(',') if i))
        for arc_rank in (6, 7, 8, 9):
            if arc := unit.level_choices.get(f'mystic_arcanum_{arc_rank}'):
                view.gains.append(f'Mystic Arcanum (L{arc_rank}): ' + arc.replace('_', ' ').title())
        if fr := unit.level_choices.get('fiendish_resilience'):
            view.gains.append('Fiendish Resilience: ' + fr.title())
        sm1 = unit.level_choices.get('spell_mastery_1')
        sm2 = unit.level_choices.get('spell_mastery_2')
        if sm1 or sm2:
            mastered = [s.replace('_', ' ').title() for s in (sm1, sm2) if s]
            view.gains.append('Spell Mastery (at will): ' + ', '.join(mastered))
        if sig := unit.level_choices.get('signature_spells'):
            sigs = [s.strip().replace('_', ' ').title() for s in sig.split(',') if s.strip()]
            if sigs:
                view.gains.append('Signature Spells (1 free/SR each): ' + ', '.join(sigs))
        from srd.epic_boons import epic_boon_sheet_lines
        view.gains.extend(epic_boon_sheet_lines(unit))
        return view
    view.choices = choices_for(unit, target)
    if not gaining_level:
        allowed_same = SAME_LEVEL_CHOICE_IDS | same_level_choice_ids()
        view.choices = [group for group in view.choices if group.id in allowed_same]
        for group in view.choices:
            if not group.requires_option:
                group.optional = True
    pending = pending_view(unit)
    if gaining_level and pending is not None and pending.context == 'level':
        view.can_confirm = False
        view.reason = 'Finish your earlier spell choices first.'
    after = unit.model_copy(deep=True)
    advance_level(after, target)
    view.gains = [f'Maximum HP {unit.hp_max} → {after.hp_max} (+{after.hp_max - unit.hp_max})']
    if target in feat_levels_for(kit) and not feat_at_level(unit, target):
        view.gains.append('Chosen ability increases also update attack, armor and Constitution-based HP bonuses.')
    view.gains += class_features(view.class_id, target, previous=unit.class_level)
    if after.proficiency_bonus > unit.proficiency_bonus:
        view.gains.append(f'Proficiency Bonus {unit.proficiency_bonus} → {after.proficiency_bonus}')
    for rank in (1, 2, 3, 4, 5, 6, 7, 8, 9):
        old, new = getattr(unit, f'spell_slots_{rank}_max'), getattr(after, f'spell_slots_{rank}_max')
        if new > old:
            view.gains.append(f'Level {rank} spell slots {old} → {new}')
    from srd.abilities import ABILITIES
    for key in after.granted_abilities:
        definition = ABILITIES.get(key)
        rank = definition.slot_level if definition else 0
        # Catalog grants include future spell ranks; only advertise newly usable capacity.
        if rank and not getattr(after, f'spell_slots_{rank}_max', 0):
            continue
        unlocked_rank = bool(rank and not getattr(unit, f'spell_slots_{rank}_max', 0))
        if key not in unit.granted_abilities or unlocked_rank:
            label = definition.label if definition else key.replace('_', ' ').title()
            if definition and definition.disabled_reason and key not in {'scholar', 'expertise', 'jack_of_all_trades', 'tactical_mind'}:
                if key != 'deft_explorer':
                    view.limitations.append(f'{label}: {definition.disabled_reason}')
                    continue
            view.gains.append(label)
    view.spells = pending_view(after) if gaining_level else None
    return view


def fighter_features(level, previous=0):
    """Fighter / Champion, rules/SRD_CC_v5.2.pdf; passive sheet evidence."""
    entries = {
        1: 'Second Wind: Bonus Action, heal 1d10 + Fighter level; Short Rest restores one use, Long Rest all.',
        2: 'Tactical Mind: optional +1d10 after a failed ability check; spends Second Wind only on success.',
        3: 'Champion: weapon and Unarmed Strike critical hits on 19–20; Advantage on Initiative and Strength (Athletics); optional half-Speed movement after a critical hit without Opportunity Attacks.',
        4: 'Second Wind capacity increases to three uses; spent uses remain spent.',
        5: 'Extra Attack (two attacks per Attack action on your turn) and Tactical Shift (optional half-Speed movement without Opportunity Attacks after Second Wind).',
        6: 'Level 6 feat (Ability Score Improvement or qualifying feat).',
        7: 'Champion: Additional Fighting Style (choose a second Fighting Style feat).',
        8: 'Level 8 feat.',
        9: 'Indomitable (1/Long Rest reroll a failed saving throw with a bonus equal to Fighter level) and Tactical Master (swap a weapon attack mastery property to Push, Sap, or Slow).',
        10: 'Champion: Heroic Warrior (gain Heroic Inspiration at combat turn start if lacking), Second Wind capacity increases to 4, and Weapon Mastery increases to 5.',
        11: 'Two Extra Attacks (three attacks per Attack action on your turn).',
        12: 'Level 12 feat.',
        13: 'Indomitable capacity increases to 2 uses and Studied Attacks (missing an attack gives Advantage on your next attack against that target before the end of your next turn).',
        14: 'Level 14 feat.',
        15: 'Champion: Superior Critical (weapon and Unarmed Strike attacks score a Critical Hit on a roll of 18–20).',
        16: 'Level 16 feat and Weapon Mastery increases to 6.',
        17: 'Action Surge capacity increases to 2 uses (still once per turn) and Indomitable increases to 3 uses.',
        18: 'Champion: Survivor (Defy Death: Advantage on Death Saving Throws and 18–20 counts as a 20; Heroic Rally: at the start of your turn while Bloodied with at least 1 HP, regain 5 + CON modifier HP).',
        19: 'Epic Boon feat (Level 19+).',
        20: 'Three Extra Attacks (four attacks per Attack action on your turn).',
    }
    return [text for gained, text in entries.items() if previous < gained <= level]


def wizard_features(level, previous=0):
    """Wizard / Evoker, rules/SRD_CC_v5.2.pdf; passive sheet evidence."""
    entries = {
        1: 'Arcane Recovery: once per Long Rest after a Short Rest, recover expended slots up to half your Wizard level (rounded up).',
        2: 'Scholar: Expertise in one proficient Arcana, History, Investigation, Medicine, Nature, or Religion skill.',
        3: 'Evoker: Evocation Savant adds two free Evocation spells (levels 1–2) to your spellbook; Potent Cantrip deals half damage on a miss or successful save, with no additional effect.',
        4: 'Fourth Wizard cantrip and Level 4 feat; spent slots stay spent.',
        5: 'Level 3 spell slots (2), Arcane Recovery up to 3 slot levels, and Memorize Spell (replace one prepared spell from your spellbook after a Short Rest).',
        6: 'Evoker: Sculpt Spells (protect 1 + spell level allies in Evocation area spells: auto-succeed and take 0 damage on half-damage saves).',
        7: 'Level 4 spell slot (1) and Arcane Recovery up to 4 slot levels.',
        8: 'Level 8 feat and second Level 4 spell slot.',
        9: 'Level 5 spell slot (1) and Arcane Recovery up to 5 slot levels.',
        10: 'Evoker: Empowered Evocation (+Intelligence modifier to one damage roll of a Wizard Evocation spell) and fifth Wizard cantrip.',
        11: 'Level 6 spell slot (1) and Arcane Recovery up to 6 slot levels (max slot rank 5).',
        12: 'Level 12 feat.',
        13: 'Level 7 spell slot (1) and Arcane Recovery up to 7 slot levels (max slot rank 5).',
        14: 'Evoker: Overchannel (deal maximum damage with a level 1–5 Wizard spell; 1st use per Long Rest is free, subsequent uses inflict (1 + prior uses)d12 unresistable Necrotic damage per spell level).',
        15: 'Level 8 spell slot (1) and Arcane Recovery up to 8 slot levels (max slot rank 5).',
        16: 'Level 16 feat.',
        17: 'Level 9 spell slot (1) and Arcane Recovery up to 9 slot levels (max slot rank 5).',
        18: 'Spell Mastery (choose one L1 and one L2 Action spell from your spellbook to keep always prepared and cast at will at base level; swap one on a Long Rest) and third Level 5 spell slot.',
        19: 'Epic Boon feat (Level 19+) and second Level 6 spell slot.',
        20: 'Signature Spells (choose two L3 spells from your spellbook as always prepared, castable once each at L3 without a slot per Short or Long Rest) and second Level 7 spell slot.',
    }
    return [text for gained, text in entries.items() if previous < gained <= level]


def barbarian_features(level, previous=0):
    """Barbarian / Path of the Berserker, rules/SRD_CC_v5.2.pdf; passive sheet evidence."""
    entries = {
        1: 'Rage (2 uses, +2 Strength attack damage, Bludgeoning/Piercing/Slashing resistance, Strength Advantage), Unarmored Defense (10 + DEX + CON, Shield allowed), and two Melee Weapon Masteries.',
        2: 'Danger Sense (Advantage on Dexterity saves unless Incapacitated) and Reckless Attack (first attack roll on turn gives Advantage on Strength attacks and against you until next turn).',
        3: 'Path of the Berserker: Frenzy (+2d6 extra damage on first Strength-based hit on your turn while Raging and using Reckless Attack); Primal Knowledge (extra skill; optional Strength checks while Raging); Rage capacity increases to 3.',
        4: 'Third Melee Weapon Mastery and Level 4 feat; spent Rage uses stay spent.',
        5: 'Extra Attack (two attacks per Attack action on your turn) and Fast Movement (+10 ft Speed while not wearing Heavy armor).',
        6: 'Path of the Berserker: Mindless Rage (Immunity to Charmed and Frightened while Raging; entering Rage ends existing Charmed/Frightened) and Rage capacity increases to 4.',
        7: 'Feral Instinct (Advantage on Initiative) and Instinctive Pounce (move up to half Speed when entering Rage).',
        8: 'Level 8 feat.',
        9: 'Brutal Strike (forgo Reckless Advantage on one Strength attack for +1d10 damage plus Forceful Blow or Hamstring Blow) and Rage Damage increases to +3 (Frenzy scales to 3d6).',
        10: 'Path of the Berserker: Retaliation (Reaction melee attack against a creature within 5 feet that damages you) and fourth Melee Weapon Mastery.',
        11: 'Relentless Rage (when dropping to 0 HP while Raging, DC 10 Constitution save [+5 per repeat, resets on Short/Long Rest] to remain at 2 × Barbarian level HP).',
        12: 'Level 12 feat and Rage capacity increases to 5.',
        13: 'Improved Brutal Strike (adds Staggering Blow [Disadvantage on next save and no Opportunity Attacks] and Sundering Blow [+5 on next ally attack roll]).',
        14: 'Path of the Berserker: Intimidating Presence (Bonus Action, 1/Long Rest or expend a Rage: 30-ft Emanation WIS save or Frightened for 1 minute).',
        15: 'Persistent Rage (once per Long Rest regain all expended Rage uses when rolling Initiative; Rage lasts 10 minutes without needing extension unless Unconscious or wearing Heavy armor).',
        16: 'Level 16 feat and Rage Damage increases to +4 (Frenzy scales to 4d6).',
        17: 'Improved Brutal Strike (extra damage increases to 2d10 and you can apply two Brutal Strike effects) and Rage capacity increases to 6.',
        18: 'Indomitable Might (if a Strength check or Strength saving throw total is less than your Strength score, use your Strength score instead).',
        19: 'Epic Boon feat (Level 19+).',
        20: 'Primal Champion (Strength and Constitution scores increase by 4, to a maximum of 25).',
    }
    return [text for gained, text in entries.items() if previous < gained <= level]


def rogue_features(level, previous=0):
    """Rogue / Thief, rules/SRD_CC_v5.2.pdf; passive sheet evidence."""
    entries = {
        1: "Expertise in two skills, Sneak Attack (1d6), Thieves' Cant plus one additional language, and two Weapon Masteries.",
        2: 'Cunning Action: Bonus Action Dash, Disengage, or Hide.',
        3: 'Thief: Steady Aim (Bonus Action before moving for Advantage, Speed 0), Fast Hands (Bonus Action eligible objects/magic items/authored checks), Second-Story Work (Climb Speed equals Speed; Dexterity for authored jumps); Sneak Attack increases to 2d6.',
        4: 'Level 4 feat; spent resources stay spent.',
        5: 'Sneak Attack increases to 3d6; Cunning Strike (forgo 1d6 Sneak Attack for Poison, Trip, or Withdraw); Uncanny Dodge (Reaction to halve damage from a seen attack).',
        6: 'Expertise in two additional proficient skills.',
        7: 'Evasion (Dexterity half-damage saves deal 0 on success and half on failure), Reliable Talent (treat d20 rolls of 9 or lower as 10 on proficient ability checks), and Sneak Attack increases to 4d6.',
        8: 'Level 8 feat.',
        9: 'Thief: Supreme Sneak (Cunning Strike Stealth Attack for 1d6 keeps Hide Invisible when ending turn behind Three-Quarters or Total Cover) and Sneak Attack increases to 5d6.',
        10: 'Level 10 feat.',
        11: 'Improved Cunning Strike (apply up to two Cunning Strike effects per Sneak Attack) and Sneak Attack increases to 6d6.',
        12: 'Level 12 feat.',
        13: 'Thief: Use Magic Device (4 attunement slots; roll 1d6 on charge use to preserve charges on a 6; read any Spell Scroll via Intelligence, DC 10 + level for L2+) and Sneak Attack increases to 7d6.',
        14: 'Devious Strikes (adds Daze [2d6, CON save], Knock Out [6d6, CON save Unconscious], and Obscure [3d6, DEX save Blinded] to Cunning Strike).',
        15: 'Slippery Mind (gain proficiency in Wisdom and Charisma saving throws) and Sneak Attack increases to 8d6.',
        16: 'Level 16 feat.',
        17: "Thief: Thief's Reflexes (take two turns during the first round of any combat: at your normal Initiative and at Initiative minus 10) and Sneak Attack increases to 9d6.",
        18: 'Elusive (no attack roll can have Advantage against you while you are not Incapacitated).',
        19: 'Epic Boon feat (Level 19+) and Sneak Attack increases to 10d6.',
        20: 'Stroke of Luck (1/Short or Long Rest: turn a failed D20 Test into a roll of 20).',
    }
    return [text for gained, text in entries.items() if previous < gained <= level]


def bard_features(level, previous=0):
    """Bard / College of Lore, rules/SRD_CC_v5.2.pdf; passive sheet evidence."""
    entries = {
        1: 'Bardic Inspiration (d6, Charisma modifier uses, minimum 1; recovered on Long Rest) and Bard Spellcasting.',
        2: 'Expertise in two skills and Jack of All Trades (half proficiency bonus on untrained skill checks).',
        3: 'College of Lore: three additional skill proficiencies and Cutting Words (optional Reaction and Bardic Inspiration use within 60 feet).',
        4: 'Third Bard cantrip and Level 4 feat; spent slots and Inspiration stay spent.',
        5: 'Level 3 spell slots (2), Bardic Inspiration die increases to d8, and Font of Inspiration (regain all Inspiration on Short Rest, or spend a spell slot with no action for one use).',
        6: 'College of Lore: Magical Discoveries (two always-prepared spells from the Cleric, Druid, or Wizard spell lists).',
        7: 'Countercharm (Reaction within 30 feet to reroll a failed saving throw against Charmed or Frightened with Advantage) and Level 4 spell slot (1).',
        8: 'Level 8 feat and second Level 4 spell slot.',
        9: 'Expertise in two additional proficient skills and Level 5 spell slot (1).',
        10: 'Magical Secrets (new or replaced prepared spells may draw from Bard, Cleric, Druid, or Wizard lists), Bardic Inspiration die increases to d10, and fourth Bard cantrip.',
        11: 'Level 6 spell slot (1).',
        12: 'Level 12 feat.',
        13: 'Level 7 spell slot (1).',
        14: 'College of Lore: Peerless Skill (when you fail an ability check or attack roll, roll Bardic Inspiration and add it; if it still fails, the use is not expended).',
        15: 'Bardic Inspiration die increases to d12 and Level 8 spell slot (1).',
        16: 'Level 16 feat.',
        17: 'Level 9 spell slot (1).',
        18: 'Superior Inspiration (when you roll Initiative with fewer than 2 Bardic Inspiration uses, regain uses until you have 2) and third Level 5 spell slot.',
        19: 'Epic Boon feat (Level 19+) and second Level 6 spell slot.',
        20: 'Words of Creation (Power Word Heal and Power Word Kill are always prepared and can affect a second creature within 10 feet of the first) and second Level 7 spell slot.',
    }
    return [text for gained, text in entries.items() if previous < gained <= level]


def cleric_features(level, previous=0):
    """Cleric / Life Domain, rules/SRD_CC_v5.2.pdf; passive sheet evidence."""
    entries = {
        1: 'Cleric Spellcasting and Divine Order (Protector heavy armor/martial weapons or Thaumaturge extra cantrip and Wisdom bonus to Arcana/Religion).',
        2: 'Channel Divinity (2 uses; Short Rest restores one, Long Rest all): Divine Spark (heal or Radiant/Necrotic) and Turn Undead.',
        3: 'Life Domain: always-prepared domain spells, Disciple of Life (+2 + slot level on slotted casting-turn healing), and Preserve Life (5 × Cleric level HP within 30 feet, up to half maximum HP).',
        4: 'Extra Cleric cantrip and Level 4 feat; spent slots and Channel Divinity stay spent.',
        5: 'Level 3 spell slots (2), Sear Undead (optional WIS-mod d8 Radiant damage to Undead failing Turn Undead without ending the turn), and Life Domain spells (Mass Healing Word, Revivify).',
        6: 'Life Domain: Blessed Healer (when you cast a slotted healing spell on another creature, you also regain 2 + slot level HP) and Channel Divinity increases to 3 uses.',
        7: 'Blessed Strikes (choose Divine Strike +1d8 Necrotic/Radiant 1/turn on weapon hit or Potent Spellcasting +WIS to Cleric cantrip damage), Level 4 spell slot (1), and Life Domain spells (Aura of Life, Death Ward).',
        8: 'Level 8 feat and second Level 4 spell slot.',
        9: 'Level 5 spell slot (1) and Life Domain spells (Greater Restoration, Mass Cure Wounds).',
        10: 'Divine Intervention (Magic action, 1/Long Rest: cast any non-Reaction level 5 or lower Cleric spell without a slot or Material components) and fifth Cleric cantrip.',
        11: 'Level 6 spell slot (1).',
        12: 'Level 12 feat.',
        13: 'Level 7 spell slot (1) and Divine Spark scales to 3d8.',
        14: 'Improved Blessed Strikes (Divine Strike increases to 2d8; Potent Spellcasting grants 2 × Wisdom modifier Temporary HP to you or an ally within 60 feet).',
        15: 'Level 8 spell slot (1).',
        16: 'Level 16 feat.',
        17: 'Life Domain: Supreme Healing (use the highest number possible for every die rolled to restore Hit Points with a spell or Channel Divinity) and Level 9 spell slot (1).',
        18: 'Channel Divinity increases to 4 uses, Divine Spark scales to 4d8, and third Level 5 spell slot.',
        19: 'Epic Boon feat (Level 19+) and second Level 6 spell slot.',
        20: 'Greater Divine Intervention (Divine Intervention can cast Wish, locking Divine Intervention for 2d4 Long Rests) and second Level 7 spell slot.',
    }
    return [text for gained, text in entries.items() if previous < gained <= level]


def sorcerer_features(level, previous=0):
    """Sorcerer / Draconic Sorcery, rules/SRD_CC_v5.2.pdf; passive sheet evidence."""
    entries = {
        1: 'Innate Sorcery (2 uses/Long Rest: Bonus Action for 1 minute, +1 spell save DC and Advantage on Sorcerer spell attacks) and Sorcerer Spellcasting.',
        2: 'Font of Magic (Sorcery Points equal to Sorcerer level, Long Rest) and two Metamagic options (all ten SRD options wired).',
        3: 'Draconic Sorcery: always-prepared Draconic spells and Draconic Resilience (+1 HP per Sorcerer level; unarmored AC 10 + DEX + CHA).',
        4: 'Fifth Sorcerer cantrip, Sorcery Point capacity increases to 4, and Level 4 feat; spent slots and points stay spent.',
        5: 'Level 3 spell slots (2), Sorcery Point capacity 5 with Font tier-3 conversion, Sorcerous Restoration (up to 2 SP after a Short Rest, 1/Long Rest), and Draconic spells (Fear, Fly).',
        6: 'Draconic Sorcery: Elemental Affinity (choose Acid, Cold, Fire, Lightning, or Poison for Resistance and +Charisma modifier to one matching spell damage roll) and Sorcery Point capacity 6.',
        7: 'Sorcery Incarnate (spend 2 SP to activate Innate Sorcery when empty and apply up to two Metamagic options per spell while active), Level 4 spell slot (1), Font tier-4 creation (6 SP), and Draconic spells (Arcane Eye, Charm Monster).',
        8: 'Level 8 feat, second Level 4 spell slot, and Sorcery Point capacity 8.',
        9: 'Level 5 spell slot (1), Font tier-5 creation (7 SP), Sorcery Point capacity 9, and Draconic spells (Legend Lore, Summon Dragon).',
        10: 'Two additional Metamagic options (4 total), sixth Sorcerer cantrip, and Sorcery Point capacity 10.',
        11: 'Level 6 spell slot (1) and Sorcery Point capacity 11.',
        12: 'Level 12 feat and Sorcery Point capacity 12.',
        13: 'Level 7 spell slot (1) and Sorcery Point capacity 13.',
        14: 'Draconic Sorcery: Dragon Wings (Bonus Action, 1/Long Rest or 3 SP: gain Fly Speed 60 ft for 1 hour) and Sorcery Point capacity 14.',
        15: 'Level 8 spell slot (1) and Sorcery Point capacity 15.',
        16: 'Level 16 feat and Sorcery Point capacity 16.',
        17: 'Two additional Metamagic options (6 total), Level 9 spell slot (1), and Sorcery Point capacity 17.',
        18: 'Draconic Sorcery: Dragon Companion (cast Summon Dragon without Material components, 1/Long Rest free, with optional 1-minute non-Concentration mode), third Level 5 slot, and Sorcery Point capacity 18.',
        19: 'Epic Boon feat (Level 19+), second Level 6 spell slot, and Sorcery Point capacity 19.',
        20: 'Arcane Apotheosis (while Innate Sorcery is active, use one Metamagic option per turn without spending Sorcery Points), second Level 7 slot, and Sorcery Point capacity 20.',
    }
    return [text for gained, text in entries.items() if previous < gained <= level]


def paladin_features(level, previous=0):
    """Paladin / Oath of Devotion, rules/SRD_CC_v5.2.pdf; passive sheet evidence."""
    entries = {
        1: 'Lay On Hands (5 × Paladin level HP pool, Long Rest), Paladin Spellcasting, and two Weapon Masteries.',
        2: "Fighting Style (or Blessed Warrior cantrips) and Paladin's Smite (Divine Smite always prepared + 1 free cast/Long Rest).",
        3: 'Oath of Devotion: Channel Divinity (2 uses; Short Rest restores one, Long Rest all) for Divine Sense and Sacred Weapon, plus always-prepared Oath spells.',
        4: 'Lay On Hands pool increases to 20 and Level 4 feat; spent slots, pool, and Channel Divinity stay spent.',
        5: 'Extra Attack (two attacks per Attack action), Level 2 spell slots (2), Lay On Hands 25 HP, Faithful Steed (Find Steed always prepared + 1 free/Long Rest), and Oath of Devotion spells (Aid, Zone of Truth).',
        6: 'Aura of Protection (10-foot Emanation adding Charisma modifier, minimum +1, to saving throws for you and allies while not Incapacitated) and Lay On Hands 30 HP.',
        7: 'Oath of Devotion: Aura of Devotion (Immunity to Charmed inside Aura of Protection), third Level 2 spell slot, and Lay On Hands 35 HP.',
        8: 'Level 8 feat and Lay On Hands 40 HP.',
        9: 'Abjure Foes (Magic action, 1 Channel Divinity: up to Charisma modifier foes within 60 feet make WIS save or are Frightened and restricted), Level 3 spell slots (2), Oath spells (Beacon of Hope, Dispel Magic), and Lay On Hands 45 HP.',
        10: 'Aura of Courage (Immunity to Frightened inside Aura of Protection) and Lay On Hands 50 HP.',
        11: 'Radiant Strikes (+1d8 Radiant damage on every melee weapon or Unarmed Strike hit), Channel Divinity increases to 3 uses, third Level 3 spell slot, and Lay On Hands 55 HP.',
        12: 'Level 12 feat and Lay On Hands 60 HP.',
        13: 'Level 4 spell slot (1), Oath of Devotion spells (Freedom of Movement, Guardian of Faith), and Lay On Hands 65 HP.',
        14: 'Restoring Touch (Lay On Hands can spend 5 HP per condition to remove Blinded, Charmed, Deafened, Frightened, Paralyzed, or Stunned) and Lay On Hands 70 HP.',
        15: 'Oath of Devotion: Smite of Protection (casting Divine Smite grants Half Cover to you and allies inside Aura of Protection until the start of your next turn), second Level 4 slot, and Lay On Hands 75 HP.',
        16: 'Level 16 feat and Lay On Hands 80 HP.',
        17: 'Level 5 spell slot (1), third Level 4 slot, Oath of Devotion spells (Commune, Flame Strike), and Lay On Hands 85 HP.',
        18: 'Aura Expansion (Aura of Protection radius increases to 30 feet) and Lay On Hands 90 HP.',
        19: 'Epic Boon feat (Level 19+), second Level 5 spell slot, and Lay On Hands 95 HP.',
        20: 'Oath of Devotion: Holy Nimbus (Bonus Action, 1/Long Rest or L5 slot, 10 min: Advantage on saves vs Fiends/Undead, enemies starting turn in aura take CHA + Proficiency Bonus Radiant damage, bright Sunlight) and Lay On Hands 100 HP.',
    }
    return [text for gained, text in entries.items() if previous < gained <= level]


def ranger_features(level, previous=0):
    """Ranger / Hunter, rules/SRD_CC_v5.2.pdf; passive sheet evidence."""
    entries = {
        1: "Favored Enemy (Hunter's Mark always prepared + 2 free casts/Long Rest), Ranger Spellcasting, and two Weapon Masteries.",
        2: 'Deft Explorer (one skill Expertise and two languages) and Fighting Style (or Druidic Warrior cantrips).',
        3: "Hunter: Hunter's Lore (reveals immunities/resistances/vulnerabilities of marked prey) and Hunter's Prey (Colossus Slayer or Horde Breaker; swappable after a Short or Long Rest).",
        4: 'Level 4 feat; spent slots and Favored Enemy uses stay spent.',
        5: "Extra Attack (two attacks per Attack action), Level 2 spell slots (2), and Favored Enemy increases to 3 free casts of Hunter's Mark per Long Rest.",
        6: 'Roving (+10 ft Speed while not wearing Heavy armor, plus Climb Speed and Swim Speed equal to Speed).',
        7: 'Hunter: Defensive Tactics (Escape the Horde or Multiattack Defense; swappable after a Short or Long Rest) and third Level 2 spell slot.',
        8: 'Level 8 feat.',
        9: "Expertise in two additional proficient skills, Level 3 spell slots (2), and Favored Enemy increases to 4 free casts of Hunter's Mark per Long Rest.",
        10: 'Tireless (Magic action for 1d8 + WIS Temporary HP, WIS modifier uses/Long Rest; Short Rest reduces Exhaustion by 1).',
        11: "Hunter: Superior Hunter's Prey (once per turn deal Hunter's Mark extra damage to a second creature within 30 feet of marked prey) and third Level 3 spell slot.",
        12: 'Level 12 feat.',
        13: "Relentless Hunter (taking damage can't break your Concentration on Hunter's Mark), Level 4 spell slot (1), and Favored Enemy increases to 5 free casts.",
        14: "Nature's Veil (Bonus Action, WIS modifier/Long Rest: become Invisible until the end of your next turn).",
        15: "Hunter: Superior Hunter's Defense (Reaction when you take damage: gain Resistance to that damage type until the end of the current turn) and second Level 4 spell slot.",
        16: 'Level 16 feat.',
        17: "Precise Hunter (Advantage on attack rolls against your Hunter's Mark target), Level 5 spell slot (1), third Level 4 slot, and Favored Enemy increases to 6 free casts.",
        18: 'Feral Senses (gain Blindsight with a range of 30 feet).',
        19: 'Epic Boon feat (Level 19+) and second Level 5 spell slot.',
        20: "Foe Slayer (Hunter's Mark extra damage die increases from d6 to d10).",
    }
    return [text for gained, text in entries.items() if previous < gained <= level]


def druid_features(level, previous=0):
    """Druid / Circle of the Land, rules/SRD_CC_v5.2.pdf; passive sheet evidence."""
    entries = {
        1: 'Druidic (language + Speak with Animals always prepared), Herbalism Kit, Primal Order (Warden medium armor/martial weapons or Magician extra cantrip and Wisdom bonus to Arcana/Nature), and Druid Spellcasting.',
        2: 'Wild Shape forms: Wolf and Rat. Two uses. A Short Rest restores one use, and a Long Rest restores both. Wild Companion can spend a Wild Shape use or a spell slot to summon a Fey Owl until a Long Rest.',
        3: "Circle of the Land: chosen land terrain spells (swappable on Long Rest) and Land's Aid (spend Wild Shape for 10-ft Sphere 2d6 Necrotic CON save + chosen ally 2d6 heal).",
        4: 'Black Bear Wild Shape form, one more Druid cantrip, and a level 4 feat.',
        5: 'Level 3 spell slots (2), Wild Resurgence (spend a spell slot for Wild Shape when empty, or 1/Long Rest spend Wild Shape for a Level 1 slot), and Circle of the Land Level 5 spell.',
        6: 'Circle of the Land: Natural Recovery (1/Long Rest cast a Circle Spell without a slot, plus 1/Long Rest after a Short Rest recover expended slots up to half Druid level rounded up, max rank 5) and Wild Shape increases to 3 uses.',
        7: 'Elemental Fury (choose Potent Spellcasting +WIS to Druid cantrips or Primal Strike +1d8 Cold/Fire/Lightning/Thunder 1/turn on weapon or Wild Shape hit), Level 4 spell slot (1), and Circle of the Land Level 7 spell.',
        8: 'Level 8 feat, second Level 4 spell slot, and Wild Shape upgrade (8 Known Forms, Max CR 1, Fly Speed allowed).',
        9: 'Level 5 spell slot (1) and Circle of the Land Level 9 spell.',
        10: "Circle of the Land: Nature's Ward (Immunity to Poisoned and Resistance by chosen Land), Land's Aid increases to 3d6, and fourth Druid cantrip.",
        11: 'Level 6 spell slot (1).',
        12: 'Level 12 feat.',
        13: 'Level 7 spell slot (1).',
        14: "Circle of the Land: Nature's Sanctuary (Magic action, 1 Wild Shape: 15-ft Cube within 120 ft for 1 min granting Half Cover and Nature's Ward Resistance, Bonus Action move 60 ft) and Land's Aid increases to 4d6.",
        15: 'Improved Elemental Fury (Potent Spellcasting adds 300 ft to Druid cantrip range; Primal Strike increases to 2d8) and Level 8 spell slot (1).',
        16: 'Level 16 feat.',
        17: 'Wild Shape increases to 4 uses and Level 9 spell slot (1).',
        18: 'Beast Spells (cast spells while in Wild Shape unless they require costly or consumed Material components) and third Level 5 spell slot.',
        19: 'Epic Boon feat (Level 19+) and second Level 6 spell slot.',
        20: 'Archdruid (Evergreen Wild Shape: regain 1 use on Initiative if at 0; Nature Magician: 1/Long Rest convert Wild Shape uses into one slot of level 2 × uses) and second Level 7 spell slot.',
    }
    return [text for gained, text in entries.items() if previous < gained <= level]


def monk_features(level, previous=0):
    """Monk / Warrior of the Open Hand, rules/SRD_CC_v5.2.pdf pp. 49–52."""
    entries = {
        1: 'Martial Arts (1d6 unarmed/Monk weapons, Dexterity attacks, Bonus Unarmed Strike) and Unarmored Defense (10 + DEX + WIS).',
        2: "Monk's Focus (Focus Points = Monk level, Short/Long Rest: Flurry of Blows, Patient Defense, Step of the Wind), Unarmored Movement (+10 ft), and Uncanny Metabolism (1/Long Rest).",
        3: 'Deflect Attacks (Reaction reduce B/P/S damage by 1d10 + DEX + Monk level; 1 FP redirect) and Warrior of the Open Hand (Open Hand Technique: Addle, Push 15 ft, or Topple Prone on Flurry hits).',
        4: 'Level 4 feat and Slow Fall (Reaction reduce fall damage by 5 × Monk level).',
        5: 'Extra Attack (two attacks per Attack action), Stunning Strike (1/turn 1 FP CON save → Stunned or half speed + Advantage), and Martial Arts die increases to 1d8.',
        6: 'Empowered Strikes (Unarmed Strikes can deal Force damage), Wholeness of Body (Bonus Action heal 1d8 + WIS, WIS/Long Rest), and Unarmored Movement increases to +15 ft.',
        7: 'Evasion (Dexterity half-damage saves deal 0 on success and half on failure).',
        8: 'Level 8 feat.',
        9: 'Acrobatic Movement (move along vertical surfaces and across liquids while unarmored).',
        10: 'Heightened Focus (3 Flurry strikes, 2×MA die Temp HP on Patient Defense, carry ally on Step of the Wind), Self-Restoration (clear Charmed/Frightened/Poisoned at turn end), and Unarmored Movement +20 ft.',
        11: 'Warrior of the Open Hand: Fleet Step (free Step of the Wind after any other Bonus Action) and Martial Arts die increases to 1d10.',
        12: 'Level 12 feat.',
        13: 'Deflect Energy (Deflect Attacks now works against attacks dealing any damage type).',
        14: 'Disciplined Survivor (proficiency in all saving throws including Death Saving Throws; spend 1 Focus Point to reroll a failed save) and Unarmored Movement increases to +25 ft.',
        15: 'Perfect Focus (when you roll Initiative without using Uncanny Metabolism and have 3 or fewer Focus Points, restore Focus Points to 4).',
        16: 'Level 16 feat.',
        17: 'Warrior of the Open Hand: Quivering Palm (spend 4 Focus Points on an Unarmed Strike hit to set lethal vibrations; spend an Action or forgo one attack for CON save 10d12 Force, half on success) and Martial Arts die increases to 1d12.',
        18: 'Superior Defense (3 Focus Points at the start of your turn: 1 minute Resistance to all damage except Force) and Unarmored Movement increases to +30 ft.',
        19: 'Epic Boon feat (Level 19+).',
        20: 'Body and Mind (Dexterity and Wisdom scores increase by 4, to a maximum of 25).',
    }
    return [text for gained, text in entries.items() if previous < gained <= level]


def warlock_features(level, previous=0):
    """Warlock / Fiend Patron, rules/SRD_CC_v5.2.pdf pp. 70–76."""
    entries = {
        1: 'Pact Magic (1 Level-1 slot recovering on Short/Long Rest) and Eldritch Invocations (1 invocation).',
        2: 'Magical Cunning (1/Long Rest regain half max Pact slots rounded up), second Pact slot, and 3 total Eldritch Invocations.',
        3: "Fiend Patron: Dark One's Blessing (CHA + Warlock level Temp HP when a foe within 10 ft drops to 0 HP), Fiend Spells (Burning Hands, Command, Scorching Ray, Suggestion), and Level-2 Pact slots.",
        4: 'Third Warlock cantrip and Level 4 feat.',
        5: 'Level-3 Pact slots, 5 total Eldritch Invocations (unlocks Thirsting Blade, Eldritch Smite), and Fiend Spells (Fireball, Stinking Cloud).',
        6: "Fiend Patron: Dark One's Own Luck (+1d10 to ability check or saving throw, CHA/Long Rest).",
        7: 'Level-4 Pact slots, 6 total Eldritch Invocations, and Fiend Spells (Fire Shield, Wall of Fire).',
        8: 'Level 8 feat.',
        9: 'Contact Patron (Contact Other Plane always prepared, 1/Long Rest free & auto-save), Level-5 Pact slots, 7 total Invocations (unlocks Lifedrinker), and Fiend Spells (Geas, Insect Plague).',
        10: 'Fiend Patron: Fiendish Resilience (choose any non-Force damage Resistance on Short/Long Rest) and fourth Warlock cantrip.',
        11: 'Mystic Arcanum (choose one Level-6 Warlock spell castable 1/Long Rest without a slot) and third Level-5 Pact slot.',
        12: 'Level 12 feat and 8 total Eldritch Invocations (unlocks Devouring Blade).',
        13: 'Mystic Arcanum (Level 7 Warlock spell, 1/Long Rest without a slot).',
        14: 'Fiend Patron: Hurl Through Hell (1/turn on attack hit, 1/Long Rest or Pact slot: CHA save or 8d10 Psychic [0 vs Fiends] and banished/Incapacitated until end of your next turn).',
        15: 'Mystic Arcanum (Level 8 Warlock spell, 1/Long Rest) and 9 total Eldritch Invocations (unlocks Witch Sight).',
        16: 'Level 16 feat.',
        17: 'Mystic Arcanum (Level 9 Warlock spell, 1/Long Rest), fourth Level-5 Pact slot, and Eldritch Blast scales to 4 beams.',
        18: '10 total Eldritch Invocations.',
        19: 'Epic Boon feat (Level 19+).',
        20: 'Eldritch Master (Magical Cunning now regains all expended Pact Magic spell slots).',
    }
    return [text for gained, text in entries.items() if previous < gained <= level]


_CLASS_FEATURES = {
    'fighter': fighter_features,
    'wizard': wizard_features,
    'barbarian': barbarian_features,
    'rogue': rogue_features,
    'bard': bard_features,
    'cleric': cleric_features,
    'sorcerer': sorcerer_features,
    'paladin': paladin_features,
    'ranger': ranger_features,
    'druid': druid_features,
    'monk': monk_features,
    'warlock': warlock_features,
}


def class_features(class_id: str, level: int, previous: int = 0) -> list[str]:
    fn = _CLASS_FEATURES.get(class_id)
    return fn(level, previous=previous) if fn else []
