"""Deterministic X2 Encounter Lethality & Counterplay Balance Harness for Blackmarsh Borders (L5-L7).

Simulates seeded SRD 5.2 combat across 4 distinct L5-L7 party compositions (including two
parties WITHOUT dedicated Fire/Acid spellcasters) against Borders Slice 1 & Slice 2
encounters without downscaling any SRD 5.2 stat block:
- `0702` Staged Trolls (`troll_wagon_pack`: 2× CR 5 Troll) vs. unstaged 6-Troll reference
  (`troll_six_unprepared`): Regeneration (15 HP/turn, Fire/Acid suppression, dies only at
  0 HP without regenerating), Loathsome Limbs (4/Day, spawning acting Troll Limbs with
  5 HP/turn Regen & Troll missing-limb Exhaustion), 2-mile smoke scouting + Torch/Oil/
  Alchemist's Fire counterplay.
- `0309` Ruined Wizard's Keep (`ochre_jellies`: 2× CR 2 Ochre Jelly; `black_pudding`:
  1× CR 4 Black Pudding): Reaction Split (on Bloodied OR Lightning/Slashing even through
  Immunity), Corrosive Form (1d8 Acid recoil + nonmagical weapon -1/destroyed at -5),
  Dissolving Pseudopod (4d6+3 Acid + nonmagical armor -1 AC/destroyed at AC 10), and
  ranged/Bludgeoning/Mending counterplay.
- `0107` Sigrun's Brigand March 3-stage bounded skirmishes (`sigrun_stage1_vanguard`,
  `sigrun_stage2_baggage`, `sigrun_stage3_command`): Parry (+2/+3 AC), Pack Tactics,
  Gladiator Shield Bash (DC 15 STR, Prone), and bounded enemy counts (`<= 5`).
- `0912` Fishing Island (`shore_scouts`) & `1316` Jorvik (`maracan_court`).

Rules authority: `rules/SRD_CC_v5.2.pdf` exclusively (see repo-root `NOTICE`).
"""
from __future__ import annotations

from dataclasses import dataclass, field
import random
from typing import Literal

from adventure.progression import hit_die_for, hp_gain_for_level, proficiency_bonus_for_level
from srd.creatures_borders import (
    BORDERS_BY_ID,
    TROLL_LIMB,
    BordersBlock,
    CorrodedArmorState,
    CorrodedWeaponState,
    TrollCombatTracker,
    has_pack_tactics_advantage,
    record_troll_damage,
    resolve_corrosive_form_hit,
    resolve_dissolving_pseudopod_hit,
    resolve_gladiator_shield_bash,
    resolve_ooze_split,
    resolve_parry_reaction,
    resolve_troll_loathsome_limbs,
    resolve_troll_regeneration_tick,
)
from srd.dice import Dice, ability_modifier

BordersRegime = Literal["unprepared_blind", "prepared_tactical"]

BORDERS_ENCOUNTERS: dict[str, tuple[str, ...]] = {
    "troll_wagon_pack": ("troll", "troll"),
    "troll_six_unprepared": ("troll", "troll", "troll", "troll", "troll", "troll"),
    "shore_scouts": ("warrior_veteran", "scout", "scout", "bandit", "bandit"),
    "ochre_jellies": ("ochre_jelly", "ochre_jelly"),
    "black_pudding": ("black_pudding",),
    "sigrun_stage1_vanguard": ("bandit_captain", "scout", "scout", "bandit", "bandit"),
    "sigrun_stage2_baggage": ("warrior_veteran", "bandit_captain", "tough", "tough"),
    "sigrun_stage3_command": ("gladiator", "warrior_veteran", "warrior_veteran"),
    "maracan_court": ("gladiator", "knight", "guard", "guard"),
}


def borders_encounter_srd_xp(encounter_id: str) -> int:
    return sum(BORDERS_BY_ID[cid].xp for cid in BORDERS_ENCOUNTERS[encounter_id])


@dataclass(frozen=True)
class BordersHeroSpec:
    id: str
    name: str
    class_kit: str
    subclass: str
    level: int
    ac: int
    armor_worn: bool
    str_score: int
    dex_score: int
    con_score: int
    int_score: int
    wis_score: int
    cha_score: int
    save_profs: tuple[str, ...]
    # Unprepared / default loadout
    default_attack_kind: Literal["melee", "ranged_weapon", "spell"]
    default_damage_type: str
    attacks_per_action: int
    attack_mod_ability: Literal["STR", "DEX", "INT", "WIS", "CHA"]
    dmg_dice: int
    dmg_die: int
    dmg_flat_extra: int = 0
    weapon_magical: bool = False
    # Tactical swap (e.g., backup mace/bow vs. Ooze, or Fire/Acid spell)
    tactical_attack_kind: Literal["melee", "ranged_weapon", "spell"] = "ranged_weapon"
    tactical_damage_type: str = "bludgeoning"
    tactical_dmg_dice: int = 1
    tactical_dmg_die: int = 8
    tactical_dmg_flat_extra: int = 0
    has_fire_acid_spell: bool = False
    has_lightning_spell: bool = False
    has_mending: bool = False
    has_healing: bool = False
    has_paladin_aura: bool = False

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

    def attack_bonus(self) -> int:
        return proficiency_bonus_for_level(self.level) + self.ability_mod(self.attack_mod_ability)

    def save_bonus(self, ab: str) -> int:
        pb = proficiency_bonus_for_level(self.level)
        return self.ability_mod(ab) + (pb if ab in self.save_profs else 0)


