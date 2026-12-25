"""Comprehensive tests for C1 Druid (non-form traits, Land's Aid, Wild Companion)
and C2 Wave D2 (Find Familiar, Goodberry, Feather Fall, Unseen Servant).

Canonical rules: rules/SRD_CC_v5.2.pdf (Druid pp. 41–46, Feather Fall p. 130,
Find Familiar p. 130, Goodberry p. 137, Unseen Servant p. 171, Falling p. 182,
Help pp. 182–183, Owl pp. 354–355). Attribution: root NOTICE.
"""

from __future__ import annotations

import random

import pytest

from adventure.ir import TrapIR
from adventure.progression import apply_class_level
from adventure.resources import advance_level, recover, recover_short_rest
from adventure.catalog import load_adventure
from adventure.world import PartySlot, WorldSession
from game import GameSession
from models import (
    AttackAction,
    CastAction,
    CharacterDraft,
    DecideAction,
    MoveAction,
    SelectAction,
    Vec2,
    Vec3,
    WorldDoAction,
)
from srd.abilities import enablement, get_ability, granted_ability_ids_for, legal_targets
from srd.character import character_options, finalize_character, unit_from_character
from srd.checks import check_bonus
from srd.dice import Dice
from srd.opportunity import opportunity_observers
from srd.wave_d2 import (
    GOODBERRY_DURATION_ROUNDS,
    active_familiar_of,
    active_unseen_servant_of,
    make_familiar_owl_unit,
    make_unseen_servant_unit,
)


def _make_druid(primal_order: str = "magician", *, level: int = 1, name: str = "Rowan"):
    record = finalize_character(
        CharacterDraft(
            name=name,
            species_id="human",
            background_id="acolyte",
            class_id="druid",
            primal_order=primal_order,
        )
    )
    unit = unit_from_character(record, (6, 12), "N", unit_id="druid-1")
    if level > 1:
        advance_level(unit, level)
    return record, unit


def _make_wizard(*, level: int = 1, name: str = "Elara", prepared=None, spellbook=None):
    record = finalize_character(
        CharacterDraft(
            name=name,
            species_id="human",
            background_id="sage",
            class_id="wizard",
            cantrips=["fire_bolt", "shocking_grasp", "mage_hand"],
            prepared=prepared or ["feather_fall", "find_familiar", "unseen_servant", "shield"],
            spellbook=spellbook or [
                "feather_fall",
                "find_familiar",
                "unseen_servant",
                "shield",
                "detect_magic",
                "magic_missile",
            ],
        )
    )
    unit = unit_from_character(record, (7, 12), "N", unit_id="wiz-1")
    if level > 1:
        advance_level(unit, level)
    return record, unit


# ----------------------------------------------------------------------
# 1. Druid C1 non-form traits, Primal Order, L1->L4 progression
# ----------------------------------------------------------------------


def test_druid_l1_to_l4_traits_primal_order_and_recovery():
    opts = character_options()
    druid_cls = next(c for c in opts.classes if c.id == "druid")
    magician_opt = next(o for o in druid_cls.primal_orders if o.id == "magician")
    assert magician_opt.selectable is True
    assert magician_opt.reason is None  # Stale unwired reason cleared

    rec, unit = _make_druid("magician", level=1)
    assert "druidic" in rec.languages
    assert "druidic" in unit.languages
    assert "herbalism_kit" in rec.tools
    assert "herbalism_kit" in unit.tools
    # Magician adds max(1, WIS mod) to Arcana & Nature checks (SRD p. 42)
    wis_mod = (unit.wisdom - 10) // 2
    int_mod = (unit.intelligence - 10) // 2
    arcana_bonus = check_bonus(unit, "arcana")
    expected_arcana = int_mod + (2 if "arcana" in unit.skills else 0) + max(1, wis_mod)
    assert arcana_bonus == expected_arcana

    # L1 -> L2: Wild Shape (2 uses) + Wild Companion enabled
    advance_level(unit, 2)
    assert unit.feature_uses["wild_shape"] == 2
    assert "wild_companion" in granted_ability_ids_for(unit)
    assert get_ability("wild_companion").disabled_reason is None

    # Spend 1 Wild Shape and 1 L1 slot, then advance L2 -> L3 -> L4 (no refund!)
    unit.feature_uses["wild_shape"] -= 1
    unit.spell_slots_1 -= 1
    advance_level(unit, 3)
    assert unit.subclass == "circle_of_the_land"
    assert "lands_aid" in granted_ability_ids_for(unit)
    assert unit.feature_uses["wild_shape"] == 1
    assert unit.spell_slots_1 == 3  # 4 max - 1 spent
    assert unit.spell_slots_2 == 2

    advance_level(unit, 4)
    assert unit.feature_uses["wild_shape"] == 1
    assert unit.spell_slots_2 == 3

    # Short Rest restores +1 Wild Shape; Long Rest restores all
    recover_short_rest(unit)
    assert unit.feature_uses["wild_shape"] == 2
    unit.feature_uses["wild_shape"] = 0
    _, fresh = _make_druid("magician", level=4)
    recover(unit, fresh)
    assert unit.feature_uses["wild_shape"] == 2


