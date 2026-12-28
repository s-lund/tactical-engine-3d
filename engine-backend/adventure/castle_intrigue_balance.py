"""Deterministic seeded Monte Carlo X2 balance harness for Castle Blackmarsh Intrigue & Deeper Undercastle (L6–10).

Evaluates all 6 Slice 1 & Slice 2 tactical encounters across four distinct SRD 5.2
L6–L10 party compositions (including no-Cleric and martial/caster blends) without
downscaling any unmodified SRD 5.2 stat block (`rules/SRD_CC_v5.2.pdf`; attribution
in `NOTICE`):
- Slice 1 — Thornbrush Island Boar Ambush (L6): 2× Giant Boar (CR 2, p. 346) + 2× Boar (CR 1/4, p. 343)
- Slice 1 — Sandstone Island Smuggler Chasms (L7): 1× Pirate Captain (CR 6, p. 311) +
  1× Tough Boss (CR 4, p. 329) + 2× Spy (CR 1, p. 326)
- Slice 1 — Company of Honorable Men Cellar (L7): 1× Assassin (CR 8, p. 257) +
  1× Tough Boss (CR 4, p. 329) + 2× Spy (CR 1, p. 326) — standard vs. Thoth Antitoxin Draught
- Slice 2 — Deeper Undercastle Construct Gallery (L8): 1× Flesh Golem (CR 5, p. 282) +
  2× Mimic (CR 2, pp. 305–306) + 2× Specter (CR 1, p. 324) — standard vs. Alchemical Fire-Flasks
- Slice 2 — Deeper Undercastle Sunken Blood-Scriptorium (L9): 2× Vampire Spawn (CR 5, pp. 331–332) +
  2× Shadow (CR 1/2, pp. 319–320) — standard vs. Temple of Thoth Solar-Prism Lantern
- Slice 2 — Deeper Undercastle Sealed Viz Crucible (L10): 1× Clay Golem (CR 9, p. 271) +
  1× Wraith (CR 5, pp. 339–340) + 1× Vampire Spawn (CR 5, pp. 331–332) — standard vs. Vault-Anchor Charm + Solar-Prism
"""
from __future__ import annotations

from dataclasses import dataclass
import random

