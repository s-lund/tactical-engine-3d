"""Player spell access. Classes → Spellcasting/Spellbook, SRD_CC_v5.2.pdf.

Class spell-list metadata is extracted from that PDF; SRD-derived data: NOTICE.
Runtime demos intentionally use their existing broad grants.
"""
from __future__ import annotations

import json
from pathlib import Path

from models import SpellChoiceView, SpellOptionView, SpellSelection, Unit

SPELLS = json.loads(Path(__file__).with_name('spell_lists.json').read_text(encoding='utf-8'))['spells']
# Prepared Spells columns L1–L20, Classes Features tables, rules/SRD_CC_v5.2.pdf.
PREPARED = {
    'wizard':   (4, 5, 6, 7, 9, 10, 11, 12, 14, 15, 16, 16, 17, 18, 19, 21, 22, 23, 24, 25),
    'cleric':   (4, 5, 6, 7, 9, 10, 11, 12, 14, 15, 16, 16, 17, 17, 18, 18, 19, 20, 21, 22),
    'druid':    (4, 5, 6, 7, 9, 10, 11, 12, 14, 15, 16, 16, 17, 17, 18, 18, 19, 20, 21, 22),
    'bard':     (4, 5, 6, 7, 9, 10, 11, 12, 14, 15, 16, 16, 17, 17, 18, 18, 19, 20, 21, 22),
    'sorcerer': (2, 4, 6, 7, 9, 10, 11, 12, 14, 15, 16, 16, 17, 17, 18, 18, 19, 20, 21, 22),
    'warlock':  (2, 3, 4, 5, 6,  7,  8,  9, 10, 10, 11, 11, 12, 12, 13, 13, 14, 14, 15, 15),
    'paladin':  (2, 3, 4, 5, 6,  6,  7,  7,  9,  9, 10, 10, 11, 11, 12, 12, 14, 14, 15, 15),
    'ranger':   (2, 3, 4, 5, 6,  6,  7,  7,  9,  9, 10, 10, 11, 11, 12, 12, 14, 14, 15, 15),
}
CANTRIPS = {'wizard': 3, 'cleric': 3, 'druid': 2, 'bard': 2, 'sorcerer': 4, 'warlock': 2}
LAND_SPELLS = {
    'arid': ['blur', 'burning_hands', 'fire_bolt'],
    'polar': ['fog_cloud', 'hold_person', 'ray_of_frost'],
    'temperate': ['misty_step', 'shocking_grasp', 'sleep'],
    'tropical': ['acid_splash', 'ray_of_sickness', 'web'],
}
# Classes → Druid → Circle of the Land Spells (Level 5/7/9), rules/SRD_CC_v5.2.pdf p46.
LAND_SPELLS_L5 = {
    'arid': ['fireball'],
    'polar': ['sleet_storm'],
    'temperate': ['lightning_bolt'],
    'tropical': ['stinking_cloud'],
}
LAND_SPELLS_L7 = {
    'arid': ['blight'],
    'polar': ['ice_storm'],
    'temperate': ['freedom_of_movement'],
    'tropical': ['polymorph'],
}
LAND_SPELLS_L9 = {
    'arid': ['wall_of_stone'],
    'polar': ['cone_of_cold'],
    'temperate': ['tree_stride'],
    'tropical': ['insect_plague'],
}
SUBCLASS_SPELLS = {
    'cleric': ['aid', 'bless', 'cure_wounds', 'lesser_restoration'],
    'paladin': ['protection_from_evil_and_good', 'shield_of_faith'],
    'sorcerer': ['alter_self', 'chromatic_orb', 'command', 'dragons_breath'],
    'warlock': ['burning_hands', 'command', 'scorching_ray', 'suggestion'],
}
# Level 5/7/9 subclass / class always-prepared grants, rules/SRD_CC_v5.2.pdf pp39-40, 55–56, 70, 76.
LEVEL_FIVE_SUBCLASS_SPELLS = {
    'cleric': ['mass_healing_word', 'revivify'],
    'sorcerer': ['fear', 'fly'],
    'paladin': ['aid', 'zone_of_truth', 'find_steed'],
    'warlock': ['fireball', 'stinking_cloud'],
}
LEVEL_SEVEN_SUBCLASS_SPELLS = {
    'cleric': ['aura_of_life', 'death_ward'],
    'sorcerer': ['arcane_eye', 'charm_monster'],
    'warlock': ['fire_shield', 'wall_of_fire'],
}
LEVEL_NINE_SUBCLASS_SPELLS = {
    'cleric': ['greater_restoration', 'mass_cure_wounds'],
    'sorcerer': ['legend_lore', 'summon_dragon'],
    'paladin': ['beacon_of_hope', 'dispel_magic'],
    'warlock': ['geas', 'insect_plague', 'contact_other_plane'],
}
# Paladin Oath of Devotion L13/L17 & Bard L20 Words of Creation, rules/SRD_CC_v5.2.pdf pp. 33, 56.
LEVEL_THIRTEEN_SUBCLASS_SPELLS = {
    'paladin': ['freedom_of_movement', 'guardian_of_faith'],
}
LEVEL_SEVENTEEN_SUBCLASS_SPELLS = {
    'paladin': ['commune', 'flame_strike'],
}
LEVEL_TWENTY_CLASS_SPELLS = {
    'bard': ['power_word_heal', 'power_word_kill'],
}


