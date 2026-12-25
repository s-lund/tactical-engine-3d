"""Exact SRD 5.2 creatures, Hydra/Fire-gear resolvers & X1 Raven adaptations (L6–10).

Canonical rules authority: ``rules/SRD_CC_v5.2.pdf`` exclusively (see repo-root ``NOTICE``):
- Monsters -> Hydra (p. 297) — exact unmodified SRD 5.2 stat block + Multiple Heads &
  Reactive Heads state resolvers.
- Monsters -> Assassin (p. 257), Berserker (p. 260), Druid (p. 279), Gladiator (p. 286),
  Knight (p. 299, printed under errant Iron Golem heading), Mage (p. 302), Priest (p. 313),
  Scout (p. 319), Tough & Tough Boss (p. 329), Warrior Infantry (p. 333),
  Warrior Veteran (p. 334) — exact unmodified SRD 5.2 Humanoid templates (SRD 5.2 has no
  standalone Orc monster entry; Orc combatants apply SRD 5.2 Orc Species traits, p. 86).
- Character Origins -> Character Species -> Elf (p. 85) & Orc (p. 86).
- Equipment -> Adventuring Gear -> Alchemist's Fire (p. 94), Oil (pp. 98–99), Torch (p. 100);
  Rules Glossary -> Burning [Hazard] (p. 178).
- X1 reviewed adaptations (approved in ``docs/adventures/blackmarsh/raven/GRILL_DECISIONS.md``):
  - ``rinisar_anothil`` (CR 4, 1,100 XP): 1905 Raven camp leader (Ftr 2/Mu 2, Elf, RTF L359).
  - ``kinkaris`` (CR 6, 2,300 XP): 2109 Tribute Place warlord (Grill Q2 dual-reputation
    Ftr7 Chaotic masking behind Ftr6 Lawful Raven tribute commission, RTF L371–373).
  - ``king_suduk`` (CR 7, 2,900 XP): 2207 Bloodcrusher king (Ftr 8, Orc, RTF L380–381).
  - ``shaman_gmung`` (CR 6, 2,300 XP): 2207 Bloodcrusher shaman (Mu6, Orc, RTF L380–381) on
    exact Mage chassis + Orc species traits.
  - ``autarch_elana`` (CR 9, 5,000 XP): 1807 Brotherhood of the Raven Autarch (Ftr4/Mu8, Elf,
    RTF L351–354).

Standalone Phase 1 module: makes zero imports from shared `campaign_*.py`, `district*.py`,
`creatures_borders.py`, or `creatures_legacy.py`.
Blackmarsh setting credit: Robert S. Conley / Bat in the Attic Games (2011), CC BY 4.0.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from srd.dice import Dice, ability_modifier
from srd.monsters import Attack, Rider, SaveEffect, Spellcasting, StatBlock, apply_block


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


# ---------------------------------------------------------------------------
# Metadata & Extended StatBlock Contracts
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class MultipleHeadsSpec:
    """Monsters -> Hydra -> Multiple Heads (p. 297, rules/SRD_CC_v5.2.pdf)."""

    starting_heads: int = 5
    sever_damage_threshold: int = 25
    regrowth_heads_per_severed: int = 2
    regrowth_heal_hp: int = 20
    suppressed_by_damage_type: str = "fire"


@dataclass(frozen=True)
class ParryReaction:
    """Martial Parry reaction (Gladiator p. 286 / Knight p. 299 / Warrior Veteran p. 334)."""

    ac_bonus: int
    requires_weapon: bool = True


@dataclass(frozen=True)
class ReactionSpell:
    """Printed monster reaction spellcasting (Mage Protective Magic p. 302)."""

    name: str
    spells: tuple[str, ...]
    uses_per_day: int


@dataclass(frozen=True)
class WarchiefRoarSpec:
    """X1 Bonus Action for King Suduk (2207 Bloodcrusher Ftr 8)."""

    name: str = "Warchief's Roar"
    range_feet: int = 30
    uses_per_short_rest: int = 1


@dataclass(frozen=True)
class ShieldBashSpec:
    """Gladiator Shield Bash (p. 286, rules/SRD_CC_v5.2.pdf)."""

    ability: Literal["STR"] = "STR"
    dc: int = 15
    reach_feet: int = 5
    dice: int = 2
    die: int = 4
    modifier: int = 4
    damage_type: str = "bludgeoning"
    prone_max_size: tuple[str, ...] = ("tiny", "small", "medium")


@dataclass(frozen=True)
class RavenBlock(StatBlock):
    """Exact SRD 5.2 or X1-reviewed stat block for Blackmarsh — Raven Pressure & Resistance."""

    damage_resistances: tuple[str, ...] = ()
    swim_feet: int = 0
    footprint_squares: int = 1
    species_overlay: Literal["none", "elf", "orc"] = "none"
    languages: tuple[str, ...] = ("common",)
    multiple_heads: MultipleHeadsSpec | None = None
    reactive_heads: bool = False
    parry: ParryReaction | None = None
    reaction_spell: ReactionSpell | None = None
    shield_bash: ShieldBashSpec | None = None
    warchief_roar: WarchiefRoarSpec | None = None
    pack_tactics: bool = False
    bloodied_frenzy: bool = False
    evasion: bool = False
    cunning_action: bool = False
    push_feet_on_hit: dict[str, int] = field(default_factory=dict)
    is_x1_adaptation: bool = False
    adaptation_basis: str = ""
    source_anchor: str = ""


# ---------------------------------------------------------------------------
# Exact Unmodified SRD 5.2 Stat Blocks (`rules/SRD_CC_v5.2.pdf`)
# ---------------------------------------------------------------------------

# Monsters -> Hydra (p. 297, rules/SRD_CC_v5.2.pdf)
HYDRA = RavenBlock(
    id="hydra",
    srd_ref="Hydra",
    page=297,
    size="huge",
    creature_type="monstrosity",
    armor_class=15,
    hp=184,
    hit_dice="16d12 + 80",
    speed_feet=40,
    swim_feet=40,
    scores=(20, 12, 20, 2, 10, 7),
    saves=dict(STR=5, DEX=1, CON=5, INT=-4, WIS=0, CHA=-2),
    initiative=4,
    skills=dict(perception=6),
    condition_immunities=(
        "blinded",
        "charmed",
        "deafened",
        "frightened",
        "stunned",
        "unconscious",
    ),
    darkvision_feet=60,
    passive_perception=16,
    cr="8",
    xp=3900,
    proficiency_bonus=3,
    footprint_squares=3,
    languages=(),
    attacks=(
        Attack("bite", "Bite", "melee", 8, 1, 10, 5, "piercing", reach_feet=10),
    ),
    multiattack=("bite", "bite", "bite", "bite", "bite"),
    traits=("hold_breath", "multiple_heads", "reactive_heads"),
    multiple_heads=MultipleHeadsSpec(),
    reactive_heads=True,
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.1701 (RTF L345–346)",
)

# Monsters -> Scout (p. 319)
SCOUT = RavenBlock(
    id="scout",
    srd_ref="Scout",
    page=319,
    size="medium",
    creature_type="humanoid",
    armor_class=13,
    hp=16,
    hit_dice="3d8 + 3",
    speed_feet=30,
    scores=(11, 14, 12, 11, 13, 11),
    saves=dict(STR=0, DEX=2, CON=1, INT=0, WIS=1, CHA=0),
    initiative=2,
    skills=dict(nature=4, perception=5, stealth=6, survival=5),
    passive_perception=15,
    gear=("leather", "longbow", "shortsword"),
    cr="1/2",
    xp=100,
    proficiency_bonus=2,
    attacks=(
        Attack("shortsword", "Shortsword", "melee", 4, 1, 6, 2, "piercing", reach_feet=5),
        Attack(
            "longbow",
            "Longbow",
            "ranged_weapon",
            4,
            1,
            8,
            2,
            "piercing",
            reach_feet=0,
            range_feet=150,
            long_range_feet=600,
        ),
    ),
    multiattack=("shortsword", "shortsword"),
    languages=("common", "elvish"),
)

# Monsters -> Warriors -> Warrior Infantry (p. 333)
WARRIOR_INFANTRY = RavenBlock(
    id="warrior_infantry",
    srd_ref="Warrior Infantry",
    page=333,
    size="medium",
    creature_type="humanoid",
    armor_class=13,
    hp=9,
    hit_dice="2d8",
    speed_feet=30,
    scores=(13, 11, 11, 8, 11, 8),
    saves=dict(STR=1, DEX=0, CON=0, INT=-1, WIS=0, CHA=-1),
    initiative=0,
    passive_perception=10,
    gear=("chain_shirt", "spear"),
    cr="1/8",
    xp=25,
    proficiency_bonus=2,
    pack_tactics=True,
    traits=("pack_tactics",),
    attacks=(
        Attack(
            "spear",
            "Spear",
            "melee",
            3,
            1,
            6,
            1,
            "piercing",
            reach_feet=5,
            range_feet=20,
            long_range_feet=60,
        ),
    ),
)

# Monsters -> Warriors -> Warrior Veteran (p. 334)
WARRIOR_VETERAN = RavenBlock(
    id="warrior_veteran",
    srd_ref="Warrior Veteran",
    page=334,
    size="medium",
    creature_type="humanoid",
    armor_class=17,
    hp=65,
    hit_dice="10d8 + 20",
    speed_feet=30,
    scores=(16, 13, 14, 10, 11, 10),
    saves=dict(STR=3, DEX=1, CON=2, INT=0, WIS=0, CHA=0),
    initiative=3,
    skills=dict(athletics=5, perception=2),
    passive_perception=12,
    gear=("greatsword", "heavy_crossbow", "splint"),
    cr="3",
    xp=700,
    proficiency_bonus=2,
    attacks=(
        Attack("greatsword", "Greatsword", "melee", 5, 2, 6, 3, "slashing", reach_feet=5),
        Attack(
            "heavy_crossbow",
            "Heavy Crossbow",
            "ranged_weapon",
            3,
            2,
            10,
            1,
            "piercing",
            reach_feet=0,
            range_feet=100,
            long_range_feet=400,
        ),
    ),
    multiattack=("greatsword", "greatsword"),
    parry=ParryReaction(ac_bonus=2),
    traits=("parry",),
)

# Monsters -> Knight (p. 299; printed under errant "Iron Golem" heading in SRD 5.2 PDF)
KNIGHT = RavenBlock(
    id="knight",
    srd_ref="Knight",
    page=299,
    size="medium",
    creature_type="humanoid",
    armor_class=18,
    hp=52,
    hit_dice="8d8 + 16",
    speed_feet=30,
    scores=(16, 11, 14, 11, 11, 15),
    saves=dict(STR=3, DEX=0, CON=4, INT=0, WIS=2, CHA=2),
    initiative=0,
    condition_immunities=("frightened",),
    passive_perception=10,
    gear=("greatsword", "heavy_crossbow", "plate"),
    cr="3",
    xp=700,
    proficiency_bonus=2,
    attacks=(
        Attack(
            "greatsword",
            "Greatsword",
            "melee",
            5,
            2,
            6,
            3,
            "slashing",
            reach_feet=5,
            rider=Rider(1, 8, 0, "radiant"),
        ),
        Attack(
            "heavy_crossbow",
            "Heavy Crossbow",
            "ranged_weapon",
            2,
            2,
            10,
            0,
            "piercing",
            reach_feet=0,
            range_feet=100,
            long_range_feet=400,
            rider=Rider(1, 8, 0, "radiant"),
        ),
    ),
    multiattack=("greatsword", "greatsword"),
    parry=ParryReaction(ac_bonus=2),
    traits=("parry",),
)

# Monsters -> Toughs -> Tough (p. 329)
TOUGH = RavenBlock(
    id="tough",
    srd_ref="Tough",
    page=329,
    size="medium",
    creature_type="humanoid",
    armor_class=12,
    hp=32,
    hit_dice="5d8 + 10",
    speed_feet=30,
    scores=(15, 12, 14, 10, 10, 11),
    saves=dict(STR=2, DEX=1, CON=2, INT=0, WIS=0, CHA=0),
    initiative=1,
    passive_perception=10,
    gear=("heavy_crossbow", "leather", "mace"),
    cr="1/2",
    xp=100,
    proficiency_bonus=2,
    pack_tactics=True,
    traits=("pack_tactics",),
    attacks=(
        Attack("mace", "Mace", "melee", 4, 1, 6, 2, "bludgeoning", reach_feet=5),
        Attack(
            "heavy_crossbow",
            "Heavy Crossbow",
            "ranged_weapon",
            3,
            1,
            10,
            1,
            "piercing",
            reach_feet=0,
            range_feet=100,
            long_range_feet=400,
        ),
    ),
)

# Monsters -> Toughs -> Tough Boss (p. 329)
TOUGH_BOSS = RavenBlock(
    id="tough_boss",
    srd_ref="Tough Boss",
    page=329,
    size="medium",
    creature_type="humanoid",
    armor_class=16,
    hp=82,
    hit_dice="11d8 + 33",
    speed_feet=30,
    scores=(17, 14, 16, 11, 10, 11),
    saves=dict(STR=5, DEX=2, CON=5, INT=0, WIS=0, CHA=2),
    initiative=2,
    passive_perception=10,
    gear=("chain_mail", "heavy_crossbow", "warhammer"),
    cr="4",
    xp=1100,
    proficiency_bonus=2,
    pack_tactics=True,
    traits=("pack_tactics",),
    push_feet_on_hit={"warhammer": 10},
    attacks=(
        Attack("warhammer", "Warhammer", "melee", 5, 2, 8, 3, "bludgeoning", reach_feet=5),
        Attack(
            "heavy_crossbow",
            "Heavy Crossbow",
            "ranged_weapon",
            4,
            2,
            10,
            2,
            "piercing",
            reach_feet=0,
            range_feet=100,
            long_range_feet=400,
        ),
    ),
    multiattack=("warhammer", "warhammer"),
)

# Monsters -> Berserker (p. 260)
BERSERKER = RavenBlock(
    id="berserker",
    srd_ref="Berserker",
    page=260,
    size="medium",
    creature_type="humanoid",
    armor_class=13,
    hp=67,
    hit_dice="9d8 + 27",
    speed_feet=30,
    scores=(16, 12, 17, 9, 11, 9),
    saves=dict(STR=3, DEX=1, CON=3, INT=-1, WIS=0, CHA=-1),
    initiative=1,
    passive_perception=10,
    gear=("greataxe", "hide"),
    cr="2",
    xp=450,
    proficiency_bonus=2,
    bloodied_frenzy=True,
    traits=("bloodied_frenzy",),
    attacks=(
        Attack("greataxe", "Greataxe", "melee", 5, 1, 12, 3, "slashing", reach_feet=5),
    ),
)

# Monsters -> Gladiator (p. 286)
GLADIATOR = RavenBlock(
    id="gladiator",
    srd_ref="Gladiator",
    page=286,
    size="medium",
    creature_type="humanoid",
    armor_class=16,
    hp=112,
    hit_dice="15d8 + 45",
    speed_feet=30,
    scores=(18, 15, 16, 10, 12, 15),
    saves=dict(STR=7, DEX=5, CON=6, INT=0, WIS=4, CHA=2),
    initiative=5,
    skills=dict(athletics=10, performance=5),
    passive_perception=11,
    gear=("shield", "spear", "studded_leather"),
    cr="5",
    xp=1800,
    proficiency_bonus=3,
    parry=ParryReaction(ac_bonus=3),
    shield_bash=ShieldBashSpec(),
    traits=("parry", "shield_bash"),
    attacks=(
        Attack(
            "spear",
            "Spear",
            "melee",
            7,
            2,
            6,
            4,
            "piercing",
            reach_feet=5,
            range_feet=20,
            long_range_feet=60,
        ),
    ),
    multiattack=("spear", "spear", "spear"),
)

# Monsters -> Assassin (p. 257)
ASSASSIN = RavenBlock(
    id="assassin",
    srd_ref="Assassin",
    page=257,
    size="medium",
    creature_type="humanoid",
    armor_class=16,
    hp=97,
    hit_dice="15d8 + 30",
    speed_feet=30,
    scores=(11, 18, 14, 16, 11, 10),
    saves=dict(STR=0, DEX=7, CON=2, INT=6, WIS=0, CHA=0),
    initiative=10,
    skills=dict(acrobatics=7, perception=6, stealth=10),
    damage_resistances=("poison",),
    passive_perception=16,
    gear=("light_crossbow", "shortsword", "studded_leather"),
    cr="8",
    xp=3900,
    proficiency_bonus=3,
    evasion=True,
    cunning_action=True,
    traits=("evasion", "cunning_action"),
    attacks=(
        Attack(
            "shortsword",
            "Shortsword",
            "melee",
            7,
            1,
            6,
            4,
            "piercing",
            reach_feet=5,
            rider=Rider(5, 6, 0, "poison"),
            on_hit=SaveEffect("CON", 0, "poisoned", "start_of_attacker_next_turn"),
        ),
        Attack(
            "light_crossbow",
            "Light Crossbow",
            "ranged_weapon",
            7,
            1,
            8,
            4,
            "piercing",
            reach_feet=0,
            range_feet=80,
            long_range_feet=320,
            rider=Rider(6, 6, 0, "poison"),
        ),
    ),
    multiattack=("shortsword", "shortsword", "shortsword"),
    languages=("common", "thieves_cant"),
)

# Monsters -> Mages -> Mage (p. 302)
MAGE = RavenBlock(
    id="mage",
    srd_ref="Mage",
    page=302,
    size="medium",
    creature_type="humanoid",
    armor_class=15,
    hp=81,
    hit_dice="18d8",
    speed_feet=30,
    scores=(9, 14, 11, 17, 12, 11),
    saves=dict(STR=-1, DEX=2, CON=0, INT=6, WIS=4, CHA=0),
    initiative=2,
    skills=dict(arcana=6, history=6, perception=4),
    gear=("arcane_focus",),
    passive_perception=14,
    cr="6",
    xp=2300,
    proficiency_bonus=3,
    attacks=(
        Attack(
            "arcane_burst",
            "Arcane Burst",
            "ranged_weapon",
            6,
            3,
            8,
            3,
            "force",
            reach_feet=5,
            range_feet=120,
            long_range_feet=120,
        ),
    ),
    multiattack=("arcane_burst", "arcane_burst", "arcane_burst"),
    spellcasting=Spellcasting(
        ability="intelligence",
        save_dc=14,
        attack_bonus=6,
        at_will=("detect_magic", "light", "mage_armor", "mage_hand", "prestidigitation"),
        per_day={"fireball": 2, "invisibility": 2, "cone_of_cold": 1, "fly": 1},
        bonus_per_day={"misty_step": 3},
    ),
    reaction_spell=ReactionSpell("Protective Magic", ("counterspell", "shield"), 3),
    languages=("common", "elvish", "draconic", "orcish"),
)

# Monsters -> Druid (p. 279)
DRUID = RavenBlock(
    id="druid",
    srd_ref="Druid",
    page=279,
    size="medium",
    creature_type="humanoid",
    armor_class=13,
    hp=44,
    hit_dice="8d8 + 8",
    speed_feet=30,
    scores=(10, 12, 13, 12, 16, 11),
    saves=dict(STR=0, DEX=1, CON=1, INT=1, WIS=3, CHA=0),
    initiative=1,
    skills=dict(medicine=5, nature=3, perception=5),
    gear=("studded_leather",),
    passive_perception=15,
    cr="2",
    xp=450,
    proficiency_bonus=2,
    attacks=(
        Attack(
            "vine_staff",
            "Vine Staff",
            "melee",
            5,
            1,
            8,
            3,
            "bludgeoning",
            reach_feet=5,
            rider=Rider(1, 4, 0, "poison"),
        ),
        Attack(
            "verdant_wisp",
            "Verdant Wisp",
            "ranged_weapon",
            5,
            3,
            6,
            0,
            "radiant",
            reach_feet=0,
            range_feet=90,
            long_range_feet=90,
        ),
    ),
    multiattack=("vine_staff", "vine_staff"),
    spellcasting=Spellcasting(
        ability="wisdom",
        save_dc=13,
        attack_bonus=5,
        at_will=("druidcraft", "speak_with_animals"),
        per_day={"entangle": 2, "thunderwave": 2, "animal_messenger": 1, "longstrider": 1, "moonbeam": 1},
    ),
    languages=("common", "druidic", "sylvan"),
)

# Monsters -> Priests -> Priest (p. 313)
PRIEST = RavenBlock(
    id="priest",
    srd_ref="Priest",
    page=313,
    size="medium",
    creature_type="humanoid",
    armor_class=13,
    hp=38,
    hit_dice="7d8 + 7",
    speed_feet=30,
    scores=(16, 10, 12, 13, 16, 13),
    saves=dict(STR=3, DEX=0, CON=1, INT=1, WIS=3, CHA=1),
    initiative=0,
    skills=dict(medicine=7, perception=5, religion=5),
    gear=("chain_shirt", "holy_symbol", "mace"),
    passive_perception=15,
    cr="2",
    xp=450,
    proficiency_bonus=2,
    attacks=(
        Attack(
            "mace",
            "Mace",
            "melee",
            5,
            1,
            6,
            3,
            "bludgeoning",
            reach_feet=5,
            rider=Rider(2, 4, 0, "radiant"),
        ),
        Attack(
            "radiant_flame",
            "Radiant Flame",
            "ranged_weapon",
            5,
            2,
            10,
            0,
            "radiant",
            reach_feet=0,
            range_feet=60,
            long_range_feet=60,
        ),
    ),
    multiattack=("mace", "mace"),
    spellcasting=Spellcasting(
        ability="wisdom",
        save_dc=13,
        attack_bonus=5,
        at_will=("light", "thaumaturgy"),
        per_day={"spirit_guardians": 1},
        bonus_per_day={"bless": 3, "dispel_magic": 3, "healing_word": 3, "lesser_restoration": 3},
    ),
)


# ---------------------------------------------------------------------------
# Species-Tagged Raven / Orc / Ostrobard Troops (Exact SRD Templates + Species p. 85–86)
# ---------------------------------------------------------------------------


def _with_species(
    base: RavenBlock,
    *,
    block_id: str,
    species_overlay: Literal["elf", "orc"],
    source_anchor: str,
    darkvision_feet: int | None = None,
    extra_languages: tuple[str, ...] = (),
) -> RavenBlock:
    dv = darkvision_feet if darkvision_feet is not None else (120 if species_overlay == "orc" else 60)
    langs = tuple(dict.fromkeys([*base.languages, *extra_languages]))
    traits = tuple(dict.fromkeys([*base.traits, f"species_{species_overlay}"]))
    return RavenBlock(
        id=block_id,
        srd_ref=base.srd_ref,
        page=base.page,
        size=base.size,
        creature_type=base.creature_type,
        armor_class=base.armor_class,
        hp=base.hp,
        hit_dice=base.hit_dice,
        speed_feet=base.speed_feet,
        scores=base.scores,
        saves=dict(base.saves),
        initiative=base.initiative,
        skills=dict(base.skills),
        vulnerabilities=base.vulnerabilities,
        damage_immunities=base.damage_immunities,
        condition_immunities=base.condition_immunities,
        darkvision_feet=max(base.darkvision_feet, dv),
        passive_perception=base.passive_perception,
        gear=base.gear,
        cr=base.cr,
        xp=base.xp,
        proficiency_bonus=base.proficiency_bonus,
        attacks=base.attacks,
        multiattack=base.multiattack,
        traits=traits,
        spellcasting=base.spellcasting,
        damage_resistances=base.damage_resistances,
        swim_feet=base.swim_feet,
        footprint_squares=base.footprint_squares,
        species_overlay=species_overlay,
        languages=langs,
        parry=base.parry,
        reaction_spell=base.reaction_spell,
        shield_bash=base.shield_bash,
        pack_tactics=base.pack_tactics,
        bloodied_frenzy=base.bloodied_frenzy,
        evasion=base.evasion,
        cunning_action=base.cunning_action,
        push_feet_on_hit=dict(base.push_feet_on_hit),
        is_x1_adaptation=False,
        adaptation_basis="",
        source_anchor=source_anchor,
    )


RAVEN_ELF_SCOUT = _with_species(
    SCOUT,
    block_id="raven_elf_scout",
    species_overlay="elf",
    source_anchor="blackmarsh.hex.1905 / 1807 (RTF L351–360)",
    extra_languages=("elvish",),
)

RAVEN_ELVEN_BLADE = _with_species(
    WARRIOR_VETERAN,
    block_id="raven_elven_blade",
    species_overlay="elf",
    source_anchor="blackmarsh.hex.1905 / 1807 (RTF L351–360)",
    extra_languages=("elvish",),
)

RAVEN_ARCANIST = _with_species(
    MAGE,
    block_id="raven_arcanist",
    species_overlay="elf",
    source_anchor="blackmarsh.hex.1807 (RTF L351–354)",
    extra_languages=("elvish",),
)

RAVEN_SHADOW_INFILTRATOR = _with_species(
    ASSASSIN,
    block_id="raven_shadow_infiltrator",
    species_overlay="elf",
    source_anchor="blackmarsh.hex.1807 (RTF L351–354)",
    extra_languages=("elvish",),
)

ORC_RAIDER = _with_species(
    TOUGH,
    block_id="orc_raider",
    species_overlay="orc",
    source_anchor="blackmarsh.hex.1911 / 2207 (RTF L361–362, L380–381)",
    extra_languages=("orcish",),
)

ORC_BERSERKER = _with_species(
    BERSERKER,
    block_id="orc_berserker",
    species_overlay="orc",
    source_anchor="blackmarsh.hex.2207 / 2306 (RTF L380–383)",
    extra_languages=("orcish",),
)

ORC_GUARD_VETERAN = _with_species(
    WARRIOR_VETERAN,
    block_id="orc_guard_veteran",
    species_overlay="orc",
    source_anchor="blackmarsh.hex.2109 guards Ftr 3, Orc (RTF L372)",
    extra_languages=("orcish",),
)

ORC_BRUISER = _with_species(
    TOUGH_BOSS,
    block_id="orc_bruiser",
    species_overlay="orc",
    source_anchor="blackmarsh.hex.2109 / 2207 (RTF L371–381)",
    extra_languages=("orcish",),
)

SHAMAN_GMUNG = _with_species(
    MAGE,
    block_id="shaman_gmung",
    species_overlay="orc",
    source_anchor="blackmarsh.hex.2207 shaman G'mung (Mu6) (RTF L380)",
    extra_languages=("orcish",),
)


# ---------------------------------------------------------------------------
# X1 Reviewed Named Commanders (GRILL_DECISIONS.md Q1, Q2, Q4)
# ---------------------------------------------------------------------------

RINISAR_ANOTHIL = RavenBlock(
    id="rinisar_anothil",
    srd_ref="Warrior Veteran",
    page=334,
    size="medium",
    creature_type="humanoid",
    armor_class=16,
    hp=58,
    hit_dice="9d8 + 18",
    speed_feet=30,
    scores=(14, 16, 14, 15, 12, 12),
    saves=dict(STR=4, DEX=3, CON=4, INT=4, WIS=1, CHA=1),
    initiative=3,
    skills=dict(arcana=4, athletics=4, perception=3, stealth=5),
    gear=("chain_shirt", "longsword", "longbow", "arcane_focus"),
    darkvision_feet=60,
    passive_perception=13,
    cr="4",
    xp=1100,
    proficiency_bonus=2,
    species_overlay="elf",
    languages=("common", "elvish"),
    attacks=(
        Attack("longsword", "Longsword", "melee", 5, 1, 8, 3, "slashing", reach_feet=5),
        Attack(
            "longbow",
            "Longbow",
            "ranged_weapon",
            5,
            1,
            8,
            3,
            "piercing",
            reach_feet=0,
            range_feet=150,
            long_range_feet=600,
        ),
    ),
    multiattack=("longsword", "longsword"),
    spellcasting=Spellcasting(
        ability="intelligence",
        save_dc=12,
        attack_bonus=4,
        at_will=("fire_bolt", "minor_illusion"),
        per_day={"magic_missile": 2, "burning_hands": 1, "web": 1},
        bonus_per_day={"misty_step": 2},
    ),
    reaction_spell=ReactionSpell("Shield", ("shield",), 2),
    traits=("species_elf",),
    is_x1_adaptation=True,
    adaptation_basis=(
        "X1 CR 4 Eldritch Skirmisher for Rinisar Anothil (1905, Ftr 2/Mu 2, Elf) grounded in "
        "SRD 5.2 Warrior Veteran (p. 334), Elf traits (p. 85), and Mage-style spells (p. 302)."
    ),
    source_anchor="blackmarsh.hex.1905 (RTF L359–360)",
)

KINKARIS = RavenBlock(
    id="kinkaris",
    srd_ref="Gladiator",
    page=286,
    size="medium",
    creature_type="humanoid",
    armor_class=17,
    hp=119,
    hit_dice="14d8 + 56",
    speed_feet=30,
    scores=(18, 14, 18, 10, 11, 14),
    saves=dict(STR=7, DEX=2, CON=7, INT=0, WIS=3, CHA=2),
    initiative=2,
    skills=dict(athletics=7, deception=5, intimidation=5),
    gear=("chain_shirt", "shield", "longsword", "javelin"),
    darkvision_feet=120,
    passive_perception=10,
    cr="6",
    xp=2300,
    proficiency_bonus=3,
    species_overlay="orc",
    languages=("common", "orcish", "elvish"),
    attacks=(
        Attack("tribute_cleaver", "Tribute Cleaver", "melee", 7, 1, 10, 4, "slashing", reach_feet=5),
        Attack(
            "javelin",
            "Javelin",
            "ranged_weapon",
            7,
            1,
            6,
            4,
            "piercing",
            reach_feet=5,
            range_feet=30,
            long_range_feet=120,
        ),
    ),
    multiattack=("tribute_cleaver", "tribute_cleaver", "tribute_cleaver"),
    parry=ParryReaction(ac_bonus=3),
    shield_bash=ShieldBashSpec(),
    traits=("parry", "shield_bash", "species_orc"),
    is_x1_adaptation=True,
    adaptation_basis=(
        "X1 Grill Q2-approved CR 6 Orc Tribute Warlord resolving 2109 Kinkaris contradiction "
        "(L371 Ftr6, L cover title vs L372 Ftr7, C actual conduct) on SRD 5.2 Gladiator (p. 286) + "
        "Tough Boss (p. 329) + Orc Species traits (p. 86)."
    ),
    source_anchor="blackmarsh.hex.2109 (RTF L371–373)",
)

KING_SUDUK = RavenBlock(
    id="king_suduk",
    srd_ref="Gladiator",
    page=286,
    size="medium",
    creature_type="humanoid",
    armor_class=16,
    hp=136,
    hit_dice="16d8 + 64",
    speed_feet=30,
    scores=(20, 12, 18, 10, 12, 15),
    saves=dict(STR=8, DEX=1, CON=7, INT=0, WIS=4, CHA=2),
    initiative=4,
    skills=dict(athletics=8, intimidation=5, perception=4),
    gear=("chain_mail", "greataxe", "javelin"),
    darkvision_feet=120,
    passive_perception=14,
    cr="7",
    xp=2900,
    proficiency_bonus=3,
    species_overlay="orc",
    languages=("common", "orcish"),
    attacks=(
        Attack("bloodcrusher_greataxe", "Bloodcrusher Greataxe", "melee", 8, 1, 12, 5, "slashing", reach_feet=5),
        Attack(
            "javelin",
            "Heavy Javelin",
            "ranged_weapon",
            8,
            2,
            6,
            5,
            "piercing",
            reach_feet=5,
            range_feet=30,
            long_range_feet=120,
        ),
    ),
    multiattack=("bloodcrusher_greataxe", "bloodcrusher_greataxe", "bloodcrusher_greataxe"),
    parry=ParryReaction(ac_bonus=3),
    warchief_roar=WarchiefRoarSpec(),
    traits=("parry", "warchief_roar", "species_orc"),
    is_x1_adaptation=True,
    adaptation_basis=(
        "X1 CR 7 Bloodcrusher King for King Suduk (2207, Ftr 8, Orc) built on SRD 5.2 Gladiator "
        "(p. 286) + Tough Boss (p. 329) + Orc Species traits (p. 86)."
    ),
    source_anchor="blackmarsh.hex.2207 (RTF L380–381)",
)

AUTARCH_ELANA = RavenBlock(
    id="autarch_elana",
    srd_ref="Mage",
    page=302,
    size="medium",
    creature_type="humanoid",
    armor_class=17,
    hp=142,
    hit_dice="19d8 + 57",
    speed_feet=30,
    scores=(14, 16, 16, 18, 13, 15),
    saves=dict(STR=2, DEX=7, CON=7, INT=8, WIS=5, CHA=2),
    initiative=7,
    skills=dict(arcana=8, history=8, insight=5, persuasion=6),
    gear=("chain_shirt", "longsword", "arcane_focus"),
    darkvision_feet=60,
    passive_perception=11,
    cr="9",
    xp=5000,
    proficiency_bonus=4,
    species_overlay="elf",
    languages=("common", "elvish", "draconic", "orcish"),
    attacks=(
        Attack(
            "raven_runeblade",
            "Raven Runeblade",
            "melee",
            7,
            1,
            8,
            3,
            "slashing",
            reach_feet=5,
            rider=Rider(2, 6, 0, "force"),
        ),
        Attack(
            "arcane_burst",
            "Arcane Burst",
            "ranged_weapon",
            8,
            3,
            8,
            4,
            "force",
            reach_feet=5,
            range_feet=120,
            long_range_feet=120,
        ),
    ),
    multiattack=("raven_runeblade", "raven_runeblade", "arcane_burst"),
    spellcasting=Spellcasting(
        ability="intelligence",
        save_dc=16,
        attack_bonus=8,
        at_will=("detect_magic", "fire_bolt", "light", "mage_hand", "prestidigitation"),
        per_day={
            "lightning_bolt": 2,
            "dimension_door": 2,
            "invisibility": 2,
            "fly": 2,
            "cone_of_cold": 1,
            "wall_of_force": 1,
        },
        bonus_per_day={"misty_step": 3},
    ),
    parry=ParryReaction(ac_bonus=3),
    reaction_spell=ReactionSpell("Protective Magic", ("counterspell", "shield"), 3),
    traits=("parry", "protective_magic", "species_elf"),
    is_x1_adaptation=True,
    adaptation_basis=(
        "X1 CR 9 Raven Autarch for Autarch Elana (1807, Ftr4/Mu8, Elf) built on SRD 5.2 Mage / "
        "Archmage (p. 302) + Gladiator Parry (p. 286) + Elf Species traits (p. 85)."
    ),
    source_anchor="blackmarsh.hex.1807 (RTF L351–354)",
)

BEDEWALD_ATHELING = _with_species(
    KNIGHT,
    block_id="bedewald_atheling",
    species_overlay="elf",  # keeps exact Knight stats as non-orc border officer reference
    source_anchor="blackmarsh.hex.1602 Wessex Keep (RTF L340–342)",
)
# Bedewald is Human (Ostrobard), so construct cleanly without Elf overlay:
BEDEWALD_ATHELING = RavenBlock(
    id="bedewald_atheling",
    srd_ref="Knight",
    page=299,
    size="medium",
    creature_type="humanoid",
    armor_class=18,
    hp=52,
    hit_dice="8d8 + 16",
    speed_feet=30,
    scores=(16, 11, 14, 11, 11, 15),
    saves=dict(STR=3, DEX=0, CON=4, INT=0, WIS=2, CHA=2),
    initiative=0,
    condition_immunities=("frightened",),
    passive_perception=10,
    gear=("greatsword", "heavy_crossbow", "plate"),
    cr="3",
    xp=700,
    proficiency_bonus=2,
    species_overlay="none",
    languages=("common",),
    attacks=KNIGHT.attacks,
    multiattack=KNIGHT.multiattack,
    parry=KNIGHT.parry,
    traits=("parry",),
    source_anchor="blackmarsh.hex.1602 Wessex Keep (RTF L340–342)",
)


# ---------------------------------------------------------------------------
# Registries & Unit Overlay
# ---------------------------------------------------------------------------

RAVEN_EXACT_BLOCKS: dict[str, RavenBlock] = {
    "Hydra": HYDRA,
    "Scout": SCOUT,
    "Warrior Infantry": WARRIOR_INFANTRY,
    "Warrior Veteran": WARRIOR_VETERAN,
    "Knight": KNIGHT,
    "Tough": TOUGH,
    "Tough Boss": TOUGH_BOSS,
    "Berserker": BERSERKER,
    "Gladiator": GLADIATOR,
    "Assassin": ASSASSIN,
    "Mage": MAGE,
    "Druid": DRUID,
    "Priest": PRIEST,
}

RAVEN_BY_ID: dict[str, RavenBlock] = {
    b.id: b
    for b in (
        HYDRA,
        SCOUT,
        WARRIOR_INFANTRY,
        WARRIOR_VETERAN,
        KNIGHT,
        TOUGH,
        TOUGH_BOSS,
        BERSERKER,
        GLADIATOR,
        ASSASSIN,
        MAGE,
        DRUID,
        PRIEST,
        RAVEN_ELF_SCOUT,
        RAVEN_ELVEN_BLADE,
        RAVEN_ARCANIST,
        RAVEN_SHADOW_INFILTRATOR,
        ORC_RAIDER,
        ORC_BERSERKER,
        ORC_GUARD_VETERAN,
        ORC_BRUISER,
        SHAMAN_GMUNG,
        RINISAR_ANOTHIL,
        KINKARIS,
        KING_SUDUK,
        AUTARCH_ELANA,
        BEDEWALD_ATHELING,
    )
}

# Raven Phase 2: native Huge (3x3) "hydra" unit kind wired alongside reviewed stand-ins
RAVEN_PHASE1_KINDS: dict[str, str] = {
    "hydra": "hydra",
    "scout": "ranger",
    "warrior_infantry": "bandit_short_sword",
    "warrior_veteran": "human_male_fighter_two_handed_sword",
    "knight": "fighter",
    "tough": "bandit_short_sword",
    "tough_boss": "human_male_fighter_two_handed_sword",
    "berserker": "barbarian",
    "gladiator": "fighter",
    "assassin": "elf_rogue",
    "mage": "mage",
    "druid": "cleric",
    "priest": "human_female_cleric",
    "raven_elf_scout": "elf_rogue",
    "raven_elven_blade": "elf_mage",
    "raven_arcanist": "elf_mage",
    "raven_shadow_infiltrator": "elf_rogue",
    "orc_raider": "orc_warrior",
    "orc_berserker": "orc_warrior",
    "orc_guard_veteran": "orc_warrior",
    "orc_bruiser": "orc_warrior",
    "shaman_gmung": "goblin_shaman",
    "rinisar_anothil": "elf_mage",
    "kinkaris": "kinkaris",
    "king_suduk": "king_suduk",
    "autarch_elana": "autarch_elana",
    "bedewald_atheling": "fighter",
}


def resolve_raven_creature(block_id_or_ref: str) -> RavenBlock:
    """Resolve an exact Raven creature ID or exact SRD 5.2 name; fail loudly otherwise."""
    if block_id_or_ref in RAVEN_BY_ID:
        return RAVEN_BY_ID[block_id_or_ref]
    if block_id_or_ref in RAVEN_EXACT_BLOCKS:
        return RAVEN_EXACT_BLOCKS[block_id_or_ref]
    raise ValueError(f"Unknown Raven SRD/X1 creature reference: {block_id_or_ref}")


def raven_block_for(unit: Any) -> RavenBlock | None:
    key = getattr(unit, "stat_block", "") or ""
    return RAVEN_BY_ID.get(key)


def apply_raven_block(unit: Any, block: RavenBlock) -> Any:
    """Overlay a RavenBlock onto an existing arena Unit cleanly."""
    apply_block(unit, block)
    unit.damage_resistances = list(block.damage_resistances)
    if hasattr(unit, "footprint_w"):
        unit.footprint_w = block.footprint_squares
    if hasattr(unit, "footprint_h"):
        unit.footprint_h = block.footprint_squares
    if hasattr(unit, "languages"):
        unit.languages = list(block.languages)
    if hasattr(unit, "granted_abilities"):
        unit.granted_abilities = []
    # Clear L3-L6 slots so overlaid NPCs don't inherit previous sheet slots.
    for rank in (3, 4, 5, 6):
        if hasattr(unit, f"spell_slots_{rank}"):
            setattr(unit, f"spell_slots_{rank}", 0)
            setattr(unit, f"spell_slots_{rank}_max", 0)
    if block.species_overlay in {"elf", "orc"}:
        unit.species_id = block.species_overlay
        if block.species_overlay == "elf":
            unit.sleeps = False
        elif block.species_overlay == "orc":
            unit.feature_uses["adrenaline_rush"] = block.proficiency_bonus
            unit.feature_uses["relentless_endurance"] = 1
    if block.parry is not None:
        unit.feature_uses["parry_ac_bonus"] = block.parry.ac_bonus
    if block.reaction_spell is not None:
        key = f"reaction:{block.reaction_spell.name.lower().replace(' ', '_')}"
        unit.feature_uses[key] = block.reaction_spell.uses_per_day
    if block.warchief_roar is not None:
        unit.feature_uses["warchief_roar"] = block.warchief_roar.uses_per_short_rest
    if block.multiple_heads is not None:
        initial = HydraState(
            living_heads=block.multiple_heads.starting_heads,
            extra_opportunity_reactions_remaining=max(0, block.multiple_heads.starting_heads - 1),
        )
        save_hydra_state(unit, initial)
    return unit


# ---------------------------------------------------------------------------
# Pure SRD 5.2 Mechanical Resolvers — Hydra, Orc Relentless, Fire Gear
# ---------------------------------------------------------------------------


class HydraState(_Strict):
    """Exact SRD 5.2 Hydra Multiple Heads & Reactive Heads state (p. 297)."""

    living_heads: int = Field(default=5, ge=0)
    turn_damage_accumulated: int = Field(default=0, ge=0)
    severed_this_turn: bool = False
    heads_died_since_last_turn: int = Field(default=0, ge=0)
    took_fire_since_last_turn: bool = False
    extra_opportunity_reactions_remaining: int = Field(default=4, ge=0)
    burning: bool = False
    oil_coated_rounds: int = Field(default=0, ge=0)


def get_hydra_state(unit: Any) -> HydraState:
    """Read persisted HydraState from `unit.spell_modifiers`, falling back to `unit.feature_uses`."""
    mods = getattr(unit, "spell_modifiers", None)
    raw = mods.get("hydra_state") if isinstance(mods, dict) else None
    if isinstance(raw, dict):
        try:
            return HydraState.model_validate(raw)
        except Exception:
            pass
    uses = getattr(unit, "feature_uses", None) or {}
    default_heads = HYDRA.multiple_heads.starting_heads if HYDRA.multiple_heads else 5
    living = int(uses.get("hydra_living_heads", default_heads))
    return HydraState(
        living_heads=living,
        turn_damage_accumulated=int(uses.get("hydra_turn_damage", 0)),
        severed_this_turn=bool(uses.get("hydra_severed_this_turn", 0)),
        heads_died_since_last_turn=int(uses.get("hydra_heads_died_since_last_turn", 0)),
        took_fire_since_last_turn=bool(uses.get("hydra_took_fire_since_last_turn", 0)),
        extra_opportunity_reactions_remaining=int(
            uses.get("hydra_extra_oa_remaining", max(0, living - 1))
        ),
        burning=bool(uses.get("hydra_burning", 0)),
        oil_coated_rounds=int(uses.get("hydra_oil_coated_rounds", 0)),
    )


def save_hydra_state(unit: Any, state: HydraState) -> None:
    """Persist HydraState JSON-safely onto `unit.spell_modifiers` and `unit.feature_uses`."""
    mods = getattr(unit, "spell_modifiers", None)
    if isinstance(mods, dict):
        mods["hydra_state"] = state.model_dump(mode="json")
    uses = getattr(unit, "feature_uses", None)
    if isinstance(uses, dict):
        uses["hydra_living_heads"] = state.living_heads
        uses["hydra_turn_damage"] = state.turn_damage_accumulated
        uses["hydra_severed_this_turn"] = 1 if state.severed_this_turn else 0
        uses["hydra_heads_died_since_last_turn"] = state.heads_died_since_last_turn
        uses["hydra_took_fire_since_last_turn"] = 1 if state.took_fire_since_last_turn else 0
        uses["hydra_extra_oa_remaining"] = state.extra_opportunity_reactions_remaining
        uses["hydra_burning"] = 1 if state.burning else 0
        uses["hydra_oil_coated_rounds"] = state.oil_coated_rounds


class HydraDamageOutcome(_Strict):
    damage_dealt: int
    oil_bonus_fire_dealt: int = 0
    fire_applied: bool = False
    head_severed: bool = False
    living_heads: int
    hydra_dead: bool = False


class HydraTurnEndOutcome(_Strict):
    regrew_heads: int = 0
    hp_regained: int = 0
    regrowth_suppressed_by_fire: bool = False
    living_heads: int
    extra_opportunity_reactions: int
    hydra_dead: bool = False


def apply_hydra_damage_event(
    state: HydraState,
    *,
    hp: int,
    damage_amount: int,
    damage_type: str,
    spec: MultipleHeadsSpec = HYDRA.multiple_heads or MultipleHeadsSpec(),
) -> tuple[HydraDamageOutcome, int]:
    """Apply a single damage instance to a Hydra during one combatant's turn.

    SRD 5.2 Hydra -> Multiple Heads (p. 297, rules/SRD_CC_v5.2.pdf):
    - Whenever the hydra takes 25 damage or more on a single turn, one of its heads dies.
    - The hydra dies if all its heads are dead (or if HP drops to 0).
    - Taking Fire damage suppresses head regrowth until the end of the Hydra's next turn.
    - Also triggers extra +5 Fire damage if coated in Oil (SRD 5.2 p. 98) on a Fire hit.
    """
    dmg = max(0, int(damage_amount))
    dtype = damage_type.strip().lower()
    oil_bonus = 0
    is_fire = dtype == spec.suppressed_by_damage_type and dmg > 0
    if is_fire and state.oil_coated_rounds > 0:
        oil_bonus = 5
        state.oil_coated_rounds = 0

    total_dmg = dmg + oil_bonus
    new_hp = max(0, hp - total_dmg)
    if total_dmg > 0 and dtype == spec.suppressed_by_damage_type:
        state.took_fire_since_last_turn = True

    state.turn_damage_accumulated += total_dmg
    head_severed = False
    if (
        not state.severed_this_turn
        and state.living_heads > 0
        and state.turn_damage_accumulated >= spec.sever_damage_threshold
    ):
        state.living_heads -= 1
        state.heads_died_since_last_turn += 1
        state.severed_this_turn = True
        head_severed = True
        state.extra_opportunity_reactions_remaining = max(0, state.living_heads - 1)

    hydra_dead = new_hp <= 0 or state.living_heads <= 0
    return (
        HydraDamageOutcome(
            damage_dealt=dmg,
            oil_bonus_fire_dealt=oil_bonus,
            fire_applied=is_fire,
            head_severed=head_severed,
            living_heads=state.living_heads,
            hydra_dead=hydra_dead,
        ),
        new_hp,
    )


def reset_hydra_turn_damage_window(state: HydraState) -> None:
    """Call at the end of ANY combatant's turn to reset the per-turn 25-damage threshold."""
    state.turn_damage_accumulated = 0
    state.severed_this_turn = False


