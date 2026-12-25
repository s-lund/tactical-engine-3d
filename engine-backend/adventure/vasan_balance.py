"""Deterministic X2 Encounter, Sabotage, Holmgang & Coastal Balance Harness for Vasan (L6–10).

Simulates seeded SRD 5.2 combat across 4 distinct L6–L10 party compositions
(Canonical Quartet, No-Cleric Vanguard, Radiant Oath, Coastal Skirmishers) across:
- ``2015`` Supply Cove Guards (1 Berserker + 4 Warrior Infantry, Pack Tactics + Bloodied Frenzy)
- ``2706`` Giant-Crab Hunting Shoals (1 Reef Crab Matriarch + 4 Giant Crabs, Claw Grapple)
- ``1406`` Egil Longhair's Beachhead (Unweakened rush vs 2015-sabotaged + warned fleet vanguard)
- ``2505`` Castle Taldane (King Ragnar Ftr9 drunken stupor vs Signet-rallied + Huscarls vs Holmgang)
- ``2509`` Gamla (Chief Yngvar Ftr12 Thingstead clash vs Honor Holmgang yield)
- ``2704`` Daretop (Hamdir Ftr7 + Berserkers faction skirmish)

Rules authority: ``rules/SRD_CC_v5.2.pdf`` exclusively (see repo-root ``NOTICE``).
Standalone module: zero edits to shared campaign/combat/visualizer files.
"""
from __future__ import annotations

from dataclasses import dataclass
import random
from typing import Literal

from adventure.progression import hit_die_for, hp_gain_for_level, proficiency_bonus_for_level
from srd.creatures_vasan import (
    berserker_bloodied_frenzy,
    check_holmgang_yield,
    compute_egil_raid_modifiers,
    resolve_giant_crab_claw_grapple,
    resolve_vasan_creature,
    resolve_vasan_parry,
    warrior_pack_tactics,
)
from srd.dice import Dice, ability_modifier
from srd.monsters import StatBlock