def land_spells_for(land: str, level: int) -> list[str]:
    result = list(LAND_SPELLS.get(land, ()))
    if level >= 5:
        result += LAND_SPELLS_L5.get(land, [])
    if level >= 7:
        result += [key for key in LAND_SPELLS_L7.get(land, []) if key in SPELLS]
    if level >= 9:
        result += [key for key in LAND_SPELLS_L9.get(land, []) if key in SPELLS]
    return result


def always_prepared(kit, level, land=(), *, magical_discoveries=(), level_choices=None):
    """Classes → always-prepared spells do not count against preparation; NOTICE."""
    from srd.kits import SANDBOX_BY_CLASS
    result = list(SANDBOX_BY_CLASS[kit].always_prepared)
    if level >= 3:
        result += SUBCLASS_SPELLS.get(kit, [])
        if kit == 'druid' and land:
            result += land_spells_for(land[0], level)
    if level >= 5:
        result += LEVEL_FIVE_SUBCLASS_SPELLS.get(kit, [])
    if level >= 7:
        result += [key for key in LEVEL_SEVEN_SUBCLASS_SPELLS.get(kit, []) if key in SPELLS]
    if level >= 9:
        result += [key for key in LEVEL_NINE_SUBCLASS_SPELLS.get(kit, []) if key in SPELLS]
    if level >= 13:
        result += [key for key in LEVEL_THIRTEEN_SUBCLASS_SPELLS.get(kit, []) if key in SPELLS]
    if level >= 17:
        result += [key for key in LEVEL_SEVENTEEN_SUBCLASS_SPELLS.get(kit, []) if key in SPELLS]
    if level >= 20:
        result += [key for key in LEVEL_TWENTY_CLASS_SPELLS.get(kit, []) if key in SPELLS]
    if kit == 'paladin' and level >= 2:
        result.append('divine_smite')
    if kit == 'bard' and level >= 6 and magical_discoveries:
        result += [key for key in magical_discoveries if key in SPELLS]
    lc = level_choices or {}
    if kit == 'wizard':
        if level >= 18:
            for mk in ('spell_mastery_1', 'spell_mastery_2'):
                sid = str(lc.get(mk, '') or '').strip()
                if sid and sid in SPELLS:
                    result.append(sid)
        if level >= 20:
            raw_sig = str(lc.get('signature_spells', '') or '').strip()
            for sid in (tok.strip() for tok in raw_sig.split(',') if tok.strip()):
                if sid in SPELLS:
                    result.append(sid)
    return list(dict.fromkeys(result))


def special_pools(kit, level, fighting_style=''):
    savant = [key for key in eligible('wizard', level) if SPELLS[key]['school'] == 'evocation'] if kit == 'wizard' and level >= 3 else []
    land = list(LAND_SPELLS) if kit == 'druid' and level >= 3 else []
    warrior = eligible('cleric' if fighting_style == 'blessed_warrior' else 'druid', level, cantrip=True) if level >= 2 and fighting_style in {'blessed_warrior', 'druidic_warrior'} else []
    return savant, land, warrior


