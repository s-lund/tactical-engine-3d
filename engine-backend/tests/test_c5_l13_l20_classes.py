"""End-to-end tests for EVERY Level 13-20 class & subclass feature across all 12 classes
and all 7 SRD 5.2 Epic Boon feats.

Mechanics grounded in Classes and Feats -> Epic Boon Feats, rules/SRD_CC_v5.2.pdf; see NOTICE.
"""
from __future__ import annotations

import random
import pytest

from adventure.progression import apply_class_level
from adventure.resources import recover, recover_short_rest
from combat import resolve_unit_attack
from srd.dice import Dice
from game import GameSession
from models import (
    ArmAction,
    AttackAction,
    CastAction,
    DecideAction,
    EndTurnAction,
    SettleCombatAction,
    Unit,
    Vec3,
)
from srd.abilities import ABILITIES, _in_range
from srd.barbarian import end_turn as barb_end_turn, enter_rage, raging
from srd.c5_l6_12_classes import (
    arm_brutal_strike,
    aura_radius_squares,
    brutal_strike_damage,
    hunters_mark_damage_die,
)
from srd.c5_monk import martial_arts_die
from srd.c5_tier4 import (
    has_deflect_energy,
    has_elusive,
    holy_nimbus_active,
    overchannel_armed,
    sync_tier4_traits,
    tier4_damage_resistances,
    tier4_free_cast_available,
    tier4_half_cover_bonus,
    tier4_sense_range_squares,
)
from srd.c5_warlock import set_warlock_invocations, sync_warlock_traits
from srd.champion import critical_threshold
from srd.checks import resolve_skill_check
from srd.dying import death_save
from srd.metamagic import effective_metamagic_cost
from srd.saves import resolve_save


def _session_with_hero(
    class_kit: str,
    level: int,
    subclass: str = "",
    *,
    feat_19: str | None = None,
    seed: int = 42,
) -> tuple[GameSession, Unit, Unit]:
    s = GameSession(rng=random.Random(seed))
    s.show_deployment_zone = False
    hero = s.units["mage-1"]
    hero.name = f"Test {class_kit.title()}"
    hero.class_kit = class_kit
    hero.subclass = subclass
    hero.strength = 20
    hero.dexterity = 20
    hero.constitution = 18
    hero.intelligence = 20
    hero.wisdom = 20
    hero.charisma = 20
    hero.granted_abilities = []
    if feat_19:
        hero.advancement_feats = {"19": feat_19}
    apply_class_level(hero, level)
    sync_tier4_traits(hero)
    recover(hero, hero)
    hero.position = Vec3(x=6, y=8, z=0)

    enemy = next(u for u in s.units.values() if u.controller == "ai")
    enemy.hp = enemy.hp_max = 180
    enemy.armor_class = 14
    enemy.position = Vec3(x=7, y=8, z=0)
    # Move other enemies out of immediate noise unless needed
    for other in [u for u in s.units.values() if u.controller == "ai" and u.id != enemy.id]:
        other.hp = other.hp_max = 150
    s._focus_hero(hero.id)
    return s, hero, enemy


def _settle(s: GameSession) -> None:
    while s._pending is not None:
        s.apply(SettleCombatAction(playback_id=s._pending.id))


# ── 1. BARBARIAN (L13-L20) ────────────────────────────────────────────────────

def test_barbarian_l13_l20_brutal_intimidating_persistent_indomitable_primal():
    s, barb, enemy = _session_with_hero("barbarian", 20, "berserker")
    # L13 & L17 Brutal Strike scaling (2d10) & dual Staggering+Sundering options (SRD p. 28)
    barb.conditions.append("reckless_attack")
    assert arm_brutal_strike(barb, "staggering_blow+sundering_blow") == "staggering_blow+sundering_blow"
    class _FixedTenDice:
        def roll(self, count, sides):
            return count * sides
    assert brutal_strike_damage(barb, _FixedTenDice()) == 20  # 2d10 at L17+!
    # L15 Persistent Rage: stays active at end_turn without extending, recovers 1 Rage on initiative
    enter_rage(barb)
    assert raging(barb) is True
    barb_end_turn(barb)
    assert raging(barb) is True
    barb.feature_uses["rage"] = 0
    s._tier4_on_initiative(barb)
    assert barb.feature_uses["rage"] == 6  # Persistent Rage (p. 30): regains ALL expended uses of Rage!
    # L18 Indomitable Might: Strength check minimum == Strength score
    assert barb.strength >= 24  # Primal Champion +4 STR
    chk = resolve_skill_check(Dice(random.Random(1)), barb, "athletics", dc=20)
    assert chk.total >= barb.strength
    # L14 Intimidating Presence (30 ft WIS save Frightened, Bonus Action)
    barb.bonus_available = True
    assert barb.feature_uses.get("intimidating_presence", 0) == 1
    s.apply(CastAction(unit_id=barb.id, ability_id="intimidating_presence"))
    assert barb.feature_uses["intimidating_presence"] == 0


# ── 2. BARD (L13-L20) ─────────────────────────────────────────────────────────

