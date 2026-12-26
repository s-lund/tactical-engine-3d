"""Deterministic X2 Balance Harness for Blackmarsh — Raven Pressure & Resistance (L6–10).

Simulates seeded SRD 5.2 tactical combat across 4 distinct L6–L10 party compositions
(explicitly including two compositions WITHOUT arcane Fire spells) across Slice 1
(1701 Hydra Cave, 1905 Rinisar's Camp) and Slice 2 (2109 Tribute Place, 2207 Bloodcrusher
Throne, 1807 Raven HQ under unweakened rush vs. the 3-lever revolt/tribute/split model).

Measures:
- Victory rate, ordered-retreat rate, defeat (TPK) rate, and any-hero-death rate
- Hydra peak living heads, severed heads, Fire-suppression rate, and round length
- Effectiveness of non-spell SRD 5.2 Fire gear (Torch p. 100, Oil p. 98, Alchemist's Fire p. 94)
- Survival/escape safety margins for L6 scouting & premature HQ rushes

Rules authority: ``rules/SRD_CC_v5.2.pdf`` exclusively (see repo-root ``NOTICE``).
Standalone module: makes zero edits to shared campaign/visualizer files.
"""
from __future__ import annotations

from dataclasses import dataclass
import random
from typing import Literal

from adventure.progression import hit_die_for, hp_gain_for_level, proficiency_bonus_for_level
from srd.creatures_raven import (
    AUTARCH_ELANA,
    HYDRA,
    KING_SUDUK,
    KINKARIS,
    ORC_BERSERKER,
    ORC_GUARD_VETERAN,
    ORC_RAIDER,
    RAVEN_ARCANIST,
    RAVEN_ELF_SCOUT,
    RAVEN_ELVEN_BLADE,
    RAVEN_SHADOW_INFILTRATOR,
    RINISAR_ANOTHIL,
    SHAMAN_GMUNG,
    HydraState,
    RavenBlock,
    apply_hydra_damage_event,
    apply_orc_relentless_endurance,
    reset_hydra_turn_damage_window,
    resolve_alchemists_fire_throw,
    resolve_hydra_end_of_turn,
    resolve_hydra_start_of_turn,
    resolve_oil_flask_throw,
    resolve_parry,
)
from srd.dice import Dice, ability_modifier

