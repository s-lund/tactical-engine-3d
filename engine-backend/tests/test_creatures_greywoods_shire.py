"""Verbatim SRD 5.2 stat block & live combat mechanics tests for Blackmarsh — Greywoods, Stardell Falls & the Halfling Shire (L5–9).

Rules citation:
- Monsters -> Fire Elemental (pp. 281–282), Salamander (p. 318),
  Animals -> Giant Constrictor Snake (p. 347), Giant Venomous Snake (p. 351),
  Swarm of Venomous Snakes (p. 359), ``rules/SRD_CC_v5.2.pdf``; see repo-root ``NOTICE``.
"""
from __future__ import annotations

import random

from game import GameSession
from models import Unit, Vec3
from srd.creatures_greywoods_shire import (
    FIRE_ELEMENTAL,
    GIANT_CONSTRICTOR_SNAKE,
    GIANT_VENOMOUS_SNAKE,
    SALAMANDER,
    SWARM_OF_VENOMOUS_SNAKES,
    apply_greywoods_shire_block,
    is_water_susceptible_fire_elemental,
    resolve_greywoods_shire_creature,
)
from srd.creatures_legacy import block_for_any
from srd.dice import Dice
from srd.effects import _BUFF_ROWS, collect_unit_effects


def test_verbatim_srd_5_2_greywoods_shire_stat_blocks():
    # Fire Elemental (pp. 281–282)
    assert FIRE_ELEMENTAL.page == 281
    assert FIRE_ELEMENTAL.size == "large" and FIRE_ELEMENTAL.footprint_squares == 2
    assert FIRE_ELEMENTAL.armor_class == 13 and FIRE_ELEMENTAL.hp == 93
    assert FIRE_ELEMENTAL.speed_feet == 50 and FIRE_ELEMENTAL.cr == "5" and FIRE_ELEMENTAL.xp == 1800
    assert FIRE_ELEMENTAL.scores == (10, 17, 16, 6, 10, 7)
    assert "fire" in FIRE_ELEMENTAL.damage_immunities and "poison" in FIRE_ELEMENTAL.damage_immunities
    assert set(FIRE_ELEMENTAL.damage_resistances) == {"bludgeoning", "piercing", "slashing"}
    assert FIRE_ELEMENTAL.fire_aura is not None and FIRE_ELEMENTAL.fire_aura.radius_feet == 10
    assert FIRE_ELEMENTAL.burn_applies_burning is True
    assert FIRE_ELEMENTAL.water_susceptibility_cold_dice == 1

    # Salamander (p. 318)
    assert SALAMANDER.page == 318
    assert SALAMANDER.size == "large" and SALAMANDER.footprint_squares == 2
    assert SALAMANDER.armor_class == 15 and SALAMANDER.hp == 90
    assert SALAMANDER.cr == "5" and SALAMANDER.xp == 1800
    assert SALAMANDER.damage_vulnerabilities == ("cold",)
    assert SALAMANDER.damage_immunities == ("fire",)
    assert SALAMANDER.fire_aura is not None and SALAMANDER.fire_aura.radius_feet == 5
    assert SALAMANDER.constrict is not None and SALAMANDER.constrict.save_dc == 15
    assert SALAMANDER.constrict.applies_restrained is True

    # Giant Constrictor Snake (p. 347)
    assert GIANT_CONSTRICTOR_SNAKE.page == 347
    assert GIANT_CONSTRICTOR_SNAKE.size == "huge" and GIANT_CONSTRICTOR_SNAKE.footprint_squares == 3
    assert GIANT_CONSTRICTOR_SNAKE.armor_class == 12 and GIANT_CONSTRICTOR_SNAKE.hp == 60
    assert GIANT_CONSTRICTOR_SNAKE.cr == "2" and GIANT_CONSTRICTOR_SNAKE.xp == 450
    assert GIANT_CONSTRICTOR_SNAKE.constrict is not None and GIANT_CONSTRICTOR_SNAKE.constrict.save_dc == 14
    assert GIANT_CONSTRICTOR_SNAKE.constrict.applies_restrained is False

    # Giant Venomous Snake (p. 351) & Swarm of Venomous Snakes (p. 359)
    assert GIANT_VENOMOUS_SNAKE.page == 351 and GIANT_VENOMOUS_SNAKE.hp == 11 and GIANT_VENOMOUS_SNAKE.armor_class == 14
    assert SWARM_OF_VENOMOUS_SNAKES.page == 359 and SWARM_OF_VENOMOUS_SNAKES.hp == 36
    assert SWARM_OF_VENOMOUS_SNAKES.swarm_bloodied_die == 4 and SWARM_OF_VENOMOUS_SNAKES.is_swarm is True

    # Reused verbatim blocks resolve cleanly without duplication
    assert resolve_greywoods_shire_creature("ochre_jelly").srd_ref == "Ochre Jelly"
    assert resolve_greywoods_shire_creature("black_pudding").srd_ref == "Black Pudding"
    assert resolve_greywoods_shire_creature("griffon").srd_ref == "Griffon"


