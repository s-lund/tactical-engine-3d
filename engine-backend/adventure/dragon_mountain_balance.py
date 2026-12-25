"""Deterministic seeded Monte Carlo X2 balance harness for Dragon Alliances & the Mountain (L10–12).

Evaluates all Slice 1 & Slice 2 tactical encounters across four distinct SRD 5.2
L10–L12 party compositions (including no-Cleric and ranged/anti-flyer builds)
without downscaling any unmodified SRD 5.2 stat block (`rules/SRD_CC_v5.2.pdf`;
attribution in `NOTICE`):
- 1902 Abandoned Silver Mines: Wyvern (CR 6) + Manticore (CR 3)
- 2105 Outer Gallery: Young Red Dragon (CR 10, 178 HP, DC 17 Fire Breath 16d6)
  — unprepared vs. Fire-Resistance Draught / Silvered Anchor-Bolts prep
- 1307 Naomi's Island Glade: Sorceress Naomi (X1 CR 8) + 3 Dryads (CR 1)
- 1309 Mountain Slopes Viz Ledge: Chimera (CR 6) + 2 Gargoyles (CR 2)
- 1309 Wizard's Isle (WARNED LETHAL): Archmage Wizard of the Isle (CR 12) + Cee-Three Shield Guardian (CR 7)
- 2105 Inner Lair (WARNED LETHAL): Adult Red Dragon Dakack (CR 17) & Ancient Red Dragon Scytheback (CR 24)
"""
from __future__ import annotations

from dataclasses import dataclass
import random