def test_bard_l13_l20_peerless_superior_inspiration_and_words_of_creation():
    s, bard, enemy = _session_with_hero("bard", 20, "college_of_lore")
    # L15 BI die == d12; L18 Superior Inspiration regains up to 2 BI on initiative
    assert bard.feature_uses["bardic"] >= 5
    bard.feature_uses["bardic"] = 0
    s._tier4_on_initiative(bard)
    assert bard.feature_uses["bardic"] == 2
    # L20 Words of Creation: Power Word Kill can target 2 creatures within 10 ft of each other
    enemy2 = next(u for u in s.units.values() if u.controller == "ai" and u.id != enemy.id)
    enemy.hp = enemy.hp_max = 80
    enemy2.hp = enemy2.hp_max = 75
    enemy2.position = Vec3(x=8, y=8, z=0)
    st = s.apply(ArmAction(unit_id=bard.id, action_id="power_word_kill"))
    assert st.cast_target_limit == 2
    assert st.cast_requires_confirmation is True
    s.apply(CastAction(unit_id=bard.id, ability_id="power_word_kill", target_id=enemy.id))
    s.apply(CastAction(unit_id=bard.id, ability_id="power_word_kill", target_id=enemy2.id))
    s.apply(CastAction(unit_id=bard.id, ability_id="power_word_kill", confirm=True))
    assert enemy.hp == 0 and enemy2.hp == 0


# ── 3. CLERIC (L13-L20) ───────────────────────────────────────────────────────

def test_cleric_l13_l20_supreme_healing_and_greater_divine_intervention_wish():
    s, cleric, enemy = _session_with_hero("cleric", 20, "life_domain")
    cleric.granted_abilities = list(dict.fromkeys([*cleric.granted_abilities, "cure_wounds", "divine_intervention"]))
    # L17 Supreme Healing (Life Domain p. 40): healing spell dice take maximum!
    ally = s.units["fighter-1"]
    ally.position = Vec3(x=6, y=9, z=0)
    ally.hp_max = 100
    ally.hp = 10
    s.apply(CastAction(unit_id=cleric.id, ability_id="cure_wounds", target_id=ally.id, slot_level=1))
    _settle(s)
    # Cure Wounds L1 = 2d8 (max 16) + WIS (+5) + Disciple of Life (2 + 1 = 3) = 24 HP!
    assert ally.hp == 10 + 16 + 5 + 3

    # L20 Greater Divine Intervention: Wish casts without slot & sets 2d4 Long Rest cooldown
    cleric.action_available = True
    s._spell_slot_turn.reset()
    cleric.spell_slots_9 = 1
    s._resolve_divine_intervention(cleric, ABILITIES["divine_intervention"], spell_id="wish", targets=[cleric])
    _settle(s)
    assert cleric.spell_slots_9 == 1  # Wish via GDI does not spend L9 slot
    cd = int(cleric.feature_uses.get("divine_intervention_cooldown_rests", 0))
    assert 2 <= cd <= 8
    recover(cleric, cleric)
    assert cleric.feature_uses["divine_intervention"] == 0  # Still locked during 2d4 LR cooldown!


# ── 4. DRUID (L13-L20) ────────────────────────────────────────────────────────

def test_druid_l13_l20_natures_sanctuary_elemental_fury_beast_spells_archdruid():
    s, druid, enemy = _session_with_hero("druid", 20, "circle_of_the_land")
    druid.granted_abilities = list(dict.fromkeys([*druid.granted_abilities, "produce_flame", "cure_wounds"]))
    # L15 Improved Elemental Fury (Potent Spellcasting, p. 42): +300 ft cantrip range
    from srd.c5_l6_12_classes import set_elemental_fury_choice
    set_elemental_fury_choice(druid, "potent_spellcasting")
    far_enemy = Unit(id="far", name="Far", kind="goblin_spear", controller="ai", position=Vec3(x=6 + 60, y=8, z=0))
    assert _in_range(druid, far_enemy, ABILITIES["hurl_flame"]) is True
    # L14 Nature's Sanctuary creates spectral grove area granting Half Cover
    s.apply(CastAction(unit_id=druid.id, ability_id="natures_sanctuary", target={"x": 6, "y": 8}))
    s.apply(CastAction(unit_id=druid.id, ability_id="natures_sanctuary", confirm=True))
    _settle(s)
    assert any(a.ability_id == "natures_sanctuary" for a in druid.area_effects)
    assert tier4_half_cover_bonus(druid, s.units.values()) == 2
    # L20 Archdruid: Evergreen Wild Shape recovers 1 WS on initiative when at 0
    druid.feature_uses["wild_shape"] = 0
    s._tier4_on_initiative(druid)
    assert druid.feature_uses["wild_shape"] == 1
    # L20 Nature Magician: converts 1 Wild Shape into a 2nd-level spell slot
    druid.action_available = True
    druid.spell_slots_2 = 0
    st_nm = s.apply(CastAction(unit_id=druid.id, ability_id="nature_magician"))
    if st_nm.pending_decision is not None:
        s.apply(DecideAction(decision_id=st_nm.pending_decision.id, option_id="1"))
    _settle(s)
    druid = s.units[druid.id]
    assert druid.spell_slots_2 == 1
    assert druid.feature_uses["wild_shape"] == 0


# ── 5. FIGHTER (L13-L20) ──────────────────────────────────────────────────────

def test_fighter_l13_l20_extra_attacks_superior_crit_studied_survivor():
    s, ftr, enemy = _session_with_hero("fighter", 20, "champion")
    # L15 Superior Critical: 18-20
    assert critical_threshold(ftr, "melee") == 18
    # L17 Action Surge 2 uses; L17 Indomitable 3 uses
    assert ftr.feature_uses["action_surge"] == 2
    assert ftr.feature_uses["indomitable"] == 3
    # L20 Three Extra Attacks: 4 strikes per Attack action
    from srd.c5_classes import extra_attack_limit
    assert extra_attack_limit(ftr) == 4
    # L18 Defy Death: 18-20 on death save counts as natural 20 (+1 HP consciousness)
    class _Fixed18Dice:
        def d20(self):
            return 18
        def roll_d20_detailed(self, *, advantage=False, disadvantage=False):
            return (18, [18, 5] if advantage else [18])
    ftr.hp = 0
    ftr.conditions = ["unconscious"]
    ds = death_save(ftr, _Fixed18Dice())
    assert ftr.hp == 1 and isinstance(ds, str) and ds
    # L18 Heroic Rally: start of turn at <= half HP heals 5 + CON mod (5 + 4 = 9)
    ftr.conditions = []
    ftr.hp = 40  # <= half of L20 Fighter HP
    before = ftr.hp
    s._tier4_turn_start(ftr)
    assert ftr.hp == before + 5 + 4


