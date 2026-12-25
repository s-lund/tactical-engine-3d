"""Live GameSession & district_w4 integration tests for Borders SRD 5.2 combat traits.

Grounded strictly in `rules/SRD_CC_v5.2.pdf` (attribution in `NOTICE`):
- Monsters -> Troll & Troll Limb (p. 330): Regeneration (15 / 5 HP, Acid/Fire
  suppression, dies only at 0 HP without regenerating), Loathsome Limbs (4/Day).
- Monsters -> Ochre Jelly (p. 309) & Black Pudding (pp. 262-263): Amorphous,
  Split (Reaction on Bloodied or Lightning/Slashing even through Immunity),
  Corrosive Form (1d8 Acid recoil + nonmagical weapon -1/destroyed at -5),
  Dissolving Pseudopod (nonmagical armor -1 AC/destroyed at AC 10), Mending (p. 148).
- Monsters -> Tough Boss (p. 329, Pack Tactics), Gladiator (p. 286, Parry +3 AC).
"""
from __future__ import annotations

import random

from combat import attack_roll_preview, effective_ac
from game import GameSession
from models import AttackAction, EndTurnAction, SettleCombatAction, SettleMoveAction, Unit, Vec3
from srd.abilities import get_ability, legal_targets
from srd.creatures_borders import (
    BLACK_PUDDING,
    GLADIATOR,
    OCHRE_JELLY,
    TOUGH_BOSS,
    TROLL,
    apply_borders_block,
    get_corroded_armor,
    get_corroded_weapon,
    get_troll_tracker,
    mend_unit_corroded_gear,
    unit_armor_corrosion_penalty,
    unit_troll_exhaustion_penalty,
    unit_weapon_corrosion_penalty,
)
from srd.dice import Dice
from srd.sheets import apply_sheet


def _make_session(seed: int = 17) -> GameSession:
    game = GameSession(rng=random.Random(seed))
    game.reset_arena(12, 12)
    game.deployment_pending = False
    game.arena_encounter_id = "test.borders.live"
    game.clear_combat_log()
    return game


def _hero(unit_id: str, name: str, x: int, y: int, *, kind: str = "fighter", armor_category: str = "heavy", ac: int = 16) -> Unit:
    u = apply_sheet(
        Unit(
            id=unit_id,
            name=name,
            kind=kind,  # type: ignore[arg-type]
            controller="player",
            position=Vec3(x=x, y=y, z=0),
            facing="E",
        )
    )
    u.armor_category = armor_category
    u.armor_class = ac
    u.hp = u.hp_max = 60
    return u


def _border_monster(unit_id: str, name: str, block, x: int, y: int, *, kind: str = "troll") -> Unit:
    u = Unit(
        id=unit_id,
        name=name,
        kind=kind,  # type: ignore[arg-type]
        controller="ai",
        position=Vec3(x=x, y=y, z=0),
        facing="W",
    )
    apply_borders_block(u, block)
    return u


