"""Spell Descriptions → Wall of Ice, rules/SRD_CC_v5.2.pdf pp. 172–173."""
from srd.c5_l4_l6_spells import SpellSpec

ID = "wall_of_ice"
STRIKE = "attack_ice"
LABEL = "Wall of Ice"
SPELL_SPEC = SpellSpec(
    ID, LABEL, 6, "evocation", 172, "Action", 120, "V, S, M", 0, False,
    True, 100, "DEX", "10d6", "cold", "+2d6 initial, +1d6 breach", False, "wall",
)
CLASS_LIST_ENTRIES = {
    ID: {"name": LABEL, "level": 6, "school": "evocation", "classes": ["wizard"]},
}
AREA_IDS = CHOICE_IDS = (ID, STRIKE)
FOLLOWUP_IDS = (STRIKE,)


def solid(area):
    """Ground projection shared by movement, cover and section attacks."""
    breaches = {tuple(p) for p in area.meta.get("breaches", ())}
    return {(t.x, t.y) for t in area.tiles} - breaches


def granted_followups(unit):
    return (STRIKE,) if unit.spell_modifiers.get(STRIKE) else ()


def install_abilities(abilities, definition):
    for key, label, slot, description in (
        (ID, LABEL, 6, "Choose a center, then a wall, dome or globe. Push creatures to either side. Dexterity halves 10d6 Cold."),
        (STRIKE, "Attack ice", 0, "Choose an ice section, then a weapon or Fire Bolt. AC 12. Fire deals double damage."),
    ):
        abilities[key] = definition(
            id=key, label=label, kind="spell" if slot else "class_feature",
            cost="action", slot_level=slot, concentration=bool(slot),
            duration_rounds=100 if slot else 0, range_feet=120, touch=False, max_targets=0,
            target_filter="area", multi_confirm=False, icon=ID, delivery="buff",
            requires_los=False, description=description,
        )