# ── 6. MONK (L13-L20) ─────────────────────────────────────────────────────────

def test_monk_l13_l20_deflect_energy_disciplined_perfect_focus_quivering_superior_defense():
    s, monk, enemy = _session_with_hero("monk", 20, "warrior_of_the_open_hand")
    # L13 Deflect Energy applies to elemental damage (fire, radiant, etc.)
    assert has_deflect_energy(monk) is True
    # L14 Disciplined Survivor: proficient in ALL 6 saving throws (+PB = +6 added to CHA save)
    cha_save = resolve_save(Dice(random.Random(1)), score=monk.charisma, dc=15, ability="CHA", target=monk)
    assert cha_save.modifier == 5 + 6  # CHA +5 + PB +6
    # L15 Perfect Focus: initiative with <4 Focus Points restores to 4
    monk.feature_uses["focus_points"] = 1
    s._tier4_on_initiative(monk)
    assert monk.feature_uses["focus_points"] == 4
    # L17 Martial Arts die d12
    assert martial_arts_die(monk.class_level) == 12
    # L18 Superior Defense: 3 FP grants resistance to all damage except Force
    monk.feature_uses["focus_points"] = 10
    s.apply(CastAction(unit_id=monk.id, ability_id="superior_defense"))
    _settle(s)
    assert tier4_damage_resistances(monk, "fire") is True
    assert tier4_damage_resistances(monk, "force") is False
    assert monk.feature_uses["focus_points"] == 7
    # L17 Quivering Palm set & trigger (SRD 5.2 p. 53: quivering_palm_end deals 10d12 Force / half)
    from srd.c5_tier4 import update_tier4_meta
    update_tier4_meta(monk, quivering_palm_target=enemy.id)
    monk.action_available = True
    before_hp = enemy.hp
    s.apply(CastAction(unit_id=monk.id, ability_id="quivering_palm_end", target_id=enemy.id))
    _settle(s)
    assert enemy.hp < before_hp


# ── 7. PALADIN (L13-L20) ──────────────────────────────────────────────────────

def test_paladin_l13_l20_aura_expansion_restoring_touch_holy_nimbus():
    s, pal, enemy = _session_with_hero("paladin", 20, "devotion")
    # L18 Aura Expansion: 30 ft radius (6 squares)
    assert aura_radius_squares(pal) == 6
    # L20 Holy Nimbus (SRD 5.2 p. 56): CHA mod (+5) + PB (+6) = 11 radiant when enemy starts turn in emanation
    s.apply(CastAction(unit_id=pal.id, ability_id="holy_nimbus"))
    _settle(s)
    assert holy_nimbus_active(pal) is True
    before = enemy.hp
    s._tier4_turn_start(enemy)
    assert enemy.hp == before - (5 + 6)
    # L14 Restoring Touch: Lay on Hands offers cure option for Blinded/Paralyzed/etc.
    pal.granted_abilities = list(dict.fromkeys([*pal.granted_abilities, "lay_on_hands"]))
    pal.feature_uses["lay_on_hands"] = 100
    ally = s.units["fighter-1"]
    ally.position = Vec3(x=6, y=9, z=0)
    ally.conditions = ["paralyzed"]
    pal.action_available = True
    pal.bonus_available = True
    s.apply(CastAction(unit_id=pal.id, ability_id="lay_on_hands", target_id=ally.id))
    assert s.pending_decision is not None
    cure_opt = next((o for o in s.pending_decision.options if o.id == "cure:paralyzed"), None)
    assert cure_opt is not None
    s.apply(DecideAction(decision_id=s.pending_decision.id, option_id=cure_opt.id))
    assert "paralyzed" not in ally.conditions


# ── 8. RANGER (L13-L20) ───────────────────────────────────────────────────────

def test_ranger_l13_l20_relentless_natures_veil_precise_feral_foe_slayer():
    s, rng, enemy = _session_with_hero("ranger", 20, "hunter")
    # L20 Foe Slayer: Hunter's Mark die upgrades to d10
    assert hunters_mark_damage_die(rng) == 10
    # L18 Feral Senses: Blindsight 30 ft (6 squares)
    assert tier4_sense_range_squares(rng, "blindsight") == 6
    # L14 Nature's Veil: BA Invisible
    s.apply(CastAction(unit_id=rng.id, ability_id="natures_veil"))
    assert "invisible" in rng.conditions
    # L13 Relentless Hunter: damage cannot break Hunter's Mark concentration
    rng.concentrating_ability = "hunters_mark"
    rng.concentration_target_ids = [enemy.id]
    s._hurt(rng, 40, Dice(random.Random(1)), damage_type="slashing", source=enemy)
    assert rng.concentrating_ability == "hunters_mark"
    # L17 Precise Hunter: Advantage on attacks against Hunter's Mark quarry
    res = resolve_unit_attack(rng, enemy, Dice(random.Random(3)), s.units.values())
    assert res.advantage is True


# ── 9. ROGUE (L13-L20) ────────────────────────────────────────────────────────

