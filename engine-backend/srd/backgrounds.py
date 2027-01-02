"""Character Origins → Character Backgrounds. rules/SRD_CC_v5.2.pdf.

Origin feats are stored and wired: Magic Initiate (Cleric/Druid/Wizard), Alert,
and Savage Attacker are live. Skills resolve through srd.checks.

This work includes material from the System Reference Document 5.2.1
(“SRD 5.2.1”) by Wizards of the Coast LLC. See repo-root NOTICE.
"""

from __future__ import annotations

from dataclasses import dataclass

from models import AbilityName

# Origin feat titles. Character Origins → Feats. rules/SRD_CC_v5.2.pdf.
ORIGIN_FEAT_NAMES: dict[str, str] = {
    "magic_initiate_cleric": "Magic Initiate (Cleric)",
    "magic_initiate_druid": "Magic Initiate (Druid)",
    "magic_initiate_wizard": "Magic Initiate (Wizard)",
    "alert": "Alert",
    "savage_attacker": "Savage Attacker",
}


@dataclass(frozen=True, slots=True)
class BackgroundDef:
    id: str
    name: str
    abilities: tuple[AbilityName, ...]
    feat: str
    feat_wired: bool
    skills: tuple[str, ...]
    tool: str
    equipment_a: tuple[str, ...]
    equipment_b_gp: int = 50

    @property
    def feat_name(self) -> str:
        return ORIGIN_FEAT_NAMES.get(self.feat, self.feat.replace("_", " ").title())


# Character Origins → Character Backgrounds, rules/SRD_CC_v5.2.pdf.
BACKGROUNDS: dict[str, BackgroundDef] = {
    "acolyte": BackgroundDef(
        id="acolyte",
        name="Acolyte",
        abilities=("intelligence", "wisdom", "charisma"),
        feat="magic_initiate_cleric",
        feat_wired=True,
        skills=("insight", "religion"),
        tool="calligraphers_supplies",
        equipment_a=(
            "calligraphers_supplies",
            "book_prayers",
            "holy_symbol",
            "parchment",
            "robe",
        ),
        equipment_b_gp=50,
    ),
    "criminal": BackgroundDef(
        id="criminal",
        name="Criminal",
        abilities=("dexterity", "constitution", "intelligence"),
        feat="alert",
        feat_wired=True,
        skills=("sleight_of_hand", "stealth"),
        tool="thieves_tools",
        equipment_a=(
            "dagger",
            "dagger",
            "thieves_tools",
            "crowbar",
            "pouch",
            "travelers_clothes",
        ),
        equipment_b_gp=50,
    ),
    "sage": BackgroundDef(
        id="sage",
        name="Sage",
        abilities=("constitution", "intelligence", "wisdom"),
        feat="magic_initiate_wizard",
        feat_wired=True,
        skills=("arcana", "history"),
        tool="calligraphers_supplies",
        equipment_a=(
            "quarterstaff",
            "calligraphers_supplies",
            "book_history",
            "parchment",
            "robe",
        ),
        equipment_b_gp=50,
    ),
    "soldier": BackgroundDef(
        id="soldier",
        name="Soldier",
        abilities=("strength", "dexterity", "constitution"),
        feat="savage_attacker",
        feat_wired=True,
        skills=("athletics", "intimidation"),
        tool="gaming_set",
        equipment_a=(
            "spear",
            "shortbow",
            "arrows",
            "gaming_set",
            "healers_kit",
            "quiver",
            "travelers_clothes",
        ),
        equipment_b_gp=50,
    ),
}