from srd.creatures_dragon_mountain import (
    ADULT_RED_DRAGON,
    ANCIENT_RED_DRAGON,
    CEE_THREE,
    CHIMERA,
    DRYAD,
    GARGOYLE,
    MANTICORE,
    NAOMI_SORCERESS,
    WIZARD_OF_THE_ISLE,
    WYVERN,
    YOUNG_RED_DRAGON,
    DragonMountainBlock,
    split_bound_guardian_damage,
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
    dex_save: int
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


def _party_profiles(comp: str, level: int, *, fire_res_prep: bool = False) -> list[HeroSimProfile]:
    pb = 4  # L9-L12 SRD 5.2 Proficiency Bonus = +4 (p. 23)
    scale = max(0, level - 10)
    atk_bonus = 5 + pb + (1 if level >= 11 else 0)
    extra = 1 if level >= 11 else 0
    if comp == "canonical_quartet":
        return [
            HeroSimProfile("Ada", "fighter", 19, 94 + scale * 9, atk_bonus, 4 + extra, 10, 15, 2, 2, 1, fire_res_prep),
            HeroSimProfile("Ember", "sorcerer", 16, 67 + scale * 6, atk_bonus, 6 + extra, 8, 5, 2, 3, 0, True),
            HeroSimProfile("Dawn", "cleric", 19, 78 + scale * 7, atk_bonus - 1, 4 + extra, 8, 5, 1, 5 + pb, 6, fire_res_prep),
            HeroSimProfile("Shade", "rogue", 17, 75 + scale * 7, atk_bonus, 7 + extra, 6, 6, 5 + pb, 2, 0, fire_res_prep),
        ]
    if comp == "no_cleric_rangers":
        return [
            HeroSimProfile("Tor", "barbarian", 17, 115 + scale * 11, atk_bonus, 4 + extra, 12, 18, 4, 2, 0, fire_res_prep),
            HeroSimProfile("Lina", "ranger", 17, 86 + scale * 8, atk_bonus, 4 + extra, 8, 14, 5 + pb, 3, 3, fire_res_prep),
            HeroSimProfile("Vex", "wizard", 16, 64 + scale * 6, atk_bonus, 6 + extra, 8, 5, 2, 4 + pb, 0, fire_res_prep),
            HeroSimProfile("Kai", "monk", 18, 80 + scale * 7, atk_bonus, 5 + extra, 8, 15, 5 + pb, 4 + pb, 1, fire_res_prep),
        ]
    if comp == "paladin_aura":
        return [
            HeroSimProfile("Bram", "paladin", 20, 94 + scale * 9, atk_bonus, 4 + extra, 10, 16, 5, 5 + pb, 5, fire_res_prep),
            HeroSimProfile("Nyx", "warlock", 16, 78 + scale * 7, atk_bonus, 5 + extra, 10, 15, 5, 5 + pb, 0, True),
            HeroSimProfile("Milo", "bard", 16, 75 + scale * 7, atk_bonus, 4 + extra, 8, 8, 6 + pb, 5, 5, fire_res_prep),
            HeroSimProfile("Orin", "druid", 17, 78 + scale * 7, atk_bonus, 5 + extra, 8, 6, 4, 5 + pb, 5, fire_res_prep),
        ]
    # Dragonbane heavy-ranged company
    return [
        HeroSimProfile("Garrick", "fighter", 19, 96 + scale * 9, atk_bonus + 1, 4 + extra, 10, 16, 4, 2, 1, fire_res_prep),
        HeroSimProfile("Talia", "ranger", 17, 88 + scale * 8, atk_bonus + 1, 4 + extra, 8, 15, 5 + pb, 3, 3, fire_res_prep),
        HeroSimProfile("Sera", "cleric", 19, 80 + scale * 7, atk_bonus, 4 + extra, 8, 6, 1, 5 + pb, 6, fire_res_prep),
        HeroSimProfile("Corin", "rogue", 17, 76 + scale * 7, atk_bonus + 1, 7 + extra, 6, 7, 5 + pb, 2, 0, fire_res_prep),
    ]


def _simulate_encounter(
    heroes: list[HeroSimProfile],
    enemies: list[DragonMountainBlock],
    *,
    rng: random.Random,
    dragonbane_prepared: bool = False,
    in_lair: bool = False,
) -> tuple[bool, int, int]:
    """Run one deterministic bounded tactical trial, returning (party_won, rounds, hero_downs)."""
    dice = Dice(rng)
    h_hp = [h.hp_max for h in heroes]
    h_heals = [h.heals_available for h in heroes]
    e_hp = [e.hp for e in enemies]
    e_breath = [e.fire_breath is not None for e in enemies]
    e_prot_magic = [e.protective_magic_uses for e in enemies]
    downs = 0

    # Silvered anchor-bolts / Dragonbane prep: +1 hit bonus + opening ranged salvo (never nerfs enemy stats).
    prep_hit_bonus = 1 if dragonbane_prepared else 0
    if dragonbane_prepared and e_hp:
        e_hp[0] = max(1, e_hp[0] - dice.roll(4, 8))

    guardian_idx = next((i for i, e in enumerate(enemies) if e.shield_guardian is not None), None)
    wizard_idx = next((i for i, e in enumerate(enemies) if e.id in {"wizard_of_the_isle", "dm_archmage"}), None)

    for rnd in range(1, 26):
        # Heroes act
        for idx, hero in enumerate(heroes):
            if h_hp[idx] <= 0:
                continue
            downed_idx = next((j for j, hp in enumerate(h_hp) if hp <= 0), None)
            if downed_idx is not None and h_heals[idx] > 0:
                h_heals[idx] -= 1
                h_hp[downed_idx] = min(heroes[downed_idx].hp_max, dice.roll(3, 8) + 8)
            living_e = [j for j, hp in enumerate(e_hp) if hp > 0]
            if not living_e:
                return True, rnd, downs
            # Focus lowest-HP enemy (or guardian if alive alongside wizard).
            tgt = min(living_e, key=lambda j: e_hp[j])
            enemy = enemies[tgt]
            roll = dice.roll(1, 20)
            eff_ac = enemy.armor_class
            if roll != 20 and roll != 1:
                hit_total = roll + hero.attack_bonus + prep_hit_bonus
                if e_prot_magic[tgt] > 0 and eff_ac <= hit_total < eff_ac + 5:
                    e_prot_magic[tgt] -= 1
                    eff_ac += 5
                hit = hit_total >= eff_ac
            else:
                hit = roll == 20
            if hit:
                mult = 2 if roll == 20 else 1
                dmg = dice.roll(hero.dpr_dice * mult, hero.dpr_die) + hero.dpr_flat
                # SRD 5.2 Shield Guardian Bound half-damage transfer (p. 320).
                if (
                    tgt == wizard_idx
                    and guardian_idx is not None
                    and e_hp[guardian_idx] > 0
                ):
                    w_dmg, g_dmg = split_bound_guardian_damage(dmg)
                    e_hp[tgt] -= w_dmg
                    e_hp[guardian_idx] -= g_dmg
                else:
                    e_hp[tgt] -= dmg

        if all(hp <= 0 for hp in e_hp):
            return True, rnd, downs

        # Enemies act
        for eidx, enemy in enumerate(enemies):
            if e_hp[eidx] <= 0:
                continue
            # Shield Guardian Regeneration (+10 HP/turn if >= 1 HP, p. 320).
            if enemy.shield_guardian is not None and e_hp[eidx] >= 1:
                e_hp[eidx] = min(enemy.hp, e_hp[eidx] + enemy.shield_guardian.regeneration_hp)
            living_h = [j for j, hp in enumerate(h_hp) if hp > 0]
            if not living_h:
                return False, rnd, downs
            # Fire Breath Recharge 5-6 (pp. 270, 315-316).
            if enemy.fire_breath is not None and not e_breath[eidx]:
                if dice.roll(1, 6) >= enemy.fire_breath.recharge_min:
                    e_breath[eidx] = True
            if enemy.fire_breath is not None and e_breath[eidx]:
                e_breath[eidx] = False
                raw = dice.roll(enemy.fire_breath.damage_dice, enemy.fire_breath.damage_die)
                # Bounded cone hits up to 2 clustered heroes in 15-30 ft, 3 in 60-90 ft.
                max_targets = 3 if enemy.fire_breath.cone_feet >= 60 else 2
                for h_idx in living_h[:max_targets]:
                    h = heroes[h_idx]
                    saved = (dice.roll(1, 20) + h.dex_save) >= enemy.fire_breath.save_dc
                    dmg = raw // 2 if saved else raw
                    if h.fire_resistant:
                        dmg //= 2
                    was_up = h_hp[h_idx] > 0
                    h_hp[h_idx] -= dmg
                    if was_up and h_hp[h_idx] <= 0:
                        downs += 1
                if enemy.id != "chimera":
                    # Legendary Actions still fire after hero turns on Adult/Ancient dragons.
                    if enemy.legendary is not None:
                        la_uses = enemy.legendary.action_uses_lair if in_lair else enemy.legendary.action_uses
                        rend = enemy.attacks[0]
                        for _ in range(min(la_uses, len(living_h))):
                            alive_now = [j for j, hp in enumerate(h_hp) if hp > 0]
                            if not alive_now:
                                break
                            t_idx = min(alive_now, key=lambda j: h_hp[j])
                            r20 = dice.roll(1, 20)
                            if r20 == 20 or (r20 != 1 and r20 + rend.bonus >= heroes[t_idx].ac):
                                m = 2 if r20 == 20 else 1
                                d = dice.roll(rend.dice * m, rend.die) + rend.modifier
                                if rend.rider is not None:
                                    rd = dice.roll(rend.rider.dice * m, rend.rider.die)
                                    if heroes[t_idx].fire_resistant and rend.rider.damage_type == "fire":
                                        rd //= 2
                                    d += rd
                                was_up = h_hp[t_idx] > 0
                                h_hp[t_idx] -= d
                                if was_up and h_hp[t_idx] <= 0:
                                    downs += 1
                    continue

            # Standard Multiattack
            seq = enemy.multiattack or (enemy.attacks[0].id,)
            for atk_id in seq:
                alive_now = [j for j, hp in enumerate(h_hp) if hp > 0]
                if not alive_now:
                    break
                atk = next((a for a in enemy.attacks if a.id == atk_id), enemy.attacks[0])
                t_idx = min(alive_now, key=lambda j: h_hp[j])
                r20 = dice.roll(1, 20)
                if r20 == 20 or (r20 != 1 and r20 + atk.bonus >= heroes[t_idx].ac):
                    m = 2 if r20 == 20 else 1
                    d = dice.roll(atk.dice * m, atk.die) + atk.modifier
                    if atk.rider is not None:
                        rd = dice.roll(atk.rider.dice * m, atk.rider.die)
                        if heroes[t_idx].fire_resistant and atk.rider.damage_type == "fire":
                            rd //= 2
                        d += rd
                    was_up = h_hp[t_idx] > 0
                    h_hp[t_idx] -= d
                    if was_up and h_hp[t_idx] <= 0:
                        downs += 1

            # Legendary Actions on Adult / Ancient Red Dragon (p. 316)
            if enemy.legendary is not None:
                la_uses = enemy.legendary.action_uses_lair if in_lair else enemy.legendary.action_uses
                rend = enemy.attacks[0]
                for _ in range(la_uses):
                    alive_now = [j for j, hp in enumerate(h_hp) if hp > 0]
                    if not alive_now:
                        break
                    t_idx = min(alive_now, key=lambda j: h_hp[j])
                    r20 = dice.roll(1, 20)
                    if r20 == 20 or (r20 != 1 and r20 + rend.bonus >= heroes[t_idx].ac):
                        m = 2 if r20 == 20 else 1
                        d = dice.roll(rend.dice * m, rend.die) + rend.modifier
                        if rend.rider is not None:
                            rd = dice.roll(rend.rider.dice * m, rend.rider.die)
                            if heroes[t_idx].fire_resistant and rend.rider.damage_type == "fire":
                                rd //= 2
                            d += rd
                        was_up = h_hp[t_idx] > 0
                        h_hp[t_idx] -= d
                        if was_up and h_hp[t_idx] <= 0:
                            downs += 1

        if all(hp <= 0 for hp in h_hp):
            return False, rnd, downs

    return False, 25, downs


def run_dragon_mountain_balance_matrix(
    *,
    trials_per_cell: int = 100,
    seed: int = 2105,
) -> list[BalanceCellResult]:
    """Run deterministic X2 Monte Carlo matrix across all 4 party compositions."""
    rng = random.Random(seed)
    scenarios: list[tuple[str, int, list[DragonMountainBlock], bool, bool]] = [
        ("1902_silver_mines_wyvern_manticore", 10, [WYVERN, MANTICORE], False, False),
        ("2105_young_red_dragon_unprepared", 10, [YOUNG_RED_DRAGON], False, False),
        ("2105_young_red_dragon_fire_prep", 10, [YOUNG_RED_DRAGON], True, False),
        ("1307_naomi_and_dryads", 11, [NAOMI_SORCERESS, DRYAD, DRYAD, DRYAD], False, False),
        ("1309_slopes_chimera_gargoyles", 11, [CHIMERA, GARGOYLE, GARGOYLE], False, False),
        ("1309_wizard_and_cee_three_lethal", 12, [WIZARD_OF_THE_ISLE, CEE_THREE], True, False),
        ("2105_dakack_adult_red_lethal", 12, [ADULT_RED_DRAGON], True, True),
        ("2105_scytheback_ancient_red_lethal", 12, [ANCIENT_RED_DRAGON], True, True),
    ]
    comps = ("canonical_quartet", "no_cleric_rangers", "paladin_aura", "dragonbane_ranged")
    results: list[BalanceCellResult] = []
    for scenario, level, enemies, prep, in_lair in scenarios:
        for comp in comps:
            heroes = _party_profiles(comp, level, fire_res_prep=prep)
            wins = 0
            total_rounds = 0
            total_downs = 0
            for _ in range(trials_per_cell):
                won, rnds, downs = _simulate_encounter(
                    heroes,
                    enemies,
                    rng=rng,
                    dragonbane_prepared=prep,
                    in_lair=in_lair,
                )
                if won:
                    wins += 1
                total_rounds += rnds
                total_downs += downs
            win_rate = wins / trials_per_cell
            results.append(
                BalanceCellResult(
                    scenario=scenario,
                    party_comp=comp,
                    party_level=level,
                    prepared=prep,
                    trials=trials_per_cell,
                    win_rate=round(win_rate, 3),
                    tpk_rate=round(1.0 - win_rate, 3),
                    mean_rounds=round(total_rounds / trials_per_cell, 2),
                    mean_hero_downs=round(total_downs / trials_per_cell, 2),
                )
            )
    return results
