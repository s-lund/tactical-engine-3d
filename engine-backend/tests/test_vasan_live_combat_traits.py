"""Live combat-engine tests for Blackmarsh Vasan SRD 5.2 & X1 traits.

Exercises unified `block_for_any`, Giant Crab / Reef Crab Matriarch Claw Grapple
(Animals -> Giant Crab, p. 347, rules/SRD_CC_v5.2.pdf), Berserker & Egil Bloodied Frenzy
(Monsters -> Berserker, p. 260, rules/SRD_CC_v5.2.pdf), Warrior Infantry Pack Tactics
(Monsters -> Warriors -> Warrior Infantry, pp. 333-334, rules/SRD_CC_v5.2.pdf),
Vasan Parry reactions, Holmgang <= 25% HP yield, King Ragnar stupor state, and
`place_giant_crab_demo` (`?check=giant_crab`). Attribution in NOTICE.
"""
from __future__ import annotations

import random

from combat import _attack_roll_flags
from game import GameSession
from models import Unit, Vec3
from srd.creatures_legacy import block_for_any
from srd.creatures_vasan import (
    BERSERKER,
    CHIEF_YNGVAR,
    EGIL_LONGHAIR,
    GIANT_CRAB,
    KING_RAGNAR,
    REEF_CRAB_MATRIARCH,
    VASAN_HUSCARL,
    WARRIOR_INFANTRY,
    apply_ragnar_stupor_state,
    apply_vasan_block,
    bloodied_frenzy_active,
)
from srd.dice import Dice
from srd.saves import resolve_save
from srd.sheets import apply_sheet


def _hero(uid: str, x: int, y: int, *, size: str = "medium") -> Unit:
    u = apply_sheet(Unit(id=uid, name=uid, kind="fighter", controller="player", position=Vec3(x=x, y=y, z=0), facing="N"))
    u.size = size  # type: ignore[assignment]
    u.hp = u.hp_max = 60
    return u


def _vasan_unit(uid: str, blk, x: int, y: int, *, ragnar_sober: bool = True) -> Unit:
    u = apply_sheet(Unit(id=uid, name=blk.srd_ref, kind="barbarian", controller="ai", position=Vec3(x=x, y=y, z=0), facing="S"))
    apply_vasan_block(u, blk, ragnar_sober=ragnar_sober)
    return u


def test_block_for_any_resolves_all_vasan_unique_blocks():
    for blk in (GIANT_CRAB, REEF_CRAB_MATRIARCH, VASAN_HUSCARL, EGIL_LONGHAIR, KING_RAGNAR, CHIEF_YNGVAR):
        u = _vasan_unit(f"u-{blk.id}", blk, 2, 2)
        assert block_for_any(u) is blk


def test_giant_crab_and_matriarch_claw_grapple_cap_and_size_rules():
    """Animals -> Giant Crab (p. 347, rules/SRD_CC_v5.2.pdf): 2-claw cap, Medium/smaller, DC 11."""
    game = GameSession(random.Random(7))
    game.reset_arena(12, 10)
    crab = _vasan_unit("crab-1", GIANT_CRAB, 5, 5)
    h1 = _hero("h1", 5, 6)
    h2 = _hero("h2", 6, 5)
    h3 = _hero("h3", 4, 5)
    large_h = _hero("h-large", 5, 4, size="large")
    for u in (crab, h1, h2, h3, large_h):
        game.units[u.id] = u
    game._use_block_attack(crab, "claw")

    # Large target is immune to Medium Giant Crab claw grapple
    game._vasan_on_hit(crab, large_h)
    assert "grappled" not in large_h.conditions

    # Two claws grapple h1 and h2 (DC 11); third Medium target h3 cannot be grappled while both claws are full
    game._vasan_on_hit(crab, h1)
    game._vasan_on_hit(crab, h2)
    game._vasan_on_hit(crab, h3)
    assert "grappled" in h1.conditions
    assert "grappled" in h2.conditions
    assert "grappled" not in h3.conditions
    assert next(e for e in h1.status_sources if e["spell"] == "grapple")["dc"] == 11

    # Reef Crab Matriarch (X1 Large) grapples Large targets with escape DC 14
    matriarch = _vasan_unit("matriarch-1", REEF_CRAB_MATRIARCH, 8, 4)
    game.units[matriarch.id] = matriarch
    large_h2 = _hero("h-large-2", 8, 6, size="large")
    game.units[large_h2.id] = large_h2
    game._use_block_attack(matriarch, "crushing_claw")
    game._vasan_on_hit(matriarch, large_h2)
    assert "grappled" in large_h2.conditions
    assert next(e for e in large_h2.status_sources if e["spell"] == "grapple")["dc"] == 14


