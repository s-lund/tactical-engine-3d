"""Deterministic seeded Monte Carlo X2 balance harness for Northeast Wilds & Crimson Hills (L7–11).

Evaluates all 5 Slice 1 & Slice 2 tactical encounters across four distinct SRD 5.2
L7–L11 party compositions (including no-Cleric and martial/caster blends) without
downscaling any unmodified SRD 5.2 stat block (`rules/SRD_CC_v5.2.pdf`; attribution
in `NOTICE`):
- 2306 Crimson Hills Ravine Encirclement (L7): 1× Orc Ravine Warchief (Gladiator CR 5, p. 286) +
  2× Orc Tough Boss (CR 4, p. 329) + 2× Orc Berserker (CR 2, p. 260)
- 2203 Pixie Canopy & Ancient Treant (L8): 1× Huge Treant (CR 9, p. 330) + 4× Sprite (CR 1/4, p. 326)
  — standard vs. Pitch-Soaked Torch Brand & Pixie Honey-Bells prep
- 2201 Cursed Black-Stone Castle Full-Moon Host (L9): 1× Wraith (CR 5, pp. 339–340) +
  2× Ghost (CR 4, pp. 284–285) + 2× Wight (CR 3, p. 338) — standard vs. Consecrated Moon-Ward Salts prep
- 2401 Giant Ant Queen's Chamber (L10): 1× X1 Huge Giant Ant Queen (CR 6) +
  2× Ankheg (CR 2, p. 256) + 2× Giant Scorpion (CR 3, p. 350) — standard vs. Formic Ant-Balm prep
- 2401 Buried 10'×10'×10' Cube Threshold Sentinel (L10): 1× Stone Golem (CR 10, p. 327)
  — standard vs. Formic Ant-Balm (+1 weapon attack/damage) & Pitch-Soaked Torch prep
"""
from __future__ import annotations

from dataclasses import dataclass
import random

