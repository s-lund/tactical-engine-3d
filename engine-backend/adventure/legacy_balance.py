"""Deterministic X2 Life Drain, Retreat & Recovery Balance Harness for Blackmarsh — Atacyl's Legacy.

Simulates seeded SRD 5.2 combat across 4 distinct L5–L8 party compositions (including two
no-Cleric rosters — one with a Ranger, one with zero Clerics and zero Paladins) against
Slice 1 encounters (0918 Darkheart's Conclave & 1214 Coven) to measure:
- Victory rate, ordered-retreat rate, defeat rate, and round length
- Hit Point maximum reduction (mean total & worst single hero)
- Deaths via ``hp_max == 0`` vs. normal SRD 5.2 death saving throws (p. 17)
- ``Create Specter`` trigger rate (SRD 5.2 p. 340)
- Real SRD 5.2 Concentration saves on ``Aura of Life`` (DC max(10, dmg // 2))
- Strict SRD 5.2 Spell Scroll class-list legality (``srd/c5_scrolls.py``, pp. 241–242):
  ``Daylight`` (Cleric/Druid/Paladin/Ranger/Sorcerer, p. 122), ``Death Ward`` &
  ``Aura of Life`` (Cleric/Paladin, pp. 111, 122), ``Sunbeam`` (Cleric/Druid/Sorcerer/Wizard,
  pp. 166–167), ``Greater Restoration`` (Bard/Cleric/Druid/Paladin/Ranger, p. 137),
  ``Revivify`` (Cleric/Druid/Paladin/Ranger, p. 159), and ``Dispel Magic`` (p. 124).
- Non-Cleric / non-Paladin counter-play via 0918 skylight sun-shutters, Wizard ``Sunbeam``
  scrolls, 1214 Coven alliance ward boon, and Castle Blackmarsh paid restoration / Long Rest.

Rules authority: ``rules/SRD_CC_v5.2.pdf`` exclusively (see repo-root ``NOTICE``).
Standalone module: makes zero edits to shared campaign/visualizer files.
"""
from __future__ import annotations

from dataclasses import dataclass
import random
from typing import Literal

from adventure.progression import hit_die_for, hp_gain_for_level, proficiency_bonus_for_level
from srd.creatures_legacy import (
    check_commanders_order,
    check_create_specter,
    resolve_legacy_creature,
    resolve_life_drain,
    resolve_parry,
    sunlight_sensitivity_disadvantage,
    SunlightZone,
)
from srd.dice import Dice, ability_modifier
from srd.monsters import StatBlock
from srd.spell_access import SPELLS

Regime = Literal[
    "scouting_retreat",
    "unprepared_rush",
    "prepared_temple_only",
    "prepared_with_coven",
]


def scroll_legal_for_class(class_kit: str, spell_id: str) -> bool:
    """Strict SRD 5.2 Spell Scroll class-list check (pp. 241–242)."""
    info = SPELLS.get(spell_id)
    if info is None:
        return False
    return class_kit in info.get("classes", ())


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
    primary_damage_type: str
    attacks_per_action: int
    attack_bonus_mod: str  # 'STR', 'DEX', 'INT', 'WIS', 'CHA'
    dmg_dice: int
    dmg_die: int
    dmg_flat_extra: int = 0
    magical_strikes: bool = False
    has_turn_sear: bool = False
    has_paladin_aura: bool = False
    has_smite: bool = False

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

    def save_bonus(self, ab: str, *, paladin_aura_bonus: int = 0) -> int:
        pb = proficiency_bonus_for_level(self.level)
        prof = pb if ab in self.save_profs else 0
        return self.ability_mod(ab) + prof + paladin_aura_bonus

    def can_cast_or_scroll(self, spell_id: str) -> bool:
        return scroll_legal_for_class(self.class_kit, spell_id)

    def has_native_slot_for(self, spell_level: int) -> bool:
        full_casters = {"bard", "cleric", "druid", "sorcerer", "wizard"}
        half_casters = {"paladin", "ranger"}
        if self.class_kit in full_casters:
            return self.level >= (2 * spell_level - 1)
        if self.class_kit in half_casters:
            return self.level >= (4 * spell_level - 3)
        if self.class_kit == "warlock":
            return self.level >= (2 * spell_level - 1) and spell_level <= 5
        return False


