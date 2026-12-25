"""Unit tests for exact SRD 5.2 border creature stat blocks & traits.

Every assertion is grounded directly in `rules/SRD_CC_v5.2.pdf` (attribution in
`NOTICE`):
- Troll & Troll Limb (p. 330): Regeneration (15 / 5 HP), Acid/Fire suppression,
  death only at 0 HP without regenerating, Loathsome Limbs (4/Day, Bloodied +
  15+ Slashing), limb regrow clearing Exhaustion.
- Ochre Jelly (p. 309) & Black Pudding (pp. 262–263): Blindsight 60 ft, Amorphous,
  Spider Climb, immunities, Reaction Split (Large/Medium, 10+ HP, Bloodied or
  Lightning/Slashing), Corrosive Form (1d8 Acid recoil, nonmagical weapon -1 to -5
  destruction, nonmagical ammo destruction, Dissolving Pseudopod armor -1 to AC 10,
  Mending penalty removal).
- Humanoid templates: Bandit (p. 258), Bandit Captain (pp. 258–259), Guard & Guard
  Captain (p. 293), Knight (p. 299), Noble (p. 309), Scout (p. 319), Tough & Tough
  Boss (p. 329), Warrior Veteran (p. 334), Gladiator (p. 286).
"""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from models import Unit, Vec3
from srd.creatures_borders import (
    BANDIT,
    BANDIT_CAPTAIN,
    BLACK_PUDDING,
    BORDERS_BLOCKS,
    GLADIATOR,
    GUARD,
    GUARD_CAPTAIN,
    KNIGHT,
    NOBLE,
    OCHRE_JELLY,
    SCOUT,
    TOUGH,
    TOUGH_BOSS,
    TROLL,
    TROLL_LIMB,
    WARRIOR_VETERAN,
    CorrodedArmorState,
    CorrodedWeaponState,
    TrollCombatTracker,
    apply_borders_block,
    block_for,
    has_pack_tactics_advantage,
    mend_corroded_armor,
    mend_corroded_weapon,
    record_troll_damage,
    resolve,
    resolve_corrosive_ammunition,
    resolve_corrosive_form_melee_hit,
    resolve_dissolving_pseudopod_armor,
    resolve_gladiator_shield_bash,
    resolve_ooze_split,
    resolve_parry_reaction,
    resolve_troll_loathsome_limbs,
    resolve_troll_start_of_turn,
)


def _dummy_unit(hp: int, hp_max: int, *, size: str = "large", dead: bool = False):
    return SimpleNamespace(hp=hp, hp_max=hp_max, size=size, dead=dead)


