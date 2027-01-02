"""C1 feature predicates. Classes / Feats, rules/SRD_CC_v5.2.pdf; see NOTICE."""


def incapacitated(unit):
    return unit.hp <= 0 or unit.dead or bool(set(unit.conditions) & {
        'incapacitated', 'unconscious', 'paralyzed', 'stunned', 'petrified',
        'hypnotic_pattern', 'haste_lethargic'})


def feat_levels_for(kit: str) -> tuple[int, ...]:
    """Classes Features tables (Ability Score Improvement & Epic Boon levels L1–L20), rules/SRD_CC_v5.2.pdf."""
    if kit == 'fighter':
        return (4, 6, 8, 12, 14, 16, 19)
    if kit == 'rogue':
        return (4, 8, 10, 12, 16, 19)
    return (4, 8, 12, 16, 19)


# Feats → Epic Boon Feats (Prerequisite: Level 19+), rules/SRD_CC_v5.2.pdf p. 88.
EPIC_BOON_IDS: tuple[str, ...] = (
    'boon_of_combat_prowess',
    'boon_of_dimensional_travel',
    'boon_of_fate',
    'boon_of_irresistible_offense',
    'boon_of_spell_recall',
    'boon_of_the_night_spirit',
    'boon_of_truesight',
)


def feat_at_level(unit, level: int) -> str:
    """Return recorded feat key for `level`, honoring legacy `level_four_feat`."""
    if level == 4:
        return getattr(unit, 'level_four_feat', '')
    return getattr(unit, 'advancement_feats', {}).get(str(level), '')


def record_feat_at_level(unit, level: int, feat_key: str) -> None:
    """Record a feat/ASI at `level`, keeping `level_four_feat` synced for L4."""
    feats = dict(getattr(unit, 'advancement_feats', {}))
    feats[str(level)] = feat_key
    unit.advancement_feats = feats
    if level == 4:
        unit.level_four_feat = feat_key


def missing_feat_level(unit, up_to_level: int | None = None) -> int | None:
    """Return earliest ASI/Feat level <= up_to_level that lacks a recorded feat."""
    from srd.classes import kit_of_kind
    kit = kit_of_kind(unit.kind, unit.class_kit)
    cap = unit.class_level if up_to_level is None else up_to_level
    for lv in feat_levels_for(kit):
        if lv <= cap and not feat_at_level(unit, lv):
            return lv
    return None


def has_feat(unit, feat):
    if not feat:
        return False
    if feat in {unit.origin_feat, unit.level_four_feat}:
        return True
    lc = getattr(unit, 'level_choices', None) or {}
    if lc.get('human_versatile_feat') == feat:
        return True
    if feat == 'alert' and 'lessons_of_the_first_ones' in str(lc.get('warlock_invocations', '')):
        return True
    return any(val == feat for lv, val in getattr(unit, 'advancement_feats', {}).items() if lv != '4')


def is_subclass(unit, kit, subclass):
    from srd.classes import kit_of_kind
    return kit_of_kind(unit.kind, unit.class_kit) == kit and unit.class_level >= 3 and unit.subclass == subclass


def sync_subclass_passives(unit):
    """Classes → Draconic Resilience. Idempotent HP gain, preserving damage."""
    if unit.class_level < 3:
        return
    defaults = {
        'sorcerer': 'draconic_sorcery',
        'cleric': 'life_domain',
        'wizard': 'evoker',
        'rogue': 'thief',
        'bard': 'college_of_lore',
        'druid': 'circle_of_the_land',
        'monk': 'warrior_of_the_open_hand',
        'warlock': 'fiend_patron',
    }
    if not unit.subclass and unit.class_kit in defaults:
        unit.subclass = defaults[unit.class_kit]
    if is_subclass(unit, 'druid', 'circle_of_the_land'):
        if 'lands_aid' not in unit.granted_abilities:
            unit.granted_abilities = [*unit.granted_abilities, 'lands_aid']
    if is_subclass(unit, 'sorcerer', 'draconic_sorcery'):
        gained = max(0, unit.class_level - unit.draconic_hp_levels)
        unit.hp_max += gained
        # Dead / Draconic Resilience, rules/SRD_CC_v5.2.pdf: a maximum gain
        # does not heal or revive a dead character with a historical positive HP.
        if unit.hp > 0 and not unit.dead:
            unit.hp += gained
        unit.draconic_hp_levels = unit.class_level


def potent_cantrip(unit, ability):
    # Evoker → Potent Cantrip, rules/SRD_CC_v5.2.pdf: damaging cantrips only;
    # flame_blade_attack is a level-2 spell's melee attack, not a cantrip.
    return is_subclass(unit, 'wizard', 'evoker') and ability.kind == 'cantrip' and ability.id != 'flame_blade_attack'


def disciple_healing(unit, ability, *, paid_rank=None):
    # Life Domain → Disciple of Life: 2 plus the level of the spell slot used; only a
    # spell cast with a spell slot. An explicit ``paid_rank`` is that actual payment.
    if not (is_subclass(unit, 'cleric', 'life_domain') and ability.kind == 'spell' and ability.slot_level):
        return 0
    if paid_rank is not None:
        return 2 + paid_rank if paid_rank >= 1 else 0
    from game_spell_slot_turn import paid_cast_rank
    if paid_cast_rank(unit, ability) is None:
        return 0
    return 2 + ability.slot_level