def build_party_composition(comp_id: str, level: int) -> list[HeroSpec]:
    """Build one of 4 standardized SRD 5.2 L5–L8 party compositions."""
    if level < 5 or level > 8:
        raise ValueError(f"Unsupported balance probe level: {level} (expected 5..8)")
    asi_bonus = 2 if level >= 8 else 0
    sneak_dice = (level + 1) // 2

    if comp_id == "canonical_quartet":
        return [
            HeroSpec(
                id="ada", name="Ada (Champion Fighter)", class_kit="fighter", subclass="champion",
                level=level, ac=18, str_score=18 + asi_bonus, dex_score=14, con_score=16,
                int_score=10, wis_score=12, cha_score=10, save_profs=("STR", "CON"),
                primary_damage_type="slashing", attacks_per_action=2, attack_bonus_mod="STR",
                dmg_dice=1, dmg_die=8, dmg_flat_extra=2, magical_strikes=(level >= 6),
            ),
            HeroSpec(
                id="ember", name="Ember (Draconic Sorcerer)", class_kit="sorcerer",
                subclass="draconic_sorcery", level=level, ac=15, str_score=8, dex_score=14,
                con_score=14, int_score=12, wis_score=10, cha_score=18 + asi_bonus,
                save_profs=("CON", "CHA"), primary_damage_type="fire", attacks_per_action=1,
                attack_bonus_mod="CHA", dmg_dice=3, dmg_die=8, dmg_flat_extra=4,
                magical_strikes=True,
            ),
            HeroSpec(
                id="dawn", name="Dawn (Life Cleric)", class_kit="cleric", subclass="life_domain",
                level=level, ac=18, str_score=14, dex_score=10, con_score=14, int_score=10,
                wis_score=18 + asi_bonus, cha_score=12, save_profs=("WIS", "CHA"),
                primary_damage_type="radiant", attacks_per_action=1, attack_bonus_mod="WIS",
                dmg_dice=3, dmg_die=8, dmg_flat_extra=0, magical_strikes=True,
                has_turn_sear=True,
            ),
            HeroSpec(
                id="shade", name="Shade (Thief Rogue)", class_kit="rogue", subclass="thief",
                level=level, ac=16, str_score=10, dex_score=18 + asi_bonus, con_score=14,
                int_score=12, wis_score=12, cha_score=10, save_profs=("DEX", "INT"),
                primary_damage_type="piercing", attacks_per_action=1, attack_bonus_mod="DEX",
                dmg_dice=1 + sneak_dice, dmg_die=6, dmg_flat_extra=0,
                magical_strikes=(level >= 6),
            ),
        ]

    if comp_id == "no_cleric_vanguard":
        return [
            HeroSpec(
                id="tor", name="Tor (Berserker Barbarian)", class_kit="barbarian",
                subclass="berserker", level=level, ac=16, str_score=18 + asi_bonus, dex_score=14,
                con_score=16, int_score=8, wis_score=12, cha_score=10, save_profs=("STR", "CON"),
                primary_damage_type="slashing", attacks_per_action=2, attack_bonus_mod="STR",
                dmg_dice=1, dmg_die=12, dmg_flat_extra=4, magical_strikes=(level >= 6),
            ),
            HeroSpec(
                id="lyra", name="Lyra (Evoker Wizard)", class_kit="wizard", subclass="evoker",
                level=level, ac=15, str_score=8, dex_score=14, con_score=14,
                int_score=18 + asi_bonus, wis_score=12, cha_score=10, save_profs=("INT", "WIS"),
                primary_damage_type="force", attacks_per_action=1, attack_bonus_mod="INT",
                dmg_dice=4, dmg_die=8, dmg_flat_extra=2, magical_strikes=True,
            ),
            HeroSpec(
                id="kestrel", name="Kestrel (Hunter Ranger)", class_kit="ranger", subclass="hunter",
                level=level, ac=17, str_score=12, dex_score=18 + asi_bonus, con_score=14,
                int_score=10, wis_score=14, cha_score=10, save_profs=("STR", "DEX"),
                primary_damage_type="piercing", attacks_per_action=2, attack_bonus_mod="DEX",
                dmg_dice=1, dmg_die=8, dmg_flat_extra=4, magical_strikes=(level >= 6),
            ),
            HeroSpec(
                id="shen", name="Shen (Open Hand Monk)", class_kit="monk",
                subclass="warrior_of_the_open_hand", level=level, ac=17, str_score=10,
                dex_score=18 + asi_bonus, con_score=14, int_score=10, wis_score=16, cha_score=10,
                save_profs=("STR", "DEX"),
                # SRD 5.2 Monk L6 Empowered Strikes deals Force damage (bypasses Wraith B/P/S resist)
                primary_damage_type="force" if level >= 6 else "bludgeoning",
                attacks_per_action=3, attack_bonus_mod="DEX", dmg_dice=1, dmg_die=8,
                dmg_flat_extra=0, magical_strikes=(level >= 6),
            ),
        ]

    if comp_id == "radiant_oath":
        return [
            HeroSpec(
                id="valen", name="Valen (Devotion Paladin)", class_kit="paladin",
                subclass="devotion", level=level, ac=19, str_score=18 + asi_bonus, dex_score=10,
                con_score=16, int_score=10, wis_score=12, cha_score=16,
                save_profs=("WIS", "CHA"), primary_damage_type="radiant", attacks_per_action=2,
                attack_bonus_mod="STR", dmg_dice=1, dmg_die=8, dmg_flat_extra=3,
                magical_strikes=True, has_paladin_aura=(level >= 6), has_smite=True,
            ),
            HeroSpec(
                id="mira", name="Mira (Lore Bard)", class_kit="bard", subclass="college_of_lore",
                level=level, ac=15, str_score=8, dex_score=14, con_score=14, int_score=12,
                wis_score=12, cha_score=18 + asi_bonus, save_profs=("DEX", "CHA"),
                primary_damage_type="psychic", attacks_per_action=1, attack_bonus_mod="CHA",
                dmg_dice=3, dmg_die=8, dmg_flat_extra=2, magical_strikes=True,
            ),
            HeroSpec(
                id="vex", name="Vex (Fiend Warlock)", class_kit="warlock", subclass="fiend_patron",
                level=level, ac=15, str_score=8, dex_score=14, con_score=14, int_score=12,
                wis_score=10, cha_score=18 + asi_bonus, save_profs=("WIS", "CHA"),
                primary_damage_type="force", attacks_per_action=2, attack_bonus_mod="CHA",
                dmg_dice=1, dmg_die=10, dmg_flat_extra=3, magical_strikes=True,
            ),
            HeroSpec(
                id="bram", name="Bram (Land Druid)", class_kit="druid",
                subclass="circle_of_the_land", level=level, ac=16, str_score=10, dex_score=14,
                con_score=14, int_score=12, wis_score=18 + asi_bonus, cha_score=10,
                save_profs=("INT", "WIS"), primary_damage_type="radiant", attacks_per_action=1,
                attack_bonus_mod="WIS", dmg_dice=3, dmg_die=8, dmg_flat_extra=2,
                magical_strikes=True,
            ),
        ]

    if comp_id == "arcane_skirmishers":
        # Zero Cleric AND zero Paladin — legally cannot cast Cleric/Paladin Aura of Life or Death Ward scrolls!
        # Relies on Wizard Sunbeam scroll, 0918 skylight sun-shutter, Bard Dispel/Greater Restoration, or 1214 Coven ward.
        return [
            HeroSpec(
                id="garret", name="Garret (Champion Fighter)", class_kit="fighter",
                subclass="champion", level=level, ac=18, str_score=18 + asi_bonus, dex_score=14,
                con_score=16, int_score=10, wis_score=12, cha_score=10, save_profs=("STR", "CON"),
                primary_damage_type="slashing", attacks_per_action=2, attack_bonus_mod="STR",
                dmg_dice=1, dmg_die=8, dmg_flat_extra=2, magical_strikes=(level >= 6),
            ),
            HeroSpec(
                id="sable", name="Sable (Evoker Wizard)", class_kit="wizard", subclass="evoker",
                level=level, ac=15, str_score=8, dex_score=14, con_score=14,
                int_score=18 + asi_bonus, wis_score=12, cha_score=10, save_profs=("INT", "WIS"),
                primary_damage_type="force", attacks_per_action=1, attack_bonus_mod="INT",
                dmg_dice=4, dmg_die=8, dmg_flat_extra=3, magical_strikes=True,
            ),
            HeroSpec(
                id="pip", name="Pip (Lore Bard)", class_kit="bard", subclass="college_of_lore",
                level=level, ac=15, str_score=10, dex_score=14, con_score=14, int_score=12,
                wis_score=12, cha_score=18 + asi_bonus, save_profs=("DEX", "CHA"),
                primary_damage_type="psychic", attacks_per_action=1, attack_bonus_mod="CHA",
                dmg_dice=3, dmg_die=8, dmg_flat_extra=2, magical_strikes=True,
            ),
            HeroSpec(
                id="cora", name="Cora (Thief Rogue)", class_kit="rogue", subclass="thief",
                level=level, ac=16, str_score=10, dex_score=18 + asi_bonus, con_score=14,
                int_score=12, wis_score=12, cha_score=10, save_profs=("DEX", "INT"),
                primary_damage_type="piercing", attacks_per_action=1, attack_bonus_mod="DEX",
                dmg_dice=1 + sneak_dice, dmg_die=6, dmg_flat_extra=0,
                magical_strikes=(level >= 6),
            ),
        ]

    raise ValueError(f"Unknown party composition: {comp_id}")