def resolve_hydra_start_of_turn(
    state: HydraState,
    *,
    hp: int,
    dice: Dice | None = None,
    spec: MultipleHeadsSpec = HYDRA.multiple_heads or MultipleHeadsSpec(),
) -> tuple[int, int]:
    """Start of Hydra's turn: refresh Reactive Heads reactions and apply Burning hazard if lit.

    Returns `(burning_fire_damage_taken, new_hp)`.
    """
    if hp <= 0 or state.living_heads <= 0:
        return 0, 0
    state.extra_opportunity_reactions_remaining = max(0, state.living_heads - 1)
    if state.oil_coated_rounds > 0:
        state.oil_coated_rounds -= 1
    burn_dmg = 0
    new_hp = hp
    if state.burning:
        roller = dice if dice is not None else Dice()
        burn_dmg = roller.roll(1, 4)
        _, new_hp = apply_hydra_damage_event(
            state,
            hp=hp,
            damage_amount=burn_dmg,
            damage_type="fire",
            spec=spec,
        )
    return burn_dmg, new_hp


def resolve_hydra_end_of_turn(
    state: HydraState,
    *,
    hp: int,
    hp_max: int = HYDRA.hp,
    spec: MultipleHeadsSpec = HYDRA.multiple_heads or MultipleHeadsSpec(),
) -> tuple[HydraTurnEndOutcome, int]:
    """End of Hydra's turn: grow 2 heads per dead head & regain 20 HP unless Fire suppressed.

    SRD 5.2 Hydra -> Multiple Heads (p. 297, rules/SRD_CC_v5.2.pdf).
    """
    reset_hydra_turn_damage_window(state)
    if hp <= 0 or state.living_heads <= 0:
        return (
            HydraTurnEndOutcome(
                living_heads=state.living_heads,
                extra_opportunity_reactions=0,
                hydra_dead=True,
            ),
            0,
        )

    regrew = 0
    healed = 0
    suppressed = False
    new_hp = hp
    if state.heads_died_since_last_turn > 0:
        if state.took_fire_since_last_turn:
            suppressed = True
        else:
            regrew = state.heads_died_since_last_turn * spec.regrowth_heads_per_severed
            state.living_heads += regrew
            target_hp = min(hp_max, hp + spec.regrowth_heal_hp)
            healed = max(0, target_hp - hp)
            new_hp = target_hp

    state.heads_died_since_last_turn = 0
    state.took_fire_since_last_turn = False
    state.extra_opportunity_reactions_remaining = max(0, state.living_heads - 1)
    return (
        HydraTurnEndOutcome(
            regrew_heads=regrew,
            hp_regained=healed,
            regrowth_suppressed_by_fire=suppressed,
            living_heads=state.living_heads,
            extra_opportunity_reactions=state.extra_opportunity_reactions_remaining,
            hydra_dead=False,
        ),
        new_hp,
    )


