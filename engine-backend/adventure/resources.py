"""Durable party state and SRD 5.2 recovery. SRD-derived material: see NOTICE.

Rules Glossary → Long Rest, Concentration; Classes → class Spellcasting and
limited-use features, rules/SRD_CC_v5.2.pdf. Placement is original presentation.
"""

from copy import deepcopy

from adventure.progression import apply_class_level
from adventure.wand import is_wand_ability
from models import Unit, Vec3

ROUNDS_PER_HOUR = 600  # Playing the Game → Combat: a round represents 6 seconds.


def feature_capacity(unit: Unit) -> dict[str, int]:
    """Implemented class tables through level 20 across all twelve classes; SRD 5.2, NOTICE."""
    from srd.barbarian import rage_capacity
    from srd.classes import kit_of_kind
    from srd.dice import ability_modifier
    from srd.feature_rules import has_feat
    kit = kit_of_kind(unit.kind, unit.class_kit)
    lvl = max(1, unit.class_level)
    second_wind = 4 if lvl >= 10 else (3 if lvl >= 4 else 2)
    hunters_mark = 6 if lvl >= 17 else (5 if lvl >= 13 else (4 if lvl >= 9 else (3 if lvl >= 5 else 2)))
    if kit == 'cleric':
        channel_divinity = 4 if lvl >= 18 else (3 if lvl >= 6 else 2)
    elif kit == 'paladin':
        channel_divinity = 3 if lvl >= 11 else 2
    else:
        channel_divinity = 2
    wild_shape = 4 if lvl >= 17 else (3 if lvl >= 6 else 2)
    action_surge = 2 if (kit == 'fighter' and lvl >= 17) else 1
    indomitable = 3 if lvl >= 17 else (2 if lvl >= 13 else 1)
    values = {
        "second_wind": second_wind,
        "action_surge": action_surge,
        "indomitable": indomitable,
        "bardic": max(1, ability_modifier(unit.charisma)),
        "innate_sorcery": 2,
        "lay_on_hands": 5 * lvl,
        "hunters_mark_free": hunters_mark,
        "tireless": max(1, ability_modifier(unit.wisdom)),
        "natures_veil": max(1, ability_modifier(unit.wisdom)),
        "find_steed_free": 1,
        "channel_divinity": channel_divinity,
        "divine_intervention": 1,
        "sorcery_points": lvl,
        "wild_shape": wild_shape,
        "natural_recovery_free": 1,
        "nature_magician": 1,
        "divine_smite_free": 1,
        "holy_nimbus": 1,
        "rage": rage_capacity(lvl),
        "intimidating_presence": 1,
        "persistent_rage_recover": 1,
        "dragon_wings": 1,
        "dragon_companion_free": 1,
        "stroke_of_luck": 1,
        "signature_spell_1": 1,
        "signature_spell_2": 1,
    }
    if has_feat(unit, "boon_of_fate"):
        values["boon_of_fate"] = 1
    from srd.magic_initiate import free_use_key, grants_of
    for grant in grants_of(unit):
        values[free_use_key(grant.spell_list)] = 1
    from srd.c5_species import species_feature_capacity
    from srd.c5_monk import monk_feature_capacity
    from srd.c5_warlock import warlock_feature_capacity
    values.update(species_feature_capacity(unit))
    values.update(monk_feature_capacity(unit))
    values.update(warlock_feature_capacity(unit))
    return {key: value for key, value in values.items() if key in unit.feature_uses}


def durable_copy(unit: Unit) -> Unit:
    """Never alias the disposable arena unit or its mutable effect dictionaries."""
    saved = unit.model_copy(deep=True)
    saved.spell_modifiers.pop("plant_crossing", None)  # Arena-only movement control.
    chest = saved.spell_modifiers.get("secret_chest")
    if isinstance(chest, dict):
        chest.pop("arena_spot", None)
    saved.position = Vec3(x=0, y=0, z=0)
    saved.movement_max = float(saved.movement_max)
    saved.movement_remaining = float(saved.movement_remaining)
    # A dropped owned weapon still needs retrieval, but its old arena's tile
    # cannot constrain the retrieval control in a different encounter.
    saved.dropped_weapon_at = None
    for held in saved.dropped_held_items:
        held.position = None
    saved.effects = []
    saved.pending_command = {}
    saved.command_turn = False
    saved.stat_block = saved.species_id = ''  # arena-only identities (BM12), never persisted
    # Inventory has its own owner; these are only per-arena projections.
    for key in ("potion_healing", "wand_charges", "wand_destroyed"):
        saved.feature_uses.pop(key, None)
    saved.granted_abilities = [a for a in saved.granted_abilities
                               if a != "potion_healing" and not is_wand_ability(a)]
    return saved


