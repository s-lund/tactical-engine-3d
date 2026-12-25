"""Tests for Level 6 Abjuration: Contingency (`contingency`, TKT-98).

Canonical SRD 5.2 citations (`rules/SRD_CC_v5.2.pdf`; attribution in NOTICE):
- Spell Descriptions -> Contingency, `rules/SRD_CC_v5.2.pdf`, p. 119
- Spellcasting -> Casting a Spell -> Longer Casting Times, `rules/SRD_CC_v5.2.pdf`, p. 105
- Classes -> Wizard -> Wizard Spell List, `rules/SRD_CC_v5.2.pdf`, p. 79
- User-approved gameplay adaptations A2 + A4 (`docs/c5-l4-l6-spell-adaptations.md`)
"""
from __future__ import annotations

from pathlib import Path
import random
from typing import Any

import pytest

from adventure.catalog import load_adventure
from adventure.progression import LEVEL_FIVE_SUBCLASSES, apply_class_level
from adventure.world import WorldSession
from adventure.world_spells_l4_l6.contingency import (
    STATE_KEY,
    acquire_contingency_statuette,
    apply_world_damage_to_unit,
    cast_contingency_in_world,
    get_active_contingency,
    handle_world_action,
    install_contingency_runtime,
    remove_statuette_from_person,
    utility_actions,
)
from game import GameSession
from game_ability_dispatch import DEFAULT_ABILITY_REGISTRY
from game_spells_l4_l6.contingency import (
    drop_statuette_in_combat,
    on_damage,
    on_turn_start,
)
from models import (
    CastAction,
    CharacterDraft,
    WorldDoAction,
    WorldSnapshot,
)
from srd import c5_l4_l6_spells as c5_spells
from srd import spell_access
from srd.abilities import ABILITIES, get_ability
from srd.backgrounds import BACKGROUNDS
from srd.character import finalize_character, unit_from_character
from srd.classes import CLASS_SKILLS
from srd.spell_matrix import (
    EngineView,
    live_engine,
    load_facts,
    load_rows,
    validate_engine,
    validate_structure,
    validate_test_refs,
)
from srd.spells_l4_l6.contingency import (
    ABILITY_DEF,
    CLASS_LIST_ENTRIES,
    CONTINGENCY_CAST_ROUNDS,
    CONTINGENCY_COST_GP,
    CONTINGENCY_DISABLED_REASON,
    CONTINGENCY_DURATION_ROUNDS,
    SPELL_ID,
    SPELL_LIST_ENTRY,
    SPELL_SPEC,
    set_statuette_on_person,
    statuette_on_person,
    validate_contingent_spell,
)