# ----------------------------------------------------------------------
# 2. Land's Aid (Druid Circle of the Land L3, SRD p. 46)
# ----------------------------------------------------------------------


def test_lands_aid_damages_enemies_and_heals_chosen_ally():
    game = GameSession(rng=random.Random(11))
    game.place_wave_d2_demo()
    for uid in [k for k, u in game.units.items() if u.controller == "scenery"]:
        game.units.pop(uid, None)
    druid = next(u for u in game.units.values() if u.class_kit == "druid")
    fighter = game.units["fighter-1"]
    enemy = next(u for u in game.units.values() if u.controller == "ai")

    # Clear scenery around (7, 8) and place enemy + two injured allies inside 10-ft Sphere
    for uid in [k for k, u in game.units.items() if u.controller == "scenery"]:
        game.units.pop(uid, None)
    druid.position = Vec3(x=7, y=12, z=0)
    enemy.position = Vec3(x=7, y=8, z=0)
    enemy.hp = enemy.hp_max = 30
    fighter.position = Vec3(x=6, y=8, z=0)
    fighter.hp = 10
    fighter.hp_max = 28
    mage = game.units["mage-1"]
    mage.position = Vec3(x=8, y=8, z=0)
    mage.hp = 8
    mage.hp_max = 20

    ws_before = druid.feature_uses["wild_shape"]
    game.apply(SelectAction(unit_id=druid.id))
    # Arm and confirm Land's Aid centered on (7, 8) -> prompts heal choice because 2 injured allies
    state = game.apply(
        CastAction(unit_id=druid.id, ability_id="lands_aid", target=Vec2(x=7, y=8), confirm=True)
    )
    assert state.pending_decision is not None
    assert "Land's Aid" in state.pending_decision.label
    # Skip cancels cleanly with ZERO spend!
    game.apply(DecideAction(decision_id=state.pending_decision.id, option_id="skip"))
    assert druid.feature_uses["wild_shape"] == ws_before
    assert druid.action_available is True
    assert enemy.hp == 30

    # Cast again and choose Fighter to heal
    state = game.apply(
        CastAction(unit_id=druid.id, ability_id="lands_aid", target=Vec2(x=7, y=8), confirm=True)
    )
    assert state.pending_decision is not None
    game.apply(DecideAction(decision_id=state.pending_decision.id, option_id=fighter.id))
    druid = game.units[druid.id]
    fighter = game.units[fighter.id]
    enemy = game.units[enemy.id]
    mage = game.units[mage.id]
    assert druid.feature_uses["wild_shape"] == ws_before - 1
    assert druid.action_available is False
    assert enemy.hp < 30  # Took Necrotic damage
    assert fighter.hp > 10  # Healed 2d6
    assert mage.hp == 8  # Unharmed and not double-healed


