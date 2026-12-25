"""Tests for reusable SRD 5.2 flight, altitude, falling & 1309 perimeter ascent rules.

Rules authority: Flying & Falling (p. 182), Feather Fall (p. 130), Fly (p. 133),
rules/SRD_CC_v5.2.pdf; attribution in NOTICE.
"""
from __future__ import annotations

import random

from models import Unit, Vec3
from srd.creatures_dragon_mountain import YOUNG_RED_DRAGON, apply_dragon_mountain_block
from srd.dice import Dice
from srd.flight_rules import (
    compute_flyer_altitude_step,
    resolve_aerial_grounding,
    resolve_perimeter_ascent,
    should_fall_from_flight,
    vertical_reach_gap_ok,
)


def _make_dragon(altitude: int = 30) -> Unit:
    u = Unit(id="d1", name="Young Red Dragon", kind="red_dragon", controller="ai", position=Vec3(x=4, y=4, z=0))
    apply_dragon_mountain_block(u, YOUNG_RED_DRAGON)
    u.flight_altitude_feet = altitude
    return u


def test_vertical_reach_gap_scales_with_reach_feet():
    ground = Unit(id="h1", name="Hero", kind="fighter", controller="player", position=Vec3(x=3, y=4, z=0))
    airborne = _make_dragon(altitude=10)
    assert not vertical_reach_gap_ok(ground, airborne, reach_feet=5)
    assert vertical_reach_gap_ok(ground, airborne, reach_feet=10)
    assert vertical_reach_gap_ok(airborne, ground, reach_feet=10)


def test_non_hover_flyer_falls_when_prone_and_takes_falling_damage():
    dragon = _make_dragon(altitude=30)
    dragon.conditions.append("prone")
    falls, reason = should_fall_from_flight(dragon)
    assert falls and reason == "condition:prone"
    outcome = resolve_aerial_grounding(dragon, Dice(random.Random(7)))
    assert outcome.fell
    assert outcome.drop_feet == 30
    assert outcome.fall_dice == 3
    assert 3 <= outcome.damage <= 18
    assert outcome.lands_prone
    assert dragon.flight_altitude_feet == 0


def test_feather_fall_mitigates_aerial_fall_to_zero_damage():
    dragon = _make_dragon(altitude=40)
    dragon.conditions.extend(["incapacitated", "feather_fall"])
    outcome = resolve_aerial_grounding(dragon, Dice(random.Random(11)))
    assert outcome.fell
    assert outcome.damage == 0
    assert not outcome.lands_prone
    assert outcome.mitigated_by == "feather_fall"
    assert dragon.flight_altitude_feet == 0


def test_hovering_unit_does_not_fall_from_prone():
    cloud = Unit(id="c1", name="Cloud", kind="mage", controller="player", position=Vec3(x=2, y=2, z=0))
    cloud.flight_altitude_feet = 30
    cloud.conditions.extend(["wind_walk", "prone"])
    falls, reason = should_fall_from_flight(cloud)
    assert not falls and reason == "hovering"


def test_flyer_altitude_step_swoops_for_melee_and_climbs_for_breath():
    dragon = _make_dragon(altitude=0)
    _, alt_breath = compute_flyer_altitude_step(
        dragon,
        prefer_melee=False,
        melee_reach_feet=10,
        breath_or_ranged_ready=True,
        ceiling_feet=30,
    )
    assert alt_breath == 20
    _, alt_melee = compute_flyer_altitude_step(
        dragon,
        prefer_melee=True,
        melee_reach_feet=10,
        breath_or_ranged_ready=False,
        ceiling_feet=30,
    )
    assert alt_melee == 5


def test_perimeter_ascent_1309_all_paths():
    by_fly = resolve_perimeter_ascent(
        has_flight_magic=True,
        has_naomi_tide_chart=False,
        has_piton_kit=False,
        best_athletics_bonus=0,
        has_feather_fall=False,
    )
    assert by_fly.succeeded and by_fly.hp_damage_each == 0 and by_fly.method == "flight_magic"

    by_chart = resolve_perimeter_ascent(
        has_flight_magic=False,
        has_naomi_tide_chart=True,
        has_piton_kit=False,
        best_athletics_bonus=0,
        has_feather_fall=False,
    )
    assert by_chart.succeeded and by_chart.hp_damage_each == 0 and by_chart.method == "naomi_tide_chart"

    by_piton = resolve_perimeter_ascent(
        has_flight_magic=False,
        has_naomi_tide_chart=False,
        has_piton_kit=True,
        best_athletics_bonus=3,
        has_feather_fall=False,
        roll_d20=8,
    )
    assert by_piton.succeeded and by_piton.hp_damage_each == 0 and by_piton.method == "athletics_climb"

    by_slip_ff = resolve_perimeter_ascent(
        has_flight_magic=False,
        has_naomi_tide_chart=False,
        has_piton_kit=False,
        best_athletics_bonus=1,
        has_feather_fall=True,
        roll_d20=5,
    )
    assert by_slip_ff.succeeded and by_slip_ff.hp_damage_each == 0 and by_slip_ff.mitigated_by == "feather_fall"

    by_slip_raw = resolve_perimeter_ascent(
        has_flight_magic=False,
        has_naomi_tide_chart=False,
        has_piton_kit=False,
        best_athletics_bonus=1,
        has_feather_fall=False,
        roll_d20=5,
    )
    assert by_slip_raw.succeeded and by_slip_raw.hp_damage_each == 7
