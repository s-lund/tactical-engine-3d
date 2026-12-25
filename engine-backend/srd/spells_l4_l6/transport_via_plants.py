"""Spell Descriptions → Transport via Plants, rules/SRD_CC_v5.2.pdf p. 170."""
from srd.c5_l4_l6_spells import SpellSpec

ID = "transport_via_plants"
STEP = "plant_crossing"
LABEL = "Transport via Plants"
SPELL_SPEC = SpellSpec(
    ID, LABEL, 6, "conjuration", 170, "Action", 10, "V, S", 0, False,
    False, 10, None, "", "", "", True, "teleport",
)
CLASS_LIST_ENTRIES = {
    ID: {"name": LABEL, "level": 6, "school": "conjuration", "classes": ["druid"]},
}
EXPLORATION_IDS = (ID,)
CHOICE_IDS = (ID, STEP)
FOLLOWUP_IDS = (STEP,)


def mobile(unit, movement):
    return (unit.hp > 0 and not unit.dead and movement >= 1 and unit.movement_max >= 1
            and not {"restrained", "paralyzed", "grappled", "unconscious", "stunned",
                     "petrified"}.intersection(unit.conditions))


def granted_followups(unit):
    return (STEP,) if unit.spell_modifiers.get(STEP) else ()


def install_abilities(abilities, definition):
    for key, label, kind, cost, slot, description in (
        (ID, LABEL, "spell", "action", 6,
         "Link a Large plant within 10 feet to a familiar plant for 1 minute."),
        (STEP, "Step through plant", "class_feature", "free", 0,
         "Spend 5 feet of movement beside the entrance to cross the link."),
    ):
        abilities[key] = definition(
            id=key, label=label, kind=kind, cost=cost, slot_level=slot,
            concentration=False, duration_rounds=10 if slot else 0, touch=False,
            range_feet=10 if slot else 5, target_filter="self", max_targets=0,
            multi_confirm=False, icon=ID, delivery="buff", requires_los=False,
            description=description,
        )