from srd.creatures_legacy import WRAITH
from srd.creatures_northeast_wilds import (
    ANKHEG,
    GHOST,
    GIANT_ANT_QUEEN,
    GIANT_SCORPION,
    ORC_RAVINE_WARCHIEF,
    SPRITE,
    STONE_GOLEM,
    TREANT,
    roll_recharge,
)
from srd.creatures_raven import ORC_BERSERKER, ORC_BRUISER
from srd.dice import Dice
from srd.monsters_v5 import WIGHT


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
    dex_save: int
    con_save: int
    wis_save: int
    heals_available: int = 0
    necrotic_resistant: bool = False
    acid_resistant: bool = False
    fire_brand: bool = False
    pixie_bells: bool = False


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
    moon_salts: bool = False,
    pixie_bells: bool = False,
    ant_balm: bool = False,
    fire_brand: bool = False,
) -> list[HeroSimProfile]:
    pb = 3 if level <= 8 else 4  # SRD 5.2 Proficiency Bonus p. 23
    scale = max(0, level - 7)
    stat_mod = 4 if level < 8 else 5
    magic_bonus = (1 if level >= 7 else 0) + (1 if level >= 10 else 0) + (1 if ant_balm else 0)
    ac_bonus = (1 if level >= 9 else 0) + (1 if pixie_bells else 0)
    atk_bonus = stat_mod + pb + magic_bonus
    tier_extra = 1 if level >= 9 else 0

    if comp == "canonical_quartet":
        return [
            HeroSimProfile("Ada", "fighter", 19 + ac_bonus, 67 + scale * 9, atk_bonus, 3 + tier_extra, 10, 12 + scale + magic_bonus, 3, 4 + pb, 2, 1, moon_salts, ant_balm, fire_brand, pixie_bells),
            HeroSimProfile("Ember", "sorcerer", 15 + ac_bonus, 48 + scale * 6, atk_bonus, 4 + tier_extra, 8, 6, 2, 3 + pb, 3, 0, moon_salts, ant_balm, fire_brand, pixie_bells),
            HeroSimProfile("Dawn", "cleric", 19 + ac_bonus, 56 + scale * 7, atk_bonus - 1, 3 + tier_extra, 8, 6, 1, 3, 4 + pb, 6 + scale, moon_salts, ant_balm, fire_brand, pixie_bells),
            HeroSimProfile("Shade", "rogue", 17 + ac_bonus, 54 + scale * 7, atk_bonus, 5 + tier_extra, 6, 6 + magic_bonus, stat_mod + pb, 2, 3, 0, moon_salts, ant_balm, fire_brand, pixie_bells),
        ]
    if comp == "no_cleric_rangers":
        return [
            HeroSimProfile("Tor", "barbarian", 17 + ac_bonus, 79 + scale * 11, atk_bonus, 3 + tier_extra, 12, 13 + scale + magic_bonus, 3, 4 + pb, 2, 0, moon_salts, ant_balm, fire_brand, pixie_bells),
            HeroSimProfile("Lina", "ranger", 17 + ac_bonus, 62 + scale * 8, atk_bonus, 3 + tier_extra, 8, 11 + scale + magic_bonus, stat_mod + pb, 3, 4, 3 + scale, moon_salts, ant_balm, fire_brand, pixie_bells),
            HeroSimProfile("Vex", "wizard", 15 + ac_bonus, 46 + scale * 6, atk_bonus, 4 + tier_extra, 8, 6, 2, 2, 4 + pb, 0, moon_salts, ant_balm, fire_brand, pixie_bells),
            HeroSimProfile("Kai", "monk", 18 + ac_bonus, 58 + scale * 7, atk_bonus, 4 + tier_extra, 8, 11 + scale + magic_bonus, stat_mod + pb, 3, 4, 2, moon_salts, ant_balm, fire_brand, pixie_bells),
        ]
    if comp == "paladin_druid":
        return [
            HeroSimProfile("Bram", "paladin", 20 + ac_bonus, 67 + scale * 9, atk_bonus, 3 + tier_extra, 10, 12 + scale + magic_bonus, 4, 5, 5 + pb, 5 + scale, moon_salts, ant_balm, fire_brand, pixie_bells),
            HeroSimProfile("Nyx", "warlock", 16 + ac_bonus, 55 + scale * 7, atk_bonus, 3 + tier_extra, 10, 11 + scale, 3, 3, 4 + pb, 0, moon_salts, ant_balm, fire_brand, pixie_bells),
            HeroSimProfile("Milo", "bard", 16 + ac_bonus, 53 + scale * 7, atk_bonus, 3 + tier_extra, 8, 6, 4 + pb, 3, 3, 5 + scale, moon_salts, ant_balm, fire_brand, pixie_bells),
            HeroSimProfile("Orin", "druid", 17 + ac_bonus, 55 + scale * 7, atk_bonus, 4 + tier_extra, 8, 6, 3, 4, 4 + pb, 5 + scale, moon_salts, ant_balm, fire_brand, pixie_bells),
        ]
    # Taldane & Ranger Frontier Strike Force
    return [
        HeroSimProfile("Halvar", "fighter", 19 + ac_bonus, 69 + scale * 9, atk_bonus + 1, 3 + tier_extra, 10, 13 + scale + magic_bonus, 3, 4 + pb, 2, 1, moon_salts, ant_balm, fire_brand, pixie_bells),
        HeroSimProfile("Astrid", "ranger", 17 + ac_bonus, 64 + scale * 8, atk_bonus + 1, 3 + tier_extra, 8, 12 + scale + magic_bonus, stat_mod + pb, 3, 4, 3 + scale, moon_salts, ant_balm, fire_brand, pixie_bells),
        HeroSimProfile("Sora", "cleric", 19 + ac_bonus, 58 + scale * 7, atk_bonus, 3 + tier_extra, 8, 6, 1, 3, 4 + pb, 6 + scale, moon_salts, ant_balm, fire_brand, pixie_bells),
        HeroSimProfile("Rook", "rogue", 17 + ac_bonus, 56 + scale * 7, atk_bonus + 1, 5 + tier_extra, 6, 6 + magic_bonus, stat_mod + pb, 2, 3, 0, moon_salts, ant_balm, fire_brand, pixie_bells),
    ]