def hydra_multiattack_count(state: HydraState) -> int:
    """Multiattack (p. 297): Hydra makes as many Bite attacks as it has living heads."""
    return max(0, state.living_heads)


def spend_hydra_opportunity_reaction(state: HydraState, standard_reaction_available: bool) -> tuple[bool, bool]:
    """Reactive Heads (p. 297): spend standard Reaction first, then extra OA Reactions.

    Returns `(allowed, updated_standard_reaction_available)`.
    """
    if standard_reaction_available:
        return True, False
    if state.extra_opportunity_reactions_remaining > 0:
        state.extra_opportunity_reactions_remaining -= 1
        return True, False
    return False, False


# ---------------------------------------------------------------------------
# Non-Spell SRD 5.2 Fire Gear Resolvers (Alchemist's Fire p. 94, Oil p. 98, Torch p. 100)
# ---------------------------------------------------------------------------


class FireGearThrowResult(_Strict):
    gear_id: Literal["alchemists_fire", "oil_flask"]
    dc: int
    target_save_total: int
    hit: bool
    fire_damage: int = 0
    applied_burning: bool = False
    applied_oil_coat_rounds: int = 0


def fire_gear_throw_dc(attacker_dex: int, attacker_pb: int) -> int:
    """SRD 5.2 pp. 94, 98: DC 8 + DEX modifier + Proficiency Bonus."""
    return 8 + ability_modifier(attacker_dex) + attacker_pb