def test_troll_regenerates_from_zero_unless_suppressed_by_fire_or_acid() -> None:
    """SRD 5.2 Troll (p. 330): dies only if starting its turn at 0 HP without regenerating."""
    game = _make_session(seed=101)
    hero = _hero("h1", "Alden", 2, 5)
    troll = _border_monster("troll1", "Caravan Troll", TROLL, 5, 5, kind="troll")
    game.units = {hero.id: hero, troll.id: troll}
    game.initiative_order = [hero.id, troll.id]
    game.initiative_counts = {hero.id: 18, troll.id: 10}
    game.initiative_rolls = {hero.id: [18], troll.id: [10]}
    game.initiative_index = 0
    game.round_number = 1
    game.active_unit_id = hero.id
    game.active_side = "player"

    # Drop Troll to 0 HP using non-Acid/Fire Bludgeoning damage.
    game._hurt(troll, 120, Dice(game.rng), damage_type="bludgeoning", source=hero)
    assert troll.hp == 0
    assert troll.dead is False, "Troll at 0 HP must NOT die before its turn starts"
    game._check_combat_over()
    assert game.combat_over is False, "Combat must stay live while downed Troll can regenerate"

    # Downed 0-HP regenerating Troll remains a legal target for Fire Bolt & weapon attacks!
    fire_bolt = get_ability("fire_bolt")
    assert troll in legal_targets(hero, fire_bolt, game.units.values())

    # Without Fire/Acid, starting the Troll's turn regenerates 15 HP and restores consciousness.
    game._start_individual_turn(troll)
    assert troll.dead is False
    assert troll.hp == 15
    assert "downed" not in troll.conditions
    assert "unconscious" not in troll.conditions

    # Hit Troll with Fire while above 0 HP -> Regeneration suppressed on its next turn, then resumes!
    game._hurt(troll, 5, Dice(game.rng), damage_type="fire", source=hero)
    assert troll.hp == 10
    game._start_individual_turn(troll)
    assert troll.hp == 10, "Fire damage must suppress Troll Regeneration on its next turn"
    assert troll.dead is False

    # Next turn (no new Acid/Fire) -> Regeneration resumes (+15 HP -> 25 HP).
    game._start_individual_turn(troll)
    assert troll.hp == 25

    # Drop Troll to 0 HP with Bludgeoning, then apply Acid while downed at 0 HP -> dies at turn start!
    game._hurt(troll, 40, Dice(game.rng), damage_type="bludgeoning", source=hero)
    assert troll.hp == 0 and troll.dead is False
    game._hurt(troll, 4, Dice(game.rng), damage_type="acid", source=hero)
    assert troll.dead is False, "Still dies only when starting its turn at 0 HP without regenerating"

    game._start_individual_turn(troll)
    assert troll.dead is True
    assert troll.hp == 0
    game._check_combat_over()
    assert game.combat_over is True


def test_troll_loathsome_limbs_spawns_acting_regenerating_limb_and_regrows() -> None:
    """SRD 5.2 Troll Loathsome Limbs (p. 330): 15+ Slashing + Bloodied severs an acting Troll Limb."""
    game = _make_session(seed=202)
    hero = _hero("h1", "Alden", 2, 5)
    troll = _border_monster("troll1", "Caravan Troll", TROLL, 5, 5, kind="troll")
    game.units = {hero.id: hero, troll.id: troll}
    game.initiative_order = [hero.id, troll.id]
    game.initiative_counts = {hero.id: 18, troll.id: 10}
    game.initiative_rolls = {hero.id: [18], troll.id: [10]}
    game.initiative_index = 0
    game.round_number = 1
    game.active_unit_id = hero.id
    game.active_side = "player"

    # Bring Troll to Bloodied (94 -> 40 HP) with 54 Slashing damage in a single turn.
    game._hurt(troll, 54, Dice(game.rng), damage_type="slashing", source=hero)
    assert 0 < troll.hp <= troll.hp_max // 2
    assert get_troll_tracker(troll).turn_slashing_damage == 54

    # End hero's turn -> Loathsome Limbs fires on end of ANY turn!
    game._end_individual_turn(hero)
    limbs = [u for u in game.units.values() if u.stat_block == "troll_limb"]
    assert len(limbs) == 1
    limb = limbs[0]
    assert limb.hp == 14 and limb.hp_max == 14 and limb.armor_class == 13
    assert limb.footprint_w == 1 and limb.footprint_h == 1
    assert limb.id in game.initiative_order
    assert game.initiative_order.index(limb.id) == game.initiative_order.index(troll.id) + 1
    assert get_troll_tracker(troll).limbs_severed_today == 1
    assert get_troll_tracker(troll).missing_limbs_exhaustion == 1
    assert unit_troll_exhaustion_penalty(troll) == -2

    # Severed Troll Limb regenerates +5 HP on its own turn and dies at 0 HP if burned.
    game._hurt(limb, 8, Dice(game.rng), damage_type="bludgeoning", source=hero)
    assert limb.hp == 6
    game._start_individual_turn(limb)
    assert limb.hp == 11
    game._hurt(limb, 20, Dice(game.rng), damage_type="fire", source=hero)
    assert limb.hp == 0 and limb.dead is False
    game._start_individual_turn(limb)
    assert limb.dead is True

    # Parent Troll regenerates +15 HP on its turn -> regrows severed limb & clears Exhaustion!
    game._start_individual_turn(troll)
    assert troll.hp == 55
    assert get_troll_tracker(troll).missing_limbs_exhaustion == 0
    assert unit_troll_exhaustion_penalty(troll) == 0


