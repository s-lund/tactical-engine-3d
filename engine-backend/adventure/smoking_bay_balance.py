"""Deterministic X2 Underwater & High-Tier Balance Harness for Smoking Bay (L8–12).

Simulates seeded SRD 5.2 combat across 4 distinct L8–L12 party compositions
(Canonical Quartet, No-Cleric Aquatic Vanguard, Radiant Oath & Druid, Arcane
Diving Crew) across all major Smoking Bay encounters and preparation regimes:
- ``0909`` Maelstrom Basin (Maelstrom Elder Water Elemental CR 9 + 1 Water Elemental CR 5):
  unprepared non-Piercing/no-Water-Breathing vs prepared Piercing/Cold-Freeze/2410-calmed.
- ``1112`` Imperial Wreck (Giant Sea Serpent CR 8 + 2 Hunter Sharks CR 2):
  unprepared vs Water Breathing + Piercing/Swim prep.
- ``1816`` Ochre Lagoon Wreck (2 Chuuls CR 4 + 1 Giant Octopus CR 1).
- ``2618`` Ochre Search Ship (Lord Travvarn CR 6 + Archon Devers CR 4 + 2 Warrior Veterans CR 3).
- ``2416`` Azure Court Trial / Clash (Azure King CR 10 + 2 Merrow CR 2 vs diplomatic alliance).
- ``2714`` Rebuilding Crystalline Skeleton (Partial/2410-Disrupted CR 8 vs Fully Rebuilt CR 11
  with Bludgeoning vulnerability).
- ``1914`` Sleeping Dragon Turtle (Exact unmodified CR 17 Dragon Turtle, 356 HP, Steam Breath
  DC 19 16d6 Fire bypassing underwater Resistance — proving genuine lethality vs stealth/tribute).

Rules authority: ``rules/SRD_CC_v5.2.pdf`` exclusively (see repo-root ``NOTICE``).
"""
from __future__ import annotations

from dataclasses import dataclass
import random
from typing import Literal

from adventure.progression import hit_die_for, hp_gain_for_level, proficiency_bonus_for_level
from srd.creatures_smoking_bay import resolve_smoking_bay_creature
from srd.dice import Dice, ability_modifier
from srd.underwater import (
    EXHAUSTION_DEATH_THRESHOLD,
    max_breath_rounds,
    underwater_fire_resistance,
)

Regime = Literal[
    "unprepared_underwater",
    "prepared_underwater",
    "pillar_weakened",
    "surface_deck",
]


@dataclass(frozen=True)
class HeroSpec:
    id: str
    name: str
    class_kit: str
    subclass: str
    level: int
    ac: int
    str_score: int
    dex_score: int
    con_score: int
    int_score: int
    wis_score: int
    cha_score: int
    save_profs: tuple[str, ...]
    attacks_per_action: int
    attack_bonus_mod: str
    dmg_dice: int
    dmg_die: int
    dmg_flat_extra: int
    damage_type: str
    is_spell_damage: bool = False
    has_cold_or_bludgeoning: bool = False
    has_heal_or_ward: bool = False
    has_paladin_aura: bool = False
    has_native_fire_res: bool = False

    def hp_max(self) -> int:
        die = hit_die_for(self.class_kit, self.class_kit)
        con_mod = ability_modifier(self.con_score)
        l1 = max(1, die + con_mod)
        per_lvl = hp_gain_for_level(self.con_score, self.class_kit, self.class_kit)
        draconic = self.level if self.subclass == "draconic_sorcery" else 0
        return l1 + (self.level - 1) * per_lvl + draconic

    def ability_mod(self, ab: str) -> int:
        return ability_modifier(
            {
                "STR": self.str_score,
                "DEX": self.dex_score,
                "CON": self.con_score,
                "INT": self.int_score,
                "WIS": self.wis_score,
                "CHA": self.cha_score,
            }[ab]
        )

    def save_bonus(self, ab: str, *, aura_bonus: int = 0) -> int:
        pb = proficiency_bonus_for_level(self.level)
        prof = pb if ab in self.save_profs else 0
        return self.ability_mod(ab) + prof + aura_bonus


