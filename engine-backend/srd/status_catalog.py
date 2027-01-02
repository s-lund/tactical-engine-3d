"""Status spell metadata: Spell Descriptions, rules/SRD_CC_v5.2.pdf; NOTICE."""
from dataclasses import replace
from srd.c2_catalog import C2_SPELLS
from srd.wave_b import WAVE_B_AREAS, WAVE_B_FOLLOWUPS, WAVE_B_SPELLS
from srd.wave_c import WAVE_C_AREAS, WAVE_C_FOLLOWUPS, WAVE_C_SPELLS
from srd.wave_d import WAVE_D_AREAS, WAVE_D_FOLLOWUPS, WAVE_D_SPELLS
from srd.wave_d2 import WAVE_D2_AREAS, WAVE_D2_FOLLOWUPS, WAVE_D2_SPELLS
from srd.w4_utility import W4_UTILITY_AREAS, W4_UTILITY_FOLLOWUPS, W4_UTILITY_SPELLS
from srd.w4_divination import W4_BATCH_A_SPELLS
from srd.w4_survival import W4_BATCH_B_SPELLS
from srd.w4_wards import W4_BATCH_C_SPELLS
from srd.w4_social import W4_BATCH_D_SPELLS
from srd.w4_illusion import W4_BATCH_E_AREAS, W4_BATCH_E_FOLLOWUPS, W4_BATCH_E_SPELLS
from srd.c5_l3_spells import C5_L3_AREAS, C5_L3_FOLLOWUPS, C5_L3_SPELLS
from srd.c5_l3_remaining import L3_REMAINING_AREAS
from srd.c5_l4_l6_spells import L4_L6_AREAS
from srd.c5_tier4 import TIER4_AREAS
from srd.spells_l7_l9 import L7_L9_AREAS

STATUS_SPELLS = frozenset({"protection_from_poison", "blindness_deafness", "ensnaring_strike",
    "mirror_image", "charm_person", "animal_friendship", "color_spray", "invisibility", "see_invisibility", "sleep", 'fog_cloud', 'entangle', 'burning_hands', 'thunderwave', 'faerie_fire', 'shatter'}) | C2_SPELLS
STATUS_SPELLS = (
    STATUS_SPELLS | {'fear', 'web', 'exhale_dragon_breath', 'command', 'alter_self'}
    | WAVE_B_SPELLS | WAVE_B_FOLLOWUPS | WAVE_C_SPELLS | WAVE_C_FOLLOWUPS
    | WAVE_D_SPELLS | WAVE_D_FOLLOWUPS | WAVE_D2_SPELLS | WAVE_D2_FOLLOWUPS
    | W4_UTILITY_SPELLS | W4_UTILITY_FOLLOWUPS
    | W4_BATCH_A_SPELLS | W4_BATCH_B_SPELLS | W4_BATCH_C_SPELLS
    | W4_BATCH_D_SPELLS | W4_BATCH_E_SPELLS | W4_BATCH_E_FOLLOWUPS
)
AREA_SPELLS = (
    frozenset({"fear", "sleep", "color_spray", 'fog_cloud', 'entangle', 'burning_hands',
               'thunderwave', 'faerie_fire', 'shatter', 'acid_splash', 'web',
               'exhale_dragon_breath', 'fireball'})
    | WAVE_B_AREAS | WAVE_C_AREAS | WAVE_D_AREAS | WAVE_D2_AREAS | W4_UTILITY_AREAS
    | W4_BATCH_E_AREAS | C5_L3_AREAS | L3_REMAINING_AREAS | L4_L6_AREAS | TIER4_AREAS | L7_L9_AREAS
)
CONTEXT_ACTIONS = frozenset({"wake", "free_restraint", "stand", "retrieve_weapon", "stabilize", 'grapple', 'toggle_drag', 'escape_grapple_athletics', 'escape_grapple_acrobatics', 'release_grapple', 'escape_entangle'})
CONTEXT_ACTIONS = CONTEXT_ACTIONS | {'escape_web'}