def resolve_alchemists_fire_throw(
    *,
    attacker_dex: int,
    attacker_pb: int,
    target_dex_save_mod: int,
    dice: Dice,
) -> FireGearThrowResult:
    """Alchemist's Fire (p. 94) + Burning hazard (p. 178): DC 8+DEX+PB or 1d4 Fire & Burning."""
    dc = fire_gear_throw_dc(attacker_dex, attacker_pb)
    save_total = dice.d20() + target_dex_save_mod
    hit = save_total < dc
    dmg = dice.roll(1, 4) if hit else 0
    return FireGearThrowResult(
        gear_id="alchemists_fire",
        dc=dc,
        target_save_total=save_total,
        hit=hit,
        fire_damage=dmg,
        applied_burning=hit,
    )


def resolve_oil_flask_throw(
    *,
    attacker_dex: int,
    attacker_pb: int,
    target_dex_save_mod: int,
    dice: Dice,
) -> FireGearThrowResult:
    """Oil (p. 98): DC 8+DEX+PB or covered in oil for 1 minute (10 rounds; +5 next Fire)."""
    dc = fire_gear_throw_dc(attacker_dex, attacker_pb)
    save_total = dice.d20() + target_dex_save_mod
    hit = save_total < dc
    return FireGearThrowResult(
        gear_id="oil_flask",
        dc=dc,
        target_save_total=save_total,
        hit=hit,
        applied_oil_coat_rounds=10 if hit else 0,
    )


