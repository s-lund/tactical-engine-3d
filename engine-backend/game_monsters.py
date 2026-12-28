"""Exact SRD 5.2 stat-block behavior for v2 district creatures (BM12).

Monsters → Skeleton, Zombie, Ghoul, Cultist, Cultist Fanatic; Spells → Command,
Hold Person, Spiritual Weapon; rules/SRD_CC_v5.2.pdf; see NOTICE. Only units
whose `stat_block` is set (srd/monsters.py) use this mixin, so legacy sandbox and
fixture fights keep their existing sheets and outcomes.

Which listed action a creature takes is an engine AI policy, not a rule (the
SRD leaves tactics to the GM); it is deterministic and documented in
docs/adventures/blackmarsh/BM12_CONSUMERS.md:
- Skeleton: Shortsword if it can reach melee this turn, otherwise Shortbow.
- Zombie / Cultist: their single melee attack.
- Ghoul: Claw against a target the paralysis can affect and that is not already
  Paralyzed; otherwise Multiattack (two Bites).
- Cultist Fanatic: while not concentrating, Hold Person (Action) on a Humanoid
  hero in range that is not Paralyzed; otherwise Spiritual Weapon (Bonus Action)
  and then Pact Blade in reach, or Command (Grovel) on a hero in range, or move
  and attack. While Spiritual Weapon is active it attacks with the Bonus Action.
  Light and Thaumaturgy are listed at will but have no simulated arena effect.
BM20 (candidate v5; Monsters → Specter, Wight; player-chosen policy, 1 October 2026):
- Specter: moves through creatures (Incorporeal Movement) to the nearest hero
  and uses Life Drain; the target's Hit Point maximum drops by the damage taken.
- Wight: if it can be within 5 ft of a hero this turn, it moves in and uses
  Necrotic Sword then Life Drain (DC 13 Constitution) on that hero (Multiattack,
  one attack replaced); otherwise two Necrotic Bow attacks.
"""
from __future__ import annotations

from dataclasses import replace

from combat import chebyshev_distance, facing_toward
from srd.abilities import get_ability, legal_targets
from srd.dice import Dice
from srd.drain import reduce_hp_max
from srd.monsters import attack_profile as _base_attack_profile


def attack_profile(attack) -> dict:
    """Wrap frozen srd.monsters.attack_profile with ranged_spell support."""
    prof = _base_attack_profile(attack)
    if attack.kind == "ranged_spell":
        prof["range_feet"] = attack.range_feet
        prof["projectile_asset"] = "fire_bolt" if attack.damage_type == "fire" else "mage_bolt"
        prof["projectile_style"] = "orb"
    return prof
from srd.creatures_legacy import (
    block_for_any as block_for,
    check_commanders_order,
    check_create_specter,
    resolve_parry,
)
from srd.saves import resolve_save


# Preparation, damage type, name in the log, log text. Each adds 1d6 on a hit.
PREP_DAMAGE_ON_HIT = (
    (
        "gw_viz_flask", "cold", "Water Susceptibility",
        "{attacker}'s Stardell Waterfall Mist-Flask splashes cold spring Viz onto {defender} "
        "— Water Susceptibility deals {dealt} Cold damage!",
    ),
    (
        "nw_cold_iron_pitch", "fire", "Pitch-Soaked Torch Brand",
        "{attacker}'s pitch-soaked flame brand sears {defender} for {dealt} Fire damage!",
    ),
    (
        "ci_alchemist_tinder", "fire", "Alchemical Fire-Flasks",
        "{attacker}'s alchemical fire-flask sears {defender} for {dealt} Fire damage!",
    ),
)


def weretiger_curse_immune_ids(unit) -> list[str]:
    """Weretigers whose Bite curse `unit` has already resisted.

    Stored as `{"attacker_ids": [...]}` because `Unit.spell_modifiers` is `dict[str, dict]`;
    arenas from before that fix may still hold a bare list.
    """
    raw = (getattr(unit, "spell_modifiers", None) or {}).get("weretiger_curse_immune")
    if isinstance(raw, dict):
        raw = raw.get("attacker_ids")
    return [str(i) for i in raw] if isinstance(raw, (list, tuple)) else []


def horrific_visage_immune(unit, ghost_id: str) -> bool:
    """Has `unit` already saved against this Ghost's Horrific Visage (also reads the old bare bool)?"""
    raw = (getattr(unit, "spell_modifiers", None) or {}).get(f"hv_immune_{ghost_id}")
    return bool(raw.get("immune")) if isinstance(raw, dict) else bool(raw)