def test_exact_srd52_stat_block_registry_and_unit_overlay():
    assert resolve("Troll") is TROLL
    assert resolve("Troll Limb") is TROLL_LIMB
    assert resolve("Ochre Jelly") is OCHRE_JELLY
    assert resolve("Black Pudding") is BLACK_PUDDING
    assert resolve("Bandit") is BANDIT
    assert resolve("Bandit Captain") is BANDIT_CAPTAIN
    assert resolve("Scout") is SCOUT
    assert resolve("Guard") is GUARD
    assert resolve("Guard Captain") is GUARD_CAPTAIN
    assert resolve("Noble") is NOBLE
    assert resolve("Warrior Veteran") is WARRIOR_VETERAN
    assert resolve("Knight") is KNIGHT
    assert resolve("Tough") is TOUGH
    assert resolve("Tough Boss") is TOUGH_BOSS
    assert resolve("Gladiator") is GLADIATOR

    with pytest.raises(ValueError, match="Unknown borders SRD reference"):
        resolve("Frost Giant")

    # Exact SRD 5.2 numeric anchors
    assert (TROLL.page, TROLL.ac if hasattr(TROLL, "ac") else TROLL.armor_class, TROLL.hp, TROLL.xp) == (330, 15, 94, 1800)
    assert (OCHRE_JELLY.page, OCHRE_JELLY.armor_class, OCHRE_JELLY.hp, OCHRE_JELLY.xp) == (309, 8, 52, 450)
    assert (BLACK_PUDDING.page, BLACK_PUDDING.armor_class, BLACK_PUDDING.hp, BLACK_PUDDING.xp) == (262, 7, 68, 1100)
    assert (BANDIT_CAPTAIN.page, BANDIT_CAPTAIN.armor_class, BANDIT_CAPTAIN.hp, BANDIT_CAPTAIN.xp) == (258, 15, 52, 450)
    assert (WARRIOR_VETERAN.page, WARRIOR_VETERAN.armor_class, WARRIOR_VETERAN.hp, WARRIOR_VETERAN.xp) == (334, 17, 65, 700)
    assert (KNIGHT.page, KNIGHT.armor_class, KNIGHT.hp, KNIGHT.xp) == (299, 18, 52, 700)
    assert (GLADIATOR.page, GLADIATOR.armor_class, GLADIATOR.hp, GLADIATOR.xp) == (286, 16, 112, 1800)

    # Apply onto a real `models.Unit` and confirm Large 2x2 footprint & immunities.
    unit = Unit(id="e1", name="Black Pudding", kind="bandit_short_sword", controller="ai", position=Vec3(x=5, y=5))
    apply_borders_block(unit, BLACK_PUDDING)
    assert block_for(unit) is BLACK_PUDDING
    assert unit.hp == 68 and unit.hp_max == 68
    assert unit.armor_class == 7
    assert unit.footprint_w == 2 and unit.footprint_h == 2
    assert set(unit.damage_immunities) == {"acid", "cold", "lightning", "slashing"}
    assert "prone" in unit.condition_immunities

    # Gladiator expertise in Athletics (+10 = +4 STR + 2*3 PB; p. 286).
    glad = Unit(id="e2", name="Sigrun", kind="bandit_short_sword", controller="ai", position=Vec3(x=6, y=6))
    apply_borders_block(glad, GLADIATOR)
    assert "athletics" in glad.expertise_skills
    assert glad.footprint_w == 1 and glad.footprint_h == 1
    assert len(BORDERS_BLOCKS) == 15

    # Every single BordersBlock overlays cleanly onto a fresh real `models.Unit`.
    for idx, blk in enumerate(BORDERS_BLOCKS.values()):
        u = Unit(id=f"blk_{idx}", name=blk.srd_ref, kind="bandit_short_sword", controller="ai", position=Vec3(x=1, y=1))
        apply_borders_block(u, blk)
        assert u.stat_block == blk.id
        assert u.hp == blk.hp and u.armor_class == blk.armor_class
        assert u.footprint_w == blk.footprint_squares and u.footprint_h == blk.footprint_squares


def test_troll_regeneration_fire_acid_suppression_and_death_rule():
    # SRD 5.2 p. 330: regains 15 HP at start of turn; even at 0 HP unless Acid/Fire suppressed!
    troll = _dummy_unit(hp=0, hp_max=94)
    tracker = TrollCombatTracker()

    # Dropping to 0 HP from Slashing/Bludgeoning does NOT kill the Troll on its next turn.
    record_troll_damage(tracker, TROLL, damage_type="slashing", amount=20)
    out = resolve_troll_start_of_turn(troll, TROLL, tracker)
    assert out.died is False
    assert out.healed == 15
    assert troll.hp == 15 and troll.dead is False

    # Fire damage suppresses regeneration on the Troll's NEXT turn only.
    troll.hp = 10
    record_troll_damage(tracker, TROLL, damage_type="fire", amount=6)
    sup = resolve_troll_start_of_turn(troll, TROLL, tracker)
    assert sup.was_suppressed is True
    assert sup.healed == 0
    assert sup.died is False
    assert troll.hp == 10

    # Turn after suppression (with no new Fire/Acid), regeneration resumes cleanly!
    resumed = resolve_troll_start_of_turn(troll, TROLL, tracker)
    assert resumed.was_suppressed is False
    assert resumed.healed == 15
    assert troll.hp == 25

    # Acid damage + 0 HP kills the Troll permanently at start of its turn.
    troll.hp = 0
    record_troll_damage(tracker, TROLL, damage_type="acid", amount=8)
    killed = resolve_troll_start_of_turn(troll, TROLL, tracker)
    assert killed.died is True
    assert killed.was_suppressed is True
    assert troll.dead is True and troll.hp == 0

    # Troll Limb regenerates 5 HP/turn (p. 330).
    limb = _dummy_unit(hp=4, hp_max=14, size="small")
    limb_tracker = TrollCombatTracker()
    limb_out = resolve_troll_start_of_turn(limb, TROLL_LIMB, limb_tracker)
    assert limb_out.healed == 5 and limb.hp == 9