# ---------------------------------------------------------------------------
# Martial Commander & Orc Species Trait Helpers
# ---------------------------------------------------------------------------


def resolve_parry(
    block: RavenBlock | None,
    *,
    attack_total: int,
    base_ac: int,
    is_melee_attack: bool = True,
    is_critical: bool = False,
    reaction_available: bool = True,
    holding_weapon: bool = True,
) -> tuple[bool, int, bool]:
    """Parry Reaction (+2/+3 AC vs melee hit; never prevents natural-20 critical hit)."""
    parry = block.parry if block is not None else None
    if (
        parry is None
        or not is_melee_attack
        or not reaction_available
        or (parry.requires_weapon and not holding_weapon)
        or is_critical
        or attack_total < base_ac
    ):
        return False, base_ac, False
    boosted_ac = base_ac + parry.ac_bonus
    if attack_total < boosted_ac:
        return True, boosted_ac, True
    return False, base_ac, False


def apply_orc_relentless_endurance(
    *,
    species_overlay: str,
    hp_before: int,
    damage_taken: int,
    uses_remaining: int,
    killed_outright: bool = False,
) -> tuple[int, int, bool]:
    """Orc -> Relentless Endurance (p. 86): drop to 1 HP instead of 0 HP once per Long Rest.

    Returns `(new_hp, new_uses_remaining, triggered)`.
    """
    raw_after = hp_before - max(0, damage_taken)
    if (
        species_overlay == "orc"
        and raw_after <= 0
        and hp_before > 0
        and uses_remaining > 0
        and not killed_outright
    ):
        return 1, uses_remaining - 1, True
    return max(0, raw_after), uses_remaining, False