class MonsterMixin:
    # ------------------------------------------------------------ profiles
    def _block_attack(self, unit):
        block = block_for(unit)
        if block is None:
            return None, None
        return block, next((a for a in block.attacks if a.name == unit.attack_name), None)

    def _use_block_attack(self, unit, attack_id):
        block = block_for(unit)
        attack = next(a for a in block.attacks if a.id == attack_id)
        for key, value in attack_profile(attack).items():
            setattr(unit, key, value)

    def _apply_swarm_bloodied_die(self, unit, block):
        """Swarm of Venomous Snakes Bites deal 1d4 instead of 1d8 weapon dice while Bloodied.

        SRD 5.2 Animals -> Swarm of Venomous Snakes (p. 359) and Rules Glossary ->
        Bloodied (half its Hit Points or fewer remaining), rules/SRD_CC_v5.2.pdf.
        """
        die = getattr(block, 'swarm_bloodied_die', 0) if getattr(block, 'is_swarm', False) else 0
        if unit is not None and die > 0 and unit.hp <= unit.hp_max // 2:
            unit.damage_die = die

    def _restore_block_profile(self, unit):
        block = block_for(unit)
        if block is not None:
            for key, value in attack_profile(block.attacks[0]).items():
                setattr(unit, key, value)

    # ------------------------------------------------------------ on hit
    def _block_rider(self, attacker, dice, critical):
        """Extra damage listed with the attack (e.g. Bite's 1d6 Necrotic)."""
        _, attack = self._block_attack(attacker)
        if attack is None or attack.rider is None:
            return 0, ''
        rider = attack.rider
        amount = rider.flat
        if rider.dice:
            amount += dice.roll(rider.dice * (2 if critical else 1), rider.die)
        return amount, rider.damage_type

    def _block_on_hit(self, attacker, defender, dice):
        """Ghoul Claw: DC 10 Constitution save or Paralyzed until the end of the
        target's next turn, unless the target is an Undead or an elf."""
        from srd.wild_shape import active_form
        form = active_form(attacker)
        if (form is not None and form.id == "wolf" and attacker.attack_name == "Bite"
                and defender.size in {"tiny", "small", "medium"} and defender.hp > 0
                and "prone" not in defender.conditions and "prone" not in defender.condition_immunities):
            defender.conditions.append("prone")
            self._push_log("buff", actor=defender.name,
                           text=f"{defender.name} falls Prone from the bite.")
        block, attack = self._block_attack(attacker)
        # Ostrobard SRD 5.2 Claw Grapple (Griffon Rend p. 292, Roc Talons p. 317).
        from srd.creatures_ostrobard import OstrobardBlock, resolve_claw_grapple
        if (isinstance(block, OstrobardBlock) and attack is not None
                and block.claw_grapple is not None and not defender.dead and defender.hp > 0):
            grapple = resolve_claw_grapple(attacker, defender, attack_id=attack.id)
            if grapple.get("applied"):
                restrained = bool(grapple.get("applies_restrained"))
                conds = ["grappled"]
                if restrained and "restrained" not in defender.condition_immunities:
                    conds.append("restrained")
                for c in conds:
                    if c not in defender.conditions:
                        defender.conditions.append(c)
                meta = dict(getattr(defender, "spell_modifiers", None) or {})
                meta["ostrobard_grapple"] = {
                    "grappler_id": attacker.id,
                    "escape_dc": int(grapple["escape_dc"]),
                    "restrained": restrained,
                }
                defender.spell_modifiers = meta
                extra = " and Restrained" if "restrained" in conds else ""
                self._push_log(
                    "buff",
                    actor=attacker.name,
                    target=defender.name,
                    attack_name=attack.name,
                    text=(
                        f"{attacker.name}'s {attack.name} seizes {defender.name} — Grappled{extra} "
                        f"(escape DC {grapple['escape_dc']})!"
                    ),
                )
        # Dragon Mountain SRD 5.2 on-hit traits: Wyvern Sting (p. 340) & Chimera Ram (p. 270).
        from srd.creatures_dragon_mountain import DragonMountainBlock
        if isinstance(block, DragonMountainBlock) and attack is not None and not defender.dead and defender.hp > 0:
            if (
                block.wyvern_sting is not None
                and attack.id == block.wyvern_sting.attack_id
                and block.wyvern_sting.condition not in defender.condition_immunities
            ):
                if block.wyvern_sting.condition not in defender.conditions:
                    defender.conditions.append(block.wyvern_sting.condition)
                meta = dict(getattr(defender, "spell_modifiers", None) or {})
                meta["wyvern_sting"] = {"source_id": attacker.id}
                defender.spell_modifiers = meta
                self._push_log(
                    "buff",
                    actor=attacker.name,
                    target=defender.name,
                    attack_name=attack.name,
                    text=f"{attacker.name}'s Sting injects venom — {defender.name} is Poisoned until the start of {attacker.name}'s next turn!",
                )
            if (
                attack.id == "ram"
                and block.ram_prone_max_sizes
                and defender.size in block.ram_prone_max_sizes
                and "prone" not in defender.condition_immunities
            ):
                if "prone" not in defender.conditions:
                    defender.conditions.append("prone")
                self._push_log(
                    "buff",
                    actor=attacker.name,
                    target=defender.name,
                    attack_name=attack.name,
                    text=f"{attacker.name}'s Ram slams {defender.name} Prone!",
                )
                self._check_unit_aerial_grounding(defender, dice)
        # Western Wilds SRD 5.2 on-hit traits: Earth Elemental Rock Launch Prone (p. 280) &
        # Giant Boar 20-ft Charge Gore +2d6 Piercing + Prone (p. 346).
        from srd.creatures_western_wilds import WesternWildsBlock
        if isinstance(block, WesternWildsBlock) and attack is not None and not defender.dead and defender.hp > 0:
            if (
                attack.id == "rock_launch"
                and block.rock_launch_prone_max_sizes
                and defender.size in block.rock_launch_prone_max_sizes
                and "prone" not in defender.condition_immunities
            ):
                if "prone" not in defender.conditions:
                    defender.conditions.append("prone")
                self._push_log(
                    "buff",
                    actor=attacker.name,
                    target=defender.name,
                    attack_name=attack.name,
                    text=f"{attacker.name}'s Rock Launch hurls {defender.name} Prone!",
                )
                self._check_unit_aerial_grounding(defender, dice)
            if (
                block.charge_gore is not None
                and attack.id == block.charge_gore.attack_id
                and defender.size in block.charge_gore.max_target_sizes
            ):
                moved_feet = max(0, int(round((attacker.movement_max - attacker.movement_remaining) * 5)))
                if moved_feet >= block.charge_gore.min_move_feet:
                    extra_raw = dice.roll(block.charge_gore.extra_dice, block.charge_gore.extra_die)
                    extra_taken = self._hurt(defender, extra_raw, dice, damage_type="piercing", source=attacker)
                    prone_msg = ""
                    if "prone" not in defender.condition_immunities and defender.hp > 0 and not defender.dead:
                        if "prone" not in defender.conditions:
                            defender.conditions.append("prone")
                        prone_msg = " and slams them Prone"
                        self._check_unit_aerial_grounding(defender, dice)
                    self._push_log(
                        "damage",
                        actor=attacker.name,
                        target=defender.name,
                        damage=extra_taken,
                        attack_name="Charge Gore",
                        text=f"{attacker.name}'s charging Gore deals {extra_taken} extra Piercing damage{prone_msg}!",
                    )
        # Southern Frontier SRD 5.2 on-hit traits: Hill Giant Tree Club Prone & Trash Lob Poisoned (p. 295),
        # Weretiger Bite Lycanthrope Curse (p. 336), Pirate Captain Rapier next-attack Advantage (p. 311).
        from srd.creatures_southern_frontier import SouthernFrontierBlock, set_pirate_rapier_advantage
        if isinstance(block, SouthernFrontierBlock) and attack is not None:
            if block.rapier_grants_next_adv:
                set_pirate_rapier_advantage(attacker, attack.id == "rapier")
            if not defender.dead and defender.hp > 0:
                if (
                    attack.id == "tree_club"
                    and block.tree_club_prone_max_sizes
                    and defender.size in block.tree_club_prone_max_sizes
                    and "prone" not in defender.condition_immunities
                ):
                    if "prone" not in defender.conditions:
                        defender.conditions.append("prone")
                    self._push_log(
                        "buff",
                        actor=attacker.name,
                        target=defender.name,
                        attack_name=attack.name,
                        text=f"{attacker.name}'s Tree Club slams {defender.name} Prone!",
                    )
                    self._check_unit_aerial_grounding(defender, dice)
                if (
                    attack.id == "trash_lob"
                    and block.trash_lob_poisoned
                    and "poisoned" not in defender.condition_immunities
                ):
                    ends = 2 if self._is_own_turn(defender) else 1
                    self._add_status(
                        attacker,
                        defender,
                        "hill_giant_trash_lob",
                        ["poisoned"],
                        rounds=10,
                        target_turn_ends=ends,
                    )
                    self._push_log(
                        "buff",
                        actor=attacker.name,
                        target=defender.name,
                        attack_name=attack.name,
                        text=f"{attacker.name}'s Trash Lob leaves {defender.name} Poisoned until the end of their next turn!",
                    )
                if (
                    attack.id == "bite"
                    and block.lycanthrope_curse_dc > 0
                    and defender.creature_type == "humanoid"
                ):
                    meta_def = dict(getattr(defender, "spell_modifiers", None) or {})
                    immune_ids = weretiger_curse_immune_ids(defender)
                    if attacker.id not in immune_ids and "weretiger_curse" not in defender.conditions:
                        save = resolve_save(
                            dice,
                            score=defender.constitution,
                            dc=block.lycanthrope_curse_dc,
                            ability="CON",
                            target=defender,
                            source=attacker,
                        )
                        if save.success:
                            immune_ids.append(attacker.id)
                            meta_def["weretiger_curse_immune"] = {"attacker_ids": immune_ids}
                            defender.spell_modifiers = meta_def
                            self._push_log(
                                "save",
                                actor=defender.name,
                                target=attacker.name,
                                attack_name="Weretiger Bite Curse",
                                save_ability="CON",
                                save_dc=block.lycanthrope_curse_dc,
                                save_success=True,
                                text=(
                                    f"{defender.name} resists {attacker.name}'s lycanthropic bite "
                                    f"(DC {block.lycanthrope_curse_dc} CON) and is immune for 24 hours."
                                ),
                            )
                        else:
                            defender.conditions.append("weretiger_curse")
                            self._push_log(
                                "save",
                                actor=defender.name,
                                target=attacker.name,
                                attack_name="Weretiger Bite Curse",
                                save_ability="CON",
                                save_dc=block.lycanthrope_curse_dc,
                                save_success=False,
                                text=(
                                    f"{defender.name} fails a DC {block.lycanthrope_curse_dc} CON save against "
                                    f"{attacker.name}'s Bite and contracts the Weretiger Lycanthrope Curse!"
                                ),
                            )
        # Greywoods & Halfling Shire SRD 5.2 on-hit traits: Fire Elemental Burn -> burning (pp. 281-282)
        from srd.creatures_greywoods_shire import GreywoodsShireBlock
        if (
            isinstance(block, GreywoodsShireBlock)
            and attack is not None
            and block.burn_applies_burning
            and attack.id == "burn"
            and not defender.dead
            and defender.hp > 0
            and "fire" not in defender.damage_immunities
        ):
            if "burning" not in defender.conditions:
                defender.conditions.append("burning")
            self._push_log(
                "buff",
                actor=attacker.name,
                target=defender.name,
                attack_name="Burn",
                text=f"{attacker.name}'s searing touch ignites {defender.name} — Burning (1d4 Fire at start of turn)!",
            )
        # Northeast Wilds & Crimson Hills SRD 5.2 on-hit traits:
        # - Sprite Enchanting Bow -> Charmed until start of sprite's next turn (p. 326)
        # - Ankheg / Giant Ant Queen Bite & Giant Scorpion Claw -> Grappled (pp. 256, 350)
        from srd.creatures_northeast_wilds import NortheastWildsBlock
        if (
            isinstance(block, NortheastWildsBlock)
            and attack is not None
            and not defender.dead
            and defender.hp > 0
        ):
            if (
                block.enchanting_bow_charmed
                and attack.id == "enchanting_bow"
                and "charmed" not in defender.condition_immunities
            ):
                if "nw_pixie_bells" in getattr(defender, "conditions", ()):
                    self._push_log(
                        "save",
                        actor=defender.name,
                        target=attacker.name,
                        attack_name="Enchanting Bow",
                        text=f"{defender.name}'s Silvered Bells chime cleanly, shrugging off {attacker.name}'s fey charm.",
                    )
                else:
                    self._add_status(attacker, defender, "sprite_charm", ["charmed"], rounds=10, target_turn_ends=1)
                    self._push_log(
                        "buff",
                        actor=attacker.name,
                        target=defender.name,
                        attack_name="Enchanting Bow",
                        text=f"{attacker.name}'s Enchanting Bow charms {defender.name} until the start of {attacker.name}'s next turn!",
                    )
            if (
                block.grapple_on_hit_dc > 0
                and attack.id in {"bite", "claw", "mandible_crush"}
                and defender.size in {"tiny", "small", "medium", "large"}
                and "grappled" not in defender.condition_immunities
            ):
                if "grappled" not in defender.conditions:
                    defender.conditions.append("grappled")
                meta = dict(getattr(defender, "spell_modifiers", None) or {})
                meta["nw_mandible_grapple"] = {
                    "grappler_id": attacker.id,
                    "escape_dc": int(block.grapple_on_hit_dc),
                }
                defender.spell_modifiers = meta
                self._push_log(
                    "buff",
                    actor=attacker.name,
                    target=defender.name,
                    attack_name=attack.name,
                    text=f"{attacker.name}'s {attack.name} clamps onto {defender.name} — Grappled (escape DC {block.grapple_on_hit_dc})!",
                )
        # Castle Blackmarsh Intrigue & Deeper Undercastle SRD 5.2 on-hit traits:
        # - Assassin Shortsword -> Poisoned until start of assassin's next turn (p. 257)
        # - Mimic Pseudopod -> Adhesive Grappled DC 13 (p. 306)
        # - Vampire Spawn Claw -> Grappled DC 13 (p. 332)
        # - Shadow Draining Swipe -> -1d4 STR drain (p. 320)
        # - Clay Golem Slam -> Acid HP-max reduction (p. 271)
        from srd.creatures_castle_intrigue import CastleIntrigueBlock
        if (
            isinstance(block, CastleIntrigueBlock)
            and attack is not None
            and not defender.dead
            and defender.hp > 0
        ):
            if (
                block.poisoned_on_hit
                and attack.id == "shortsword"
                and "poisoned" not in defender.condition_immunities
            ):
                if "ci_antitoxin_tonic" in getattr(defender, "conditions", ()):
                    self._push_log(
                        "save",
                        actor=defender.name,
                        target=attacker.name,
                        attack_name="Venom Blade",
                        text=f"{defender.name}'s Thoth Antitoxin Draught neutralizes {attacker.name}'s blade venom!",
                    )
                else:
                    self._add_status(attacker, defender, "assassin_poison", ["poisoned"], rounds=10, target_turn_ends=1)
                    self._push_log(
                        "buff",
                        actor=attacker.name,
                        target=defender.name,
                        attack_name="Shortsword Venom",
                        text=f"{attacker.name}'s venomous blade leaves {defender.name} Poisoned until the start of {attacker.name}'s next turn!",
                    )
            if (
                block.adhesive_grapple_dc > 0
                and attack.id == "pseudopod"
                and defender.size in {"tiny", "small", "medium", "large"}
                and "grappled" not in defender.condition_immunities
            ):
                if "grappled" not in defender.conditions:
                    defender.conditions.append("grappled")
                meta = dict(getattr(defender, "spell_modifiers", None) or {})
                meta["ci_adhesive_grapple"] = {"grappler_id": attacker.id, "escape_dc": int(block.adhesive_grapple_dc)}
                defender.spell_modifiers = meta
                self._push_log(
                    "buff",
                    actor=attacker.name,
                    target=defender.name,
                    attack_name="Adhesive Pseudopod",
                    text=f"{attacker.name}'s Adhesive Pseudopod glues {defender.name} fast — Grappled (escape DC {block.adhesive_grapple_dc} with Disadvantage)!",
                )
            if (
                block.claw_grapple_dc > 0
                and attack.id == "claw"
                and defender.size in {"tiny", "small", "medium"}
                and "grappled" not in defender.condition_immunities
            ):
                if "grappled" not in defender.conditions:
                    defender.conditions.append("grappled")
                meta = dict(getattr(defender, "spell_modifiers", None) or {})
                meta["ci_vampire_grapple"] = {"grappler_id": attacker.id, "escape_dc": int(block.claw_grapple_dc)}
                defender.spell_modifiers = meta
                self._push_log(
                    "buff",
                    actor=attacker.name,
                    target=defender.name,
                    attack_name="Claw",
                    text=f"{attacker.name}'s claws lock onto {defender.name} — Grappled (escape DC {block.claw_grapple_dc})!",
                )
            if block.str_drain_die > 0 and attack.id == "draining_swipe":
                str_loss = dice.roll(1, block.str_drain_die)
                meta = dict(getattr(defender, "spell_modifiers", None) or {})
                # A dict, because `Unit.spell_modifiers` is `dict[str, dict]`. Older arenas hold a number.
                prior = meta.get("ci_str_drain") or 0
                prior_drain = int(prior.get("amount", 0) if isinstance(prior, dict) else prior)
                strength_before = defender.strength
                defender.strength = max(1, defender.strength - str_loss)
                meta["ci_str_drain"] = {"amount": prior_drain + strength_before - defender.strength}
                defender.spell_modifiers = meta
                self._push_log(
                    "damage",
                    actor=attacker.name,
                    target=defender.name,
                    damage=str_loss,
                    attack_name="Draining Swipe",
                    text=f"{attacker.name}'s Draining Swipe saps {str_loss} Strength from {defender.name} (Strength now {defender.strength})!",
                )
            if block.slam_acid_max_hp_drain and attack.id == "slam":
                acid_drain = dice.roll(1, 12)
                if "ci_vault_anchor_ward" in getattr(defender, "conditions", ()) or self._aura_of_life_protects(defender):
                    self._push_log(
                        "save",
                        actor=defender.name,
                        target=attacker.name,
                        attack_name="Clay Golem Slam",
                        text=f"{defender.name}'s ward shields their Hit Point maximum from {attacker.name}'s caustic Slam!",
                    )
                else:
                    self._drain_log(attacker, defender, self._native_reduce_hp_max(defender, acid_drain), "Clay Golem Acid Slam")
        effect = attack.on_hit if attack else None
        if effect is None or defender.dead or defender.hp <= 0:
            return
        if (defender.creature_type in effect.exempt_creature_types
                or defender.species_id in effect.exempt_species
                or effect.condition in defender.condition_immunities):
            self._push_log('save', actor=defender.name,
                           text=f'The {attack.name} cannot leave {defender.name} {effect.condition.title()}.')
            return
        score = getattr(defender, {'CON': 'constitution'}[effect.ability])
        save = resolve_save(dice, score=score, dc=effect.dc, ability=effect.ability,
                            target=defender, condition=effect.condition, botanical_context=self.botanical_context)
        self._push_log('save', actor=defender.name,
                       text=(f'{defender.name} succeeds on a Constitution save against the {attack.name}.'
                             if save.success else
                             f'{defender.name} fails a Constitution save against the {attack.name} and is '
                             f'{effect.condition.title()} until the end of their next turn.'),
                       save_ability=effect.ability, save_dc=effect.dc, save_success=save.success)
        if save.success:
            return
        # Ends at the end of the target's NEXT turn (not the current one).
        ends = 2 if self._is_own_turn(defender) else 1
        self._add_status(attacker, defender, 'block_' + attack.id, [effect.condition, 'incapacitated'],
                         rounds=10**6, target_turn_ends=ends)

    def _prep_damage_on_hit(self, attacker, defender, dice):
        """Extra damage on a hit from an armed regional preparation (original items).

        Returns its log entries instead of leaving them in the log. The caller puts them back
        with `_release_log` after the attack line, or they read as part of the strike before.
        """
        from srd.creatures_greywoods_shire import is_water_susceptible_fire_elemental

        start = len(self.combat_log)
        weapon_in_hand = self._block_attack(attacker)[1] is None
        for prep, damage_type, name, text in PREP_DAMAGE_ON_HIT:
            if defender.dead or defender.hp <= 0 or prep not in attacker.conditions:
                continue
            # Monsters -> Fire Elemental, Water Susceptibility (p. 282), rules/SRD_CC_v5.2.pdf.
            if not (is_water_susceptible_fire_elemental(defender) if prep == "gw_viz_flask" else weapon_in_hand):
                continue
            dealt = self._hurt(defender, dice.roll(1, 6), dice, damage_type=damage_type, source=attacker)
            self._push_log(
                "damage",
                actor=attacker.name,
                target=defender.name,
                damage=dealt,
                attack_name=name,
                text=text.format(attacker=attacker.name, defender=defender.name, dealt=dealt),
            )
        held = self.combat_log[start:]
        del self.combat_log[start:]
        self._combat_log_seq -= len(held)
        return held

    def _release_log(self, held):
        for entry in held:
            self._combat_log_seq += 1
            self.combat_log.append(entry.model_copy(update={"seq": self._combat_log_seq}))

    def _block_drain(self, attacker, defender, taken):
        """Specter Life Drain: on a hit, the target's Hit Point maximum decreases
        by the damage taken (srd/drain.py states the player-chosen amount)."""
        block, attack = self._block_attack(attacker)
        if attack is None or attack.id not in getattr(block, 'drain_attacks', ()) or taken <= 0:
            return
        self._drain_log(attacker, defender, self._native_reduce_hp_max(defender, taken), attack.name)

    def _drain_log(self, attacker, defender, applied, name):
        if not applied:
            return
        dead = ' and dies' if defender.dead and defender.hp_max <= 0 else ''
        self._push_log('damage', actor=attacker.name, target=defender.name,
                       text=f"{name}: {defender.name}'s Hit Point maximum drops by {applied} to "
                            f"{defender.hp_max} until a Long Rest{dead}.")

    def _resolve_block_event(self, pending):
        """One planned Multiattack event naming its stat-block action (BM20)."""
        web_block = getattr(self, '_intercept_monster_web_block_event', None)
        if web_block is not None:
            handled, result = web_block(pending)
            if handled:
                return result
        attacker = self.units.get(pending.attacker_id)
        block = block_for(attacker) if attacker is not None else None
        drain = getattr(block, 'save_drain', None)
        if drain is not None and pending.block_attack == drain.id:
            return self._resolve_save_drain(attacker, self.units.get(pending.defender_id), drain,
                                            multiattack=pending.multiattack)
        from srd.creatures_greywoods_shire import GreywoodsShireBlock
        if (
            isinstance(block, GreywoodsShireBlock)
            and block.constrict is not None
            and pending.block_attack == block.constrict.id
        ):
            return self._resolve_gw_constrict(
                attacker,
                self.units.get(pending.defender_id),
                block.constrict,
                multiattack=pending.multiattack,
            )
        self._use_block_attack(attacker, pending.block_attack)
        self._apply_swarm_bloodied_die(attacker, block)
        return self._try_resolve_combat(pending.attacker_id, pending.defender_id,
                                        opportunity=pending.opportunity, multiattack=pending.multiattack)

    def _resolve_gw_constrict(self, attacker, defender, constrict, *, multiattack):
        """SRD 5.2 Constrict save-grapple (Giant Constrictor Snake p. 347 / Salamander p. 318)."""
        from game_playback import PendingCombat
        from models import CombatTargetResult

        if (
            attacker is None
            or defender is None
            or attacker.hp <= 0
            or defender.dead
            or defender.hp <= 0
            or set(attacker.conditions) & {'incapacitated', 'paralyzed', 'unconscious'}
        ):
            return None
        dist_ft = min(
            chebyshev_distance(a, b) * 5
            for a in attacker.occupied_cells()
            for b in defender.occupied_cells()
        )
        if dist_ft > constrict.reach_feet or defender.size not in constrict.max_target_sizes:
            return None
        if not multiattack:
            if not attacker.action_available:
                return None
            self._consume_action(attacker, magic=False)
        dice = Dice(self.rng)
        adv_vs_beast = (
            attacker.creature_type == 'beast'
            and 'gw_antivenom' in getattr(defender, 'conditions', ())
        )
        save = resolve_save(
            dice,
            score=defender.strength,
            dc=constrict.save_dc,
            ability='STR',
            target=defender,
            source=attacker,
            advantage=adv_vs_beast,
            botanical_context=self.botanical_context,
        )
        taken = 0
        if not save.success:
            bludg = dice.roll(constrict.bludgeoning_dice, constrict.bludgeoning_die) + constrict.bludgeoning_modifier
            taken = self._hurt(defender, bludg, dice, damage_type='bludgeoning', source=attacker)
            if constrict.fire_dice > 0 and defender.hp > 0 and not defender.dead:
                fire_raw = dice.roll(constrict.fire_dice, constrict.fire_die)
                taken += self._hurt(defender, fire_raw, dice, damage_type='fire', source=attacker)
            if defender.hp > 0 and not defender.dead:
                if 'grappled' not in defender.condition_immunities and 'grappled' not in defender.conditions:
                    defender.conditions.append('grappled')
                if (
                    constrict.applies_restrained
                    and 'restrained' not in defender.condition_immunities
                    and 'restrained' not in defender.conditions
                ):
                    defender.conditions.append('restrained')
                meta = dict(getattr(defender, 'spell_modifiers', None) or {})
                meta['gw_constrict_grapple'] = {
                    'grappler_id': attacker.id,
                    'escape_dc': int(constrict.escape_dc),
                    'restrained': bool(constrict.applies_restrained),
                }
                defender.spell_modifiers = meta
        extra_cond = ' and Restrained' if constrict.applies_restrained else ''
        self._push_log(
            'save',
            actor=defender.name,
            target=attacker.name,
            damage=taken,
            attack_name=constrict.name,
            save_ability='STR',
            save_dc=constrict.save_dc,
            save_success=save.success,
            text=(
                f"{defender.name} wriggles free of {attacker.name}'s {constrict.name} (DC {constrict.save_dc} STR)."
                if save.success
                else f"{attacker.name}'s {constrict.name} coils around {defender.name} for {taken} damage — Grappled{extra_cond} (escape DC {constrict.escape_dc})!"
            ),
        )
        origin = (attacker.position.x, attacker.position.y)
        target = (defender.position.x, defender.position.y)
        attacker.facing, defender.facing = facing_toward(origin, target), facing_toward(target, origin)
        outcome = 'miss' if save.success else 'hit'
        return PendingCombat(
            id=self._next_playback_id(),
            attacker_id=attacker.id,
            defender_id=defender.id,
            attacker_facing=attacker.facing,
            defender_facing=defender.facing,
            outcome=outcome,
            damage=taken,
            damage_type='bludgeoning',
            resolved=True,
            delivery='melee',
            attack_name=constrict.name,
            save_ability='STR',
            save_dc=constrict.save_dc,
            save_success=save.success,
            multiattack=multiattack,
            target_results=[
                CombatTargetResult(
                    unit_id=defender.id,
                    damage=taken,
                    damage_type='bludgeoning',
                    outcome=outcome,
                    save_success=save.success,
                    downed=defender.hp <= 0,
                )
            ],
        )

    def _resolve_save_drain(self, attacker, defender, drain, *, multiattack):
        """Wight Life Drain: DC 13 Constitution save by one creature within 5 ft;
        failure takes 1d8 + 2 Necrotic and its maximum drops by the damage taken."""
        from combat import can_attack_target, facing_toward
        from game_playback import PendingCombat
        if (attacker is None or defender is None or attacker.hp <= 0 or defender.dead or defender.hp <= 0
                or set(attacker.conditions) & {'incapacitated', 'paralyzed', 'unconscious'}):
            return None
        block = block_for(attacker)
        reach = next(a.id for a in block.attacks if a.kind == 'melee' and a.reach_feet >= drain.reach_feet)
        self._use_block_attack(attacker, reach)  # A 5-foot reach profile for the range check
        if not can_attack_target(self.grid, attacker, defender, self._occupied(except_unit_id=attacker.id),
                                 self.units.values(), botanical_context=getattr(self, 'botanical_context', None)):
            return None
        if not multiattack:
            if not attacker.action_available:
                return None
            self._consume_action(attacker, magic=False)
        dice = Dice(self.rng)
        save = resolve_save(dice, score=defender.constitution, dc=drain.dc, ability=drain.ability,
                            target=defender, botanical_context=self.botanical_context)
        taken = 0
        if not save.success:
            amount = dice.roll(drain.dice, drain.die) + drain.modifier
            taken = self._hurt(defender, amount, dice, damage_type=drain.damage_type, source=attacker)
        self._push_log('save', actor=defender.name,
                       text=(f'{defender.name} succeeds on a Constitution save against {drain.name}.'
                             if save.success else
                             f'{defender.name} fails a Constitution save against {drain.name} and takes '
                             f'{taken} {drain.damage_type.title()} damage.'),
                       save_ability=drain.ability, save_dc=drain.dc, save_success=save.success)
        if taken:
            self._drain_log(attacker, defender, self._native_reduce_hp_max(defender, taken), drain.name)
        origin = (attacker.position.x, attacker.position.y)
        target = (defender.position.x, defender.position.y)
        attacker.facing, defender.facing = facing_toward(origin, target), facing_toward(target, origin)
        from models import CombatTargetResult
        outcome = 'miss' if save.success else 'hit'
        return PendingCombat(id=self._next_playback_id(), attacker_id=attacker.id, defender_id=defender.id,
                             attacker_facing=attacker.facing, defender_facing=defender.facing,
                             outcome=outcome, damage=taken, damage_type=drain.damage_type, resolved=True,
                             delivery='melee', attack_name=drain.name, save_ability=drain.ability,
                             save_dc=drain.dc, save_success=save.success, multiattack=multiattack,
                             target_results=[CombatTargetResult(unit_id=defender.id, damage=taken,
                                 damage_type=drain.damage_type, outcome=outcome,
                                 save_success=save.success, downed=defender.hp <= 0)])

    def _undead_fortitude(self, unit, amount, components, critical, hp_before, dice):
        """Zombie: damage to 0 HP allows a DC 5 + damage Constitution save, unless
        the damage is Radiant or from a Critical Hit; success leaves 1 HP."""
        block = block_for(unit)
        if (block is None or 'undead_fortitude' not in block.traits or hp_before <= 0
                or unit.hp > 0 or amount <= 0 or critical
                or any(kind == 'radiant' and value > 0 for value, kind in components)):
            return
        save = resolve_save(dice, score=unit.constitution, dc=5 + amount, ability='CON', target=unit, botanical_context=self.botanical_context)
        self._push_log('save', actor=unit.name,
                       text=(f'{unit.name} succeeds on an Undead Fortitude save and drops to 1 Hit Point instead.'
                             if save.success else f'{unit.name} fails its Undead Fortitude save.'),
                       save_ability='CON', save_dc=5 + amount, save_success=save.success)
        if save.success:
            unit.hp = 1

    # ------------------------------------------------------------ planning
    def _block_parry_reaction(self, attacker, defender, result):
        """Monster AC Reactions: Archmage Protective Magic, Shield Guardian Protection & Parry."""
        if not defender.stat_block or result.outcome != 'hit' or result.critical:
            return result
        block = block_for(defender)
        from srd.creatures_dragon_mountain import (
            DragonMountainBlock,
            resolve_protective_magic_shield,
            resolve_shield_guardian_protection,
        )
        # SRD 5.2 Shield Guardian Protection (+5 AC to bound master within 5 ft, p. 320).
        if defender.hp > 0 and not defender.dead:
            for ally in sorted(self.units.values(), key=lambda u: u.id):
                if ally.id == defender.id or ally.controller != defender.controller or ally.dead or ally.hp <= 0:
                    continue
                ally_block = block_for(ally)
                if not isinstance(ally_block, DragonMountainBlock) or ally_block.shield_guardian is None:
                    continue
                dm_meta = (getattr(ally, "spell_modifiers", None) or {}).get("dragon_mountain_traits") or {}
                if dm_meta.get("bound_master_id") != defender.id:
                    continue
                dist_ft = min(
                    chebyshev_distance(a, b) * 5
                    for a in ally.occupied_cells()
                    for b in defender.occupied_cells()
                )
                ok_prot, boosted_ac = resolve_shield_guardian_protection(
                    ally,
                    defender,
                    result.d20_total,
                    result.target_ac,
                    distance_feet=dist_ft,
                    is_critical=bool(result.critical),
                )
                if ok_prot:
                    self._push_log(
                        "buff",
                        actor=ally.name,
                        target=defender.name,
                        attack_name="Protection",
                        text=(
                            f"{ally.name} interposes its golden frame (Protection +5 AC to {boosted_ac}), "
                            f"deflecting {attacker.name}'s attack from {defender.name}!"
                        ),
                    )
                    return replace(result, outcome="miss", damage=0, damage_faces=(), target_ac=boosted_ac)
        # SRD 5.2 Archmage / Naomi Protective Magic (Shield +5 AC vs any hit, p. 302).
        if (
            isinstance(block, DragonMountainBlock)
            and block.protective_magic_uses > 0
            and defender.hp > 0
            and not defender.dead
            and not (set(defender.conditions) & {'incapacitated', 'paralyzed', 'stunned', 'unconscious'})
        ):
            ok_shield, boosted_ac = resolve_protective_magic_shield(
                defender,
                result.d20_total,
                result.target_ac,
                is_critical=bool(result.critical),
            )
            if ok_shield:
                self._push_log(
                    "buff",
                    actor=defender.name,
                    target=attacker.name,
                    attack_name="Protective Magic (Shield)",
                    text=(
                        f"{defender.name} snaps a Protective Magic Shield (+5 AC to {boosted_ac}), "
                        f"turning {attacker.name}'s attack aside!"
                    ),
                )
                return replace(result, outcome="miss", damage=0, damage_faces=(), target_ac=boosted_ac)
        if attacker.attack_kind != 'melee':
            return result
        if (defender.hp <= 0 or defender.dead or not defender.reaction_available
                or set(defender.conditions) & {'incapacitated', 'paralyzed', 'stunned', 'unconscious'}):
            return result
        from srd.creatures_borders import BordersBlock, resolve_parry_reaction
        from srd.creatures_ostrobard import OstrobardBlock, resolve_ostrobard_parry
        from srd.creatures_raven import RavenBlock, resolve_parry as resolve_raven_parry
        from srd.creatures_vasan import VasanBlock, resolve_vasan_parry
        if isinstance(block, OstrobardBlock) and block.parry_ac_bonus > 0:
            triggered, bonus = resolve_ostrobard_parry(defender, result.d20_total)
            if not triggered:
                return result
            boosted_ac = result.target_ac + bonus
            self._push_log(
                'buff',
                actor=defender.name,
                target=attacker.name,
                attack_name='Parry',
                text=f"{defender.name} uses Parry (+{bonus} AC to {boosted_ac}), turning {attacker.name}'s strike into a miss.",
            )
            return replace(result, outcome='miss', damage=0, damage_faces=(), target_ac=boosted_ac)
        if isinstance(block, VasanBlock):
            # X1 Vasan Parry (+2/+3/+4 AC vs one melee hit; never a Critical Hit), creatures_vasan.py.
            triggered, boosted_ac, _ = resolve_vasan_parry(
                block,
                attack_total=result.d20_total,
                base_ac=result.target_ac,
                is_melee_attack=True,
                is_critical=bool(result.critical),
                reaction_available=defender.reaction_available,
                holding_weapon=not defender.dropped_weapon,
            )
            if not triggered:
                return result
            defender.reaction_available = False
            self._push_log(
                'buff',
                actor=defender.name,
                target=attacker.name,
                attack_name='Parry',
                text=f"{defender.name} uses Parry (+{boosted_ac - result.target_ac} AC to {boosted_ac}), turning {attacker.name}'s strike into a miss.",
            )
            return replace(result, outcome='miss', damage=0, damage_faces=(), target_ac=boosted_ac)
        if isinstance(block, BordersBlock) and block.parry_ac_bonus > 0:
            parry_b = resolve_parry_reaction(
                defender_ac=result.target_ac,
                attack_total=result.d20_total,
                block=block,
                holding_weapon=not defender.dropped_weapon,
                has_reaction=defender.reaction_available,
            )
            if not parry_b.used or not parry_b.caused_miss:
                return result
            defender.reaction_available = False
            bonus = parry_b.effective_ac - result.target_ac
            self._push_log(
                'buff',
                actor=defender.name,
                target=attacker.name,
                attack_name='Parry',
                text=f"{defender.name} uses Parry (+{bonus} AC to {parry_b.effective_ac}), turning {attacker.name}'s strike into a miss.",
            )
            return replace(result, outcome='miss', damage=0, damage_faces=(), target_ac=parry_b.effective_ac)
        if isinstance(block, RavenBlock) and block.parry is not None:
            triggered, boosted_ac, turned_miss = resolve_raven_parry(
                block,
                attack_total=result.d20_total,
                base_ac=result.target_ac,
                is_melee_attack=True,
                is_critical=bool(result.critical),
                reaction_available=defender.reaction_available,
                holding_weapon=not defender.dropped_weapon,
            )
            if not triggered or not turned_miss:
                return result
            defender.reaction_available = False
            bonus = boosted_ac - result.target_ac
            self._push_log(
                'buff',
                actor=defender.name,
                target=attacker.name,
                attack_name='Parry',
                text=f"{defender.name} uses Parry (+{bonus} AC to {boosted_ac}), turning {attacker.name}'s strike into a miss.",
            )
            return replace(result, outcome='miss', damage=0, damage_faces=(), target_ac=boosted_ac)
        parry = resolve_parry(
            block,
            attack_total=result.d20_total,
            base_ac=result.target_ac,
            is_melee_attack=True,
            is_critical=bool(result.critical),
            reaction_available=defender.reaction_available,
            holding_weapon=not defender.dropped_weapon,
        )
        if not parry.triggered:
            return result
        defender.reaction_available = False
        bonus = parry.effective_ac - result.target_ac
        self._push_log(
            'buff',
            actor=defender.name,
            target=attacker.name,
            attack_name='Parry',
            text=f'{defender.name} uses Parry (+{bonus} AC to {parry.effective_ac}), turning {attacker.name}\'s strike into a miss.',
        )
        return replace(result, outcome='miss', damage=0, damage_faces=(), target_ac=parry.effective_ac)

    # ------------------------------------------------------------ Borders SRD 5.2 live traits
    def _find_adjacent_spawn_tile(self, anchor, *, footprint: int = 1) -> tuple[int, int] | None:
        """Find nearest walkable unoccupied tile adjacent to `anchor` for Troll Limb / Ooze Split."""
        occupied = self._occupied()
        anchor_cells = set(anchor.occupied_cells())
        candidates: list[tuple[int, int, int]] = []
        seen: set[tuple[int, int]] = set()
        for ax, ay in sorted(anchor_cells):
            for radius in (1, 2):
                for dx in range(-radius, radius + 1):
                    for dy in range(-radius, radius + 1):
                        if dx == 0 and dy == 0:
                            continue
                        tx, ty = ax + dx, ay + dy
                        if (tx, ty) in seen:
                            continue
                        seen.add((tx, ty))
                        cells = [(tx + fx, ty + fy) for fy in range(footprint) for fx in range(footprint)]
                        if all(self.grid.is_walkable(cx, cy, occupied) for cx, cy in cells):
                            dist = min(chebyshev_distance((cx, cy), (tx, ty)) for cx, cy in anchor_cells)
                            candidates.append((dist, ty, tx))
        if not candidates:
            return None
        candidates.sort()
        _, best_y, best_x = candidates[0]
        return best_x, best_y

    def _insert_spawn_in_initiative(self, parent, child_id: str) -> None:
        """Insert a spawned Troll Limb or split Ooze onto the parent's Initiative count."""
        if not self.initiative_order or child_id in self.initiative_order:
            return
        if parent.id in self.initiative_order:
            idx = self.initiative_order.index(parent.id) + 1
            self.initiative_order.insert(idx, child_id)
            if self.initiative_index >= idx:
                self.initiative_index += 1
        else:
            self.initiative_order.append(child_id)
        self.initiative_counts[child_id] = self.initiative_counts.get(parent.id, 10)
        self.initiative_rolls[child_id] = list(self.initiative_rolls.get(parent.id, [10]))

    def _borders_start_turn(self, unit) -> None:
        """SRD 5.2 Troll & Troll Limb Regeneration (p. 330, rules/SRD_CC_v5.2.pdf)."""
        if not unit.stat_block or unit.dead or unit.surrendered or unit.bystander:
            return
        block = block_for(unit)
        from srd.creatures_borders import (
            BordersBlock,
            get_troll_tracker,
            resolve_troll_regeneration_tick,
            save_troll_tracker,
        )
        if not isinstance(block, BordersBlock) or block.regeneration is None:
            return
        was_zero = unit.hp <= 0
        tracker = get_troll_tracker(unit)
        outcome = resolve_troll_regeneration_tick(unit, block, tracker)
        save_troll_tracker(unit, tracker)
        if outcome.died:
            unit.dead = True
            self._observe_native_death(unit, was_dead=False)
            self._push_log(
                'downed',
                actor=unit.name,
                text=f"{unit.name}'s Regeneration is suppressed by Acid or Fire — it dies at 0 Hit Points.",
            )
            return
        if outcome.healed > 0:
            if was_zero and unit.hp > 0:
                from srd.dying import recover_consciousness
                recover_consciousness(unit)
                unit.dropped_weapon = False
                unit.dropped_weapon_at = None
            regrow_note = " and regrows its severed limbs" if outcome.limbs_regrown else ""
            self._push_log(
                'heal',
                actor=unit.name,
                text=f"{unit.name} regenerates {outcome.healed} Hit Points ({unit.hp}/{unit.hp_max}){regrow_note}.",
            )
        elif outcome.was_suppressed:
            self._push_log(
                'buff',
                actor=unit.name,
                text=f"{unit.name}'s Regeneration is suppressed this turn (Acid/Fire).",
            )

    def _borders_end_any_turn(self) -> None:
        """SRD 5.2 Troll Loathsome Limbs (4/Day) at the end of ANY turn (p. 330, rules/SRD_CC_v5.2.pdf)."""
        from models import Unit, Vec3
        from srd.creatures_borders import (
            BORDERS_STANDIN_KINDS,
            TROLL_LIMB,
            BordersBlock,
            apply_borders_block,
            get_troll_tracker,
            resolve_troll_loathsome_limbs,
            save_troll_tracker,
        )
        for troll in sorted(list(self.units.values()), key=lambda u: u.id):
            if not troll.stat_block or troll.dead or troll.hp <= 0 or troll.surrendered:
                continue
            block = block_for(troll)
            if not isinstance(block, BordersBlock) or block.loathsome_limbs_per_day <= 0:
                continue
            tracker = get_troll_tracker(troll)
            if tracker.turn_slashing_damage <= 0:
                continue
            outcome = resolve_troll_loathsome_limbs(troll, block, tracker)
            save_troll_tracker(troll, tracker)
            if not outcome.severed:
                continue
            spawn_xy = self._find_adjacent_spawn_tile(troll, footprint=1)
            if spawn_xy is None:
                self._push_log(
                    'buff',
                    actor=troll.name,
                    text=f"{troll.name} loses a limb (Exhaustion {outcome.exhaustion_levels}, {outcome.uses_remaining}/4 left), though no adjacent space is clear.",
                )
                continue
            seq = tracker.limbs_severed_today
            limb_id = f"{troll.id}_limb_{seq}"
            while limb_id in self.units:
                limb_id += "x"
            limb = Unit(
                id=limb_id,
                name="Troll Limb",
                kind=BORDERS_STANDIN_KINDS["Troll Limb"],
                controller=troll.controller,
                position=Vec3(x=spawn_xy[0], y=spawn_xy[1], z=troll.position.z),
                facing=troll.facing,
            )
            apply_borders_block(limb, TROLL_LIMB)
            self.units[limb_id] = limb
            self._insert_spawn_in_initiative(troll, limb_id)
            self._push_log(
                'spell',
                actor=troll.name,
                target=limb.name,
                attack_name='Loathsome Limbs',
                text=f"{troll.name}'s Loathsome Limbs severs a crawling Troll Limb ({limb.hp} HP)! Exhaustion {outcome.exhaustion_levels} ({outcome.uses_remaining}/4 uses left).",
            )

    def _borders_after_hurt(self, unit, *, raw_components, post_trait, hp_before: int, was_dead: bool) -> None:
        """Apply Borders Troll damage tracking & Ooze Split reaction inside live `_hurt`."""
        if not unit.stat_block or was_dead:
            return
        block = block_for(unit)
        from srd.creatures_borders import (
            BordersBlock,
            apply_borders_block,
            get_troll_tracker,
            record_troll_damage,
            resolve_ooze_split,
            save_troll_tracker,
        )
        if not isinstance(block, BordersBlock):
            return

        # Troll / Troll Limb Regeneration suppression (Acid/Fire) & Loathsome Limbs Slashing tally.
        if block.regeneration is not None or block.loathsome_limbs_per_day > 0:
            tracker = get_troll_tracker(unit)
            changed = False
            for val, kind in post_trait:
                if val > 0 and kind:
                    record_troll_damage(tracker, block, damage_type=kind, amount=val)
                    changed = True
            if changed:
                save_troll_tracker(unit, tracker)
            # SRD 5.2 p. 330: Troll dies ONLY if it starts its turn with 0 HP and doesn't regenerate.
            if block.regeneration is not None and unit.hp <= 0:
                unit.dead = False

        # Ochre Jelly (p. 309) / Black Pudding (pp. 262-263) Reaction Split.
        if block.split is not None and not unit.dead and unit.hp >= block.split.min_hp:
            trigger_dtype = next(
                (
                    kind.strip().lower()
                    for val, kind in raw_components
                    if val > 0 and kind and kind.strip().lower() in block.split.trigger_damage_types
                ),
                None,
            )
            was_bloodied = 0 < hp_before <= (unit.hp_max // 2)
            became_bloodied = (not was_bloodied) and (0 < unit.hp <= (unit.hp_max // 2))
            incap = {'incapacitated', 'paralyzed', 'stunned', 'unconscious'}
            has_reaction = bool(unit.reaction_available) and not bool(set(unit.conditions) & incap)
            split_out = resolve_ooze_split(
                unit,
                block,
                trigger_damage_type=trigger_dtype,
                became_bloodied=became_bloodied,
                has_reaction=has_reaction,
            )
            if split_out.split and len(split_out.children) == 2:
                from models import Unit, Vec3
                child0, child1 = split_out.children[0], split_out.children[1]
                unit.reaction_available = False
                unit.size = child0.size
                unit.footprint_w = unit.footprint_h = child0.footprint_squares
                unit.hp = child0.hp
                unit.hp_max = child0.hp_max
                spawn_xy = self._find_adjacent_spawn_tile(unit, footprint=child1.footprint_squares)
                if spawn_xy is None:
                    spawn_xy = (int(unit.position.x), int(unit.position.y))
                seq = 1
                while f"{unit.id}_split_{seq}" in self.units:
                    seq += 1
                child_id = f"{unit.id}_split_{seq}"
                sibling = Unit(
                    id=child_id,
                    name=f"{unit.name} (Split)",
                    kind=unit.kind,
                    controller=unit.controller,
                    position=Vec3(x=spawn_xy[0], y=spawn_xy[1], z=unit.position.z),
                    facing=unit.facing,
                )
                apply_borders_block(sibling, block)
                sibling.size = child1.size
                sibling.footprint_w = sibling.footprint_h = child1.footprint_squares
                sibling.hp = child1.hp
                sibling.hp_max = child1.hp_max
                sibling.reaction_available = False
                self.units[child_id] = sibling
                self._insert_spawn_in_initiative(unit, child_id)
                self._push_log(
                    'spell',
                    actor=unit.name,
                    attack_name='Split',
                    text=f"{unit.name} splits ({split_out.reason}) into two {child0.size.title()} oozes ({child0.hp} HP each) on the same Initiative!",
                )

    def _borders_corrosive_on_hit(self, attacker, defender, dice, taken: int) -> None:
        """SRD 5.2 Black Pudding Corrosive Form & Dissolving Pseudopod (pp. 262-263, rules/SRD_CC_v5.2.pdf)."""
        from srd.creatures_borders import (
            BordersBlock,
            CorrodedArmorState,
            CorrodedWeaponState,
            get_corroded_armor,
            get_corroded_weapon,
            is_unit_weapon_magical,
            resolve_corrosive_ammunition,
            resolve_corrosive_form_hit,
            resolve_dissolving_pseudopod_hit,
            save_corroded_armor,
            save_corroded_weapon,
        )
        from srd.regional_preps import gear_guarded_from_acid
        # 1. Defender is Black Pudding -> Corrosive Form affects melee/ranged attacker.
        def_block = block_for(defender) if defender.stat_block else None
        if isinstance(def_block, BordersBlock) and def_block.corrosive_form:
            if attacker.attack_kind == 'melee':
                acid_roll = dice.roll(1, 8)
                weapon_name = attacker.attack_name or 'Weapon'
                existing = get_corroded_weapon(attacker)
                if existing is not None and existing.item_id == weapon_name:
                    w_state = existing
                else:
                    w_state = CorrodedWeaponState(
                        item_id=weapon_name,
                        is_magical=is_unit_weapon_magical(attacker),
                    )
                # Holbein Quicklime keeps the acid off the weapon; the splash still burns.
                outcome = resolve_corrosive_form_hit(
                    w_state,
                    acid_roll_d8=acid_roll,
                    dealt_damage=(taken > 0 and not gear_guarded_from_acid(attacker)),
                )
                if outcome.weapon_penalty_applied:
                    save_corroded_weapon(attacker, w_state)
                recoil = self._hurt(attacker, outcome.acid_recoil_damage, dice, damage_type='acid', source=defender)
                self._push_log(
                    'damage',
                    actor=defender.name,
                    target=attacker.name,
                    damage=recoil,
                    attack_name='Corrosive Form',
                    text=f"{defender.name}'s Corrosive Form splashes {attacker.name} for {recoil} Acid damage.",
                )
                if outcome.weapon_penalty_applied:
                    if outcome.weapon_destroyed:
                        # Fallback to Unarmed Strike so hero is never softlocked when nonmagical blade dissolves.
                        attacker.attack_name = 'Unarmed Strike'
                        attacker.damage_dice = 0
                        attacker.damage_die = 4
                        attacker.damage_modifier = max(1, 1 + ((attacker.strength - 10) // 2))
                        attacker.damage_type = 'bludgeoning'
                        attacker.weapon_properties = []
                        self._push_log(
                            'damage',
                            actor=defender.name,
                            target=attacker.name,
                            attack_name='Corrosive Form',
                            text=f"{attacker.name}'s {w_state.item_id} corrodes to -5 and dissolves completely!",
                        )
                    else:
                        self._push_log(
                            'damage',
                            actor=defender.name,
                            target=attacker.name,
                            attack_name='Corrosive Form',
                            text=f"{attacker.name}'s {w_state.item_id} corrodes ({outcome.new_attack_penalty} to attacks; Mending can repair it).",
                        )
            elif attacker.attack_kind == 'ranged_weapon':
                if resolve_corrosive_ammunition(
                    is_magical=is_unit_weapon_magical(attacker),
                    dealt_damage=(taken > 0 and not gear_guarded_from_acid(attacker)),
                ):
                    self._push_log(
                        'damage',
                        actor=defender.name,
                        target=attacker.name,
                        attack_name='Corrosive Form',
                        text=f"{attacker.name}'s nonmagical ammunition dissolves inside {defender.name}.",
                    )

        # 2. Attacker is Black Pudding -> Dissolving Pseudopod corrodes worn nonmagical armor.
        atk_block = block_for(attacker) if attacker.stat_block else None
        if isinstance(atk_block, BordersBlock) and atk_block.dissolving_armor_on_hit and not defender.dead:
            wearing_armor = (
                getattr(defender, 'armor_category', 'none') in {'light', 'medium', 'heavy'}
                or defender.armor_class > 10
            )
            if (wearing_armor and getattr(defender, 'armor_category', 'none') != 'none'
                    and not gear_guarded_from_acid(defender)):
                existing_armor = get_corroded_armor(defender)
                if existing_armor is not None:
                    a_state = existing_armor
                else:
                    a_state = CorrodedArmorState(
                        item_id=f"{defender.armor_category}_armor",
                        base_ac=max(10, defender.armor_class),
                        is_magical=bool(defender.spell_modifiers.get('armor_magical')),
                    )
                armor_out = resolve_dissolving_pseudopod_hit(a_state)
                if armor_out.armor_penalty_applied:
                    save_corroded_armor(defender, a_state)
                    if armor_out.armor_destroyed:
                        self._push_log(
                            'damage',
                            actor=attacker.name,
                            target=defender.name,
                            attack_name='Dissolving Pseudopod',
                            text=f"{attacker.name}'s acid dissolves {defender.name}'s armor completely (reduced to AC {armor_out.effective_ac})!",
                        )
                    else:
                        self._push_log(
                            'damage',
                            actor=attacker.name,
                            target=defender.name,
                            attack_name='Dissolving Pseudopod',
                            text=f"{attacker.name}'s acid corrodes {defender.name}'s armor ({a_state.ac_penalty} AC, base {armor_out.effective_ac}; Mending can repair it).",
                        )

    # ------------------------------------------------------------ Vasan SRD 5.2 live traits

    def _vasan_on_hit(self, attacker, defender) -> None:
        """Animals -> Giant Crab, Claw (p. 347, rules/SRD_CC_v5.2.pdf): on a hit, a Medium or
        smaller target has the Grappled condition (escape DC 11) from one of two claws.
        The X1 Reef Crab Matriarch (creatures_vasan.py) reuses the same chassis."""
        if not attacker.stat_block or defender.dead or defender.hp <= 0:
            return
        block = block_for(attacker)
        spec = getattr(block, 'claw_grapple', None)
        from srd.creatures_vasan import ClawGrappleSpec as VasanClawGrappleSpec, resolve_giant_crab_claw_grapple
        if not isinstance(spec, VasanClawGrappleSpec) or attacker.attack_kind != 'melee':
            return
        from srd.grapple import apply_grapple, held_by
        held = [u.id for u in held_by(attacker, self.units.values())]
        outcome = resolve_giant_crab_claw_grapple(
            block, target_size=defender.size, currently_grappled_ids=held, target_id=defender.id)
        if not outcome.grappled or outcome.reason == 'already_grappled':
            return
        try:
            apply_grapple(attacker, defender, self.units.values(), dc=spec.escape_dc,
                          free_hands=spec.max_grapples)
        except ValueError:
            return
        self._push_log('buff', actor=attacker.name, target=defender.name, attack_name='Claw',
                       text=f"{attacker.name}'s claw clamps {defender.name}: Grappled (escape DC {spec.escape_dc}).")

    def _vasan_holmgang_yield(self) -> bool:
        """Honor holmgang (GRILL_DECISIONS.md Q3): the duel leader yields at <= 25% HP and
        the hearth-guard stands down with them (creatures_vasan.check_holmgang_yield)."""
        leader = self.units.get(getattr(self, 'holmgang_leader_id', None) or '')
        if leader is None or leader.surrendered or leader.hp <= 0:
            return False
        from srd.creatures_vasan import check_holmgang_yield
        outcome = check_holmgang_yield(block_for(leader), hp=leader.hp, hp_max=leader.hp_max, mode='holmgang')
        if not outcome.yielded:
            return False
        for unit in self._living('ai'):
            unit.surrendered = True
        self.combat_surrendered = True
        self._push_log('check', actor=leader.name,
                       text=f"{leader.name} lowers their weapon and yields the holmgang at {leader.hp} HP; "
                            f"the hearth-guard stands down.")
        return True

    # ------------------------------------------------------------ Raven SRD 5.2 live traits & Fire gear

    def _raven_start_turn(self, unit) -> None:
        """Start-of-turn Hydra Reactive Heads / Burning hazard ticks (SRD 5.2 pp. 178, 297)."""
        if unit.dead or unit.surrendered or unit.bystander:
            return
        from srd.creatures_raven import (
            RavenBlock,
            get_hydra_state,
            resolve_hydra_start_of_turn,
            save_hydra_state,
        )

        block = block_for(unit) if unit.stat_block else None
        if isinstance(block, RavenBlock) and block.multiple_heads is not None and block.id == "hydra":
            state = get_hydra_state(unit)
            if "burning" in unit.conditions and not state.burning:
                state.burning = True
            burn_dmg, new_hp = resolve_hydra_start_of_turn(
                state,
                hp=unit.hp,
                dice=Dice(self.rng),
                spec=block.multiple_heads,
            )
            if state.oil_coated_rounds <= 0 and "oil_coated" in unit.conditions:
                unit.conditions = [c for c in unit.conditions if c != "oil_coated"]
            save_hydra_state(unit, state)
            if burn_dmg > 0:
                unit.hp = new_hp
                self._push_log(
                    "damage",
                    actor="Burning",
                    target=unit.name,
                    damage=burn_dmg,
                    text=f"{unit.name} is Burning and takes {burn_dmg} Fire damage (regrowth suppressed).",
                )
                if unit.hp <= 0:
                    unit.hp = 0
                    unit.dead = True
                    self._observe_native_death(unit, was_dead=False)
            return
        if "burning" in unit.conditions and unit.hp > 0:
            dice = Dice(self.rng)
            dmg = self._hurt(unit, dice.roll(1, 4), dice, damage_type="fire")
            self._push_log(
                "damage",
                actor="Burning",
                target=unit.name,
                damage=dmg,
                text=f"{unit.name} is Burning and takes {dmg} Fire damage.",
            )

    def _raven_end_any_turn(self, *, ending_unit_id: str | None = None, ending_side: str | None = None) -> None:
        """Reset Hydra per-turn 25-dmg window at every turn end; regrow heads on Hydra's own turn end."""
        from srd.creatures_raven import (
            RavenBlock,
            get_hydra_state,
            reset_hydra_turn_damage_window,
            resolve_hydra_end_of_turn,
            save_hydra_state,
        )

        for hydra in sorted(list(self.units.values()), key=lambda u: u.id):
            if not hydra.stat_block or hydra.dead or hydra.surrendered:
                continue
            block = block_for(hydra)
            if not isinstance(block, RavenBlock) or block.multiple_heads is None:
                continue
            state = get_hydra_state(hydra)
            is_hydra_turn_end = (
                (ending_unit_id is not None and hydra.id == ending_unit_id)
                or (ending_side is not None and hydra.controller == ending_side)
            )
            if is_hydra_turn_end and hydra.hp > 0 and state.living_heads > 0:
                outcome, new_hp = resolve_hydra_end_of_turn(
                    state,
                    hp=hydra.hp,
                    hp_max=hydra.hp_max,
                    spec=block.multiple_heads,
                )
                hydra.hp = new_hp
                save_hydra_state(hydra, state)
                if outcome.regrew_heads > 0:
                    self._push_log(
                        "heal",
                        actor=hydra.name,
                        text=f"{hydra.name} regrows {outcome.regrew_heads} heads ({outcome.living_heads} living) and regains {outcome.hp_regained} Hit Points!",
                    )
                elif outcome.regrowth_suppressed_by_fire:
                    self._push_log(
                        "buff",
                        actor=hydra.name,
                        text=f"Fire damage suppresses {hydra.name}'s head regrowth this turn ({outcome.living_heads} living).",
                    )
            else:
                reset_hydra_turn_damage_window(state)
                save_hydra_state(hydra, state)

    def _raven_after_hurt(
        self,
        unit,
        *,
        post_trait,
        hp_before: int,
        was_dead: bool,
        hp_damage_taken: int,
    ) -> None:
        """Apply SRD 5.2 Hydra Multiple Heads damage threshold, Fire suppression & Oil ignition."""
        if not unit.stat_block or was_dead:
            return
        from srd.creatures_raven import (
            RavenBlock,
            apply_hydra_damage_event,
            get_hydra_state,
            save_hydra_state,
        )

        block = block_for(unit)
        if not isinstance(block, RavenBlock) or block.multiple_heads is None:
            return
        state = get_hydra_state(unit)
        curr_hp = min(unit.hp_max, unit.hp + max(0, hp_damage_taken))
        if hp_before <= 0:
            curr_hp = 0
        total_oil_bonus = 0
        for val, kind in post_trait:
            if val <= 0 and not kind:
                continue
            outcome, next_hp = apply_hydra_damage_event(
                state,
                hp=curr_hp,
                damage_amount=val,
                damage_type=kind or "",
                spec=block.multiple_heads,
            )
            curr_hp = next_hp
            total_oil_bonus += outcome.oil_bonus_fire_dealt
            if outcome.head_severed:
                self._push_log(
                    "damage",
                    actor="Multiple Heads",
                    target=unit.name,
                    text=f"A head is severed from {unit.name}! ({outcome.living_heads} heads remaining).",
                )
        if total_oil_bonus > 0:
            unit.hp = max(0, unit.hp - total_oil_bonus)
            self._push_log(
                "damage",
                actor="Oil",
                target=unit.name,
                damage=total_oil_bonus,
                text=f"Oil ignites on {unit.name} for {total_oil_bonus} extra Fire damage!",
            )
        if state.oil_coated_rounds <= 0 and "oil_coated" in unit.conditions:
            unit.conditions = [c for c in unit.conditions if c != "oil_coated"]
        if state.living_heads <= 0 or unit.hp <= 0:
            unit.hp = 0
            if not unit.dead:
                unit.dead = True
                if "downed" not in unit.conditions:
                    unit.conditions.append("downed")
                self._push_log(
                    "downed",
                    actor=unit.name,
                    text=f"{unit.name} has zero living heads remaining and dies!",
                )
        save_hydra_state(unit, state)

    def _resolve_fire_gear_throw(self, caster, ability, target):
        """Resolve Alchemist's Fire (p. 94) or Flask of Oil (pp. 98-99) throw vs DEX save."""
        from models import CombatTargetResult, ImpactSpec, ProjectileSpec, Vec2
        from combat import facing_toward, overshoot_tile
        from srd.creatures_raven import (
            RavenBlock,
            fire_gear_throw_dc,
            get_hydra_state,
            save_hydra_state,
        )

        dice = Dice(self.rng)
        dc = fire_gear_throw_dc(caster.dexterity, caster.proficiency_bonus)
        self._spend_cast(caster, ability)
        self._disarm()
        self.show_deployment_zone = False
        origin = Vec2(x=caster.position.x, y=caster.position.y)
        dest = Vec2(x=target.position.x, y=target.position.y)
        saved = self._status_save(target, "DEX", dc)
        dmg = 0
        if not saved and ability.id == "alchemists_fire":
            roll = dice.roll(1, 4)
            dmg = self._hurt(target, roll, dice, damage_type="fire", source=caster)
            if target.hp > 0 and not target.dead:
                if "burning" not in target.conditions:
                    target.conditions.append("burning")
                block = block_for(target) if target.stat_block else None
                if isinstance(block, RavenBlock) and block.multiple_heads is not None:
                    h_state = get_hydra_state(target)
                    h_state.burning = True
                    save_hydra_state(target, h_state)
            self._push_log(
                "damage",
                actor=caster.name,
                target=target.name,
                damage=dmg,
                attack_name=ability.label,
                hit=True,
                text=f"{caster.name}'s Alchemist's Fire shatters on {target.name} for {dmg} Fire damage — {target.name} is Burning!",
            )
            outcome = "hit"
        elif not saved and ability.id == "oil_flask":
            block = block_for(target) if target.stat_block else None
            if isinstance(block, RavenBlock) and block.multiple_heads is not None:
                h_state = get_hydra_state(target)
                h_state.oil_coated_rounds = max(h_state.oil_coated_rounds, 10)
                save_hydra_state(target, h_state)
                if "oil_coated" not in target.conditions:
                    target.conditions.append("oil_coated")
            else:
                self._set_timed(target, "oil_coated", 10, source=caster.id)
            self._push_log(
                "buff",
                actor=caster.name,
                target=target.name,
                attack_name=ability.label,
                hit=True,
                text=f"{caster.name} splashes Oil across {target.name} (+5 Fire damage on next Fire hit).",
            )
            outcome = "hit"
        else:
            self._push_log(
                "attack",
                actor=caster.name,
                target=target.name,
                attack_name=ability.label,
                hit=False,
                text=f"{target.name} evades {caster.name}'s {ability.label}.",
            )
            outcome = "miss"
        facing = facing_toward((origin.x, origin.y), (dest.x, dest.y))
        miss_x, miss_y = overshoot_tile((origin.x, origin.y), (dest.x, dest.y))
        proj = ProjectileSpec(
            style="orb",
            asset="fire_bolt",
            origin=origin,
            target=dest,
            miss_end=Vec2(x=miss_x, y=miss_y),
            facing=facing,
        )
        self._queue_ability_playback(
            caster,
            target,
            ability=ability,
            outcome=outcome,
            damage=dmg,
            damage_type="fire" if ability.id == "alchemists_fire" else "",
            projectile=proj,
            impact=None,
            save_ability="DEX",
            save_dc=dc,
            save_success=saved,
            target_results=[
                CombatTargetResult(
                    unit_id=target.id,
                    damage=dmg,
                    damage_type="fire" if ability.id == "alchemists_fire" else "",
                    outcome=outcome,  # type: ignore[arg-type]
                    save_success=saved,
                    downed=target.hp <= 0,
                )
            ],
        )
        return self.to_state()

    def _resolve_extinguish_burning(self, caster, ability):
        """Spend an Action to end Burning hazard (SRD 5.2 p. 178)."""
        from models import ImpactSpec, Vec2
        from srd.creatures_raven import RavenBlock, get_hydra_state, save_hydra_state

        self._spend_cast(caster, ability)
        self._disarm()
        self.show_deployment_zone = False
        caster.conditions = [c for c in caster.conditions if c != "burning"]
        block = block_for(caster) if caster.stat_block else None
        if isinstance(block, RavenBlock) and block.multiple_heads is not None:
            h_state = get_hydra_state(caster)
            h_state.burning = False
            save_hydra_state(caster, h_state)
        self._push_log(
            "buff",
            actor=caster.name,
            text=f"{caster.name} spends an Action to extinguish the flames.",
        )
        origin = Vec2(x=caster.position.x, y=caster.position.y)
        self._queue_ability_playback(
            caster,
            caster,
            ability=ability,
            outcome="hit",
            impact=ImpactSpec(style="buff", asset=ability.id, origin=origin, target=origin),
            target_ids=[caster.id],
        )
        return self.to_state()

    def _block_create_specter(self, hunter, corpse) -> bool:
        """SRD 5.2 Monsters -> Wraith Create Specter (p. 340, rules/SRD_CC_v5.2.pdf)."""
        from models import Unit, Vec3
        from srd.monsters_v5 import SPECTER, apply_v5_block

        block = block_for(hunter)
        controlled = int(hunter.feature_uses.get('controlled_specters', 0))
        now = getattr(self, 'round_number', 0)
        death_round = getattr(corpse, 'death_round', None)
        stamp = getattr(self, '_native_corpse_stamps', {}).get(corpse.id)
        if stamp is not None:
            death_round = stamp.death_round
        if death_round is None:
            return False
        rounds_since = max(0, now - death_round)
        chk = check_create_specter(
            block,
            wraith_pos=(int(hunter.position.x), int(hunter.position.y)),
            corpse_pos=(int(corpse.position.x), int(corpse.position.y)),
            corpse_dead=bool(corpse.dead),
            corpse_creature_type=corpse.creature_type,
            rounds_since_death=rounds_since,
            controlled_specters=controlled,
            action_available=bool(hunter.action_available),
            corpse_already_raised=('raised_as_specter' in corpse.conditions),
        )
        if not chk.allowed:
            return False

        # Find an unoccupied tile at or adjacent to the corpse for the newly raised Specter.
        occupied = self._occupied()
        spawn_xy = None
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            tx, ty = int(corpse.position.x) + dx, int(corpse.position.y) + dy
            if self.grid.is_walkable(tx, ty, occupied):
                spawn_xy = (tx, ty)
                break
        if spawn_xy is None:
            return False

        self._consume_action(hunter, magic=False)
        corpse.conditions.append('raised_as_specter')
        hunter.feature_uses['controlled_specters'] = controlled + 1
        sid = f'specter_{hunter.id}_{controlled + 1}'
        while sid in self.units:
            sid += 'x'
        specter = Unit(
            id=sid,
            name='Specter',
            kind='specter',
            controller=hunter.controller,
            position=Vec3(x=spawn_xy[0], y=spawn_xy[1], z=0),
            facing=hunter.facing,
        )
        self.units[sid] = apply_v5_block(specter, SPECTER)
        if sid not in self.initiative_order:
            self.initiative_order.append(sid)
            self.initiative_counts[sid] = max(1, self.initiative_counts.get(hunter.id, 10) - 1)
        self._push_log(
            'spell',
            actor=hunter.name,
            target=corpse.name,
            attack_name='Create Specter',
            text=f'{hunter.name} tears a Specter from {corpse.name}\'s remains ({controlled + 1}/7 controlled).',
        )
        return True

    def _block_commanders_order(self, hunter, heroes) -> bool:
        """Darkheart X1 Commander's Order Bonus Action: rally undead ally within 30 ft."""
        if not hunter.bonus_available or not heroes:
            return False
        block = block_for(hunter)
        if getattr(block, 'commander_order', None) is None:
            return False
        incap = {'incapacitated', 'paralyzed', 'stunned', 'unconscious'}
        allies = sorted(
            (u for u in self.units.values()
             if u.id != hunter.id and u.controller == hunter.controller and u.hp > 0 and not u.dead),
            key=lambda u: u.id,
        )
        for ally in allies:
            chk = check_commanders_order(
                block,
                commander_pos=(int(hunter.position.x), int(hunter.position.y)),
                ally_pos=(int(ally.position.x), int(ally.position.y)),
                ally_creature_type=ally.creature_type,
                ally_alive=(ally.hp > 0 and not ally.dead),
                ally_incapacitated=bool(set(ally.conditions) & incap),
                ally_reaction_available=bool(ally.reaction_available),
                bonus_available=bool(hunter.bonus_available),
                effect='reaction_weapon_attack',
            )
            if not chk.allowed:
                continue
            target = next(
                (h for h in sorted(heroes, key=lambda u: (chebyshev_distance(
                    (ally.position.x, ally.position.y), (u.position.x, u.position.y)), u.id))
                 if chebyshev_distance((ally.position.x, ally.position.y), (h.position.x, h.position.y)) <= 1),
                None,
            )
            if target is None:
                continue
            hunter.bonus_available = False
            ally.reaction_available = False
            self._push_log(
                'buff',
                actor=hunter.name,
                target=ally.name,
                attack_name="Commander's Order",
                text=f'{hunter.name} barks an order, driving {ally.name} to strike {target.name} as a Reaction.',
            )
            self._try_resolve_combat(ally.id, target.id, opportunity=True)
            return True
        return False

    def _block_turn_plan(self, hunter, heroes, prey, *, skip_spells: bool = False):
        """Choose this turn's listed action for a stat-block creature.

        Returns the number of attacks to make with the chosen weapon profile
        (0: the action was spent on a spell or nothing else to do).
        """
        block = block_for(hunter)
        if not skip_spells and block.spellcasting and self._block_spells(hunter, block, heroes):
            return 0
        if block.id == 'skeleton':
            melee = self._reaches_melee(hunter, prey)
            self._use_block_attack(hunter, 'shortsword' if melee else 'shortbow')
            return 1
        if block.id == 'wight':
            if self._reaches_melee(hunter, prey, melee='necrotic_sword'):
                self._use_block_attack(hunter, 'necrotic_sword')
                return ['necrotic_sword', block.save_drain.id]
            self._use_block_attack(hunter, 'necrotic_bow')
            return ['necrotic_bow', 'necrotic_bow']
        if block.id == 'wraith':
            for u in sorted(self.units.values(), key=lambda x: x.id):
                if u.dead and u.creature_type == 'humanoid' and self._block_create_specter(hunter, u):
                    return 0
            self._use_block_attack(hunter, 'life_drain')
            return 1
        if block.id == 'darkheart_wraith':
            self._block_commanders_order(hunter, heroes)
            if prey.creature_type != 'undead' and 'life_drain' in getattr(block, 'drain_attacks', ()):
                self._use_block_attack(hunter, 'spectral_greatsword')
                return ['spectral_greatsword', 'life_drain']
            self._use_block_attack(hunter, 'spectral_greatsword')
            return ['spectral_greatsword', 'spectral_greatsword']
        if block.id in {'coven_warlock', 'mage'}:
            self._use_block_attack(hunter, block.attacks[0].id)
            return len(block.multiattack) or 1
        from srd.creatures_borders import BordersBlock
        from srd.creatures_ostrobard import (
            OstrobardBlock,
            resolve_roc_swoop_drop,
            resolve_trampling_charge,
            roll_recharge,
        )
        from srd.creatures_raven import RavenBlock, get_hydra_state, hydra_multiattack_count
        from srd.creatures_vasan import VasanBlock
        if isinstance(block, OstrobardBlock):
            dice = Dice(self.rng)
            meta = dict(getattr(hunter, 'spell_modifiers', None) or {})
            traits_meta = dict(meta.get('ostrobard_traits') or {})
            # SRD 5.2 Centaur Trooper Trampling Charge (Recharge 5-6, p. 269)
            if block.trampling_charge is not None:
                if not traits_meta.get('trampling_charge_ready', False):
                    if roll_recharge(dice, block.trampling_charge.recharge_min):
                        traits_meta['trampling_charge_ready'] = True
                if traits_meta.get('trampling_charge_ready', False) and hunter.bonus_available:
                    # Fire Trampling Charge against nearest Medium-or-smaller hero within movement range
                    eligible_targets = [
                        h for h in heroes
                        if h.hp > 0 and not h.dead and h.size in block.trampling_charge.max_target_sizes
                        and chebyshev_distance((hunter.position.x, hunter.position.y), (h.position.x, h.position.y)) <= max(2, int(hunter.movement_remaining))
                    ]
                    if eligible_targets:
                        charge_target = min(
                            eligible_targets,
                            key=lambda u: (chebyshev_distance((hunter.position.x, hunter.position.y), (u.position.x, u.position.y)), u.id),
                        )
                        hunter.bonus_available = False
                        traits_meta['trampling_charge_ready'] = False
                        res = resolve_trampling_charge(hunter, charge_target, dice, spec=block.trampling_charge)
                        if res.get('eligible'):
                            if res.get('saved'):
                                self._push_log(
                                    'save',
                                    actor=charge_target.name,
                                    target=hunter.name,
                                    attack_name='Trampling Charge',
                                    save_ability='STR',
                                    save_dc=int(res['dc']),
                                    save_success=True,
                                    text=f"{charge_target.name} braces against {hunter.name}'s Trampling Charge (DC {res['dc']} STR save succeeded).",
                                )
                            else:
                                taken = self._hurt(charge_target, int(res['damage']), dice, damage_type='bludgeoning', source=hunter)
                                if res.get('prone') and charge_target.hp > 0 and 'prone' not in charge_target.conditions:
                                    charge_target.conditions.append('prone')
                                self._push_log(
                                    'damage',
                                    actor=hunter.name,
                                    target=charge_target.name,
                                    damage=taken,
                                    attack_name='Trampling Charge',
                                    save_ability='STR',
                                    save_dc=int(res['dc']),
                                    save_success=False,
                                    text=(
                                        f"{hunter.name} crashes through {charge_target.name} with Trampling Charge "
                                        f"for {taken} Bludgeoning damage — {charge_target.name} falls Prone!"
                                    ),
                                )
            # SRD 5.2 Roc Swoop (Recharge 5-6, p. 317) — drop a grappled creature
            if block.roc_swoop is not None:
                if not traits_meta.get('roc_swoop_ready', False):
                    if roll_recharge(dice, block.roc_swoop.recharge_min):
                        traits_meta['roc_swoop_ready'] = True
                grappled_victim = next(
                    (
                        h for h in heroes
                        if h.hp > 0 and not h.dead
                        and isinstance((getattr(h, 'spell_modifiers', None) or {}).get('ostrobard_grapple'), dict)
                        and h.spell_modifiers['ostrobard_grapple'].get('grappler_id') == hunter.id
                    ),
                    None,
                )
                if grappled_victim is not None and traits_meta.get('roc_swoop_ready', False) and hunter.bonus_available:
                    hunter.bonus_available = False
                    traits_meta['roc_swoop_ready'] = False
                    has_ff = bool({'feather_fall', 'feather_fall_charm'} & set(grappled_victim.conditions))
                    drop = resolve_roc_swoop_drop(hunter, grappled_victim, dice, feather_fall_active=has_ff)
                    grappled_victim.spell_modifiers.pop('ostrobard_grapple', None)
                    grappled_victim.conditions = [
                        c for c in grappled_victim.conditions if c not in {'grappled', 'restrained'}
                    ]
                    if drop['mitigated_by']:
                        self._push_log(
                            'buff',
                            actor=grappled_victim.name,
                            target=hunter.name,
                            attack_name='Swoop',
                            text=(
                                f"{hunter.name} Swoops skyward and drops {grappled_victim.name} from {drop['drop_height_feet']} ft — "
                                f"Feather Fall slows the descent for 0 damage!"
                            ),
                        )
                    else:
                        taken = self._hurt(grappled_victim, int(drop['damage']), dice, damage_type='bludgeoning', source=hunter)
                        if drop['prone'] and grappled_victim.hp > 0 and 'prone' not in grappled_victim.conditions:
                            grappled_victim.conditions.append('prone')
                        self._push_log(
                            'damage',
                            actor=hunter.name,
                            target=grappled_victim.name,
                            damage=taken,
                            attack_name='Swoop',
                            text=(
                                f"{hunter.name} Swoops aloft and drops {grappled_victim.name} from {drop['drop_height_feet']} ft "
                                f"for {taken} Bludgeoning falling damage — {grappled_victim.name} lands Prone!"
                            ),
                        )
            meta['ostrobard_traits'] = traits_meta
            hunter.spell_modifiers = meta

            # Roc Multiattack (p. 317): 2x Beak, or Beak + Talons if not yet grappling a creature.
            if block.id == 'roc':
                already_grappling = any(
                    h.hp > 0 and not h.dead
                    and isinstance((getattr(h, 'spell_modifiers', None) or {}).get('ostrobard_grapple'), dict)
                    and h.spell_modifiers['ostrobard_grapple'].get('grappler_id') == hunter.id
                    for h in heroes
                )
                self._use_block_attack(hunter, 'beak')
                return ['beak', 'beak'] if already_grappling else ['beak', 'talons']

            melee_atk = next((a for a in block.attacks if a.kind == 'melee'), block.attacks[0])
            ranged_atk = next((a for a in block.attacks if a.kind != 'melee'), None)
            if ranged_atk is not None and not self._reaches_melee(hunter, prey, melee=melee_atk.id):
                self._use_block_attack(hunter, ranged_atk.id)
                return len(block.multiattack) or 1
            self._use_block_attack(hunter, melee_atk.id)
            return len(block.multiattack) or 1
        from srd.creatures_dragon_mountain import (
            DragonMountainBlock,
            resolve_fire_breath_damage,
            roll_breath_recharge,
        )
        from srd.flight_rules import compute_flyer_altitude_step
        if isinstance(block, DragonMountainBlock):
            dice = Dice(self.rng)
            meta = dict(getattr(hunter, 'spell_modifiers', None) or {})
            dm_meta = dict(meta.get('dragon_mountain_traits') or {})
            # 1. Recharge Cone Fire Breath (5-6) on Young/Adult/Ancient Red Dragon & Chimera.
            if block.fire_breath is not None:
                if not dm_meta.get('fire_breath_ready', False):
                    if roll_breath_recharge(dice, block.fire_breath.recharge_min):
                        dm_meta['fire_breath_ready'] = True
            breath_ready = bool(block.fire_breath is not None and dm_meta.get('fire_breath_ready', False))
            melee_atk = next((a for a in block.attacks if a.kind == 'melee'), block.attacks[0])
            ranged_atk = next((a for a in block.attacks if a.kind != 'melee'), None)

            # 2. Live SRD 5.2 Fire Breath Cone (pp. 270, 315-316) if 1+ living heroes in cone range.
            if breath_ready and block.fire_breath is not None and hunter.action_available:
                in_cone: list = []
                if self.ai_policy == "tactical":
                    from ai_tactical import choose_best_breath_cone
                    cone_choice = choose_best_breath_cone(
                        self, hunter, block.fire_breath.cone_feet, heroes, damage_type="fire"
                    )
                    if cone_choice is not None:
                        aim_xy, hit_heroes, hit_allies = cone_choice
                        hunter.facing = facing_toward(
                            (hunter.position.x, hunter.position.y), aim_xy
                        )
                        in_cone = sorted([*hit_heroes, *hit_allies], key=lambda u: u.id)
                else:
                    cone_steps = max(2, block.fire_breath.cone_feet // 5)
                    in_cone = [
                        h for h in heroes
                        if h.hp > 0 and not h.dead
                        and min(chebyshev_distance(a, b) for a in hunter.occupied_cells() for b in h.occupied_cells()) <= cone_steps
                    ]
                if in_cone:
                    if block.fly_feet > 0:
                        compute_flyer_altitude_step(
                            hunter,
                            prefer_melee=False,
                            melee_reach_feet=melee_atk.reach_feet or 5,
                            breath_or_ranged_ready=True,
                        )
                    dm_meta['fire_breath_ready'] = False
                    meta['dragon_mountain_traits'] = dm_meta
                    hunter.spell_modifiers = meta
                    self._consume_action(hunter, magic=False)
                    raw_roll = dice.roll(block.fire_breath.damage_dice, block.fire_breath.damage_die)
                    for tgt in sorted(in_cone, key=lambda u: u.id):
                        br = resolve_fire_breath_damage(block.fire_breath, tgt, dice, raw_roll=raw_roll)
                        taken = self._hurt(tgt, int(br['damage']), dice, damage_type='fire', source=hunter)
                        self._push_log(
                            'damage',
                            actor=hunter.name,
                            target=tgt.name,
                            damage=taken,
                            attack_name='Fire Breath',
                            save_ability='DEX',
                            save_dc=int(br['dc']),
                            save_success=bool(br['saved']),
                            text=(
                                f"{hunter.name} unleashes a {block.fire_breath.cone_feet}-ft Fire Breath cone "
                                f"(DC {br['dc']} DEX {'saved' if br['saved'] else 'failed'}) — "
                                f"{tgt.name} takes {taken} Fire damage!"
                            ),
                        )
                    if block.id == 'chimera':
                        # SRD 5.2 Chimera p. 270: replaces Claw in Multiattack with Fire Breath (Ram + Bite remain).
                        self._use_block_attack(hunter, 'ram')
                        return ['ram', 'bite']
                    return 0

            meta['dragon_mountain_traits'] = dm_meta
            hunter.spell_modifiers = meta

            # 3. Dryad Charm Monster (DC 14 WIS, p. 279) if uncharmed hero in 30 ft.
            if block.id == 'dryad' and block.charm_monster_dc > 0 and hunter.action_available:
                uncharmed = [
                    h for h in heroes
                    if h.hp > 0 and not h.dead
                    and 'charmed' not in h.conditions
                    and 'charmed' not in h.condition_immunities
                    and chebyshev_distance((hunter.position.x, hunter.position.y), (h.position.x, h.position.y)) <= 6
                ]
                if uncharmed:
                    tgt = min(uncharmed, key=lambda u: (chebyshev_distance((hunter.position.x, hunter.position.y), (u.position.x, u.position.y)), u.id))
                    save = resolve_save(dice, score=tgt.wisdom, dc=block.charm_monster_dc, ability='WIS', target=tgt, condition='charmed', source=hunter)
                    if not save.success:
                        self._add_status(hunter, tgt, 'charm_monster', ['charmed'], rounds=10, target_turn_ends=2)
                    self._push_log(
                        'save',
                        actor=tgt.name,
                        target=hunter.name,
                        attack_name='Charm Monster',
                        save_ability='WIS',
                        save_dc=block.charm_monster_dc,
                        save_success=save.success,
                        text=(
                            f"{tgt.name} resists {hunter.name}'s Charm Monster (DC {block.charm_monster_dc} WIS)."
                            if save.success
                            else f"{hunter.name}'s sylvan glamour binds {tgt.name} — Charmed (DC {block.charm_monster_dc} WIS)!"
                        ),
                    )

            # 4. Generalized aerial altitude management for flying monsters.
            can_melee = self._reaches_melee(hunter, prey, melee=melee_atk.id)
            if block.fly_feet > 0:
                compute_flyer_altitude_step(
                    hunter,
                    prefer_melee=can_melee or (ranged_atk is None),
                    melee_reach_feet=melee_atk.reach_feet or 5,
                    breath_or_ranged_ready=ranged_atk is not None and not can_melee,
                )

            # 5. Exact SRD 5.2 multiattack sequences.
            if block.id == 'chimera':
                self._use_block_attack(hunter, 'ram')
                return ['ram', 'bite', 'claw']
            if block.id == 'wyvern':
                self._use_block_attack(hunter, 'bite')
                return ['bite', 'sting']
            if ranged_atk is not None and (block.attacks[0].kind == 'ranged_spell' or not can_melee):
                self._use_block_attack(hunter, ranged_atk.id)
                return len(block.multiattack) or 1
            self._use_block_attack(hunter, melee_atk.id)
            return len(block.multiattack) or 1
        from srd.creatures_western_wilds import (
            WesternWildsBlock,
            resolve_line_breath_damage,
            roll_acid_breath_recharge,
        )
        if isinstance(block, WesternWildsBlock):
            dice = Dice(self.rng)
            meta = dict(getattr(hunter, 'spell_modifiers', None) or {})
            ww_meta = dict(meta.get('western_wilds_traits') or {})
            if block.line_breath is not None:
                if not ww_meta.get('acid_breath_ready', False):
                    if roll_acid_breath_recharge(dice, block.line_breath.recharge_min):
                        ww_meta['acid_breath_ready'] = True
            breath_ready = bool(block.line_breath is not None and ww_meta.get('acid_breath_ready', False))
            melee_atk = next((a for a in block.attacks if a.kind == 'melee'), block.attacks[0])
            ranged_atk = next((a for a in block.attacks if a.kind != 'melee'), None)

            # 1. Live SRD 5.2 Black Dragon Acid Breath Line (p. 261) if 1+ living heroes in line range.
            if breath_ready and block.line_breath is not None and hunter.action_available:
                line_steps = max(2, block.line_breath.line_feet // 5)
                in_range = [
                    h for h in heroes
                    if h.hp > 0 and not h.dead
                    and min(chebyshev_distance(a, b) for a in hunter.occupied_cells() for b in h.occupied_cells()) <= line_steps
                ]
                if in_range:
                    # Pick best cardinal/diagonal 5-ft wide line aligned with a living hero.
                    origin = (int(hunter.position.x), int(hunter.position.y))
                    best_targets: list = []
                    best_aim = (int(in_range[0].position.x), int(in_range[0].position.y))
                    for primary in sorted(in_range, key=lambda u: u.id):
                        px, py = int(primary.position.x), int(primary.position.y)
                        dx, dy = px - origin[0], py - origin[1]
                        length = max(1.0, (dx * dx + dy * dy) ** 0.5)
                        ux, uy = dx / length, dy / length
                        aligned = []
                        for h in in_range:
                            hx, hy = int(h.position.x) - origin[0], int(h.position.y) - origin[1]
                            proj = hx * ux + hy * uy
                            perp = abs(hx * uy - hy * ux)
                            if 0 < proj <= line_steps + 0.5 and perp <= 0.75:
                                aligned.append(h)
                        if not aligned:
                            aligned = [primary]
                        if len(aligned) > len(best_targets):
                            best_targets = aligned
                            best_aim = (px, py)
                    hunter.facing = facing_toward(origin, best_aim)
                    if block.fly_feet > 0:
                        compute_flyer_altitude_step(
                            hunter,
                            prefer_melee=False,
                            melee_reach_feet=melee_atk.reach_feet or 5,
                            breath_or_ranged_ready=True,
                        )
                    ww_meta['acid_breath_ready'] = False
                    meta['western_wilds_traits'] = ww_meta
                    hunter.spell_modifiers = meta
                    self._consume_action(hunter, magic=False)
                    raw_roll = dice.roll(block.line_breath.damage_dice, block.line_breath.damage_die)
                    for tgt in sorted(best_targets, key=lambda u: u.id):
                        br = resolve_line_breath_damage(block.line_breath, tgt, dice, raw_roll=raw_roll)
                        taken = self._hurt(tgt, int(br['damage']), dice, damage_type='acid', source=hunter)
                        self._push_log(
                            'damage',
                            actor=hunter.name,
                            target=tgt.name,
                            damage=taken,
                            attack_name=block.line_breath.name,
                            save_ability='DEX',
                            save_dc=int(br['dc']),
                            save_success=bool(br['saved']),
                            text=(
                                f"{hunter.name} blasts a {block.line_breath.line_feet}-ft Acid Breath line "
                                f"(DC {br['dc']} DEX {'saved' if br['saved'] else 'failed'}) — "
                                f"{tgt.name} takes {taken} Acid damage!"
                            ),
                        )
                    return 0

            meta['western_wilds_traits'] = ww_meta
            hunter.spell_modifiers = meta

            # 2. Nixie Sister / Lake King Charm Monster (DC 14/15 WIS) if uncharmed hero in 30 ft.
            if block.charm_monster_dc > 0 and hunter.action_available:
                uncharmed = [
                    h for h in heroes
                    if h.hp > 0 and not h.dead
                    and 'charmed' not in h.conditions
                    and 'charmed' not in h.condition_immunities
                    and chebyshev_distance((hunter.position.x, hunter.position.y), (h.position.x, h.position.y)) <= 6
                ]
                if uncharmed:
                    tgt = min(
                        uncharmed,
                        key=lambda u: (chebyshev_distance((hunter.position.x, hunter.position.y), (u.position.x, u.position.y)), u.id),
                    )
                    save = resolve_save(
                        dice,
                        score=tgt.wisdom,
                        dc=block.charm_monster_dc,
                        ability='WIS',
                        target=tgt,
                        condition='charmed',
                        source=hunter,
                    )
                    if not save.success:
                        self._add_status(hunter, tgt, 'charm_monster', ['charmed'], rounds=10, target_turn_ends=2)
                    self._push_log(
                        'save',
                        actor=tgt.name,
                        target=hunter.name,
                        attack_name='Charm Monster',
                        save_ability='WIS',
                        save_dc=block.charm_monster_dc,
                        save_success=save.success,
                        text=(
                            f"{tgt.name} shakes off {hunter.name}'s aquatic glamour (DC {block.charm_monster_dc} WIS)."
                            if save.success
                            else f"{hunter.name}'s marsh glamour enthralls {tgt.name} — Charmed (DC {block.charm_monster_dc} WIS)!"
                        ),
                    )

            # 3. Generalized aerial altitude management for Black Dragons.
            can_melee = self._reaches_melee(hunter, prey, melee=melee_atk.id)
            if block.fly_feet > 0:
                compute_flyer_altitude_step(
                    hunter,
                    prefer_melee=can_melee or (ranged_atk is None),
                    melee_reach_feet=melee_atk.reach_feet or 5,
                    breath_or_ranged_ready=ranged_atk is not None and not can_melee,
                )

            if ranged_atk is not None and not can_melee:
                self._use_block_attack(hunter, ranged_atk.id)
                return len(block.multiattack) or 1
            self._use_block_attack(hunter, melee_atk.id)
            return len(block.multiattack) or 1
        from srd.creatures_greywoods_shire import GreywoodsShireBlock
        if isinstance(block, GreywoodsShireBlock):
            melee_atk = next((a for a in block.attacks if a.kind == 'melee'), block.attacks[0])
            ranged_atk = next((a for a in block.attacks if a.kind != 'melee'), None)
            can_melee = self._reaches_melee(hunter, prey, melee=melee_atk.id)
            if block.id == 'salamander':
                if can_melee:
                    self._use_block_attack(hunter, 'flame_spear')
                    if 'grappled' in prey.conditions:
                        return ['flame_spear', 'flame_spear']
                    return ['flame_spear', 'constrict']
                self._use_block_attack(hunter, 'flame_spear_thrown')
                return ['flame_spear_thrown', 'flame_spear_thrown']
            if block.id == 'giant_constrictor_snake':
                self._use_block_attack(hunter, 'bite')
                return ['bite', 'constrict']
            if block.is_swarm and block.swarm_bloodied_die > 0:
                self._use_block_attack(hunter, melee_atk.id)
                self._apply_swarm_bloodied_die(hunter, block)
                return 1
            if ranged_atk is not None and not can_melee:
                self._use_block_attack(hunter, ranged_atk.id)
                return len(block.multiattack) or 1
            self._use_block_attack(hunter, melee_atk.id)
            return len(block.multiattack) or 1
        from srd.creatures_northeast_wilds import NortheastWildsBlock, roll_recharge
        if isinstance(block, NortheastWildsBlock):
            dice = Dice(self.rng)
            meta = dict(getattr(hunter, 'spell_modifiers', None) or {})
            nw_meta = dict(meta.get('northeast_wilds_traits') or {})
            melee_atk = next((a for a in block.attacks if a.kind == 'melee'), block.attacks[0])
            ranged_atk = next((a for a in block.attacks if a.kind != 'melee'), None)
            can_melee = self._reaches_melee(hunter, prey, melee=melee_atk.id)

            # 1. Ghost Horrific Visage (60-ft Cone, DC 13 WIS, 2d6+3 Psychic + Frightened, SRD 5.2 p. 285).
            if block.horrific_visage is not None and not nw_meta.get('horrific_visage_used', False) and hunter.action_available:
                hv = block.horrific_visage
                cone_steps = max(2, hv.cone_feet // 5)
                targets = [
                    h for h in heroes
                    if h.hp > 0 and not h.dead
                    and h.creature_type != 'undead'
                    and not horrific_visage_immune(h, hunter.id)
                    and min(chebyshev_distance(a, b) for a in hunter.occupied_cells() for b in h.occupied_cells()) <= cone_steps
                ]
                if targets:
                    nw_meta['horrific_visage_used'] = True
                    meta['northeast_wilds_traits'] = nw_meta
                    hunter.spell_modifiers = meta
                    self._consume_action(hunter, magic=False)
                    raw_psy = dice.roll(hv.damage_dice, hv.damage_die) + hv.damage_modifier
                    for tgt in sorted(targets, key=lambda u: u.id):
                        adv_salts = 'nw_moon_salts' in getattr(tgt, 'conditions', ())
                        save = resolve_save(
                            dice,
                            score=tgt.wisdom,
                            dc=hv.save_dc,
                            ability='WIS',
                            target=tgt,
                            condition='frightened',
                            source=hunter,
                            advantage=adv_salts,
                        )
                        if save.success:
                            tmeta = dict(getattr(tgt, 'spell_modifiers', None) or {})
                            tmeta[f'hv_immune_{hunter.id}'] = {'immune': True}
                            tgt.spell_modifiers = tmeta
                            self._push_log(
                                'save',
                                actor=tgt.name,
                                target=hunter.name,
                                attack_name=hv.name,
                                save_ability='WIS',
                                save_dc=hv.save_dc,
                                save_success=True,
                                text=f"{tgt.name} steels their nerve against {hunter.name}'s Horrific Visage (DC {hv.save_dc} WIS — immune for 24 hours).",
                            )
                        else:
                            taken = self._hurt(tgt, raw_psy, dice, damage_type='psychic', source=hunter)
                            if tgt.hp > 0 and not tgt.dead and 'frightened' not in tgt.condition_immunities:
                                self._add_status(hunter, tgt, 'horrific_visage', ['frightened'], rounds=10, target_turn_ends=1)
                            self._push_log(
                                'damage',
                                actor=hunter.name,
                                target=tgt.name,
                                damage=taken,
                                attack_name=hv.name,
                                save_ability='WIS',
                                save_dc=hv.save_dc,
                                save_success=False,
                                text=f"{hunter.name}'s Horrific Visage tears at {tgt.name} for {taken} Psychic damage — Frightened (DC {hv.save_dc} WIS)!",
                            )
                    return 0

            # 2. Ankheg / Giant Ant Queen Acid Spray Recharge Line (30×5-ft DEX save, p. 256).
            if block.acid_spray is not None:
                if not nw_meta.get('acid_spray_ready', False):
                    if roll_recharge(dice, block.acid_spray.recharge_min):
                        nw_meta['acid_spray_ready'] = True
                if nw_meta.get('acid_spray_ready', False) and hunter.action_available:
                    spray = block.acid_spray
                    line_steps = max(2, spray.line_feet // 5)
                    in_line = [
                        h for h in heroes
                        if h.hp > 0 and not h.dead
                        and min(chebyshev_distance(a, b) for a in hunter.occupied_cells() for b in h.occupied_cells()) <= line_steps
                    ]
                    if in_line:
                        nw_meta['acid_spray_ready'] = False
                        meta['northeast_wilds_traits'] = nw_meta
                        hunter.spell_modifiers = meta
                        self._consume_action(hunter, magic=False)
                        raw_acid = dice.roll(spray.damage_dice, spray.damage_die)
                        for tgt in sorted(in_line[:2], key=lambda u: u.id):
                            save = resolve_save(
                                dice,
                                score=tgt.dexterity,
                                dc=spray.save_dc,
                                ability='DEX',
                                target=tgt,
                                source=hunter,
                            )
                            amt = raw_acid // 2 if save.success else raw_acid
                            taken = self._hurt(tgt, amt, dice, damage_type='acid', source=hunter)
                            self._push_log(
                                'damage',
                                actor=hunter.name,
                                target=tgt.name,
                                damage=taken,
                                attack_name=spray.name,
                                save_ability='DEX',
                                save_dc=spray.save_dc,
                                save_success=save.success,
                                text=(
                                    f"{hunter.name} jets a {spray.line_feet}-ft {spray.name} "
                                    f"(DC {spray.save_dc} DEX {'saved' if save.success else 'failed'}) — "
                                    f"{tgt.name} takes {taken} Acid damage!"
                                ),
                            )
                        return 0

            # 3. Stone Golem Bonus Action Slow (Recharge 5–6, DC 17 WIS, SRD 5.2 p. 327).
            if block.bonus_slow is not None:
                if not nw_meta.get('slow_ready', False):
                    if roll_recharge(dice, block.bonus_slow.recharge_min):
                        nw_meta['slow_ready'] = True
                if nw_meta.get('slow_ready', False) and hunter.bonus_available:
                    bs = block.bonus_slow
                    unslowed = [
                        h for h in heroes
                        if h.hp > 0 and not h.dead
                        and 'slowed' not in h.conditions
                        and chebyshev_distance((hunter.position.x, hunter.position.y), (h.position.x, h.position.y)) <= (bs.range_feet // 5)
                    ]
                    if unslowed:
                        nw_meta['slow_ready'] = False
                        hunter.bonus_available = False
                        for tgt in sorted(unslowed[:2], key=lambda u: u.id):
                            save = resolve_save(
                                dice,
                                score=tgt.wisdom,
                                dc=bs.save_dc,
                                ability='WIS',
                                target=tgt,
                                source=hunter,
                            )
                            if not save.success:
                                self._add_status(hunter, tgt, 'stone_golem_slow', ['slowed'], rounds=10, target_turn_ends=2)
                            self._push_log(
                                'save',
                                actor=tgt.name,
                                target=hunter.name,
                                attack_name='Slow',
                                save_ability='WIS',
                                save_dc=bs.save_dc,
                                save_success=save.success,
                                text=(
                                    f"{tgt.name} resists {hunter.name}'s Slow pulse (DC {bs.save_dc} WIS)."
                                    if save.success
                                    else f"{hunter.name}'s star-fallen Slow pulse drags down {tgt.name} (-2 AC, halved Speed; DC {bs.save_dc} WIS)!"
                                ),
                            )

            meta['northeast_wilds_traits'] = nw_meta
            hunter.spell_modifiers = meta

            # 4. Exact Multiattack / Ranged selection.
            if block.id == 'giant_scorpion':
                self._use_block_attack(hunter, 'claw')
                return ['claw', 'claw', 'sting']
            if block.id == 'cube_stone_golem':
                if can_melee:
                    self._use_block_attack(hunter, 'slam')
                    return ['slam', 'slam']
                self._use_block_attack(hunter, 'force_bolt')
                return ['force_bolt', 'force_bolt']
            if block.id == 'treant':
                if can_melee:
                    self._use_block_attack(hunter, 'slam')
                    return ['slam', 'slam']
                self._use_block_attack(hunter, 'hail_of_bark')
                return 1
            if block.id == 'pixie_sprite':
                if ranged_atk is not None and not can_melee:
                    self._use_block_attack(hunter, 'enchanting_bow')
                    return 1
                self._use_block_attack(hunter, 'needle_sword')
                return 1
            if ranged_atk is not None and not can_melee:
                self._use_block_attack(hunter, ranged_atk.id)
                return len(block.multiattack) or 1
            self._use_block_attack(hunter, melee_atk.id)
            return len(block.multiattack) or 1
        from srd.creatures_castle_intrigue import CastleIntrigueBlock
        if isinstance(block, CastleIntrigueBlock):
            dice = Dice(self.rng)
            meta = dict(getattr(hunter, 'spell_modifiers', None) or {})
            ci_meta = dict(meta.get('castle_intrigue_traits') or {})
            melee_atk = next((a for a in block.attacks if a.kind == 'melee'), block.attacks[0])
            ranged_atk = next((a for a in block.attacks if a.kind != 'melee'), None)
            can_melee = self._reaches_melee(hunter, prey, melee=melee_atk.id)

            # 1. Vampire Spawn Sunlight Weakness (20 Radiant at turn start, SRD 5.2 p. 332).
            if block.sunlight_radiant_damage > 0:
                from srd.creatures_legacy import extract_sunlight_zones_from_units, is_in_sunlight
                has_lens = any(
                    h.hp > 0 and not h.dead and 'ci_thoth_sun_lens' in getattr(h, 'conditions', ())
                    for h in heroes
                )
                in_sun = is_in_sunlight(
                    (int(hunter.position.x), int(hunter.position.y)),
                    extract_sunlight_zones_from_units(self.units.values()),
                    exterior_daylight=('in_sunlight' in hunter.conditions or has_lens),
                )
                if in_sun:
                    sun_dmg = self._hurt(hunter, block.sunlight_radiant_damage, dice, damage_type='radiant')
                    self._push_log(
                        'damage',
                        actor='Sunlight',
                        target=hunter.name,
                        damage=sun_dmg,
                        attack_name='Vampire Sunlight Weakness',
                        text=f"Focused sunlight sears {hunter.name} for {sun_dmg} Radiant damage (Vampire Weakness)!",
                    )
                    if hunter.dead or hunter.hp <= 0:
                        return 0

            # 2. Clay Golem Bonus Action Hasten (Recharge 5–6 -> Dash/Disengage + 3× Slam, p. 271).
            hastened_this_turn = False
            if block.bonus_hasten is not None:
                if not ci_meta.get('hasten_ready', False):
                    if roll_recharge(dice, block.bonus_hasten.recharge_min):
                        ci_meta['hasten_ready'] = True
                if ci_meta.get('hasten_ready', False) and hunter.bonus_available:
                    ci_meta['hasten_ready'] = False
                    hunter.bonus_available = False
                    hastened_this_turn = True
                    hunter.movement_remaining += hunter.movement_max
                    self._push_log(
                        'buff',
                        actor=hunter.name,
                        target=hunter.name,
                        attack_name='Hasten',
                        text=f"{hunter.name} surges with alchemical speed — Hasten grants Dash, Disengage, and a third Slam this turn!",
                    )
            meta['castle_intrigue_traits'] = ci_meta
            hunter.spell_modifiers = meta

            # 3. Vampire Spawn Bite follow-up on adjacent Grappled/Incapacitated/Restrained prey (p. 332).
            if block.vampire_bite is not None:
                vb = block.vampire_bite
                bite_tgt = next(
                    (
                        h for h in heroes
                        if h.hp > 0 and not h.dead
                        and {'grappled', 'incapacitated', 'restrained'} & set(getattr(h, 'conditions', ()))
                        and chebyshev_distance((hunter.position.x, hunter.position.y), (h.position.x, h.position.y)) <= 1
                    ),
                    None,
                )
                if bite_tgt is not None:
                    save = resolve_save(
                        dice,
                        score=bite_tgt.constitution,
                        dc=vb.save_dc,
                        ability='CON',
                        target=bite_tgt,
                        source=hunter,
                    )
                    if not save.success:
                        pierce = dice.roll(vb.piercing_dice, vb.piercing_die) + vb.piercing_mod
                        necro = dice.roll(vb.necrotic_dice, vb.necrotic_die)
                        p_taken = self._hurt(bite_tgt, pierce, dice, damage_type='piercing', source=hunter)
                        n_taken = self._hurt(bite_tgt, necro, dice, damage_type='necrotic', source=hunter)
                        drained = 0
                        if n_taken > 0:
                            if 'ci_vault_anchor_ward' not in getattr(bite_tgt, 'conditions', ()) and not self._aura_of_life_protects(bite_tgt):
                                drained = self._native_reduce_hp_max(bite_tgt, n_taken)
                            healed = min(max(0, hunter.hp_max - hunter.hp), n_taken)
                            if healed > 0:
                                hunter.hp += healed
                        self._push_log(
                            'damage',
                            actor=hunter.name,
                            target=bite_tgt.name,
                            damage=p_taken + n_taken,
                            attack_name='Vampire Bite',
                            save_ability='CON',
                            save_dc=vb.save_dc,
                            save_success=False,
                            text=f"{hunter.name} sinks fangs into {bite_tgt.name} (DC {vb.save_dc} CON failed) for {p_taken} Piercing + {n_taken} Necrotic damage!",
                        )
                        self._drain_log(hunter, bite_tgt, drained, 'Vampire Bite')
                    else:
                        self._push_log(
                            'save',
                            actor=bite_tgt.name,
                            target=hunter.name,
                            attack_name='Vampire Bite',
                            save_ability='CON',
                            save_dc=vb.save_dc,
                            save_success=True,
                            text=f"{bite_tgt.name} wrenches free of {hunter.name}'s fangs (DC {vb.save_dc} CON saved).",
                        )

            # 4. Exact Multiattack / Ranged selection.
            if block.id == 'ci_clay_golem':
                self._use_block_attack(hunter, 'slam')
                return ['slam', 'slam', 'slam'] if hastened_this_turn else ['slam', 'slam']
            if block.id == 'ci_vault_mimic':
                atk_id = 'bite' if 'grappled' in getattr(prey, 'conditions', ()) else 'pseudopod'
                self._use_block_attack(hunter, atk_id)
                return 1
            if block.id == 'ci_assassin':
                if can_melee:
                    self._use_block_attack(hunter, 'shortsword')
                    return ['shortsword', 'shortsword', 'shortsword']
                self._use_block_attack(hunter, 'light_crossbow')
                return ['light_crossbow', 'light_crossbow', 'light_crossbow']
            if ranged_atk is not None and not can_melee:
                self._use_block_attack(hunter, ranged_atk.id)
                return len(block.multiattack) or 1
            self._use_block_attack(hunter, melee_atk.id)
            return len(block.multiattack) or 1
        from srd.creatures_southern_frontier import SouthernFrontierBlock, set_pirate_rapier_advantage
        if isinstance(block, SouthernFrontierBlock):
            dice = Dice(self.rng)
            set_pirate_rapier_advantage(hunter, False)
            melee_atk = next((a for a in block.attacks if a.kind == 'melee'), block.attacks[0])
            ranged_atk = next((a for a in block.attacks if a.kind != 'melee'), None)
            can_melee = self._reaches_melee(hunter, prey, melee=melee_atk.id)

            # Pirate Captain Bonus Action Captain's Charm (DC 14 WIS) / Pirate Enthralling Panache (DC 12 WIS, p. 311).
            if block.charm_dc > 0 and ((block.charm_is_bonus and hunter.bonus_available) or (not block.charm_is_bonus and hunter.action_available)):
                uncharmed = [
                    h for h in heroes
                    if h.hp > 0 and not h.dead
                    and 'charmed' not in h.conditions
                    and 'charmed' not in h.condition_immunities
                    and chebyshev_distance((hunter.position.x, hunter.position.y), (h.position.x, h.position.y)) <= 6
                ]
                if uncharmed:
                    tgt = min(
                        uncharmed,
                        key=lambda u: (chebyshev_distance((hunter.position.x, hunter.position.y), (u.position.x, u.position.y)), u.id),
                    )
                    if block.charm_is_bonus:
                        hunter.bonus_available = False
                    save = resolve_save(
                        dice,
                        score=tgt.wisdom,
                        dc=block.charm_dc,
                        ability='WIS',
                        target=tgt,
                        condition='charmed',
                        source=hunter,
                    )
                    if not save.success:
                        self._add_status(hunter, tgt, 'pirate_charm', ['charmed'], rounds=10, target_turn_ends=1)
                    self._push_log(
                        'save',
                        actor=tgt.name,
                        target=hunter.name,
                        attack_name=block.charm_name or "Captain's Charm",
                        save_ability='WIS',
                        save_dc=block.charm_dc,
                        save_success=save.success,
                        text=(
                            f"{tgt.name} shrugs off {hunter.name}'s {block.charm_name} (DC {block.charm_dc} WIS)."
                            if save.success
                            else f"{hunter.name}'s {block.charm_name} rattles {tgt.name} — Charmed until the start of {hunter.name}'s next turn (DC {block.charm_dc} WIS)!"
                        ),
                    )
                    if not block.charm_is_bonus:
                        # SRD 5.2 Pirate p. 311: replaces one Dagger attack with Enthralling Panache.
                        self._use_block_attack(hunter, melee_atk.id if can_melee else (ranged_atk.id if ranged_atk else melee_atk.id))
                        return 1

            # Weretiger Hybrid Bonus Action Prowl (SRD 5.2 p. 336): move without OAs + Hide.
            if block.prowl_bonus_action and hunter.bonus_available:
                hunter.bonus_available = False
                if 'disengage' not in hunter.conditions:
                    hunter.conditions.append('disengage')
                stealth_bonus = int(block.skills.get('stealth', 4))
                roll = dice.d20() + stealth_bonus
                self._push_log(
                    'buff',
                    actor=hunter.name,
                    attack_name='Prowl',
                    text=(
                        f"{hunter.name} uses Bonus Action Prowl — glides without provoking Opportunity Attacks"
                        + (f" and slips into marsh cover (Stealth {roll})." if roll >= 15 else ".")
                    ),
                )
                if roll >= 15 and 'invisible' not in hunter.conditions:
                    hunter.conditions.append('invisible')
                    hunter.stealth_dc = roll

            # Weretiger Hybrid Multiattack (p. 336): Bite + Scratch in melee, else 2× Longbow.
            if block.id in {'weretiger', 'weretiger_rite_elder'}:
                if can_melee:
                    self._use_block_attack(hunter, 'bite')
                    return ['bite', 'scratch']
                self._use_block_attack(hunter, 'longbow')
                return ['longbow', 'longbow']

            if ranged_atk is not None and not can_melee:
                self._use_block_attack(hunter, ranged_atk.id)
                return len(block.multiattack) or 1
            self._use_block_attack(hunter, melee_atk.id)
            return len(block.multiattack) or 1
        from srd.creatures_greywoods_shire import GreywoodsShireBlock
        if isinstance(block, GreywoodsShireBlock):
            melee_atk = next((a for a in block.attacks if a.kind == 'melee'), block.attacks[0])
            ranged_atk = next((a for a in block.attacks if a.kind != 'melee'), None)
            can_melee = self._reaches_melee(hunter, prey, melee=melee_atk.id)
            if block.id == 'salamander':
                if can_melee:
                    self._use_block_attack(hunter, 'flame_spear')
                    if 'grappled' in prey.conditions:
                        return ['flame_spear', 'flame_spear']
                    return ['flame_spear', 'constrict']
                self._use_block_attack(hunter, 'flame_spear_thrown')
                return ['flame_spear_thrown', 'flame_spear_thrown']
            if block.id == 'giant_constrictor_snake':
                self._use_block_attack(hunter, 'bite')
                return ['bite', 'constrict']
            if block.is_swarm and block.swarm_bloodied_die > 0:
                self._use_block_attack(hunter, melee_atk.id)
                self._apply_swarm_bloodied_die(hunter, block)
                return 1
            if ranged_atk is not None and not can_melee:
                self._use_block_attack(hunter, ranged_atk.id)
                return len(block.multiattack) or 1
            self._use_block_attack(hunter, melee_atk.id)
            return len(block.multiattack) or 1
        if isinstance(block, RavenBlock) and block.warchief_roar is not None and hunter.bonus_available and hunter.feature_uses.get('warchief_roar', 0) > 0:
            hunter.bonus_available = False
            hunter.feature_uses['warchief_roar'] = 0
            rallied = 0
            for ally in self.units.values():
                if ally.controller == hunter.controller and ally.hp > 0 and not ally.dead:
                    if chebyshev_distance((hunter.position.x, hunter.position.y), (ally.position.x, ally.position.y)) <= 6:
                        ally.temp_hp = max(ally.temp_hp, 6)
                        rallied += 1
            self._push_log(
                'buff',
                actor=hunter.name,
                text=f"{hunter.name} bellows Warchief's Roar, rallying {rallied} Bloodcrusher warrior(s) (+6 Temp HP)!",
            )
        if isinstance(block, RavenBlock) and block.multiple_heads is not None:
            self._use_block_attack(hunter, block.attacks[0].id)
            return max(1, hydra_multiattack_count(get_hydra_state(hunter)))
        if isinstance(block, (BordersBlock, RavenBlock, VasanBlock)):
            melee_atk = next((a for a in block.attacks if a.kind == 'melee'), block.attacks[0])
            ranged_atk = next((a for a in block.attacks if a.kind != 'melee'), None)
            if isinstance(block, BordersBlock) and block.bonus_charge and hunter.bonus_available and not self._reaches_melee(hunter, prey, melee=melee_atk.id):
                # SRD 5.2 Troll Bonus Action Charge (p. 330): +half speed straight toward a visible enemy.
                hunter.bonus_available = False
                hunter.movement_remaining += max(1, (hunter.movement_max // 2))
                self._push_log('buff', actor=hunter.name, text=f"{hunter.name} uses Charge (Bonus Action) to surge forward.")
            if ranged_atk is not None and not self._reaches_melee(hunter, prey, melee=melee_atk.id):
                self._use_block_attack(hunter, ranged_atk.id)
                return len(block.multiattack) or 1
            self._use_block_attack(hunter, melee_atk.id)
            return len(block.multiattack) or 1
        if block.id == 'ghoul':
            claw = next(a for a in block.attacks if a.id == 'claw').on_hit
            if (prey.creature_type not in claw.exempt_creature_types
                    and prey.species_id not in claw.exempt_species
                    and claw.condition not in prey.condition_immunities
                    and claw.condition not in prey.conditions):
                self._use_block_attack(hunter, 'claw')
                return 1
            self._use_block_attack(hunter, 'bite')
            return len(block.multiattack)
        return 1

    def _reaches_melee(self, hunter, prey, melee='shortsword'):
        from ai import chase_unit, is_adjacent
        from combat import can_attack_target
        melee_block = self._occupied(except_unit_id=hunter.id)
        if can_attack_target(self.grid, hunter, prey, melee_block, self.units.values(), botanical_context=getattr(self, 'botanical_context', None)):
            return True
        if is_adjacent(self.grid, (hunter.position.x, hunter.position.y),
                       (prey.position.x, prey.position.y), melee_block):
            return True
        if any(chebyshev_distance((hunter.position.x, hunter.position.y), (u.position.x, u.position.y)) <= 1
               for u in self._living('player')):
            return True  # A bow within 5 ft of a foe has Disadvantage; close in instead.
        self._use_block_attack(hunter, melee)
        blocked, no_stand, difficult = self._move_layers(hunter)
        walked = chase_unit(self.grid, hunter, prey, blocked, difficult=difficult, no_stand=no_stand)
        if walked is None:
            return False
        return is_adjacent(self.grid, walked.path[-1], (prey.position.x, prey.position.y), melee_block)

    def _block_ability(self, hunter, spell):
        """The existing spell definition, paid from the stat block's per-day uses."""
        return replace(get_ability(spell), paid_slot_level=0, resource=f'block:{spell}', resource_cost=1)

    def _block_targets(self, hunter, ability, heroes):
        legal = {u.id for u in legal_targets(hunter, ability, self.units.values(), botanical_context=self.botanical_context)}
        in_range = [u for u in heroes if u.id in legal and u.controller == 'player'
                    and chebyshev_distance((hunter.position.x, hunter.position.y),
                                           (u.position.x, u.position.y)) * 5 <= ability.range_feet]
        return sorted(in_range, key=lambda u: (chebyshev_distance(
            (hunter.position.x, hunter.position.y), (u.position.x, u.position.y)), u.id))

    def _block_spells(self, hunter, block, heroes):
        """Resolve the Fanatic's spells through the existing resolvers. Returns
        True when its Action was spent on a spell."""
        uses = hunter.feature_uses
        if hunter.concentrating_ability == 'spiritual_weapon' and hunter.bonus_available:
            ability = get_ability('spiritual_weapon')
            targets = [u for u in heroes if chebyshev_distance(
                (hunter.spiritual_weapon_x or hunter.position.x, hunter.spiritual_weapon_y or hunter.position.y),
                (u.position.x, u.position.y)) <= 5]
            if targets:
                self._resolve_spiritual_weapon(hunter, ability, sorted(targets, key=lambda u: u.id)[0])
        if not hunter.concentrating_ability and uses.get('block:hold_person', 0) > 0 and hunter.action_available:
            from srd.w4_wards import effective_creature_type
            ability = self._block_ability(hunter, 'hold_person')
            targets = [u for u in self._block_targets(hunter, ability, heroes)
                       if effective_creature_type(u) == 'humanoid' and 'paralyzed' not in u.conditions]
            if targets:
                self._resolve_hold_people(hunter, ability, [targets[0]])
                return True
        if (not hunter.concentrating_ability and uses.get('block:spiritual_weapon', 0) > 0
                and hunter.bonus_available):
            ability = self._block_ability(hunter, 'spiritual_weapon')
            targets = self._block_targets(hunter, ability, heroes)
            if targets:
                self._resolve_spiritual_weapon(hunter, ability, targets[0])
        nearest = min(heroes, key=lambda u: (chebyshev_distance(
            (hunter.position.x, hunter.position.y), (u.position.x, u.position.y)), u.id), default=None)
        adjacent = nearest is not None and chebyshev_distance(
            (hunter.position.x, hunter.position.y), (nearest.position.x, nearest.position.y)) <= 1
        if not adjacent and uses.get('block:command', 0) > 0 and hunter.action_available:
            ability = self._block_ability(hunter, 'command')
            targets = [u for u in self._block_targets(hunter, ability, heroes) if 'prone' not in u.conditions]
            if targets:
                self._resolve_focused_spell(hunter, ability, [targets[0]], word='grovel')
                return True
        return False

    # ------------------------------------------------------------ Dragon Mountain live traits
    def _check_unit_aerial_grounding(self, unit, dice) -> None:
        """SRD 5.2 Flying / Falling (p. 182): ground non-hovering flyers on Prone/Incapacitated/Speed 0."""
        from srd.flight_rules import resolve_aerial_grounding

        if unit is None or getattr(unit, 'flight_altitude_feet', 0) <= 0:
            return
        outcome = resolve_aerial_grounding(unit, dice)
        if not outcome.fell:
            return
        if outcome.mitigated_by:
            self._push_log(
                'buff',
                actor=unit.name,
                text=(
                    f"{unit.name} falls {outcome.drop_feet} ft ({outcome.reason}) — "
                    f"Feather Fall cushions the landing for 0 damage!"
                ),
            )
            return
        taken = 0
        if outcome.damage > 0:
            taken = self._hurt(unit, outcome.damage, dice, damage_type='bludgeoning')
        if outcome.lands_prone and unit.hp > 0 and not unit.dead and 'prone' not in unit.conditions:
            unit.conditions.append('prone')
        self._push_log(
            'damage',
            actor=unit.name,
            damage=taken,
            text=(
                f"{unit.name} plummets {outcome.drop_feet} ft from flight ({outcome.reason}) "
                f"for {taken} Bludgeoning falling damage{' and lands Prone' if outcome.lands_prone else ''}!"
            ),
        )

    def _dragon_mountain_bound_split(
        self,
        unit,
        amount: int,
        dice: Dice,
        *,
        damage_type: str = '',
        source=None,
    ) -> int:
        """SRD 5.2 Shield Guardian Bound (p. 320): transfer half damage (round up) to guardian within 60 ft."""
        if amount <= 0 or getattr(self, '_in_bound_transfer', False):
            return amount
        from srd.creatures_dragon_mountain import DragonMountainBlock, split_bound_guardian_damage

        for ally in sorted(self.units.values(), key=lambda u: u.id):
            if ally.id == unit.id or ally.controller != unit.controller or ally.dead or ally.hp <= 0:
                continue
            ally_block = block_for(ally)
            if not isinstance(ally_block, DragonMountainBlock) or ally_block.shield_guardian is None:
                continue
            dm_meta = (getattr(ally, 'spell_modifiers', None) or {}).get('dragon_mountain_traits') or {}
            if dm_meta.get('bound_master_id') != unit.id:
                continue
            dist_ft = min(
                chebyshev_distance(a, b) * 5
                for a in ally.occupied_cells()
                for b in unit.occupied_cells()
            )
            if dist_ft > ally_block.shield_guardian.bound_range_feet:
                continue
            master_amt, guardian_amt = split_bound_guardian_damage(amount)
            if guardian_amt <= 0:
                return amount
            self._in_bound_transfer = True
            try:
                taken_g = self._hurt(ally, guardian_amt, dice, damage_type=damage_type, source=source)
            finally:
                self._in_bound_transfer = False
            self._push_log(
                'buff',
                actor=ally.name,
                target=unit.name,
                attack_name='Bound',
                text=(
                    f"{ally.name}'s Bound amulet absorbs half the blow ({taken_g} damage transferred "
                    f"from {unit.name} to {ally.name})!"
                ),
            )
            return master_amt
        return amount

    def _dragon_mountain_start_turn(self, unit) -> None:
        """Start-of-turn Dragon Legendary Action refresh, Shield Guardian Regeneration & Wyvern Sting expiry."""
        from srd.creatures_dragon_mountain import DragonMountainBlock

        dice = Dice(self.rng)
        # Only auto-ground stat-block monster flyers at turn boundaries; hero Fly/Levitate/
        # Wind Walk lifecycles are governed deterministically by C5FlightMixin / BM28-BM29.
        if unit.stat_block and getattr(unit, 'flight_altitude_feet', 0) > 0:
            self._check_unit_aerial_grounding(unit, dice)

        # Clear Wyvern Sting Poisoned on any target whose venom expires at the start of this Wyvern's turn.
        for other in self.units.values():
            meta = getattr(other, 'spell_modifiers', None) or {}
            sting = meta.get('wyvern_sting')
            if isinstance(sting, dict) and sting.get('source_id') == unit.id:
                meta = dict(meta)
                meta.pop('wyvern_sting', None)
                other.spell_modifiers = meta
                other.conditions = [c for c in other.conditions if c != 'poisoned']

        if not unit.stat_block or unit.dead or unit.hp <= 0 or unit.surrendered:
            return
        block = block_for(unit)
        from srd.creatures_western_wilds import WesternWildsBlock
        if isinstance(block, WesternWildsBlock):
            if block.legendary is not None:
                max_la = int(unit.feature_uses.get('legendary_actions_max', block.legendary.action_uses))
                unit.feature_uses['legendary_actions'] = max_la
                meta = dict(getattr(unit, 'spell_modifiers', None) or {})
                ww_meta = dict(meta.get('western_wilds_traits') or {})
                ww_meta['legendary_insects_used'] = False
                ww_meta['legendary_fear_used'] = False
                meta['western_wilds_traits'] = ww_meta
                unit.spell_modifiers = meta
            return
        from srd.creatures_southern_frontier import SouthernFrontierBlock, set_pirate_rapier_advantage
        if isinstance(block, SouthernFrontierBlock):
            set_pirate_rapier_advantage(unit, False)
            return
        if not isinstance(block, DragonMountainBlock):
            return

        # SRD 5.2 Red Dragon Legendary Actions refill (p. 316).
        if block.legendary is not None:
            max_la = int(unit.feature_uses.get('legendary_actions_max', block.legendary.action_uses))
            unit.feature_uses['legendary_actions'] = max_la
            meta = dict(getattr(unit, 'spell_modifiers', None) or {})
            dm_meta = dict(meta.get('dragon_mountain_traits') or {})
            dm_meta['legendary_command_used'] = False
            dm_meta['legendary_rays_used'] = False
            meta['dragon_mountain_traits'] = dm_meta
            unit.spell_modifiers = meta

        # SRD 5.2 Shield Guardian Regeneration (+10 HP if at least 1 HP, p. 320).
        if block.shield_guardian is not None and unit.hp >= 1 and unit.hp < unit.hp_max:
            healed = min(block.shield_guardian.regeneration_hp, unit.hp_max - unit.hp)
            unit.hp += healed
            self._push_log(
                'heal',
                actor=unit.name,
                text=f"{unit.name}'s brass plates knit shut, regenerating {healed} Hit Points ({unit.hp}/{unit.hp_max}).",
            )

    def _dragon_mountain_end_any_turn(self, *, ending_unit_id: str) -> None:
        """End-of-turn aerial grounding check & SRD 5.2 Dragon Legendary Actions (p. 316)."""
        from srd.creatures_dragon_mountain import DragonMountainBlock

        dice = Dice(self.rng)
        for u in sorted(list(self.units.values()), key=lambda x: x.id):
            if u.stat_block and getattr(u, 'flight_altitude_feet', 0) > 0:
                self._check_unit_aerial_grounding(u, dice)

        ending = self.units.get(ending_unit_id)
        # SRD 5.2 Fire Elemental (p. 281, 10-ft 1d10 Fire + burning) & Salamander (p. 318, 5-ft 2d6 Fire) Fire Aura.
        if (
            ending is not None
            and ending.stat_block
            and not ending.dead
            and ending.hp > 0
            and not ending.surrendered
        ):
            from srd.creatures_greywoods_shire import GreywoodsShireBlock

            end_block = block_for(ending)
            if isinstance(end_block, GreywoodsShireBlock) and end_block.fire_aura is not None:
                aura = end_block.fire_aura
                for other in sorted(self.units.values(), key=lambda x: x.id):
                    if other.id == ending.id or other.dead or other.hp <= 0 or other.controller == 'scenery':
                        continue
                    if aura.friendly_selective and other.controller == ending.controller:
                        continue
                    dist_ft = min(
                        chebyshev_distance(a, b) * 5
                        for a in ending.occupied_cells()
                        for b in other.occupied_cells()
                    )
                    if dist_ft <= aura.radius_feet:
                        raw_fire = dice.roll(aura.damage_dice, aura.damage_die)
                        taken = self._hurt(other, raw_fire, dice, damage_type='fire', source=ending)
                        burn_note = ''
                        if (
                            aura.applies_burning
                            and other.hp > 0
                            and not other.dead
                            and 'fire' not in other.damage_immunities
                        ):
                            if 'burning' not in other.conditions:
                                other.conditions.append('burning')
                            burn_note = ' and catches fire (Burning)'
                        self._push_log(
                            'damage',
                            actor=ending.name,
                            target=other.name,
                            damage=taken,
                            attack_name='Fire Aura',
                            text=(
                                f"{ending.name}'s {aura.radius_feet}-ft Fire Aura sears {other.name} "
                                f"for {taken} Fire damage{burn_note}!"
                            ),
                        )

        if ending is None or ending.controller != 'player':
            return
        incap = {'incapacitated', 'paralyzed', 'stunned', 'unconscious'}
        heroes = [
            u for u in self.units.values()
            if u.controller == 'player' and u.hp > 0 and not u.dead and not u.surrendered
        ]
        if not heroes:
            return
        for dragon in sorted(self.units.values(), key=lambda x: x.id):
            if (
                dragon.id == ending_unit_id
                or dragon.controller != 'ai'
                or dragon.dead
                or dragon.hp <= 0
                or dragon.surrendered
                or (set(dragon.conditions) & incap)
            ):
                continue
            block = block_for(dragon)
            from srd.creatures_western_wilds import WesternWildsBlock
            if isinstance(block, WesternWildsBlock) and block.legendary is not None:
                rem = int(dragon.feature_uses.get('legendary_actions', 0) or 0)
                if rem <= 0:
                    continue
                meta = dict(getattr(dragon, 'spell_modifiers', None) or {})
                ww_meta = dict(meta.get('western_wilds_traits') or {})
                nearest = min(
                    heroes,
                    key=lambda h: (
                        min(chebyshev_distance(a, b) for a in dragon.occupied_cells() for b in h.occupied_cells()),
                        h.id,
                    ),
                )
                dist_ft = min(
                    chebyshev_distance(a, b) * 5
                    for a in dragon.occupied_cells()
                    for b in nearest.occupied_cells()
                )
                rend_atk = next((a for a in block.attacks if a.id == block.legendary.pounce_attack_id), block.attacks[0])
                dragon.feature_uses['legendary_actions'] = rem - 1
                if dist_ft <= (rend_atk.reach_feet or 10):
                    roll_face = dice.d20()
                    hit = roll_face == 20 or (roll_face != 1 and (roll_face + rend_atk.bonus) >= nearest.armor_class)
                    crit = roll_face == 20
                    taken = 0
                    if hit:
                        slash_dmg = dice.roll(rend_atk.dice * (2 if crit else 1), rend_atk.die) + rend_atk.modifier
                        acid_dmg = (
                            dice.roll(rend_atk.rider.dice * (2 if crit else 1), rend_atk.rider.die)
                            if rend_atk.rider is not None
                            else 0
                        )
                        taken = self._hurt(nearest, slash_dmg, dice, damage_type='slashing', source=dragon, critical=crit)
                        if acid_dmg > 0 and nearest.hp > 0:
                            taken += self._hurt(nearest, acid_dmg, dice, damage_type='acid', source=dragon, critical=crit)
                    self._push_log(
                        'damage' if hit else 'attack',
                        actor=dragon.name,
                        target=nearest.name,
                        damage=taken,
                        attack_name='Legendary Action: Pounce',
                        hit=hit,
                        text=(
                            f"{dragon.name} spends a Legendary Action ({rem - 1} left) to Pounce on {nearest.name} "
                            f"with Rend for {taken} damage!"
                            if hit
                            else f"{dragon.name} spends a Legendary Action ({rem - 1} left) to Pounce on {nearest.name}, but Rend misses."
                        ),
                    )
                elif not ww_meta.get('legendary_insects_used', False) and dist_ft <= 120:
                    ww_meta['legendary_insects_used'] = True
                    meta['western_wilds_traits'] = ww_meta
                    dragon.spell_modifiers = meta
                    save = resolve_save(
                        dice,
                        score=nearest.dexterity,
                        dc=block.legendary.cloud_insects_dc,
                        ability='DEX',
                        target=nearest,
                        source=dragon,
                    )
                    taken = 0
                    if not save.success:
                        raw_p = dice.roll(block.legendary.cloud_insects_dice, block.legendary.cloud_insects_die)
                        taken = self._hurt(nearest, raw_p, dice, damage_type='poison', source=dragon)
                    self._push_log(
                        'damage' if taken > 0 else 'save',
                        actor=dragon.name,
                        target=nearest.name,
                        damage=taken,
                        attack_name='Legendary Action: Cloud of Insects',
                        save_ability='DEX',
                        save_dc=block.legendary.cloud_insects_dc,
                        save_success=save.success,
                        text=(
                            f"{dragon.name} spends a Legendary Action ({rem - 1} left) for Cloud of Insects — "
                            + (
                                f"{nearest.name} evades the biting swarm (DC {block.legendary.cloud_insects_dc} DEX)."
                                if save.success
                                else f"the stinging swarm deals {taken} Poison damage to {nearest.name}!"
                            )
                        ),
                    )
                elif not ww_meta.get('legendary_fear_used', False) and dist_ft <= 30:
                    ww_meta['legendary_fear_used'] = True
                    meta['western_wilds_traits'] = ww_meta
                    dragon.spell_modifiers = meta
                    save = resolve_save(
                        dice,
                        score=nearest.wisdom,
                        dc=block.legendary.fear_dc,
                        ability='WIS',
                        target=nearest,
                        condition='frightened',
                        source=dragon,
                    )
                    if not save.success and 'frightened' not in nearest.condition_immunities:
                        self._add_status(dragon, nearest, 'frightful_presence', ['frightened'], rounds=10, target_turn_ends=1)
                    self._push_log(
                        'save',
                        actor=nearest.name,
                        target=dragon.name,
                        attack_name='Legendary Action: Frightful Presence',
                        save_ability='WIS',
                        save_dc=block.legendary.fear_dc,
                        save_success=save.success,
                        text=(
                            f"{dragon.name} spends a Legendary Action ({rem - 1} left) for Frightful Presence — "
                            + (
                                f"{nearest.name} stands firm against the dread (DC {block.legendary.fear_dc} WIS)."
                                if save.success
                                else f"{nearest.name} is Frightened (DC {block.legendary.fear_dc} WIS)!"
                            )
                        ),
                    )
                else:
                    dragon.feature_uses['legendary_actions'] = rem
                continue
            if not isinstance(block, DragonMountainBlock) or block.legendary is None:
                continue
            rem = int(dragon.feature_uses.get('legendary_actions', 0) or 0)
            if rem <= 0:
                continue
            meta = dict(getattr(dragon, 'spell_modifiers', None) or {})
            dm_meta = dict(meta.get('dragon_mountain_traits') or {})
            if self.ai_policy == "tactical":
                from ai_tactical import choose_tactical_target
                nearest = choose_tactical_target(
                    self, dragon, heroes, archetype="boss_flyer", block=block
                )
            else:
                nearest = None
            if nearest is None:
                nearest = min(
                    heroes,
                    key=lambda h: (
                        min(chebyshev_distance(a, b) for a in dragon.occupied_cells() for b in h.occupied_cells()),
                        h.id,
                    ),
                )
            dist_ft = min(
                chebyshev_distance(a, b) * 5
                for a in dragon.occupied_cells()
                for b in nearest.occupied_cells()
            )
            rend_atk = next((a for a in block.attacks if a.id == block.legendary.pounce_attack_id), block.attacks[0])
            dragon.feature_uses['legendary_actions'] = rem - 1
            if dist_ft <= (rend_atk.reach_feet or 10):
                # Legendary Action: Pounce (half Speed + 1 Rend attack, p. 316).
                roll_face = dice.d20()
                hit = roll_face == 20 or (roll_face != 1 and (roll_face + rend_atk.bonus) >= nearest.armor_class)
                crit = roll_face == 20
                taken = 0
                if hit:
                    slash_dmg = dice.roll(rend_atk.dice * (2 if crit else 1), rend_atk.die) + rend_atk.modifier
                    fire_dmg = (
                        dice.roll(rend_atk.rider.dice * (2 if crit else 1), rend_atk.rider.die)
                        if rend_atk.rider is not None
                        else 0
                    )
                    taken = self._hurt(nearest, slash_dmg, dice, damage_type='slashing', source=dragon, critical=crit)
                    if fire_dmg > 0 and nearest.hp > 0:
                        taken += self._hurt(nearest, fire_dmg, dice, damage_type='fire', source=dragon, critical=crit)
                self._push_log(
                    'damage' if hit else 'attack',
                    actor=dragon.name,
                    target=nearest.name,
                    damage=taken,
                    attack_name='Legendary Action: Pounce',
                    hit=hit,
                    text=(
                        f"{dragon.name} spends a Legendary Action ({rem - 1} left) to Pounce on {nearest.name} "
                        f"with Rend for {taken} damage!"
                        if hit
                        else f"{dragon.name} spends a Legendary Action ({rem - 1} left) to Pounce on {nearest.name}, but Rend misses."
                    ),
                )
            elif not dm_meta.get('legendary_rays_used', False) and dist_ft <= 120:
                # Legendary Action: Fiery Rays (Scorching Ray, 1/round, p. 316).
                dm_meta['legendary_rays_used'] = True
                meta['dragon_mountain_traits'] = dm_meta
                dragon.spell_modifiers = meta
                total_fire = 0
                hits = 0
                for _ in range(block.legendary.scorching_ray_rays):
                    r_face = dice.d20()
                    if r_face == 20 or (r_face != 1 and (r_face + block.legendary.scorching_ray_bonus) >= nearest.armor_class):
                        hits += 1
                        dmg = dice.roll(4 if r_face == 20 else 2, 6)
                        total_fire += self._hurt(nearest, dmg, dice, damage_type='fire', source=dragon, critical=(r_face == 20))
                self._push_log(
                    'damage' if hits > 0 else 'attack',
                    actor=dragon.name,
                    target=nearest.name,
                    damage=total_fire,
                    attack_name='Legendary Action: Fiery Rays',
                    hit=hits > 0,
                    text=(
                        f"{dragon.name} spends a Legendary Action ({rem - 1} left) to fire Scorching Rays — "
                        f"{hits}/{block.legendary.scorching_ray_rays} rays strike {nearest.name} for {total_fire} Fire damage!"
                    ),
                )
            elif not dm_meta.get('legendary_command_used', False) and dist_ft <= 60:
                # Legendary Action: Commanding Presence (Command L2 Grovel, 1/round, p. 316).
                dm_meta['legendary_command_used'] = True
                meta['dragon_mountain_traits'] = dm_meta
                dragon.spell_modifiers = meta
                save = resolve_save(
                    dice,
                    score=nearest.wisdom,
                    dc=block.legendary.command_dc,
                    ability='WIS',
                    target=nearest,
                    source=dragon,
                )
                if not save.success and 'prone' not in nearest.condition_immunities:
                    if 'prone' not in nearest.conditions:
                        nearest.conditions.append('prone')
                    self._check_unit_aerial_grounding(nearest, dice)
                self._push_log(
                    'save',
                    actor=nearest.name,
                    target=dragon.name,
                    attack_name='Legendary Action: Commanding Presence',
                    save_ability='WIS',
                    save_dc=block.legendary.command_dc,
                    save_success=save.success,
                    text=(
                        f"{dragon.name} spends a Legendary Action ({rem - 1} left) for Commanding Presence — "
                        + (
                            f"{nearest.name} resists the Command (DC {block.legendary.command_dc} WIS)."
                            if save.success
                            else f"{nearest.name} kneels Prone under the dragon's draconic Command (DC {block.legendary.command_dc} WIS)!"
                        )
                    ),
                )
            else:
                # Refund if no legal target within 120 ft.
                dragon.feature_uses['legendary_actions'] = rem
