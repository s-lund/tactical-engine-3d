"""Spell Descriptions -> Planar Ally, rules/SRD_CC_v5.2.pdf, p. 152. See NOTICE."""
from srd.c5_l4_l6_spells import SpellSpec

SPELL_ID = "planar_ally"
SPELL_SPEC = SpellSpec(
    SPELL_ID, "Planar Ally", 6, "conjuration", 152, "10 minutes", 60, "V, S",
    0, False, False, 0, None, "", "", "", True, "restricted_10m",
)
CLASS_LIST_ENTRIES = {SPELL_ID: {'name': 'Planar Ally', 'level': 6, 'school': 'conjuration', 'classes': ['cleric']}}
EXPLORATION_IDS = ICON_IDS = (SPELL_ID,)


def install_abilities(abilities, definition):
    abilities[SPELL_ID] = definition(
        id=SPELL_ID, label="Planar Ally", kind="spell", cost="action", slot_level=6,
        concentration=False, duration_rounds=0, range_feet=60, touch=False,
        max_targets=0, target_filter="self", multi_confirm=False, icon=SPELL_ID,
        delivery="buff", requires_los=False, disabled_reason="Casting takes 10 minutes. Cast during exploration.",
        description="Call a Celestial and bargain for swift passage on a local road.",
    )
