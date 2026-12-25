"""C1 Sorcerer Subtle Spell (V/S/M components) and C2 Spider Climb tests.

Canonical rules: Sorcerer → Subtle Spell p67, Spellcasting → Components pp105–106,
Spider Climb p164, Climbing p178, Climb Speed p179, Hide p183, Two-Handed p214,
rules/SRD_CC_v5.2.pdf; attribution in NOTICE.
"""

from __future__ import annotations

from dataclasses import replace

import pytest

from adventure.progression import apply_class_level
from game import GameSession, _hero
from grid import Grid
from models import (
    AttackAction,
    CastAction,
    DecideAction,
    MoveAction,
    SelectAction,
    SettleCombatAction,
    SettleMoveAction,
    Unit,
    Vec2,
    Vec3,
)
from srd.abilities import enablement, get_ability, legal_targets
from srd.components import (
    COSTLY_MATERIAL_HAND_REASON,
    FREE_HAND_CAST_REASON,
    casting_free_hands,
    component_block_reason,
)
from srd.dice import ScriptedRng
from srd.effects import collect_unit_effects
from srd.grapple import apply_grapple
from srd.hide import apply_hide_success, has_hide_condition
from srd.wave_d import has_climb_speed


def _unit(
    uid: str,
    name: str,
    kind: str,
    pos: tuple[int, int],
    *,
    controller: str = "player",
    class_kit: str = "sorcerer",
    level: int = 3,
    hp: int = 40,
    ac: int = 12,
    granted: list[str] | None = None,
    free_hands: int = 1,
) -> Unit:
    if controller == "player":
        u = apply_class_level(_hero(uid, name, kind, pos, "N"), 1)
        u.class_kit = class_kit
        u.class_level = 1
        u.spellcasting_ability = "charisma" if class_kit in {"sorcerer", "bard", "paladin"} else (
            "wisdom" if class_kit in {"cleric", "druid", "ranger"} else "intelligence"
        )
        u.charisma = 16
        u.wisdom = 16
        u.intelligence = 16
        u.hp = hp
        u.hp_max = hp
        u.armor_class = ac
        u.melee_defense = ac
        u.free_hands = free_hands
        if granted is not None:
            u.granted_abilities = list(granted)
        if level >= 3 and class_kit == "sorcerer":
            u.subclass = "draconic_sorcery"
        apply_class_level(u, level)
        u.hp = hp
        u.hp_max = hp
        u.free_hands = free_hands
        return u
    return Unit(
        id=uid,
        name=name,
        kind=kind,
        controller="ai",
        position=Vec3(x=pos[0], y=pos[1], z=0),
        hp=hp,
        hp_max=hp,
        armor_class=ac,
        melee_defense=ac,
        creature_type="humanoid",
        attack_name="Spear",
        attack_kind="melee",
        attack_bonus=6,
        damage_dice=1,
        damage_die=6,
        damage_modifier=2,
        damage_type="piercing",
    )


def _session(units: list[Unit], *, rolls: list[int] | None = None, grid: Grid | None = None) -> GameSession:
    game = GameSession(rng=ScriptedRng(rolls or [10] * 100))
    if grid is not None:
        game.grid = grid
    game.units = {u.id: u for u in units}
    game.deployment_pending = False
    game.show_deployment_zone = False
    game.deployment_zone = frozenset()
    game.selected_unit_id = units[0].id
    game._pending = None
    game._playback_queue = []
    game._recompute_reachable(units[0])
    return game


# ---------------------------------------------------------------------------
# 1. Spider Climb (SRD 5.2 p. 164)
# ---------------------------------------------------------------------------