def test_troll_loathsome_limbs_and_regrowth_clears_exhaustion():
    # SRD 5.2 p. 330: ends any turn Bloodied (<= 47 HP) after 15+ Slashing damage -> spawns Troll Limb.
    troll = _dummy_unit(hp=40, hp_max=94)
    tracker = TrollCombatTracker()

    # 14 slashing is not enough.
    record_troll_damage(tracker, TROLL, damage_type="slashing", amount=14)
    no_sever = resolve_troll_loathsome_limbs(troll, TROLL, tracker)
    assert no_sever.severed is False

    # 15+ slashing while Bloodied severs a limb, adds 1 Exhaustion, decrements 4/Day uses.
    record_troll_damage(tracker, TROLL, damage_type="slashing", amount=18)
    severed = resolve_troll_loathsome_limbs(troll, TROLL, tracker)
    assert severed.severed is True
    assert severed.spawn_block_id == "troll_limb"
    assert severed.exhaustion_levels == 1
    assert severed.uses_remaining == 3

    # Next time the Troll regains HP via Regeneration, missing limbs regrow and Exhaustion clears.
    regen = resolve_troll_start_of_turn(troll, TROLL, tracker)
    assert regen.healed == 15
    assert regen.limbs_regrown is True
    assert tracker.missing_limbs_exhaustion == 0


def test_ooze_split_rules_ochre_jelly_and_black_pudding():
    # SRD 5.2 p. 309 & pp. 262-263: Large/Medium, 10+ HP, Reaction, Bloodied or Lightning/Slashing.
    jelly = _dummy_unit(hp=51, hp_max=52, size="large")
    out_slash = resolve_ooze_split(jelly, OCHRE_JELLY, trigger_damage_type="slashing")
    assert out_slash.split is True
    assert len(out_slash.children) == 2
    assert all(c.size == "medium" and c.hp == 25 and c.footprint_squares == 1 for c in out_slash.children)

    # Medium Black Pudding becoming Bloodied at 19 HP splits into two Small puddings with 9 HP each.
    med_pudding = _dummy_unit(hp=19, hp_max=34, size="medium")
    out_bloodied = resolve_ooze_split(med_pudding, BLACK_PUDDING, became_bloodied=True)
    assert out_bloodied.split is True
    assert all(c.size == "small" and c.hp == 9 for c in out_bloodied.children)

    # Small ooze cannot split; < 10 HP cannot split; no Reaction cannot split; Bludgeoning without Bloodied cannot split.
    small_ooze = _dummy_unit(hp=12, hp_max=20, size="small")
    assert resolve_ooze_split(small_ooze, BLACK_PUDDING, trigger_damage_type="lightning").split is False
    low_hp = _dummy_unit(hp=9, hp_max=52, size="large")
    assert resolve_ooze_split(low_hp, OCHRE_JELLY, trigger_damage_type="slashing").split is False
    assert resolve_ooze_split(jelly, OCHRE_JELLY, trigger_damage_type="lightning", has_reaction=False).split is False
    assert resolve_ooze_split(jelly, OCHRE_JELLY, trigger_damage_type="bludgeoning", became_bloodied=False).split is False