from srd.creatures_castle_intrigue import (
    ASSASSIN,
    BOAR,
    CLAY_GOLEM,
    FLESH_GOLEM,
    MIMIC,
    SHADOW,
    SPY,
    TOUGH_BOSS,
    VAMPIRE_SPAWN,
)
from srd.creatures_legacy import WRAITH
from srd.creatures_northeast_wilds import roll_recharge
from srd.creatures_southern_frontier import PIRATE_CAPTAIN
from srd.creatures_western_wilds import GIANT_BOAR
from srd.dice import Dice
from srd.monsters_v5 import SPECTER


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
    con_save: int
    wis_save: int
    heals_available: int = 0
    antitoxin: bool = False
    sun_lens: bool = False
    vault_anchor: bool = False
    fire_flasks: bool = False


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
    antitoxin: bool = False,
    sun_lens: bool = False,
    vault_anchor: bool = False,
    fire_flasks: bool = False,
) -> list[HeroSimProfile]:
    pb = 3 if level <= 8 else 4  # SRD 5.2 Proficiency Bonus p. 23
    scale = max(0, level - 6)
    stat_mod = 4 if level < 8 else 5
    magic_bonus = (1 if level >= 7 else 0) + (1 if level >= 10 else 0) + (1 if vault_anchor else 0)
    ac_bonus = 1 if level >= 9 else 0
    atk_bonus = stat_mod + pb + magic_bonus
    tier_extra = 1 if level >= 9 else 0

    if comp == "canonical_quartet":
        return [
            HeroSimProfile("Ada", "fighter", 19 + ac_bonus, 58 + scale * 9, atk_bonus, 3 + tier_extra, 10, 11 + scale + magic_bonus, 4 + pb, 2, 1, antitoxin, sun_lens, vault_anchor, fire_flasks),
            HeroSimProfile("Ember", "sorcerer", 15 + ac_bonus, 42 + scale * 6, atk_bonus, 4 + tier_extra, 8, 6, 3 + pb, 3, 0, antitoxin, sun_lens, vault_anchor, fire_flasks),
            HeroSimProfile("Dawn", "cleric", 19 + ac_bonus, 49 + scale * 7, atk_bonus - 1, 3 + tier_extra, 8, 6, 3, 4 + pb, 6 + scale, antitoxin, sun_lens, vault_anchor, fire_flasks),
            HeroSimProfile("Shade", "rogue", 17 + ac_bonus, 47 + scale * 7, atk_bonus, 5 + tier_extra, 6, 6 + magic_bonus, 2, 3, 0, antitoxin, sun_lens, vault_anchor, fire_flasks),
        ]
    if comp == "no_cleric_rangers":
        return [
            HeroSimProfile("Tor", "barbarian", 17 + ac_bonus, 68 + scale * 11, atk_bonus, 3 + tier_extra, 12, 12 + scale + magic_bonus, 4 + pb, 2, 0, antitoxin, sun_lens, vault_anchor, fire_flasks),
            HeroSimProfile("Lina", "ranger", 17 + ac_bonus, 54 + scale * 8, atk_bonus, 3 + tier_extra, 8, 10 + scale + magic_bonus, 3, 4, 3 + scale, antitoxin, sun_lens, vault_anchor, fire_flasks),
            HeroSimProfile("Vex", "wizard", 15 + ac_bonus, 40 + scale * 6, atk_bonus, 4 + tier_extra, 8, 6, 2, 4 + pb, 0, antitoxin, sun_lens, vault_anchor, fire_flasks),
            HeroSimProfile("Kai", "monk", 18 + ac_bonus, 51 + scale * 7, atk_bonus, 4 + tier_extra, 8, 10 + scale + magic_bonus, 3, 4, 2, antitoxin, sun_lens, vault_anchor, fire_flasks),
        ]
    if comp == "paladin_druid":
        return [
            HeroSimProfile("Bram", "paladin", 20 + ac_bonus, 58 + scale * 9, atk_bonus, 3 + tier_extra, 10, 11 + scale + magic_bonus, 5, 5 + pb, 5 + scale, antitoxin, sun_lens, vault_anchor, fire_flasks),
            HeroSimProfile("Nyx", "warlock", 16 + ac_bonus, 48 + scale * 7, atk_bonus, 3 + tier_extra, 10, 10 + scale, 3, 4 + pb, 0, antitoxin, sun_lens, vault_anchor, fire_flasks),
            HeroSimProfile("Milo", "bard", 16 + ac_bonus, 46 + scale * 7, atk_bonus, 3 + tier_extra, 8, 6, 3, 3, 5 + scale, antitoxin, sun_lens, vault_anchor, fire_flasks),
            HeroSimProfile("Orin", "druid", 17 + ac_bonus, 48 + scale * 7, atk_bonus, 4 + tier_extra, 8, 6, 4, 4 + pb, 5 + scale, antitoxin, sun_lens, vault_anchor, fire_flasks),
        ]
    # Castle Blackmarsh Civic Watch Strike Force
    return [
        HeroSimProfile("Garrick", "fighter", 19 + ac_bonus, 60 + scale * 9, atk_bonus + 1, 3 + tier_extra, 10, 12 + scale + magic_bonus, 4 + pb, 2, 1, antitoxin, sun_lens, vault_anchor, fire_flasks),
        HeroSimProfile("Lyra", "rogue", 17 + ac_bonus, 49 + scale * 7, atk_bonus + 1, 5 + tier_extra, 6, 6 + magic_bonus, 2, 3, 0, antitoxin, sun_lens, vault_anchor, fire_flasks),
        HeroSimProfile("Sora", "cleric", 19 + ac_bonus, 51 + scale * 7, atk_bonus, 3 + tier_extra, 8, 6, 3, 4 + pb, 6 + scale, antitoxin, sun_lens, vault_anchor, fire_flasks),
        HeroSimProfile("Dorian", "wizard", 15 + ac_bonus, 42 + scale * 6, atk_bonus, 4 + tier_extra, 8, 6, 2, 4 + pb, 0, antitoxin, sun_lens, vault_anchor, fire_flasks),
    ]