Regime = Literal[
    "unprepared_direct",
    "tactical_prepared",
    "holmgang_yield",
    "scouting_withdrawal",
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
    dmg_flat_extra: int = 0
    has_paladin_aura: bool = False
    has_heal_or_ward: bool = False
    is_champion_duelist: bool = False

    def hp_max(self) -> int:
        die = hit_die_for(self.class_kit, self.class_kit)
        con_mod = ability_modifier(self.con_score)
        l1 = max(1, die + con_mod)
        per_lvl = hp_gain_for_level(self.con_score, self.class_kit, self.class_kit)
        draconic_bonus = self.level if self.subclass == "draconic_sorcery" else 0
        return l1 + (self.level - 1) * per_lvl + draconic_bonus

    def ability_mod(self, ab: str) -> int:
        scores = {
            "STR": self.str_score,
            "DEX": self.dex_score,
            "CON": self.con_score,
            "INT": self.int_score,
            "WIS": self.wis_score,
            "CHA": self.cha_score,
        }
        return ability_modifier(scores[ab])

    def save_bonus(self, ab: str, *, aura_bonus: int = 0) -> int:
        pb = proficiency_bonus_for_level(self.level)
        prof = pb if ab in self.save_profs else 0
        return self.ability_mod(ab) + prof + aura_bonus


def build_party_composition(comp_id: str, level: int) -> list[HeroSpec]:
    """Build one of 4 standardized SRD 5.2 L6–L10 party compositions."""
    if level < 6 or level > 10:
        raise ValueError(f"Unsupported Vasan probe level: {level} (expected 6..10)")
    asi_bonus = 2 if level >= 8 else 0
    sneak_dice = (level + 1) // 2

    if comp_id == "canonical_quartet":
        return [
            HeroSpec(
                id="ada", name="Ada (Champion Fighter)", class_kit="fighter", subclass="champion",
                level=level, ac=19 if level >= 8 else 18, str_score=18 + asi_bonus, dex_score=14,
                con_score=16, int_score=10, wis_score=12, cha_score=10,
                save_profs=("STR", "CON"), attacks_per_action=2, attack_bonus_mod="STR",
                dmg_dice=1, dmg_die=8, dmg_flat_extra=3, is_champion_duelist=True,
            ),
            HeroSpec(
                id="ember", name="Ember (Draconic Sorcerer)", class_kit="sorcerer",
                subclass="draconic_sorcery", level=level, ac=15, str_score=8, dex_score=14,
                con_score=14, int_score=12, wis_score=10, cha_score=18 + asi_bonus,
                save_profs=("CON", "CHA"), attacks_per_action=1, attack_bonus_mod="CHA",
                dmg_dice=4 if level >= 8 else 3, dmg_die=8, dmg_flat_extra=4,
            ),
            HeroSpec(
                id="dawn", name="Dawn (Life Cleric)", class_kit="cleric", subclass="life_domain",
                level=level, ac=18, str_score=14, dex_score=10, con_score=14, int_score=10,
                wis_score=18 + asi_bonus, cha_score=12, save_profs=("WIS", "CHA"),
                attacks_per_action=1, attack_bonus_mod="WIS", dmg_dice=3, dmg_die=8,
                dmg_flat_extra=4 if level >= 7 else 0, has_heal_or_ward=True,
            ),
            HeroSpec(
                id="shade", name="Shade (Thief Rogue)", class_kit="rogue", subclass="thief",
                level=level, ac=16, str_score=10, dex_score=18 + asi_bonus, con_score=14,
                int_score=12, wis_score=12, cha_score=10, save_profs=("DEX", "INT"),
                attacks_per_action=1, attack_bonus_mod="DEX", dmg_dice=1 + sneak_dice,
                dmg_die=6, dmg_flat_extra=1,
            ),
        ]

    if comp_id == "no_cleric_vanguard":
        return [
            HeroSpec(
                id="tor", name="Tor (Berserker Barbarian)", class_kit="barbarian",
                subclass="berserker", level=level, ac=16, str_score=18 + asi_bonus, dex_score=14,
                con_score=16, int_score=8, wis_score=12, cha_score=10,
                save_profs=("STR", "CON"), attacks_per_action=2, attack_bonus_mod="STR",
                dmg_dice=1, dmg_die=12, dmg_flat_extra=5, is_champion_duelist=True,
            ),
            HeroSpec(
                id="lyra", name="Lyra (Evoker Wizard)", class_kit="wizard", subclass="evoker",
                level=level, ac=15, str_score=8, dex_score=14, con_score=14,
                int_score=18 + asi_bonus, wis_score=12, cha_score=10,
                save_profs=("INT", "WIS"), attacks_per_action=1, attack_bonus_mod="INT",
                dmg_dice=4, dmg_die=8, dmg_flat_extra=3,
            ),
            HeroSpec(
                id="kestrel", name="Kestrel (Hunter Ranger)", class_kit="ranger", subclass="hunter",
                level=level, ac=17, str_score=12, dex_score=18 + asi_bonus, con_score=14,
                int_score=10, wis_score=14, cha_score=10, save_profs=("STR", "DEX"),
                attacks_per_action=2, attack_bonus_mod="DEX", dmg_dice=1, dmg_die=8,
                dmg_flat_extra=4,
            ),
            HeroSpec(
                id="shen", name="Shen (Open Hand Monk)", class_kit="monk",
                subclass="warrior_of_the_open_hand", level=level, ac=18 if level >= 8 else 17,
                str_score=10, dex_score=18 + asi_bonus, con_score=14, int_score=10,
                wis_score=16, cha_score=10, save_profs=("STR", "DEX"),
                attacks_per_action=3, attack_bonus_mod="DEX", dmg_dice=1, dmg_die=8,
                dmg_flat_extra=1,
            ),
        ]

    if comp_id == "radiant_oath":
        return [
            HeroSpec(
                id="valen", name="Valen (Devotion Paladin)", class_kit="paladin",
                subclass="devotion", level=level, ac=19, str_score=18 + asi_bonus, dex_score=10,
                con_score=16, int_score=10, wis_score=12, cha_score=16,
                save_profs=("WIS", "CHA"), attacks_per_action=2, attack_bonus_mod="STR",
                dmg_dice=2, dmg_die=8, dmg_flat_extra=3, has_paladin_aura=True,
                has_heal_or_ward=True, is_champion_duelist=True,
            ),
            HeroSpec(
                id="mira", name="Mira (Lore Bard)", class_kit="bard", subclass="college_of_lore",
                level=level, ac=15, str_score=8, dex_score=14, con_score=14, int_score=12,
                wis_score=12, cha_score=18 + asi_bonus, save_profs=("DEX", "CHA"),
                attacks_per_action=1, attack_bonus_mod="CHA", dmg_dice=3, dmg_die=8,
                dmg_flat_extra=2, has_heal_or_ward=True,
            ),
            HeroSpec(
                id="vex", name="Vex (Fiend Warlock)", class_kit="warlock", subclass="fiend_patron",
                level=level, ac=15, str_score=8, dex_score=14, con_score=14, int_score=12,
                wis_score=10, cha_score=18 + asi_bonus, save_profs=("WIS", "CHA"),
                attacks_per_action=2, attack_bonus_mod="CHA", dmg_dice=1, dmg_die=10,
                dmg_flat_extra=4,
            ),
            HeroSpec(
                id="rowan", name="Rowan (Land Druid)", class_kit="druid",
                subclass="circle_of_the_land", level=level, ac=16, str_score=10, dex_score=14,
                con_score=14, int_score=12, wis_score=18 + asi_bonus, cha_score=10,
                save_profs=("INT", "WIS"), attacks_per_action=1, attack_bonus_mod="WIS",
                dmg_dice=3, dmg_die=8, dmg_flat_extra=2, has_heal_or_ward=True,
            ),
        ]

    if comp_id == "coastal_skirmishers":
        return [
            HeroSpec(
                id="bren", name="Bren (Champion Fighter)", class_kit="fighter", subclass="champion",
                level=level, ac=18, str_score=18 + asi_bonus, dex_score=14, con_score=16,
                int_score=10, wis_score=12, cha_score=10, save_profs=("STR", "CON"),
                attacks_per_action=2, attack_bonus_mod="STR", dmg_dice=1, dmg_die=10,
                dmg_flat_extra=2, is_champion_duelist=True,
            ),
            HeroSpec(
                id="finn", name="Finn (Thief Rogue)", class_kit="rogue", subclass="thief",
                level=level, ac=16, str_score=10, dex_score=18 + asi_bonus, con_score=14,
                int_score=12, wis_score=12, cha_score=10, save_profs=("DEX", "INT"),
                attacks_per_action=1, attack_bonus_mod="DEX", dmg_dice=1 + sneak_dice,
                dmg_die=6, dmg_flat_extra=1,
            ),
            HeroSpec(
                id="sola", name="Sola (Life Cleric)", class_kit="cleric", subclass="life_domain",
                level=level, ac=18, str_score=14, dex_score=10, con_score=14, int_score=10,
                wis_score=18 + asi_bonus, cha_score=12, save_profs=("WIS", "CHA"),
                attacks_per_action=1, attack_bonus_mod="WIS", dmg_dice=3, dmg_die=8,
                dmg_flat_extra=4 if level >= 7 else 0, has_heal_or_ward=True,
            ),
            HeroSpec(
                id="aryn", name="Aryn (Hunter Ranger)", class_kit="ranger", subclass="hunter",
                level=level, ac=17, str_score=12, dex_score=18 + asi_bonus, con_score=14,
                int_score=10, wis_score=14, cha_score=10, save_profs=("STR", "DEX"),
                attacks_per_action=2, attack_bonus_mod="DEX", dmg_dice=1, dmg_die=8,
                dmg_flat_extra=4,
            ),
        ]

    raise ValueError(f"Unknown party composition: {comp_id}")


PARTY_COMPOSITION_IDS: tuple[str, ...] = (
    "canonical_quartet",
    "no_cleric_vanguard",
    "radiant_oath",
    "coastal_skirmishers",
)


@dataclass(frozen=True)
class VasanEncounterSpec:
    id: str
    recommended_level: int
    enemies: tuple[str, ...]
    sabotage_enemies: tuple[str, ...] | None = None
    holmgang_duel_leader: str | None = None
    retreat_safe: bool = True


VASAN_ENCOUNTERS: dict[str, VasanEncounterSpec] = {
    "supply_cove_2015": VasanEncounterSpec(
        id="supply_cove_2015",
        recommended_level=6,
        enemies=("berserker", "warrior_infantry", "warrior_infantry", "warrior_infantry", "warrior_infantry"),
        sabotage_enemies=("warrior_infantry", "warrior_infantry", "warrior_infantry"),
    ),
    "crab_shoals_2706": VasanEncounterSpec(
        id="crab_shoals_2706",
        recommended_level=6,
        enemies=("reef_crab_matriarch", "giant_crab", "giant_crab", "giant_crab", "giant_crab"),
    ),
    "egil_beachhead_1406": VasanEncounterSpec(
        id="egil_beachhead_1406",
        recommended_level=7,
        enemies=("egil_longhair", "vasan_huscarl", "vasan_huscarl", "berserker", "berserker"),
        sabotage_enemies=("egil_longhair", "vasan_huscarl", "berserker"),
        holmgang_duel_leader="egil_longhair",
    ),
    "daretop_skirmish_2704": VasanEncounterSpec(
        id="daretop_skirmish_2704",
        recommended_level=8,
        enemies=("hamdir", "berserker", "berserker"),
        holmgang_duel_leader="hamdir",
    ),
    "taldane_ragnar_2505": VasanEncounterSpec(
        id="taldane_ragnar_2505",
        recommended_level=9,
        enemies=("king_ragnar", "vasan_huscarl", "vasan_huscarl"),
        sabotage_enemies=("king_ragnar", "vasan_huscarl"),
        holmgang_duel_leader="king_ragnar",
    ),
    "gamla_yngvar_2509": VasanEncounterSpec(
        id="gamla_yngvar_2509",
        recommended_level=10,
        enemies=("chief_yngvar", "vasan_huscarl", "vasan_huscarl", "berserker"),
        sabotage_enemies=("chief_yngvar", "vasan_huscarl"),
        holmgang_duel_leader="chief_yngvar",
    ),
}


@dataclass
class TrialMetrics:
    outcome: Literal["victory", "yield", "retreated", "tpk"]
    rounds: int
    downed_events: int
    grappled_turns: int
    frenzy_triggers: int
    party_hp_pct_remaining: float


def _roll_d20(dice: Dice, *, adv: bool = False, disadv: bool = False) -> tuple[int, bool]:
    if adv and not disadv:
        r = max(dice.d20(), dice.d20())
    elif disadv and not adv:
        r = min(dice.d20(), dice.d20())
    else:
        r = dice.d20()
    return r, r == 20


def simulate_vasan_trial(
    *,
    comp_id: str,
    level: int,
    encounter_id: str,
    regime: Regime,
    seed: int,
) -> TrialMetrics:
    """Run one seeded SRD 5.2 tactical/duel trial without downscaling stats."""
    spec = VASAN_ENCOUNTERS[encounter_id]
    rng = random.Random(seed)
    dice = Dice(rng)
    party = build_party_composition(comp_id, level)

    if regime == "holmgang_yield" and spec.holmgang_duel_leader:
        # In formal holmgang, the party's champion (plus flank support / healing aid in 4-on-leader honor circle,
        # or leader + 1 second vs full party in melee challenge) resolves until the leader yields at <=25% HP.
        enemy_ids = (spec.holmgang_duel_leader,)
    elif regime == "tactical_prepared" and encounter_id == "egil_beachhead_1406":
        prof = compute_egil_raid_modifiers(supply_guards_broken=True, provisions_burned=True, signal_warned=True)
        enemy_ids = ("egil_longhair",) + ("vasan_huscarl",) * prof.anchorage_huscarls + ("berserker",) * prof.vanguard_berserkers
    elif regime == "tactical_prepared" and spec.sabotage_enemies is not None:
        enemy_ids = spec.sabotage_enemies
    else:
        enemy_ids = spec.enemies

    hero_hp = {h.id: h.hp_max() for h in party}
    hero_max = {h.id: h.hp_max() for h in party}
    hero_grappled_by: dict[str, str | None] = {h.id: None for h in party}
    enemies: list[dict] = []
    for idx, eid in enumerate(enemy_ids):
        blk = resolve_vasan_creature(eid)
        enemies.append(
            {
                "uid": f"{eid}_{idx}",
                "block": blk,
                "hp": blk.hp,
                "hp_max": blk.hp,
                "reaction": True,
                "claws_held": [],
            }
        )

    aura_bonus = 3 if any(h.has_paladin_aura for h in party) else 0
    healer_slots = 4 if any(h.has_heal_or_ward for h in party) else 0
    downed_events = 0
    grappled_turns = 0
    frenzy_triggers = 0
    frenzy_seen: set[str] = set()

    for rnd in range(1, 25):
        living_heroes = [h for h in party if hero_hp[h.id] > 0]
        living_enemies = [e for e in enemies if e["hp"] > 0]
        if not living_heroes:
            return TrialMetrics("tpk", rnd - 1, downed_events, grappled_turns, frenzy_triggers, 0.0)
        if not living_enemies:
            pct = sum(hero_hp.values()) / max(1, sum(hero_max.values()))
            return TrialMetrics("victory", rnd - 1, downed_events, grappled_turns, frenzy_triggers, pct)

        if regime == "scouting_withdrawal" and spec.retreat_safe and rnd >= 2:
            total_pct = sum(hero_hp.values()) / max(1, sum(hero_max.values()))
            if rnd == 2 or total_pct < 0.65:
                return TrialMetrics("retreated", rnd, downed_events, grappled_turns, frenzy_triggers, total_pct)

        for e in enemies:
            e["reaction"] = True

        # Player turn
        if regime == "tactical_prepared" and healer_slots > 0:
            wounded = [h for h in party if 0 < hero_hp[h.id] < hero_max[h.id] * 0.55]
            if not wounded:
                downed = [h for h in party if hero_hp[h.id] == 0]
                if downed:
                    target_h = downed[0]
                    hero_hp[target_h.id] = min(hero_max[target_h.id], 12 + dice.roll(2, 4))
                    healer_slots -= 1
            else:
                target_h = min(wounded, key=lambda h: hero_hp[h.id])
                hero_hp[target_h.id] = min(hero_max[target_h.id], hero_hp[target_h.id] + 10 + dice.roll(2, 8))
                healer_slots -= 1

        for h in party:
            if hero_hp[h.id] <= 0:
                continue
            # Escape Crab grapple in tactical_prepared if held
            if hero_grappled_by[h.id] is not None:
                grappled_turns += 1
                if regime == "tactical_prepared":
                    dc = 14 if "matriarch" in str(hero_grappled_by[h.id]) else 11
                    chk, _ = _roll_d20(dice)
                    if chk + max(h.ability_mod("STR"), h.ability_mod("DEX")) >= dc:
                        holder_uid = hero_grappled_by[h.id]
                        hero_grappled_by[h.id] = None
                        for e in enemies:
                            if e["uid"] == holder_uid and h.id in e["claws_held"]:
                                e["claws_held"].remove(h.id)

            living_enemies = [e for e in enemies if e["hp"] > 0]
            if not living_enemies:
                break
            target_e = min(living_enemies, key=lambda e: e["hp"])
            pb = proficiency_bonus_for_level(h.level)
            atk_bonus = h.ability_mod(h.attack_bonus_mod) + pb
            adv = regime == "tactical_prepared" and h.class_kit == "rogue"

            for _ in range(h.attacks_per_action):
                if target_e["hp"] <= 0:
                    living_enemies = [e for e in enemies if e["hp"] > 0]
                    if not living_enemies:
                        break
                    target_e = min(living_enemies, key=lambda e: e["hp"])
                roll, crit = _roll_d20(dice, adv=adv)
                total = roll + atk_bonus
                parried, _, _ = resolve_vasan_parry(
                    target_e["block"],
                    attack_total=total,
                    base_ac=target_e["block"].armor_class,
                    is_melee_attack=True,
                    is_critical=crit,
                    reaction_available=target_e["reaction"],
                )
                if parried:
                    target_e["reaction"] = False
                    continue
                if crit or (roll != 1 and total >= target_e["block"].armor_class):
                    dmg = dice.roll(h.dmg_dice * (2 if crit else 1), h.dmg_die) + h.ability_mod(h.attack_bonus_mod) + h.dmg_flat_extra
                    target_e["hp"] = max(0, target_e["hp"] - max(1, dmg))
                    if target_e["hp"] == 0:
                        for hid, holder in list(hero_grappled_by.items()):
                            if holder == target_e["uid"]:
                                hero_grappled_by[hid] = None

                # Holmgang yield check immediately on leader strike
                if (
                    regime == "holmgang_yield"
                    and spec.holmgang_duel_leader
                    and target_e["block"].id == spec.holmgang_duel_leader
                ):
                    yld = check_holmgang_yield(
                        target_e["block"],
                        hp=target_e["hp"],
                        hp_max=target_e["hp_max"],
                        mode="holmgang",
                    )
                    if yld.yielded:
                        pct = sum(hero_hp.values()) / max(1, sum(hero_max.values()))
                        return TrialMetrics("yield", rnd, downed_events, grappled_turns, frenzy_triggers, pct)

        living_enemies = [e for e in enemies if e["hp"] > 0]
        if not living_enemies:
            pct = sum(hero_hp.values()) / max(1, sum(hero_max.values()))
            return TrialMetrics("victory", rnd, downed_events, grappled_turns, frenzy_triggers, pct)

        # Enemy turn
        living_count = len(living_enemies)
        for e in living_enemies:
            blk: StatBlock = e["block"]
            living_heroes = [h for h in party if hero_hp[h.id] > 0]
            if not living_heroes:
                break
            frenzied = berserker_bloodied_frenzy(blk, hp=e["hp"], hp_max=e["hp_max"])
            if frenzied and e["uid"] not in frenzy_seen:
                frenzy_seen.add(e["uid"])
                frenzy_triggers += 1
            pack = warrior_pack_tactics(blk, ally_within_5ft_non_incapacitated=(living_count > 1))
            adv = frenzied or pack
            atk_list = blk.multiattack if blk.multiattack else (blk.attacks[0].id,)
            atk_map = {a.id: a for a in blk.attacks}
            for atk_id in atk_list:
                living_heroes = [h for h in party if hero_hp[h.id] > 0]
                if not living_heroes:
                    break
                target_h = min(living_heroes, key=lambda h: h.ac) if regime == "unprepared_direct" else living_heroes[0]
                atk = atk_map[atk_id]
                roll, crit = _roll_d20(dice, adv=adv)
                if crit or (roll != 1 and roll + atk.bonus >= target_h.ac):
                    dmg = dice.roll(atk.dice * (2 if crit else 1), atk.die) + atk.modifier
                    if atk.rider is not None:
                        dmg += dice.roll(atk.rider.dice * (2 if crit else 1), atk.rider.die) + atk.rider.flat
                    hero_hp[target_h.id] = max(0, hero_hp[target_h.id] - max(1, dmg))
                    if hero_hp[target_h.id] == 0:
                        downed_events += 1
                    elif getattr(blk, "claw_grapple", None) is not None:
                        grab = resolve_giant_crab_claw_grapple(
                            blk,
                            target_size="medium",
                            currently_grappled_ids=e["claws_held"],
                            target_id=target_h.id,
                        )
                        if grab.grappled and target_h.id not in e["claws_held"]:
                            e["claws_held"].append(target_h.id)
                            hero_grappled_by[target_h.id] = e["uid"]

    pct = sum(hero_hp.values()) / max(1, sum(hero_max.values()))
    return TrialMetrics("retreated" if regime == "scouting_withdrawal" else "tpk", 24, downed_events, grappled_turns, frenzy_triggers, pct)


@dataclass(frozen=True)
class ScenarioSummary:
    encounter_id: str
    comp_id: str
    level: int
    regime: Regime
    trials: int
    victory_rate: float
    yield_rate: float
    retreat_rate: float
    tpk_rate: float
    mean_rounds: float
    mean_downed_events: float
    mean_grappled_turns: float
    mean_frenzy_triggers: float
    mean_hp_pct_remaining: float


def run_vasan_balance_matrix(
    *,
    seeds: int = 80,
    levels_by_encounter: dict[str, int] | None = None,
) -> list[ScenarioSummary]:
    """Run deterministic Monte Carlo X2 sweeps across all 4 party comps and tactical regimes."""
    default_levels = {eid: spec.recommended_level for eid, spec in VASAN_ENCOUNTERS.items()}
    if levels_by_encounter:
        default_levels.update(levels_by_encounter)

    summaries: list[ScenarioSummary] = []
    for e_idx, (eid, spec) in enumerate(VASAN_ENCOUNTERS.items()):
        lvl = default_levels[eid]
        for c_idx, comp_id in enumerate(PARTY_COMPOSITION_IDS):
            regimes: tuple[Regime, ...] = (
                ("unprepared_direct", "tactical_prepared", "holmgang_yield", "scouting_withdrawal")
                if spec.holmgang_duel_leader
                else ("unprepared_direct", "tactical_prepared", "scouting_withdrawal")
            )
            for r_idx, regime in enumerate(regimes):
                rows = [
                    simulate_vasan_trial(
                        comp_id=comp_id,
                        level=lvl,
                        encounter_id=eid,
                        regime=regime,
                        seed=10_000 + e_idx * 100_000 + c_idx * 10_000 + r_idx * 1_000 + s,
                    )
                    for s in range(seeds)
                ]
                n = float(len(rows))
                summaries.append(
                    ScenarioSummary(
                        encounter_id=eid,
                        comp_id=comp_id,
                        level=lvl,
                        regime=regime,
                        trials=len(rows),
                        victory_rate=sum(1 for r in rows if r.outcome == "victory") / n,
                        yield_rate=sum(1 for r in rows if r.outcome == "yield") / n,
                        retreat_rate=sum(1 for r in rows if r.outcome == "retreated") / n,
                        tpk_rate=sum(1 for r in rows if r.outcome == "tpk") / n,
                        mean_rounds=sum(r.rounds for r in rows) / n,
                        mean_downed_events=sum(r.downed_events for r in rows) / n,
                        mean_grappled_turns=sum(r.grappled_turns for r in rows) / n,
                        mean_frenzy_triggers=sum(r.frenzy_triggers for r in rows) / n,
                        mean_hp_pct_remaining=sum(r.party_hp_pct_remaining for r in rows) / n,
                    )
                )
    return summaries