def _make_l11_hero(
    *,
    name: str,
    species_id: str,
    class_id: str,
    background_id: str,
    level: int = 11,
    lineage: str = "",
    extra_prepared: tuple[str, ...] = (),
) -> tuple[Any, Any]:
    install_contingency_runtime()
    skill_count, allowed_skills = CLASS_SKILLS[class_id]
    bg_skills = set(BACKGROUNDS[background_id].skills)
    picked_skills = [s for s in allowed_skills if s not in bg_skills][:skill_count]
    draft = CharacterDraft(
        name=name,
        species_id=species_id,
        lineage=lineage,
        size="medium",
        class_id=class_id,
        background_id=background_id,
        ability_method="standard_array",
        base_abilities={
            "strength": 8 if class_id == "wizard" else 15,
            "dexterity": 13,
            "constitution": 14,
            "intelligence": 15 if class_id == "wizard" else 10,
            "wisdom": 12,
            "charisma": 10,
        },
        class_skills=picked_skills,
        keen_senses_skill="perception" if species_id == "elf" else "",
        fighting_style="defense" if class_id == "fighter" else "",
        skillful_skill="stealth" if species_id == "human" else "",
        versatile_feat="alert" if species_id == "human" else "",
        equipment_choice="a",
        spells=spell_access.recommended(class_id, level=1) if class_id in spell_access.PREPARED else None,
    )
    record = finalize_character(draft)
    if level >= 3 and class_id in LEVEL_FIVE_SUBCLASSES:
        record.subclass = LEVEL_FIVE_SUBCLASSES[class_id]

    if class_id in spell_access.PREPARED and extra_prepared:
        rec_sel = spell_access.recommended(class_id, level=level)
        prep = list(rec_sel.prepared)
        book = list(rec_sel.spellbook)
        savant = set(rec_sel.savant)
        for want in extra_prepared:
            if class_id == "wizard" and want not in book and want not in savant:
                rep_b = next(s for s in reversed(book) if s not in prep and s not in extra_prepared)
                book[book.index(rep_b)] = want
            if want not in prep:
                rep_p = next(s for s in reversed(prep) if s not in extra_prepared)
                prep[prep.index(rep_p)] = want
        sel = spell_access.validate(
            class_id,
            level,
            rec_sel.model_copy(update={"prepared": prep, "spellbook": book}),
        )
        record.spell_selection = sel.model_copy(deep=True)

    unit = unit_from_character(record, (0, 0), "S")
    if level >= 3 and class_id in LEVEL_FIVE_SUBCLASSES:
        unit.subclass = LEVEL_FIVE_SUBCLASSES[class_id]
    apply_class_level(unit, level)
    if record.spell_selection is not None:
        unit.spell_selection = record.spell_selection.model_copy(deep=True)
        for sid in record.spell_selection.prepared:
            if sid not in unit.granted_abilities:
                unit.granted_abilities.append(sid)
    record.class_level = level
    record.hp = unit.hp
    record.hp_max = unit.hp_max
    return record, unit


def _make_world(
    *,
    adventure_id: str = "hollowbeck",
    seed: int = 55,
    extra_prepared: tuple[str, ...] = (
        "contingency",
        "false_life",
        "mirror_image",
        "water_breathing",
        "greater_invisibility",
        "stoneskin",
    ),
) -> WorldSession:
    wiz_rec, _ = _make_l11_hero(
        name="Alaric",
        species_id="elf",
        lineage="high_elf",
        class_id="wizard",
        background_id="sage",
        level=11,
        extra_prepared=extra_prepared,
    )
    ftr_rec, _ = _make_l11_hero(
        name="Bram",
        species_id="dwarf",
        class_id="fighter",
        background_id="soldier",
        level=11,
    )
    world = WorldSession(
        load_adventure(adventure_id),
        rng=random.Random(seed),
        party=[wiz_rec, ftr_rec],
    )
    world.currency = 5000 if adventure_id != "drowned_mill" else 50000
    return world


def _reload_world(session: WorldSession, adventure_id: str = "hollowbeck") -> WorldSession:
    raw_json = session.snapshot().model_dump_json()
    snap = WorldSnapshot.model_validate_json(raw_json)
    return WorldSession(
        load_adventure(adventure_id),
        rng=random.Random(88),
        party=[s.record.model_copy(deep=True) for s in session.party_slots if s.record is not None],
        snapshot=snap,
    )


# ---------------------------------------------------------------------------
# Metadata, Auto-Discovery, Class Access, Matrix & Live Combat Rejection
# ---------------------------------------------------------------------------


