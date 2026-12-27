"""Deterministic seeded Monte Carlo X2 balance harness for Greywoods, Stardell Falls & the Halfling Shire (L5–9).

Evaluates all Slice 1 & Slice 2 tactical encounters across four distinct SRD 5.2
L5–L9 party compositions (including no-Cleric and martial/caster blends) without
downscaling any unmodified SRD 5.2 stat block (`rules/SRD_CC_v5.2.pdf`; attribution
in `NOTICE`):
- 0610 Sack Market Extortion Ring (L5): Bandit Captain (CR 2, pp. 258–259) + 2× Pirate (CR 1, p. 311)
- 0409 Strangeholms Keep Ooze Spillover (L6): 2× Ochre Jelly (CR 2, p. 309) + 1× Black Pudding (CR 4, pp. 262–263) — standard vs. Alkali Lime prep
- 0608 Ashdown Creek Serpent Ambush (L6): 1× Huge Giant Constrictor Snake (CR 2, p. 347) + 2× Giant Venomous Snake (CR 1/4, p. 351)
- 0302 Rednut River Snake Dens (L7): 2× Huge Giant Constrictor Snake (CR 2, p. 347) + 2× Swarm of Venomous Snakes (CR 2, p. 359) + 1× Griffon (CR 2, p. 292) — standard vs. Ashdown Antivenom prep
- 0605 Planar Fire Breach (L8): 2× Fire Elemental (CR 5, pp. 281–282) + 1× Salamander (CR 5, p. 318) — standard vs. Stardell Mist-Flask & Grey Ash Ward prep
"""
from __future__ import annotations

from dataclasses import dataclass
import random

from srd.creatures_borders import BLACK_PUDDING, OCHRE_JELLY
from srd.creatures_greywoods_shire import (
    FIRE_ELEMENTAL,
    GIANT_CONSTRICTOR_SNAKE,
    GIANT_VENOMOUS_SNAKE,
    SALAMANDER,
    SWARM_OF_VENOMOUS_SNAKES,
)
from srd.creatures_ostrobard import GRIFFON
from srd.creatures_southern_frontier import BANDIT_CAPTAIN, PIRATE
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
    dex_save: int
    con_save: int
    heals_available: int = 0
    fire_resistant: bool = False
    deals_cold_splash: bool = False


@dataclass(frozen=True)
class BalanceCellResult:
    scenario: str
    party_comp: str
    party_level: int
    prepared: bool
    trials: int
    win_rate: float
    tpk_rate: float
    mean_rounds: float
    mean_hero_downs: float