SPEED_ZERO_CONDITIONS = frozenset({'grappled', 'restrained', 'unconscious', 'paralyzed', 'stunned', 'petrified',
                                   'magic_jar_soul'})


def stand_outside_combat(unit: Unit) -> None:
    """Exploration adaptation of Rules Glossary → Prone, rules/SRD_CC_v5.2.pdf.

    Standing costs half Speed and a creature with Speed 0 can't right itself;
    Unconscious ends leaving the creature Prone. Exploration has no movement
    economy, so a conscious hero able to move stands at every exploration
    boundary (non-combat time, combat end, arena entry). Player decision,
    30 September 2026; see learnings/2026-09-30-prone-after-recovery.md.
    """
    if (unit.dead or unit.hp <= 0 or unit.movement_max <= 0
            or 'prone' not in unit.conditions
            or SPEED_ZERO_CONDITIONS.intersection(unit.conditions)):
        return
    unit.conditions = [c for c in unit.conditions if c != 'prone']
    unit.timed_conditions.pop('prone', None)


def arena_copy(saved: Unit, placement: Unit) -> Unit:
    unit = saved.model_copy(deep=True)
    unit.position = placement.position.model_copy(deep=True)
    unit.dropped_weapon_at = None  # Also normalize older durable checkpoints.
    for held in unit.dropped_held_items:
        held.position = None
    unit.facing = placement.facing
    unit.action_available = unit.bonus_available = unit.reaction_available = True
    from srd.c1_support import reset_aim
    reset_aim(unit)
    unit.movement_remaining = unit.movement_max
    unit.extra_action = unit.light_extra_ready = unit.leveled_spell_this_turn = False
    unit.last_weapon_hit_id = ""
    unit.surrendered = False
    stand_outside_combat(unit)  # Also normalizes older checkpoints lazily.
    if unit.concentrating_ability == "spiritual_weapon":
        unit.spiritual_weapon_x = unit.position.x
        unit.spiritual_weapon_y = unit.position.y
    return unit


def advance_level(unit: Unit, level: int) -> None:
    """New capacity becomes available; leveling never refunds earlier spending."""
    ranks = (1, 2, 3, 4, 5, 6, 7, 8, 9)
    spent = {n: max(0, getattr(unit, f"spell_slots_{n}_max") -
                      getattr(unit, f"spell_slots_{n}")) for n in ranks}
    excess = {n: max(0, getattr(unit, f"spell_slots_{n}") - getattr(unit, f"spell_slots_{n}_max")) for n in ranks}
    total_pact_spent = sum(spent.values()) if unit.class_kit == "warlock" else 0
    uses = deepcopy(unit.feature_uses)
    old_capacity = feature_capacity(unit)
    apply_class_level(unit, level)
    if unit.class_kit == "warlock":
        # Preserve spent Pact Magic slots when slot rank upgrades (e.g. L2 -> L3).
        from srd.c5_warlock import pact_slot_profile
        new_max, new_rank = pact_slot_profile(unit.class_level)
        for n in ranks:
            if n == new_rank:
                setattr(unit, f"spell_slots_{n}", max(0, new_max - total_pact_spent))
            else:
                setattr(unit, f"spell_slots_{n}", 0)
    else:
        for n, count in spent.items():
            setattr(unit, f"spell_slots_{n}", max(0, getattr(unit, f"spell_slots_{n}_max") - count) + excess[n])
    unit.feature_uses.update(uses)
    for key, capacity in feature_capacity(unit).items():
        spent_uses = max(0, old_capacity.get(key, 0) - uses.get(key, 0))
        unit.feature_uses[key] = max(0, capacity - spent_uses)