def test_black_pudding_corrosive_form_dissolving_armor_and_mending():
    # SRD 5.2 p. 262: melee hit -> 1d8 Acid recoil + nonmagical weapon -1 (destroyed at -5).
    sword = CorrodedWeaponState(item_id="longsword", is_magical=False)
    for step in range(1, 5):
        res = resolve_corrosive_form_melee_hit(sword, acid_roll_d8=5)
        assert res.acid_recoil_damage == 5
        assert res.new_attack_penalty == -step
        assert res.weapon_destroyed is False

    # Mending clears penalties before destruction!
    assert mend_corroded_weapon(sword) is True
    assert sword.attack_penalty == 0

    # Reaching -5 destroys the nonmagical weapon; Mending cannot restore a destroyed weapon.
    for _ in range(5):
        res = resolve_corrosive_form_melee_hit(sword, acid_roll_d8=4)
    assert res.weapon_destroyed is True
    assert mend_corroded_weapon(sword) is False

    # Magical weapon takes Acid recoil damage on wielder, but NEVER corrodes.
    magic_axe = CorrodedWeaponState(item_id="battleaxe_plus1", is_magical=True)
    mres = resolve_corrosive_form_melee_hit(magic_axe, acid_roll_d8=7)
    assert mres.acid_recoil_damage == 7
    assert mres.weapon_penalty_applied is False
    assert magic_axe.attack_penalty == 0

    # Nonmagical ammo destroyed immediately; magical ammo survives.
    assert resolve_corrosive_ammunition(is_magical=False, dealt_damage=True) is True
    assert resolve_corrosive_ammunition(is_magical=True, dealt_damage=True) is False

    # Dissolving Pseudopod corrodes nonmagical armor (-1 AC, destroyed at AC 10; Mending repairs).
    leather = CorrodedArmorState(item_id="leather", base_ac=11, is_magical=False)
    ares = resolve_dissolving_pseudopod_armor(leather)
    assert ares.armor_penalty_applied is True
    assert ares.effective_ac == 10
    assert ares.armor_destroyed is True
    assert mend_corroded_armor(leather) is False

    chain = CorrodedArmorState(item_id="chain_mail", base_ac=16, is_magical=False)
    c1 = resolve_dissolving_pseudopod_armor(chain)
    assert c1.effective_ac == 15 and c1.armor_destroyed is False
    assert mend_corroded_armor(chain) is True
    assert chain.effective_ac == 16


def test_humanoid_commander_traits_parry_pack_tactics_shield_bash():
    # Parry: Warrior Veteran (+2 AC), Gladiator (+3 AC), Knight (+2 AC).
    vet_parry = resolve_parry_reaction(defender_ac=17, attack_total=18, block=WARRIOR_VETERAN)
    assert vet_parry.used is True and vet_parry.effective_ac == 19 and vet_parry.caused_miss is True

    glad_parry = resolve_parry_reaction(defender_ac=16, attack_total=18, block=GLADIATOR)
    assert glad_parry.used is True and glad_parry.effective_ac == 19 and glad_parry.caused_miss is True

    # Already a miss -> Parry does not trigger.
    no_parry = resolve_parry_reaction(defender_ac=18, attack_total=14, block=KNIGHT)
    assert no_parry.used is False

    # Pack Tactics on Tough / Tough Boss (p. 329).
    assert has_pack_tactics_advantage(TOUGH_BOSS, active_allies_within_5ft=1) is True
    assert has_pack_tactics_advantage(TOUGH_BOSS, active_allies_within_5ft=0) is False
    assert has_pack_tactics_advantage(GUARD_CAPTAIN, active_allies_within_5ft=2) is False

    # Gladiator Shield Bash (p. 286): DC 15 STR, 2d4+4 + Prone on Medium or smaller.
    hit_med = resolve_gladiator_shield_bash(str_save_total=12, target_size="medium", roll_2d4=5)
    assert hit_med.saved is False and hit_med.damage == 9 and hit_med.inflicted_prone is True
    hit_large = resolve_gladiator_shield_bash(str_save_total=10, target_size="large", roll_2d4=6)
    assert hit_large.saved is False and hit_large.damage == 10 and hit_large.inflicted_prone is False
    saved = resolve_gladiator_shield_bash(str_save_total=15, target_size="medium", roll_2d4=6)
    assert saved.saved is True and saved.damage == 0 and saved.inflicted_prone is False