def test_spider_climb_touch_climb_speed_heights_and_concentration_cleanup() -> None:
    # Elevated 10-ft platform at (5, 4): normally costs 1 (horiz) + 2*2 (climb) = 5 squares.
    # With Spider Climb (Climb Speed = Speed), costs 1 (horiz) + 1*2 (climb) = 3 squares.
    grid = Grid(10, 10, heights=((5, 4, 10),))
    wiz = _unit(
        "wiz", "Wizard", "mage", (5, 5),
        class_kit="wizard", level=3, granted=["spider_climb"],
    )
    gob = _unit("gob", "Goblin", "goblin_spear", (8, 8), controller="ai")
    game = _session([wiz, gob], grid=grid)

    assert not has_climb_speed(wiz)
    assert game._reachable[(5, 4)].cost == 5

    # Cast Spider Climb on self (Touch, Action, Level 2 slot, Concentration 600 rounds).
    slots_before = wiz.spell_slots_2
    game.apply(CastAction(unit_id="wiz", ability_id="spider_climb", target_id="wiz"))
    game.apply(SettleCombatAction())

    assert wiz.spell_slots_2 == slots_before - 1
    assert wiz.concentrating_ability == "spider_climb"
    assert wiz.concentration_rounds_left == 600
    assert "spider_climb" in wiz.conditions
    assert has_climb_speed(wiz) is True
    assert game._reachable[(5, 4)].cost == 3

    # HUD effect badge uses spider_climb icon and accurate text.
    effects = {e.id: e for e in collect_unit_effects(wiz, game.units.values())}
    assert "spider_climb" in effects
    assert effects["spider_climb"].icon == "spider_climb"
    assert "Climb Speed" in effects["spider_climb"].detail

    # Actually move onto the elevated platform and verify 3 squares spent (not 5).
    game.apply(MoveAction(unit_id="wiz", target=Vec2(x=5, y=4)))
    game.apply(SettleMoveAction())
    assert (wiz.position.x, wiz.position.y) == (5, 4)
    assert wiz.movement_remaining == pytest.approx(wiz.movement_max - 3)

    # Ending Concentration immediately removes Spider Climb and reverts climb cost.
    wiz.movement_remaining = wiz.movement_max
    game._end_concentration("wiz")
    assert "spider_climb" not in wiz.conditions
    assert has_climb_speed(wiz) is False
    assert game._reachable[(5, 5)].cost == 5


def test_spider_climb_distant_twinned_and_level3_upcast() -> None:
    sorc = _unit(
        "src", "Sorcerer", "mage", (2, 5),
        class_kit="sorcerer", level=5,
        granted=["spider_climb", "metamagic_distant", "metamagic_twinned"],
    )
    sorc.metamagic_choices = ["distant", "twinned"]
    sorc.feature_uses["sorcery_points"] = 5
    ally1 = _unit("ally1", "Ally 1", "fighter", (2, 4), class_kit="fighter", level=3)
    ally2 = _unit("ally2", "Ally 2", "elf_rogue", (3, 5), class_kit="rogue", level=3)
    far_ally = _unit("far", "Far Ally", "cleric", (8, 5), class_kit="cleric", level=3)  # 30 ft away
    game = _session([sorc, ally1, ally2, far_ally])

    # Distant Spell turns Touch into 30 ft so far_ally becomes legal.
    assert far_ally not in legal_targets(sorc, get_ability("spider_climb"), game.units.values())
    game.apply(CastAction(unit_id="src", ability_id="metamagic_distant"))
    eff_distant = game._effective_ability(sorc, get_ability("spider_climb"))
    assert eff_distant.range_feet == 30 and eff_distant.touch is False
    assert far_ally in legal_targets(sorc, eff_distant, game.units.values())
    # Clear Distant readiness (no spend).
    game.apply(CastAction(unit_id="src", ability_id="metamagic_distant"))
    assert sorc.feature_uses["sorcery_points"] == 5

    # Twinned Spell targets 2 adjacent willing allies using a Level 2 slot + 1 Sorcery Point!
    l2_before = sorc.spell_slots_2
    l3_before = sorc.spell_slots_3
    game.apply(CastAction(unit_id="src", ability_id="metamagic_twinned"))
    preview = game.apply(CastAction(unit_id="src", ability_id="spider_climb"))
    assert preview.cast_target_limit == 2
    game.apply(
        CastAction(
            unit_id="src",
            ability_id="spider_climb",
            target_ids=["ally1", "ally2"],
            confirm=True,
        )
    )
    game.apply(SettleCombatAction())
    assert sorc.spell_slots_2 == l2_before - 1
    assert sorc.spell_slots_3 == l3_before
    assert sorc.feature_uses["sorcery_points"] == 4
    assert "spider_climb" in ally1.conditions and "spider_climb" in ally2.conditions
    assert set(sorc.concentration_target_ids) == {"ally1", "ally2"}

    # Level 3 upcast (without Twinned) also targets 2 creatures and spends a Level 3 slot.
    sorc.action_available = True
    game._spell_slot_turn.reset()
    game.apply(
        CastAction(
            unit_id="src",
            ability_id="spider_climb",
            slot_level=3,
            target_ids=["src", "ally1"],
            confirm=True,
        )
    )
    game.apply(SettleCombatAction())
    assert sorc.spell_slots_3 == l3_before - 1
    assert "spider_climb" in sorc.conditions and "spider_climb" in ally1.conditions
    assert "spider_climb" not in ally2.conditions