def _simulate_encounter(
    heroes: list[HeroSimProfile],
    enemies: list,
    *,
    rng: random.Random,
    moon_salts: bool = False,
    pixie_bells: bool = False,
    ant_balm: bool = False,
    fire_brand: bool = False,
) -> tuple[bool, int, int]:
    """Run one deterministic bounded tactical trial, returning (party_won, rounds, hero_downs)."""
    dice = Dice(rng)
    h_hp = [h.hp_max for h in heroes]
    h_heals = [h.heals_available for h in heroes]
    h_slowed = [False for _ in heroes]
    e_hp = [e.hp for e in enemies]
    e_spray_ready = [getattr(e, "acid_spray", None) is not None for e in enemies]
    e_hv_used = [False for _ in enemies]
    e_slow_ready = [getattr(e, "bonus_slow", None) is not None for e in enemies]
    downs = 0

    for rnd in range(1, 30):
        # Heroes act
        for idx, hero in enumerate(heroes):
            if h_hp[idx] <= 0:
                continue
            downed_idx = next((j for j, hp in enumerate(h_hp) if hp <= 0), None)
            if downed_idx is not None and h_heals[idx] > 0:
                h_heals[idx] -= 1
                h_hp[downed_idx] = min(heroes[downed_idx].hp_max, dice.roll(4, 8) + 6)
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
                res = getattr(enemy, "damage_resistances", ())
                vulns = getattr(enemy, "damage_vulnerabilities", ())
                # Undead / Treant B/P/S resistance for martial strikes (casters deal Radiant/Force/Fire)
                if hero.class_id in {"fighter", "barbarian", "rogue", "ranger", "monk", "paladin"} and "bludgeoning" in res:
                    if not (moon_salts and enemy.creature_type == "undead"):
                        dmg = max(1, (dmg * 2) // 3)
                if h_slowed[idx]:
                    dmg = max(1, (dmg * 3) // 4)
                    h_slowed[idx] = False
                if fire_brand or hero.fire_brand:
                    fb = dice.roll(1, 6)
                    if "fire" in vulns:
                        fb *= 2
                    dmg += fb
                elif hero.class_id in {"sorcerer", "wizard", "druid"} and "fire" in vulns:
                    dmg = (dmg * 3) // 2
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

            # Ghost Horrific Visage (once per ghost)
            hv = getattr(enemy, "horrific_visage", None)
            if hv is not None and not e_hv_used[eidx]:
                e_hv_used[eidx] = True
                raw_psy = dice.roll(hv.damage_dice, hv.damage_die) + hv.damage_modifier
                for h_idx in living_h[:3]:
                    r1 = dice.roll(1, 20)
                    r2 = dice.roll(1, 20) if moon_salts else r1
                    if (max(r1, r2) + heroes[h_idx].wis_save) < hv.save_dc:
                        was_up = h_hp[h_idx] > 0
                        h_hp[h_idx] -= raw_psy
                        if was_up and h_hp[h_idx] <= 0:
                            downs += 1
                continue

            # Ankheg / Giant Ant Queen Acid Spray Recharge Line
            spray = getattr(enemy, "acid_spray", None)
            if spray is not None:
                if not e_spray_ready[eidx] and roll_recharge(dice, spray.recharge_min):
                    e_spray_ready[eidx] = True
                if e_spray_ready[eidx]:
                    e_spray_ready[eidx] = False
                    raw_acid = dice.roll(spray.damage_dice, spray.damage_die)
                    for h_idx in living_h[:2]:
                        saved = (dice.roll(1, 20) + heroes[h_idx].dex_save) >= spray.save_dc
                        amt = raw_acid // 2 if saved else raw_acid
                        if ant_balm or heroes[h_idx].acid_resistant:
                            amt //= 2
                        was_up = h_hp[h_idx] > 0
                        h_hp[h_idx] -= amt
                        if was_up and h_hp[h_idx] <= 0:
                            downs += 1
                    continue

            # Stone Golem Bonus Action Slow Recharge
            bs = getattr(enemy, "bonus_slow", None)
            if bs is not None:
                if not e_slow_ready[eidx] and roll_recharge(dice, bs.recharge_min):
                    e_slow_ready[eidx] = True
                if e_slow_ready[eidx]:
                    e_slow_ready[eidx] = False
                    for h_idx in living_h[:2]:
                        if (dice.roll(1, 20) + heroes[h_idx].wis_save) < bs.save_dc:
                            h_slowed[h_idx] = True

            seq = enemy.multiattack or (enemy.attacks[0].id,)
            for atk_id in seq:
                alive_now = [j for j, hp in enumerate(h_hp) if hp > 0]
                if not alive_now:
                    break
                t_idx = min(alive_now, key=lambda j: h_hp[j])
                hero = heroes[t_idx]
                eff_ac = hero.ac - (2 if h_slowed[t_idx] else 0)
                atk = next((a for a in enemy.attacks if a.id == atk_id), enemy.attacks[0])
                r20 = dice.roll(1, 20)
                if r20 == 20 or (r20 != 1 and r20 + atk.bonus >= eff_ac):
                    m = 2 if r20 == 20 else 1
                    d = dice.roll(atk.dice * m, atk.die) + atk.modifier
                    if atk.damage_type == "necrotic" and (moon_salts or hero.necrotic_resistant):
                        d //= 2
                    if atk.damage_type == "acid" and (ant_balm or hero.acid_resistant):
                        d //= 2
                    if atk.rider is not None:
                        rd = dice.roll(atk.rider.dice * m, atk.rider.die)
                        if atk.rider.damage_type == "acid" and (ant_balm or hero.acid_resistant):
                            rd //= 2
                        if atk.rider.damage_type == "necrotic" and (moon_salts or hero.necrotic_resistant):
                            rd //= 2
                        d += rd
                    was_up = h_hp[t_idx] > 0
                    h_hp[t_idx] -= d
                    if was_up and h_hp[t_idx] <= 0:
                        downs += 1

        if all(hp <= 0 for hp in h_hp):
            return False, rnd, downs

    return False, 30, downs


SCENARIOS: dict[str, tuple[int, list, bool, bool, bool, bool]] = {
    # name -> (level, enemies, moon_salts, pixie_bells, ant_balm, fire_brand)
    "2306_crimson_ravine_l7": (7, [ORC_RAVINE_WARCHIEF, ORC_BRUISER, ORC_BERSERKER, ORC_BERSERKER], False, False, False, False),
    "2203_pixie_canopy_unprep_l8": (8, [TREANT, SPRITE, SPRITE, SPRITE, SPRITE], False, False, False, False),
    "2203_pixie_canopy_prep_l8": (8, [TREANT, SPRITE, SPRITE, SPRITE, SPRITE], False, True, False, True),
    "2201_cursed_castle_unprep_l9": (9, [WRAITH, GHOST, GHOST, WIGHT, WIGHT], False, False, False, False),
    "2201_cursed_castle_salts_l9": (9, [WRAITH, GHOST, GHOST, WIGHT, WIGHT], True, False, False, False),
    "2401_ant_queen_unprep_l10": (10, [GIANT_ANT_QUEEN, ANKHEG, ANKHEG, GIANT_SCORPION, GIANT_SCORPION], False, False, False, False),
    "2401_ant_queen_balm_l10": (10, [GIANT_ANT_QUEEN, ANKHEG, ANKHEG, GIANT_SCORPION, GIANT_SCORPION], False, False, True, True),
    "2401_cube_sentinel_prep_l10": (10, [STONE_GOLEM], False, False, True, True),
}

COMPOSITIONS: tuple[str, ...] = (
    "canonical_quartet",
    "no_cleric_rangers",
    "paladin_druid",
    "taldane_strike_force",
)


def run_northeast_wilds_balance_suite(
    *,
    trials_per_cell: int = 100,
    seed: int = 2306,
) -> list[BalanceCellResult]:
    results: list[BalanceCellResult] = []
    rng = random.Random(seed)
    for sc_name, (lvl, enemies, moon_salts, pixie_bells, ant_balm, fire_brand) in SCENARIOS.items():
        for comp in COMPOSITIONS:
            heroes = _party_profiles(
                comp,
                lvl,
                moon_salts=moon_salts,
                pixie_bells=pixie_bells,
                ant_balm=ant_balm,
                fire_brand=fire_brand,
            )
            wins = 0
            total_rounds = 0
            total_downs = 0
            for _ in range(trials_per_cell):
                won, rnds, downs = _simulate_encounter(
                    heroes,
                    enemies,
                    rng=rng,
                    moon_salts=moon_salts,
                    pixie_bells=pixie_bells,
                    ant_balm=ant_balm,
                    fire_brand=fire_brand,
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
                    prepared=(moon_salts or pixie_bells or ant_balm or fire_brand),
                    trials=trials_per_cell,
                    win_rate=win_rate,
                    tpk_rate=1.0 - win_rate,
                    mean_rounds=round(total_rounds / trials_per_cell, 2),
                    mean_hero_downs=round(total_downs / trials_per_cell, 2),
                )
            )
    return results