SLICE1_ENCOUNTERS: dict[str, tuple[str, ...]] = {
    "gatehouse": ("wight", "specter", "skeleton", "skeleton", "skeleton", "skeleton", "zombie", "zombie"),
    "scriptorium": ("wraith", "specter", "specter", "skeleton", "skeleton"),
    "barracks": ("wraith", "wight", "wight"),
    "darkheart_sanctum": ("darkheart_wraith", "wight", "specter", "specter"),
    "coven_shrine_hostile": ("coven_warlock", "cultist_fanatic", "cultist_fanatic"),
}


def encounter_srd_xp(encounter_id: str) -> int:
    return sum(resolve_legacy_creature(cid).xp for cid in SLICE1_ENCOUNTERS[encounter_id])


@dataclass
class _SimHero:
    spec: HeroSpec
    hp: int
    hp_max: int
    hp_max_reduction: int = 0
    dead: bool = False
    death_round: int | None = None
    death_from_max_zero: bool = False
    death_successes: int = 0
    death_failures: int = 0
    stable: bool = False
    raised_as_specter: bool = False
    death_ward_active: bool = False
    heals_left: int = 2
    smite_slots: int = 0
    turn_uses: int = 0
    revivify_left: int = 0
    dispel_left: int = 0
    sunbeam_left: int = 0
    pos: tuple[int, int] = (7, 12)


@dataclass
class _SimEnemy:
    uid: str
    block: StatBlock
    hp: int
    hp_max: int
    turned_rounds: int = 0
    controlled_specters: int = 0
    reaction_available: bool = True
    pos: tuple[int, int] = (7, 5)
    coven_ward_active: bool = False


@dataclass(frozen=True)
class TrialResult:
    outcome: Literal["victory", "retreated", "defeat"]
    rounds: int
    heroes_dead: int
    deaths_from_hp_max_zero: int
    deaths_from_death_saves: int
    specters_created: int
    total_hp_max_reduction: int
    max_single_hero_drain: int
    greater_restorations_needed: int
    sunlight_active: bool
    aura_of_life_used: bool
    aura_concentration_breaks: int
    death_ward_saves: int


@dataclass(frozen=True)
class BalanceSummary:
    encounter_id: str
    comp_id: str
    level: int
    regime: Regime
    trials: int
    victory_rate: float
    retreat_rate: float
    defeat_rate: float
    mean_rounds: float
    any_death_rate: float
    hp_max_zero_death_rate: float
    normal_death_rate: float
    create_specter_rate: float
    mean_total_drain: float
    max_single_hero_drain: int
    mean_greater_restorations_needed: float
    aura_of_life_rate: float
    aura_break_rate: float
    sunlight_rate: float


def _roll_d20(dice: Dice, *, advantage: bool = False, disadvantage: bool = False) -> int:
    if advantage and not disadvantage:
        return max(dice.d20(), dice.d20())
    if disadvantage and not advantage:
        return min(dice.d20(), dice.d20())
    return dice.d20()