def test_spider_climb_botanical_navigation_and_volume_climb_speed() -> None:
    from adventure.botanical_navigation import navigation_frame
    from adventure.botanical_volume_navigation import volume_ground_frame
    from tests.test_bm29a_navigation import arena

    game, actor = arena(actor="fighter", gallery=True)
    assert navigation_frame(game, actor).climb_speed_feet == 0.0
    assert volume_ground_frame(game, actor).climb_speed is False

    actor.conditions.append("spider_climb")
    assert navigation_frame(game, actor).climb_speed_feet == actor.speed_feet
    assert volume_ground_frame(game, actor).climb_speed is True


# ---------------------------------------------------------------------------
# 2. C1 Sorcerer Subtle Spell — Somatic/Material Free-Hand Enforcement
# ---------------------------------------------------------------------------

def test_occupied_hands_blocks_somatic_allows_verbal_only_and_subtle_bypasses() -> None:
    sorc = _unit(
        "src", "Sorcerer", "mage", (5, 5),
        class_kit="sorcerer", level=3, free_hands=0,
        granted=[
            "fire_bolt",
            "spider_climb",
            "misty_step",
            "chromatic_orb",
            "metamagic_subtle",
        ],
    )
    sorc.metamagic_choices = ["subtle"]
    sorc.feature_uses["sorcery_points"] = 3
    gob = _unit("gob", "Goblin", "goblin_spear", (5, 2), controller="ai", ac=10)
    game = _session([sorc, gob], rolls=[18, 6, 18, 6])

    # Both hands occupied (e.g. dual weapons / weapon+shield on Sorcerer):
    # - Fire Bolt (V, S) & Spider Climb (V, S, M) are blocked.
    ok_fb, reason_fb, _ = enablement(sorc, get_ability("fire_bolt"), game.units.values())
    assert ok_fb is False and reason_fb == FREE_HAND_CAST_REASON
    ok_sc, reason_sc, _ = enablement(sorc, get_ability("spider_climb"), game.units.values())
    assert ok_sc is False and reason_sc == FREE_HAND_CAST_REASON

    # - Verbal-only spell (Misty Step, V) IS still allowed with both hands occupied!
    ok_ms, _, _ = enablement(sorc, get_ability("misty_step"), game.units.values())
    assert ok_ms is True

    # - Illegal Fire Bolt cast is rejected atomically (no action/SP spent, no damage).
    with pytest.raises(ValueError, match="free hand"):
        game.apply(CastAction(unit_id="src", ability_id="fire_bolt", target_id="gob"))
    sorc = game.units["src"]
    gob = game.units["gob"]
    assert sorc.action_available is True
    assert sorc.feature_uses["sorcery_points"] == 3
    assert gob.hp == 40

    # Ready Subtle Spell -> badge icon uses valid icon key (no missing metamagic_subtle.png).
    game.apply(CastAction(unit_id="src", ability_id="metamagic_subtle"))
    sorc = game.units["src"]
    assert sorc.metamagic_readied == "subtle"
    effects = {e.id: e for e in collect_unit_effects(sorc, game.units.values())}
    assert effects["metamagic_readied"].icon == "metamagic_empowered"

    # With Subtle Spell readied:
    # - Fire Bolt (V, S) and Spider Climb (V, S, non-costly M) are NOW enabled!
    assert enablement(sorc, get_ability("fire_bolt"), game.units.values())[0] is True
    assert enablement(sorc, get_ability("spider_climb"), game.units.values())[0] is True
    # - Chromatic Orb (V, S, M: 50 gp diamond) is STILL blocked without a free hand (SRD p67)!
    ok_co, reason_co, _ = enablement(sorc, get_ability("chromatic_orb"), game.units.values())
    assert ok_co is False and reason_co == COSTLY_MATERIAL_HAND_REASON

    # Cast Subtle Spider Climb with both hands full -> succeeds and spends 1 Sorcery Point!
    game.apply(CastAction(unit_id="src", ability_id="spider_climb", target_id="src"))
    game.apply(SettleCombatAction())
    assert "spider_climb" in sorc.conditions
    assert sorc.feature_uses["sorcery_points"] == 2
    assert sorc.metamagic_readied == ""