# ----------------------------------------------------------------------
# 3. Wild Companion & Find Familiar (Owl, Flyby, Help, Touch, 0 HP, Long Rest)
# ----------------------------------------------------------------------


def test_wild_companion_and_familiar_combat_lifecycle():
    game = GameSession(rng=random.Random(7))
    game.place_wave_d2_demo()
    for uid in [k for k, u in game.units.items() if u.controller == "scenery"]:
        game.units.pop(uid, None)
    druid = next(u for u in game.units.values() if u.class_kit == "druid")
    enemy = next(u for u in game.units.values() if u.controller == "ai")
    druid.position = Vec3(x=7, y=12, z=0)
    spawn_tile = game._wave_d2_empty_tiles(druid, get_ability("wild_companion"))[0]

    game.apply(SelectAction(unit_id=druid.id))
    # Both Wild Shape and spell slots exist -> prompts payment choice
    state = game.apply(CastAction(unit_id=druid.id, ability_id="wild_companion", target=spawn_tile))
    assert state.pending_decision is not None
    assert any(o.id == "wild_shape" for o in state.pending_decision.options)
    ws_before = druid.feature_uses["wild_shape"]
    game.apply(DecideAction(decision_id=state.pending_decision.id, option_id="wild_shape"))
    game._pending = None
    game._playback_queue = []
    druid = game.units[druid.id]
    enemy = game.units[enemy.id]
    assert druid.feature_uses["wild_shape"] == ws_before - 1
    owl = active_familiar_of(druid, game.units.values())
    assert owl is not None
    assert owl.kind == "familiar_owl"
    assert owl.creature_type == "fey"
    assert owl.hp == 1 and owl.armor_class == 11 and owl.speed_feet == 60
    assert druid.familiar_state["expires_on_long_rest"] is True

    # Owl cannot make weapon attacks (SRD p. 130)
    game.apply(SelectAction(unit_id=owl.id))
    with pytest.raises(ValueError, match="cannot attack"):
        game.apply(AttackAction(unit_id=owl.id, target_id=enemy.id))

    # Owl Flyby: leaving enemy melee reach provokes ZERO Opportunity Attacks (SRD p. 355)
    enemy.position = Vec3(x=7, y=10, z=0)
    owl.position = Vec3(x=7, y=11, z=0)
    assert opportunity_observers(owl, (7, 11), (7, 12), game.units.values()) == []

    # Owl Help action grants Advantage on next ally attack and consumes it
    game.apply(CastAction(unit_id=owl.id, ability_id="familiar_help", target_id=enemy.id))
    game._pending = None
    game._playback_queue = []
    assert "familiar_help" in enemy.conditions
    from srd.wave_d2 import has_familiar_help_advantage
    fighter = game.units["fighter-1"]
    assert has_familiar_help_advantage(fighter, enemy) is True
    assert has_familiar_help_advantage(owl, enemy) is False

    # Touch spell delivery via Owl Reaction (> 5 ft from caster, within 5 ft of Owl, <= 100 ft)
    druid.action_available = True
    druid.position = Vec3(x=7, y=14, z=0)
    fighter.position = Vec3(x=8, y=11, z=0)
    fighter.hp = 10
    owl.position = Vec3(x=7, y=11, z=0)
    owl.reaction_available = True
    cw = get_ability("cure_wounds")
    assert fighter in legal_targets(druid, cw, game.units.values())
    game.apply(SelectAction(unit_id=druid.id))
    game.apply(CastAction(unit_id=druid.id, ability_id="cure_wounds", target_id=fighter.id))
    game._pending = None
    game._playback_queue = []
    assert fighter.hp > 10
    assert owl.reaction_available is False  # Owl spent its Reaction!

    # Dismiss & Reappear
    druid.action_available = True
    game.apply(CastAction(unit_id=druid.id, ability_id="familiar_dismiss"))
    assert active_familiar_of(druid, game.units.values()) is None
    assert druid.familiar_state["dismissed"] is True
    druid.action_available = True
    game.apply(CastAction(unit_id=druid.id, ability_id="familiar_reappear", target=Vec2(x=6, y=14)))
    owl2 = active_familiar_of(druid, game.units.values())
    assert owl2 is not None and druid.familiar_state["dismissed"] is False

    # 0 HP disappearance (no death saves!)
    game._hurt(owl2, 1, Dice(random.Random(1)), damage_type="slashing")
    assert owl2.id not in game.units
    assert druid.familiar_state["active"] is False

    # Long Rest clears Wild Companion familiar, preserves Wizard Find Familiar
    druid.familiar_state = {"active": True, "dismissed": False, "form": "owl", "creature_type": "fey", "expires_on_long_rest": True}
    mage = game.units["mage-1"]
    mage.familiar_state = {"active": True, "dismissed": False, "form": "owl", "creature_type": "celestial", "expires_on_long_rest": False}
    recover(druid, druid)
    recover(mage, mage)
    assert druid.familiar_state == {}
    assert mage.familiar_state["active"] is True