def build_borders_party(comp_id: str, level: int) -> list[BordersHeroSpec]:
    """Build one of 4 standardized SRD 5.2 L5-L7 party compositions."""
    if level < 5 or level > 7:
        raise ValueError(f"Unsupported Borders balance level: {level} (expected 5..7)")
    sneak_dice = (level + 1) // 2

    if comp_id == "canonical_quartet":
        return [
            BordersHeroSpec(
                id="ada", name="Ada (Champion Fighter)", class_kit="fighter", subclass="champion",
                level=level, ac=18, armor_worn=True, str_score=18, dex_score=14, con_score=16,
                int_score=10, wis_score=12, cha_score=10, save_profs=("STR", "CON"),
                default_attack_kind="melee", default_damage_type="slashing",
                attacks_per_action=2, attack_mod_ability="STR", dmg_dice=1, dmg_die=8, dmg_flat_extra=2,
                weapon_magical=(level >= 7),
                tactical_attack_kind="melee", tactical_damage_type="bludgeoning",
                tactical_dmg_dice=1, tactical_dmg_die=8, tactical_dmg_flat_extra=2,
            ),
            BordersHeroSpec(
                id="ember", name="Ember (Draconic Sorcerer)", class_kit="sorcerer",
                subclass="draconic_sorcery", level=level, ac=15, armor_worn=False,
                str_score=8, dex_score=14, con_score=14, int_score=12, wis_score=10, cha_score=18,
                save_profs=("CON", "CHA"), default_attack_kind="spell", default_damage_type="fire",
                attacks_per_action=1, attack_mod_ability="CHA", dmg_dice=3, dmg_die=10, dmg_flat_extra=4,
                weapon_magical=True, tactical_attack_kind="spell", tactical_damage_type="fire",
                tactical_dmg_dice=3, tactical_dmg_die=10, tactical_dmg_flat_extra=4,
                has_fire_acid_spell=True, has_mending=True,
            ),
            BordersHeroSpec(
                id="dawn", name="Dawn (Life Cleric)", class_kit="cleric", subclass="life_domain",
                level=level, ac=18, armor_worn=True, str_score=14, dex_score=10, con_score=14,
                int_score=10, wis_score=18, cha_score=12, save_profs=("WIS", "CHA"),
                default_attack_kind="spell", default_damage_type="radiant",
                attacks_per_action=1, attack_mod_ability="WIS", dmg_dice=3, dmg_die=8, dmg_flat_extra=0,
                weapon_magical=True, tactical_attack_kind="spell", tactical_damage_type="radiant",
                tactical_dmg_dice=3, tactical_dmg_die=8, tactical_dmg_flat_extra=0,
                has_mending=True, has_healing=True,
            ),
            BordersHeroSpec(
                id="shade", name="Shade (Thief Rogue)", class_kit="rogue", subclass="thief",
                level=level, ac=16, armor_worn=True, str_score=10, dex_score=18, con_score=14,
                int_score=12, wis_score=12, cha_score=10, save_profs=("DEX", "INT"),
                default_attack_kind="ranged_weapon", default_damage_type="piercing",
                attacks_per_action=1, attack_mod_ability="DEX", dmg_dice=1 + sneak_dice, dmg_die=6,
                weapon_magical=(level >= 7),
                tactical_attack_kind="ranged_weapon", tactical_damage_type="piercing",
                tactical_dmg_dice=1 + sneak_dice, tactical_dmg_die=6,
            ),
        ]

    if comp_id == "martial_no_fire_acid":
        # Zero Fire/Acid spellcasters AND zero Cleric/Wizard! Relies on mundane Torches / Oil /
        # Alchemist's Fire from Doran's Ranger Stores + backup Bludgeoning/Ranged weapons vs. Oozes.
        return [
            BordersHeroSpec(
                id="tor", name="Tor (Berserker Barbarian)", class_kit="barbarian", subclass="berserker",
                level=level, ac=16, armor_worn=False, str_score=18, dex_score=14, con_score=16,
                int_score=8, wis_score=12, cha_score=10, save_profs=("STR", "CON"),
                default_attack_kind="melee", default_damage_type="slashing",
                attacks_per_action=2, attack_mod_ability="STR", dmg_dice=1, dmg_die=12, dmg_flat_extra=4,
                weapon_magical=(level >= 7),
                tactical_attack_kind="melee", tactical_damage_type="bludgeoning",
                tactical_dmg_dice=2, tactical_dmg_die=6, tactical_dmg_flat_extra=4,
            ),
            BordersHeroSpec(
                id="garret", name="Garret (Champion Fighter)", class_kit="fighter", subclass="champion",
                level=level, ac=18, armor_worn=True, str_score=18, dex_score=14, con_score=16,
                int_score=10, wis_score=12, cha_score=10, save_profs=("STR", "CON"),
                default_attack_kind="melee", default_damage_type="slashing",
                attacks_per_action=2, attack_mod_ability="STR", dmg_dice=2, dmg_die=6, dmg_flat_extra=2,
                weapon_magical=(level >= 7),
                tactical_attack_kind="ranged_weapon", tactical_damage_type="piercing",
                tactical_dmg_dice=1, tactical_dmg_die=8, tactical_dmg_flat_extra=1,
            ),
            BordersHeroSpec(
                id="kestrel", name="Kestrel (Hunter Ranger)", class_kit="ranger", subclass="hunter",
                level=level, ac=17, armor_worn=True, str_score=12, dex_score=18, con_score=14,
                int_score=10, wis_score=14, cha_score=10, save_profs=("STR", "DEX"),
                default_attack_kind="ranged_weapon", default_damage_type="piercing",
                attacks_per_action=2, attack_mod_ability="DEX", dmg_dice=1, dmg_die=8, dmg_flat_extra=4,
                weapon_magical=(level >= 7),
                tactical_attack_kind="ranged_weapon", tactical_damage_type="piercing",
                tactical_dmg_dice=1, tactical_dmg_die=8, tactical_dmg_flat_extra=4,
                has_healing=True,
            ),
            BordersHeroSpec(
                id="cora", name="Cora (Thief Rogue)", class_kit="rogue", subclass="thief",
                level=level, ac=16, armor_worn=True, str_score=10, dex_score=18, con_score=14,
                int_score=12, wis_score=12, cha_score=10, save_profs=("DEX", "INT"),
                default_attack_kind="ranged_weapon", default_damage_type="piercing",
                attacks_per_action=1, attack_mod_ability="DEX", dmg_dice=1 + sneak_dice, dmg_die=6,
                weapon_magical=(level >= 7),
                tactical_attack_kind="ranged_weapon", tactical_damage_type="piercing",
                tactical_dmg_dice=1 + sneak_dice, tactical_dmg_die=6,
            ),
        ]

    if comp_id == "radiant_divine_no_fire":
        # No dedicated Fire/Acid blaster (Paladin/Cleric/Bard/Monk): uses Torch/Oil for Trolls,
        # Radiant/Psychic/Unarmed Force against Oozes (immune to weapon corrosion!).
        return [
            BordersHeroSpec(
                id="valen", name="Valen (Devotion Paladin)", class_kit="paladin", subclass="devotion",
                level=level, ac=19, armor_worn=True, str_score=18, dex_score=10, con_score=16,
                int_score=10, wis_score=12, cha_score=16, save_profs=("WIS", "CHA"),
                default_attack_kind="melee", default_damage_type="slashing",
                attacks_per_action=2, attack_mod_ability="STR", dmg_dice=1, dmg_die=8, dmg_flat_extra=4,
                weapon_magical=True,
                tactical_attack_kind="melee", tactical_damage_type="bludgeoning",
                tactical_dmg_dice=1, tactical_dmg_die=8, tactical_dmg_flat_extra=4,
                has_healing=True, has_paladin_aura=(level >= 6),
            ),
            BordersHeroSpec(
                id="dawn", name="Dawn (Life Cleric)", class_kit="cleric", subclass="life_domain",
                level=level, ac=18, armor_worn=True, str_score=14, dex_score=10, con_score=14,
                int_score=10, wis_score=18, cha_score=12, save_profs=("WIS", "CHA"),
                default_attack_kind="spell", default_damage_type="radiant",
                attacks_per_action=1, attack_mod_ability="WIS", dmg_dice=3, dmg_die=8, dmg_flat_extra=0,
                weapon_magical=True, tactical_attack_kind="spell", tactical_damage_type="radiant",
                tactical_dmg_dice=3, tactical_dmg_die=8, tactical_dmg_flat_extra=0,
                has_mending=True, has_healing=True,
            ),
            BordersHeroSpec(
                id="mira", name="Mira (Lore Bard)", class_kit="bard", subclass="college_of_lore",
                level=level, ac=15, armor_worn=True, str_score=8, dex_score=14, con_score=14,
                int_score=12, wis_score=12, cha_score=18, save_profs=("DEX", "CHA"),
                default_attack_kind="spell", default_damage_type="psychic",
                attacks_per_action=1, attack_mod_ability="CHA", dmg_dice=3, dmg_die=8, dmg_flat_extra=2,
                weapon_magical=True, tactical_attack_kind="spell", tactical_damage_type="psychic",
                tactical_dmg_dice=3, tactical_dmg_die=8, tactical_dmg_flat_extra=2,
                has_mending=True, has_healing=True,
            ),
            BordersHeroSpec(
                id="shen", name="Shen (Open Hand Monk)", class_kit="monk",
                subclass="warrior_of_the_open_hand", level=level, ac=17, armor_worn=False,
                str_score=10, dex_score=18, con_score=14, int_score=10, wis_score=16, cha_score=10,
                save_profs=("STR", "DEX"), default_attack_kind="melee",
                default_damage_type="force" if level >= 6 else "bludgeoning",
                attacks_per_action=3, attack_mod_ability="DEX", dmg_dice=1, dmg_die=8, dmg_flat_extra=0,
                weapon_magical=True,  # Unarmed strikes do not corrode like metal/wood weapons
                tactical_attack_kind="melee",
                tactical_damage_type="force" if level >= 6 else "bludgeoning",
                tactical_dmg_dice=1, tactical_dmg_die=8,
            ),
        ]

    if comp_id == "arcane_skirmishers":
        # Dedicated Wizard + Druid Fire/Acid casters; unprepared Wizard accidentally triggers Lightning Split on Oozes.
        return [
            BordersHeroSpec(
                id="rolf", name="Rolf (Champion Fighter)", class_kit="fighter", subclass="champion",
                level=level, ac=18, armor_worn=True, str_score=18, dex_score=14, con_score=16,
                int_score=10, wis_score=12, cha_score=10, save_profs=("STR", "CON"),
                default_attack_kind="melee", default_damage_type="slashing",
                attacks_per_action=2, attack_mod_ability="STR", dmg_dice=1, dmg_die=8, dmg_flat_extra=2,
                weapon_magical=(level >= 7),
                tactical_attack_kind="ranged_weapon", tactical_damage_type="piercing",
                tactical_dmg_dice=1, tactical_dmg_die=8, tactical_dmg_flat_extra=1,
            ),
            BordersHeroSpec(
                id="lyra", name="Lyra (Evoker Wizard)", class_kit="wizard", subclass="evoker",
                level=level, ac=15, armor_worn=False, str_score=8, dex_score=14, con_score=14,
                int_score=18, wis_score=12, cha_score=10, save_profs=("INT", "WIS"),
                default_attack_kind="spell", default_damage_type="lightning",
                attacks_per_action=1, attack_mod_ability="INT", dmg_dice=4, dmg_die=8, dmg_flat_extra=2,
                weapon_magical=True, tactical_attack_kind="spell", tactical_damage_type="fire",
                tactical_dmg_dice=4, tactical_dmg_die=8, tactical_dmg_flat_extra=2,
                has_fire_acid_spell=True, has_lightning_spell=True, has_mending=True,
            ),
            BordersHeroSpec(
                id="bram", name="Bram (Land Druid)", class_kit="druid", subclass="circle_of_the_land",
                level=level, ac=16, armor_worn=True, str_score=10, dex_score=14, con_score=14,
                int_score=12, wis_score=18, cha_score=10, save_profs=("INT", "WIS"),
                default_attack_kind="spell", default_damage_type="fire",
                attacks_per_action=1, attack_mod_ability="WIS", dmg_dice=3, dmg_die=8, dmg_flat_extra=2,
                weapon_magical=True, tactical_attack_kind="spell", tactical_damage_type="fire",
                tactical_dmg_dice=3, tactical_dmg_die=8, tactical_dmg_flat_extra=2,
                has_fire_acid_spell=True, has_mending=True, has_healing=True,
            ),
            BordersHeroSpec(
                id="kestrel", name="Kestrel (Hunter Ranger)", class_kit="ranger", subclass="hunter",
                level=level, ac=17, armor_worn=True, str_score=12, dex_score=18, con_score=14,
                int_score=10, wis_score=14, cha_score=10, save_profs=("STR", "DEX"),
                default_attack_kind="ranged_weapon", default_damage_type="piercing",
                attacks_per_action=2, attack_mod_ability="DEX", dmg_dice=1, dmg_die=8, dmg_flat_extra=4,
                weapon_magical=(level >= 7),
                tactical_attack_kind="ranged_weapon", tactical_damage_type="piercing",
                tactical_dmg_dice=1, tactical_dmg_die=8, tactical_dmg_flat_extra=4,
                has_healing=True,
            ),
        ]

    raise ValueError(f"Unknown Borders party composition: {comp_id}")