def test_ooze_split_on_slashing_lightning_and_bloodied() -> None:
    """SRD 5.2 Ochre Jelly (p. 309) & Black Pudding (pp. 262-263) Split reaction."""
    game = _make_session(seed=303)
    hero = _hero("h1", "Alden", 2, 5)
    jelly = _border_monster("jelly1", "Ochre Jelly", OCHRE_JELLY, 5, 5, kind="troll")
    pudding = _border_monster("pudding1", "Black Pudding", BLACK_PUDDING, 8, 8, kind="troll")
    game.units = {hero.id: hero, jelly.id: jelly, pudding.id: pudding}
    game.initiative_order = [hero.id, jelly.id, pudding.id]
    game.initiative_counts = {hero.id: 18, jelly.id: 8, pudding.id: 6}
    game.initiative_rolls = {hero.id: [18], jelly.id: [8], pudding.id: [6]}
    game.initiative_index = 0
    game.round_number = 1

    # 1. Slashing hits Ochre Jelly (Immune to Slashing -> 0 HP lost, yet STILL triggers Split!).
    taken = game._hurt(jelly, 14, Dice(game.rng), damage_type="slashing", source=hero)
    assert taken == 0
    jellies = [u for u in game.units.values() if u.stat_block == "ochre_jelly"]
    assert len(jellies) == 2
    for j in jellies:
        assert j.size == "medium"
        assert j.footprint_w == 1 and j.footprint_h == 1
        assert j.hp == 26 and j.hp_max == 26
        assert j.id in game.initiative_order
        assert game.initiative_counts[j.id] == 8

    # 2. Black Pudding crosses Bloodied via Bludgeoning (68 -> 30 HP) -> triggers Split (15 HP each)!
    taken_p = game._hurt(pudding, 38, Dice(game.rng), damage_type="bludgeoning", source=hero)
    assert taken_p == 38
    puddings = [u for u in game.units.values() if u.stat_block == "black_pudding"]
    assert len(puddings) == 2
    for p in puddings:
        assert p.size == "medium"
        assert p.hp == 15 and p.hp_max == 15

    # 3. Medium pudding with Reaction restored splits on Lightning (Immune -> 0 damage, still splits to Small 7 HP!).
    puddings[0].reaction_available = True
    game._hurt(puddings[0], 18, Dice(game.rng), damage_type="lightning", source=hero)
    puddings_after = [u for u in game.units.values() if u.stat_block == "black_pudding"]
    assert len(puddings_after) == 3
    small_puddings = [u for u in puddings_after if u.size == "small"]
    assert len(small_puddings) == 2
    assert all(u.hp == 7 for u in small_puddings)
    # Small pudding (< 10 HP & size Small) cannot split again.
    small_puddings[0].reaction_available = True
    game._hurt(small_puddings[0], 12, Dice(game.rng), damage_type="slashing", source=hero)
    assert len([u for u in game.units.values() if u.stat_block == "black_pudding"]) == 3