def test_find_familiar_disabled_in_combat_and_works_in_exploration_with_10gp():
    wiz_rec, wiz = _make_wizard(level=1)
    # Disabled in combat (1 hour / Ritual)
    enabled, reason, _ = enablement(wiz, get_ability("find_familiar"), [wiz])
    assert enabled is False
    assert "1 hour" in (reason or "")

    # Exploration Ritual: blocked when < 10 gp, succeeds with >= 10 gp and spawns in combat
    world = WorldSession(
        load_adventure("drowned_mill"),
        rng=random.Random(5),
        party=[wiz_rec],
    )
    world.currency = 5
    actions = {a.id: a for a in world.to_state().world.actions}
    ff_id = f"spell-find-familiar:ritual:celestial:{wiz_rec.id}"
    assert ff_id in actions
    assert actions[ff_id].enabled is False
    assert "10 gp" in (actions[ff_id].reason or "")

    world.currency = 15
    world.apply(WorldDoAction(action_id=ff_id))
    assert world.currency == 5  # 10 gp incense consumed
    assert world.elapsed_rounds == 700  # 1 hr + 10 min Ritual
    unit = world._resource_units()[wiz_rec.id]
    assert unit.familiar_state["active"] is True
    assert unit.familiar_state["creature_type"] == "celestial"
    assert unit.familiar_state["expires_on_long_rest"] is False

    # Familiar state survives save/reload via WorldSnapshot
    reloaded = WorldSession(
        load_adventure("drowned_mill"),
        rng=random.Random(18),
        party=[wiz_rec],
        snapshot=world.snapshot(),
    )
    assert reloaded._resource_units()[wiz_rec.id].familiar_state["active"] is True
    assert reloaded._resource_units()[wiz_rec.id].familiar_state["creature_type"] == "celestial"

    # Entering combat automatically spawns the Wizard's Celestial Owl familiar!
    enc = reloaded.ir.encounters[0]
    reloaded._start_combat(enc)
    fam = active_familiar_of(reloaded.game.units[wiz_rec.id], reloaded.game.units.values())
    assert fam is not None
    assert fam.creature_type == "celestial"


# ----------------------------------------------------------------------
# 4. Goodberry (Druid / Ranger L1, SRD p. 137)
# ----------------------------------------------------------------------