def build_party_composition(comp_id: str, level: int) -> list[HeroSpec]:
    """Build one of 4 standardized SRD 5.2 L8–L12 party compositions."""
    if level < 8 or level > 12:
        raise ValueError(f"Unsupported Smoking Bay probe level: {level} (expected 8..12)")
    extra_atk = 3 if level >= 11 else 2
    sneak_dice = (level + 1) // 2
    asi = 2 if level >= 12 else 0

    if comp_id == "canonical_quartet":
        return [
            HeroSpec(
                id="ada", name="Ada (Champion Fighter)", class_kit="fighter", subclass="champion",
                level=level, ac=19, str_score=20, dex_score=14, con_score=16 + asi,
                int_score=10, wis_score=12, cha_score=10, save_profs=("STR", "CON"),
                attacks_per_action=extra_atk, attack_bonus_mod="STR",
                dmg_dice=1, dmg_die=8, dmg_flat_extra=3, damage_type="slashing",
                has_cold_or_bludgeoning=True,
            ),
            HeroSpec(
                id="ember", name="Ember (Draconic Sorcerer)", class_kit="sorcerer",
                subclass="draconic_sorcery", level=level, ac=16, str_score=8, dex_score=14,
                con_score=14, int_score=12, wis_score=10, cha_score=20,
                save_profs=("CON", "CHA"), attacks_per_action=1, attack_bonus_mod="CHA",
                dmg_dice=5 if level >= 10 else 4, dmg_die=8, dmg_flat_extra=5,
                damage_type="cold", is_spell_damage=True, has_cold_or_bludgeoning=True,
                has_native_fire_res=True,
            ),
            HeroSpec(
                id="dawn", name="Dawn (Life Cleric)", class_kit="cleric", subclass="life_domain",
                level=level, ac=19, str_score=14, dex_score=10, con_score=16, int_score=10,
                wis_score=20, cha_score=12, save_profs=("WIS", "CHA"),
                attacks_per_action=1, attack_bonus_mod="WIS",
                dmg_dice=4 if level >= 10 else 3, dmg_die=8, dmg_flat_extra=5,
                damage_type="radiant", is_spell_damage=True, has_heal_or_ward=True,
                has_cold_or_bludgeoning=True,
            ),
            HeroSpec(
                id="shade", name="Shade (Thief Rogue)", class_kit="rogue", subclass="thief",
                level=level, ac=17, str_score=10, dex_score=20, con_score=14,
                int_score=12, wis_score=12, cha_score=10, save_profs=("DEX", "INT"),
                attacks_per_action=1, attack_bonus_mod="DEX",
                dmg_dice=1 + sneak_dice, dmg_die=6, dmg_flat_extra=2, damage_type="piercing",
            ),
        ]

    if comp_id == "no_cleric_vanguard":
        return [
            HeroSpec(
                id="tor", name="Tor (Berserker Barbarian)", class_kit="barbarian",
                subclass="berserker", level=level, ac=16, str_score=20, dex_score=14,
                con_score=18, int_score=8, wis_score=12, cha_score=10,
                save_profs=("STR", "CON"), attacks_per_action=2, attack_bonus_mod="STR",
                dmg_dice=1, dmg_die=12, dmg_flat_extra=6, damage_type="slashing",
                has_cold_or_bludgeoning=True,
            ),
            HeroSpec(
                id="lyra", name="Lyra (Evoker Wizard)", class_kit="wizard", subclass="evoker",
                level=level, ac=15, str_score=8, dex_score=14, con_score=14,
                int_score=20, wis_score=12, cha_score=10, save_profs=("INT", "WIS"),
                attacks_per_action=1, attack_bonus_mod="INT",
                dmg_dice=5 if level >= 10 else 4, dmg_die=8, dmg_flat_extra=5,
                damage_type="cold", is_spell_damage=True, has_cold_or_bludgeoning=True,
            ),
            HeroSpec(
                id="fen", name="Fen (Hunter Ranger)", class_kit="ranger", subclass="hunter",
                level=level, ac=17, str_score=12, dex_score=20, con_score=16,
                int_score=10, wis_score=16, cha_score=10, save_profs=("STR", "DEX"),
                attacks_per_action=2, attack_bonus_mod="DEX",
                dmg_dice=1, dmg_die=8, dmg_flat_extra=5, damage_type="piercing",
                has_heal_or_ward=True,
            ),
            HeroSpec(
                id="nyx", name="Nyx (Fiend Warlock)", class_kit="warlock",
                subclass="fiend_patron", level=level, ac=16, str_score=10, dex_score=14,
                con_score=16, int_score=10, wis_score=12, cha_score=20,
                save_profs=("WIS", "CHA"), attacks_per_action=3 if level >= 11 else 2,
                attack_bonus_mod="CHA", dmg_dice=1, dmg_die=10, dmg_flat_extra=5,
                damage_type="force", is_spell_damage=True, has_native_fire_res=True,
            ),
        ]

    if comp_id == "radiant_oath_druid":
        return [
            HeroSpec(
                id="bren", name="Bren (Devotion Paladin)", class_kit="paladin",
                subclass="devotion", level=level, ac=20, str_score=20, dex_score=10,
                con_score=16, int_score=10, wis_score=12, cha_score=18,
                save_profs=("WIS", "CHA"), attacks_per_action=2, attack_bonus_mod="STR",
                dmg_dice=2, dmg_die=8, dmg_flat_extra=5, damage_type="piercing",
                has_heal_or_ward=True, has_paladin_aura=True, has_cold_or_bludgeoning=True,
            ),
            HeroSpec(
                id="mira", name="Mira (Land Druid)", class_kit="druid",
                subclass="circle_of_the_land", level=level, ac=16, str_score=10, dex_score=14,
                con_score=16, int_score=12, wis_score=20, cha_score=10,
                save_profs=("INT", "WIS"), attacks_per_action=1, attack_bonus_mod="WIS",
                dmg_dice=4, dmg_die=8, dmg_flat_extra=5, damage_type="cold",
                is_spell_damage=True, has_heal_or_ward=True, has_cold_or_bludgeoning=True,
            ),
            HeroSpec(
                id="corin", name="Corin (Lore Bard)", class_kit="bard",
                subclass="college_of_lore", level=level, ac=16, str_score=10, dex_score=16,
                con_score=14, int_score=12, wis_score=12, cha_score=20,
                save_profs=("DEX", "CHA"), attacks_per_action=1, attack_bonus_mod="CHA",
                dmg_dice=4, dmg_die=6, dmg_flat_extra=5, damage_type="psychic",
                is_spell_damage=True, has_heal_or_ward=True,
            ),
            HeroSpec(
                id="kestrel", name="Kestrel (Open Hand Monk)", class_kit="monk",
                subclass="warrior_of_the_open_hand", level=level, ac=18, str_score=10,
                dex_score=20, con_score=14, int_score=10, wis_score=18, cha_score=10,
                save_profs=("STR", "DEX"), attacks_per_action=3, attack_bonus_mod="DEX",
                dmg_dice=1, dmg_die=10 if level >= 11 else 8, dmg_flat_extra=5,
                damage_type="bludgeoning", has_cold_or_bludgeoning=True,
            ),
        ]

    if comp_id == "arcane_diving_crew":
        return [
            HeroSpec(
                id="ada2", name="Vael (Champion Fighter)", class_kit="fighter", subclass="champion",
                level=level, ac=19, str_score=20, dex_score=14, con_score=16,
                int_score=10, wis_score=12, cha_score=10, save_profs=("STR", "CON"),
                attacks_per_action=extra_atk, attack_bonus_mod="STR",
                dmg_dice=1, dmg_die=8, dmg_flat_extra=4, damage_type="piercing",
                has_cold_or_bludgeoning=True,
            ),
            HeroSpec(
                id="talia", name="Talia (Evoker Wizard)", class_kit="wizard", subclass="evoker",
                level=level, ac=16, str_score=8, dex_score=14, con_score=16,
                int_score=20, wis_score=12, cha_score=10, save_profs=("INT", "WIS"),
                attacks_per_action=1, attack_bonus_mod="INT",
                dmg_dice=5 if level >= 10 else 4, dmg_die=8, dmg_flat_extra=5,
                damage_type="lightning", is_spell_damage=True, has_cold_or_bludgeoning=True,
            ),
            HeroSpec(
                id="orrin", name="Orrin (Life Cleric)", class_kit="cleric", subclass="life_domain",
                level=level, ac=19, str_score=14, dex_score=10, con_score=16,
                int_score=10, wis_score=20, cha_score=12, save_profs=("WIS", "CHA"),
                attacks_per_action=1, attack_bonus_mod="WIS",
                dmg_dice=4, dmg_die=8, dmg_flat_extra=5, damage_type="radiant",
                is_spell_damage=True, has_heal_or_ward=True,
            ),
            HeroSpec(
                id="sable", name="Sable (Thief Rogue)", class_kit="rogue", subclass="thief",
                level=level, ac=17, str_score=10, dex_score=20, con_score=14,
                int_score=12, wis_score=12, cha_score=10, save_profs=("DEX", "INT"),
                attacks_per_action=1, attack_bonus_mod="DEX",
                dmg_dice=1 + sneak_dice, dmg_die=6, dmg_flat_extra=2, damage_type="piercing",
            ),
        ]

    raise ValueError(f"Unknown Smoking Bay party composition: {comp_id}")


