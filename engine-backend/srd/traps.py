"""Typed SRD 5.2 trap definitions and scaling tables for WorldSession.

Rules: Gameplay Toolbox → Traps (Collapsing Roof, Falling Net, Fire-Casting Statue,
Hidden Pit, Poisoned Darts, Poisoned Needle, Spiked Pit), pp199–201;
Playing the Game → Damage and Healing (Saving Throws and Damage: roll once for all
targets; Half Damage rounds down); rules/SRD_CC_v5.2.pdf; attribution in NOTICE.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

TrapKind = Literal[
    "poisoned_needle",
    "falling_net",
    "hidden_pit",
    "spiked_pit",
    "collapsing_roof",
    "fire_casting_statue",
    "poisoned_darts",
]
TrapTier = Literal["1-4", "5-10", "11-16", "17-20"]
TrapReset = Literal["inert_after_trigger", "rearm", "rearm_until"]
TrapTargetMode = Literal["single", "party"]


@dataclass(frozen=True, slots=True)
class DamageDice:
    dice: int
    die: int
    damage_type: str


@dataclass(frozen=True, slots=True)
class TrapSpecDef:
    kind: TrapKind
    name: str
    nature: str
    save_ability: Literal["STR", "DEX", "CON"] | None
    save_dc_by_tier: dict[TrapTier, int]
    primary_damage_by_tier: dict[TrapTier, DamageDice] | None
    secondary_damage_by_tier: dict[TrapTier, DamageDice] | None
    dart_count_die: int | None
    on_success: Literal["half", "no_damage"]
    condition: str | None
    condition_rounds: int
    reset: TrapReset
    default_max_triggers: int | None
    target_mode: TrapTargetMode
    detect_skill: str
    detect_dc: int
    magic_school: str | None
    knock_avoids: bool
    escape_dc_by_tier: dict[TrapTier, int] | None


SRD_TRAPS: dict[TrapKind, TrapSpecDef] = {
    "poisoned_needle": TrapSpecDef(
        kind="poisoned_needle",
        name="Poisoned Needle",
        nature="a poisoned lock mechanism",
        save_ability="CON",
        save_dc_by_tier={"1-4": 11, "5-10": 13, "11-16": 15, "17-20": 17},
        primary_damage_by_tier={
            "1-4": DamageDice(1, 10, "poison"),
            "5-10": DamageDice(2, 10, "poison"),
            "11-16": DamageDice(4, 10, "poison"),
            "17-20": DamageDice(10, 10, "poison"),
        },
        secondary_damage_by_tier=None,
        dart_count_die=None,
        on_success="half",
        condition="poisoned",
        condition_rounds=600,  # 1 hour
        reset="inert_after_trigger",
        default_max_triggers=1,
        target_mode="single",
        detect_skill="perception",
        detect_dc=15,
        magic_school=None,
        knock_avoids=True,
        escape_dc_by_tier=None,
    ),
    "falling_net": TrapSpecDef(
        kind="falling_net",
        name="Falling Net",
        nature="a tripwire-triggered weighted net",
        save_ability="DEX",
        save_dc_by_tier={"1-4": 10, "5-10": 12, "11-16": 14, "17-20": 16},
        primary_damage_by_tier=None,
        secondary_damage_by_tier=None,
        dart_count_die=None,
        on_success="no_damage",
        condition="restrained",
        condition_rounds=0,  # Until escaped or net destroyed
        reset="inert_after_trigger",
        default_max_triggers=1,
        target_mode="single",
        detect_skill="perception",
        detect_dc=11,
        magic_school=None,
        knock_avoids=False,
        escape_dc_by_tier={"1-4": 10, "5-10": 12, "11-16": 14, "17-20": 16},
    ),
    "hidden_pit": TrapSpecDef(
        kind="hidden_pit",
        name="Hidden Pit",
        nature="a concealed trapdoor pit",
        save_ability=None,
        save_dc_by_tier={"1-4": 0, "5-10": 0, "11-16": 0, "17-20": 0},
        primary_damage_by_tier={
            "1-4": DamageDice(1, 6, "bludgeoning"),
            "5-10": DamageDice(3, 6, "bludgeoning"),
            "11-16": DamageDice(6, 6, "bludgeoning"),
            "17-20": DamageDice(12, 6, "bludgeoning"),
        },
        secondary_damage_by_tier=None,
        dart_count_die=None,
        on_success="no_damage",
        condition=None,
        condition_rounds=0,
        reset="inert_after_trigger",
        default_max_triggers=1,
        target_mode="single",
        detect_skill="investigation",
        detect_dc=15,
        magic_school=None,
        knock_avoids=False,
        escape_dc_by_tier={"1-4": 10, "5-10": 12, "11-16": 15, "17-20": 15},
    ),
    "spiked_pit": TrapSpecDef(
        kind="spiked_pit",
        name="Spiked Pit",
        nature="a concealed spiked pitfall",
        save_ability=None,
        save_dc_by_tier={"1-4": 0, "5-10": 0, "11-16": 0, "17-20": 0},
        primary_damage_by_tier={
            "1-4": DamageDice(1, 6, "bludgeoning"),
            "5-10": DamageDice(3, 6, "bludgeoning"),
            "11-16": DamageDice(6, 6, "bludgeoning"),
            "17-20": DamageDice(12, 6, "bludgeoning"),
        },
        secondary_damage_by_tier={
            "1-4": DamageDice(2, 8, "piercing"),
            "5-10": DamageDice(3, 8, "piercing"),
            "11-16": DamageDice(8, 8, "piercing"),
            "17-20": DamageDice(13, 8, "piercing"),
        },
        dart_count_die=None,
        on_success="no_damage",
        condition=None,
        condition_rounds=0,
        reset="inert_after_trigger",
        default_max_triggers=1,
        target_mode="single",
        detect_skill="investigation",
        detect_dc=15,
        magic_school=None,
        knock_avoids=False,
        escape_dc_by_tier={"1-4": 10, "5-10": 12, "11-16": 15, "17-20": 15},
    ),
    "collapsing_roof": TrapSpecDef(
        kind="collapsing_roof",
        name="Collapsing Roof",
        nature="a tripwire-rigged collapsing ceiling",
        save_ability="DEX",
        save_dc_by_tier={"1-4": 13, "5-10": 15, "11-16": 17, "17-20": 19},
        primary_damage_by_tier={
            "1-4": DamageDice(2, 10, "bludgeoning"),
            "5-10": DamageDice(4, 10, "bludgeoning"),
            "11-16": DamageDice(10, 10, "bludgeoning"),
            "17-20": DamageDice(18, 10, "bludgeoning"),
        },
        secondary_damage_by_tier=None,
        dart_count_die=None,
        on_success="half",
        condition=None,
        condition_rounds=0,
        reset="inert_after_trigger",
        default_max_triggers=1,
        target_mode="party",
        detect_skill="perception",
        detect_dc=11,
        magic_school=None,
        knock_avoids=False,
        escape_dc_by_tier=None,
    ),
    "fire_casting_statue": TrapSpecDef(
        kind="fire_casting_statue",
        name="Fire-Casting Statue",
        nature="a magical fire-casting glyph and pressure plate",
        save_ability="DEX",
        save_dc_by_tier={"1-4": 15, "5-10": 15, "11-16": 15, "17-20": 15},
        primary_damage_by_tier={
            "1-4": DamageDice(2, 10, "fire"),
            "5-10": DamageDice(4, 10, "fire"),
            "11-16": DamageDice(10, 10, "fire"),
            "17-20": DamageDice(18, 10, "fire"),
        },
        secondary_damage_by_tier=None,
        dart_count_die=None,
        on_success="half",
        condition=None,
        condition_rounds=0,
        reset="rearm",
        default_max_triggers=None,
        target_mode="party",
        detect_skill="perception",
        detect_dc=10,
        magic_school="Evocation",
        knock_avoids=False,
        escape_dc_by_tier=None,
    ),
    "poisoned_darts": TrapSpecDef(
        kind="poisoned_darts",
        name="Poisoned Darts",
        nature="concealed wall dart tubes tied to a pressure plate",
        save_ability="DEX",
        save_dc_by_tier={"1-4": 13, "5-10": 13, "11-16": 13, "17-20": 13},
        primary_damage_by_tier={
            "1-4": DamageDice(1, 6, "poison"),
            "5-10": DamageDice(2, 6, "poison"),
            "11-16": DamageDice(4, 6, "poison"),
            "17-20": DamageDice(7, 6, "poison"),
        },
        secondary_damage_by_tier=None,
        dart_count_die=3,  # 1d3 darts per SRD 5.2 p200
        on_success="no_damage",
        condition=None,
        condition_rounds=0,
        reset="rearm_until",
        default_max_triggers=3,
        target_mode="party",
        detect_skill="perception",
        detect_dc=15,
        magic_school=None,
        knock_avoids=False,
        escape_dc_by_tier=None,
    ),
}