def test_contingency_metadata_access_matrix_and_combat_restriction():
    install_contingency_runtime()
    assert SPELL_ID in c5_spells.L4_L6_SPELLS and SPELL_ID in c5_spells.L6_SPELLS
    assert SPELL_ID in c5_spells.L4_L6_EXPLORATION_SPELLS
    assert SPELL_ID in c5_spells.L4_L6_ICON_IDS
    assert SPELL_SPEC.level == 6 and SPELL_SPEC.school == "abjuration" and SPELL_SPEC.srd_page == 119
    assert SPELL_SPEC.casting_time == "10 minutes" and SPELL_SPEC.range_feet == 0
    assert SPELL_SPEC.material_cost_gp == 1500 and SPELL_SPEC.material_consumed is False
    assert SPELL_SPEC.duration_rounds == 144_000 and SPELL_SPEC.concentration is False
    assert CLASS_LIST_ENTRIES == {SPELL_ID: SPELL_LIST_ENTRY}
    assert SPELL_LIST_ENTRY["classes"] == ["wizard"]
    assert ABILITY_DEF.id == SPELL_ID and ABILITY_DEF.disabled_reason == CONTINGENCY_DISABLED_REASON

    # Fail-closed combat ResolverEntry registered in DEFAULT_ABILITY_REGISTRY.
    entry = DEFAULT_ABILITY_REGISTRY.lookup(get_ability(SPELL_ID), phase="mixin")
    assert entry is not None and not entry.is_batch
    assert entry.group == "c5_l4_l6" and entry.name == f"c5_l4_l6:{SPELL_ID}"

    # Wizard unlocks Level 6 spells at class level 11; Bard L10+ Magical Secrets can also prepare
    # Wizard spells at L11 (SRD 5.2 p. 33), whereas Cleric/Druid/Sorcerer/Warlock cannot.
    assert SPELL_ID not in spell_access.eligible("wizard", 10)
    assert SPELL_ID in spell_access.eligible("wizard", 11)
    assert SPELL_ID in spell_access.eligible("bard", 11)
    for other_cls in ("cleric", "druid", "sorcerer", "warlock"):
        assert SPELL_ID not in spell_access.eligible(other_cls, 11)

    _, wizard = _make_l11_hero(
        name="Alaric",
        species_id="human",
        class_id="wizard",
        background_id="sage",
        level=11,
        extra_prepared=(SPELL_ID,),
    )
    assert wizard.spell_selection is not None and SPELL_ID in wizard.spell_selection.prepared

    # Spell matrix validation (structure, test refs, and engine view with central icon stubbed).
    facts, rows = load_facts(), load_rows()
    assert rows[SPELL_ID]["status"] == "implemented"
    assert validate_structure(facts, rows) == []
    assert validate_test_refs({SPELL_ID: rows[SPELL_ID]}) == []
    eng = live_engine()
    view = EngineView(
        spell_lists={**eng.spell_lists, SPELL_ID: SPELL_LIST_ENTRY},
        abilities={**eng.abilities, SPELL_ID: ABILITIES[SPELL_ID]},
        duplicate_spell_list_keys=eng.duplicate_spell_list_keys,
        icon_exists=lambda icon: True if icon == SPELL_ID else eng.icon_exists(icon),
        ref_exists=eng.ref_exists,
        eligible=eng.eligible,
        mystic_pool=eng.mystic_pool,
        engine_grants=eng.engine_grants,
        module_specs={**eng.module_specs, SPELL_ID: SPELL_SPEC},
        module_lists={**eng.module_lists, SPELL_ID: SPELL_LIST_ENTRY},
    )
    problems = [p for p in validate_engine(facts, rows, view) if SPELL_ID in p]
    assert problems == []

    # Live GameSession.apply(CastAction(...)) rejects 10-minute cast before mutating Action or L6 slot.
    game = GameSession(random.Random(23))
    game.clear_arena()
    wizard.position.x, wizard.position.y = 3, 3
    game.units = {wizard.id: wizard}
    game.active_unit_id = wizard.id
    game.selected_unit_id = wizard.id
    state = game.to_state()
    btn = next(a for a in state.combat_actions if a.id == SPELL_ID)
    assert btn.enabled is False and "10-minute casting time" in (btn.reason or "")
    slots6_before = wizard.spell_slots_6
    with pytest.raises(ValueError, match="10-minute casting time"):
        game.apply(CastAction(type="cast", unit_id=wizard.id, ability_id=SPELL_ID))
    assert wizard.spell_slots_6 == slots6_before and wizard.action_available is True


# ---------------------------------------------------------------------------
# AC1: Eligible Spells/Targets Only, Atomic Dual-Slot Commit, Deferred Effect & Self-Only Scope
# ---------------------------------------------------------------------------