def recover(unit: Unit, fresh: Unit) -> None:
    """Long Rest recovery for implemented class resources through L12.

    Never reset the entire feature_uses bag: it also holds effect bookkeeping.
    Rules Glossary → Long Rest; individual Classes entries, SRD_CC_v5.2.pdf.
    """
    if unit.dead or unit.hp <= 0:
        return  # Starting a rest requires at least 1 HP; this is not resurrection.
    if unit.class_kit == 'ranger' and unit.class_level >= 3:
        unit.hunter_rest_pending = True
        unit.spell_choice_revision += 1
    from srd.drain import restore_hp_max
    from srd.status import remove_status
    from srd.spells_l4_l6.magic_jar import soul_only
    if not soul_only(unit):  # Magic Jar p. 146: a dead or distant body takes no rest.
        restore_hp_max(unit)  # Rules Glossary → Long Rest: a reduced maximum returns to normal (BM20).
        unit.hp = unit.hp_max
        unit.temp_hp = 0
    for n in (1, 2, 3, 4, 5, 6, 7, 8, 9):
        setattr(unit, f"spell_slots_{n}", getattr(unit, f"spell_slots_{n}_max"))
    gdi_cd = int(unit.feature_uses.get('divine_intervention_cooldown_rests', 0))
    unit.feature_uses.update(feature_capacity(fresh))
    # Cleric Level 20: Greater Divine Intervention (p. 38) — Wish locks DI for 2d4 Long Rests.
    if gdi_cd > 0:
        remaining_cd = gdi_cd - 1
        if remaining_cd > 0:
            unit.feature_uses['divine_intervention_cooldown_rests'] = remaining_cd
            unit.feature_uses['divine_intervention'] = 0
        else:
            unit.feature_uses.pop('divine_intervention_cooldown_rests', None)
    from srd.magic_initiate import free_use_key, grants_of
    for grant in grants_of(unit):
        unit.feature_uses[free_use_key(grant.spell_list)] = 1
    unit.hit_dice_spent = 0
    # Contact Other Plane p. 119: Incapacitated until you finish a Long Rest.
    remove_status(unit, spell='contact_other_plane')
    # Resurrection p. 158: caster tax ends after Long Rest; revived -4 penalty eases by 1 per Long Rest.
    remove_status(unit, spell='resurrection_taxed')
    unit.conditions = [c for c in unit.conditions if c != 'resurrection_taxed']
    from adventure.w5_l4_l6_world import recover_raise_dead_penalty_on_long_rest
    recover_raise_dead_penalty_on_long_rest(unit)
    unit.feature_uses.pop('arcane_recovery_used', None)
    unit.feature_uses.pop('natural_recovery_used', None)
    unit.feature_uses.pop('relentless_rage_dc', None)
    unit.feature_uses.pop('relentless_rage_uses', None)
    unit.feature_uses.pop('overchannel_uses', None)
    unit.feature_uses.pop('prayer_of_healing_rested', None)
    unit.feature_uses.pop('augury_casts', None)
    unit.feature_uses.pop('divination_casts', None)
    unit.feature_uses.pop('wild_resurgence_slot_used', None)
    unit.spell_modifiers.pop('memorize_spell', None)
    if unit.class_kit == 'wizard' and unit.class_level >= 18:
        unit.spell_modifiers['spell_mastery_rest_pending'] = {'pending': True}
        unit.spell_choice_revision += 1
    steed = unit.spell_modifiers.get('steed_state')
    if isinstance(steed, dict):
        steed['bonus_used'] = False
    unit.sorcerous_restoration_used = False
    # Classes → Druid → Wild Companion p. 43, rules/SRD_CC_v5.2.pdf:
    # a Wild Companion familiar disappears when you finish a Long Rest.
    if unit.familiar_state.get('expires_on_long_rest'):
        unit.familiar_state = {}
    from srd.c5_species import recover_species_long_rest
    from srd.c5_monk import recover_monk_long_rest
    from srd.c5_warlock import recover_warlock_long_rest
    recover_species_long_rest(unit)
    recover_monk_long_rest(unit)
    recover_warlock_long_rest(unit)