SMOKING_BAY_ENCOUNTERS: dict[str, dict] = {
    "encounter.bmsb.0909_maelstrom": {
        "hex": "0909",
        "title": "0909 — Maelstrom & Elder Water Elemental",
        "underwater": True,
        "recommended_level": 9,
        "enemies": ["maelstrom_water_elemental", "water_elemental"],
    },
    "encounter.bmsb.1112_wreck": {
        "hex": "1112",
        "title": "1112 — Sunken Imperial Fleet (Sea Serpent & Sharks)",
        "underwater": True,
        "recommended_level": 9,
        "enemies": ["giant_sea_serpent", "hunter_shark", "hunter_shark"],
    },
    "encounter.bmsb.1816_lagoon": {
        "hex": "1816",
        "title": "1816 — Sunken Ochre Lagoon Scavengers",
        "underwater": True,
        "recommended_level": 8,
        "enemies": ["chuul", "chuul", "giant_octopus"],
    },
    "encounter.bmsb.2618_ochre_ship": {
        "hex": "2618",
        "title": "2618 — Ochre Empire Search Ship (Lord Travvarn & Archon Devers)",
        "underwater": False,
        "recommended_level": 9,
        "enemies": ["lord_travvarn", "archon_devers", "merrow"],
    },
    "encounter.bmsb.2416_azure_trial": {
        "hex": "2416",
        "title": "2416 — Azure King's Champion Trial",
        "underwater": True,
        "recommended_level": 11,
        "enemies": ["azure_king", "merrow", "merrow"],
    },
    "encounter.bmsb.2714_skeleton_partial": {
        "hex": "2714",
        "title": "2714 — Rebuilding Crystalline Skeleton (Partial / 2410-Disrupted)",
        "underwater": True,
        "recommended_level": 10,
        "enemies": ["crystalline_skeleton_partial", "chuul"],
    },
    "encounter.bmsb.2714_skeleton_colossus": {
        "hex": "2714",
        "title": "2714 — Rebuilt Crystalline Colossus (Complete)",
        "underwater": True,
        "recommended_level": 11,
        "enemies": ["crystalline_skeleton_colossus", "chuul"],
    },
    "encounter.bmsb.1914_dragon_turtle": {
        "hex": "1914",
        "title": "1914 — Unmodified CR 17 Dragon Turtle (Provoked)",
        "underwater": True,
        "recommended_level": 12,
        "enemies": ["dragon_turtle"],
    },
}


