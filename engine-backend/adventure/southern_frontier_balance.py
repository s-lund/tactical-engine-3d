"""Deterministic seeded Monte Carlo X2 balance harness for Southern Frontier & Swamp Monolith (L6–10).

Evaluates all Slice 1 & Slice 2 tactical encounters across four distinct SRD 5.2
L6–L10 party compositions (including no-Cleric and martial/caster blends) without
downscaling any unmodified SRD 5.2 stat block (`rules/SRD_CC_v5.2.pdf`; attribution
in `NOTICE`):
- 1217 Hill Giant Steading (L6): 2× Huge Hill Giant (CR 5, p. 295) — standard vs. Giant-Bane prep
- 1306 Smuggler Fishing Isles (L7): Pirate Captain (CR 6, p. 311) + Bandit Captain (CR 2, p. 258) + 2× Pirate (CR 1, p. 311)
- 1014 Chimera Nesting Island (L8): 2× Large Chimera (CR 6, p. 270) — standard vs. Fire-Ward Oil prep
- 1609 Shelleater Kobold Clans (L8): Shelleater Clan Chief (X1 CR 3) + 2× Trap-Master (X1 CR 1) + 3× Kobold Warrior (CR 1/8, p. 299)
- 1709 Full-Moon Weretiger Monolith (L9): Weretiger Rite-Elder (X1 CR 6) + 2× Weretiger (CR 4, p. 336) — standard vs. Silvered Moon-Oil prep
"""
from __future__ import annotations

from dataclasses import dataclass
import random