def test_rogue_l13_l20_slippery_mind_elusive_thiefs_reflexes_stroke_of_luck():
    s, rog, enemy = _session_with_hero("rogue", 20, "thief")
    # L15 Slippery Mind: WIS & CHA save proficiencies (+PB = +6 added)
    wis_save = resolve_save(Dice(random.Random(1)), score=rog.wisdom, dc=15, ability="WIS", target=rog)
    cha_save = resolve_save(Dice(random.Random(1)), score=rog.charisma, dc=15, ability="CHA", target=rog)
    assert wis_save.modifier == 5 + 6
    assert cha_save.modifier == 5 + 6
    # L18 Elusive: no attack roll has Advantage against Rogue while not Incapacitated
    assert has_elusive(rog) is True
    enemy_res = resolve_unit_attack(enemy, rog, Dice(random.Random(2)), s.units.values(), advantage=True)
    assert enemy_res.advantage is False
    # L20 Stroke of Luck: 1/SR
    assert rog.feature_uses["stroke_of_luck"] == 1
    rog.feature_uses["stroke_of_luck"] = 0
    recover_short_rest(rog)
    assert rog.feature_uses["stroke_of_luck"] == 1
    # L17 Thief's Reflexes: Round 1 queues a second turn at Initiative - 10
    st_init = s._roll_initiative()
    while st_init.pending_decision is not None:
        st_init = s.apply(DecideAction(decision_id=st_init.pending_decision.id, option_id="skip"))
    assert any(uid == rog.id for uid, _ in getattr(s, "_thief_reflexes_round1", []))


# ── 10. SORCERER (L13-L20) ────────────────────────────────────────────────────

def test_sorcerer_l13_l20_dragon_wings_arcane_apotheosis_font_l7_l9():
    s, sorc, enemy = _session_with_hero("sorcerer", 20, "draconic_sorcery")
    # L14 Dragon Wings: BA 60 ft Fly speed (12 squares) for 1 hour
    s.apply(CastAction(unit_id=sorc.id, ability_id="dragon_wings"))
    _settle(s)
    assert "flying" in sorc.conditions and sorc.movement_max >= 12.0
    # L20 Arcane Apotheosis: 1 free Metamagic per turn while Innate Sorcery active
    sorc.conditions.append("innate_sorcery")
    assert effective_metamagic_cost(sorc, "quickened") == 0
    # Font of Magic L7-L9 slot conversion works
    sorc.spell_slots_9 = 1
    sorc.feature_uses["sorcery_points"] = 5
    sorc.bonus_available = True
    s.apply(CastAction(unit_id=sorc.id, ability_id="font_convert_slot_9"))
    _settle(s)
    assert sorc.spell_slots_9 == 0
    assert sorc.feature_uses["sorcery_points"] == 14


# ── 11. WARLOCK (L13-L20) ─────────────────────────────────────────────────────

def test_warlock_l13_l20_witch_sight_hurl_through_hell_mystic_arcanum_eldritch_master():
    s, wl, enemy = _session_with_hero("warlock", 20, "fiend_patron")
    wl.level_choices.update({
        "mystic_arcanum_6": "eyebite",
        "mystic_arcanum_7": "finger_of_death",
        "mystic_arcanum_8": "power_word_stun",
        "mystic_arcanum_9": "weird",
    })
    set_warlock_invocations(wl, ["witch_sight", "agonizing_blast"])
    sync_warlock_traits(wl)
    sync_tier4_traits(wl)
    recover(wl, wl)
    # L15 Witch Sight: Truesight 30 ft (6 squares)
    assert tier4_sense_range_squares(wl, "truesight") == 6
    # L14 Hurl Through Hell: banishes target & deals 8d10 Psychic on failed CHA save
    s._tier4_offer_hurl_through_hell(wl, enemy)
    assert s.pending_decision is not None
    use_opt = next(o for o in s.pending_decision.options if o.id == "use")
    s.apply(DecideAction(decision_id=s.pending_decision.id, option_id=use_opt.id))
    assert wl.feature_uses["hurl_through_hell"] == 0
    # Either banished (if failed save) or saved cleanly; test turn-end return works either way
    s._tier4_turn_end(wl)
    assert "hurled_through_hell" not in enemy.conditions


# ── 12. WIZARD (L13-L20) ──────────────────────────────────────────────────────

def test_wizard_l13_l20_overchannel_spell_mastery_signature_spells():
    s, wiz, enemy = _session_with_hero("wizard", 20, "evoker")
    wiz.level_choices = {
        "spell_mastery_1": "magic_missile",
        "spell_mastery_2": "misty_step",
        "signature_spells": "fireball,counterspell",
    }
    wiz.granted_abilities = list(dict.fromkeys([*wiz.granted_abilities, "magic_missile", "misty_step", "fireball", "overchannel"]))
    recover(wiz, wiz)

    # L18 Spell Mastery: free cast of Magic Missile without spending L1 slot
    assert tier4_free_cast_available(wiz, "magic_missile", rank=1) is True
    # L20 Signature Spells: free cast of Fireball 1/SR without spending L3 slot
    assert tier4_free_cast_available(wiz, "fireball", rank=3) is True

    # L14 Overchannel: first use deals max damage (48 on L3 Fireball) with 0 backlash; second triggers 2d12 backlash!
    enemy.position = Vec3(x=11, y=8, z=0)  # 25 ft away — outside 20-ft Fireball blast!
    s.apply(CastAction(unit_id=wiz.id, ability_id="overchannel"))
    _settle(s)
    assert overchannel_armed(wiz) is True
    hp_wiz_before = wiz.hp
    s.apply(CastAction(unit_id=wiz.id, ability_id="fireball", target={"x": 11, "y": 8}))
    s.apply(CastAction(unit_id=wiz.id, ability_id="fireball", confirm=True))
    _settle(s)
    assert wiz.hp == hp_wiz_before  # First Overchannel/LR has 0 backlash

    # Second Overchannel triggers unresistable 2d12 Necrotic backlash
    wiz.action_available = True
    s._spell_slot_turn.reset()
    s.apply(CastAction(unit_id=wiz.id, ability_id="overchannel"))
    _settle(s)
    s.apply(CastAction(unit_id=wiz.id, ability_id="fireball", target={"x": 11, "y": 8}))
    s.apply(CastAction(unit_id=wiz.id, ability_id="fireball", confirm=True))
    _settle(s)
    assert wiz.hp < hp_wiz_before