def test_grapple_two_handed_and_holy_symbol_shield_hand_rules() -> None:
    # 1) Grappling occupies a free hand; Sorcerer with 1 free hand grappling a goblin has 0 casting hands.
    sorc = _unit("src", "Sorcerer", "mage", (5, 5), class_kit="sorcerer", level=3, free_hands=1,
                 granted=["fire_bolt", "metamagic_subtle"])
    sorc.metamagic_choices = ["subtle"]
    sorc.feature_uses["sorcery_points"] = 2
    gob = _unit("gob", "Goblin", "goblin_spear", (5, 4), controller="ai")
    game = _session([sorc, gob])

    assert casting_free_hands(sorc, game.units.values()) == 1
    assert component_block_reason(sorc, get_ability("fire_bolt"), game.units.values()) is None
    apply_grapple(sorc, gob, game.units.values(), dc=12, free_hands=sorc.free_hands)
    assert casting_free_hands(sorc, game.units.values()) == 0
    assert component_block_reason(sorc, get_ability("fire_bolt"), game.units.values()) == FREE_HAND_CAST_REASON
    assert component_block_reason(sorc, get_ability("fire_bolt"), game.units.values(), subtle=True) is None

    # 2) Two-Handed weapon (SRD p214): Ranger holding a Longbow has 1 hand free between attacks.
    ranger = _unit("rng", "Ranger", "elf_rogue", (3, 5), class_kit="ranger", level=3, free_hands=0,
                   granted=["cure_wounds"])
    ranger.weapon_properties = ["two_handed"]
    assert casting_free_hands(ranger, [ranger, gob]) == 1
    assert component_block_reason(ranger, get_ability("cure_wounds"), [ranger, gob]) is None

    # 3) Cleric/Paladin Holy Symbol shield exemption (bounded until W7 draw/stow):
    cleric = _unit("clr", "Cleric", "cleric", (4, 5), class_kit="cleric", level=3, free_hands=0,
                   granted=["cure_wounds", "sacred_flame"])
    assert component_block_reason(cleric, get_ability("cure_wounds"), [cleric, gob]) is None
    # Carrying a lit torch in off-hand (or dual wielding) disables the Holy Symbol shield exemption.
    cleric.carried_light = {"item": "torch", "bright_feet": 20, "dim_feet": 40}
    assert component_block_reason(cleric, get_ability("cure_wounds"), [cleric, gob]) == FREE_HAND_CAST_REASON


