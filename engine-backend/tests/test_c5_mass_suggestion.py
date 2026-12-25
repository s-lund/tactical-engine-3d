"""Tests for Mass Suggestion (Level 6 Enchantment, Bard/Sorcerer/Wizard) — TKT-106.

Canonical source: Spell Descriptions -> Mass Suggestion (p. 148),
rules/SRD_CC_v5.2.pdf (SRD 5.2); attribution in repo-root NOTICE.
"""
from __future__ import annotations

import pytest

from adventure.catalog import load_adventure
from adventure.world import WorldSession
from adventure.world_spells_l4_l6.mass_suggestion import (
    MASS_SUGGESTION_STORE_KEY,
    carry_mass_suggestion_to_combat,
    complete_world_suggestion,
    handle_action,
    tick_effects,
    utility_actions,
)
from game import GameSession
from game_ability_dispatch import DEFAULT_ABILITY_REGISTRY
from game_spells_l4_l6 import run_on_damage
from game_spells_l4_l6.mass_suggestion import (
    complete_suggestion_for_target,
    on_damage,
    on_turn_end,
    resolve_mass_suggestion,
)
from grid import Grid
from models import CastAction, CharacterDraft, DecideAction, Unit, Vec3, WorldDoAction, WorldSnapshot
from srd.abilities import ABILITIES, get_ability
from srd.c5_l4_l6_spells import L4_L6_EXPLORATION_SPELLS, L4_L6_SPELLS, get_spell_slots, set_spell_slots
from srd.character import finalize_character
from srd.dice import ScriptedRng
from srd.spell_matrix import load_facts, load_rows, validate_structure
from srd.spells_l4_l6.mass_suggestion import (
    CLASS_LIST_ENTRIES,
    MAX_TARGETS,
    ROUNDS_PER_DAY,
    SPELL_ID,
    SPELL_SPEC,
    duration_rounds_for_slot,
    validate_suggestion_preset,
)


def _wizard(uid: str = "w1", x: int = 2, y: int = 5, s6: int = 2) -> Unit:
    u = Unit(
        id=uid,
        name="Lyra",
        kind="mage",
        team="party",
        controller="player",
        position=Vec3(x=x, y=y, z=0),
        class_id="wizard",
        class_level=11,
        hp=68,
        hp_max=68,
        armor_class=14,
        strength=8,
        dexterity=14,
        constitution=14,
        intelligence=18,
        wisdom=12,
        charisma=12,
        movement_max=6.0,
        movement_remaining=6.0,
        spellcasting_ability="intelligence",
        granted_abilities=[SPELL_ID],
    )
    set_spell_slots(u, 6, s6)
    return u


def _foe(
    uid: str,
    name: str,
    x: int,
    y: int,
    *,
    conditions: list[str] | None = None,
    immunities: list[str] | None = None,
    languages: list[str] | None = None,
) -> Unit:
    u = Unit(
        id=uid,
        name=name,
        kind="cultist",
        team="enemy",
        controller="ai",
        position=Vec3(x=x, y=y, z=0),
        hp=40,
        hp_max=40,
        armor_class=12,
        strength=10,
        dexterity=10,
        constitution=10,
        intelligence=10,
        wisdom=10,
        charisma=10,
        movement_max=6.0,
        movement_remaining=6.0,
        conditions=list(conditions or ()),
        condition_immunities=list(immunities or ()),
    )
    if languages is not None:
        object.__setattr__(u, "languages", list(languages))
    return u


def _session(units: list[Unit], rolls: list[int] | None = None) -> GameSession:
    g = GameSession(rng=ScriptedRng(rolls or [5] * 20))
    g.grid = Grid(width=24, height=16)
    g.units = {u.id: u for u in units}
    order = [u.id for u in units if u.controller != "scenery"]
    g.initiative_order = order
    g.initiative_counts = {uid: 20 - i for i, uid in enumerate(order)}
    g.initiative_rolls = {uid: [15] for uid in order}
    g.initiative_index = 0
    g.active_unit_id = order[0]
    g.selected_unit_id = order[0]
    g.round_number = 1
    return g