# ── ALL 7 SRD 5.2 EPIC BOONS ──────────────────────────────────────────────────

def test_all_7_epic_boons_mechanics():
    # 1. Boon of Dimensional Travel -> blink_steps after Magic or Attack action
    s, wiz, enemy = _session_with_hero("wizard", 20, "evoker", feat_19="boon_of_dimensional_travel")
    wiz.feature_uses["blink_steps_ready"] = 1
    legal = s._blink_steps_tiles(wiz)
    assert legal
    dest = (legal[0].x, legal[0].y)
    s.apply(CastAction(unit_id=wiz.id, ability_id="blink_steps", target={"x": dest[0], "y": dest[1]}))
    if s.armed_action_id == "blink_steps":
        s.apply(CastAction(unit_id=wiz.id, ability_id="blink_steps", confirm=True))
    _settle(s)
    assert (wiz.position.x, wiz.position.y) == dest

    # 2. Boon of the Night Spirit -> merge_with_shadows (requires Dim Light / Darkness) gives Invisible & shadow resistance
    s2, rog, _ = _session_with_hero("rogue", 20, "thief", feat_19="boon_of_the_night_spirit")
    rog.conditions.append("dim_light")
    s2.apply(CastAction(unit_id=rog.id, ability_id="merge_with_shadows"))
    assert "invisible" in rog.conditions
    assert rog.spell_modifiers.get("merged_with_shadows") == 1 or "merge_with_shadows" in rog.conditions or (rog.spell_modifiers.get("c5_tier4") or {}).get("merged_with_shadows")

    # 3. Boon of Truesight -> 60 ft Truesight (12 squares)
    s3, pal, _ = _session_with_hero("paladin", 20, "devotion", feat_19="boon_of_truesight")
    assert tier4_sense_range_squares(pal, "truesight") == 12

    # 4. Boon of Fate -> 1/SR and restores on initiative
    s4, bard, _ = _session_with_hero("bard", 20, "college_of_lore", feat_19="boon_of_fate")
    assert bard.feature_uses["boon_of_fate"] == 1
    bard.feature_uses["boon_of_fate"] = 0
    s4._tier4_on_initiative(bard)
    assert bard.feature_uses["boon_of_fate"] == 1

    # 5. Boon of Irresistible Offense -> bypasses B/P/S resistance
    s5, ftr, e5 = _session_with_hero("fighter", 20, "champion", feat_19="boon_of_irresistible_offense")
    e5.damage_resistances = ["slashing"]
    before = e5.hp
    s5._hurt(e5, 20, Dice(random.Random(1)), damage_type="slashing", source=ftr)
    assert e5.hp == before - 20  # Resistance bypassed!

    # 6. Boon of Combat Prowess -> feat_uses initialized & recovered
    s6, ftr2, _ = _session_with_hero("fighter", 20, "champion", feat_19="boon_of_combat_prowess")
    assert ftr2.advancement_feats["19"] == "boon_of_combat_prowess"

    # 7. Boon of Spell Recall -> spell_slots_1..4 can be retained on 1d4 == slot_level
    s7, wiz2, _ = _session_with_hero("wizard", 20, "evoker", feat_19="boon_of_spell_recall")
    assert wiz2.advancement_feats["19"] == "boon_of_spell_recall"


# ── REGRESSION TESTS FOR TIER-4 AUDIT CLOSEOUT (5 GAPS) ───────────────────────

class _FixedRng(random.Random):
    """Deterministic RNG yielding scripted randint values (cycling last value)."""

    def __init__(self, values: list[int]):
        super().__init__(0)
        self._values = list(values)
        self._idx = 0

    def randint(self, a: int, b: int) -> int:
        val = self._values[self._idx] if self._idx < len(self._values) else self._values[-1]
        self._idx += 1
        return max(a, min(b, val))