def test_bloodied_frenzy_grants_live_attack_and_save_advantage_only_when_bloodied():
    """Monsters -> Berserker, Bloodied Frenzy (p. 260, rules/SRD_CC_v5.2.pdf)."""
    bers = _vasan_unit("bers-1", BERSERKER, 5, 5)
    hero = _hero("h1", 5, 6)
    units = [bers, hero]

    # Full HP (67/67): no Bloodied Frenzy
    assert bloodied_frenzy_active(bers) is False
    adv_full, _ = _attack_roll_flags(
        bers, hero, units, kind="melee", strength_attack=True, shillelagh_on=False,
        advantage=False, extra_disadvantage=False, botanical_context=None,
    )
    assert adv_full is False
    save_full = resolve_save(Dice(random.Random(11)), score=bers.wisdom, dc=15, ability="WIS", target=bers)
    assert save_full.advantage is False

    # Bloodied (33/67 <= 33): Advantage on both attack rolls and saving throws
    bers.hp = 33
    assert bloodied_frenzy_active(bers) is True
    adv_bloodied, _ = _attack_roll_flags(
        bers, hero, units, kind="melee", strength_attack=True, shillelagh_on=False,
        advantage=False, extra_disadvantage=False, botanical_context=None,
    )
    assert adv_bloodied is True
    save_bloodied = resolve_save(Dice(random.Random(11)), score=bers.wisdom, dc=15, ability="WIS", target=bers)
    assert save_bloodied.advantage is True


def test_warrior_infantry_pack_tactics_live_advantage():
    """Monsters -> Warriors -> Warrior Infantry (pp. 333-334, rules/SRD_CC_v5.2.pdf)."""
    w1 = _vasan_unit("w1", WARRIOR_INFANTRY, 5, 5)
    w2 = _vasan_unit("w2", WARRIOR_INFANTRY, 6, 6)
    hero = _hero("h1", 5, 6)

    adv_alone, _ = _attack_roll_flags(
        w1, hero, [w1, hero], kind="melee", strength_attack=True, shillelagh_on=False,
        advantage=False, extra_disadvantage=False, botanical_context=None,
    )
    assert adv_alone is False

    adv_pack, _ = _attack_roll_flags(
        w1, hero, [w1, w2, hero], kind="melee", strength_attack=True, shillelagh_on=False,
        advantage=False, extra_disadvantage=False, botanical_context=None,
    )
    assert adv_pack is True