def test_mass_suggestion_registration_access_upcast_and_matrix():
    """TKT-106 AC3: auto-discovery, Bard/Sorcerer/Wizard access, upcast durations, harm filter, matrix."""
    assert SPELL_SPEC.id == SPELL_ID
    assert SPELL_SPEC.level == 6
    assert SPELL_SPEC.school == "enchantment"
    assert SPELL_SPEC.srd_page == 148
    assert SPELL_SPEC.concentration is False
    assert CLASS_LIST_ENTRIES[SPELL_ID]["classes"] == ["bard", "sorcerer", "wizard"]
    assert SPELL_ID in L4_L6_SPELLS and SPELL_ID in L4_L6_EXPLORATION_SPELLS
    assert SPELL_ID in ABILITIES

    assert duration_rounds_for_slot(6) == ROUNDS_PER_DAY
    assert duration_rounds_for_slot(7) == ROUNDS_PER_DAY * 10
    assert duration_rounds_for_slot(8) == ROUNDS_PER_DAY * 30
    assert duration_rounds_for_slot(9) == ROUNDS_PER_DAY * 366

    with pytest.raises(ValueError, match="obviously deal damage"):
        validate_suggestion_preset("jump_off_cliff")
    with pytest.raises(ValueError, match="obviously deal damage"):
        validate_suggestion_preset("stab_your_ally")
    with pytest.raises(ValueError, match="Unknown or impermissible"):
        validate_suggestion_preset("free_form_nonsense")

    entry = DEFAULT_ABILITY_REGISTRY.lookup(get_ability(SPELL_ID), phase="mixin")
    assert entry is not None and not entry.is_batch
    assert entry.name == f"c5_l4_l6:{SPELL_ID}"
    assert entry.group == "c5_l4_l6"

    rows = load_rows()
    assert rows[SPELL_ID]["status"] == "implemented"
    assert validate_structure(load_facts(), rows) == []