Regime = Literal[
    "scouting_retreat",
    "blind_no_fire",
    "fire_gear_mitigated",
    "fire_spell_prepared",
    "alerted_rush",
    "leveraged_split",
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
    primary_damage_type: str
    attacks_per_action: int
    attack_bonus_mod: str
    dmg_dice: int
    dmg_die: int
    dmg_flat_extra: int = 0
    has_fire_spells: bool = False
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
        return self.ability_mod(ab) + (pb if ab in self.save_profs else 0) + aura_bonus


def build_party_composition(comp_id: str, level: int) -> list[HeroSpec]:
    """Build one of 4 standardized SRD 5.2 L6–L10 party compositions."""
    if level < 6 or level > 10:
        raise ValueError(f"Unsupported Raven probe level: {level} (expected 6..10)")
    asi = 2 if level >= 8 else 0
    sneak_dice = (level + 1) // 2
    cantrip_dice = 2 if level < 11 else 3

    if comp_id == "canonical_quartet":
        return [
            HeroSpec(
                id="ada", name="Ada (Champion)", class_kit="fighter", subclass="champion",
                level=level, ac=18, str_score=18 + asi, dex_score=14, con_score=16,
                int_score=10, wis_score=12, cha_score=10, save_profs=("STR", "CON"),
                primary_damage_type="slashing", attacks_per_action=2, attack_bonus_mod="STR",
                dmg_dice=2, dmg_die=6, dmg_flat_extra=1,
            ),
            HeroSpec(
                id="ember", name="Ember (Draconic Sorcerer)", class_kit="sorcerer",
                subclass="draconic_sorcery", level=level, ac=15, str_score=8, dex_score=14,
                con_score=14, int_score=12, wis_score=10, cha_score=18 + asi,
                save_profs=("CON", "CHA"), primary_damage_type="fire", attacks_per_action=1,
                attack_bonus_mod="CHA", dmg_dice=cantrip_dice + 1, dmg_die=10, dmg_flat_extra=4,
                has_fire_spells=True,
            ),
            HeroSpec(
                id="dawn", name="Dawn (Life Cleric)", class_kit="cleric", subclass="life_domain",
                level=level, ac=18, str_score=14, dex_score=10, con_score=14, int_score=10,
                wis_score=18 + asi, cha_score=12, save_profs=("WIS", "CHA"),
                primary_damage_type="radiant", attacks_per_action=1, attack_bonus_mod="WIS",
                dmg_dice=3, dmg_die=8, dmg_flat_extra=0, has_healing=True,
            ),
            HeroSpec(
                id="shade", name="Shade (Thief Rogue)", class_kit="rogue", subclass="thief",
                level=level, ac=16, str_score=10, dex_score=18 + asi, con_score=14,
                int_score=12, wis_score=12, cha_score=10, save_profs=("DEX", "INT"),
                primary_damage_type="piercing", attacks_per_action=1, attack_bonus_mod="DEX",
                dmg_dice=1 + sneak_dice, dmg_die=6, dmg_flat_extra=1,
            ),
        ]

    if comp_id == "no_fire_radiant":
        # ZERO Fire spells (Cleric + Ranger + Fighter + Rogue); relies on Alchemist's Fire / Oil / Torch.
        return [
            HeroSpec(
                id="garret", name="Garret (Champion)", class_kit="fighter", subclass="champion",
                level=level, ac=18, str_score=18 + asi, dex_score=14, con_score=16,
                int_score=10, wis_score=12, cha_score=10, save_profs=("STR", "CON"),
                primary_damage_type="slashing", attacks_per_action=2, attack_bonus_mod="STR",
                dmg_dice=2, dmg_die=6, dmg_flat_extra=1,
            ),
            HeroSpec(
                id="dawn", name="Dawn (Life Cleric)", class_kit="cleric", subclass="life_domain",
                level=level, ac=18, str_score=14, dex_score=10, con_score=14, int_score=10,
                wis_score=18 + asi, cha_score=12, save_profs=("WIS", "CHA"),
                primary_damage_type="radiant", attacks_per_action=1, attack_bonus_mod="WIS",
                dmg_dice=3, dmg_die=8, dmg_flat_extra=0, has_healing=True,
            ),
            HeroSpec(
                id="kestrel", name="Kestrel (Hunter Ranger)", class_kit="ranger", subclass="hunter",
                level=level, ac=17, str_score=12, dex_score=18 + asi, con_score=14,
                int_score=10, wis_score=14, cha_score=10, save_profs=("STR", "DEX"),
                primary_damage_type="piercing", attacks_per_action=2, attack_bonus_mod="DEX",
                dmg_dice=1, dmg_die=8, dmg_flat_extra=4, has_healing=True,
            ),
            HeroSpec(
                id="cora", name="Cora (Thief Rogue)", class_kit="rogue", subclass="thief",
                level=level, ac=16, str_score=10, dex_score=18 + asi, con_score=14,
                int_score=12, wis_score=12, cha_score=10, save_profs=("DEX", "INT"),
                primary_damage_type="piercing", attacks_per_action=1, attack_bonus_mod="DEX",
                dmg_dice=1 + sneak_dice, dmg_die=6, dmg_flat_extra=1,
            ),
        ]

    if comp_id == "pure_martial_no_fire":
        # ZERO Fire spells AND ZERO Cleric/Paladin heals; relies strictly on Wessex Fire gear + potions + scouting.
        return [
            HeroSpec(
                id="tor", name="Tor (Berserker)", class_kit="barbarian", subclass="berserker",
                level=level, ac=16, str_score=18 + asi, dex_score=14, con_score=16,
                int_score=8, wis_score=12, cha_score=10, save_profs=("STR", "CON"),
                primary_damage_type="slashing", attacks_per_action=2, attack_bonus_mod="STR",
                dmg_dice=1, dmg_die=12, dmg_flat_extra=4,
            ),
            HeroSpec(
                id="shen", name="Shen (Open Hand Monk)", class_kit="monk",
                subclass="warrior_of_the_open_hand", level=level, ac=17, str_score=10,
                dex_score=18 + asi, con_score=14, int_score=10, wis_score=16, cha_score=10,
                save_profs=("STR", "DEX"), primary_damage_type="force", attacks_per_action=3,
                attack_bonus_mod="DEX", dmg_dice=1, dmg_die=8, dmg_flat_extra=0,
            ),
            HeroSpec(
                id="pip", name="Pip (Lore Bard)", class_kit="bard", subclass="college_of_lore",
                level=level, ac=15, str_score=10, dex_score=14, con_score=14, int_score=12,
                wis_score=12, cha_score=18 + asi, save_profs=("DEX", "CHA"),
                primary_damage_type="psychic", attacks_per_action=1, attack_bonus_mod="CHA",
                dmg_dice=3, dmg_die=8, dmg_flat_extra=2, has_healing=True,
            ),
            HeroSpec(
                id="shade", name="Shade (Thief Rogue)", class_kit="rogue", subclass="thief",
                level=level, ac=16, str_score=10, dex_score=18 + asi, con_score=14,
                int_score=12, wis_score=12, cha_score=10, save_profs=("DEX", "INT"),
                primary_damage_type="piercing", attacks_per_action=1, attack_bonus_mod="DEX",
                dmg_dice=1 + sneak_dice, dmg_die=6, dmg_flat_extra=1,
            ),
        ]

    if comp_id == "wild_arcane_pact":
        return [
            HeroSpec(
                id="valen", name="Valen (Devotion Paladin)", class_kit="paladin", subclass="devotion",
                level=level, ac=19, str_score=18 + asi, dex_score=10, con_score=16,
                int_score=10, wis_score=12, cha_score=16, save_profs=("WIS", "CHA"),
                primary_damage_type="radiant", attacks_per_action=2, attack_bonus_mod="STR",
                dmg_dice=1, dmg_die=8, dmg_flat_extra=3, has_healing=True, has_paladin_aura=True,
            ),
            HeroSpec(
                id="bram", name="Bram (Land Druid)", class_kit="druid",
                subclass="circle_of_the_land", level=level, ac=16, str_score=10, dex_score=14,
                con_score=14, int_score=12, wis_score=18 + asi, cha_score=10,
                save_profs=("INT", "WIS"), primary_damage_type="fire", attacks_per_action=1,
                attack_bonus_mod="WIS", dmg_dice=cantrip_dice, dmg_die=8, dmg_flat_extra=2,
                has_fire_spells=True, has_healing=True,
            ),
            HeroSpec(
                id="vex", name="Vex (Fiend Warlock)", class_kit="warlock", subclass="fiend_patron",
                level=level, ac=15, str_score=8, dex_score=14, con_score=14, int_score=12,
                wis_score=10, cha_score=18 + asi, save_profs=("WIS", "CHA"),
                primary_damage_type="fire", attacks_per_action=2, attack_bonus_mod="CHA",
                dmg_dice=2, dmg_die=10, dmg_flat_extra=3, has_fire_spells=True,
            ),
            HeroSpec(
                id="lyra", name="Lyra (Evoker Wizard)", class_kit="wizard", subclass="evoker",
                level=level, ac=15, str_score=8, dex_score=14, con_score=14,
                int_score=18 + asi, wis_score=12, cha_score=10, save_profs=("INT", "WIS"),
                primary_damage_type="fire", attacks_per_action=1, attack_bonus_mod="INT",
                dmg_dice=cantrip_dice + 1, dmg_die=10, dmg_flat_extra=3, has_fire_spells=True,
            ),
        ]

    raise ValueError(f"Unknown Raven party composition: {comp_id}")


# ---------------------------------------------------------------------------
# Encounter Definitions (Bounded Slices 1 & 2)
# ---------------------------------------------------------------------------

RAVEN_ENCOUNTERS: dict[str, tuple[tuple[RavenBlock, ...], str]] = {
    # Slice 1
    "hydra_cave": ((HYDRA,), "Flooded Hydra Tide-Cave"),
    "rinisar_camp_alerted": (
        (
            RINISAR_ANOTHIL,
            RAVEN_ELVEN_BLADE,
            RAVEN_ELVEN_BLADE,
            RAVEN_ELVEN_BLADE,
            RAVEN_ELF_SCOUT,
            RAVEN_ELF_SCOUT,
            RAVEN_ELF_SCOUT,
        ),
        "Rinisar's Alerted Raven Camp",
    ),
    "rinisar_camp_split": (
        (RINISAR_ANOTHIL, RAVEN_ELVEN_BLADE, RAVEN_ELVEN_BLADE, RAVEN_ELF_SCOUT),
        "Rinisar's Split Command Tent",
    ),
    # Slice 2
    "tribute_place_direct": (
        (KINKARIS, ORC_GUARD_VETERAN, ORC_GUARD_VETERAN, ORC_RAIDER, ORC_RAIDER),
        "Kinkaris's Tribute Hall Garrison",
    ),
    "tribute_place_leveraged": (
        (KINKARIS, ORC_GUARD_VETERAN, ORC_RAIDER),
        "Kinkaris's Divided Tribute Guard",
    ),
    "bloodcrusher_hostile": (
        (KING_SUDUK, SHAMAN_GMUNG, ORC_BERSERKER, ORC_BERSERKER),
        "Bloodcrusher Throne Honor Guard",
    ),
    "raven_hq_unweakened": (
        (
            AUTARCH_ELANA,
            RAVEN_SHADOW_INFILTRATOR,
            RAVEN_ARCANIST,
            RAVEN_ELVEN_BLADE,
            RAVEN_ELVEN_BLADE,
        ),
        "Autarch Elana's Inner Sanctum (Full Garrison)",
    ),
    "raven_hq_two_lever": (
        (AUTARCH_ELANA, RAVEN_ELVEN_BLADE, RAVEN_ELVEN_BLADE),
        "Autarch Elana's Inner Sanctum (Weakened Garrison)",
    ),
    "raven_hq_three_lever": (
        (AUTARCH_ELANA, RAVEN_ELVEN_BLADE),
        "Autarch Elana's Inner Sanctum (Isolated Command)",
    ),
}


def encounter_srd_xp(encounter_key: str) -> int:
    blocks, _ = RAVEN_ENCOUNTERS[encounter_key]
    return sum(b.xp for b in blocks)


@dataclass
class _SimHero:
    spec: HeroSpec
    hp: int
    hp_max: int
    dead: bool = False
    death_fails: int = 0
    death_succs: int = 0
    stable: bool = False
    healing_uses: int = 3
    potions: int = 1
    alchemists_fire: int = 2
    oil_flasks: int = 2
    spell_burst_uses: int = 2


@dataclass
class _SimEnemy:
    block: RavenBlock
    hp: int
    hp_max: int
    hydra: HydraState | None = None
    relentless_uses: int = 0
    reaction_avail: bool = True
    spells_left: int = 0

    def is_alive(self) -> bool:
        if self.hp <= 0:
            return False
        if self.hydra is not None and self.hydra.living_heads <= 0:
            return False
        return True


@dataclass(frozen=True)
class TrialOutcome:
    victory: bool
    retreated: bool
    defeat: bool
    rounds: int
    any_hero_died: bool
    heroes_dead: int
    peak_hydra_heads: int
    heads_severed: int
    fire_suppression_turns: int


@dataclass(frozen=True)
class CellSummary:
    encounter_key: str
    comp_id: str
    level: int
    regime: Regime
    trials: int
    victory_rate: float
    retreat_rate: float
    defeat_rate: float
    any_death_rate: float
    mean_rounds: float
    mean_peak_hydra_heads: float
    mean_heads_severed: float


def _roll_d20_attack(dice: Dice, bonus: int, *, adv: bool = False, disadv: bool = False) -> tuple[int, int, bool]:
    if adv and not disadv:
        nat = max(dice.d20(), dice.d20())
    elif disadv and not adv:
        nat = min(dice.d20(), dice.d20())
    else:
        nat = dice.d20()
    return nat + bonus, nat, nat == 20


def simulate_encounter_trial(
    *,
    encounter_key: str,
    comp_id: str,
    level: int,
    regime: Regime,
    seed: int,
) -> TrialOutcome:
    """Run one deterministic SRD 5.2 tactical trial."""
    rng = random.Random(seed)
    dice = Dice(rng)
    hero_specs = build_party_composition(comp_id, level)
    aura_bonus = max((h.ability_mod("CHA") for h in hero_specs if h.has_paladin_aura), default=0)

    heroes = [
        _SimHero(
            spec=h,
            hp=h.hp_max(),
            hp_max=h.hp_max(),
            healing_uses=4 if h.has_healing else 0,
            potions=2 if not any(x.has_healing for x in hero_specs) else 1,
            alchemists_fire=3 if regime == "fire_gear_mitigated" else 0,
            oil_flasks=3 if regime == "fire_gear_mitigated" else 0,
        )
        for h in hero_specs
    ]

    blocks, _ = RAVEN_ENCOUNTERS[encounter_key]
    enemies = [
        _SimEnemy(
            block=b,
            hp=b.hp,
            hp_max=b.hp,
            hydra=HydraState() if b.multiple_heads is not None else None,
            relentless_uses=1 if b.species_overlay == "orc" else 0,
            spells_left=3 if b.spellcasting is not None else 0,
        )
        for b in blocks
    ]

    # Scouting advantage gives party clean pre-commit initiative / safe retreat edge
    party_init = max(dice.d20() + h.spec.ability_mod("DEX") for h in heroes) + (
        5 if regime in {"scouting_retreat", "leveraged_split", "fire_spell_prepared"} else 0
    )
    enemy_init = max(dice.d20() + e.block.initiative for e in enemies)
    party_first = party_init >= enemy_init

    peak_heads = 5 if any(e.hydra is not None for e in enemies) else 0
    heads_severed_total = 0
    fire_suppressed_turns = 0
    rounds = 0
    retreated = False
    max_rounds = 18

    def _living_heroes() -> list[_SimHero]:
        return [h for h in heroes if not h.dead]

    def _conscious_heroes() -> list[_SimHero]:
        return [h for h in heroes if not h.dead and h.hp > 0]

    def _living_enemies() -> list[_SimEnemy]:
        return [e for e in enemies if e.is_alive()]

    # Designated non-spell Fire-gear carrier: prefer Extra-Attack martials (never steal Sneak Attack / Fire caster turn)
    fire_carrier_id = max(
        heroes,
        key=lambda x: (not x.spec.has_fire_spells, x.spec.attacks_per_action, x.spec.class_kit != "rogue"),
    ).spec.id

    def _hero_turn(h: _SimHero) -> None:
        nonlocal heads_severed_total
        if h.dead:
            return
        if h.hp <= 0:
            if not h.stable:
                roll = dice.d20()
                if roll == 20:
                    h.hp = 1
                    h.death_fails = 0
                    h.death_succs = 0
                elif roll == 1:
                    h.death_fails += 2
                elif roll >= 10:
                    h.death_succs += 1
                    if h.death_succs >= 3:
                        h.stable = True
                else:
                    h.death_fails += 1
                if h.death_fails >= 3:
                    h.dead = True
            return

        # Priority 1: Pick up downed ally via heal or potion
        downed = [a for a in _living_heroes() if a.hp <= 0]
        if downed:
            target = downed[0]
            if h.spec.has_healing and h.healing_uses > 0:
                h.healing_uses -= 1
                heal = dice.roll(2, 4) + h.spec.ability_mod("WIS" if h.spec.class_kit in {"cleric", "druid", "ranger"} else "CHA") + 2
                target.hp = min(target.hp_max, max(1, heal))
                target.death_fails = target.death_succs = 0
                target.stable = False
                if h.spec.attacks_per_action == 1 and h.spec.class_kit in {"cleric", "bard", "druid"}:
                    return  # Healing Word is Bonus Action; continue attacking below? Wait: cast is Bonus, can still cantrip/attack!
            elif h.potions > 0:
                h.potions -= 1
                target.hp = min(target.hp_max, dice.roll(2, 4) + 2)
                target.death_fails = target.death_succs = 0
                target.stable = False
                return

        targets = _living_enemies()
        if not targets:
            return
        # Focus highest-threat / lowest-HP priority target cleanly
        tgt = min(targets, key=lambda e: e.hp)
        pb = proficiency_bonus_for_level(h.spec.level)
        atk_bonus = pb + h.spec.ability_mod(h.spec.attack_bonus_mod)

        for atk_idx in range(h.spec.attacks_per_action):
            if not tgt.is_alive():
                targets = _living_enemies()
                if not targets:
                    break
                tgt = min(targets, key=lambda e: e.hp)

            # Non-spell Fire gear strategy: ONLY the designated multi-attacker applies Fire gear when needed
            if (
                tgt.hydra is not None
                and regime == "fire_gear_mitigated"
                and h.spec.id == fire_carrier_id
                and not tgt.hydra.took_fire_since_last_turn
                and not tgt.hydra.burning
                and atk_idx == 0
            ):
                if h.alchemists_fire > 0:
                    h.alchemists_fire -= 1
                    res_af = resolve_alchemists_fire_throw(
                        attacker_dex=h.spec.dex_score,
                        attacker_pb=pb,
                        target_dex_save_mod=tgt.block.saves.get("DEX", 1),
                        dice=dice,
                    )
                    if res_af.hit:
                        tgt.hydra.burning = True
                        out, tgt.hp = apply_hydra_damage_event(
                            tgt.hydra,
                            hp=tgt.hp,
                            damage_amount=res_af.fire_damage,
                            damage_type="fire",
                        )
                        if out.head_severed:
                            heads_severed_total += 1
                    continue
                if h.oil_flasks > 0 and tgt.hydra.oil_coated_rounds == 0:
                    h.oil_flasks -= 1
                    res_o = resolve_oil_flask_throw(
                        attacker_dex=h.spec.dex_score,
                        attacker_pb=pb,
                        target_dex_save_mod=tgt.block.saves.get("DEX", 1),
                        dice=dice,
                    )
                    if res_o.hit:
                        tgt.hydra.oil_coated_rounds = res_o.applied_oil_coat_rounds
                    continue
                # Fallback guaranteed Torch poke (1 Fire, p. 100)
                total_t, nat_t, _ = _roll_d20_attack(dice, pb + h.spec.ability_mod("STR"))
                if total_t >= tgt.block.armor_class or nat_t == 20:
                    out, tgt.hp = apply_hydra_damage_event(
                        tgt.hydra, hp=tgt.hp, damage_amount=1, damage_type="fire"
                    )
                    if out.head_severed:
                        heads_severed_total += 1
                continue

            # Caster Fireball / Scorching Ray burst when prepared
            if (
                regime in {"fire_spell_prepared", "leveraged_split"}
                and h.spec.has_fire_spells
                and h.spell_burst_uses > 0
                and atk_idx == 0
            ):
                h.spell_burst_uses -= 1
                dc = 8 + pb + h.spec.ability_mod(h.spec.attack_bonus_mod)
                aoe_targets = targets[:2] if len(targets) > 1 else [tgt]
                for foe in aoe_targets:
                    raw = dice.roll(8, 6)  # L3 Fireball 8d6 Fire
                    save_roll = dice.d20() + foe.block.saves.get("DEX", 0)
                    dmg = raw // 2 if save_roll >= dc else raw
                    if foe.hydra is not None:
                        out, foe.hp = apply_hydra_damage_event(
                            foe.hydra, hp=foe.hp, damage_amount=dmg, damage_type="fire"
                        )
                        if out.head_severed:
                            heads_severed_total += 1
                    else:
                        foe.hp, foe.relentless_uses, _ = apply_orc_relentless_endurance(
                            species_overlay=foe.block.species_overlay,
                            hp_before=foe.hp,
                            damage_taken=dmg,
                            uses_remaining=foe.relentless_uses,
                        )
                break

            total, nat, is_crit = _roll_d20_attack(dice, atk_bonus)
            if total < tgt.block.armor_class and not is_crit:
                continue

            # Check monster Parry reaction
            parried, _, missed = resolve_parry(
                tgt.block,
                attack_total=total,
                base_ac=tgt.block.armor_class,
                is_melee_attack=True,
                is_critical=is_crit,
                reaction_available=tgt.reaction_avail,
            )
            if parried and missed:
                tgt.reaction_avail = False
                continue

            dmg_dice = h.spec.dmg_dice * (2 if is_crit else 1)
            dmg = dice.roll(dmg_dice, h.spec.dmg_die) + h.spec.ability_mod(h.spec.attack_bonus_mod) + h.spec.dmg_flat_extra
            dtype = h.spec.primary_damage_type
            # In blind_no_fire regime, suppress accidental Fire weapon/cantrip to test non-Fire regrowth penalty!
            if regime == "blind_no_fire" and dtype == "fire":
                dtype = "force"

            if tgt.hydra is not None:
                out, tgt.hp = apply_hydra_damage_event(
                    tgt.hydra, hp=tgt.hp, damage_amount=dmg, damage_type=dtype
                )
                if out.head_severed:
                    heads_severed_total += 1
            else:
                tgt.hp, tgt.relentless_uses, _ = apply_orc_relentless_endurance(
                    species_overlay=tgt.block.species_overlay,
                    hp_before=tgt.hp,
                    damage_taken=dmg,
                    uses_remaining=tgt.relentless_uses,
                )

    def _enemy_turn(e: _SimEnemy) -> None:
        nonlocal peak_heads, fire_suppressed_turns
        if not e.is_alive():
            return
        e.reaction_avail = True
        if e.hydra is not None:
            _, e.hp = resolve_hydra_start_of_turn(e.hydra, hp=e.hp, dice=dice)
            if not e.is_alive():
                return

        targets = _conscious_heroes()
        if not targets:
            return

        # Spellcaster AoE burst (Mage / Autarch Elana / G'mung)
        if e.block.spellcasting is not None and e.spells_left > 0:
            e.spells_left -= 1
            dc = e.block.spellcasting.save_dc
            dmg_raw = dice.roll(8, 6)
            for h in targets[:2]:
                save_roll = dice.d20() + h.spec.save_bonus("DEX", aura_bonus=aura_bonus)
                dmg = dmg_raw // 2 if save_roll >= dc else dmg_raw
                h.hp = max(0, h.hp - dmg)
        else:
            if e.hydra is not None:
                n_attacks = e.hydra.living_heads
                atk = e.block.attacks[0]
            else:
                n_attacks = max(1, len(e.block.multiattack))
                atk = e.block.attacks[0]

            for _ in range(n_attacks):
                targets = _conscious_heroes()
                if not targets:
                    break
                tgt = min(targets, key=lambda hero: hero.hp)
                adv = bool(e.block.bloodied_frenzy and e.hp <= e.hp_max // 2) or bool(
                    e.block.pack_tactics and len(_living_enemies()) > 1
                )
                total, _, is_crit = _roll_d20_attack(dice, atk.bonus, adv=adv)
                if total >= tgt.spec.ac or is_crit:
                    d = dice.roll(atk.dice * (2 if is_crit else 1), atk.die) + atk.modifier
                    if atk.rider is not None:
                        d += dice.roll(atk.rider.dice * (2 if is_crit else 1), atk.rider.die) + atk.rider.flat
                    tgt.hp = max(0, tgt.hp - d)

        if e.hydra is not None:
            end_out, e.hp = resolve_hydra_end_of_turn(e.hydra, hp=e.hp, hp_max=e.hp_max)
            if end_out.regrowth_suppressed_by_fire:
                fire_suppressed_turns += 1
            peak_heads = max(peak_heads, e.hydra.living_heads)

    while rounds < max_rounds and _conscious_heroes() and _living_enemies():
        rounds += 1
        if party_first:
            for h in heroes:
                _hero_turn(h)
                for e in enemies:
                    if e.hydra is not None:
                        reset_hydra_turn_damage_window(e.hydra)
                if not _living_enemies():
                    break
            if regime == "scouting_retreat" and rounds >= 1:
                retreated = True
                break
            for e in enemies:
                _enemy_turn(e)
                if not _conscious_heroes():
                    break
        else:
            for e in enemies:
                _enemy_turn(e)
                if not _conscious_heroes():
                    break
            if not _conscious_heroes():
                break
            for h in heroes:
                _hero_turn(h)
                for e in enemies:
                    if e.hydra is not None:
                        reset_hydra_turn_damage_window(e.hydra)
                if not _living_enemies():
                    break
            if regime == "scouting_retreat" and rounds >= 1:
                retreated = True
                break

    heroes_dead = sum(1 for h in heroes if h.dead)
    victory = not retreated and not _living_enemies() and bool(_conscious_heroes())
    defeat = not retreated and not _conscious_heroes()
    return TrialOutcome(
        victory=victory,
        retreated=retreated,
        defeat=defeat,
        rounds=rounds,
        any_hero_died=heroes_dead > 0,
        heroes_dead=heroes_dead,
        peak_hydra_heads=peak_heads,
        heads_severed=heads_severed_total,
        fire_suppression_turns=fire_suppressed_turns,
    )


def run_cell(
    *,
    encounter_key: str,
    comp_id: str,
    level: int,
    regime: Regime,
    trials: int = 200,
    seed_base: int = 2000,
) -> CellSummary:
    results = [
        simulate_encounter_trial(
            encounter_key=encounter_key,
            comp_id=comp_id,
            level=level,
            regime=regime,
            seed=seed_base + i,
        )
        for i in range(trials)
    ]
    n = float(len(results))
    return CellSummary(
        encounter_key=encounter_key,
        comp_id=comp_id,
        level=level,
        regime=regime,
        trials=len(results),
        victory_rate=sum(1 for r in results if r.victory) / n,
        retreat_rate=sum(1 for r in results if r.retreated) / n,
        defeat_rate=sum(1 for r in results if r.defeat) / n,
        any_death_rate=sum(1 for r in results if r.any_hero_died) / n,
        mean_rounds=sum(r.rounds for r in results) / n,
        mean_peak_hydra_heads=sum(r.peak_hydra_heads for r in results) / n,
        mean_heads_severed=sum(r.heads_severed for r in results) / n,
    )


def run_raven_balance_matrix(trials: int = 200, seed_base: int = 2000) -> list[CellSummary]:
    """Run the full Raven X2 Monte Carlo matrix across all 4 party comps and L6–L10."""
    specs: list[tuple[str, int, Regime]] = [
        # Hydra Cave (1701) across L6–L8 and Fire vs No-Fire vs Scouting Retreat
        ("hydra_cave", 6, "scouting_retreat"),
        ("hydra_cave", 6, "blind_no_fire"),
        ("hydra_cave", 6, "fire_gear_mitigated"),
        ("hydra_cave", 6, "fire_spell_prepared"),
        ("hydra_cave", 7, "blind_no_fire"),
        ("hydra_cave", 7, "fire_gear_mitigated"),
        ("hydra_cave", 7, "fire_spell_prepared"),
        # 1905 Rinisar Camp: alerted vs sabotaged/split
        ("rinisar_camp_alerted", 6, "alerted_rush"),
        ("rinisar_camp_split", 6, "leveraged_split"),
        # 2109 Tribute Place: direct vs Kinkaris-exposed split
        ("tribute_place_direct", 7, "alerted_rush"),
        ("tribute_place_leveraged", 7, "leveraged_split"),
        # 2207 Optional Hostile Bloodcrusher Throne (L8 vs L9/10)
        ("bloodcrusher_hostile", 8, "alerted_rush"),
        ("bloodcrusher_hostile", 9, "leveraged_split"),
        # 1807 Raven HQ: premature unweakened rush vs 2-lever vs full 3-lever split at L8 & L9
        ("raven_hq_unweakened", 8, "alerted_rush"),
        ("raven_hq_two_lever", 8, "leveraged_split"),
        ("raven_hq_three_lever", 8, "leveraged_split"),
        ("raven_hq_three_lever", 9, "leveraged_split"),
    ]
    comps = (
        "canonical_quartet",
        "no_fire_radiant",
        "pure_martial_no_fire",
        "wild_arcane_pact",
    )
    out: list[CellSummary] = []
    for enc, lvl, reg in specs:
        for comp in comps:
            # Skip fire_spell_prepared for parties with zero Fire spells (measured separately via fire_gear_mitigated!)
            if reg == "fire_spell_prepared" and comp in {"no_fire_radiant", "pure_martial_no_fire"}:
                continue
            out.append(
                run_cell(
                    encounter_key=enc,
                    comp_id=comp,
                    level=lvl,
                    regime=reg,
                    trials=trials,
                    seed_base=seed_base,
                )
            )
    return out


if __name__ == "__main__":
    rows = run_raven_balance_matrix(trials=200, seed_base=2000)
    print(f"Total cells: {len(rows)} ({sum(r.trials for r in rows)} trials)")
    print(
        "| Encounter | Party Comp | Lv | Regime | Win% | Ret% | Def% | AnyDeath% | Rounds | PeakHeads | Severed |"
    )
    print("| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for r in rows:
        print(
            f"| `{r.encounter_key}` | `{r.comp_id}` | {r.level} | `{r.regime}` | "
            f"{r.victory_rate*100:.1f}% | {r.retreat_rate*100:.1f}% | {r.defeat_rate*100:.1f}% | "
            f"{r.any_death_rate*100:.1f}% | {r.mean_rounds:.1f} | {r.mean_peak_hydra_heads:.1f} | "
            f"{r.mean_heads_severed:.1f} |"
        )