def test_black_pudding_corrosive_form_dissolving_pseudopod_and_mending_repair() -> None:
    """SRD 5.2 Black Pudding Corrosive Form, Dissolving Pseudopod & Mending repair (pp. 262, 148)."""
    game = _make_session(seed=404)
    fighter = _hero("f1", "Toren", 4, 5, kind="fighter", armor_category="heavy", ac=16)
    fighter.attack_name = "Warhammer"
    fighter.attack_kind = "melee"
    fighter.damage_type = "bludgeoning"
    fighter.attack_bonus = 7
    fighter.hp = fighter.hp_max = 120
    pudding = _border_monster("pudding1", "Black Pudding", BLACK_PUDDING, 5, 5, kind="troll")
    game.units = {fighter.id: fighter, pudding.id: pudding}
    game.active_side = "player"

    base_preview = attack_roll_preview(fighter, pudding, game.units.values())
    assert effective_ac(fighter) == 16

    # Nonmagical melee hit on Black Pudding -> 1d8 Acid recoil + cumulative -1 weapon penalty.
    hp_before = fighter.hp
    game._borders_corrosive_on_hit(fighter, pudding, Dice(game.rng), taken=10)
    assert fighter.hp < hp_before, "Corrosive Form must deal 1d8 Acid recoil to melee attacker"
    assert unit_weapon_corrosion_penalty(fighter) == -1
    corroded_preview = attack_roll_preview(fighter, pudding, game.units.values())
    assert corroded_preview.effective_attack_bonus == base_preview.effective_attack_bonus - 1

    # Black Pudding Dissolving Pseudopod hit on armored fighter -> -1 AC penalty.
    game._borders_corrosive_on_hit(pudding, fighter, Dice(game.rng), taken=14)
    assert unit_armor_corrosion_penalty(fighter) == -1
    assert effective_ac(fighter) == 15

    # Mending repairs both non-destroyed weapon and armor penalties cleanly!
    repaired, unrepairable = mend_unit_corroded_gear(fighter)
    assert "Warhammer" in repaired
    assert "heavy_armor" in repaired
    assert unrepairable == []
    assert unit_weapon_corrosion_penalty(fighter) == 0
    assert unit_armor_corrosion_penalty(fighter) == 0
    assert effective_ac(fighter) == 16

    # 5 nonmagical hits destroy weapon (-5); Mending CANNOT repair destroyed weapon!
    for _ in range(5):
        game._borders_corrosive_on_hit(fighter, pudding, Dice(game.rng), taken=8)
    w_state = get_corroded_weapon(fighter)
    assert w_state is not None and w_state.destroyed is True and w_state.attack_penalty == -5
    assert fighter.attack_name == "Unarmed Strike"
    rep_after, dest_after = mend_unit_corroded_gear(fighter)
    assert rep_after == []
    assert "Warhammer" in dest_after

    # Magical weapon does NOT corrode on Corrosive Form hit (still takes Acid recoil).
    paladin = _hero("p1", "Sera", 4, 6, kind="fighter", armor_category="heavy", ac=18)
    paladin.attack_name = "Longsword"
    paladin.conditions.append("magic_weapon")
    paladin.hp = paladin.hp_max = 80
    game.units[paladin.id] = paladin
    game._borders_corrosive_on_hit(paladin, pudding, Dice(game.rng), taken=9)
    assert paladin.hp < 80
    assert get_corroded_weapon(paladin) is None

    # Armor reduced to AC 10 is destroyed and cannot be mended.
    scout = _hero("s1", "Kael", 3, 5, kind="ranger", armor_category="light", ac=11)
    game.units[scout.id] = scout
    game._borders_corrosive_on_hit(pudding, scout, Dice(game.rng), taken=10)
    a_state = get_corroded_armor(scout)
    assert a_state is not None and a_state.destroyed is True
    assert effective_ac(scout) == 10
    rep_s, dest_s = mend_unit_corroded_gear(scout)
    assert rep_s == [] and "light_armor" in dest_s