def _party_profiles(
    comp: str,
    level: int,
    *,
    viz_flask_prep: bool = False,
    antivenom_prep: bool = False,
    alkali_prep: bool = False,
) -> list[HeroSimProfile]:
    pb = 3 if level <= 8 else 4  # SRD 5.2 Proficiency Bonus p. 23
    scale = max(0, level - 5)
    stat_mod = 4 if level < 8 else 5
    magic_bonus = (1 if level >= 8 else 0) + (1 if alkali_prep else 0)
    ac_bonus = 1 if antivenom_prep else 0
    atk_bonus = stat_mod + pb + magic_bonus
    tier_extra = 1 if level >= 8 else 0

    if comp == "canonical_quartet":
        return [
            HeroSimProfile("Ada", "fighter", 18 + ac_bonus, 49 + scale * 9, atk_bonus, 2 + tier_extra, 10, 10 + scale + magic_bonus, 4 + pb, 2, 4 + pb, 1, viz_flask_prep, viz_flask_prep),
            HeroSimProfile("Ember", "sorcerer", 15 + ac_bonus, 36 + scale * 6, atk_bonus, 3 + tier_extra, 8, 5, 0, 2, 3 + pb, 0, viz_flask_prep, viz_flask_prep),
            HeroSimProfile("Dawn", "cleric", 18 + ac_bonus, 42 + scale * 7, atk_bonus - 1, 2 + tier_extra, 8, 5, 2, 1, 3, 4 + (level // 3), viz_flask_prep, viz_flask_prep),
            HeroSimProfile("Shade", "rogue", 16 + ac_bonus, 40 + scale * 7, atk_bonus, 4 + tier_extra, 6, 5 + magic_bonus, 1, stat_mod + pb, 2, 0, viz_flask_prep, viz_flask_prep),
        ]
    if comp == "no_cleric_rangers":
        return [
            HeroSimProfile("Tor", "barbarian", 16 + ac_bonus, 57 + scale * 11, atk_bonus, 2 + tier_extra, 12, 11 + scale + magic_bonus, 4 + pb, 3, 4 + pb, 0, viz_flask_prep, viz_flask_prep),
            HeroSimProfile("Lina", "ranger", 16 + ac_bonus, 46 + scale * 8, atk_bonus, 2 + tier_extra, 8, 9 + scale + magic_bonus, 3 + pb, stat_mod + pb, 3, 2, viz_flask_prep, viz_flask_prep),
            HeroSimProfile("Vex", "wizard", 15 + ac_bonus, 34 + scale * 6, atk_bonus, 3 + tier_extra, 8, 5, 0, 2, 2, 0, viz_flask_prep, viz_flask_prep),
            HeroSimProfile("Kai", "monk", 17 + ac_bonus, 43 + scale * 7, atk_bonus, 3 + tier_extra, 8, 9 + scale + magic_bonus, 2 + pb, stat_mod + pb, 3, 1, viz_flask_prep, viz_flask_prep),
        ]
    if comp == "paladin_druid":
        return [
            HeroSimProfile("Bram", "paladin", 19 + ac_bonus, 49 + scale * 9, atk_bonus, 2 + tier_extra, 10, 10 + scale + magic_bonus, 5 + pb, 4, 5, 4, viz_flask_prep, viz_flask_prep),
            HeroSimProfile("Nyx", "warlock", 15 + ac_bonus, 41 + scale * 7, atk_bonus, 3 + tier_extra, 10, 9 + scale, 1, 3, 3, 0, viz_flask_prep, viz_flask_prep),
            HeroSimProfile("Milo", "bard", 15 + ac_bonus, 39 + scale * 7, atk_bonus, 2 + tier_extra, 8, 6, 1, 4 + pb, 3, 4, viz_flask_prep, viz_flask_prep),
            HeroSimProfile("Orin", "druid", 16 + ac_bonus, 41 + scale * 7, atk_bonus, 3 + tier_extra, 8, 5, 2, 3, 4, 4, viz_flask_prep, viz_flask_prep),
        ]
    # Greywoods & Ashdown Mixed Patrol
    return [
        HeroSimProfile("Ronan", "fighter", 18 + ac_bonus, 51 + scale * 9, atk_bonus + 1, 2 + tier_extra, 10, 11 + scale + magic_bonus, 4 + pb, 3, 4 + pb, 1, viz_flask_prep, viz_flask_prep),
        HeroSimProfile("Sylva", "ranger", 16 + ac_bonus, 47 + scale * 8, atk_bonus + 1, 2 + tier_extra, 8, 10 + scale + magic_bonus, 3 + pb, stat_mod + pb, 3, 2, viz_flask_prep, viz_flask_prep),
        HeroSimProfile("Elin", "cleric", 18 + ac_bonus, 43 + scale * 7, atk_bonus, 2 + tier_extra, 8, 5, 2, 1, 3, 5, viz_flask_prep, viz_flask_prep),
        HeroSimProfile("Pip", "rogue", 16 + ac_bonus, 41 + scale * 7, atk_bonus + 1, 4 + tier_extra, 6, 5 + magic_bonus, 1, stat_mod + pb, 2, 0, viz_flask_prep, viz_flask_prep),
    ]


def _simulate_encounter(
    heroes: list[HeroSimProfile],
    enemies: list,
    *,
    rng: random.Random,
    viz_flask_prep: bool = False,
    antivenom_prep: bool = False,
) -> tuple[bool, int, int]:
    """Run one deterministic bounded tactical trial, returning (party_won, rounds, hero_downs)."""
    dice = Dice(rng)
    h_hp = [h.hp_max for h in heroes]
    h_heals = [h.heals_available for h in heroes]
    h_burning = [False for _ in heroes]
    e_hp = [e.hp for e in enemies]
    downs = 0

    for rnd in range(1, 26):
        # Heroes act
        for idx, hero in enumerate(heroes):
            if h_hp[idx] <= 0:
                continue
            if h_burning[idx]:
                bdmg = dice.roll(1, 4)
                if hero.fire_resistant or viz_flask_prep:
                    bdmg //= 2
                h_hp[idx] -= bdmg
                h_burning[idx] = False
                if h_hp[idx] <= 0:
                    downs += 1
                    continue
            downed_idx = next((j for j, hp in enumerate(h_hp) if hp <= 0), None)
            if downed_idx is not None and h_heals[idx] > 0:
                h_heals[idx] -= 1
                h_hp[downed_idx] = min(heroes[downed_idx].hp_max, dice.roll(3, 8) + 5)
            living_e = [j for j, hp in enumerate(e_hp) if hp > 0]
            if not living_e:
                return True, rnd, downs
            tgt = min(living_e, key=lambda j: e_hp[j])
            enemy = enemies[tgt]
            roll = dice.roll(1, 20)
            hit = roll == 20 or (roll != 1 and (roll + hero.attack_bonus) >= enemy.armor_class)
            if hit:
                mult = 2 if roll == 20 else 1
                dmg = dice.roll(hero.dpr_dice * mult, hero.dpr_die) + hero.dpr_flat
                # Non-magic B/P/S resistance on Fire Elemental / Swarm for martial non-casters
                res = getattr(enemy, "damage_resistances", ())
                if hero.class_id in {"fighter", "barbarian", "rogue", "ranger", "monk", "paladin"} and "bludgeoning" in res and not viz_flask_prep:
                    dmg = max(1, (dmg * 3) // 4)
                # Stardell Mist-Flask Water Susceptibility / Salamander Cold Vulnerability bonus
                if hero.deals_cold_splash and (
                    getattr(enemy, "water_susceptibility_cold_dice", 0) > 0
                    or "cold" in getattr(enemy, "damage_vulnerabilities", ())
                ):
                    dmg += dice.roll(2, 6)
                e_hp[tgt] -= dmg

        if all(hp <= 0 for hp in e_hp):
            return True, rnd, downs

        # Enemies act
        for eidx, enemy in enumerate(enemies):
            if e_hp[eidx] <= 0:
                continue
            living_h = [j for j, hp in enumerate(h_hp) if hp > 0]
            if not living_h:
                return False, rnd, downs

            seq = enemy.multiattack or (enemy.attacks[0].id,)
            for atk_id in seq:
                alive_now = [j for j, hp in enumerate(h_hp) if hp > 0]
                if not alive_now:
                    break
                t_idx = min(alive_now, key=lambda j: h_hp[j])
                hero = heroes[t_idx]
                constrict = getattr(enemy, "constrict", None)
                if atk_id == "constrict" and constrict is not None:
                    r1 = dice.roll(1, 20)
                    r2 = dice.roll(1, 20) if antivenom_prep else r1
                    saved = (max(r1, r2) + hero.str_save) >= constrict.save_dc
                    if not saved:
                        d = dice.roll(constrict.bludgeoning_dice, constrict.bludgeoning_die) + constrict.bludgeoning_modifier
                        if constrict.fire_dice:
                            fd = dice.roll(constrict.fire_dice, constrict.fire_die)
                            if hero.fire_resistant or viz_flask_prep:
                                fd //= 2
                            d += fd
                        was_up = h_hp[t_idx] > 0
                        h_hp[t_idx] -= d
                        if was_up and h_hp[t_idx] <= 0:
                            downs += 1
                    continue

                atk = next((a for a in enemy.attacks if a.id == atk_id), enemy.attacks[0])
                r20 = dice.roll(1, 20)
                if r20 == 20 or (r20 != 1 and r20 + atk.bonus >= hero.ac):
                    m = 2 if r20 == 20 else 1
                    die_sz = (
                        getattr(enemy, "swarm_bloodied_die", atk.die)
                        if (getattr(enemy, "is_swarm", False) and e_hp[eidx] <= enemy.hp // 2)
                        else atk.die
                    )
                    d = dice.roll(atk.dice * m, die_sz) + atk.modifier
                    if atk.damage_type == "fire" and (hero.fire_resistant or viz_flask_prep):
                        d //= 2
                    if atk.rider is not None:
                        rd = dice.roll(atk.rider.dice * m, atk.rider.die)
                        if atk.rider.damage_type == "fire" and (hero.fire_resistant or viz_flask_prep):
                            rd //= 2
                        if atk.rider.damage_type == "poison" and antivenom_prep:
                            rd //= 2
                        d += rd
                    if getattr(enemy, "burn_applies_burning", False) and atk.id == "burn":
                        h_burning[t_idx] = True
                    was_up = h_hp[t_idx] > 0
                    h_hp[t_idx] -= d
                    if was_up and h_hp[t_idx] <= 0:
                        downs += 1

            # End-of-turn Fire Aura (Fire Elemental 10-ft 1d10 + burning; Salamander 5-ft 2d6)
            aura = getattr(enemy, "fire_aura", None)
            if aura is not None and e_hp[eidx] > 0:
                for h_idx in [j for j, hp in enumerate(h_hp) if hp > 0][:2]:
                    ad = dice.roll(aura.damage_dice, aura.damage_die)
                    if heroes[h_idx].fire_resistant or viz_flask_prep:
                        ad //= 2
                    was_up = h_hp[h_idx] > 0
                    h_hp[h_idx] -= ad
                    if aura.applies_burning:
                        h_burning[h_idx] = True
                    if was_up and h_hp[h_idx] <= 0:
                        downs += 1

        if all(hp <= 0 for hp in h_hp):
            return False, rnd, downs

    return False, 25, downs


SCENARIOS: dict[str, tuple[int, list, bool, bool, bool]] = {
    # name -> (level, enemies, viz_flask_prep, antivenom_prep, alkali_prep)
    "0610_sack_extortion_l5": (5, [BANDIT_CAPTAIN, PIRATE, PIRATE], False, False, False),
    "0409_strangeholms_oozes_unprep_l6": (6, [OCHRE_JELLY, OCHRE_JELLY, BLACK_PUDDING], False, False, False),
    "0409_strangeholms_oozes_alkali_l6": (6, [OCHRE_JELLY, OCHRE_JELLY, BLACK_PUDDING], False, False, True),
    "0608_ashdown_creek_snakes_l6": (6, [GIANT_CONSTRICTOR_SNAKE, GIANT_VENOMOUS_SNAKE, GIANT_VENOMOUS_SNAKE], False, False, False),
    "0302_rednut_snakes_unprep_l7": (7, [GIANT_CONSTRICTOR_SNAKE, GIANT_CONSTRICTOR_SNAKE, SWARM_OF_VENOMOUS_SNAKES, SWARM_OF_VENOMOUS_SNAKES, GRIFFON], False, False, False),
    "0302_rednut_snakes_antivenom_l7": (7, [GIANT_CONSTRICTOR_SNAKE, GIANT_CONSTRICTOR_SNAKE, SWARM_OF_VENOMOUS_SNAKES, SWARM_OF_VENOMOUS_SNAKES, GRIFFON], False, True, False),
    "0605_planar_breach_unprep_l8": (8, [FIRE_ELEMENTAL, FIRE_ELEMENTAL, SALAMANDER], False, False, False),
    "0605_planar_breach_vizflask_l8": (8, [FIRE_ELEMENTAL, FIRE_ELEMENTAL, SALAMANDER], True, False, False),
}

COMPOSITIONS: tuple[str, ...] = (
    "canonical_quartet",
    "no_cleric_rangers",
    "paladin_druid",
    "ashdown_patrol",
)


def run_greywoods_shire_balance_suite(
    *,
    trials_per_cell: int = 100,
    seed: int = 804,
) -> list[BalanceCellResult]:
    results: list[BalanceCellResult] = []
    rng = random.Random(seed)
    for sc_name, (lvl, enemies, viz_flask, antivenom, alkali) in SCENARIOS.items():
        for comp in COMPOSITIONS:
            heroes = _party_profiles(
                comp,
                lvl,
                viz_flask_prep=viz_flask,
                antivenom_prep=antivenom,
                alkali_prep=alkali,
            )
            wins = 0
            total_rounds = 0
            total_downs = 0
            for _ in range(trials_per_cell):
                won, rnds, downs = _simulate_encounter(
                    heroes,
                    enemies,
                    rng=rng,
                    viz_flask_prep=viz_flask,
                    antivenom_prep=antivenom,
                )
                wins += int(won)
                total_rounds += rnds
                total_downs += downs
            win_rate = wins / trials_per_cell
            results.append(
                BalanceCellResult(
                    scenario=sc_name,
                    party_comp=comp,
                    party_level=lvl,
                    prepared=bool(viz_flask or antivenom or alkali),
                    trials=trials_per_cell,
                    win_rate=round(win_rate, 3),
                    tpk_rate=round(1.0 - win_rate, 3),
                    mean_rounds=round(total_rounds / trials_per_cell, 2),
                    mean_hero_downs=round(total_downs / trials_per_cell, 2),
                )
            )
    return results