def test_subtle_spell_bypasses_silence_for_costly_material_when_hand_is_free() -> None:
    # Chromatic Orb (V, S, M: 50 gp diamond): inside Silence with a FREE hand,
    # Subtle Spell removes V (and S) while the free hand accesses the diamond!
    sorc = _unit("src", "Sorcerer", "mage", (5, 5), class_kit="sorcerer", level=3, free_hands=1,
                 granted=["chromatic_orb", "metamagic_subtle"])
    sorc.metamagic_choices = ["subtle"]
    sorc.feature_uses["sorcery_points"] = 2
    sorc.conditions.append("silenced")
    gob = _unit("gob", "Goblin", "goblin_spear", (5, 2), controller="ai")
    game = _session([sorc, gob])

    assert component_block_reason(sorc, get_ability("chromatic_orb"), game.units.values()) is not None
    sorc.metamagic_readied = "subtle"
    assert component_block_reason(sorc, get_ability("chromatic_orb"), game.units.values()) is None


# ---------------------------------------------------------------------------
# 3. SRD 5.2 Hide Verbal-only break + Subtle Spell + Invisibility spell
# ---------------------------------------------------------------------------

def test_hide_kept_on_non_verbal_or_subtle_non_attack_broken_on_verbal_or_attack() -> None:
    sorc = _unit(
        "src", "Sorcerer", "mage", (5, 5),
        class_kit="sorcerer", level=3,
        granted=["magic_missile", "mind_spike", "fire_bolt", "invisibility", "metamagic_subtle"],
    )
    sorc.metamagic_choices = ["subtle"]
    sorc.feature_uses["sorcery_points"] = 5
    gob = _unit("gob", "Goblin", "goblin_spear", (5, 2), controller="ai", hp=60, ac=10)
    game = _session([sorc, gob], rolls=[4] * 60)

    # 1) Non-Verbal save spell (Mind Spike, S only) keeps Hide!
    apply_hide_success(sorc, 20)
    assert has_hide_condition(sorc) is True
    game.apply(CastAction(unit_id="src", ability_id="mind_spike", target_id="gob"))
    game.apply(SettleCombatAction())
    assert has_hide_condition(sorc) is True

    # 2) Subtle non-attack spell (Subtle Magic Missile) keeps Hide and spends 1 SP!
    sorc.action_available = True
    game._spell_slot_turn.reset()
    game.apply(CastAction(unit_id="src", ability_id="metamagic_subtle"))
    game.apply(CastAction(unit_id="src", ability_id="magic_missile", target_ids=["gob", "gob", "gob"], confirm=True))
    game.apply(SettleCombatAction())
    assert has_hide_condition(sorc) is True
    assert sorc.feature_uses["sorcery_points"] == 4

    # 3) Subtle attack-roll spell (Subtle Fire Bolt) STILL breaks Hide on the attack roll!
    sorc.action_available = True
    game._spell_slot_turn.reset()
    game.apply(CastAction(unit_id="src", ability_id="metamagic_subtle"))
    game.apply(CastAction(unit_id="src", ability_id="fire_bolt", target_id="gob"))
    game.apply(SettleCombatAction())
    assert has_hide_condition(sorc) is False
    assert sorc.feature_uses["sorcery_points"] == 3

    # 4) Ordinary Verbal non-attack spell (Magic Missile without Subtle) breaks Hide!
    apply_hide_success(sorc, 20)
    sorc.action_available = True
    game._spell_slot_turn.reset()
    game.apply(CastAction(unit_id="src", ability_id="magic_missile", target_ids=["gob", "gob", "gob"], confirm=True))
    game.apply(SettleCombatAction())
    assert has_hide_condition(sorc) is False

    # 5) Invisibility spell ALWAYS breaks on ANY spell cast, even Subtle Magic Missile (SRD p142)!
    sorc.action_available = True
    game._spell_slot_turn.reset()
    game.apply(CastAction(unit_id="src", ability_id="invisibility", target_id="src"))
    game.apply(SettleCombatAction())
    assert "invisible" in sorc.conditions
    sorc.action_available = True
    game._spell_slot_turn.reset()
    game.apply(CastAction(unit_id="src", ability_id="metamagic_subtle"))
    game.apply(CastAction(unit_id="src", ability_id="magic_missile", target_ids=["gob", "gob", "gob"], confirm=True))
    game.apply(SettleCombatAction())
    assert "invisible" not in sorc.conditions