def recover_short_rest(unit: Unit) -> None:
    """Core class recovery entries, rules/SRD_CC_v5.2.pdf; see NOTICE."""
    if unit.dead or unit.hp <= 0:
        return
    if unit.class_kit == 'ranger' and unit.class_level >= 3:
        unit.hunter_rest_pending = True
        unit.spell_choice_revision += 1
    capacity = feature_capacity(unit)
    for key in ('second_wind', 'rage', 'channel_divinity', 'wild_shape'):
        if key in capacity:
            unit.feature_uses[key] = min(capacity[key], unit.feature_uses[key] + 1)
    if 'action_surge' in capacity:
        unit.feature_uses['action_surge'] = capacity['action_surge']
    # Rogue Level 20: Stroke of Luck (p. 63); Wizard Level 20: Signature Spells (p. 79);
    # Epic Boon: Boon of Fate (p. 88) — all recharge on Short or Long Rest.
    for sr_full_key in ('stroke_of_luck', 'signature_spell_1', 'signature_spell_2', 'boon_of_fate'):
        if sr_full_key in capacity:
            unit.feature_uses[sr_full_key] = capacity[sr_full_key]
    # Classes → Barbarian → Level 11: Relentless Rage p30, rules/SRD_CC_v5.2.pdf.
    unit.feature_uses.pop('relentless_rage_dc', None)
    unit.feature_uses.pop('relentless_rage_uses', None)
    # Classes → Bard → Level 5: Font of Inspiration, rules/SRD_CC_v5.2.pdf p32.
    if unit.class_kit == 'bard' and unit.class_level >= 5 and 'bardic' in capacity:
        unit.feature_uses['bardic'] = capacity['bardic']
    # Classes → Wizard → Level 5: Memorize Spell, rules/SRD_CC_v5.2.pdf p79.
    if unit.class_kit == 'wizard' and unit.class_level >= 5 and unit.spell_selection is not None:
        unit.spell_modifiers['memorize_spell'] = {'pending': True}
        unit.spell_choice_revision += 1
    from srd.c5_species import recover_species_short_rest
    from srd.c5_monk import recover_monk_short_rest
    from srd.c5_warlock import recover_warlock_short_rest
    recover_species_short_rest(unit)
    recover_monk_short_rest(unit)
    recover_warlock_short_rest(unit)


def spend_hit_die(unit: Unit, dice) -> int:
    """Rules Glossary → Short Rest: decide after every roll; minimum healing 1."""
    from adventure.progression import hit_die_for
    from srd.dice import ability_modifier
    if unit.hp <= 0 or unit.hp >= unit.hp_max:
        raise ValueError('Hit Point Dice require a living, injured character.')
    if unit.hit_dice_spent >= unit.class_level:
        raise ValueError('No Hit Point Dice remaining.')
    from srd.spells_l4_l6.magic_jar import other_body
    if other_body(unit):
        raise ValueError('Return to normal form before spending Hit Point Dice.')
    die_faces = hit_die_for(unit.kind, unit.class_kit)
    roll_val = die_faces if unit.feature_uses.get('vitality_max_hd', 0) > 0 else dice.roll(1, die_faces)
    healing = max(1, roll_val + ability_modifier(unit.constitution))
    from srd.magic_items import unit_magic_meta
    if unit_magic_meta(unit).get('double_hit_die_healing'):
        healing *= 2
    gained = min(healing, unit.hp_max - unit.hp)
    unit.hit_dice_spent += 1
    unit.hp += gained
    return gained