from srd.creatures_dragon_mountain import CHIMERA
from srd.creatures_southern_frontier import (
    BANDIT_CAPTAIN,
    HILL_GIANT,
    PIRATE,
    PIRATE_CAPTAIN,
    SHELLEATER_CHIEF,
    SHELLEATER_TRAPMASTER,
    WERETIGER,
    WERETIGER_RITE_ELDER,
)
from srd.creatures_western_wilds import KOBOLD_WARRIOR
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
    dex_save: int
    con_save: int
    wis_save: int
    heals_available: int = 0
    fire_resistant: bool = False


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
    fire_ward_prep: bool = False,
    silver_oil_prep: bool = False,
    giant_bane_prep: bool = False,
) -> list[HeroSimProfile]:
    pb = 3 if level <= 8 else 4  # SRD 5.2 Proficiency Bonus p. 23
    scale = max(0, level - 6)
    stat_mod = 4 if level < 8 else 5
    magic_bonus = (1 if level >= 8 else 0) + (1 if silver_oil_prep else 0)
    ac_bonus = 1 if giant_bane_prep else 0
    atk_bonus = stat_mod + pb + magic_bonus
    tier_extra = 1 if level >= 9 else 0

    if comp == "canonical_quartet":
        return [
            HeroSimProfile("Ada", "fighter", 18 + ac_bonus, 58 + scale * 9, atk_bonus, 3 + tier_extra, 10, 10 + scale + magic_bonus, 2, 5 + pb, 2, 1, fire_ward_prep),
            HeroSimProfile("Ember", "sorcerer", 15 + ac_bonus, 42 + scale * 6, atk_bonus, 4 + tier_extra, 8, 5, 2, 3 + pb, 3, 0, fire_ward_prep),
            HeroSimProfile("Dawn", "cleric", 18 + ac_bonus, 49 + scale * 7, atk_bonus - 1, 3 + tier_extra, 8, 5, 1, 3, stat_mod + pb, 4 + (level // 3), fire_ward_prep),
            HeroSimProfile("Shade", "rogue", 16 + ac_bonus, 47 + scale * 7, atk_bonus, 5 + tier_extra, 6, 5 + magic_bonus, stat_mod + pb, 2, 2, 0, fire_ward_prep),
        ]
    if comp == "no_cleric_rangers":
        return [
            HeroSimProfile("Tor", "barbarian", 16 + ac_bonus, 68 + scale * 11, atk_bonus, 3 + tier_extra, 12, 12 + scale + magic_bonus, 3, 5 + pb, 2, 0, fire_ward_prep),
            HeroSimProfile("Lina", "ranger", 16 + ac_bonus, 54 + scale * 8, atk_bonus, 3 + tier_extra, 8, 10 + scale + magic_bonus, stat_mod + pb, 3, 3, 2, fire_ward_prep),
            HeroSimProfile("Vex", "wizard", 15 + ac_bonus, 40 + scale * 6, atk_bonus, 4 + tier_extra, 8, 5, 2, 2, stat_mod + pb, 0, fire_ward_prep),
            HeroSimProfile("Kai", "monk", 17 + ac_bonus, 50 + scale * 7, atk_bonus, 4 + tier_extra, 8, 10 + scale + magic_bonus, stat_mod + pb, 3, 4 + pb, 1, fire_ward_prep),
        ]
    if comp == "paladin_aura":
        return [
            HeroSimProfile("Bram", "paladin", 19 + ac_bonus, 58 + scale * 9, atk_bonus, 3 + tier_extra, 10, 11 + scale + magic_bonus, 5, 6, stat_mod + pb + 3, 4, fire_ward_prep),
            HeroSimProfile("Nyx", "warlock", 15 + ac_bonus, 48 + scale * 7, atk_bonus, 4 + tier_extra, 10, 10 + scale, 4, 4, stat_mod + pb, 0, fire_ward_prep),
            HeroSimProfile("Milo", "bard", 15 + ac_bonus, 46 + scale * 7, atk_bonus, 3 + tier_extra, 8, 6, 5 + pb, 3, 4, 4, fire_ward_prep),
            HeroSimProfile("Orin", "druid", 16 + ac_bonus, 48 + scale * 7, atk_bonus, 4 + tier_extra, 8, 5, 3, 4, stat_mod + pb, 4, fire_ward_prep),
        ]
    # Norbury Frontier garrison company
    return [
        HeroSimProfile("Garrick", "fighter", 18 + ac_bonus, 60 + scale * 9, atk_bonus + 1, 3 + tier_extra, 10, 12 + scale + magic_bonus, 3, 5 + pb, 2, 1, fire_ward_prep),
        HeroSimProfile("Talia", "ranger", 16 + ac_bonus, 55 + scale * 8, atk_bonus + 1, 3 + tier_extra, 8, 11 + scale + magic_bonus, stat_mod + pb, 3, 3, 2, fire_ward_prep),
        HeroSimProfile("Sera", "cleric", 18 + ac_bonus, 50 + scale * 7, atk_bonus, 3 + tier_extra, 8, 5, 1, 3, stat_mod + pb, 5, fire_ward_prep),
        HeroSimProfile("Corin", "rogue", 16 + ac_bonus, 48 + scale * 7, atk_bonus + 1, 5 + tier_extra, 6, 6 + magic_bonus, stat_mod + pb, 2, 2, 0, fire_ward_prep),
    ]


def _simulate_encounter(
    heroes: list[HeroSimProfile],
    enemies: list,
    *,
    rng: random.Random,
    fire_ward_prepared: bool = False,
) -> tuple[bool, int, int]:
    """Run one deterministic bounded tactical trial, returning (party_won, rounds, hero_downs)."""
    dice = Dice(rng)
    h_hp = [h.hp_max for h in heroes]
    h_heals = [h.heals_available for h in heroes]
    e_hp = [e.hp for e in enemies]
    e_breath = [getattr(e, "fire_breath", None) is not None for e in enemies]
    downs = 0

    for rnd in range(1, 26):
        # Heroes act
        for idx, hero in enumerate(heroes):
            if h_hp[idx] <= 0:
                continue
            downed_idx = next((j for j, hp in enumerate(h_hp) if hp <= 0), None)
            if downed_idx is not None and h_heals[idx] > 0:
                h_heals[idx] -= 1
                h_hp[downed_idx] = min(heroes[downed_idx].hp_max, dice.roll(3, 8) + 6)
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

            # Chimera Cone Fire Breath (Recharge 5-6, SRD 5.2 p. 270)
            fb = getattr(enemy, "fire_breath", None)
            if fb is not None and not e_breath[eidx]:
                if dice.roll(1, 6) >= fb.recharge_min:
                    e_breath[eidx] = True
            if fb is not None and e_breath[eidx]:
                e_breath[eidx] = False
                raw = dice.roll(fb.damage_dice, fb.damage_die)
                for h_idx in living_h[:2]:
                    h = heroes[h_idx]
                    saved = (dice.roll(1, 20) + h.dex_save) >= fb.save_dc
                    dmg = raw // 2 if saved else raw
                    if h.fire_resistant or fire_ward_prepared:
                        dmg //= 2
                    was_up = h_hp[h_idx] > 0
                    h_hp[h_idx] -= dmg
                    if was_up and h_hp[h_idx] <= 0:
                        downs += 1
                # Chimera replaces Claw with Fire Breath, still makes Ram + Bite.
                seq = ("ram", "bite")
            else:
                seq = enemy.multiattack or (enemy.attacks[0].id,)

            has_pack = getattr(enemy, "pack_tactics", False) and sum(1 for hp in e_hp if hp > 0) >= 2
            rapier_adv = False
            prone_tgt: int | None = None

            for atk_id in seq:
                alive_now = [j for j, hp in enumerate(h_hp) if hp > 0]
                if not alive_now:
                    break
                atk = next((a for a in enemy.attacks if a.id == atk_id), enemy.attacks[0])
                t_idx = min(alive_now, key=lambda j: h_hp[j])
                adv = has_pack or rapier_adv or (prone_tgt == t_idx and atk.kind == "melee")
                rapier_adv = False
                r20 = max(dice.roll(1, 20), dice.roll(1, 20)) if adv else dice.roll(1, 20)
                if r20 == 20 or (r20 != 1 and r20 + atk.bonus >= heroes[t_idx].ac):
                    m = 2 if r20 == 20 else 1
                    extra_bite_dice = (
                        getattr(enemy, "chimera_adv_bite_extra_dice", 0)
                        if (adv and atk.id == "bite")
                        else 0
                    )
                    d = dice.roll((atk.dice + extra_bite_dice) * m, atk.die) + atk.modifier
                    if atk.rider is not None:
                        d += dice.roll(atk.rider.dice * m, atk.rider.die)
                    if atk.id in {"tree_club", "ram"}:
                        prone_tgt = t_idx
                    if atk.id == "rapier" and getattr(enemy, "rapier_grants_next_adv", False):
                        rapier_adv = True
                    was_up = h_hp[t_idx] > 0
                    h_hp[t_idx] -= d
                    if was_up and h_hp[t_idx] <= 0:
                        downs += 1

        if all(hp <= 0 for hp in h_hp):
            return False, rnd, downs

    return False, 25, downs


SCENARIOS: dict[str, tuple[int, list, bool, bool, bool]] = {
    # name -> (level, enemies, fire_ward, silver_oil, giant_bane)
    "1217_hill_giants_unprep_l6": (6, [HILL_GIANT, HILL_GIANT], False, False, False),
    "1217_hill_giants_prep_l6": (6, [HILL_GIANT, HILL_GIANT], False, False, True),
    "1306_smuggler_cove_l7": (7, [PIRATE_CAPTAIN, BANDIT_CAPTAIN, PIRATE, PIRATE], False, False, False),
    "1014_chimera_pair_unprep_l8": (8, [CHIMERA, CHIMERA], False, False, False),
    "1014_chimera_pair_fireward_l8": (8, [CHIMERA, CHIMERA], True, False, False),
    "1609_shelleater_ambush_l8": (8, [SHELLEATER_CHIEF, SHELLEATER_TRAPMASTER, SHELLEATER_TRAPMASTER, KOBOLD_WARRIOR, KOBOLD_WARRIOR, KOBOLD_WARRIOR], False, False, False),
    "1709_weretiger_monolith_unprep_l9": (9, [WERETIGER_RITE_ELDER, WERETIGER, WERETIGER], False, False, False),
    "1709_weretiger_monolith_silver_l9": (9, [WERETIGER_RITE_ELDER, WERETIGER, WERETIGER], False, True, False),
}

COMPOSITIONS: tuple[str, ...] = (
    "canonical_quartet",
    "no_cleric_rangers",
    "paladin_aura",
    "norbury_company",
)


def run_southern_frontier_balance_suite(
    *,
    trials_per_cell: int = 100,
    seed: int = 1518,
) -> list[BalanceCellResult]:
    results: list[BalanceCellResult] = []
    rng = random.Random(seed)
    for sc_name, (lvl, enemies, fire_ward, silver_oil, giant_bane) in SCENARIOS.items():
        for comp in COMPOSITIONS:
            heroes = _party_profiles(
                comp,
                lvl,
                fire_ward_prep=fire_ward,
                silver_oil_prep=silver_oil,
                giant_bane_prep=giant_bane,
            )
            wins = 0
            total_rounds = 0
            total_downs = 0
            for _ in range(trials_per_cell):
                won, rnds, downs = _simulate_encounter(
                    heroes,
                    enemies,
                    rng=rng,
                    fire_ward_prepared=fire_ward,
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
                    prepared=bool(fire_ward or silver_oil or giant_bane),
                    trials=trials_per_cell,
                    win_rate=round(win_rate, 3),
                    tpk_rate=round(1.0 - win_rate, 3),
                    mean_rounds=round(total_rounds / trials_per_cell, 2),
                    mean_hero_downs=round(total_downs / trials_per_cell, 2),
                )
            )
    return results