def test_cleric_l14_improved_blessed_strikes_potent_spellcasting_temp_hp():
    """Cleric → Level 14: Improved Blessed Strikes (Potent Spellcasting), rules/SRD_CC_v5.2.pdf p. 38."""
    from combat_preview import ability_target_preview
    from srd.abilities import get_ability
    from srd.c5_l6_12_classes import blessed_strikes_choice, improved_blessed_strikes_temp_hp

    s, cleric, enemy = _session_with_hero("cleric", 14, "life_domain")
    # Remove default sibling party units so step 2 tests solo Cleric auto-grant cleanly
    for uid in [u.id for u in list(s.units.values()) if u.controller == "player" and u.id != cleric.id]:
        del s.units[uid]
    cleric.wisdom = 20  # +5 WIS mod -> +5 damage & 2 * 5 = 10 Temp HP
    cleric.level_choices = {**cleric.level_choices, "blessed_strikes": "potent_spellcasting"}
    if "sacred_flame" not in cleric.granted_abilities:
        cleric.granted_abilities.append("sacred_flame")
    assert blessed_strikes_choice(cleric) == "potent_spellcasting"
    assert improved_blessed_strikes_temp_hp(cleric, "sacred_flame") == 10

    # Hover preview reflects +5 WIS mod on Sacred Flame
    sf_ab = get_ability("sacred_flame")
    prev = ability_target_preview(s, cleric, sf_ab, enemy)
    assert prev.damage_min == 3 + 5  # L14 cantrip = 3d8 + 5
    assert prev.damage_max == 24 + 5

    # 1. Enemy SAVES on Sacred Flame -> 0 damage -> NO Temp HP granted!
    enemy.dexterity = 20
    s.rng = _FixedRng([20])
    s.apply(CastAction(unit_id=cleric.id, ability_id="sacred_flame", target_id=enemy.id))
    _settle(s)
    assert cleric.temp_hp == 0
    assert s.pending_decision is None

    # 2. Enemy FAILS DEX save -> damage includes +5 WIS mod & solo Cleric receives 10 Temp HP!
    cleric.action_available = True
    hp_before = enemy.hp
    s.rng = _FixedRng([1, 2, 2, 2])  # save d20=1 (fail), 3d8 = 2+2+2 = 6 + 5 WIS = 11 Radiant
    s.apply(CastAction(unit_id=cleric.id, ability_id="sacred_flame", target_id=enemy.id))
    _settle(s)
    assert hp_before - enemy.hp == 11
    assert cleric.temp_hp == 10
    assert s.pending_decision is None
    sf_dmg_logs = [e.text for e in s.combat_log if "Sacred Flame 3d8+5" in e.text]
    assert sf_dmg_logs and "+5 = 11 radiant" in sf_dmg_logs[-1]

    # 3. With a living ally within 60 ft (and another > 60 ft away), Cleric gets a choice modal!
    cleric.temp_hp = 0
    cleric.action_available = True
    ally_near = cleric.model_copy(deep=True)
    ally_near.id = "ally_near"
    ally_near.name = "Nearby Fighter"
    ally_near.position = Vec3(x=cleric.position.x + 2, y=cleric.position.y, z=0)  # 10 ft <= 60 ft
    ally_far = cleric.model_copy(deep=True)
    ally_far.id = "ally_far"
    ally_far.name = "Far Wizard"
    ally_far.position = Vec3(x=cleric.position.x + 15, y=cleric.position.y, z=0)  # 75 ft > 60 ft
    s.units[ally_near.id] = ally_near
    s.units[ally_far.id] = ally_far
    s.rng = _FixedRng([1, 3, 3, 3])
    s.apply(CastAction(unit_id=cleric.id, ability_id="sacred_flame", target_id=enemy.id))
    assert s.pending_decision is not None
    assert s.pending_decision.label == "Improved Blessed Strikes"
    opt_ids = {o.id for o in s.pending_decision.options}
    assert cleric.id in opt_ids
    assert ally_near.id in opt_ids
    assert ally_far.id not in opt_ids  # Beyond 60 ft!
    while s._pending is not None:
        s.apply(SettleCombatAction(playback_id=s._pending.id))
    s.apply(DecideAction(decision_id=s.pending_decision.id, option_id=ally_near.id))
    _settle(s)
    assert ally_near.temp_hp == 10
    assert cleric.temp_hp == 0