def arcane_recovery_options(unit: Unit) -> list[tuple[int, int]]:
    """Wizard → Arcane Recovery, rules/SRD_CC_v5.2.pdf; L1–L4 slot ranks."""
    if unit.class_kit != 'wizard' or unit.hp <= 0 or unit.feature_uses.get('arcane_recovery_used', 0):
        return []
    budget = (unit.class_level + 1) // 2
    missing1 = unit.spell_slots_1_max - unit.spell_slots_1
    missing2 = unit.spell_slots_2_max - unit.spell_slots_2
    return [(first, second) for first in range(min(budget, missing1) + 1)
            for second in range(min(budget // 2, missing2) + 1)
            if 0 < first + 2 * second <= budget]


def arcane_recovery_options_l3(unit: Unit) -> list[tuple[int, int, int]]:
    """Wizard → Arcane Recovery, rules/SRD_CC_v5.2.pdf p78; L1–L5 slot ranks (1, 2, 3)."""
    if unit.class_kit != 'wizard' or unit.hp <= 0 or unit.feature_uses.get('arcane_recovery_used', 0):
        return []
    budget = (unit.class_level + 1) // 2
    missing1 = max(0, unit.spell_slots_1_max - unit.spell_slots_1)
    missing2 = max(0, unit.spell_slots_2_max - unit.spell_slots_2)
    missing3 = max(0, unit.spell_slots_3_max - unit.spell_slots_3)
    return [
        (first, second, third)
        for first in range(min(budget, missing1) + 1)
        for second in range(min(budget // 2, missing2) + 1)
        for third in range(min(budget // 3, missing3) + 1)
        if 0 < first + 2 * second + 3 * third <= budget
    ]


def _slot_recovery_combinations_l5(unit: Unit, budget: int) -> list[tuple[int, int, int, int, int]]:
    """Enumerate all slot combinations (ranks 1–5; never 6+) with combined level <= budget."""
    missing = [max(0, getattr(unit, f'spell_slots_{r}_max') - getattr(unit, f'spell_slots_{r}'))
               for r in (1, 2, 3, 4, 5)]
    results: list[tuple[int, int, int, int, int]] = []
    for s5 in range(min(budget // 5, missing[4]) + 1):
        rem4 = budget - 5 * s5
        for s4 in range(min(rem4 // 4, missing[3]) + 1):
            rem3 = rem4 - 4 * s4
            for s3 in range(min(rem3 // 3, missing[2]) + 1):
                rem2 = rem3 - 3 * s3
                for s2 in range(min(rem2 // 2, missing[1]) + 1):
                    rem1 = rem2 - 2 * s2
                    for s1 in range(min(rem1, missing[0]) + 1):
                        if s1 + 2 * s2 + 3 * s3 + 4 * s4 + 5 * s5 > 0:
                            results.append((s1, s2, s3, s4, s5))
    return results


def arcane_recovery_options_l5(unit: Unit) -> list[tuple[int, int, int, int, int]]:
    """Wizard → Arcane Recovery, rules/SRD_CC_v5.2.pdf p78; ranks 1–5 (never 6+)."""
    if unit.class_kit != 'wizard' or unit.hp <= 0 or unit.feature_uses.get('arcane_recovery_used', 0):
        return []
    budget = (unit.class_level + 1) // 2
    return _slot_recovery_combinations_l5(unit, budget)


def use_arcane_recovery(
    unit: Unit, first: int, second: int, third: int = 0, fourth: int = 0, fifth: int = 0,
) -> None:
    if (first, second, third, fourth, fifth) not in arcane_recovery_options_l5(unit):
        raise ValueError('Choose eligible expended slots for Arcane Recovery.')
    unit.spell_slots_1 += first
    unit.spell_slots_2 += second
    unit.spell_slots_3 += third
    unit.spell_slots_4 += fourth
    unit.spell_slots_5 += fifth
    unit.feature_uses['arcane_recovery_used'] = 1


def natural_recovery_options(unit: Unit) -> list[tuple[int, int, int, int, int]]:
    """Druid (Circle of the Land) → Level 6: Natural Recovery, rules/SRD_CC_v5.2.pdf p46.

    After a Short Rest, 1/Long Rest, recover expended spell slots of combined
    level <= ceil(Druid level / 2), none level 6+.
    """
    from srd.feature_rules import is_subclass
    if (not is_subclass(unit, 'druid', 'circle_of_the_land') or unit.class_level < 6
            or unit.hp <= 0 or unit.feature_uses.get('natural_recovery_used', 0)):
        return []
    budget = (unit.class_level + 1) // 2
    return _slot_recovery_combinations_l5(unit, budget)


def use_natural_recovery(
    unit: Unit, first: int, second: int, third: int = 0, fourth: int = 0, fifth: int = 0,
) -> None:
    if (first, second, third, fourth, fifth) not in natural_recovery_options(unit):
        raise ValueError('Choose eligible expended slots for Natural Recovery.')
    unit.spell_slots_1 += first
    unit.spell_slots_2 += second
    unit.spell_slots_3 += third
    unit.spell_slots_4 += fourth
    unit.spell_slots_5 += fifth
    unit.feature_uses['natural_recovery_used'] = 1