def test_vasan_parry_reaction_turns_near_hit_into_miss_and_respects_crits():
    from combat import AttackResult

    game = GameSession(random.Random(5))
    game.reset_arena(12, 10)
    hero = _hero("h1", 5, 6)
    hero.attack_kind = "melee"
    yngvar = _vasan_unit("yngvar-1", CHIEF_YNGVAR, 5, 5)  # AC 18, Parry +4 -> AC 22
    game.units[hero.id] = hero
    game.units[yngvar.id] = yngvar

    # Melee hit with total 20 (hits AC 18, misses parried AC 22) -> parried and spends reaction
    near_hit = AttackResult(
        d20=13, d20_total=20, target_ac=18, outcome="hit",
        critical=False, damage=10, damage_faces=(6,),
    )
    after = game._block_parry_reaction(hero, yngvar, near_hit)
    assert after.outcome == "miss" and after.damage == 0 and after.target_ac == 22
    assert yngvar.reaction_available is False

    # Reaction already spent -> second hit lands
    after2 = game._block_parry_reaction(hero, yngvar, near_hit)
    assert after2.outcome == "hit" and after2.damage == 10

    # Critical hit is never parried even with fresh reaction
    yngvar.reaction_available = True
    crit = AttackResult(
        d20=20, d20_total=27, target_ac=18, outcome="hit",
        critical=True, damage=18, damage_faces=(6, 6),
    )
    after_crit = game._block_parry_reaction(hero, yngvar, crit)
    assert after_crit.outcome == "hit" and after_crit.critical is True
    assert yngvar.reaction_available is True


def test_holmgang_yield_and_ragnar_stupor_and_giant_crab_demo():
    game = GameSession(random.Random(3))
    game.reset_arena(12, 10)
    hero = _hero("h1", 5, 7)
    egil = _vasan_unit("egil-1", EGIL_LONGHAIR, 5, 4)  # 119 HP -> 25% threshold = 29 HP
    guard = _vasan_unit("huscarl-1", VASAN_HUSCARL, 6, 4)
    for u in (hero, egil, guard):
        game.units[u.id] = u
    game.arena_encounter_id = "encounter.bmv.egil_command"
    game.mark_arena_started()
    game.surrender_trigger = "holmgang_yield"
    game.holmgang_leader_id = egil.id

    # Above 25% HP -> no yield
    egil.hp = 40
    game._check_surrender()
    assert not egil.surrendered and not game.combat_surrendered

    # At <= 25% HP (> 0) -> leader and hearth-guard yield together
    egil.hp = 29
    game._check_surrender()
    assert egil.surrendered and guard.surrendered and game.combat_surrendered
    game._check_combat_over()
    assert game.combat_over and not game.combat_wiped

    # Ragnar stupor vs sober toggle
    ragnar = _vasan_unit("ragnar-1", KING_RAGNAR, 3, 3, ragnar_sober=False)
    assert "ragnar_drunken_stupor" in ragnar.spell_modifiers
    assert ragnar.feature_uses["indomitable"] == 0 and ragnar.hp_max == 136
    apply_ragnar_stupor_state(ragnar, sober=True)
    assert "ragnar_drunken_stupor" not in ragnar.spell_modifiers
    assert ragnar.feature_uses["indomitable"] == 1

    # ?check=giant_crab, ?check=vasan_berserker, ?check=vasan_huscarl sandbox demos
    for method, uid, kind, expected_hp, expected_ac in (
        ("place_giant_crab_demo", "giant-crab-1", "giant_crab", 13, 15),
        ("place_vasan_berserker_demo", "vasan-berserker-1", "vasan_berserker", 67, 13),
        ("place_vasan_huscarl_demo", "vasan-huscarl-1", "vasan_huscarl", 75, 17),
    ):
        demo = GameSession(random.Random(0))
        getattr(demo, method)()
        assert uid in demo.units
        u = demo.units[uid]
        assert u.kind == kind and u.hp_max == expected_hp and u.armor_class == expected_ac and u.facing == "S"

    # Campaign live spawns use native Vasan combatant kinds
    from campaign_arcs_vasan import spawn_vasan_unit
    assert spawn_vasan_unit("b1", "Berserker", "berserker", 4, 4).kind == "vasan_berserker"
    assert spawn_vasan_unit("h1", "Huscarl", "vasan_huscarl", 5, 4).kind == "vasan_huscarl"
    assert spawn_vasan_unit("c1", "Crab", "giant_crab", 6, 4).kind == "giant_crab"
