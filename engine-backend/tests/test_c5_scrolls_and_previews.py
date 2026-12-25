"""End-to-end tests for Playable Spell Scrolls, Wizard Scroll Transcription, Scroll Scribing & P9 Previews.

Canonical sources (rules/SRD_CC_v5.2.pdf; attribution in repo-root NOTICE):
- Magic Items → Spell Scroll (pp. 241–242)
- Wizard → Expanding and Replacing a Spellbook (p. 78)
- Equipment → Scribing Spell Scrolls (p. 103)
"""
from __future__ import annotations

import random

from adventure.progression import apply_class_level
from adventure.world import WorldSession
from combat_preview import ability_target_preview, weapon_target_preview
from game import GameSession
from models import (
    ArmAction,
    CastAction,
    CharacterDraft,
    DecideAction,
    Unit,
    Vec2,
    Vec3,
    WorldDoAction,
)
from srd.abilities import get_ability
from srd.c5_scrolls import (
    make_scroll_stack,
    scroll_stats,
    sync_unit_scrolls_to_record,
    unit_scrolls,
)
from srd.character import finalize_character, unit_from_character
from srd.dice import ScriptedRng
from srd.mastery import effective_speed


def _create_wizard(name: str = "Lyra"):
    draft = CharacterDraft(
        name=name,
        species_id="elf",
        lineage="high_elf",
        class_id="wizard",
        background_id="sage",
    )
    return finalize_character(draft, character_id="hero-wiz")


def _enemy(uid: str, x: int, y: int, *, hp: int = 80, ac: int = 12) -> Unit:
    return Unit(
        id=uid,
        name=f"Enemy {uid}",
        kind="goblin_spear",
        controller="ai",
        position=Vec3(x=x, y=y, z=0),
        hp=hp,
        hp_max=hp,
        armor_class=ac,
        strength=10,
        dexterity=10,
        constitution=10,
        intelligence=10,
        wisdom=10,
        charisma=10,
    )


def _bare_game(units: list[Unit], *, rng=None) -> GameSession:
    game = GameSession(rng=rng or random.Random(19))
    game.units = {u.id: u for u in units}
    game.deployment_pending = False
    game.show_deployment_zone = False
    game.initiative_order = [u.id for u in units]
    game.initiative_counts = {u.id: 20 - idx for idx, u in enumerate(units)}
    game.initiative_rolls = {u.id: [20 - idx] for idx, u in enumerate(units)}
    game.active_unit_id = units[0].id
    game.active_side = "player"
    game.selected_unit_id = units[0].id
    for u in units:
        u.action_available = True
        u.bonus_available = True
        u.reaction_available = True
        u.movement_remaining = effective_speed(u)
    return game


def test_spell_scroll_combat_cast_cancel_preserves_and_higher_level_check_fizzle_and_success() -> None:
    rec = _create_wizard()
    rec.carried.append(make_scroll_stack("fireball", 1))
    rec.carried.append(make_scroll_stack("magic_missile", 1))
    wiz = unit_from_character(rec, (5, 8), "N")
    assert unit_scrolls(wiz) == {"fireball": 1, "magic_missile": 1}

    # Check SRD Spell Scroll DC/Attack table values (pp. 241–242).
    assert scroll_stats("magic_missile") == (1, "Common", 13, 5)
    assert scroll_stats("fireball") == (3, "Uncommon", 15, 7)
    assert scroll_stats("cone_of_cold") == (5, "Rare", 17, 9)
    assert scroll_stats("chain_lightning") == (6, "Very Rare", 17, 9)

    foe = _enemy("e1", 5, 5, hp=80)
    game = _bare_game([wiz, foe], rng=ScriptedRng([3, 3, 3]))

    # 1. Pick Magic Missile scroll -> then Cancel -> scroll is preserved & 0 slots spent!
    st1 = game.apply(CastAction(unit_id=wiz.id, ability_id="cast_scroll"))
    assert st1.pending_decision is not None
    st2 = game.apply(DecideAction(decision_id=st1.pending_decision.id, option_id="magic_missile"))
    assert st2.armed_action_id == "magic_missile"
    st_cancel = game.apply(ArmAction(unit_id=wiz.id, action_id=None))
    assert st_cancel.armed_action_id is None
    assert unit_scrolls(wiz)["magic_missile"] == 1
    assert wiz.spell_slots_1 == wiz.spell_slots_1_max

    # 2. Pick & fire Magic Missile scroll at foe -> consumes scroll, spends 0 spell slots!
    slots_before = wiz.spell_slots_1
    st3 = game.apply(CastAction(unit_id=wiz.id, ability_id="cast_scroll"))
    assert st3.pending_decision is not None
    game.apply(DecideAction(decision_id=st3.pending_decision.id, option_id="magic_missile"))
    game.apply(CastAction(unit_id=wiz.id, ability_id="magic_missile", target_id=foe.id))
    assert wiz.spell_slots_1 == slots_before
    assert "magic_missile" not in unit_scrolls(wiz)
    assert foe.hp < 80

    # 3. Level-1 Wizard reads Level-3 Fireball scroll -> requires DC 13 INT check!
    # Roll d20=2 (+3 INT = 5 < 13) -> scroll fizzles and is destroyed!
    wiz.action_available = True
    wiz.leveled_spell_this_turn = False
    game._spell_slot_turn.reset()
    game._pending = None
    game._playback_queue = []
    game.rng = ScriptedRng([2])
    st4 = game.apply(CastAction(unit_id=wiz.id, ability_id="cast_scroll"))
    assert st4.pending_decision is not None
    game.apply(DecideAction(decision_id=st4.pending_decision.id, option_id="fireball"))
    foe_hp_before = foe.hp
    game.apply(CastAction(unit_id=wiz.id, ability_id="fireball", target=Vec2(x=5, y=5), confirm=True))
    assert foe.hp == foe_hp_before  # fizzled!
    assert "fireball" not in unit_scrolls(wiz)  # destroyed!
    assert any("crumbles to dust" in e.text for e in game.combat_log)

    # Sync back to CharacterRecord persists consumed scrolls.
    sync_unit_scrolls_to_record(wiz, rec)
    assert not any(s.id.startswith("spell_scroll:") for s in rec.carried)


