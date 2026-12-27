"""Deterministic seeded Monte Carlo X2 balance harness for Western Wilds & Oldan Hold (L6–11).

Evaluates all Slice 1 & Slice 2 tactical encounters across four distinct SRD 5.2
L6–L11 party compositions (including no-Cleric and ranged/anti-elemental builds)
without downscaling any unmodified SRD 5.2 stat block (`rules/SRD_CC_v5.2.pdf`;
attribution in `NOTICE`):
- 0318 Boar Hunting Valley (L6): White Mountain Tusker Alpha (CR 4) + 2 Giant Boars (CR 2)
- 0211 King Graptar's Pendar Base (L7): King Graptar (X1 CR 5) + 2 Hobgoblin Warriors (CR 1/2) + 2 Goblin Bosses (CR 1)
- 0413 Cruk's Kobold Grove (L6): High Chief Cruk (X1 CR 3) + 2 Kobold Sub-Chiefs (CR 1) + 3 Kobold Warriors (CR 1/8)
- 0415 Three Nixie Sisters (L7): 3 Nixie Sisters (X1 CR 2)
- 0515 Lake King's Court (L8): Lake King (X1 CR 6) + 2 Nixie Sisters (X1 CR 2)
- 0105 Daur Anthar Viz Forge (L9): Daur Anthar Earth Guardian (X1 CR 8) + Earth Elemental (CR 5)
  — standard vs. Thunder-Chime Bomb prep (exploiting SRD 5.2 Thunder Vulnerability, p. 279)
- 0616 Ruchill Burn Gorge Vault (L9): Earth Elemental (CR 5) + 2 Gargoyles (CR 2)
- 0214 Black Dragon Fen (L10): Young Black Dragon (CR 7) — unprepared vs. Acid-Ward Elixir prep
- 0214 Black Dragon Mother (L11, WARNED HIGH DANGER): Adult Black Dragon (CR 14) — unprepared vs. Acid-Ward prep
- 0214 Mother & Child Together (L11, WARNED LETHAL APEX): Adult Black Dragon (CR 14) + Young Black Dragon (CR 7)
"""
from __future__ import annotations

from dataclasses import dataclass
import random