def test_goodberry_combat_and_exploration_strict_srd():
    game = GameSession(rng=random.Random(3))
    game.place_wave_d2_demo()
    for uid in [k for k, u in game.units.items() if u.controller == "scenery"]:
        game.units.pop(uid, None)
    druid = next(u for u in game.units.values() if u.class_kit == "druid")
    fighter = game.units["fighter-1"]
    druid.feature_uses.pop("goodberries", None)
    druid.position = Vec3(x=7, y=12, z=0)
    fighter.position = Vec3(x=6, y=12, z=0)
    fighter.hp = 12
    fighter.hp_max = 28

    slots_before = druid.spell_slots_1
    game.apply(SelectAction(unit_id=druid.id))
    game.apply(CastAction(unit_id=druid.id, ability_id="goodberry"))
    game._pending = None
    game._playback_queue = []
    assert druid.spell_slots_1 == slots_before - 1
    assert druid.feature_uses["goodberries"] == 10
    assert druid.timed_conditions["goodberry_stock"] == GOODBERRY_DURATION_ROUNDS

    # Adjacent conscious ally eats 1 berry as Bonus Action -> +1 HP
    game.apply(SelectAction(unit_id=fighter.id))
    game.apply(CastAction(unit_id=fighter.id, ability_id="eat_goodberry"))
    assert fighter.hp == 13
    assert fighter.bonus_available is False
    assert druid.feature_uses["goodberries"] == 9

    # Unconscious (0 HP) hero CANNOT eat Goodberry (strict SRD 5.2 user answer A3)
    fighter.hp = 0
    fighter.bonus_available = True
    enabled, _reason, _ = enablement(fighter, get_ability("eat_goodberry"), game.units.values())
    assert enabled is False

    # Exploration Goodberry cast, eat, and 24-hour expiration
    rec, _ = _make_druid("magician", level=1)
    rec.spell_selection.prepared = ["goodberry", "cure_wounds", "faerie_fire", "thunderwave"]
    world = WorldSession(
        load_adventure("drowned_mill"),
        rng=random.Random(4),
        party=[rec],
    )
    u = world._resource_units()[rec.id]
    u.hp = 4
    world.party_hp[rec.id] = (4, u.hp_max)
    world.apply(WorldDoAction(action_id=f"spell-goodberry:cast:{rec.id}"))
    assert u.feature_uses["goodberries"] == 10
    world.apply(WorldDoAction(action_id=f"spell-eat-goodberry:{rec.id}"))
    assert u.hp == 5 and u.feature_uses["goodberries"] == 9
    # Advance 24 hours -> uneaten berries disappear
    world._elapse(GOODBERRY_DURATION_ROUNDS)
    assert u.feature_uses.get("goodberries", 0) == 0


# ----------------------------------------------------------------------
# 5. Feather Fall (Reaction in combat falls & exploration pit traps)
# ----------------------------------------------------------------------


def test_feather_fall_combat_reaction_use_and_skip():
    game = GameSession(rng=random.Random(19))
    game.place_wave_d2_demo()
    mage = game.units["mage-1"]
    fighter = game.units["fighter-1"]
    mage.position = Vec3(x=7, y=12, z=0)
    fighter.position = Vec3(x=6, y=12, z=0)
    fighter.hp = 20
    fighter.hp_max = 28

    # Disabled as direct Action on bar
    enabled, reason, _ = enablement(mage, get_ability("feather_fall"), game.units.values())
    assert enabled is False
    assert "Reaction" in (reason or "")

    # Trigger 30-ft fall -> pauses for Wizard's Feather Fall Reaction!
    slots_before = mage.spell_slots_1
    out = game._trigger_fall([(fighter.id, 30)])
    assert out is None
    assert game.pending_decision is not None
    assert game.pending_decision.label == "Feather Fall"

    # Use level-1 slot -> 0 damage, no Prone, Reaction + slot spent
    game.apply(DecideAction(decision_id=game.pending_decision.id, option_id="use_1"))
    assert fighter.hp == 20
    assert "prone" not in fighter.conditions
    assert mage.reaction_available is False
    assert mage.spell_slots_1 == slots_before - 1

    # Next turn: reset Reaction + per-turn slot guard, trigger another 30-ft fall, and Skip -> takes fall damage + Prone
    mage.reaction_available = True
    game._spell_slot_turn.paid_casts.clear()
    out2 = game._trigger_fall([(fighter.id, 30)])
    assert out2 is None and game.pending_decision is not None
    game.apply(DecideAction(decision_id=game.pending_decision.id, option_id="skip"))
    assert fighter.hp < 20
    assert "prone" in fighter.conditions


