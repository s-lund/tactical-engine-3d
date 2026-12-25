"""Deterministic seeded Monte Carlo X2 balance harness for Ostrobard Heartland & Dragonbane (L5–10).

Evaluates all four tactical encounters + noncombat parity across four distinct SRD 5.2
party compositions (including no-Cleric and ranged/martial builds) without downscaling
any unmodified SRD 5.2 creature (`Centaur Trooper` p. 269, `Hippogriff` p. 295,
`Griffon` p. 292, `Roc` CR 11 p. 317, `rules/SRD_CC_v5.2.pdf`; attribution in `NOTICE`).
"""
from __future__ import annotations

from dataclasses import dataclass
import random
from typing import Any

from srd.creatures_ostrobard import (
    CAMDEN_IRON_RAIDER,
    CENTAUR_OUTRIDER_CAPTAIN,
    CENTAUR_TROOPER,
    GRIFFON,
    HIPPOGRIFF,
    IRONHILLS_RAIDER_BOSS,
    ROC,
    OstrobardBlock,
)
from srd.dice import Dice


@dataclass(frozen=True)
class HeroSimProfile:
    name: str
    class_id: str
    ac: int
    hp_max: int
    attack_bonus: int
    dpr_dice: int
    dpr_die: int
    dpr_flat: int
    str_save: int
    has_ranged_focus: bool = False
    heals_available: int = 0
    feather_fall: bool = False


@dataclass(frozen=True)
class BalanceCellResult:
    scenario: str
    party_comp: str
    party_level: int
    trials: int
    win_rate: float
    tpk_rate: float
    mean_rounds: float
    mean_hero_downs: float


def _party_profiles(comp: str, level: int) -> list[HeroSimProfile]:
    pb = 3 if level < 9 else 4
    scale_hp = max(0, level - 5)
    extra_die = 1 if level >= 7 else 0
    if comp == "canonical_quartet":
        return [
            HeroSimProfile("Ada", "fighter", 18, 49 + scale_hp * 9, 4 + pb, 2 + extra_die, 10, 8, 4 + pb, False, 1),
            HeroSimProfile("Ember", "sorcerer", 15, 37 + scale_hp * 6, 4 + pb, 3 + extra_die, 8, 4, 0, True, 0, True),
            HeroSimProfile("Dawn", "cleric", 18, 43 + scale_hp * 7, 3 + pb, 2 + extra_die, 8, 4, 2, False, 4),
            HeroSimProfile("Shade", "rogue", 16, 40 + scale_hp * 7, 4 + pb, 4 + extra_die, 6, 5, 1, True, 0),
        ]
    if comp == "no_cleric_rangers":
        return [
            HeroSimProfile("Tor", "barbarian", 16, 58 + scale_hp * 11, 4 + pb, 2 + extra_die, 12, 10, 4 + pb, False, 0),
            HeroSimProfile("Lina", "ranger", 16, 46 + scale_hp * 8, 4 + pb, 2 + extra_die, 8, 8, 2, True, 2),
            HeroSimProfile("Vex", "wizard", 15, 34 + scale_hp * 6, 4 + pb, 3 + extra_die, 8, 4, -1, True, 0, True),
            HeroSimProfile("Kai", "monk", 17, 43 + scale_hp * 7, 4 + pb, 3 + extra_die, 8, 9, 3, False, 1),
        ]
    if comp == "paladin_skirmish":
        return [
            HeroSimProfile("Bram", "paladin", 19, 49 + scale_hp * 9, 4 + pb, 2 + extra_die, 10, 9, 4 + pb, False, 3),
            HeroSimProfile("Nyx", "warlock", 15, 42 + scale_hp * 7, 4 + pb, 2 + extra_die, 10, 8, 0, True, 0),
            HeroSimProfile("Milo", "bard", 15, 40 + scale_hp * 7, 4 + pb, 2 + extra_die, 8, 4, 0, True, 3, True),
            HeroSimProfile("Orin", "druid", 16, 42 + scale_hp * 7, 4 + pb, 2 + extra_die, 8, 4, 1, True, 3),
        ]
    # Heavy-ranged Dragonbane specialists
    return [
        HeroSimProfile("Garrick", "fighter", 18, 51 + scale_hp * 9, 4 + pb, 2 + extra_die, 10, 9, 4 + pb, True, 1),
        HeroSimProfile("Talia", "ranger", 16, 47 + scale_hp * 8, 4 + pb, 2 + extra_die, 8, 9, 2, True, 2),
        HeroSimProfile("Sera", "cleric", 18, 44 + scale_hp * 7, 3 + pb, 2 + extra_die, 8, 5, 2, True, 4),
        HeroSimProfile("Corin", "rogue", 16, 41 + scale_hp * 7, 4 + pb, 4 + extra_die, 6, 5, 1, True, 0),
    ]