def install(catalog, cls):
    catalog['web'] = replace(catalog['web'], disabled_reason=None, target_filter='area',
        range_feet=60, duration_rounds=600, concentration=True, delivery='buff',
        description='20-ft Cube of floor webs. Difficult Terrain and Lightly Obscured. First entry on a turn or turn start: Dexterity save or Restrained. Athletics Action to escape; fire burns cells away in one round. Concentration, 1 hour.')
    # Spell Descriptions → named entries, rules/SRD_CC_v5.2.pdf; see NOTICE.
    for key, reach, save, description in (
        ('burning_hands', 15, 'DEX', '15-ft Cone. Each creature: Dexterity save, 3d6 Fire damage, half on success. +1d6 with a level-2 slot.'),
        ('thunderwave', 15, 'CON', '15-ft Cube next to you. Each creature: Constitution save, 2d8 Thunder and pushed 10 ft; success: half damage only. +1d8 with a level-2 slot.'),
        ('faerie_fire', 60, 'DEX', '20-ft Cube. Dexterity save or outlined for 1 minute (Concentration). Visible outlined targets grant Advantage and cannot benefit from Invisible.'),
        ('shatter', 60, 'CON', '10-ft Sphere. Constitution save, 3d8 Thunder damage, half on success. Constructs save with Disadvantage.'),
    ):
        catalog[key] = replace(catalog[key], range_feet=reach, save_ability=save,
            target_filter='area', max_targets=0, multi_confirm=False, delivery='buff',
            disabled_reason=None, description=description)
    for key, label, reach, duration, save, description in (
        ('fog_cloud', 'Fog Cloud', 120, 600, None, 'Action. 120 ft. A 20-ft-radius Sphere of fog is Heavily Obscured. Concentration, up to 1 hour; radius doubles with a level-2 slot.'),
        ('entangle', 'Entangle', 90, 10, 'STR', 'Action. 90 ft. A 20-ft square becomes Difficult Terrain. Initial occupants other than you make a Strength save or become Restrained. Athletics Action to escape. Concentration, up to 1 minute.'),
    ):
        catalog[key] = cls(id=key, label=label, kind='spell', cost='action', slot_level=1,
            concentration=True, duration_rounds=duration, range_feet=reach, touch=False,
            max_targets=1, target_filter='area', multi_confirm=False, icon=key,
            delivery='buff', description=description, save_ability=save, requires_los=True)
    rows = {
        "protection_from_poison": (2, "action", 5, "creature", 600, False, False, None,
            "Touch. End Poisoned; for 1 hour gain Poison resistance and Advantage on saves to avoid/end Poisoned."),
        "blindness_deafness": (2, "action", 120, "creature", 10, False, True, "CON",
            "120 ft. Choose Blinded or Deafened. Constitution save; repeat at each turn end."),
        "ensnaring_strike": (1, "bonus", 0, "hostile", 10, True, False, "STR",
            "Immediately after a weapon hit: Strength save or Restrained; 1d6 Piercing each turn. Action to escape/help."),
        "mirror_image": (2, "action", 0, "self", 10, False, False, None,
            "Three duplicates. On a hit, roll d6 per remaining duplicate; any 3+ destroys one instead of harming you."),
        "charm_person": (1, "action", 30, "creature", 600, False, True, "WIS",
            "Humanoid, 30 ft. Wisdom save or Charmed and Friendly to you. Your side's damage ends it."),
        "animal_friendship": (1, "action", 30, "creature", 14400, False, True, "WIS",
            "Beast, 30 ft. Wisdom save or Charmed for 24 hours. Your side's damage ends it. One additional Beast with a level-2 slot."),
        "color_spray": (1, "action", 15, "area", 0, False, False, "CON",
            "15-ft Cone. Each creature makes a Constitution save or is Blinded until your next turn ends."),
        "invisibility": (2, "action", 5, "creature", 600, True, False, None,
            "Touch. Invisible until an attack roll, damage dealt or spell cast. Concentration, up to 1 hour."),
        "see_invisibility": (2, "action", 0, "self", 600, False, False, None,
            "For 1 hour you see Invisible creatures and objects and into the Ethereal Plane."),
        "sleep": (1, "action", 60, "area", 10, True, False, "WIS",
            "Choose creatures in a 5-ft Sphere. Wisdom save or Incapacitated, then another save or Unconscious. Damage or shaking wakes."),
    }
    for key, (level, cost, reach, filt, duration, concentration, seen, save, description) in rows.items():
        catalog[key] = replace(catalog[key], slot_level=level, cost=cost, range_feet=reach,
            target_filter=filt, duration_rounds=duration, concentration=concentration,
            requires_seen=seen, save_ability=save, touch=reach == 5, max_targets=1,
            requires_los=reach > 5, delivery="buff", disabled_reason=None,
            description=description)
    for key, label, filt, description in [
        ('grapple', 'Grapple', 'hostile', 'Unarmed Strike (Action). Requires a free hand. Target chooses Strength or Dexterity save; failure: Grappled.'),
        ('toggle_drag', 'Toggle dragging', 'self', 'Choose whether to drag held creatures along when moving. Dragging costs extra movement unless the target is Tiny or two sizes smaller.'),
        ('escape_grapple_athletics', 'Escape grapple (Athletics)', 'self', 'Action. Strength (Athletics) against the grapple escape DC.'),
        ('escape_grapple_acrobatics', 'Escape grapple (Acrobatics)', 'self', 'Action. Dexterity (Acrobatics) against the grapple escape DC.'),
        ('release_grapple', 'Release grapple', 'creature', 'Release a creature you are grappling. No action required.'),
        ('escape_entangle', 'Escape Entangle', 'self', 'Action. Strength (Athletics) against the spell save DC to escape the plants.'),
        ('escape_web', 'Escape Web', 'self', 'Action. Strength (Athletics) against the spell save DC to break free of the webs.'),
        ("stabilize", "Stabilize", "creature", "Help action. DC 10 Wisdom (Medicine) to stabilize a dying creature within 5 feet."),
        ("wake", "Wake", "creature", "Action. Shake a creature within 5 feet out of Sleep."),
        ("free_restraint", "Free from vines", "creature", "Action. Athletics check to escape Ensnaring Strike or free a creature within reach."),
        ("stand", "Stand up", "self", "Spend half your Speed to end Prone."),
        ("retrieve_weapon", "Pick up weapon", "self", "Pick up the weapon dropped at your feet."),
    ]:
        catalog[key] = cls(id=key, label=label, kind="class_feature", cost="free" if key in {"stand", "retrieve_weapon", 'release_grapple', 'toggle_drag'} else "action",
            slot_level=0, concentration=False, duration_rounds=0, range_feet=5,
            touch=True, max_targets=1, target_filter=filt, multi_confirm=False,
            icon=(
                "stabilize"
                if key == "stabilize"
                else "lesser_restoration"
                if key == "wake"
                else "grapple"
                if key in {"grapple", "toggle_drag", "escape_grapple_athletics", "escape_grapple_acrobatics", "release_grapple"}
                else "ensnaring_strike"
            ),
            delivery="buff", description=description, requires_los=False)