def test_eligible_spells_dual_slot_commit_deferred_trigger_and_self_only_scope():
    world = _make_world(
        adventure_id="drowned_mill",
        extra_prepared=(
            "contingency",
            "false_life",
            "water_breathing",
            "misty_step",
            "shield",
            "fireball",
            "tiny_hut",
            "true_seeing",
            "arcane_lock",
        ),
    )
    wiz_id, ftr_id = world.party_slots[0].id, world.party_slots[1].id
    wizard = world._resource_units()[wiz_id]
    fighter = world._resource_units()[ftr_id]
    acquire_contingency_statuette(world, wizard)

    # 1. Only eligible L1-L5 Action spells that can target self pass `validate_contingent_spell`:
    assert validate_contingent_spell(wizard, "false_life")[1] is None
    assert validate_contingent_spell(wizard, "water_breathing")[1] is None
    # Reject cantrips (L0), L6+ spells, upcast to L6, Bonus Action, Reaction, >1-Action, enemy/area/object, unprepared:
    assert "cantrip" in (validate_contingent_spell(wizard, "fire_bolt")[1] or "").lower()
    assert "level 6" in (validate_contingent_spell(wizard, "contingency")[1] or "").lower()
    assert "level 5 or lower" in (validate_contingent_spell(wizard, "true_seeing")[1] or "").lower()
    assert "level 5 or lower" in (
        validate_contingent_spell(wizard, "false_life", contingent_slot_level=6)[1] or ""
    ).lower()
    assert "bonus" in (validate_contingent_spell(wizard, "misty_step")[1] or "").lower()
    assert "reaction" in (validate_contingent_spell(wizard, "shield")[1] or "").lower()
    assert "action" in (validate_contingent_spell(wizard, "tiny_hut")[1] or "").lower()
    assert "cannot target you" in (validate_contingent_spell(wizard, "fireball")[1] or "").lower()
    assert "cannot target you" in (validate_contingent_spell(wizard, "arcane_lock")[1] or "").lower()
    assert "not have" in (validate_contingent_spell(wizard, "stoneskin")[1] or "").lower()

    # 2. Dual-slot atomic commitment: missing EITHER slot spends NEITHER slot!
    wizard.spell_slots_6 = 0
    wizard.spell_slots_3 = 2
    with pytest.raises(ValueError, match="level 6"):
        cast_contingency_in_world(
            world, wizard, contingent_spell_id="water_breathing", trigger_id="engulfed_in_water"
        )
    assert wizard.spell_slots_3 == 2

    wizard.spell_slots_6 = 1
    for r in (3, 4, 5):
        setattr(wizard, f"spell_slots_{r}", 0)
    with pytest.raises(ValueError, match="level 3-5"):
        cast_contingency_in_world(
            world, wizard, contingent_spell_id="water_breathing", trigger_id="engulfed_in_water"
        )
    assert wizard.spell_slots_6 == 1  # L6 slot untouched!

    # 3. Valid cast commits BOTH slots together (L6 + L3), elapses 100 rounds (10 min),
    #    and DEFERS Water Breathing until the trigger occurs!
    wizard.spell_slots_3 = 1
    r0 = world.elapsed_rounds
    cstate = cast_contingency_in_world(
        world,
        wizard,
        contingent_spell_id="water_breathing",
        trigger_id="engulfed_in_water",
        contingent_slot_level=3,
    )
    assert wizard.spell_slots_6 == 0 and wizard.spell_slots_3 == 0
    assert world.elapsed_rounds == r0 + CONTINGENCY_CAST_ROUNDS
    assert cstate.expires_round == world.elapsed_rounds + CONTINGENCY_DURATION_ROUNDS
    assert "water_breathing" not in wizard.conditions  # Deferred!

    # 4. Trigger fires (entering Flooded Undercroft / submerged water) -> takes effect ONLY on Wizard,
    #    even though Water Breathing normally affects up to 10 allies within 30 feet (SRD 5.2 p. 119)!
    wizard.submerged = True
    fighter.submerged = True
    world._elapse(1)
    assert "water_breathing" in wizard.conditions
    assert "water_breathing" not in fighter.conditions  # Companion unaffected!
    assert get_active_contingency(world, wiz_id) is None  # Contingency ended!