def test_borders_gladiator_parry_and_tough_boss_pack_tactics() -> None:
    """SRD 5.2 Gladiator Parry (+3 AC, p. 286) and Tough Boss Pack Tactics (p. 329)."""
    game = _make_session(seed=505)
    hero = _hero("h1", "Alden", 4, 5)
    glad = _border_monster("g1", "Sigrun", GLADIATOR, 5, 5, kind="human_male_fighter_two_handed_sword")
    boss = _border_monster("b1", "Boss", TOUGH_BOSS, 4, 6, kind="barbarian")
    ally = _border_monster("b2", "Enforcer", TOUGH_BOSS, 5, 6, kind="barbarian")
    game.units = {hero.id: hero, glad.id: glad, boss.id: boss, ally.id: ally}

    # Pack Tactics grants Advantage to Tough Boss when an active ally is adjacent to the target.
    preview = attack_roll_preview(boss, hero, game.units.values())
    assert preview.advantage is True

    # Gladiator Parry (+3 AC) turns an attack roll of 17 (against AC 16 -> boosted 19) into a miss.
    from srd.attack import AttackResult
    marginal_hit = AttackResult(
        d20=10,
        d20_other=None,
        d20_total=17,
        target_ac=16,
        outcome="hit",
        critical=False,
        damage=11,
        damage_faces=(5, 6),
        advantage=False,
        disadvantage=False,
    )
    after = game._block_parry_reaction(hero, glad, marginal_hit)
    assert after.outcome == "miss"
    assert after.target_ac == 19
    assert glad.reaction_available is False


def test_live_game_session_action_loop_corrosive_form_and_troll_regeneration() -> None:
    """Exercise full GameSession.apply_action loop: melee hit -> Corrosive Form + Split, and Troll regen/end_turn."""
    # 1. Live melee attack action against Black Pudding triggers Corrosive Form + Split via _finish_held_weapon.
    game = _make_session(seed=777)
    fighter = _hero("f1", "Toren", 4, 5, kind="fighter", armor_category="heavy", ac=16)
    fighter.attack_name = "Warhammer"
    fighter.attack_kind = "melee"
    fighter.damage_type = "bludgeoning"
    fighter.attack_bonus = 18  # Guarantee hit against AC 7 Black Pudding
    fighter.damage_dice = 2
    fighter.damage_die = 8
    fighter.damage_modifier = 35  # 2d8+35 (37-51) guaranteed Bloodied (<=34) and >=10 HP on 68 HP pudding
    fighter.hp = fighter.hp_max = 100
    pudding = _border_monster("pudding1", "Black Pudding", BLACK_PUDDING, 5, 5, kind="troll")
    game.units = {fighter.id: fighter, pudding.id: pudding}
    game.initiative_order = [fighter.id, pudding.id]
    game.initiative_counts = {fighter.id: 20, pudding.id: 5}
    game.initiative_rolls = {fighter.id: [20], pudding.id: [5]}
    game.initiative_index = 0
    game.round_number = 1
    game.active_unit_id = fighter.id
    game.selected_unit_id = fighter.id
    game.active_side = "player"

    state = game.apply(AttackAction(unit_id=fighter.id, target_id=pudding.id))
    assert state is not None
    # Settle pending playback if queued.
    if game._pending is not None:
        game.apply(SettleCombatAction())
    assert fighter.hp < 100, "Live melee attack action must trigger Black Pudding Corrosive Form recoil"
    assert unit_weapon_corrosion_penalty(fighter) == -1
    puddings = [u for u in game.units.values() if u.stat_block == "black_pudding"]
    assert len(puddings) == 2, "Live Bloodied damage must trigger Black Pudding Split"

    # 2. Live Troll end_turn -> Troll acts & regenerates via real initiative wrap.
    tgame = _make_session(seed=888)
    hero = _hero("h1", "Alden", 1, 1)
    troll = _border_monster("troll1", "Caravan Troll", TROLL, 8, 8, kind="troll")
    troll.hp = 50
    tgame.units = {hero.id: hero, troll.id: troll}
    tgame.initiative_order = [hero.id, troll.id]
    tgame.initiative_counts = {hero.id: 20, troll.id: 5}
    tgame.initiative_rolls = {hero.id: [20], troll.id: [5]}
    tgame.initiative_index = 0
    tgame.round_number = 1
    tgame.active_unit_id = hero.id
    tgame.selected_unit_id = hero.id
    tgame.active_side = "player"

    tgame.apply(EndTurnAction())
    while tgame._pending is not None:
        act = SettleMoveAction() if getattr(tgame._pending, "kind", "") == "move" or hasattr(tgame._pending, "path") else SettleCombatAction()
        tgame.apply(act)
    assert troll.hp == 65, "Troll must regenerate +15 HP when its initiative turn runs via end_turn"