def simulate_encounter_trial(
    encounter_id: str,
    comp_id: str,
    level: int,
    regime: Regime,
    seed: int,
    *,
    skylight_opened: bool = False,
) -> TrialResult:
    """Run one deterministic seeded encounter trial enforcing strict SRD 5.2 rules."""
    rng = random.Random(seed)
    dice = Dice(rng)
    specs = build_party_composition(comp_id, level)
    is_prepared = regime in {"prepared_temple_only", "prepared_with_coven"}
    coven_ally_boon = regime == "prepared_with_coven"

    heroes: list[_SimHero] = []
    for idx, sp in enumerate(specs):
        hmax = sp.hp_max()
        can_revivify = sp.can_cast_or_scroll("revivify") and (sp.has_native_slot_for(3) or is_prepared)
        can_dispel = sp.can_cast_or_scroll("dispel_magic") and sp.has_native_slot_for(3)
        # Temple carries 1 Very Rare Sunbeam scroll for high-level/non-Cleric casters (Wizard/Sorcerer/Druid/Cleric)
        can_sunbeam = is_prepared and sp.can_cast_or_scroll("sunbeam") and (
            sp.has_native_slot_for(6)
            or (level >= 6 and encounter_id == "darkheart_sanctum" and sp.class_kit == "wizard")
        )
        heroes.append(
            _SimHero(
                spec=sp,
                hp=hmax,
                hp_max=hmax,
                heals_left=3 if sp.class_kit in {"cleric", "druid", "bard", "paladin"} else 1,
                smite_slots=3 if sp.has_smite else 0,
                turn_uses=2 if sp.has_turn_sear else 0,
                revivify_left=1 if can_revivify else 0,
                dispel_left=1 if can_dispel else 0,
                sunbeam_left=1 if can_sunbeam else 0,
                pos=(5 + idx * 2, 11),
            )
        )

    enemies: list[_SimEnemy] = []
    for idx, cid in enumerate(SLICE1_ENCOUNTERS[encounter_id]):
        blk = resolve_legacy_creature(cid)
        enemies.append(
            _SimEnemy(
                uid=f"{cid}_{idx}",
                block=blk,
                hp=blk.hp,
                hp_max=blk.hp,
                pos=(4 + (idx % 5) * 2, 5 + (idx // 5)),
                coven_ward_active=(cid == "coven_warlock"),
            )
        )

    sunlight_zones: list[SunlightZone] = []
    aura_of_life_caster_id: str | None = None
    coven_ward_active = False
    aura_concentration_breaks = 0
    death_ward_saves = 0

    if skylight_opened and encounter_id in {"gatehouse", "scriptorium", "darkheart_sanctum"}:
        sunlight_zones.append(SunlightZone(center=(7, 7), radius_feet=40, source_spell="exterior_daylight"))

    if is_prepared:
        # 1. Daylight (L3, p. 122): legal ONLY if a hero has Daylight on their class spell list!
        daylight_caster = next((h for h in heroes if h.spec.can_cast_or_scroll("daylight")), None)
        if daylight_caster is not None:
            # Native L3 slot (Cleric/Druid/Sorcerer at L5+) or Temple Uncommon L3 Scroll (Paladin/Ranger at L5+, DC 13 check)
            if daylight_caster.spec.has_native_slot_for(3):
                sunlight_zones.append(SunlightZone(center=(7, 7), radius_feet=60, source_spell="daylight"))
            else:
                # SRD p. 241 higher-level scroll spellcasting ability check: DC 10 + 3 = 13
                mod = daylight_caster.spec.ability_mod(
                    "CHA" if daylight_caster.spec.class_kit == "paladin" else "WIS"
                )
                if dice.d20() + mod >= 13:
                    sunlight_zones.append(SunlightZone(center=(7, 7), radius_feet=60, source_spell="daylight"))

        # 2. Death Ward (L4, p. 122): legal ONLY for Cleric/Paladin (native at Cleric L7+ or Temple Scroll)
        dw_caster = next((h for h in heroes if h.spec.can_cast_or_scroll("death_ward")), None)
        if dw_caster is not None:
            ward_targets = sorted(heroes, key=lambda h: h.hp_max)
            if dw_caster.spec.has_native_slot_for(4):
                for wt in ward_targets[:2]:
                    wt.death_ward_active = True
            else:
                # L4 Scroll check DC 14 (Cleric L5–6 or Paladin L5–8)
                mod = dw_caster.spec.ability_mod(
                    "WIS" if dw_caster.spec.class_kit == "cleric" else "CHA"
                )
                if dice.d20() + mod >= 14:
                    ward_targets[0].death_ward_active = True

        # 3. Aura of Life (L4, p. 111): legal ONLY for Cleric/Paladin (native at Cleric L7+ or Temple Scroll DC 14)
        aol_caster = next((h for h in heroes if h.spec.can_cast_or_scroll("aura_of_life")), None)
        if aol_caster is not None and encounter_id in {"scriptorium", "barracks", "darkheart_sanctum"}:
            if aol_caster.spec.has_native_slot_for(4):
                aura_of_life_caster_id = aol_caster.spec.id
            else:
                mod = aol_caster.spec.ability_mod(
                    "WIS" if aol_caster.spec.class_kit == "cleric" else "CHA"
                )
                if dice.d20() + mod >= 14:
                    aura_of_life_caster_id = aol_caster.spec.id

        # 4. 1214 Coven Alliance Ward Boon (authored Q1/Q3 reward for no-Cleric / allied parties):
        # Elder Maren's marsh-ward charm shields the party against max-HP drain for the sanctum assault
        # (and gives 1 daylight flare / skylight intel) without violating SRD Spell Scroll class lists!
        if coven_ally_boon and encounter_id in {"scriptorium", "barracks", "darkheart_sanctum"}:
            coven_ward_active = True
            if not sunlight_zones:
                # Coven intel tells the party how to release the rusted iron skylight/oculus shutters!
                sunlight_zones.append(SunlightZone(center=(7, 7), radius_feet=45, source_spell="exterior_daylight"))

    if regime == "scouting_retreat":
        daylight_caster = next(
            (h for h in heroes if h.spec.can_cast_or_scroll("daylight") and h.spec.has_native_slot_for(3)),
            None,
        )
        if daylight_caster is not None:
            sunlight_zones.append(SunlightZone(center=(7, 10), radius_feet=60, source_spell="daylight"))

    paladin_aura_owner = next((h for h in heroes if h.spec.has_paladin_aura), None)

    def _paladin_bonus() -> int:
        if paladin_aura_owner is None or paladin_aura_owner.dead or paladin_aura_owner.hp <= 0:
            return 0
        return max(1, paladin_aura_owner.spec.ability_mod("CHA"))

    def _aura_of_life_active() -> bool:
        if coven_ward_active:
            return True
        if aura_of_life_caster_id is None:
            return False
        caster = next((h for h in heroes if h.spec.id == aura_of_life_caster_id), None)
        return caster is not None and not caster.dead and caster.hp > 0

    def _check_concentration(h_target: _SimHero, damage_taken: int) -> None:
        nonlocal aura_of_life_caster_id, aura_concentration_breaks
        if damage_taken <= 0 or h_target.spec.id != aura_of_life_caster_id:
            return
        if h_target.dead or h_target.hp <= 0:
            aura_of_life_caster_id = None
            aura_concentration_breaks += 1
            return
        dc = max(10, damage_taken // 2)
        con_roll = dice.d20() + h_target.spec.save_bonus("CON", paladin_aura_bonus=_paladin_bonus())
        if con_roll < dc:
            aura_of_life_caster_id = None
            aura_concentration_breaks += 1

    specters_created = 0
    max_rounds = 25
    outcome: Literal["victory", "retreated", "defeat"] = "defeat"
    rounds_played = 0
    aura_was_used = (aura_of_life_caster_id is not None) or coven_ward_active

    for rnd in range(1, max_rounds + 1):
        rounds_played = rnd
        for e in enemies:
            e.reaction_available = True

        # Aura of Life start-of-turn recovery (p. 111)
        if _aura_of_life_active():
            for h in heroes:
                if not h.dead and h.hp <= 0 and h.hp_max > 0:
                    h.hp = 1
                    h.death_successes = 0
                    h.death_failures = 0
                    h.stable = False

        living_enemies = [e for e in enemies if e.hp > 0]
        if not living_enemies:
            outcome = "victory"
            break

        # Ordered scouting withdrawal on round 2 back to sunlit Bluff Overlook
        if regime == "scouting_retreat" and rnd >= 2:
            if any(not h.dead and h.hp > 0 for h in heroes):
                outcome = "retreated"
                break

        # --- HERO TURNS ---
        for h in heroes:
            if h.dead:
                continue
            if h.hp <= 0:
                # SRD 5.2 Death Saving Throw (p. 17)
                if not h.stable:
                    ds = dice.d20()
                    if ds == 20:
                        h.hp = 1
                        h.death_successes = 0
                        h.death_failures = 0
                    elif ds == 1:
                        h.death_failures += 2
                    elif ds >= 10:
                        h.death_successes += 1
                    else:
                        h.death_failures += 1
                    if h.death_failures >= 3:
                        h.dead = True
                        h.death_round = rnd
                    elif h.death_successes >= 3:
                        h.stable = True
                continue

            living_enemies = [e for e in enemies if e.hp > 0]
            if not living_enemies:
                break

            # Revivify downed dead ally (only if hp_max > 0 & within 1 minute & not yet raised as Specter!)
            if is_prepared and h.revivify_left > 0:
                revivable = [
                    ally for ally in heroes
                    if ally.dead and not ally.death_from_max_zero and not ally.raised_as_specter
                    and ally.death_round is not None and (rnd - ally.death_round) <= 10
                ]
                if revivable:
                    t = revivable[0]
                    t.dead = False
                    t.hp = 1
                    t.death_successes = 0
                    t.death_failures = 0
                    h.revivify_left -= 1
                    continue

            # Prepared Turn Undead + Sear Undead on Round 1 (Life Cleric L5+, SRD p. 37)
            if (
                is_prepared
                and h.turn_uses > 0
                and rnd == 1
                and any(e.block.creature_type == "undead" for e in living_enemies)
            ):
                h.turn_uses -= 1
                dc = 8 + proficiency_bonus_for_level(h.spec.level) + h.spec.ability_mod("WIS")
                wis_mod = max(1, h.spec.ability_mod("WIS"))
                sear_dmg = dice.roll(wis_mod, 8)
                for e in living_enemies:
                    if e.block.creature_type != "undead":
                        continue
                    save_roll = dice.d20() + e.block.saves.get("WIS", 0)
                    if save_roll < dc:
                        e.hp = max(0, e.hp - sear_dmg)
                        if "frightened" not in e.block.condition_immunities:
                            e.turned_rounds = 3
                continue

            # Prepared Dispel Magic vs Coven Warlock ward (p. 124)
            if is_prepared and h.dispel_left > 0:
                warded = [e for e in living_enemies if e.coven_ward_active]
                if warded:
                    warded[0].coven_ward_active = False
                    h.dispel_left -= 1
                    continue

            # Emergency heal if ally unconscious
            downed = [a for a in heroes if not a.dead and a.hp <= 0 and a.hp_max > 0]
            if downed and h.heals_left > 0 and regime != "unprepared_rush":
                target_ally = downed[0]
                heal_amt = dice.roll(2, 8) + 4
                target_ally.hp = min(target_ally.hp_max, target_ally.hp + heal_amt)
                target_ally.death_successes = 0
                target_ally.death_failures = 0
                target_ally.stable = False
                h.heals_left -= 1
                continue

            # Scouting round 1: Dodge (imposes Disadvantage on incoming attacks)
            if regime == "scouting_retreat" and rnd == 1:
                continue

            # Prepared Sunbeam (L6 spell or Wizard Temple Scroll, pp. 166–167): 6d8 Radiant + 30-ft sunlight!
            if is_prepared and h.sunbeam_left > 0 and rnd == 1:
                h.sunbeam_left -= 1
                if h.spec.has_native_slot_for(6) or (dice.d20() + h.spec.ability_mod(h.spec.attack_bonus_mod) >= 16):
                    sunlight_zones.append(SunlightZone(center=h.pos, radius_feet=30, source_spell="sunbeam"))
                    dc = 17 if not h.spec.has_native_slot_for(6) else (
                        8 + proficiency_bonus_for_level(h.spec.level) + h.spec.ability_mod(h.spec.attack_bonus_mod)
                    )
                    for e in living_enemies[:2]:
                        raw = dice.roll(6, 8)
                        save_roll = dice.d20() + e.block.saves.get("CON", 0)
                        dmg = raw // 2 if save_roll >= dc else raw
                        e.hp = max(0, e.hp - dmg)
                    continue

            # Target selection: prioritize unturned Wraiths/Darkheart/Coven Warlock
            living_enemies.sort(key=lambda e: (1 if e.turned_rounds > 0 else 0, -e.block.xp, e.hp))
            target = living_enemies[0]
            pb = proficiency_bonus_for_level(h.spec.level)
            atk_bonus = pb + h.spec.ability_mod(h.spec.attack_bonus_mod) + (1 if h.spec.magical_strikes else 0)
            for _ in range(h.spec.attacks_per_action):
                if target.hp <= 0:
                    rem = [e for e in enemies if e.hp > 0]
                    if not rem:
                        break
                    target = rem[0]
                d20 = dice.d20()
                crit = d20 == 20 or (h.spec.subclass == "champion" and d20 == 19)
                total = d20 + atk_bonus
                is_melee = h.spec.class_kit in {"fighter", "barbarian", "paladin", "monk"}
                if not crit and total >= target.block.armor_class and is_melee and target.reaction_available:
                    parry = resolve_parry(
                        target.block,
                        attack_total=total,
                        base_ac=target.block.armor_class,
                        is_melee_attack=True,
                        is_critical=crit,
                        reaction_available=target.reaction_available,
                    )
                    if parry.triggered:
                        target.reaction_available = False
                        if parry.turned_into_miss:
                            continue
                if crit or total >= target.block.armor_class:
                    dmg_dice_count = h.spec.dmg_dice * (2 if crit else 1)
                    dmg = (
                        dice.roll(dmg_dice_count, h.spec.dmg_die)
                        + h.spec.ability_mod(h.spec.attack_bonus_mod)
                        + h.spec.dmg_flat_extra
                    )
                    dtype = h.spec.primary_damage_type
                    smite_dmg = 0
                    if h.smite_slots > 0 and target.block.creature_type == "undead":
                        h.smite_slots -= 1
                        smite_dmg = dice.roll(3 * (2 if crit else 1), 8)
                    res = getattr(target.block, "damage_resistances", ())
                    if dtype in res:
                        dmg //= 2
                    target.hp = max(0, target.hp - (dmg + smite_dmg))
                    target.turned_rounds = 0

        if not any(e.hp > 0 for e in enemies):
            outcome = "victory"
            break

        # --- ENEMY TURNS ---
        active_enemies = [e for e in enemies if e.hp > 0]
        for e in active_enemies:
            living_heroes = [h for h in heroes if not h.dead and h.hp > 0]
            if not living_heroes:
                break
            if e.turned_rounds > 0:
                e.turned_rounds -= 1
                continue

            in_sun = sunlight_sensitivity_disadvantage(e.block, e.pos, tuple(sunlight_zones))
            scouting_dodge = (regime == "scouting_retreat" and rnd == 1)

            # Create Specter (SRD p. 340)
            if getattr(e.block, "create_specter", None) is not None:
                fresh_corpses = [
                    h for h in heroes
                    if h.dead and not h.raised_as_specter and h.death_round is not None
                ]
                if fresh_corpses:
                    corpse = fresh_corpses[0]
                    chk = check_create_specter(
                        e.block,
                        wraith_pos=e.pos,
                        corpse_pos=e.pos,
                        corpse_dead=True,
                        corpse_creature_type="humanoid",
                        rounds_since_death=(rnd - (corpse.death_round or rnd)),
                        controlled_specters=e.controlled_specters,
                        corpse_already_raised=corpse.raised_as_specter,
                    )
                    if chk.allowed:
                        corpse.raised_as_specter = True
                        e.controlled_specters += 1
                        specters_created += 1
                        spec_blk = resolve_legacy_creature("specter")
                        enemies.append(
                            _SimEnemy(
                                uid=f"spawned_specter_{specters_created}",
                                block=spec_blk,
                                hp=spec_blk.hp,
                                hp_max=spec_blk.hp,
                                pos=corpse.pos,
                            )
                        )
                        continue

            # Smart commander targeting: Darkheart tries to threaten the Aura of Life concentrator!
            if e.block.id == "darkheart_wraith" and aura_of_life_caster_id is not None:
                conc_target = next(
                    (h for h in living_heroes if h.spec.id == aura_of_life_caster_id), None
                )
                target_h = conc_target or min(living_heroes, key=lambda h: (h.spec.ac, h.hp))
            elif e.block.id in {"wraith", "darkheart_wraith", "specter"}:
                target_h = min(
                    living_heroes,
                    key=lambda h: (h.hp_max if regime == "unprepared_rush" else h.spec.ac, h.hp),
                )
            else:
                target_h = max(living_heroes, key=lambda h: h.spec.ac)

            def _apply_attack_on_hero(attacker_blk: StatBlock, atk, h_target: _SimHero, *, is_disadv: bool):
                nonlocal death_ward_saves
                d20 = _roll_d20(dice, disadvantage=is_disadv)
                crit = d20 == 20
                if not (crit or (d20 + atk.bonus) >= h_target.spec.ac):
                    return
                n_dice = atk.dice * (2 if crit else 1)
                raw = dice.roll(n_dice, atk.die) + atk.modifier
                rider_dmg = 0
                rider_type = ""
                if atk.rider is not None:
                    r_dice = atk.rider.dice * (2 if crit else 1)
                    rider_dmg = (dice.roll(r_dice, atk.rider.die) if r_dice else 0) + atk.rider.flat
                    rider_type = atk.rider.damage_type

                is_drain = atk.id in getattr(attacker_blk, "drain_attacks", ())
                if is_drain:
                    out = resolve_life_drain(
                        hp=h_target.hp,
                        hp_max=h_target.hp_max,
                        hp_max_reduction=h_target.hp_max_reduction,
                        raw_necrotic=raw,
                        aura_of_life_active=_aura_of_life_active(),
                        death_ward_active=h_target.death_ward_active,
                    )
                    h_target.hp = out.hp_after
                    h_target.hp_max = out.hp_max_after
                    h_target.hp_max_reduction = out.hp_max_reduction_total
                    if out.death_ward_triggered:
                        h_target.death_ward_active = False
                        death_ward_saves += 1
                    if out.dead_from_hp_max_zero:
                        h_target.dead = True
                        h_target.death_round = rnd
                        h_target.death_from_max_zero = True
                    _check_concentration(h_target, out.damage_taken)
                else:
                    total_dmg = raw
                    if rider_dmg:
                        if rider_type == "necrotic" and _aura_of_life_active():
                            rider_dmg //= 2
                        total_dmg += rider_dmg
                    if h_target.spec.class_kit == "barbarian" and atk.damage_type in {
                        "bludgeoning",
                        "piercing",
                        "slashing",
                    }:
                        total_dmg = (raw // 2) + rider_dmg
                    h_target.hp = max(0, h_target.hp - total_dmg)
                    if h_target.hp <= 0 and h_target.death_ward_active:
                        h_target.hp = 1
                        h_target.death_ward_active = False
                        death_ward_saves += 1
                    _check_concentration(h_target, total_dmg)

            if e.block.id == "darkheart_wraith":
                sword = next(a for a in e.block.attacks if a.id == "spectral_greatsword")
                drain_atk = next(a for a in e.block.attacks if a.id == "life_drain")
                _apply_attack_on_hero(e.block, sword, target_h, is_disadv=(in_sun or scouting_dodge))
                if not target_h.dead and target_h.hp > 0:
                    _apply_attack_on_hero(e.block, drain_atk, target_h, is_disadv=(in_sun or scouting_dodge))
                undead_allies = [
                    al for al in enemies
                    if al.uid != e.uid and al.hp > 0 and al.turned_rounds == 0
                    and al.block.creature_type == "undead" and al.reaction_available
                ]
                if undead_allies:
                    ally = undead_allies[0]
                    chk = check_commanders_order(
                        e.block,
                        commander_pos=e.pos,
                        ally_pos=ally.pos,
                        ally_creature_type=ally.block.creature_type,
                        ally_alive=True,
                        ally_reaction_available=ally.reaction_available,
                    )
                    if chk.allowed:
                        ally.reaction_available = False
                        ally_in_sun = sunlight_sensitivity_disadvantage(ally.block, ally.pos, tuple(sunlight_zones))
                        living_now = [h for h in heroes if not h.dead and h.hp > 0]
                        if living_now:
                            _apply_attack_on_hero(
                                ally.block,
                                ally.block.attacks[0],
                                living_now[0],
                                is_disadv=(ally_in_sun or scouting_dodge),
                            )

            elif e.block.id == "wight":
                sword = next(a for a in e.block.attacks if a.id == "necrotic_sword")
                _apply_attack_on_hero(e.block, sword, target_h, is_disadv=(in_sun or scouting_dodge))
                if not target_h.dead and target_h.hp > 0 and getattr(e.block, "save_drain", None):
                    sd = e.block.save_drain
                    save_tot = dice.d20() + target_h.spec.save_bonus("CON", paladin_aura_bonus=_paladin_bonus())
                    if save_tot < sd.dc:
                        raw = dice.roll(sd.dice, sd.die) + sd.modifier
                        out = resolve_life_drain(
                            hp=target_h.hp,
                            hp_max=target_h.hp_max,
                            hp_max_reduction=target_h.hp_max_reduction,
                            raw_necrotic=raw,
                            aura_of_life_active=_aura_of_life_active(),
                            death_ward_active=target_h.death_ward_active,
                        )
                        target_h.hp = out.hp_after
                        target_h.hp_max = out.hp_max_after
                        target_h.hp_max_reduction = out.hp_max_reduction_total
                        if out.death_ward_triggered:
                            target_h.death_ward_active = False
                            death_ward_saves += 1
                        if out.dead_from_hp_max_zero:
                            target_h.dead = True
                            target_h.death_round = rnd
                            target_h.death_from_max_zero = True
                        _check_concentration(target_h, out.damage_taken)

            elif e.block.id == "coven_warlock":
                eb = e.block.attacks[0]
                for _ in range(2):
                    if not target_h.dead and target_h.hp > 0:
                        _apply_attack_on_hero(e.block, eb, target_h, is_disadv=scouting_dodge)

            else:
                _apply_attack_on_hero(e.block, e.block.attacks[0], target_h, is_disadv=(in_sun or scouting_dodge))

        if not any(not h.dead and h.hp > 0 for h in heroes):
            outcome = "defeat"
            break

    total_drain = sum(h.hp_max_reduction for h in heroes)
    max_single = max((h.hp_max_reduction for h in heroes), default=0)
    drained_heroes = sum(1 for h in heroes if h.hp_max_reduction > 0 and not h.dead)
    max0_deaths = sum(1 for h in heroes if h.death_from_max_zero)
    total_deaths = sum(1 for h in heroes if h.dead)
    return TrialResult(
        outcome=outcome,
        rounds=rounds_played,
        heroes_dead=total_deaths,
        deaths_from_hp_max_zero=max0_deaths,
        deaths_from_death_saves=max(0, total_deaths - max0_deaths),
        specters_created=specters_created,
        total_hp_max_reduction=total_drain,
        max_single_hero_drain=max_single,
        greater_restorations_needed=drained_heroes,
        sunlight_active=bool(sunlight_zones),
        aura_of_life_used=aura_was_used,
        aura_concentration_breaks=aura_concentration_breaks,
        death_ward_saves=death_ward_saves,
    )


def run_balance_probe(
    encounter_id: str,
    comp_id: str,
    level: int,
    regime: Regime,
    *,
    trials: int = 200,
    seed_base: int = 1000,
    skylight_opened: bool = False,
) -> BalanceSummary:
    """Aggregate deterministic Monte Carlo statistics across ``trials`` seeds."""
    results = [
        simulate_encounter_trial(
            encounter_id,
            comp_id,
            level,
            regime,
            seed_base + i,
            skylight_opened=skylight_opened,
        )
        for i in range(trials)
    ]
    n = float(len(results))
    return BalanceSummary(
        encounter_id=encounter_id,
        comp_id=comp_id,
        level=level,
        regime=regime,
        trials=len(results),
        victory_rate=sum(1 for r in results if r.outcome == "victory") / n,
        retreat_rate=sum(1 for r in results if r.outcome == "retreated") / n,
        defeat_rate=sum(1 for r in results if r.outcome == "defeat") / n,
        mean_rounds=sum(r.rounds for r in results) / n,
        any_death_rate=sum(1 for r in results if r.heroes_dead > 0) / n,
        hp_max_zero_death_rate=sum(1 for r in results if r.deaths_from_hp_max_zero > 0) / n,
        normal_death_rate=sum(1 for r in results if r.deaths_from_death_saves > 0) / n,
        create_specter_rate=sum(1 for r in results if r.specters_created > 0) / n,
        mean_total_drain=sum(r.total_hp_max_reduction for r in results) / n,
        max_single_hero_drain=max(r.max_single_hero_drain for r in results),
        mean_greater_restorations_needed=sum(r.greater_restorations_needed for r in results) / n,
        aura_of_life_rate=sum(1 for r in results if r.aura_of_life_used) / n,
        aura_break_rate=sum(1 for r in results if r.aura_concentration_breaks > 0) / n,
        sunlight_rate=sum(1 for r in results if r.sunlight_active) / n,
    )


def run_full_x2_matrix(*, trials: int = 200) -> list[BalanceSummary]:
    """Run the canonical X2 Life Drain & Escape matrix across 4 parties and L5–L8."""
    comps = ("canonical_quartet", "no_cleric_vanguard", "radiant_oath", "arcane_skirmishers")
    rows: list[BalanceSummary] = []

    # 1. L5 scouting & retreat boundary verification
    for enc in ("gatehouse", "scriptorium", "darkheart_sanctum"):
        for comp in comps:
            rows.append(run_balance_probe(enc, comp, 5, "scouting_retreat", trials=trials))

    # 2. Gatehouse outer watch (L5 unprepared vs Temple/skylight prepared)
    for comp in comps:
        rows.append(run_balance_probe("gatehouse", comp, 5, "unprepared_rush", trials=trials))
        rows.append(run_balance_probe("gatehouse", comp, 5, "prepared_temple_only", trials=trials, skylight_opened=True))

    # 3. Scriptorium Wraith Outpost (L5 & L6: unprepared vs Temple+skylight vs Coven-allied)
    for lvl in (5, 6):
        for comp in comps:
            rows.append(run_balance_probe("scriptorium", comp, lvl, "unprepared_rush", trials=trials))
            rows.append(run_balance_probe("scriptorium", comp, lvl, "prepared_temple_only", trials=trials, skylight_opened=True))
            rows.append(run_balance_probe("scriptorium", comp, lvl, "prepared_with_coven", trials=trials, skylight_opened=True))

    # 4. Barracks Honor Guard (L6: unprepared vs Temple vs Coven-allied)
    for comp in comps:
        rows.append(run_balance_probe("barracks", comp, 6, "unprepared_rush", trials=trials))
        rows.append(run_balance_probe("barracks", comp, 6, "prepared_temple_only", trials=trials))
        rows.append(run_balance_probe("barracks", comp, 6, "prepared_with_coven", trials=trials))

    # 5. Sir Autse Darkheart Sanctum (L5–L8: unprepared vs Temple-only+skylight vs Coven-allied)
    for lvl in (5, 6, 7, 8):
        for comp in comps:
            rows.append(run_balance_probe("darkheart_sanctum", comp, lvl, "unprepared_rush", trials=trials))
            rows.append(run_balance_probe("darkheart_sanctum", comp, lvl, "prepared_temple_only", trials=trials, skylight_opened=True))
            rows.append(run_balance_probe("darkheart_sanctum", comp, lvl, "prepared_with_coven", trials=trials, skylight_opened=True))

    # 6. Optional 1214 Coven Hostile conflict (L5)
    for comp in comps:
        rows.append(run_balance_probe("coven_shrine_hostile", comp, 5, "prepared_temple_only", trials=trials))

    return rows


def format_matrix_table(rows: list[BalanceSummary]) -> str:
    header = (
        "| Encounter | Party Comp | Lv | Regime | Win% | Ret% | Def% | "
        "AnyDeath% | Max0% | NormDeath% | Spec% | MeanDrain | Max1 | GRs | Aura% | Break% | Sun% |"
    )
    sep = (
        "| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | "
        "---: | ---: | ---: | ---: | ---: | ---: |"
    )
    lines = [header, sep]
    for r in rows:
        lines.append(
            f"| `{r.encounter_id}` | `{r.comp_id}` | {r.level} | `{r.regime}` | "
            f"{r.victory_rate * 100:.1f}% | {r.retreat_rate * 100:.1f}% | {r.defeat_rate * 100:.1f}% | "
            f"{r.any_death_rate * 100:.1f}% | {r.hp_max_zero_death_rate * 100:.1f}% | "
            f"{r.normal_death_rate * 100:.1f}% | {r.create_specter_rate * 100:.1f}% | "
            f"{r.mean_total_drain:.1f} | {r.max_single_hero_drain} | "
            f"{r.mean_greater_restorations_needed:.2f} | {r.aura_of_life_rate * 100:.0f}% | "
            f"{r.aura_break_rate * 100:.0f}% | {r.sunlight_rate * 100:.0f}% |"
        )
    return "\n".join(lines)


if __name__ == "__main__":
    print(format_matrix_table(run_full_x2_matrix(trials=200)))