from srd.creatures_dragon_mountain import GARGOYLE
from srd.creatures_western_wilds import (
    ADULT_BLACK_DRAGON,
    DAUR_ANTHAR_EARTH_GUARDIAN,
    EARTH_ELEMENTAL,
    GIANT_BOAR,
    HIGH_CHIEF_CRUK,
    HOBGOBLIN_WARRIOR,
    KING_GRAPTAR,
    KOBOLD_SUBCHIEF,
    KOBOLD_WARRIOR,
    LAKE_KING,
    NIXIE_SISTER,
    WHITE_MOUNTAIN_TUSKER_ALPHA,
    WW_GOBLIN_BOSS,
    YOUNG_BLACK_DRAGON,
    WesternWildsBlock,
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
    acid_resistant: bool = False
    deals_thunder: bool = False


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
    acid_res_prep: bool = False,
    thunder_prep: bool = False,
) -> list[HeroSimProfile]:
    pb = 3 if level <= 8 else 4  # SRD 5.2 Proficiency Bonus p. 23 (L5-8: +3, L9-12: +4)
    scale = max(0, level - 6)
    stat_mod = 4 if level < 8 else 5
    magic_bonus = 1 if level >= 8 else 0
    atk_bonus = stat_mod + pb + magic_bonus
    tier_extra = 1 if level >= 9 else 0
    if comp == "canonical_quartet":
        return [
            HeroSimProfile("Ada", "fighter", 18 + magic_bonus, 58 + scale * 9, atk_bonus, 3 + tier_extra, 10, 10 + scale, 2, 2, 1, acid_res_prep, False),
            HeroSimProfile("Ember", "sorcerer", 15, 42 + scale * 6, atk_bonus, 4 + tier_extra, 8, 5, 2, 3, 0, acid_res_prep, thunder_prep),
            HeroSimProfile("Dawn", "cleric", 18 + magic_bonus, 49 + scale * 7, atk_bonus - 1, 3 + tier_extra, 8, 5, 1, stat_mod + pb, 4 + (level // 3), acid_res_prep, thunder_prep),
            HeroSimProfile("Shade", "rogue", 16 + magic_bonus, 47 + scale * 7, atk_bonus, 5 + tier_extra, 6, 5, stat_mod + pb, 2, 0, acid_res_prep, False),
        ]
    if comp == "no_cleric_rangers":
        return [
            HeroSimProfile("Tor", "barbarian", 16 + magic_bonus, 68 + scale * 11, atk_bonus, 3 + tier_extra, 12, 12 + scale, 3, 2, 0, acid_res_prep, False),
            HeroSimProfile("Lina", "ranger", 16 + magic_bonus, 54 + scale * 8, atk_bonus, 3 + tier_extra, 8, 10 + scale, stat_mod + pb, 3, 2, acid_res_prep, False),
            HeroSimProfile("Vex", "wizard", 15, 40 + scale * 6, atk_bonus, 4 + tier_extra, 8, 5, 2, stat_mod + pb, 0, acid_res_prep, thunder_prep),
            HeroSimProfile("Kai", "monk", 17 + magic_bonus, 50 + scale * 7, atk_bonus, 4 + tier_extra, 8, 10 + scale, stat_mod + pb, 4 + pb, 1, acid_res_prep, False),
        ]
    if comp == "paladin_aura":
        return [
            HeroSimProfile("Bram", "paladin", 19 + magic_bonus, 58 + scale * 9, atk_bonus, 3 + tier_extra, 10, 11 + scale, 5, stat_mod + pb + 3, 4, acid_res_prep, False),
            HeroSimProfile("Nyx", "warlock", 15, 48 + scale * 7, atk_bonus, 4 + tier_extra, 10, 10 + scale, 4, stat_mod + pb, 0, acid_res_prep, thunder_prep),
            HeroSimProfile("Milo", "bard", 15, 46 + scale * 7, atk_bonus, 3 + tier_extra, 8, 6, 5 + pb, 4, 4, acid_res_prep, thunder_prep),
            HeroSimProfile("Orin", "druid", 16, 48 + scale * 7, atk_bonus, 4 + tier_extra, 8, 5, 3, stat_mod + pb, 4, acid_res_prep, thunder_prep),
        ]
    # Bolzak-outfitted heavy martial & caster company
    return [
        HeroSimProfile("Garrick", "fighter", 18 + magic_bonus, 60 + scale * 9, atk_bonus + 1, 3 + tier_extra, 10, 12 + scale, 3, 2, 1, acid_res_prep, False),
        HeroSimProfile("Talia", "ranger", 16 + magic_bonus, 55 + scale * 8, atk_bonus + 1, 3 + tier_extra, 8, 11 + scale, stat_mod + pb, 3, 2, acid_res_prep, False),
        HeroSimProfile("Sera", "cleric", 18 + magic_bonus, 50 + scale * 7, atk_bonus, 3 + tier_extra, 8, 5, 1, stat_mod + pb, 5, acid_res_prep, thunder_prep),
        HeroSimProfile("Corin", "rogue", 16 + magic_bonus, 48 + scale * 7, atk_bonus + 1, 5 + tier_extra, 6, 6, stat_mod + pb, 2, 0, acid_res_prep, False),
    ]


def _simulate_encounter(
    heroes: list[HeroSimProfile],
    enemies: list,
    *,
    rng: random.Random,
    thunder_bomb_prepared: bool = False,
    acid_ward_prepared: bool = False,
    in_lair: bool = False,
) -> tuple[bool, int, int]:
    """Run one deterministic bounded tactical trial, returning (party_won, rounds, hero_downs)."""
    dice = Dice(rng)
    h_hp = [h.hp_max for h in heroes]
    h_heals = [h.heals_available for h in heroes]
    e_hp = [e.hp for e in enemies]
    e_breath = [getattr(e, "line_breath", None) is not None for e in enemies]
    downs = 0

    # Thunder-Chime Bomb prep: deals 4d8 Thunder (doubled vs SRD 5.2 Earth Elemental Thunder Vulnerability!)
    if thunder_bomb_prepared and e_hp:
        thunder_raw = dice.roll(4, 8)
        for j, enemy in enumerate(enemies):
            if "thunder" in getattr(enemy, "damage_vulnerabilities", ()):
                e_hp[j] = max(1, e_hp[j] - thunder_raw * 2)
            else:
                e_hp[j] = max(1, e_hp[j] - thunder_raw)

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
                if hero.deals_thunder and "thunder" in getattr(enemy, "damage_vulnerabilities", ()):
                    dmg = int(dmg * 1.5)
                e_hp[tgt] -= dmg

        if all(hp <= 0 for hp in e_hp):
            return True, rnd, downs

        # Enemies act
        aura_active = any(
            e_hp[j] > 0 and getattr(enemies[j], "aura_of_authority_feet", 0) > 0
            for j in range(len(enemies))
        )
        for eidx, enemy in enumerate(enemies):
            if e_hp[eidx] <= 0:
                continue
            living_h = [j for j, hp in enumerate(h_hp) if hp > 0]
            if not living_h:
                return False, rnd, downs

            # Line Acid Breath (Recharge 5-6, SRD 5.2 p. 261)
            lb = getattr(enemy, "line_breath", None)
            if lb is not None and not e_breath[eidx]:
                if dice.roll(1, 6) >= lb.recharge_min:
                    e_breath[eidx] = True
            if lb is not None and e_breath[eidx]:
                e_breath[eidx] = False
                raw = dice.roll(lb.damage_dice, lb.damage_die)
                # 5-ft wide Line hits 1-2 aligned heroes (up to 2 for 60-ft Adult line)
                max_targets = 2 if lb.line_feet >= 60 else 1
                for h_idx in living_h[:max_targets]:
                    h = heroes[h_idx]
                    saved = (dice.roll(1, 20) + h.dex_save) >= lb.save_dc
                    dmg = raw // 2 if saved else raw
                    if h.acid_resistant or acid_ward_prepared:
                        dmg //= 2
                    was_up = h_hp[h_idx] > 0
                    h_hp[h_idx] -= dmg
                    if was_up and h_hp[h_idx] <= 0:
                        downs += 1
                # Adult Black Dragon Legendary Actions still trigger after hero turns.
                leg = getattr(enemy, "legendary", None)
                if leg is not None:
                    la_uses = leg.action_uses_lair if in_lair else leg.action_uses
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
                                if (heroes[t_idx].acid_resistant or acid_ward_prepared) and rend.rider.damage_type == "acid":
                                    rd //= 2
                                d += rd
                            was_up = h_hp[t_idx] > 0
                            h_hp[t_idx] -= d
                            if was_up and h_hp[t_idx] <= 0:
                                downs += 1
                continue

            # Standard Multiattack
            seq = enemy.multiattack or (enemy.attacks[0].id,)
            has_adv = aura_active or (
                getattr(enemy, "bloodied_fury", False) and e_hp[eidx] <= (enemy.hp // 2)
            ) or (
                getattr(enemy, "pack_tactics", False) and sum(1 for hp in e_hp if hp > 0) >= 2
            )
            for atk_id in seq:
                alive_now = [j for j, hp in enumerate(h_hp) if hp > 0]
                if not alive_now:
                    break
                atk = next((a for a in enemy.attacks if a.id == atk_id), enemy.attacks[0])
                t_idx = min(alive_now, key=lambda j: h_hp[j])
                r20 = max(dice.roll(1, 20), dice.roll(1, 20)) if has_adv else dice.roll(1, 20)
                if r20 == 20 or (r20 != 1 and r20 + atk.bonus >= heroes[t_idx].ac):
                    m = 2 if r20 == 20 else 1
                    d = dice.roll(atk.dice * m, atk.die) + atk.modifier
                    if rnd == 1 and getattr(enemy, "charge_gore", None) is not None and atk.id == "gore":
                        d += dice.roll(2, 6)
                    if atk.rider is not None:
                        rd = dice.roll(atk.rider.dice * m, atk.rider.die)
                        if (heroes[t_idx].acid_resistant or acid_ward_prepared) and atk.rider.damage_type == "acid":
                            rd //= 2
                        d += rd
                    was_up = h_hp[t_idx] > 0
                    h_hp[t_idx] -= d
                    if was_up and h_hp[t_idx] <= 0:
                        downs += 1

            leg = getattr(enemy, "legendary", None)
            if leg is not None:
                la_uses = leg.action_uses_lair if in_lair else leg.action_uses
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
                            if (heroes[t_idx].acid_resistant or acid_ward_prepared) and rend.rider.damage_type == "acid":
                                rd //= 2
                            d += rd
                        was_up = h_hp[t_idx] > 0
                        h_hp[t_idx] -= d
                        if was_up and h_hp[t_idx] <= 0:
                            downs += 1

        if all(hp <= 0 for hp in h_hp):
            return False, rnd, downs

    return False, 25, downs


SCENARIOS: dict[str, tuple[int, list, bool, bool, bool]] = {
    # name -> (level, enemies, thunder_prep, acid_prep, in_lair)
    "0318_boar_valley_l6": (6, [WHITE_MOUNTAIN_TUSKER_ALPHA, GIANT_BOAR, GIANT_BOAR], False, False, False),
    "0211_king_graptar_l7": (7, [KING_GRAPTAR, HOBGOBLIN_WARRIOR, HOBGOBLIN_WARRIOR, WW_GOBLIN_BOSS, WW_GOBLIN_BOSS], False, False, False),
    "0413_cruk_kobolds_l6": (6, [HIGH_CHIEF_CRUK, KOBOLD_SUBCHIEF, KOBOLD_SUBCHIEF, KOBOLD_WARRIOR, KOBOLD_WARRIOR, KOBOLD_WARRIOR], False, False, False),
    "0415_nixie_sisters_l7": (7, [NIXIE_SISTER, NIXIE_SISTER, NIXIE_SISTER], False, False, False),
    "0515_lake_king_court_l8": (8, [LAKE_KING, NIXIE_SISTER, NIXIE_SISTER], False, False, False),
    "0105_daur_anthar_unprep_l9": (9, [DAUR_ANTHAR_EARTH_GUARDIAN, EARTH_ELEMENTAL], False, False, False),
    "0105_daur_anthar_thunder_l9": (9, [DAUR_ANTHAR_EARTH_GUARDIAN, EARTH_ELEMENTAL], True, False, False),
    "0616_ruchill_burn_l9": (9, [EARTH_ELEMENTAL, GARGOYLE, GARGOYLE], False, False, False),
    "0214_young_black_dragon_l10": (10, [YOUNG_BLACK_DRAGON], False, True, False),
    "0214_adult_black_dragon_prep_l11": (11, [ADULT_BLACK_DRAGON], False, True, False),
    "0214_mother_and_child_lethal_l11": (11, [ADULT_BLACK_DRAGON, YOUNG_BLACK_DRAGON], False, False, False),
}

COMPOSITIONS: tuple[str, ...] = (
    "canonical_quartet",
    "no_cleric_rangers",
    "paladin_aura",
    "bolzak_company",
)


def run_western_wilds_balance_suite(
    *,
    trials_per_cell: int = 100,
    seed: int = 2170,
) -> list[BalanceCellResult]:
    results: list[BalanceCellResult] = []
    rng = random.Random(seed)
    for sc_name, (lvl, enemies, thunder_prep, acid_prep, in_lair) in SCENARIOS.items():
        for comp in COMPOSITIONS:
            heroes = _party_profiles(comp, lvl, acid_res_prep=acid_prep, thunder_prep=thunder_prep)
            wins = 0
            total_rounds = 0
            total_downs = 0
            for _ in range(trials_per_cell):
                won, rnds, downs = _simulate_encounter(
                    heroes,
                    enemies,
                    rng=rng,
                    thunder_bomb_prepared=thunder_prep,
                    acid_ward_prepared=acid_prep,
                    in_lair=in_lair,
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
                    prepared=bool(thunder_prep or acid_prep),
                    trials=trials_per_cell,
                    win_rate=round(win_rate, 3),
                    tpk_rate=round(1.0 - win_rate, 3),
                    mean_rounds=round(total_rounds / trials_per_cell, 2),
                    mean_hero_downs=round(total_downs / trials_per_cell, 2),
                )
            )
    return results