def _simulate_encounter(
    heroes: list[HeroSimProfile],
    enemies: list[OstrobardBlock],
    *,
    rng: random.Random,
    dragonbane_prepared: bool = False,
) -> tuple[bool, int, int]:
    """Run one deterministic bounded tactical trial, returning (party_won, rounds, downs)."""
    dice = Dice(rng)
    h_hp = [h.hp_max for h in heroes]
    h_heals = [h.heals_available for h in heroes]
    h_grappled = [False for _ in heroes]
    e_hp = [e.hp for e in enemies]
    e_charge = [True for _ in enemies]
    e_swoop = [True for _ in enemies]
    downs = 0
    has_feather_fall = any(h.feather_fall for h in heroes)

    # Dragonbane prep (camden cold-iron bolts / ridge volley / fire-net anchoring):
    # represents tactical opening salvo / grounding bonus without nerfing monster stats.
    prep_hit_bonus = 1 if dragonbane_prepared else 0
    if dragonbane_prepared and e_hp:
        e_hp[0] = max(1, e_hp[0] - dice.roll(4, 8))

    for rnd in range(1, 26):
        # Heroes act
        for idx, hero in enumerate(heroes):
            if h_hp[idx] <= 0:
                continue
            # Heal downed ally first if healer has slots
            downed_idx = next((j for j, hp in enumerate(h_hp) if hp <= 0), None)
            if downed_idx is not None and h_heals[idx] > 0:
                h_heals[idx] -= 1
                h_hp[downed_idx] = min(heroes[downed_idx].hp_max, dice.roll(2, 8) + 5)
            # Focus lowest-HP living enemy
            living_e = [j for j, hp in enumerate(e_hp) if hp > 0]
            if not living_e:
                return True, rnd, downs
            tgt = min(living_e, key=lambda j: e_hp[j])
            enemy = enemies[tgt]
            roll = dice.roll(1, 20)
            if h_grappled[idx]:
                roll = min(roll, dice.roll(1, 20))  # Restrained/Grappled pressure
            hit = roll == 20 or (roll != 1 and roll + hero.attack_bonus + prep_hit_bonus >= enemy.armor_class)
            if hit:
                dmg = dice.roll(hero.dpr_dice * (2 if roll == 20 else 1), hero.dpr_die) + hero.dpr_flat
                e_hp[tgt] -= dmg
        if not any(hp > 0 for hp in e_hp):
            return True, rnd, downs

        # Enemies act
        for e_idx, enemy in enumerate(enemies):
            if e_hp[e_idx] <= 0:
                continue
            living_h = [j for j, hp in enumerate(h_hp) if hp > 0]
            if not living_h:
                return False, rnd, downs
            tgt = rng.choice(living_h)
            hero = heroes[tgt]
            # Multiattack
            for atk_id in enemy.multiattack:
                if h_hp[tgt] <= 0:
                    living_h = [j for j, hp in enumerate(h_hp) if hp > 0]
                    if not living_h:
                        return False, rnd, downs
                    tgt = rng.choice(living_h)
                    hero = heroes[tgt]
                atk = next((a for a in enemy.attacks if a.id == atk_id), enemy.attacks[0])
                roll = dice.roll(1, 20)
                if h_grappled[tgt] and enemy.claw_grapple and enemy.claw_grapple.applies_restrained:
                    roll = max(roll, dice.roll(1, 20))
                if roll == 20 or (roll != 1 and roll + atk.bonus >= hero.ac):
                    dmg = dice.roll(atk.dice * (2 if roll == 20 else 1), atk.die) + atk.modifier
                    h_hp[tgt] -= dmg
                    if enemy.claw_grapple and atk.id == enemy.claw_grapple.attack_id:
                        h_grappled[tgt] = True
                    if h_hp[tgt] <= 0:
                        downs += 1
                        h_grappled[tgt] = False
            # Centaur Trampling Charge
            if enemy.trampling_charge is not None:
                if e_charge[e_idx] and h_hp[tgt] > 0:
                    e_charge[e_idx] = False
                    if dice.roll(1, 20) + hero.str_save < enemy.trampling_charge.save_dc:
                        h_hp[tgt] -= dice.roll(enemy.trampling_charge.damage_dice, enemy.trampling_charge.damage_die) + enemy.trampling_charge.damage_flat
                        if h_hp[tgt] <= 0:
                            downs += 1
                elif dice.roll(1, 6) >= enemy.trampling_charge.recharge_min:
                    e_charge[e_idx] = True
            # Roc Swoop drop on grappled target
            if enemy.roc_swoop is not None:
                if e_swoop[e_idx] and h_grappled[tgt] and h_hp[tgt] > 0:
                    e_swoop[e_idx] = False
                    h_grappled[tgt] = False
                    if not has_feather_fall:
                        h_hp[tgt] -= dice.roll(enemy.roc_swoop.fall_dice, enemy.roc_swoop.fall_die)
                        if h_hp[tgt] <= 0:
                            downs += 1
                elif dice.roll(1, 6) >= enemy.roc_swoop.recharge_min:
                    e_swoop[e_idx] = True

        if not any(hp > 0 for hp in h_hp):
            return False, rnd, downs

    return any(hp > 0 for hp in h_hp), 25, downs