@dataclass
class _SimHero:
    spec: BordersHeroSpec
    hp: int
    hp_max: int
    dead: bool = False
    death_successes: int = 0
    death_failures: int = 0
    stable: bool = False
    prone: bool = False
    heals_left: int = 2
    weapon: CorrodedWeaponState = field(default_factory=lambda: CorrodedWeaponState(item_id="weapon"))
    armor: CorrodedArmorState | None = None

    def effective_ac(self) -> int:
        if self.armor is None:
            return self.spec.ac
        return max(10, self.spec.ac + self.armor.ac_penalty)


@dataclass
class _SimEnemy:
    id: str
    block: BordersBlock
    size: str
    hp: int
    hp_max: int
    dead: bool = False
    reaction_available: bool = True
    tracker: TrollCombatTracker = field(default_factory=TrollCombatTracker)


@dataclass(frozen=True)
class BordersBalanceSummary:
    encounter_id: str
    comp_id: str
    level: int
    regime: BordersRegime
    trials: int
    victory_rate: float
    defeat_rate: float
    stall_rate: float
    any_death_rate: float
    mean_rounds: float
    mean_troll_regens: float
    mean_limbs_severed: float
    mean_ooze_splits: float
    mean_weapon_corrosions: float
    weapon_destroyed_rate: float
    mean_armor_corrosions: float
    armor_destroyed_rate: float