def test_live_fire_elemental_burn_fire_aura_and_water_susceptibility():
    game = GameSession(rng=random.Random(804))
    hero = Unit(
        id="hero-1",
        name="Ada",
        kind="fighter",
        controller="player",
        position=Vec3(x=4, y=4, z=0),
        hp=60,
        hp_max=60,
        armor_class=16,
        conditions=["gw_viz_flask"],
    )
    fe = Unit(
        id="fe-1",
        name="Breach Fire Elemental",
        kind="fire_elemental",
        controller="ai",
        position=Vec3(x=6, y=4, z=0),
    )
    apply_greywoods_shire_block(fe, FIRE_ELEMENTAL)
    game.units = {"hero-1": hero, "fe-1": fe}
    assert block_for_any(fe) is FIRE_ELEMENTAL
    assert is_water_susceptible_fire_elemental(fe) is True

    # Burn on-hit ignites target (SRD 5.2 p. 282)
    game._use_block_attack(fe, "burn")
    game._block_on_hit(fe, hero, Dice(random.Random(7)))
    assert "burning" in hero.conditions

    # Water Susceptibility splashes Cold damage when hero with Stardell Mist-Flask hits Fire Elemental
    hp_before = fe.hp
    held = game._prep_damage_on_hit(hero, fe, Dice(random.Random(11)))
    assert fe.hp < hp_before
    assert [e.attack_name for e in held] == ["Water Susceptibility"]

    # End-of-turn Fire Aura sears creatures within 10 ft (SRD 5.2 p. 281)
    hero.conditions = []
    hero_hp_before = hero.hp
    game._dragon_mountain_end_any_turn(ending_unit_id="fe-1")
    assert hero.hp < hero_hp_before
    assert "burning" in hero.conditions


def test_live_constrict_grapple_and_salamander_restrained():
    game = GameSession(rng=random.Random(302))
    hero = Unit(
        id="hero-1",
        name="Corin",
        kind="elf_rogue",
        controller="player",
        position=Vec3(x=5, y=5, z=0),
        hp=55,
        hp_max=55,
        strength=8,
        size="medium",
    )
    snake = Unit(
        id="snake-1",
        name="Rednut Constrictor",
        kind="giant_constrictor_snake",
        controller="ai",
        position=Vec3(x=6, y=5, z=0),
    )
    apply_greywoods_shire_block(snake, GIANT_CONSTRICTOR_SNAKE)
    sal = Unit(
        id="sal-1",
        name="Breach Salamander",
        kind="salamander",
        controller="ai",
        position=Vec3(x=4, y=5, z=0),
    )
    apply_greywoods_shire_block(sal, SALAMANDER)
    game.units = {"hero-1": hero, "snake-1": snake, "sal-1": sal}

    # Force low save roll for deterministic failure check
    game.rng = random.Random(1)
    res_snake = game._resolve_gw_constrict(snake, hero, GIANT_CONSTRICTOR_SNAKE.constrict, multiattack=True)
    assert res_snake is not None
    if not res_snake.save_success:
        assert "grappled" in hero.conditions
        assert "restrained" not in hero.conditions

    # Salamander Constrict applies Grappled + Restrained on failed DC 15 STR save
    hero.conditions = []
    for seed_try in range(1, 30):
        game.rng = random.Random(seed_try)
        res_sal = game._resolve_gw_constrict(sal, hero, SALAMANDER.constrict, multiattack=True)
        if res_sal is not None and not res_sal.save_success:
            assert "grappled" in hero.conditions
            assert "restrained" in hero.conditions
            break
    else:
        raise AssertionError("Expected Salamander Constrict failed save across seeds")


def test_greywoods_status_effects_have_clean_hud_labels():
    hero = Unit(
        id="hero-buff",
        name="Ada",
        kind="fighter",
        controller="player",
        position=Vec3(x=1, y=1, z=0),
        conditions=["gw_viz_flask", "gw_antivenom", "gw_ash_ward", "gw_alkali_lime"],
    )
    effects = collect_unit_effects(hero, [hero])
    by_id = {e.id: e for e in effects}
    for cid in ("gw_viz_flask", "gw_antivenom", "gw_ash_ward", "gw_alkali_lime"):
        effect_id, detail, icon = _BUFF_ROWS[cid]
        assert effect_id in by_id
        assert "gw_" not in by_id[effect_id].label.lower()
        assert detail and len(detail) > 15 and icon