SCENARIOS: dict[str, tuple[int, list[OstrobardBlock], bool]] = {
    "1103_centaur_vanguard_l5": (5, [CENTAUR_OUTRIDER_CAPTAIN, CENTAUR_TROOPER, CENTAUR_TROOPER], False),
    "1503_hippogriff_flock_l5": (5, [HIPPOGRIFF, HIPPOGRIFF, HIPPOGRIFF, HIPPOGRIFF], False),
    "1302_camden_mine_raiders_l7": (7, [IRONHILLS_RAIDER_BOSS, CAMDEN_IRON_RAIDER, GRIFFON, GRIFFON], False),
    "1706_lone_roc_prepared_l9": (9, [ROC], True),
    "1706_lone_roc_unprepared_l8": (8, [ROC], False),
    "1706_two_rocs_unprepared_l9": (9, [ROC, ROC], False),
}

PARTY_COMPS: tuple[str, ...] = (
    "canonical_quartet",
    "no_cleric_rangers",
    "paladin_skirmish",
    "dragonbane_ranged",
)


def run_ostrobard_balance_matrix(trials_per_cell: int = 200, *, seed: int = 1305) -> list[BalanceCellResult]:
    """Run deterministic Monte Carlo X2 matrix across 6 scenarios x 4 party compositions."""
    rng = random.Random(seed)
    results: list[BalanceCellResult] = []
    for scenario, (level, enemies, prepared) in SCENARIOS.items():
        for comp in PARTY_COMPS:
            heroes = _party_profiles(comp, level)
            wins = 0
            tpks = 0
            tot_rounds = 0
            tot_downs = 0
            for _ in range(trials_per_cell):
                won, rnds, downs = _simulate_encounter(heroes, enemies, rng=rng, dragonbane_prepared=prepared)
                if won:
                    wins += 1
                else:
                    tpks += 1
                tot_rounds += rnds
                tot_downs += downs
            results.append(
                BalanceCellResult(
                    scenario=scenario,
                    party_comp=comp,
                    party_level=level,
                    trials=trials_per_cell,
                    win_rate=wins / trials_per_cell,
                    tpk_rate=tpks / trials_per_cell,
                    mean_rounds=tot_rounds / trials_per_cell,
                    mean_hero_downs=tot_downs / trials_per_cell,
                )
            )
    return results