# ---------------------------------------------------------------------------
# AC2: Trigger Replay After Restart, Competing Casts, Component Loss & 10-Day Timed Expiry
# ---------------------------------------------------------------------------


def test_trigger_replay_after_restart_competing_casts_component_loss_and_10_day_expiry():
    world = _make_world(adventure_id="hollowbeck", seed=91)
    wiz_id = world.party_slots[0].id
    wizard = world._resource_units()[wiz_id]
    acquire_contingency_statuette(world, wizard)

    # 1. Trigger replay after restart (`WorldSnapshot` JSON round-trip), firing ONLY ONCE!
    wizard.spell_slots_6 = 1
    wizard.spell_slots_3 = 1
    cast_contingency_in_world(
        world,
        wizard,
        contingent_spell_id="false_life",
        trigger_id="on_damaged",
        contingent_slot_level=3,
    )
    assert world._resource_units()[wiz_id].temp_hp == 0

    world = _reload_world(world)
    reloaded_wiz = world._resource_units()[wiz_id]
    assert get_active_contingency(world, wiz_id) is not None
    fired_1 = apply_world_damage_to_unit(world, reloaded_wiz, 5)
    assert len(fired_1) == 1 and fired_1[0]["spell_id"] == "false_life"
    # Upcast L3 False Life: 2d4 + 4 + 10 = 16..22 Temporary Hit Points!
    assert 16 <= reloaded_wiz.temp_hp <= 22
    assert get_active_contingency(world, wiz_id) is None

    # Subsequent damage does NOT fire a second time!
    reloaded_wiz.temp_hp = 0
    fired_2 = apply_world_damage_to_unit(world, reloaded_wiz, 5)
    assert fired_2 == [] and reloaded_wiz.temp_hp == 0

    # 2. Competing casts: recasting Contingency ends the previous Contingency; only the new one fires!
    reloaded_wiz.spell_slots_6 = 2
    reloaded_wiz.spell_slots_2 = 1
    reloaded_wiz.spell_slots_4 = 1
    first = cast_contingency_in_world(
        world,
        reloaded_wiz,
        contingent_spell_id="mirror_image",
        trigger_id="combat_starts",
        contingent_slot_level=2,
    )
    second = cast_contingency_in_world(
        world,
        reloaded_wiz,
        contingent_spell_id="greater_invisibility",
        trigger_id="on_damaged",
        contingent_slot_level=4,
    )
    assert first.contingency_id != second.contingency_id
    active = get_active_contingency(world, wiz_id)
    assert active is not None and active.contingent_spell_id == "greater_invisibility"

    # Test inside live GameSession: `on_turn_start` does NOT fire replaced `mirror_image`,
    # whereas `on_damage` fires `greater_invisibility` once (and only on the Wizard, not adjacent ally)!
    game = GameSession(random.Random(31))
    game.clear_arena()
    game.campaign_round_origin = world.elapsed_rounds
    w_arena = reloaded_wiz.model_copy(deep=True)
    ally_arena = world._resource_units()[world.party_slots[1].id].model_copy(deep=True)
    w_arena.position.x, w_arena.position.y = 2, 2
    ally_arena.position.x, ally_arena.position.y = 3, 2
    game.units = {w_arena.id: w_arena, ally_arena.id: ally_arena}

    on_turn_start(game, w_arena)
    assert "mirror_image" not in w_arena.conditions
    assert "greater_invisibility" not in w_arena.conditions

    on_damage(game, w_arena, 4)
    assert "invisible" in w_arena.conditions or "greater_invisibility" in w_arena.conditions
    assert "invisible" not in ally_arena.conditions
    assert "contingency" not in w_arena.spell_modifiers

    # 3. Losing the 1,500 GP statuette component immediately ends Contingency without firing
    #    (verified in BOTH exploration across reload AND in live combat)!
    reloaded_wiz.spell_slots_6 = 1
    reloaded_wiz.spell_slots_1 = 1
    cast_contingency_in_world(
        world,
        reloaded_wiz,
        contingent_spell_id="false_life",
        trigger_id="on_damaged",
        contingent_slot_level=1,
    )
    assert get_active_contingency(world, wiz_id) is not None
    remove_statuette_from_person(world, reloaded_wiz)
    assert statuette_on_person(reloaded_wiz, world.party_slots[0].record) is False
    assert get_active_contingency(world, wiz_id) is None

    world = _reload_world(world)
    wiz_after_loss = world._resource_units()[wiz_id]
    assert get_active_contingency(world, wiz_id) is None
    assert apply_world_damage_to_unit(world, wiz_after_loss, 4) == []
    assert wiz_after_loss.temp_hp == 0

    # Reclaim statuette from pack (0 extra GP!) and verify combat component drop also ends without firing:
    acquire_contingency_statuette(world, wiz_after_loss)
    assert statuette_on_person(wiz_after_loss, world.party_slots[0].record) is True
    wiz_after_loss.spell_slots_6 = 1
    wiz_after_loss.spell_slots_1 = 1
    cast_contingency_in_world(
        world,
        wiz_after_loss,
        contingent_spell_id="false_life",
        trigger_id="on_damaged",
        contingent_slot_level=1,
    )
    w_combat_drop = wiz_after_loss.model_copy(deep=True)
    game.units = {w_combat_drop.id: w_combat_drop}
    assert drop_statuette_in_combat(game, w_combat_drop) is True
    on_damage(game, w_combat_drop, 6)
    assert w_combat_drop.temp_hp == 0

    # 4. 10-day (`144,000`-round) timed expiry on the single backend clock across reload!
    wiz_after_loss.spell_slots_6 = 1
    wiz_after_loss.spell_slots_1 = 1
    cast_contingency_in_world(
        world,
        wiz_after_loss,
        contingent_spell_id="false_life",
        trigger_id="on_damaged",
        contingent_slot_level=1,
    )
    world._elapse(CONTINGENCY_DURATION_ROUNDS - 1)
    world = _reload_world(world)
    assert get_active_contingency(world, wiz_id) is not None  # Still active 1 round before 10 days!

    world._elapse(1)  # Crosses exact 10-day (144,000-round) mark!
    assert get_active_contingency(world, wiz_id) is None
    wiz_expired = world._resource_units()[wiz_id]
    assert apply_world_damage_to_unit(world, wiz_expired, 4) == []
    assert wiz_expired.temp_hp == 0