def limits(kit: str, level: int, *, divine_order: str = '', primal_order: str = '') -> tuple[int, int, int]:
    if not 1 <= level <= 20:
        raise ValueError('Spell choices support levels 1–20.')
    nc = CANTRIPS.get(kit, 0)
    # Classes → Spellcasting / Features tables, rules/SRD_CC_v5.2.pdf: +1 cantrip at L4 and L10.
    nc += int(level >= 4 and kit in CANTRIPS)
    nc += int(level >= 10 and kit in CANTRIPS)
    nc += int(kit == 'cleric' and divine_order == 'thaumaturge')
    nc += int(kit == 'druid' and primal_order == 'magician')
    return nc, PREPARED.get(kit, (0,) * 20)[level - 1], (6 + 2 * (level - 1) if kit == 'wizard' else 0)


def max_spell_level_for(kit: str, level: int) -> int:
    """Highest spell slot rank available to `kit` at `level` (SRD 5.2 Features tables)."""
    if kit == 'warlock':
        from srd.c5_warlock import pact_slot_profile
        return pact_slot_profile(level)[1]
    if kit in {'paladin', 'ranger'}:
        if level >= 17:
            return 5
        if level >= 13:
            return 4
        if level >= 9:
            return 3
        return 2 if level >= 5 else 1
    return min(9, (level + 1) // 2)


def eligible(kit: str, level: int, *, cantrip: bool = False) -> list[str]:
    from srd.abilities import ABILITIES
    maximum = max_spell_level_for(kit, level)
    # Bard → Level 10: Magical Secrets (rules/SRD_CC_v5.2.pdf p32): prepared
    # spells may come from Bard, Cleric, Druid, or Wizard spell lists.
    allowed_lists = {'bard', 'cleric', 'druid', 'wizard'} if (kit == 'bard' and level >= 10 and not cantrip) else {kit}
    return [key for key, spell in SPELLS.items()
            if (allowed_lists & set(spell['classes'])) and key in ABILITIES
            and (spell['level'] == 0 if cantrip else 1 <= spell['level'] <= maximum)]


def magical_discoveries_pool(level: int, *, excluded: set[str] | None = None) -> list[str]:
    """College of Lore → Level 6: Magical Discoveries, rules/SRD_CC_v5.2.pdf p35.

    Cantrips or leveled spells (up to Bard's available slot rank) from Cleric,
    Druid, or Wizard spell lists.
    """
    from srd.abilities import ABILITIES
    maximum = max_spell_level_for('bard', level)
    blocked = set(excluded or ())
    sources = {'cleric', 'druid', 'wizard'}
    return [key for key, spell in SPELLS.items()
            if key not in blocked and key in ABILITIES
            and (sources & set(spell['classes']))
            and 0 <= spell['level'] <= maximum]


def recommended(kit: str, level: int = 1, *, previous: SpellSelection | None = None,
                divine_order: str = '', primal_order: str = '', fighting_style: str = '',
                excluded_spells: set[str] | None = None,
                magical_discoveries: tuple[str, ...] | list[str] = (),
                level_choices: dict[str, str] | None = None) -> SpellSelection:
    from srd.kits import SANDBOX_BY_CLASS
    from srd.abilities import ABILITIES
    blocked = set(excluded_spells or ())
    loadout = SANDBOX_BY_CLASS[kit]
    old = previous or SpellSelection(cantrips=list(loadout.cantrips), prepared=list(loadout.prepared))
    nc, np, nb = limits(kit, level, divine_order=divine_order, primal_order=primal_order)
    def fill(picks, pool, count):
        supported_first = sorted(pool, key=lambda key: bool(ABILITIES[key].disabled_reason) if key in ABILITIES else False)
        # Preserve existing player selections. Newly filled choices prefer live
        # consumers at creation, level gain, and first-time legacy choices.
        kept = [p for p in picks if p in pool]
        ordered = list(dict.fromkeys(kept + supported_first))
        if previous is None:
            ordered.sort(key=lambda key: bool(ABILITIES[key].disabled_reason) if key in ABILITIES else False)
        return ordered[:count]
    cantrip_pool = [key for key in eligible(kit, level, cantrip=True) if key not in blocked]
    nc = min(nc, len(cantrip_pool))
    pool = [key for key in eligible(kit, level) if key not in blocked]
    savant_pool, land_pool, warrior_pool = special_pools(kit, level, fighting_style)
    savant_pool = [key for key in savant_pool if key not in blocked]
    warrior_pool = [key for key in warrior_pool if key not in blocked]
    book = fill(old.spellbook + old.prepared, [key for key in pool if key not in old.savant], nb) if nb else []
    savant = fill(old.savant, [key for key in savant_pool if key not in book], 2) if savant_pool else []
    land = fill(old.land, land_pool, 1) if land_pool else []
    extra = set(always_prepared(kit, level, land, magical_discoveries=magical_discoveries, level_choices=level_choices))
    return SpellSelection(cantrips=fill(old.cantrips, cantrip_pool, nc),
                          prepared=fill(old.prepared, [key for key in (book + savant if nb else pool) if key not in extra], np), spellbook=book,
                          savant=savant, land=land,
                          warrior_cantrips=fill(old.warrior_cantrips, warrior_pool, 2) if warrior_pool else [])


def validate(kit: str, level: int, choice: SpellSelection, *, previous: SpellSelection | None = None,
             previous_level: int = 1, context: str = 'creation', divine_order: str = '',
             primal_order: str = '', fighting_style: str = '',
             excluded_spells: set[str] | None = None,
             allow_empty_warrior: bool = False,
             memorize_only: bool = False,
             magical_discoveries: tuple[str, ...] | list[str] = (),
             level_choices: dict[str, str] | None = None) -> SpellSelection:
    blocked = set(excluded_spells or ())
    nc, np, nb = limits(kit, level, divine_order=divine_order, primal_order=primal_order)
    savant_pool, land_pool, warrior_pool = special_pools(kit, level, fighting_style)
    savant_pool = [key for key in savant_pool if key not in blocked]
    warrior_pool = [key for key in warrior_pool if key not in blocked]
    warrior_count = 0 if (allow_empty_warrior and not choice.warrior_cantrips) else (2 if warrior_pool else 0)
    for values, pool, count, name in ((choice.savant, savant_pool, 2 if savant_pool else 0, 'Evocation Savant'),
            (choice.land, land_pool, 1 if land_pool else 0, 'Land'),
            (choice.warrior_cantrips, warrior_pool, warrior_count, 'Fighting Style cantrips')):
        if len(values) != count or len(set(values)) != count or not set(values) <= set(pool):
            raise ValueError(f'{name}: choose {count} distinct eligible options.')
    if set(choice.savant) & set(choice.spellbook):
        raise ValueError('Savant spells must be additional to your regular spellbook choices.')
    if previous is not None:
        if previous.savant and choice.savant != previous.savant:
            raise ValueError('Evocation Savant choices cannot be replaced.')
        if context != 'rest' and previous.land and choice.land != previous.land:
            raise ValueError('Change land after a Long Rest.')
        if previous.warrior_cantrips:
            swaps = 1 if context == 'level' else 0
            if len(set(previous.warrior_cantrips) - set(choice.warrior_cantrips)) > swaps:
                raise ValueError('Fighting Style cantrips can replace one choice when gaining a level.')
    for values, name in ((choice.cantrips, 'Cantrips'), (choice.prepared, 'Prepared spells'), (choice.spellbook, 'Spellbook')):
        if len(values) != len(set(values)):
            raise ValueError(f'{name} must not contain duplicates.')
    cp_all = set(eligible(kit, level, cantrip=True))
    sp_all = set(eligible(kit, level))
    if blocked and (set(choice.cantrips + choice.prepared + choice.spellbook + choice.savant + choice.warrior_cantrips) & blocked):
        raise ValueError('Class spells cannot duplicate spells already granted by Magic Initiate.')
    cp = cp_all - blocked
    sp = sp_all - blocked
    effective_nc = min(nc, len(cp))
    if len(choice.cantrips) != effective_nc:
        raise ValueError(f'Choose {effective_nc} cantrips.')
    if len(choice.prepared) != np:
        raise ValueError(f'Prepare {np} spells.')
    if set(choice.prepared) & set(always_prepared(kit, level, choice.land, magical_discoveries=magical_discoveries, level_choices=level_choices)):
        raise ValueError('Always-prepared spells are additional grants; choose other prepared spells.')
    if len(choice.spellbook) != nb:
        raise ValueError(f'Choose {nb} spellbook spells.')
    if not set(choice.cantrips) <= cp:
        raise ValueError('A cantrip is not wired or is not on this class spell list.')
    if not set(choice.prepared + choice.spellbook) <= sp:
        raise ValueError('A spell is not wired, is not on this class list, or needs a higher character level.')
    if nb and not set(choice.prepared) <= set(choice.spellbook + choice.savant):
        raise ValueError('Prepare Wizard spells from your spellbook.')
    if previous is not None:
        if context == 'rest':
            if set(choice.spellbook) != set(previous.spellbook):
                raise ValueError('A rest does not teach new spellbook spells.')
            if memorize_only and kit == 'wizard':
                cantrip_swaps = 0
                spell_swaps = 1
            else:
                cantrip_swaps = 1 if kit == 'wizard' else 0
                spell_swaps = 0 if kit in {'bard', 'sorcerer', 'warlock'} else (1 if kit in {'paladin', 'ranger'} else np)
        elif context == 'level':
            gained = level - previous_level
            if gained <= 0:
                raise ValueError('No level-up spell choices are pending.')
            if not set(previous.spellbook) <= set(choice.spellbook):
                raise ValueError('Leveling cannot remove spells from your spellbook.')
            if kit == 'wizard' and sum(SPELLS[s]['level'] == 1 for s in choice.spellbook) < min(8, nb):
                raise ValueError('Wizard spells learned before level 3 must be first-level spells.')
            cantrip_swaps = 0 if kit == 'wizard' else gained
            spell_swaps = gained if kit in {'bard', 'sorcerer', 'warlock'} else np
        else:
            raise ValueError('Spell changes are not available now.')
        if len(set(previous.cantrips) - set(choice.cantrips)) > cantrip_swaps:
            raise ValueError('You cannot replace that many cantrips now.')
        if len(set(previous.prepared) - set(choice.prepared) - set(always_prepared(kit, level, choice.land, magical_discoveries=magical_discoveries, level_choices=level_choices))) > spell_swaps:
            raise ValueError('You cannot replace that many prepared spells now.')
    return choice.model_copy(deep=True)


def grant_selection(unit: Unit) -> None:
    """Only selected spells plus separate class grants. Never change resources."""
    from srd.abilities import ABILITIES
    choice = unit.spell_selection
    if choice is None:
        return
    features = [key for key in unit.granted_abilities
                if key in ABILITIES and ABILITIES[key].kind not in {'spell', 'cantrip'}]
    extra = always_prepared(unit.class_kit, unit.class_level, choice.land,
                            magical_discoveries=unit.magical_discoveries,
                            level_choices=unit.level_choices)
    if ('produce_flame' in choice.cantrips or 'produce_flame' in choice.warrior_cantrips
            or 'produce_flame' in unit.magical_discoveries):
        extra.append('hurl_flame')
    if choice.warrior_cantrips:
        extra += choice.warrior_cantrips
    elif unit.fighting_style == 'blessed_warrior':
        extra += ['guidance', 'sacred_flame']  # Preserve legacy grants until a choice.
    elif unit.fighting_style == 'druidic_warrior':
        extra += ['guidance', 'starry_wisp']
    unit.granted_abilities = list(dict.fromkeys(choice.cantrips + choice.prepared + [key for key in extra if key in ABILITIES] + features))
    from srd.magic_initiate import sync_unit_grants
    sync_unit_grants(unit)
    from srd.c5_species import sync_species_traits
    from srd.c5_warlock import sync_warlock_traits
    sync_species_traits(unit)
    sync_warlock_traits(unit)


def choice_view(kit: str, level: int = 1, *, unit: Unit | None = None,
                divine_order: str = '', primal_order: str = '') -> SpellChoiceView:
    from srd.abilities import ABILITIES
    from srd.magic_initiate import owned_spell_ids
    if unit is not None:
        divine_order, primal_order = unit.divine_order, unit.primal_order
    blocked = owned_spell_ids(unit) if unit is not None else set()
    nc, np, nb = limits(kit, level, divine_order=divine_order, primal_order=primal_order)
    style = unit.fighting_style if unit else ''
    savant_pool, land_pool, warrior_pool = special_pools(kit, level, style)
    savant_pool = [key for key in savant_pool if key not in blocked]
    warrior_pool = [key for key in warrior_pool if key not in blocked]
    cantrip_pool = [key for key in eligible(kit, level, cantrip=True) if key not in blocked]
    nc = min(nc, len(cantrip_pool))
    current = unit.spell_selection if unit else None
    context = ('level' if unit.spell_selection_level < level else 'rest') if unit else 'creation'
    discoveries = unit.magical_discoveries if unit else ()
    lc = unit.level_choices if unit else None
    defaults = recommended(kit, level, previous=current, divine_order=divine_order, primal_order=primal_order, fighting_style=style, excluded_spells=blocked, magical_discoveries=discoveries, level_choices=lc)
    if current is not None and context == 'rest' and not ((savant_pool and not current.savant) or (land_pool and not current.land) or (warrior_pool and not current.warrior_cantrips) or set(current.prepared) & set(always_prepared(kit, level, current.land, magical_discoveries=discoveries, level_choices=lc))):
        defaults = current.model_copy(deep=True)
    ids = list(dict.fromkeys(cantrip_pool + [key for key in eligible(kit, level) if key not in blocked] + warrior_pool))
    memorize_only = bool(unit is not None and context == 'rest'
                         and not unit.spell_rest_pending
                         and (unit.spell_modifiers.get('memorize_spell') or {}).get('pending'))
    editable = ['cantrips', 'prepared', 'spellbook']
    if context == 'rest':
        editable = ['prepared'] if kit not in {'bard', 'sorcerer', 'warlock'} else []
        if kit == 'wizard' and not memorize_only:
            editable.append('cantrips')
    elif context == 'level' and kit == 'wizard' and current is not None and len(current.cantrips) == nc:
        editable.remove('cantrips')
    if savant_pool and (current is None or not current.savant):
        editable.append('savant')
    if land_pool and (current is None or not current.land or (context == 'rest' and not memorize_only)):
        editable.append('land')
    if warrior_pool and (current is None or not current.warrior_cantrips or context == 'level'):
        editable.append('warrior_cantrips')
    rules = ('Memorize Spell (Short Rest): replace up to one prepared spell with another from your spellbook.' if memorize_only
             else 'Prepare spells from your spellbook; change preparation after a Long Rest.' if kit == 'wizard'
             else 'Replace at most one prepared spell after a Long Rest.' if kit in {'paladin', 'ranger'}
             else 'Add spells and replace at most one existing spell when gaining a level.' if kit in {'bard', 'sorcerer', 'warlock'}
             else 'Change your prepared spells after a Long Rest.')
    def describe(key):
        ability = ABILITIES.get(key)
        return SpellOptionView(id=key, label=ability.label if ability else key.replace('_', ' ').title(),
            level=SPELLS[key]['level'] if key in SPELLS else 3, description=ability.description if ability else '',
            limitation=ability.disabled_reason if ability else 'Combat resolution is not implemented yet.')
    always = always_prepared(kit, level, magical_discoveries=discoveries, level_choices=lc)
    return SpellChoiceView(unit_id=unit.id if unit else '', name=unit.name if unit else '',
        class_id=kit, level=level, revision=unit.spell_choice_revision if unit else 0, context=context,
        cantrip_count=nc, prepare_count=np, spellbook_count=nb, current=current, recommended=defaults,
        savant_count=2 if savant_pool else 0, savant_options=savant_pool, land_options=land_pool,
        warrior_options=warrior_pool, always_prepared=always,
        always_prepared_options=[describe(key) for key in always],
        land_spells={land:[describe(key) for key in land_spells_for(land, level)] for land in land_pool},
        rules=rules, editable_fields=editable, options=[SpellOptionView(id=key, label=ABILITIES[key].label, level=SPELLS[key]['level'],
            description=ABILITIES[key].description, limitation=ABILITIES[key].disabled_reason) for key in ids])


def pending_view(unit: Unit) -> SpellChoiceView | None:
    from adventure.progression import advancement_cap
    if unit.spell_selection is None or unit.class_kit not in PREPARED or unit.class_level > advancement_cap(unit):
        return None
    savant, land, warrior = special_pools(unit.class_kit, unit.class_level, unit.fighting_style)
    missing = (savant and not unit.spell_selection.savant or land and not unit.spell_selection.land
               or warrior and not unit.spell_selection.warrior_cantrips
               or set(unit.spell_selection.prepared) & set(always_prepared(unit.class_kit, unit.class_level, unit.spell_selection.land, magical_discoveries=unit.magical_discoveries, level_choices=unit.level_choices)))
    memorize = bool(unit.class_kit == 'wizard' and unit.class_level >= 5
                    and (unit.spell_modifiers.get('memorize_spell') or {}).get('pending'))
    if unit.spell_selection_level < unit.class_level or unit.spell_rest_pending or memorize or missing:
        # Resolve missed levels in order so an L2 addition cannot retroactively
        # become a second-level spell when the character has already reached L3.
        target_level = min(unit.class_level, unit.spell_selection_level + 1)
        return choice_view(unit.class_kit, target_level, unit=unit)
    return None


def reconcile_newly_always_prepared(
    before: Unit,
    after: Unit,
    selection: SpellSelection,
    target_level: int,
) -> SpellSelection:
    """Move spells newly promoted to always-prepared by this level-up's choices
    (e.g., Wizard L18 Spell Mastery, L20 Signature Spells, Lore Bard Magical
    Discoveries) out of `selection.prepared` and backfill from eligible spells.
    """
    prev_always = set(always_prepared(
        before.class_kit, before.class_level,
        before.spell_selection.land if before.spell_selection else (),
        magical_discoveries=before.magical_discoveries,
        level_choices=before.level_choices,
    ))
    now_always = set(always_prepared(
        after.class_kit, target_level,
        selection.land,
        magical_discoveries=after.magical_discoveries,
        level_choices=after.level_choices,
    ))
    newly_always = now_always - prev_always
    if not newly_always or not (set(selection.prepared) & newly_always):
        return selection
    from srd.magic_initiate import owned_spell_ids
    blocked = owned_spell_ids(after)
    _, np, nb = limits(after.class_kit, target_level, divine_order=after.divine_order, primal_order=after.primal_order)
    kept = [s for s in selection.prepared if s not in newly_always]
    pool = (
        list(selection.spellbook) + list(selection.savant)
        if nb
        else [s for s in eligible(after.class_kit, target_level) if s not in blocked]
    )
    for cand in pool:
        if len(kept) >= np:
            break
        if cand not in kept and cand not in now_always and cand not in blocked:
            kept.append(cand)
    return selection.model_copy(update={'prepared': kept})


def apply_choices(unit: Unit, selection: SpellSelection, revision: int, *,
                  allow_deferred_warrior: bool = False) -> None:
    from srd.magic_initiate import owned_spell_ids
    view = pending_view(unit)
    if view is None or view.revision != revision:
        raise ValueError('Those spell choices are no longer pending. Refresh the character.')
    memorize_only = bool(view.context == 'rest' and not unit.spell_rest_pending
                         and (unit.spell_modifiers.get('memorize_spell') or {}).get('pending'))
    choice = validate(unit.class_kit, view.level, selection, previous=unit.spell_selection,
        previous_level=unit.spell_selection_level, context=view.context,
        divine_order=unit.divine_order, primal_order=unit.primal_order, fighting_style=unit.fighting_style,
        excluded_spells=owned_spell_ids(unit), allow_empty_warrior=allow_deferred_warrior,
        memorize_only=memorize_only, magical_discoveries=unit.magical_discoveries,
        level_choices=unit.level_choices)
    unit.spell_selection = choice
    unit.spell_selection_level = view.level
    if view.context == 'rest':
        unit.spell_rest_pending = False
        unit.spell_modifiers.pop('memorize_spell', None)
    unit.spell_choice_revision += 1
    grant_selection(unit)