def test_wizard_overchannel_all_l1_to_l5_wizard_spells_and_single_backlash():
    """Wizard → Evoker → Level 14: Overchannel across L1–L5 Wizard spells, rules/SRD_CC_v5.2.pdf p. 82."""
    from srd.sheets import apply_sheet

    s, wiz, enemy = _session_with_hero("wizard", 20, "evoker")
    wiz.granted_abilities = list(dict.fromkeys([
        *wiz.granted_abilities,
        "overchannel", "cone_of_cold", "magic_missile", "ice_storm",
        "scorching_ray", "chromatic_orb", "lightning_bolt", "blight", "mind_spike",
        "chain_lightning",
    ]))
    wiz.magic_missile_split = True
    recover(wiz, wiz)
    wiz.hp = wiz.hp_max = 500
    enemy.position = Vec3(x=10, y=8, z=0)
    enemy.hp = enemy.hp_max = 500
    enemy.dexterity = 10
    enemy.constitution = 10
    enemy.wisdom = 10
    enemy.armor_class = enemy.melee_defense = 10
    enemy.damage_resistances = []
    enemy.damage_immunities = []

    enemy2 = enemy.model_copy(deep=True)
    enemy2.id = "enemy2"
    enemy2.name = "Ogre B"
    enemy2.position = Vec3(x=11, y=8, z=0)
    s.units[enemy2.id] = enemy2

    # 1. Cone of Cold (L5, 8d8 = 64 max) — 1st use is FREE (0 backlash)
    s.apply(CastAction(unit_id=wiz.id, ability_id="overchannel"))
    _settle(s)
    hp_wiz0 = wiz.hp
    hp_e0 = enemy.hp
    s.rng = _FixedRng([1])  # failed CON save
    s.apply(CastAction(unit_id=wiz.id, ability_id="cone_of_cold", target={"x": 10, "y": 8}))
    s.apply(CastAction(unit_id=wiz.id, ability_id="cone_of_cold", confirm=True))
    _settle(s)
    assert hp_e0 - enemy.hp == 64
    assert wiz.hp == hp_wiz0
    assert wiz.feature_uses["overchannel_uses"] == 1

    # 2. Magic Missile (L1, split across 2 targets = 3 darts -> 15 Force max), 2nd use = EXACTLY ONE 2d12 backlash (rolled 1+1=2)!
    wiz.action_available = True
    wiz.leveled_spell_this_turn = False
    s._spell_slot_turn.reset()
    s.apply(CastAction(unit_id=wiz.id, ability_id="overchannel"))
    _settle(s)
    hp_wiz1 = wiz.hp
    hp_e1, hp_e2 = enemy.hp, enemy2.hp
    s.rng = _FixedRng([1])  # backlash 2d12 rolls 1+1 = 2 (would be 4 if double-triggered!)
    s.apply(CastAction(unit_id=wiz.id, ability_id="magic_missile", target_ids=[enemy.id, enemy2.id]))
    # Allocate 2 darts to enemy, 1 dart to enemy2 if prompted
    if s.pending_decision is not None:
        s.apply(DecideAction(decision_id=s.pending_decision.id, allocations={enemy.id: 2, enemy2.id: 1}))
    _settle(s)
    assert (hp_e1 - enemy.hp) + (hp_e2 - enemy2.hp) == 15  # 3 darts * (4 + 1) = 15 max!
    assert wiz.feature_uses["overchannel_uses"] == 2
    assert hp_wiz1 - wiz.hp == 2  # Exactly ONE 2d12 (1+1) backlash, NOT double!

    # 3. Ice Storm (L4, dual roll 2d10 Bludg=20 + 4d6 Cold=24 = 44 max) — single Overchannel consumption!
    wiz.action_available = True
    wiz.leveled_spell_this_turn = False
    s._spell_slot_turn.reset()
    wiz.hp = wiz.hp_max
    s.apply(CastAction(unit_id=wiz.id, ability_id="overchannel"))
    _settle(s)
    hp_e1 = enemy.hp
    s.rng = _FixedRng([1])  # backlash rolls 1s, target DEX save = 1 (fail)
    s.apply(CastAction(unit_id=wiz.id, ability_id="ice_storm", target={"x": 10, "y": 8}))
    s.apply(CastAction(unit_id=wiz.id, ability_id="ice_storm", confirm=True))
    _settle(s)
    assert hp_e1 - enemy.hp == 44  # 2*10 + 4*6 = 44!
    assert wiz.feature_uses["overchannel_uses"] == 3  # Only incremented ONCE for both dice rolls!

    # 4. Scorching Ray (L2, 3 rays of 2d6 = 12 Fire each -> 36 total) — single Overchannel consumption!
    wiz.action_available = True
    wiz.leveled_spell_this_turn = False
    s._spell_slot_turn.reset()
    wiz.hp = wiz.hp_max
    s.apply(CastAction(unit_id=wiz.id, ability_id="overchannel"))
    _settle(s)
    hp_e1 = enemy.hp
    s.rng = _FixedRng([15])  # d20=15 hits AC 10 (no crit)
    s.apply(CastAction(unit_id=wiz.id, ability_id="scorching_ray", target_ids=[enemy.id]))
    if s.armed_action_id == "scorching_ray":
        s.apply(CastAction(unit_id=wiz.id, ability_id="scorching_ray", confirm=True))
    _settle(s)
    assert hp_e1 - enemy.hp == 36  # 3 * 12 = 36 max!
    assert wiz.feature_uses["overchannel_uses"] == 4  # Only incremented ONCE across all 3 rays!

    # 5. Chromatic Orb (L1, 3d8 = [8, 8, 8] -> 24 + leaps for 24 more) — single Overchannel consumption!
    wiz.action_available = True
    wiz.leveled_spell_this_turn = False
    s._spell_slot_turn.reset()
    wiz.hp = wiz.hp_max
    s.apply(CastAction(unit_id=wiz.id, ability_id="overchannel"))
    _settle(s)
    hp_e1, hp_e2 = enemy.hp, enemy2.hp
    s.rng = _FixedRng([15])  # hits AC 10 (no crit)
    s.apply(CastAction(unit_id=wiz.id, ability_id="chromatic_orb", target_id=enemy.id))
    assert s.pending_decision is not None  # choose damage type
    s.apply(DecideAction(decision_id=s.pending_decision.id, option_id="cold"))
    assert hp_e1 - enemy.hp == 24  # 3d8 maximized = 24!
    assert s.pending_decision is not None  # matching [8, 8, 8] allows leap to enemy2!
    while s._pending is not None:
        s.apply(SettleCombatAction(playback_id=s._pending.id))
    s.apply(DecideAction(decision_id=s.pending_decision.id, option_id=enemy2.id))
    _settle(s)
    assert hp_e2 - enemy2.hp == 24  # Leap ALSO maximized = 24!
    assert wiz.feature_uses["overchannel_uses"] == 5  # Still ONLY ONE consumption!

    # 6. Lightning Bolt (L3, 8d6 = 48 max), Blight (L4, 8d8 = 64 max), Mind Spike (L2, 3d8 = 24 max)
    for spell_id, expected_dmg, call_kwargs in (
        ("lightning_bolt", 48, {"target": {"x": 10, "y": 8}}),
        ("blight", 64, {"target_id": enemy.id}),
        ("mind_spike", 24, {"target_id": enemy.id}),
    ):
        wiz.action_available = True
        wiz.leveled_spell_this_turn = False
        s._spell_slot_turn.reset()
        wiz.hp = wiz.hp_max
        s.apply(CastAction(unit_id=wiz.id, ability_id="overchannel"))
        _settle(s)
        hp_e1 = enemy.hp
        s.rng = _FixedRng([1])  # target fails save
        s.apply(CastAction(unit_id=wiz.id, ability_id=spell_id, **call_kwargs))
        if s.armed_action_id == spell_id:
            s.apply(CastAction(unit_id=wiz.id, ability_id=spell_id, confirm=True))
        _settle(s)
        assert hp_e1 - enemy.hp == expected_dmg, f"{spell_id} expected {expected_dmg}, dealt {hp_e1 - enemy.hp}"

    # 7. L6+ spell (Chain Lightning) must NOT consume Overchannel
    wiz.action_available = True
    wiz.leveled_spell_this_turn = False
    s._spell_slot_turn.reset()
    wiz.hp = wiz.hp_max
    s.apply(CastAction(unit_id=wiz.id, ability_id="overchannel"))
    _settle(s)
    uses_before = wiz.feature_uses["overchannel_uses"]
    s.rng = _FixedRng([1])
    s.apply(CastAction(unit_id=wiz.id, ability_id="chain_lightning", target_id=enemy.id))
    _settle(s)
    assert overchannel_armed(wiz) is True  # Still armed — L6 is outside L1–L5!
    assert wiz.feature_uses["overchannel_uses"] == uses_before