# ---------------------------------------------------------------------------
# 4. Subtle Spell on Shield Reaction (inside Silence or with occupied hands)
# ---------------------------------------------------------------------------

def test_subtle_shield_reaction_in_silence_and_occupied_hands() -> None:
    # Goblin rolls 8 + 6 = 14 vs AC 12 (hit!), Shield raises AC to 17 (miss!).
    sorc = _unit(
        "src", "Sorcerer", "mage", (5, 5),
        class_kit="sorcerer", level=3, ac=12, free_hands=0,
        granted=["shield", "metamagic_subtle"],
    )
    sorc.metamagic_choices = ["subtle"]
    sorc.feature_uses["sorcery_points"] = 2
    sorc.conditions.append("silenced")
    gob = _unit("gob", "Goblin", "goblin_spear", (5, 4), controller="ai")
    game = _session([sorc, gob], rolls=[8, 5, 8, 5])

    # Trigger enemy melee attack against silenced, hands-full Sorcerer.
    game.active_side = "enemy"
    game._queue_combat_intent(gob.id, sorc.id)

    assert game.pending_decision is not None
    assert game.pending_decision.label == "Shield"
    assert any("Subtle Spell, 1 SP" in opt.label for opt in game.pending_decision.options)
    assert "Subtle Spell" in game.pending_decision.detail

    # Accept Subtle Shield with level-1 slot -> spends 1 L1 slot + 1 SP and turns hit into miss!
    l1_before = sorc.spell_slots_1
    game.apply(DecideAction(decision_id=game.pending_decision.id, option_id="use_1"))
    sorc = game.units["src"]
    assert "shield" in sorc.conditions
    assert sorc.hp == 40
    assert sorc.spell_slots_1 == l1_before - 1
    assert sorc.feature_uses["sorcery_points"] == 1
    assert sorc.reaction_available is False
    game.apply(SettleCombatAction())
    assert game.units["src"].hp == 40


def test_subtle_shield_skip_spends_nothing_and_non_subtle_caster_gets_no_offer() -> None:
    wiz = _unit(
        "wiz", "Wizard", "mage", (5, 5),
        class_kit="wizard", level=3, ac=12, free_hands=0,
        granted=["shield"],
    )
    gob = _unit("gob", "Goblin", "goblin_spear", (5, 4), controller="ai")
    game = _session([wiz, gob], rolls=[10, 4])

    # Wizard with both hands occupied cannot cast Shield (V, S) -> no Shield prompt, takes damage.
    assert game._shield_slots(wiz) == []
    game.active_side = "enemy"
    game._queue_combat_intent(gob.id, wiz.id)
    assert game.pending_decision is None
    game.apply(SettleCombatAction())
    assert wiz.hp < 40

    # Sorcerer who Skips Subtle Shield spends 0 SP, 0 slots, and keeps Reaction.
    sorc = _unit(
        "src", "Sorcerer", "mage", (5, 5),
        class_kit="sorcerer", level=3, ac=12, free_hands=0,
        granted=["shield", "metamagic_subtle"],
    )
    sorc.metamagic_choices = ["subtle"]
    sorc.feature_uses["sorcery_points"] = 2
    gob2 = _unit("gob2", "Goblin", "goblin_spear", (5, 4), controller="ai")
    game2 = _session([sorc, gob2], rolls=[8, 5])
    l1_before = sorc.spell_slots_1
    game2.active_side = "enemy"
    game2._queue_combat_intent(gob2.id, sorc.id)
    assert game2.pending_decision is not None and game2.pending_decision.label == "Shield"
    game2.apply(DecideAction(decision_id=game2.pending_decision.id, option_id="skip"))
    game2.apply(SettleCombatAction())
    sorc2 = game2.units["src"]
    assert sorc2.hp < 40
    assert sorc2.spell_slots_1 == l1_before
    assert sorc2.feature_uses["sorcery_points"] == 2
    assert sorc2.reaction_available is True