def _simulate_encounter(
    scenario: str,
    comp: str,
    level: int,
    *,
    prepared: bool,
    trials: int,
    seed: int,
) -> BalanceCellResult:
    rng = random.Random(seed)
    dice = Dice(rng)
    wins = 0
    tpks = 0
    total_rounds = 0
    total_downs = 0

    antitoxin = prepared and scenario in {"sandstone_smugglers", "honorable_men_cellar"}
    sun_lens = prepared and scenario in {"deep_vault_scriptorium", "deep_vault_crucible"}
    vault_anchor = prepared and scenario in {"deep_vault_scriptorium", "deep_vault_crucible"}
    fire_flasks = prepared and scenario in {"thornbrush_boars", "deep_vault_constructs"}

    for _ in range(trials):
        heroes = _party_profiles(
            comp,
            level,
            antitoxin=antitoxin,
            sun_lens=sun_lens,
            vault_anchor=vault_anchor,
            fire_flasks=fire_flasks,
        )
        h_hp = [h.hp_max for h in heroes]
        h_max = [h.hp_max for h in heroes]
        h_heals = [h.heals_available for h in heroes]
        h_poisoned = [False for _ in heroes]
        h_grappled = [False for _ in heroes]

        if scenario == "thornbrush_boars":
            enemies = [
                {"kind": "giant_boar", "ac": GIANT_BOAR.armor_class, "hp": GIANT_BOAR.hp, "hp_max": GIANT_BOAR.hp, "fire_aversion": False},
                {"kind": "giant_boar", "ac": GIANT_BOAR.armor_class, "hp": GIANT_BOAR.hp, "hp_max": GIANT_BOAR.hp, "fire_aversion": False},
                {"kind": "boar", "ac": BOAR.armor_class, "hp": BOAR.hp, "hp_max": BOAR.hp, "fire_aversion": False},
                {"kind": "boar", "ac": BOAR.armor_class, "hp": BOAR.hp, "hp_max": BOAR.hp, "fire_aversion": False},
            ]
        elif scenario == "sandstone_smugglers":
            enemies = [
                {"kind": "pirate_captain", "ac": PIRATE_CAPTAIN.armor_class, "hp": PIRATE_CAPTAIN.hp, "hp_max": PIRATE_CAPTAIN.hp, "fire_aversion": False},
                {"kind": "tough_boss", "ac": TOUGH_BOSS.armor_class, "hp": TOUGH_BOSS.hp, "hp_max": TOUGH_BOSS.hp, "fire_aversion": False},
                {"kind": "spy", "ac": SPY.armor_class, "hp": SPY.hp, "hp_max": SPY.hp, "fire_aversion": False},
                {"kind": "spy", "ac": SPY.armor_class, "hp": SPY.hp, "hp_max": SPY.hp, "fire_aversion": False},
            ]
        elif scenario == "honorable_men_cellar":
            enemies = [
                {"kind": "assassin", "ac": ASSASSIN.armor_class, "hp": ASSASSIN.hp, "hp_max": ASSASSIN.hp, "fire_aversion": False},
                {"kind": "tough_boss", "ac": TOUGH_BOSS.armor_class, "hp": TOUGH_BOSS.hp, "hp_max": TOUGH_BOSS.hp, "fire_aversion": False},
                {"kind": "spy", "ac": SPY.armor_class, "hp": SPY.hp, "hp_max": SPY.hp, "fire_aversion": False},
                {"kind": "spy", "ac": SPY.armor_class, "hp": SPY.hp, "hp_max": SPY.hp, "fire_aversion": False},
            ]
        elif scenario == "deep_vault_constructs":
            enemies = [
                {"kind": "flesh_golem", "ac": FLESH_GOLEM.armor_class, "hp": FLESH_GOLEM.hp, "hp_max": FLESH_GOLEM.hp, "fire_aversion": False},
                {"kind": "mimic", "ac": MIMIC.armor_class, "hp": MIMIC.hp, "hp_max": MIMIC.hp, "fire_aversion": False},
                {"kind": "mimic", "ac": MIMIC.armor_class, "hp": MIMIC.hp, "hp_max": MIMIC.hp, "fire_aversion": False},
                {"kind": "specter", "ac": SPECTER.armor_class, "hp": SPECTER.hp, "hp_max": SPECTER.hp, "fire_aversion": False},
                {"kind": "specter", "ac": SPECTER.armor_class, "hp": SPECTER.hp, "hp_max": SPECTER.hp, "fire_aversion": False},
            ]
        elif scenario == "deep_vault_scriptorium":
            enemies = [
                {"kind": "vampire_spawn", "ac": VAMPIRE_SPAWN.armor_class, "hp": VAMPIRE_SPAWN.hp, "hp_max": VAMPIRE_SPAWN.hp, "fire_aversion": False},
                {"kind": "vampire_spawn", "ac": VAMPIRE_SPAWN.armor_class, "hp": VAMPIRE_SPAWN.hp, "hp_max": VAMPIRE_SPAWN.hp, "fire_aversion": False},
                {"kind": "shadow", "ac": SHADOW.armor_class, "hp": SHADOW.hp, "hp_max": SHADOW.hp, "fire_aversion": False},
                {"kind": "shadow", "ac": SHADOW.armor_class, "hp": SHADOW.hp, "hp_max": SHADOW.hp, "fire_aversion": False},
            ]
        else:  # deep_vault_crucible
            enemies = [
                {"kind": "clay_golem", "ac": CLAY_GOLEM.armor_class, "hp": CLAY_GOLEM.hp, "hp_max": CLAY_GOLEM.hp, "hasten_ready": True, "fire_aversion": False},
                {"kind": "wraith", "ac": WRAITH.armor_class, "hp": WRAITH.hp, "hp_max": WRAITH.hp, "fire_aversion": False},
                {"kind": "vampire_spawn", "ac": VAMPIRE_SPAWN.armor_class, "hp": VAMPIRE_SPAWN.hp, "hp_max": VAMPIRE_SPAWN.hp, "fire_aversion": False},
            ]

        rounds = 0
        downs = 0
        while rounds < 20 and any(hp > 0 for hp in h_hp) and any(e["hp"] > 0 for e in enemies):
            rounds += 1
            # Heroes act
            for idx, h in enumerate(heroes):
                if h_hp[idx] <= 0:
                    continue
                downed_idx = next((j for j in range(len(heroes)) if h_hp[j] <= 0 and h_max[j] > 0), None)
                if downed_idx is not None and h_heals[idx] > 0:
                    h_heals[idx] -= 1
                    h_hp[downed_idx] = min(h_max[downed_idx], dice.roll(2, 8) + 5)
                target = next((e for e in enemies if e["hp"] > 0), None)
                if target is None:
                    break
                r1 = dice.d20()
                roll = min(r1, dice.d20()) if h_poisoned[idx] else r1
                h_poisoned[idx] = False
                if roll == 20 or (roll != 1 and roll + h.attack_bonus >= target["ac"]):
                    dmg = dice.roll(h.dpr_dice, h.dpr_die) + h.dpr_flat
                    if roll == 20:
                        dmg += dice.roll(h.dpr_dice, h.dpr_die)
                    if h.fire_flasks:
                        dmg += dice.roll(1, 6)
                        if target["kind"] == "flesh_golem":
                            target["fire_aversion"] = True
                    if target["kind"] == "clay_golem" and h.class_id not in {"wizard", "sorcerer", "cleric", "druid", "warlock"} and not h.vault_anchor:
                        dmg //= 2
                    target["hp"] = max(0, target["hp"] - dmg)

            # Enemies act
            for e in enemies:
                if e["hp"] <= 0:
                    continue
                alive_indices = [i for i in range(len(heroes)) if h_hp[i] > 0]
                if not alive_indices:
                    break
                if e["kind"] == "vampire_spawn" and sun_lens:
                    e["hp"] = max(0, e["hp"] - 20)
                    if e["hp"] <= 0:
                        continue
                t_idx = alive_indices[rng.randrange(len(alive_indices))]
                tgt = heroes[t_idx]
                disadv = bool(e.get("fire_aversion")) or (sun_lens and e["kind"] in {"vampire_spawn", "shadow", "wraith"})
                e["fire_aversion"] = False

                def _swing(atk_mod: int, dmg_fn, *, adv: bool = False) -> tuple[bool, int]:
                    r1 = dice.d20()
                    r2 = dice.d20()
                    roll = min(r1, r2) if (disadv and not adv) else (max(r1, r2) if (adv and not disadv) else r1)
                    if roll == 20 or (roll != 1 and roll + atk_mod >= tgt.ac):
                        return True, dmg_fn(roll == 20)
                    return False, 0

                if e["kind"] == "giant_boar":
                    hit, dmg = _swing(5, lambda c: dice.roll(4 if c else 2, 6) + 3)
                    if hit:
                        h_hp[t_idx] -= dmg
                elif e["kind"] == "boar":
                    hit, dmg = _swing(3, lambda c: dice.roll(2 if c else 1, 6) + 1)
                    if hit:
                        h_hp[t_idx] -= dmg
                elif e["kind"] == "pirate_captain":
                    adv = False
                    for _ in range(3):
                        hit, dmg = _swing(7, lambda c: dice.roll(4 if c else 2, 8) + 4, adv=adv)
                        adv = hit
                        if hit:
                            h_hp[t_idx] -= dmg
                elif e["kind"] == "tough_boss":
                    for _ in range(2):
                        hit, dmg = _swing(5, lambda c: dice.roll(4 if c else 2, 8) + 3, adv=True)
                        if hit:
                            h_hp[t_idx] -= dmg
                elif e["kind"] == "spy":
                    hit, dmg = _swing(
                        4,
                        lambda c: (dice.roll(2 if c else 1, 6) + 2)
                        + (dice.roll(4 if c else 2, 6) // (2 if tgt.antitoxin else 1)),
                    )
                    if hit:
                        h_hp[t_idx] -= dmg
                elif e["kind"] == "assassin":
                    for _ in range(3):
                        hit, dmg = _swing(
                            7,
                            lambda c: (dice.roll(2 if c else 1, 6) + 4)
                            + (dice.roll(10 if c else 5, 6) // (2 if tgt.antitoxin else 1)),
                        )
                        if hit:
                            h_hp[t_idx] -= dmg
                            if not tgt.antitoxin:
                                h_poisoned[t_idx] = True
                elif e["kind"] == "flesh_golem":
                    for _ in range(2):
                        hit, dmg = _swing(7, lambda c: dice.roll(4 if c else 2, 8) + 4 + dice.roll(2 if c else 1, 8))
                        if hit:
                            h_hp[t_idx] -= dmg
                elif e["kind"] == "mimic":
                    hit, dmg = _swing(5, lambda c: dice.roll(2 if c else 1, 8) + 3 + dice.roll(2 if c else 1, 8), adv=h_grappled[t_idx])
                    if hit:
                        h_hp[t_idx] -= dmg
                        h_grappled[t_idx] = True
                elif e["kind"] == "specter":
                    hit, dmg = _swing(4, lambda c: dice.roll(4 if c else 2, 6))
                    if hit:
                        h_hp[t_idx] -= dmg
                elif e["kind"] == "vampire_spawn":
                    for _ in range(2):
                        hit, dmg = _swing(6, lambda c: dice.roll(4 if c else 2, 4) + 3)
                        if hit:
                            h_hp[t_idx] -= dmg
                            h_grappled[t_idx] = True
                    if h_grappled[t_idx] and dice.d20() + tgt.con_save < 14:
                        pierce = dice.roll(1, 4) + 3
                        necro = dice.roll(3, 6)
                        h_hp[t_idx] -= pierce + necro
                        if not tgt.vault_anchor:
                            h_max[t_idx] = max(0, h_max[t_idx] - necro)
                        e["hp"] = min(e["hp_max"], e["hp"] + necro)
                elif e["kind"] == "shadow":
                    hit, dmg = _swing(4, lambda c: dice.roll(2 if c else 1, 6) + 2)
                    if hit:
                        h_hp[t_idx] -= dmg
                elif e["kind"] == "wraith":
                    hit, dmg = _swing(6, lambda c: dice.roll(8 if c else 4, 8) + 3)
                    if hit:
                        h_hp[t_idx] -= dmg
                        if not tgt.vault_anchor:
                            h_max[t_idx] = max(0, h_max[t_idx] - dmg)
                elif e["kind"] == "clay_golem":
                    swings = 2
                    if not e.get("hasten_ready", False) and roll_recharge(dice, 5):
                        e["hasten_ready"] = True
                    if e.get("hasten_ready", False):
                        e["hasten_ready"] = False
                        swings = 3
                    for _ in range(swings):
                        hit, bludg = _swing(9, lambda c: dice.roll(2 if c else 1, 10) + 5)
                        if hit:
                            acid = dice.roll(1, 12)
                            h_hp[t_idx] -= bludg + acid
                            if not tgt.vault_anchor:
                                h_max[t_idx] = max(0, h_max[t_idx] - acid)

                if h_hp[t_idx] <= 0:
                    downs += 1

        total_rounds += rounds
        total_downs += downs
        if any(hp > 0 for hp in h_hp) and all(e["hp"] <= 0 for e in enemies):
            wins += 1
        elif all(hp <= 0 for hp in h_hp):
            tpks += 1

    return BalanceCellResult(
        scenario=scenario,
        party_comp=comp,
        party_level=level,
        prepared=prepared,
        trials=trials,
        win_rate=round(wins / trials, 4),
        tpk_rate=round(tpks / trials, 4),
        mean_rounds=round(total_rounds / trials, 2),
        mean_hero_downs=round(total_downs / trials, 2),
    )


SCENARIO_MATRIX: tuple[tuple[str, int], ...] = (
    ("thornbrush_boars", 6),
    ("sandstone_smugglers", 7),
    ("honorable_men_cellar", 7),
    ("deep_vault_constructs", 8),
    ("deep_vault_scriptorium", 9),
    ("deep_vault_crucible", 10),
)

PARTY_COMPS: tuple[str, ...] = (
    "canonical_quartet",
    "no_cleric_rangers",
    "paladin_druid",
    "civic_watch",
)


def run_castle_intrigue_balance_matrix(
    *,
    trials: int = 80,
    seed: int = 9130,
) -> list[BalanceCellResult]:
    results: list[BalanceCellResult] = []
    idx = 0
    for scenario, level in SCENARIO_MATRIX:
        for comp in PARTY_COMPS:
            for prepared in (False, True):
                idx += 1
                results.append(
                    _simulate_encounter(
                        scenario,
                        comp,
                        level,
                        prepared=prepared,
                        trials=trials,
                        seed=seed + idx * 17,
                    )
                )
    return results