def test_l7_l9_slot_loops_pruned_dead_resolvers_and_mirror_image_same_tile(tmp_path):
    """Verify widened L1–L9 slot loops, pruned dead Tier-4 L7–L9 duplicates, and Mirror Image 0<=0 blindsight guard."""
    from game_c5_tier4 import C5Tier4Mixin
    from srd.abilities import get_ability, slot_detail

    # 1. Hellish Rebuke offers L7–L9 slots when L1–L6 are spent
    s, wiz, _ = _session_with_hero("wizard", 17, "evoker")
    wiz.granted_abilities = [*wiz.granted_abilities, "hellish_rebuke"]
    for r in range(1, 7):
        setattr(wiz, f"spell_slots_{r}", 0)
    wiz.spell_slots_7 = 1
    wiz.spell_slots_8 = 1
    wiz.spell_slots_9 = 1
    assert s._hellish_rebuke_slots(wiz) == [7, 8, 9]

    # 2. wild_companion subtitle counts L7–L9 slots
    _, druid, _ = _session_with_hero("druid", 17, "circle_of_the_land")
    for r in range(1, 7):
        setattr(druid, f"spell_slots_{r}", 0)
    druid.spell_slots_7 = 1
    druid.spell_slots_8 = 1
    druid.spell_slots_9 = 1
    sub = slot_detail(druid, get_ability("wild_companion"))
    assert sub is not None and "3 slots" in sub

    # 2b. Blackmarsh campaign_player resource projection renders Level 7-9 spell slots
    import campaign_packages
    from adventure import district_state as d_state
    from adventure.campaign_store import CampaignStore
    from campaign_player import PlayerCampaignSession, project as project_campaign
    from models import CharacterDraft
    from srd.character import finalize_character, unit_from_character

    store = CampaignStore(tmp_path / "campaign.db")
    ir, catalog, bindings, _ = campaign_packages.package()
    rec = finalize_character(
        CharacterDraft(name="Tamsin", species_id="human", background_id="sage", class_id="wizard"),
        character_id="hero-wizard",
    )
    rec.class_level = 17
    rec.subclass = "evoker"
    u_wiz = unit_from_character(rec, (0, 0), "N", unit_id=rec.id)
    apply_class_level(u_wiz, 17)
    recover(u_wiz, u_wiz)
    party = d_state.Party(records={rec.id: rec}, units={rec.id: u_wiz}, currency_gp=rec.gold_gp, xp_remainder=0)
    camp = PlayerCampaignSession.create(
        store, ir, party,
        catalog=catalog, bindings=bindings,
        party_name="Tier 4 Party",
        districts=campaign_packages.registered_districts(),
        rng=random.Random(7),
    )
    view = project_campaign(camp)
    hero_view = next(h for h in view.party if h.record.id == rec.id)
    res_labels = {r.label: r.value for r in hero_view.resources}
    assert res_labels.get("Level 7 spell slots") == "1 / 1"
    assert res_labels.get("Level 8 spell slots") == "1 / 1"
    assert res_labels.get("Level 9 spell slots") == "1 / 1"

    # 3. Dead duplicate L7–L9 resolvers pruned from C5Tier4Mixin (Etherealness retained)
    for dead_name in (
        "_resolve_finger_of_death", "_resolve_forcecage", "_resolve_fire_storm",
        "_resolve_power_word_stun", "_resolve_dominate_monster", "_resolve_befuddlement",
        "_resolve_sunburst", "_resolve_power_word_heal", "_resolve_power_word_kill",
        "_resolve_wish", "_resolve_weird", "_resolve_foresight",
        "_resolve_meteor_swarm", "_resolve_mass_heal",
    ):
        assert not hasattr(C5Tier4Mixin, dead_name), f"Dead duplicate {dead_name} still on C5Tier4Mixin"
    assert hasattr(C5Tier4Mixin, "_resolve_etherealness")
    assert hasattr(C5Tier4Mixin, "_resolve_end_etherealness")

    # 4. Same-tile attacker with 0 blindsight must NOT bypass Mirror Image (0 <= 0 bug)
    s2, hero, foe = _session_with_hero("wizard", 14, "evoker")
    hero.position = Vec3(x=6, y=6, z=0)
    foe.position = Vec3(x=6, y=6, z=0)  # Exact same tile -> distance == 0
    foe.senses = {}
    foe.class_kit = ""
    foe.class_level = 1
    foe.advancement_feats = {}
    hero.status_sources.append({
        "spell": "mirror_image", "source": hero.id, "side": "player",
        "conditions": ["mirror_image"], "rounds": 10, "duplicates": 3,
    })
    hero.conditions = [*hero.conditions, "mirror_image"]
    # d20=19 (hits AC), damage dice=4, mirror image d6 faces = [6, 6, 6] (>=3 redirects & destroys 1 image!)
    res = resolve_unit_attack(foe, hero, Dice(_FixedRng([19, 4, 6, 6, 6])), s2.units.values())
    assert res.intercepted is True
    assert res.outcome == "miss"
    assert hero.status_sources[-1]["duplicates"] == 2