@dataclass(frozen=True)
class EncounterBalanceSummary:
    encounter_id: str
    comp_id: str
    level: int
    regime: Regime
    trials: int
    party_win_rate: float
    party_wipe_rate: float
    avg_rounds: float
    avg_heroes_downed: float


def _d20(dice: Dice, *, adv: bool = False, disadv: bool = False) -> int:
    if adv and not disadv:
        return max(dice.d20(), dice.d20())
    if disadv and not adv:
        return min(dice.d20(), dice.d20())
    return dice.d20()


def simulate_smoking_bay_encounter(
    encounter_id: str,
    comp_id: str,
    level: int,
    regime: Regime,
    *,
    trials: int = 200,
    seed: int = 20261213,
) -> EncounterBalanceSummary:
    """Run deterministic seeded SRD 5.2 trials for one Smoking Bay encounter."""
    spec = SMOKING_BAY_ENCOUNTERS[encounter_id]
    party_specs = build_party_composition(comp_id, level)
    enemy_blocks = [resolve_smoking_bay_creature(eid) for eid in spec["enemies"]]
    underwater = bool(spec["underwater"]) and regime != "surface_deck"

    rng = random.Random(seed)
    dice = Dice(rng)

    wins = 0
    wipes = 0
    total_rounds = 0
    total_downed = 0

    for _ in range(trials):
        heroes = [
            {
                "spec": h,
                "hp": h.hp_max(),
                "hp_max": h.hp_max(),
                "breath": max_breath_rounds(h.con_score),
                "whelmed": False,
                "exh": 0,
                "heals": 3 if h.has_heal_or_ward else 0,
            }
            for h in party_specs
        ]
        enemies = [
            {
                "blk": b,
                "hp": int(b.hp * 0.85) if (regime == "pillar_weakened" and b.id in {"maelstrom_water_elemental", "crystalline_skeleton_colossus"}) else b.hp,
                "hp_max": b.hp,
                "recharge_ready": True,
                "frozen": False,
            }
            for b in enemy_blocks
        ]
        aura_bonus = max(
            (max(1, h.ability_mod("CHA")) for h in party_specs if h.has_paladin_aura),
            default=0,
        )
        pb = proficiency_bonus_for_level(level)

        for rnd in range(1, 25):
            total_rounds += 1
            # Party turn
            for hs in heroes:
                if hs["hp"] <= 0:
                    continue
                living_enemies = [e for e in enemies if e["hp"] > 0]
                if not living_enemies:
                    break
                target = living_enemies[0]
                hspec: HeroSpec = hs["spec"]

                # Emergency heal if ally is low
                if hs["heals"] > 0:
                    wounded = [a for a in heroes if 0 < a["hp"] <= a["hp_max"] * 0.45]
                    if wounded:
                        ally = min(wounded, key=lambda a: a["hp"])
                        ally["hp"] = min(ally["hp_max"], ally["hp"] + dice.roll(3, 8) + 10)
                        hs["heals"] -= 1

                # Impeded weapons check (SRD 5.2 p. 16)
                disadv = (
                    underwater
                    and not hspec.is_spell_damage
                    and regime == "unprepared_underwater"
                    and hspec.damage_type != "piercing"
                )
                if hs["whelmed"]:
                    disadv = True
                adv = regime == "pillar_weakened" and hspec.is_spell_damage
                atk_bonus = pb + hspec.ability_mod(hspec.attack_bonus_mod) + (1 if regime in {"prepared_underwater", "pillar_weakened"} else 0) - 2 * hs["exh"]

                for _ in range(hspec.attacks_per_action):
                    if target["hp"] <= 0:
                        living_enemies = [e for e in enemies if e["hp"] > 0]
                        if not living_enemies:
                            break
                        target = living_enemies[0]
                    roll = _d20(dice, adv=adv, disadv=disadv)
                    if roll == 1:
                        continue
                    crit = roll == 20
                    if crit or roll + atk_bonus >= target["blk"].armor_class:
                        dmg = dice.roll(hspec.dmg_dice * (2 if crit else 1), hspec.dmg_die) + hspec.dmg_flat_extra + hspec.ability_mod(hspec.attack_bonus_mod)
                        # Bludgeoning vulnerability on Crystalline Skeleton when prepared
                        if (
                            "bludgeoning" in target["blk"].damage_vulnerabilities
                            and (hspec.damage_type == "bludgeoning" or (regime in {"prepared_underwater", "pillar_weakened"} and hspec.has_cold_or_bludgeoning))
                        ):
                            dmg *= 2
                        # Underwater Fire resistance
                        if underwater_fire_resistance(underwater=underwater, damage_type=hspec.damage_type):
                            dmg //= 2
                        if hspec.damage_type in target["blk"].damage_resistances:
                            dmg //= 2
                        target["hp"] = max(0, target["hp"] - max(1, dmg))
                        if hspec.damage_type == "cold" and target["blk"].freeze_on_cold:
                            target["frozen"] = True

                # Breath / Whelm Suffocation tick (SRD 5.2 p. 189)
                if underwater and regime == "unprepared_underwater":
                    if hs["whelmed"] or hs["breath"] <= 0:
                        hs["exh"] = min(EXHAUSTION_DEATH_THRESHOLD, hs["exh"] + 1)
                        if hs["exh"] >= EXHAUSTION_DEATH_THRESHOLD:
                            hs["hp"] = 0
                    else:
                        hs["breath"] -= 1

            if all(e["hp"] <= 0 for e in enemies):
                wins += 1
                break

            # Enemy turn
            for es in enemies:
                if es["hp"] <= 0:
                    continue
                living_heroes = [h for h in heroes if h["hp"] > 0]
                if not living_heroes:
                    break
                blk = es["blk"]

                # Dragon Turtle Steam Breath (Recharge 5-6, p. 278) — bypasses underwater Fire Resistance!
                if blk.steam_breath is not None:
                    if not es["recharge_ready"] and dice.roll(1, 6) >= blk.steam_breath.recharge_min:
                        es["recharge_ready"] = True
                    if es["recharge_ready"]:
                        es["recharge_ready"] = False
                        raw_breath = dice.roll(blk.steam_breath.damage_dice, blk.steam_breath.damage_die)
                        for hs in living_heroes[:3]:
                            save = dice.d20() + hs["spec"].save_bonus("CON", aura_bonus=aura_bonus)
                            dmg = raw_breath // 2 if save >= blk.steam_breath.save_dc else raw_breath
                            if hs["spec"].has_native_fire_res:
                                dmg //= 2
                            hs["hp"] = max(0, hs["hp"] - dmg)
                        continue

                # Water Elemental Whelm (Recharge 4-6, p. 334)
                if blk.whelm is not None and not es["frozen"]:
                    if not es["recharge_ready"] and dice.roll(1, 6) >= blk.whelm.recharge_min:
                        es["recharge_ready"] = True
                    if es["recharge_ready"] and regime != "pillar_weakened":
                        es["recharge_ready"] = False
                        target_h = living_heroes[0]
                        save = dice.d20() + target_h["spec"].save_bonus("STR", aura_bonus=aura_bonus)
                        raw_w = dice.roll(blk.whelm.damage_dice, blk.whelm.damage_die) + blk.whelm.damage_flat
                        dmg = raw_w // 2 if save >= blk.whelm.save_dc else raw_w
                        target_h["hp"] = max(0, target_h["hp"] - dmg)
                        if save < blk.whelm.save_dc and regime == "unprepared_underwater":
                            target_h["whelmed"] = True
                        continue

                # Standard Multiattack
                es["frozen"] = False
                atk_ids = blk.multiattack or (blk.attacks[0].id,)
                for atk_id in atk_ids:
                    living_heroes = [h for h in heroes if h["hp"] > 0]
                    if not living_heroes:
                        break
                    target_h = living_heroes[0]
                    atk = next((a for a in blk.attacks if a.id == atk_id), blk.attacks[0])
                    adv = bool(blk.blood_frenzy and target_h["hp"] < target_h["hp_max"])
                    roll = _d20(dice, adv=adv)
                    if roll == 1:
                        continue
                    crit = roll == 20
                    if crit or roll + atk.bonus >= target_h["spec"].ac:
                        dmg = dice.roll(atk.dice * (2 if crit else 1), atk.die) + atk.modifier
                        if atk.rider is not None:
                            rider_dmg = dice.roll(atk.rider.dice * (2 if crit else 1), atk.rider.die) + atk.rider.flat
                            if (
                                atk.rider.damage_type == "fire"
                                and underwater_fire_resistance(
                                    underwater=underwater,
                                    damage_type="fire",
                                    bypass_underwater_fire_resistance=blk.bypasses_underwater_fire_resistance,
                                )
                            ):
                                rider_dmg //= 2
                            elif atk.rider.damage_type == "fire" and target_h["spec"].has_native_fire_res:
                                rider_dmg //= 2
                            dmg += rider_dmg
                        target_h["hp"] = max(0, target_h["hp"] - dmg)

            if all(h["hp"] <= 0 for h in heroes):
                wipes += 1
                break

        total_downed += sum(1 for h in heroes if h["hp"] <= 0)

    return EncounterBalanceSummary(
        encounter_id=encounter_id,
        comp_id=comp_id,
        level=level,
        regime=regime,
        trials=trials,
        party_win_rate=round(wins / trials, 4),
        party_wipe_rate=round(wipes / trials, 4),
        avg_rounds=round(total_rounds / trials, 2),
        avg_heroes_downed=round(total_downed / trials, 2),
    )