def test_feather_fall_exploration_pit_trap_reaction():
    wiz_rec, _ = _make_wizard(level=1)
    world = WorldSession(
        load_adventure("drowned_mill"),
        rng=random.Random(2),
        party=[wiz_rec],
    )
    pit = TrapIR(
        id="trap.test_pit",
        kind="spiked_pit",
        location=world.location_id,
        tier="1-4",
        label="test spiked pit",
    )
    u = world._resource_units()[wiz_rec.id]
    hp_before = u.hp
    slots_before = u.spell_slots_1
    world._trigger_typed_trap(pit)
    assert u.hp == hp_before  # Saved by Feather Fall!
    assert u.spell_slots_1 == slots_before - 1
    assert any("Feather Fall" in line for line in world.log)

    # Toggle OFF -> next pit deals normal damage
    world.apply(WorldDoAction(action_id="spell-feather-fall-guard:toggle"))
    assert "flag.feather_fall_off" in world.flags
    pit2 = TrapIR(
        id="trap.test_pit_2",
        kind="hidden_pit",
        location=world.location_id,
        tier="1-4",
        label="second pit",
    )
    world._trigger_typed_trap(pit2)
    assert u.hp < hp_before


# ----------------------------------------------------------------------
# 6. Unseen Servant (Combat token, Bonus Action command, 60-ft limit, Ritual)
# ----------------------------------------------------------------------


def test_unseen_servant_combat_and_exploration_ritual():
    game = GameSession(rng=random.Random(9))
    game.place_wave_d2_demo()
    mage = game.units["mage-1"]
    fighter = game.units["fighter-1"]
    # Clear demo servant first to test casting from scratch
    existing = active_unseen_servant_of(mage, game.units.values())
    if existing:
        game._remove_summon_unit(existing)

    mage.position = Vec3(x=7, y=12, z=0)
    fighter.position = Vec3(x=6, y=10, z=0)
    fighter.dropped_weapon = True
    fighter.dropped_weapon_at = Vec2(x=6, y=10)

    game.apply(SelectAction(unit_id=mage.id))
    slots_before = mage.spell_slots_1
    game.apply(CastAction(unit_id=mage.id, ability_id="unseen_servant", target=Vec2(x=6, y=11)))
    game._pending = None
    game._playback_queue = []
    assert mage.spell_slots_1 == slots_before - 1
    srv = active_unseen_servant_of(mage, game.units.values())
    assert srv is not None
    assert srv.armor_class == 10 and srv.hp == 1 and srv.strength == 2
    assert "invisible" in srv.conditions
    # Not in party portrait bar
    assert all(m.id != srv.id for m in game.to_state().party)

    # Bonus Action command: moves servant <= 15 ft and retrieves Fighter's dropped weapon!
    game.apply(CastAction(unit_id=mage.id, ability_id="command_unseen_servant", target=Vec2(x=6, y=11)))
    assert mage.bonus_available is False
    assert fighter.dropped_weapon is False

    # Moving > 60 ft from caster dissipates servant
    mage.position = Vec3(x=0, y=0, z=0)
    srv.position = Vec3(x=14, y=14, z=0)
    game._enforce_unseen_servant_range()
    assert active_unseen_servant_of(mage, game.units.values()) is None

    # Exploration Ritual opens Hollowbeck's trapped unlocked lead box safely (0 damage!)
    wiz_rec, _ = _make_wizard(level=1)
    world = WorldSession(
        load_adventure("hollowbeck"),
        rng=random.Random(12),
        party=[wiz_rec],
    )
    world.location_id = "loc.crypt"
    u = world._resource_units()[wiz_rec.id]
    hp_before = u.hp
    slots_before = u.spell_slots_1
    world.apply(WorldDoAction(action_id=f"spell-unseen-servant:ritual:{wiz_rec.id}"))
    assert u.spell_slots_1 == slots_before  # Ritual spent no slot
    assert u.timed_conditions.get("unseen_servant_explore", 0) == 600
    world.apply(WorldDoAction(action_id=f"spell-unseen-servant:open:{wiz_rec.id}:container.lead_box"))
    assert "container.lead_box" in world.opened
    assert u.hp == hp_before  # Safely sprang trap from 60 ft!