def test_wizard_scroll_transcription_success_and_failure_in_world_session() -> None:
    rec = _create_wizard()
    rec.class_level = 5
    rec.subclass = "evoker"
    rec.carried.append(make_scroll_stack("fireball", 1))
    rec.carried.append(make_scroll_stack("lightning_bolt", 1))

    world = WorldSession(party=[rec], rng=ScriptedRng([18, 2]))
    world.currency = 400
    w_unit = world._resource_units()[rec.id]
    apply_class_level(w_unit, 5)
    # 1. Transcribe Fireball (L3): costs 150 gp, 6 hours, Arcana DC 13; d20=18 succeeds!
    world.apply(WorldDoAction(action_id=f"transcribe_scroll:{rec.id}:fireball"))
    assert world.currency == 250
    assert rec.spell_selection is not None and "fireball" in rec.spell_selection.spellbook
    assert not any(s.id == "spell_scroll:fireball" for s in rec.carried)

    # 2. Transcribe Lightning Bolt (L3): d20=2 fails (+5 Arcana = 7 < 13); gold spent & scroll destroyed!
    world.apply(WorldDoAction(action_id=f"transcribe_scroll:{rec.id}:lightning_bolt"))
    assert world.currency == 100
    assert "lightning_bolt" not in rec.spell_selection.spellbook
    assert not any(s.id == "spell_scroll:lightning_bolt" for s in rec.carried)


def test_p9_hover_previews_cover_c5_l4_l6_spells_monk_warlock_and_species() -> None:
    game = GameSession(rng=random.Random(99))
    game.place_c5_expanded_demo()
    monk = game.units["rogue-1"]
    warlock = game.units["cleric-1"]
    wizard = game.units["mage-1"]
    foe = next(u for u in game.units.values() if u.controller == "ai")

    # 1. Warlock Eldritch Blast preview shows 3 beams + Agonizing Blast +5 CHA!
    eb_prev = ability_target_preview(game, warlock, get_ability("eldritch_blast"), foe)
    assert eb_prev.hit_chance > 0
    assert "× 3" in eb_prev.damage_formula
    assert eb_prev.damage_type == "force"
    assert eb_prev.damage_min is not None and eb_prev.damage_min >= 18

    # 2. Monk Flurry of Blows preview shows 3 Unarmed Strikes & hit chance!
    flurry_prev = ability_target_preview(game, monk, get_ability("flurry_of_blows"), foe)
    assert flurry_prev.hit_chance > 0
    assert "× 3" in flurry_prev.damage_formula
    assert flurry_prev.damage_type == "force"

    # 3. Dragonborn Breath Weapon preview shows 3d10 Fire + DEX save DC!
    bw_prev = ability_target_preview(game, monk, get_ability("breath_weapon"), foe, is_area_occupant=True)
    assert bw_prev.save_ability == "DEX"
    assert bw_prev.save_dc is not None and bw_prev.save_dc >= 14
    assert bw_prev.damage_formula == "3d10"
    assert bw_prev.damage_type == "fire"
    assert bw_prev.save_half_on_success is True

    # 4. L5 Cone of Cold & L6 Chain Lightning & Disintegrate previews!
    coc = ability_target_preview(game, wizard, get_ability("cone_of_cold"), foe, is_area_occupant=True)
    assert coc.damage_formula == "8d8" and coc.damage_type == "cold" and coc.save_half_on_success is True
    cl = ability_target_preview(game, wizard, get_ability("chain_lightning"), foe)
    assert cl.damage_formula == "10d8" and cl.damage_type == "lightning"
    dis = ability_target_preview(game, wizard, get_ability("disintegrate"), foe)
    assert dis.damage_formula == "10d6+40" and dis.damage_type == "force" and dis.save_half_on_success is False

    # 5. Warlock weapon preview with Lifedrinker shows +1d6 necrotic!
    wp = weapon_target_preview(game, warlock, foe)
    assert "+1d6 necrotic" in wp.damage_formula