def _roll_d20(dice: Dice, *, adv: bool = False, dis: bool = False) -> int:
    if adv and not dis:
        return max(dice.d20(), dice.d20())
    if dis and not adv:
        return min(dice.d20(), dice.d20())
    return dice.d20()


def _apply_damage_to_enemy(
    enemy: _SimEnemy,
    raw_damage: int,
    damage_type: str,
    enemies: list[_SimEnemy],
    counters: dict[str, int],
) -> int:
    """Apply exact SRD 5.2 immunity/resistance, Troll tracking, and Ooze Split."""
    dtype = damage_type.lower()
    if raw_damage <= 0 or enemy.dead:
        return 0
    hp_before = enemy.hp
    was_bloodied = 0 < hp_before <= (enemy.hp_max // 2)

    if dtype in enemy.block.damage_immunities:
        taken = 0
    elif dtype in enemy.block.damage_resistances:
        taken = raw_damage // 2
    else:
        taken = raw_damage

    enemy.hp = max(0, enemy.hp - taken)
    if enemy.block.regeneration is not None or enemy.block.loathsome_limbs_per_day > 0:
        if taken > 0:
            record_troll_damage(enemy.tracker, enemy.block, damage_type=dtype, amount=taken)
        # SRD 5.2 Troll (p. 330): dies only if starting its turn at 0 HP without regenerating!
    elif enemy.hp <= 0:
        enemy.dead = True

    # SRD 5.2 Ooze Split (Ochre Jelly p. 309, Black Pudding pp. 262-263): triggers on
    # Lightning/Slashing even when Immune (taken == 0), OR becoming Bloodied at >=10 HP.
    if enemy.block.split is not None and not enemy.dead and enemy.hp >= enemy.block.split.min_hp:
        became_bloodied = (not was_bloodied) and (0 < enemy.hp <= (enemy.hp_max // 2))
        split_out = resolve_ooze_split(
            enemy,
            enemy.block,
            trigger_damage_type=dtype,
            became_bloodied=became_bloodied,
            has_reaction=enemy.reaction_available,
        )
        if split_out.split and len(split_out.children) == 2:
            enemy.reaction_available = False
            c0, c1 = split_out.children[0], split_out.children[1]
            enemy.size = c0.size
            enemy.hp = c0.hp
            enemy.hp_max = c0.hp_max
            enemies.append(
                _SimEnemy(
                    id=f"{enemy.id}_split_{len(enemies)}",
                    block=enemy.block,
                    size=c1.size,
                    hp=c1.hp,
                    hp_max=c1.hp_max,
                    reaction_available=False,
                )
            )
            counters["ooze_splits"] += 1
    return taken


def _run_single_trial(
    encounter_id: str,
    party_specs: list[BordersHeroSpec],
    regime: BordersRegime,
    seed: int,
    *,
    max_rounds: int = 25,
) -> dict[str, int | str]:
    rng = random.Random(seed)
    dice = Dice(rng)
    is_troll_fight = encounter_id in {"troll_wagon_pack", "troll_six_unprepared"}
    is_ooze_fight = encounter_id in {"ochre_jellies", "black_pudding"}
    is_sigrun_fight = encounter_id.startswith("sigrun_stage")

    heroes: list[_SimHero] = []
    for sp in party_specs:
        hp_m = sp.hp_max()
        armor = (
            CorrodedArmorState(item_id="worn_armor", base_ac=max(11, sp.ac), is_magical=False)
            if sp.armor_worn
            else None
        )
        heroes.append(
            _SimHero(
                spec=sp,
                hp=hp_m,
                hp_max=hp_m,
                heals_left=2 if sp.has_healing else 0,
                weapon=CorrodedWeaponState(item_id="primary_weapon", is_magical=sp.weapon_magical),
                armor=armor,
            )
        )

    enemies: list[_SimEnemy] = []
    for idx, cid in enumerate(BORDERS_ENCOUNTERS[encounter_id]):
        blk = BORDERS_BY_ID[cid]
        enemies.append(_SimEnemy(id=f"{cid}_{idx}", block=blk, size=blk.size, hp=blk.hp, hp_max=blk.hp))

    counters = {
        "troll_regens": 0,
        "limbs_severed": 0,
        "ooze_splits": 0,
        "weapon_corrosions": 0,
        "weapon_destroyed": 0,
        "armor_corrosions": 0,
        "armor_destroyed": 0,
    }

    # Prepared tactical scouting surprise:
    # - 0702 2-mile smoke plume gives party surprise on Round 1 (enemy_surprised=True).
    # - 0107 Vanguard scouting gives Round-1 surprise; Stage 3 sabotage degrades enemy readiness.
    enemy_surprised_r1 = (
        regime == "prepared_tactical"
        and encounter_id in {"troll_wagon_pack", "sigrun_stage1_vanguard", "sigrun_stage2_baggage"}
    )
    # Prepared tactical torch/alchemist's fire kit available to EVERY party (sold at Doran's 0407):
    alch_fire_flasks = 3 if (regime == "prepared_tactical" and is_troll_fight) else 0
    torches_ready = (regime == "prepared_tactical" and is_troll_fight)
    kiting_ooze_rounds = 1 if (regime == "prepared_tactical" and is_ooze_fight) else 0

    outcome = "stall"
    rounds = 0

    for rnd in range(1, max_rounds + 1):
        rounds = rnd
        # --- Hero turns ---
        for h in heroes:
            if h.dead:
                continue
            if h.hp <= 0:
                # SRD 5.2 Death Saving Throw (p. 17)
                if not h.stable:
                    roll = dice.d20()
                    if roll == 20:
                        h.hp = 1
                        h.death_successes = h.death_failures = 0
                    elif roll == 1:
                        h.death_failures += 2
                    elif roll >= 10:
                        h.death_successes += 1
                    else:
                        h.death_failures += 1
                    if h.death_failures >= 3:
                        h.dead = True
                    elif h.death_successes >= 3:
                        h.stable = True
                continue
            h.prone = False

            # Opportunistic Healing Word if an ally is downed (0 HP, not dead).
            downed_ally = next((a for a in heroes if not a.dead and a.hp <= 0), None)
            if downed_ally is not None and h.heals_left > 0:
                h.heals_left -= 1
                downed_ally.hp = min(downed_ally.hp_max, dice.roll(2, 4) + max(3, h.spec.ability_mod("WIS")))
                downed_ally.death_successes = downed_ally.death_failures = 0
                downed_ally.stable = False

            # Pick priority enemy: finish 0-HP regenerating Troll with Fire/Acid first!
            active_enemies = [e for e in enemies if not e.dead]
            if not active_enemies:
                break
            downed_troll = next(
                (e for e in active_enemies if e.hp <= 0 and e.block.regeneration is not None and not e.tracker.regen_suppressed_next_turn),
                None,
            )
            target = downed_troll or min(
                (e for e in active_enemies if e.hp > 0),
                key=lambda e: (e.hp, e.id),
                default=active_enemies[0],
            )

            # Decide weapon/spell mode for this hero under the chosen regime.
            use_tactical = regime == "prepared_tactical"
            atk_kind = h.spec.tactical_attack_kind if (use_tactical and (is_ooze_fight or is_troll_fight)) else h.spec.default_attack_kind
            dmg_type = h.spec.tactical_damage_type if (use_tactical and (is_ooze_fight or is_troll_fight)) else h.spec.default_damage_type
            d_dice = h.spec.tactical_dmg_dice if (use_tactical and (is_ooze_fight or is_troll_fight)) else h.spec.dmg_dice
            d_die = h.spec.tactical_dmg_die if (use_tactical and (is_ooze_fight or is_troll_fight)) else h.spec.dmg_die
            d_flat = h.spec.tactical_dmg_flat_extra if (use_tactical and (is_ooze_fight or is_troll_fight)) else h.spec.dmg_flat_extra

            # If unprepared blind against Oozes, melee heroes keep swinging their default Slashing swords
            # and Wizard casts Lightning — triggering Split + Corrosive Form!
            # If prepared against Trolls, non-caster heroes can use Torch / Oil / Alchemist's Fire to finish
            # a downed or low-HP Troll so Regeneration stops!
            used_fire_item = False
            if (
                use_tactical
                and is_troll_fight
                and not h.spec.has_fire_acid_spell
                and target.block.regeneration is not None
                and not target.tracker.regen_suppressed_next_turn
                and (target.hp <= 25 or downed_troll is not None)
                and (alch_fire_flasks > 0 or torches_ready)
            ):
                if alch_fire_flasks > 0:
                    alch_fire_flasks -= 1
                    # SRD 5.2 Alchemist's Fire (p. 222): DEX save / ranged touch -> 1d4 Fire (suppresses Regen!).
                    fire_dmg = dice.roll(1, 4) + 2
                    _apply_damage_to_enemy(target, fire_dmg, "fire", enemies, counters)
                    used_fire_item = True
                elif torches_ready:
                    # SRD 5.2 Torch (p. 229): melee attack dealing 1 Fire damage (auto-crit on 0-HP Unconscious Troll!).
                    auto_hit = target.hp <= 0
                    roll = _roll_d20(dice, adv=auto_hit)
                    if auto_hit or roll == 20 or (roll + h.spec.attack_bonus() >= target.block.armor_class):
                        _apply_damage_to_enemy(target, 1 + (1 if auto_hit else 0), "fire", enemies, counters)
                    used_fire_item = True

            if not used_fire_item:
                num_atks = h.spec.attacks_per_action
                # If weapon was destroyed by Black Pudding, hero falls back to Unarmed Strike (1+STR Bludgeoning).
                weapon_broken = (atk_kind == "melee" and h.weapon.destroyed)
                for _ in range(num_atks):
                    if target.dead or (target.hp <= 0 and target.block.regeneration is None):
                        rem = [e for e in enemies if not e.dead and (e.hp > 0 or e.block.regeneration is not None)]
                        if not rem:
                            break
                        target = min(rem, key=lambda e: (e.hp, e.id))
                    adv = (rnd == 1 and enemy_surprised_r1) or (target.hp <= 0 and atk_kind == "melee")
                    pen = h.weapon.attack_penalty if (atk_kind == "melee" and not weapon_broken) else 0
                    roll = _roll_d20(dice, adv=adv)
                    crit = (roll == 20) or (target.hp <= 0 and atk_kind == "melee")
                    total_atk = roll + h.spec.attack_bonus() + pen
                    hit = crit or (roll != 1 and total_atk >= target.block.armor_class)

                    # SRD 5.2 Parry reaction (Bandit Captain, Warrior Veteran, Knight, Gladiator)
                    if hit and not crit and atk_kind == "melee" and target.block.parry_ac_bonus > 0 and target.reaction_available:
                        parry = resolve_parry_reaction(
                            defender_ac=target.block.armor_class,
                            attack_total=total_atk,
                            block=target.block,
                            has_reaction=target.reaction_available,
                        )
                        if parry.used and parry.caused_miss:
                            target.reaction_available = False
                            hit = False

                    if not hit:
                        continue

                    if weapon_broken:
                        raw = max(1, 1 + h.spec.ability_mod("STR"))
                        dtype_hit = "bludgeoning"
                    else:
                        n_dice = d_dice * (2 if crit else 1)
                        mod = h.spec.ability_mod(h.spec.attack_mod_ability) if atk_kind != "spell" else 0
                        raw = max(1, dice.roll(n_dice, d_die) + mod + d_flat)
                        dtype_hit = dmg_type
                        # Prepared casters switch off Fire/Acid only if enemy is immune (Black Pudding immune Acid/Cold)
                        if use_tactical and dtype_hit in target.block.damage_immunities:
                            dtype_hit = "force" if h.spec.has_fire_acid_spell else "bludgeoning"

                    taken = _apply_damage_to_enemy(target, raw, dtype_hit, enemies, counters)

                    # SRD 5.2 Black Pudding Corrosive Form (p. 262) on melee hit!
                    if target.block.corrosive_form and atk_kind == "melee":
                        c_out = resolve_corrosive_form_hit(
                            h.weapon,
                            acid_roll_d8=dice.roll(1, 8),
                            dealt_damage=(taken > 0) and not weapon_broken,
                        )
                        h.hp = max(0, h.hp - c_out.acid_recoil_damage)
                        if c_out.weapon_penalty_applied:
                            counters["weapon_corrosions"] += 1
                            if c_out.weapon_destroyed:
                                counters["weapon_destroyed"] += 1

            # End of this hero's turn: evaluate Troll Loathsome Limbs (4/Day, SRD p. 330)!
            for e in list(enemies):
                if not e.dead and e.hp > 0 and e.block.loathsome_limbs_per_day > 0 and e.tracker.turn_slashing_damage > 0:
                    limb_out = resolve_troll_loathsome_limbs(e, e.block, e.tracker)
                    if limb_out.severed:
                        counters["limbs_severed"] += 1
                        enemies.append(
                            _SimEnemy(
                                id=f"{e.id}_limb_{len(enemies)}",
                                block=TROLL_LIMB,
                                size=TROLL_LIMB.size,
                                hp=TROLL_LIMB.hp,
                                hp_max=TROLL_LIMB.hp,
                            )
                        )

        # Check victory after hero phase (only when NO non-dead enemy remains, incl. 0-HP Trolls).
        if all(e.dead for e in enemies):
            outcome = "victory"
            break

        # --- Enemy turns ---
        for e in list(enemies):
            if e.dead:
                continue
            e.reaction_available = True
            if e.block.regeneration is not None:
                reg = resolve_troll_regeneration_tick(e, e.block, e.tracker)
                if reg.died:
                    e.dead = True
                    continue
                if reg.healed > 0:
                    counters["troll_regens"] += 1
            if e.hp <= 0:
                continue
            if rnd == 1 and enemy_surprised_r1:
                continue
            # Tactical ranged kiting against 20-ft Oozes delays their first melee strike by 1 round.
            if rnd <= kiting_ooze_rounds and e.block.speed_feet <= 20:
                continue

            living_heroes = [h for h in heroes if not h.dead and h.hp > 0]
            if not living_heroes:
                break
            # Prefer front-line melee / highest-AC tank when prepared, random/nearest when blind.
            if regime == "prepared_tactical":
                prey = max(living_heroes, key=lambda h: (h.effective_ac(), h.hp))
            else:
                prey = min(living_heroes, key=lambda h: (h.effective_ac(), h.hp))

            exh_pen = -2 * e.tracker.missing_limbs_exhaustion
            active_allies = sum(1 for other in enemies if other.id != e.id and not other.dead and other.hp > 0)
            pack_adv = has_pack_tactics_advantage(e.block, active_allies_within_5ft=active_allies)

            atk_seq = e.block.multiattack if e.block.multiattack else (e.block.attacks[0].id,)
            # Sigrun Stage 3 tactical prep: completing Stage 1+2 + Ranger signal coordination pins
            # one veteran flanker on Round 1 (reducing incoming burst without downscaling any stat block).
            if is_sigrun_fight and encounter_id == "sigrun_stage3_command" and regime == "prepared_tactical" and rnd == 1:
                continue

            bash_used = False
            for atk_id in atk_seq:
                if prey.hp <= 0:
                    living_heroes = [h for h in heroes if not h.dead and h.hp > 0]
                    if not living_heroes:
                        break
                    prey = max(living_heroes, key=lambda h: (h.effective_ac(), h.hp))

                # Gladiator Shield Bash (p. 286): replaces 1 Spear attack once per turn if target isn't Prone.
                if e.block.shield_bash is not None and not bash_used and not prey.prone:
                    bash_used = True
                    aura_bonus = max(
                        (max(1, h.spec.ability_mod("CHA")) for h in heroes if not h.dead and h.hp > 0 and h.spec.has_paladin_aura),
                        default=0,
                    )
                    sb = resolve_gladiator_shield_bash(
                        str_save_total=dice.d20() + prey.spec.save_bonus("STR") + aura_bonus,
                        target_size="medium",
                        roll_2d4=dice.roll(2, 4),
                        spec=e.block.shield_bash,
                    )
                    if not sb.saved:
                        prey.hp = max(0, prey.hp - sb.damage)
                        if sb.inflicted_prone:
                            prey.prone = True
                    continue

                atk = next((a for a in e.block.attacks if a.id == atk_id), e.block.attacks[0])
                adv = pack_adv or prey.prone
                roll = _roll_d20(dice, adv=adv)
                crit = roll == 20
                hit = crit or (roll != 1 and (roll + atk.bonus + exh_pen) >= prey.effective_ac())
                if not hit:
                    continue
                dmg = dice.roll(atk.dice * (2 if crit else 1), atk.die) + atk.modifier
                if atk.rider is not None:
                    dmg += dice.roll(atk.rider.dice * (2 if crit else 1), atk.rider.die) + atk.rider.flat
                prey.hp = max(0, prey.hp - max(1, dmg))

                # SRD 5.2 Black Pudding Dissolving Pseudopod (p. 262): corrodes worn nonmagical armor!
                if e.block.dissolving_armor_on_hit and prey.armor is not None and not prey.armor.destroyed:
                    a_out = resolve_dissolving_pseudopod_hit(prey.armor)
                    if a_out.armor_penalty_applied:
                        counters["armor_corrosions"] += 1
                        if a_out.armor_destroyed:
                            counters["armor_destroyed"] += 1

        if all(e.dead for e in enemies):
            outcome = "victory"
            break
        if all(h.dead or h.hp <= 0 for h in heroes):
            outcome = "defeat"
            break

    return {
        "outcome": outcome,
        "rounds": rounds,
        "any_death": int(any(h.dead for h in heroes)),
        **counters,
    }


def run_borders_balance_probe(
    encounter_id: str,
    comp_id: str,
    level: int,
    regime: BordersRegime,
    *,
    trials: int = 120,
    seed_base: int = 2000,
) -> BordersBalanceSummary:
    """Run `trials` deterministic SRD 5.2 combat seeds for one Borders scenario cell."""
    party_specs = build_borders_party(comp_id, level)
    rows = [
        _run_single_trial(encounter_id, party_specs, regime, seed_base + idx)
        for idx in range(trials)
    ]
    n = float(len(rows))
    return BordersBalanceSummary(
        encounter_id=encounter_id,
        comp_id=comp_id,
        level=level,
        regime=regime,
        trials=trials,
        victory_rate=sum(1 for r in rows if r["outcome"] == "victory") / n,
        defeat_rate=sum(1 for r in rows if r["outcome"] == "defeat") / n,
        stall_rate=sum(1 for r in rows if r["outcome"] == "stall") / n,
        any_death_rate=sum(int(r["any_death"]) for r in rows) / n,
        mean_rounds=sum(int(r["rounds"]) for r in rows) / n,
        mean_troll_regens=sum(int(r["troll_regens"]) for r in rows) / n,
        mean_limbs_severed=sum(int(r["limbs_severed"]) for r in rows) / n,
        mean_ooze_splits=sum(int(r["ooze_splits"]) for r in rows) / n,
        mean_weapon_corrosions=sum(int(r["weapon_corrosions"]) for r in rows) / n,
        weapon_destroyed_rate=sum(1 for r in rows if int(r["weapon_destroyed"]) > 0) / n,
        mean_armor_corrosions=sum(int(r["armor_corrosions"]) for r in rows) / n,
        armor_destroyed_rate=sum(1 for r in rows if int(r["armor_destroyed"]) > 0) / n,
    )


def run_full_borders_matrix(*, trials: int = 150, seed_base: int = 2000) -> list[BordersBalanceSummary]:
    """Run the canonical Borders X2 verification matrix across all 4 L5-L7 party compositions."""
    comps = ("canonical_quartet", "martial_no_fire_acid", "radiant_divine_no_fire", "arcane_skirmishers")
    plan: list[tuple[str, int]] = [
        ("troll_six_unprepared", 5),
        ("troll_wagon_pack", 5),
        ("troll_wagon_pack", 6),
        ("shore_scouts", 5),
        ("ochre_jellies", 6),
        ("black_pudding", 6),
        ("sigrun_stage1_vanguard", 6),
        ("sigrun_stage2_baggage", 6),
        ("sigrun_stage3_command", 6),
        ("sigrun_stage3_command", 7),
        ("maracan_court", 7),
    ]
    out: list[BordersBalanceSummary] = []
    for enc_id, lvl in plan:
        for comp_id in comps:
            for regime in ("unprepared_blind", "prepared_tactical"):
                out.append(
                    run_borders_balance_probe(
                        enc_id,
                        comp_id,
                        lvl,
                        regime,  # type: ignore[arg-type]
                        trials=trials,
                        seed_base=seed_base,
                    )
                )
    return out


if __name__ == "__main__":
    results = run_full_borders_matrix(trials=150, seed_base=2000)
    print("| Encounter | Comp | Lv | Regime | Win% | Def% | Stall% | Death% | Rnds | Regens | Limbs | Splits | WpnCor | WpnDest% | ArmCor | ArmDest% |")
    print("| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for r in results:
        print(
            f"| `{r.encounter_id}` | `{r.comp_id}` | {r.level} | `{r.regime}` "
            f"| {r.victory_rate * 100:.1f}% | {r.defeat_rate * 100:.1f}% | {r.stall_rate * 100:.1f}% "
            f"| {r.any_death_rate * 100:.1f}% | {r.mean_rounds:.1f} | {r.mean_troll_regens:.1f} "
            f"| {r.mean_limbs_severed:.2f} | {r.mean_ooze_splits:.2f} | {r.mean_weapon_corrosions:.2f} "
            f"| {r.weapon_destroyed_rate * 100:.1f}% | {r.mean_armor_corrosions:.2f} | {r.armor_destroyed_rate * 100:.1f}% |"
        )