# ---------------------------------------------------------------------------
# AC3: Playable Route WorldDoAction -> Real WorldSession Combat Carryover, Cost, Rejection & Cancel
# ---------------------------------------------------------------------------


def test_playable_route_world_to_combat_carryover_cost_rejection_and_cancel():
    world = _make_world(adventure_id="hollowbeck", seed=404)
    wiz_id = world.party_slots[0].id

    def _actions() -> list[Any]:
        wview = world.to_state().world
        assert wview is not None
        c_rows = [a for a in wview.actions if f"spell-w5:{SPELL_ID}:" in a.id]
        assert all(a.verb == "utility_spell" for a in c_rows)
        return list(wview.actions)

    open_id = f"spell-w5:{SPELL_ID}:{wiz_id}:open"
    acq_id = f"spell-w5:{SPELL_ID}:{wiz_id}:acquire_statuette"
    cancel_id = f"spell-w5:{SPELL_ID}:{wiz_id}:cancel"
    pick_fl_id = f"spell-w5:{SPELL_ID}:{wiz_id}:pick_spell:false_life"
    cast_fl_dmg_id = f"spell-w5:{SPELL_ID}:{wiz_id}:cast:false_life:on_damaged"

    # 1. Idle state has NO idle Cancel button, and Cast Contingency is disabled until 1,500 GP statuette is on person.
    idle_map = {a.id: a for a in _actions()}
    assert cancel_id not in idle_map
    assert idle_map[open_id].enabled is False and "1500 gp" in (idle_map[open_id].reason or "")
    with pytest.raises(ValueError, match="statuette"):
        handle_world_action(world, cast_fl_dmg_id)

    # Insufficient funds (< 1,500 gp) rejects statuette acquisition atomically.
    world.currency = 1499
    assert next(a for a in _actions() if a.id == acq_id).enabled is False
    with pytest.raises(ValueError, match="1500 gp"):
        handle_world_action(world, acq_id)

    # Acquire statuette (1,500 gp focus, non-consumed across casts!).
    world.currency = 3000
    world.apply(WorldDoAction(action_id=acq_id))
    assert world.currency == 3000 - CONTINGENCY_COST_GP
    assert statuette_on_person(world._resource_units()[wiz_id], world.party_slots[0].record) is True

    # 2. Zero-spend cancellation via WorldDoAction (`open` -> `pick_spell` -> `cancel`).
    wiz = world._resource_units()[wiz_id]
    s6_before, s1_before, r_before = wiz.spell_slots_6, wiz.spell_slots_1, world.elapsed_rounds
    world.apply(WorldDoAction(action_id=open_id))
    world.apply(WorldDoAction(action_id=pick_fl_id))
    assert cancel_id in {a.id for a in _actions()}
    world.apply(WorldDoAction(action_id=cancel_id))
    assert world.equipment_state[STATE_KEY]["pending"] is None
    assert world._resource_units()[wiz_id].spell_slots_6 == s6_before
    assert world._resource_units()[wiz_id].spell_slots_1 == s1_before
    assert world.elapsed_rounds == r_before

    # Forged trigger or ineligible spell rejected before spending slots.
    with pytest.raises(ValueError, match="Unsupported Contingency trigger"):
        handle_world_action(world, f"spell-w5:{SPELL_ID}:{wiz_id}:cast:false_life:free_form_text")

    # 3. Arm Contingency via real WorldDoAction, reload WorldSnapshot, enter real WorldSession combat,
    #    take damage in `world.game` via `_apply_damage`, and verify carryover + post-combat cleanup!
    world.apply(WorldDoAction(action_id=open_id))
    world.apply(WorldDoAction(action_id=pick_fl_id))
    world.apply(WorldDoAction(action_id=cast_fl_dmg_id))
    assert world.currency == 3000 - CONTINGENCY_COST_GP  # Non-consumed statuette costs 0 extra GP!
    assert world._resource_units()[wiz_id].spell_slots_6 == s6_before - 1
    assert world._resource_units()[wiz_id].spell_slots_1 == s1_before - 1
    assert world.elapsed_rounds == r_before + CONTINGENCY_CAST_ROUNDS

    world = _reload_world(world)
    encounter = world.ir.encounters[0]
    world._start_combat(encounter)
    assert world.mode == "combat"
    arena_wiz = world.game.units[wiz_id]
    assert "contingency" in arena_wiz.spell_modifiers and arena_wiz.temp_hp == 0
    s1_in_combat = arena_wiz.spell_slots_1
    act_in_combat = arena_wiz.action_available

    # Real combat damage pipeline (`GameSession._hurt` -> `_c5_l4_l6_on_damage` -> `run_on_damage` -> `on_damage`):
    from srd.dice import Dice

    enemy = next(u for u in world.game.units.values() if u.controller == "ai")
    world.game._hurt(arena_wiz, 3, Dice(world.game.rng), damage_type="slashing", source=enemy)
    assert arena_wiz.temp_hp >= 6  # False Life L1: 2d4 + 4 (>= 6 Temp HP)
    assert "contingency" not in arena_wiz.spell_modifiers
    assert arena_wiz.spell_slots_1 == s1_in_combat and arena_wiz.action_available == act_in_combat

    # Finish combat -> world reconciles `contingency_last_ended` so Contingency stays consumed!
    world._finish_combat()
    assert get_active_contingency(world, wiz_id) is None
    assert statuette_on_person(world._resource_units()[wiz_id], world.party_slots[0].record) is True