def run_smoking_bay_balance_suite(*, trials_per_cell: int = 100) -> list[EncounterBalanceSummary]:
    """Run the full Smoking Bay X2 balance matrix across 4 L8–L12 party compositions."""
    comps = ("canonical_quartet", "no_cleric_vanguard", "radiant_oath_druid", "arcane_diving_crew")
    matrix: tuple[tuple[str, int, Regime], ...] = (
        ("encounter.bmsb.0909_maelstrom", 9, "unprepared_underwater"),
        ("encounter.bmsb.0909_maelstrom", 9, "prepared_underwater"),
        ("encounter.bmsb.0909_maelstrom", 9, "pillar_weakened"),
        ("encounter.bmsb.1112_wreck", 9, "unprepared_underwater"),
        ("encounter.bmsb.1112_wreck", 9, "prepared_underwater"),
        ("encounter.bmsb.1816_lagoon", 8, "prepared_underwater"),
        ("encounter.bmsb.2618_ochre_ship", 9, "surface_deck"),
        ("encounter.bmsb.2416_azure_trial", 11, "prepared_underwater"),
        ("encounter.bmsb.2714_skeleton_partial", 10, "prepared_underwater"),
        ("encounter.bmsb.2714_skeleton_colossus", 11, "prepared_underwater"),
        ("encounter.bmsb.1914_dragon_turtle", 12, "prepared_underwater"),
    )
    results: list[EncounterBalanceSummary] = []
    for idx, (enc_id, lvl, regime) in enumerate(matrix):
        for c_idx, comp in enumerate(comps):
            results.append(
                simulate_smoking_bay_encounter(
                    enc_id,
                    comp,
                    lvl,
                    regime,
                    trials=trials_per_cell,
                    seed=20261213 + idx * 100 + c_idx,
                )
            )
    return results