def test_mass_suggestion_combat_cap_sight_hearing_language_immunity_and_saves():
    """TKT-106 AC1: 12-target cap, sight/range/hearing/language/immunity gates, cancel, independent saves."""
    wiz = _wizard(x=2, y=5, s6=2)
    t_fail = _foe("t1", "Bandit Fail", 5, 3)
    t_save = _foe("t2", "Bandit Save", 5, 4)
    t_deaf = _foe("t3", "Bandit Deaf", 5, 5, conditions=["deafened"])
    t_lang = _foe("t4", "Fey Outsider", 5, 6, languages=["sylvan"])
    t_imm = _foe("t5", "Charm Immune", 5, 7, immunities=["charmed"])
    t_far = _foe("t6", "Far Scout", 18, 5)
    # First WIS save roll = 4 (fail vs DC 16), second = 19 (pass vs DC 16)
    g = _session([wiz, t_fail, t_save, t_deaf, t_lang, t_imm, t_far], rolls=[4, 19])

    # Reject > 12 targets atomically.
    too_many = [_foe(f"m{i}", f"Mob {i}", 4 + (i % 5), 6 + (i // 5)) for i in range(MAX_TARGETS + 1)]
    with pytest.raises(ValueError, match="at most 12"):
        resolve_mass_suggestion(g, g.units["w1"], get_ability(SPELL_ID), too_many, preset_id="lay_down_arms")

    # Reject out-of-range (> 60 ft) atomically.
    with pytest.raises(ValueError, match="out of range"):
        resolve_mass_suggestion(g, g.units["w1"], get_ability(SPELL_ID), [t_far], preset_id="lay_down_arms")

    # Reject Blinded caster (cannot see target) atomically.
    g.units["w1"].conditions.append("blinded")
    with pytest.raises(ValueError, match="cannot see"):
        resolve_mass_suggestion(g, g.units["w1"], get_ability(SPELL_ID), [t_fail], preset_id="lay_down_arms")
    g.units["w1"].conditions.remove("blinded")
    assert get_spell_slots(g.units["w1"], 6) == 2

    # Cancel during A2 preset prompt spends NOTHING.
    st_cancel = g.apply(
        CastAction(
            unit_id="w1",
            ability_id=SPELL_ID,
            target_ids=["t1", "t2", "t3", "t4", "t5"],
            confirm=True,
        )
    )
    assert st_cancel.pending_decision is not None
    g.apply(DecideAction(decision_id=st_cancel.pending_decision.id, option_id="cancel"))
    assert get_spell_slots(g.units["w1"], 6) == 2
    assert g.units["w1"].action_available is True

    # Live CastAction + DecideAction("lay_down_arms") resolves each recipient independently.
    st_cast = g.apply(
        CastAction(
            unit_id="w1",
            ability_id=SPELL_ID,
            target_ids=["t1", "t2", "t3", "t4", "t5"],
            confirm=True,
        )
    )
    assert st_cast.pending_decision is not None
    g.apply(DecideAction(decision_id=st_cast.pending_decision.id, option_id="lay_down_arms"))

    assert get_spell_slots(g.units["w1"], 6) == 1
    assert "charmed" in g.units["t1"].conditions
    assert g.units["t1"].spell_modifiers[SPELL_ID]["status"] == "active"
    assert "charmed" not in g.units["t2"].conditions  # saved
    assert "charmed" not in g.units["t3"].conditions  # deafened
    assert "charmed" not in g.units["t4"].conditions  # no shared language
    assert "charmed" not in g.units["t5"].conditions  # immune to charmed


def test_mass_suggestion_fulfillment_ally_damage_and_expiry_per_recipient():
    """TKT-106 AC2: damage from caster/allies breaks only damaged target; fulfillment & expiry per recipient."""
    wiz = _wizard(x=2, y=5, s6=1)
    ally = _wizard("a1", x=3, y=5, s6=0)
    t1 = _foe("t1", "Guard 1", 5, 5)
    t2 = _foe("t2", "Guard 2", 6, 5)
    t3 = _foe("t3", "Guard 3", 7, 5)
    g = _session([wiz, ally, t1, t2, t3], rolls=[3, 3, 3])

    resolve_mass_suggestion(
        g, g.units["w1"], get_ability(SPELL_ID), [g.units["t1"], g.units["t2"], g.units["t3"]],
        preset_id="retreat_and_depart",
    )
    assert all("charmed" in g.units[tid].conditions for tid in ("t1", "t2", "t3"))

    # Damage from non-ally (another enemy) does NOT break Mass Suggestion!
    assert on_damage(g, g.units["t1"], 5, attacker=g.units["t2"]) is False
    assert "charmed" in g.units["t1"].conditions

    # Damage from caster's ally via run_on_damage(..., source=..., melee=True) breaks ONLY t1!
    run_on_damage(g, g.units["t1"], 8, source=g.units["a1"], melee=True)
    assert "charmed" not in g.units["t1"].conditions
    assert g.units["t1"].spell_modifiers[SPELL_ID]["status"] == "broken_by_damage"
    assert "charmed" in g.units["t2"].conditions
    assert "charmed" in g.units["t3"].conditions

    # Fulfillment ends ONLY t2!
    assert complete_suggestion_for_target(g, g.units["t2"]) is True
    assert "charmed" not in g.units["t2"].conditions
    assert g.units["t2"].spell_modifiers[SPELL_ID]["status"] == "completed"
    assert "charmed" in g.units["t3"].conditions

    # Expiry ends t3 when rounds_left reaches 0.
    g.units["t3"].spell_modifiers[SPELL_ID]["rounds_left"] = 1
    on_turn_end(g, g.units["t3"])
    assert "charmed" not in g.units["t3"].conditions
    assert g.units["t3"].spell_modifiers[SPELL_ID]["status"] == "expired"


def test_mass_suggestion_world_do_action_reload_and_combat_carryover():
    """TKT-106 AC2 & AC3: WorldDoAction open/cancel/cast, reload without repeating completed, combat carry-in."""
    adv = load_adventure("hollowbeck")
    record = finalize_character(
        CharacterDraft(name="Lyra", species_id="human", background_id="sage", class_id="wizard")
    )
    record.class_level = 11
    record.subclass = "evoker"
    record.hp = record.hp_max = 68
    world = WorldSession(adv, party=[record], rng=ScriptedRng([3] * 10))
    unit = world._resource_units()[record.id]
    unit.granted_abilities = list(dict.fromkeys([*unit.granted_abilities, SPELL_ID]))
    set_spell_slots(unit, 6, 1)

    # Idle: open is shown (verb="utility_spell"), cancel is NOT shown.
    idle_rows = [a for a in world.to_state().world.actions if SPELL_ID in a.id]
    assert all(r.verb == "utility_spell" for r in idle_rows)
    idle_ids = {r.id for r in idle_rows}
    assert f"spell-w5:{SPELL_ID}:{record.id}:open" in idle_ids
    assert f"spell-w5:{SPELL_ID}:{record.id}:cancel" not in idle_ids

    # Open -> Cancel via real WorldDoAction spends 0 slots.
    world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{record.id}:open"))
    open_ids = {a.id for a in world.to_state().world.actions if SPELL_ID in a.id}
    assert f"spell-w5:{SPELL_ID}:{record.id}:cancel" in open_ids
    world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{record.id}:cancel"))
    assert get_spell_slots(unit, 6) == 1
    assert MASS_SUGGESTION_STORE_KEY not in world.equipment_state

    # Open -> Cast via real WorldDoAction in loc.tavern (actor.bettan, actor.kellow, actor.wat).
    world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{record.id}:open"))
    world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{record.id}:cast:assist_villagers"))
    assert get_spell_slots(unit, 6) == 0
    store = world.equipment_state[MASS_SUGGESTION_STORE_KEY]
    assert store["actor.bettan"]["status"] == "active"
    assert store["actor.kellow"]["status"] == "active"

    # Complete actor.bettan's instruction, leaving actor.kellow unfinished.
    assert complete_world_suggestion(world, "actor.bettan") is True

    # Save and reload via WorldSnapshot: unfinished actor.kellow persists, completed actor.bettan stays completed!
    snap = WorldSnapshot.model_validate_json(world.snapshot().model_dump_json())
    restored = WorldSession(adv, party=[record], snapshot=snap)
    r_store = restored.equipment_state[MASS_SUGGESTION_STORE_KEY]
    assert r_store["actor.kellow"]["status"] == "active"
    assert r_store["actor.bettan"]["status"] == "completed"

    # Combat carry-in projects ONLY unfinished actor.kellow (never repeats completed actor.bettan!).
    combat = _session([_wizard("w1"), _foe("actor.bettan", "Bettan", 5, 5), _foe("actor.kellow", "Kellow", 6, 5)])
    carried = carry_mass_suggestion_to_combat(restored, combat)
    assert carried == 1
    assert "charmed" in combat.units["actor.kellow"].conditions
    assert "charmed" not in combat.units["actor.bettan"].conditions

    # Single world clock expiry after 24 hours expires remaining active entries.
    tick_effects(restored, ROUNDS_PER_DAY)
    assert restored.equipment_state[MASS_SUGGESTION_STORE_KEY]["actor.kellow"]["status"] == "expired"


def test_mass_suggestion_invisible_beast_silenced_fey_ancestry_start_combat_and_ai_obedience():
    """TKT-106 r3: requires_seen/observer_can_see (invisible), non-humanoid languages=[], silenced,
    Fey Ancestry condition='charmed', WorldSession._start_combat carryover, and AI _obey_suggestion."""
    from models import EndTurnAction
    from srd.spells_l4_l6.mass_suggestion import can_hear, unit_languages

    # 1. AbilityDef requires_seen=True + live CastAction rejects invisible target atomically (0 slot / 0 Action).
    assert get_ability(SPELL_ID).requires_seen is True
    wiz = _wizard(x=2, y=5, s6=2)
    t_inv = _foe("t_inv", "Invisible Stalker", 5, 5, conditions=["invisible"])
    g_inv = _session([wiz, t_inv], rolls=[2, 2])
    with pytest.raises(ValueError):
        g_inv.apply(CastAction(unit_id="w1", ability_id=SPELL_ID, target_ids=["t_inv"], confirm=True))
    with pytest.raises(ValueError, match="cannot see"):
        resolve_mass_suggestion(g_inv, g_inv.units["w1"], get_ability(SPELL_ID), [t_inv], preset_id="lay_down_arms")
    assert get_spell_slots(g_inv.units["w1"], 6) == 2
    assert g_inv.units["w1"].action_available is True
    assert "charmed" not in g_inv.units["t_inv"].conditions

    # 2. Comprehension, hearing ('silenced'), and Fey Ancestry (condition='charmed') via live CastAction.
    wiz2 = _wizard(x=2, y=5, s6=2)
    dog = _foe("dog1", "Scavenger Dog", 4, 4, languages=[])
    dog.kind = "scavenger_dog"
    dog.creature_type = "beast"
    ooze = _foe("ooze1", "Gray Ooze", 4, 5, languages=[])
    ooze.creature_type = "ooze"
    assert unit_languages(dog) == set()
    assert unit_languages(ooze) == set()

    t_silenced = _foe("t_sil", "Silenced Guard", 4, 6, conditions=["silenced"])
    assert can_hear(t_silenced, wiz2) is False
    silenced_caster = _wizard("w_sil", x=2, y=5, s6=1)
    silenced_caster.conditions.append("silenced")
    assert can_hear(_foe("t_norm", "Listener", 3, 5), silenced_caster) is False

    # Elf target with Fey Ancestry: rolls [3, 18] against DC 16 -> Advantage picks 18 >= 16 (saves!).
    # Normal bandit next in queue gets roll [3] < 16 -> fails save and becomes Charmed!
    elf_foe = _foe("t_elf", "Elf Scout", 5, 4)
    elf_foe.species_id = "elf"
    bandit_lay = _foe("t_lay", "Bandit LayDown", 3, 5)
    bandit_ret = _foe("t_ret", "Bandit Retreat", 4, 7)

    g = _session([wiz2, dog, ooze, t_silenced, elf_foe, bandit_lay, bandit_ret], rolls=[3, 18, 3, 4])
    st = g.apply(
        CastAction(
            unit_id="w1",
            ability_id=SPELL_ID,
            target_ids=["dog1", "ooze1", "t_sil", "t_elf", "t_lay"],
            confirm=True,
        )
    )
    assert st.pending_decision is not None
    g.apply(DecideAction(decision_id=st.pending_decision.id, option_id="lay_down_arms"))

    assert "charmed" not in g.units["dog1"].conditions  # beast with languages=[] understands 0 languages
    assert "charmed" not in g.units["ooze1"].conditions  # ooze with languages=[] understands 0 languages
    assert "charmed" not in g.units["t_sil"].conditions  # silenced target cannot hear
    assert "charmed" not in g.units["t_elf"].conditions  # Fey Ancestry Advantage saved (max(3, 18) = 18 >= DC 16)
    assert "charmed" in g.units["t_lay"].conditions  # normal humanoid failed save (3 < DC 16)

    # 3. Multi-turn AI obedience via _obey_suggestion:
    #    Round 1: keep w1 and charmed t_lay -> EndTurnAction -> t_lay drops weapon & holds back (0 damage to w1)!
    for drop_id in ("dog1", "ooze1", "t_sil", "t_elf", "t_ret"):
        g.units.pop(drop_id, None)
        g.initiative_order = [uid for uid in g.initiative_order if uid != drop_id]
    hp_before = g.units["w1"].hp
    g.apply(EndTurnAction())
    assert g.units["w1"].hp == hp_before
    assert g.units["t_lay"].dropped_weapon is True
    assert "obeys Mass Suggestion (Lay Down Arms)" in " ".join(entry.text for entry in g.combat_log)

    #    Round 2 (new turn, leveled_spell_this_turn reset naturally!): add t_ret, cast 'retreat_and_depart', EndTurnAction!
    g.units["t_ret"] = bandit_ret
    g.initiative_order.append("t_ret")
    g.initiative_counts["t_ret"] = 10
    g.initiative_rolls["t_ret"] = [10]
    start_dist_ret = max(
        abs(g.units["t_ret"].position.x - g.units["w1"].position.x),
        abs(g.units["t_ret"].position.y - g.units["w1"].position.y),
    )
    st2 = g.apply(CastAction(unit_id="w1", ability_id=SPELL_ID, target_ids=["t_ret"], confirm=True))
    assert st2.pending_decision is not None
    g.apply(DecideAction(decision_id=st2.pending_decision.id, option_id="retreat_and_depart"))
    assert "charmed" in g.units["t_ret"].conditions

    g.apply(EndTurnAction())
    assert g.units["w1"].hp == hp_before  # Neither charmed enemy attacked the wizard across 2 rounds!
    end_dist_ret = max(
        abs(g.units["t_ret"].position.x - g.units["w1"].position.x),
        abs(g.units["t_ret"].position.y - g.units["w1"].position.y),
    )
    assert end_dist_ret > start_dist_ret  # 'retreat_and_depart' moved further away!
    log_text = " ".join(entry.text for entry in g.combat_log)
    assert "obeys Mass Suggestion (Retreat and Depart)" in log_text

    # 4. Real WorldSession._start_combat automatically carries unfinished world Mass Suggestion into combat!
    adv = load_adventure("hollowbeck")
    rec = finalize_character(
        CharacterDraft(name="Lyra", species_id="human", background_id="sage", class_id="wizard")
    )
    world = WorldSession(adv, party=[rec], rng=ScriptedRng([3] * 10))
    enc = world.ir.encounters[0]
    world.equipment_state[MASS_SUGGESTION_STORE_KEY] = {
        "hb-1": {
            "recipient_id": "hb-1",
            "recipient_name": "Charmed Raider",
            "location_id": enc.location,
            "caster_id": rec.id,
            "caster_controller": "player",
            "suggestion_id": "lay_down_arms",
            "suggestion_text": "Drop your weapons and stand peacefully aside until we have left.",
            "slot_level": 6,
            "status": "active",
            "expires_round": world.elapsed_rounds + ROUNDS_PER_DAY,
            "completable_early": True,
        },
        "hb-2": {
            "recipient_id": "hb-2",
            "recipient_name": "Completed Raider",
            "location_id": enc.location,
            "caster_id": rec.id,
            "caster_controller": "player",
            "suggestion_id": "lay_down_arms",
            "suggestion_text": "Drop your weapons and stand peacefully aside until we have left.",
            "slot_level": 6,
            "status": "completed",
            "expires_round": world.elapsed_rounds + ROUNDS_PER_DAY,
            "completable_early": True,
        },
    }
    world._start_combat(enc)
    assert world.mode == "combat"
    assert "hb-1" in world.game.units
    assert "charmed" in world.game.units["hb-1"].conditions
    assert world.game.units["hb-1"].spell_modifiers[SPELL_ID]["status"] == "active"
    if "hb-2" in world.game.units:
        assert "charmed" not in world.game.units["hb-2"].conditions
