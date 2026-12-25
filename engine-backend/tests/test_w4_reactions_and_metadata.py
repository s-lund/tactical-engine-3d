"""Tests for W4 authored NPC/guard reactions, Subtle Spell suppression, and opt-in
condition/noise metadata (rules/SRD_CC_v5.2.pdf; see NOTICE).

Covers:
- IR contract, validation, and approved text_catalog message_ref checks
- All 6 reaction triggers: disguise, suspicious_sound, visible_casting,
  lighting, theft, hostile_act
- Disguise Self (witness Investigation vs Spell Save DC) vs Alter Self
  (witness Insight vs Deception/authored DC) and recognition caching
- Sorcerer exploration Subtle Spell toggle (suppresses visible_casting for V/S
  spells, never suppresses costly/consumed Material spells)
- All 7 reset rules: leave_location, short_rest, long_rest, elapsed_rounds,
  disguise_ended, flag_set, none
- WorldSnapshot save/reload persistence of reaction_state & authored_conditions
- Authored Drowned Mill and Hollowbeck reaction rules
- Opt-in ConditionMechanic (injured_shoulder) and NoisePenaltySpec mechanics
  while preserving Drowned Mill's inert defaults (F4/W1).
"""
from __future__ import annotations

import random

import pytest

from adventure.catalog import load_adventure
from adventure.ir import AdventureIR
from adventure.ir_contract import (
    ConditionMechanic,
    NoisePenaltySpec,
    NpcReactionRule,
    ReactionCheckSpec,
    ReactionConsequence,
    ReactionWitnessSpec,
    audit_executable_contract,
)
from adventure.loader import load_drowned_mill, validate_playable_ir
from adventure.validate import validate_structure
from adventure.world import WorldSession
from models import CharacterDraft, CharacterRecord, SpellSelection, WorldDoAction
from srd.character import finalize_character
from srd.spell_access import recommended


def _do(world: WorldSession, action_id: str):
    return world.apply(WorldDoAction(action_id=action_id)).world


def _view(world: WorldSession):
    return world.to_state().world


class _SeqRandom(random.Random):
    """Deterministic RNG yielding scripted randint rolls before falling back."""

    def __init__(self, rolls: list[int], seed: int = 7):
        super().__init__(seed)
        self._rolls = list(rolls)

    def __deepcopy__(self, memo):
        return _SeqRandom(list(self._rolls))

    def randint(self, a: int, b: int) -> int:
        if self._rolls:
            val = self._rolls.pop(0)
            return max(a, min(b, val))
        return super().randint(a, b)


def _record(
    char_id: str,
    name: str,
    class_id: str,
    *,
    level: int = 3,
    cantrips: list[str] | None = None,
    prepared: list[str] | None = None,
    spellbook: list[str] | None = None,
    subclass: str = "",
) -> CharacterRecord:
    draft = CharacterDraft(
        name=name,
        class_id=class_id,
        species_id="human",
        background_id="sage" if class_id in {"wizard", "sorcerer"} else "acolyte",
        divine_order="thaumaturge" if class_id == "cleric" else "",
        primal_order="magician" if class_id == "druid" else "",
    )
    rec = finalize_character(draft)
    rec.id = char_id
    rec.class_level = level
    rec.spell_selection_level = level
    if subclass:
        rec.subclass = subclass
    sel = rec.spell_selection or recommended(class_id, level, divine_order=rec.divine_order, primal_order=rec.primal_order)
    updates = {}
    if cantrips is not None:
        updates["cantrips"] = cantrips
    if prepared is not None:
        updates["prepared"] = prepared
    if spellbook is not None:
        updates["spellbook"] = spellbook
    if updates:
        sel = sel.model_copy(update=updates)
    rec.spell_selection = sel
    return rec


def _make_caster_party(
    *,
    sorcerer: bool = False,
    level: int = 3,
) -> list[CharacterRecord]:
    wiz = _record(
        "hero-wiz",
        "Lyra",
        "wizard",
        level=level,
        cantrips=["light", "fire_bolt", "mage_hand", "minor_illusion"],
        prepared=["disguise_self", "detect_magic", "magic_missile", "shield", "knock", "alter_self"],
        spellbook=["disguise_self", "detect_magic", "magic_missile", "shield", "knock", "alter_self", "continual_flame"],
    )
    clr = _record(
        "hero-clr",
        "Bram",
        "cleric",
        level=level,
        cantrips=["light", "thaumaturgy", "sacred_flame"],
        prepared=["cure_wounds", "healing_word", "bless", "find_traps"],
    )
    if not sorcerer:
        return [wiz, clr]
    sorc = _record(
        "hero-sorc",
        "Seren",
        "sorcerer",
        level=level,
        cantrips=["light", "fire_bolt", "minor_illusion", "prestidigitation"],
        prepared=["disguise_self", "detect_magic", "alter_self", "knock", "continual_flame"],
    )
    sorc.skills = sorted(set(sorc.skills) | {"deception", "persuasion"})
    sorc.metamagic_choices = ["subtle", "quickened"]
    return [sorc, wiz, clr]


# ------------------------------------------------------------------
# 1. IR contract, validation, and inert-default preservation
# ------------------------------------------------------------------


def test_drowned_mill_keeps_injured_shoulder_and_noise_penalty_stored_only():
    ir = load_drowned_mill()
    findings = audit_executable_contract(ir).findings
    assert not [f for f in findings if f.status == "unsupported"]
    stored = {(f.category, f.operation) for f in findings if f.status == "stored_only"}
    assert ("effect", "apply_condition:injured_shoulder") in stored
    assert ("terrain", "noise_penalty") in stored
    # Authored reactions audit as supported (5 rules on Mill).
    assert len(ir.reactions) == 5
    reaction_findings = [f for f in findings if f.category == "reaction"]
    assert len(reaction_findings) == 5
    assert all(f.status == "supported" for f in reaction_findings)


def test_reaction_validation_rejects_bad_witness_and_missing_text_ref():
    ir = load_drowned_mill().model_copy(deep=True)
    ir.reactions.append(
        NpcReactionRule(
            id="reaction.bad.witness",
            trigger="visible_casting",
            locations=["loc.mill_floor"],
            witnesses=[ReactionWitnessSpec(actor_id="actor.nonexistent")],
            check=ReactionCheckSpec(mode="automatic"),
            on_detected=ReactionConsequence(alert_level="wary", message_ref="mill.reaction.wren_casting"),
        )
    )
    errors = validate_structure(ir)
    assert any("actor.nonexistent" in e for e in errors)

    ir2 = load_drowned_mill().model_copy(deep=True)
    ir2.reactions.append(
        NpcReactionRule(
            id="reaction.bad.text",
            trigger="visible_casting",
            locations=["loc.mill_floor"],
            witnesses=[ReactionWitnessSpec(actor_id="actor.wren")],
            check=ReactionCheckSpec(mode="automatic"),
            on_detected=ReactionConsequence(alert_level="wary", message_ref="mill.reaction.does_not_exist"),
        )
    )
    with pytest.raises(ValueError, match="mill.reaction.does_not_exist"):
        validate_playable_ir(ir2)


def test_no_freeform_reactions_when_adventure_declares_none():
    ir = load_drowned_mill().model_copy(deep=True)
    ir.reactions = []
    world = WorldSession(ir, party=_make_caster_party(), rng=_SeqRandom([20, 20, 20]))
    _do(world, "spell-light:cast:hero-wiz")
    _do(world, "spell-disguise-self:prompt:hero-wiz")
    _do(world, "spell-disguise-self-cast:hero-wiz:villager")
    _do(world, "talk:actor.wren")
    assert _view(world).reactions == []


# ------------------------------------------------------------------
# 2. Disguise Self vs Alter Self, recognition cache, and resets
# ------------------------------------------------------------------


def test_disguise_self_investigation_vs_spell_dc_and_caching_and_reset():
    ir = load_drowned_mill()
    # First roll 19 + 1 = 20 >= Lyra's Spell Save DC (13) -> Wren spots disguise.
    world = WorldSession(ir, party=_make_caster_party(), rng=_SeqRandom([19, 1, 1]))
    _do(world, "spell-disguise-self:prompt:hero-wiz")
    _do(world, "spell-disguise-self-cast:hero-wiz:villager")
    # Casting on Mill Floor also triggers visible_casting; now talk to Wren for disguise check.
    view = _do(world, "talk:actor.wren")
    assert any("shadow doesn't sit right" in line for line in view.log_new)
    wren_rx = next(r for r in view.reactions if r.witness_id == "actor.wren")
    assert wren_rx.alert_level == "wary"

    # Talking again with the SAME active disguise uses the cached check (no duplicate spotted line).
    _do(world, "dialogue:opt.leave")
    view2 = _do(world, "talk:actor.wren")
    assert not any("shadow doesn't sit right" in line for line in view2.log_new)

    # Dismissing Disguise Self triggers reset: disguise_ended -> clears cache & alert for that rule!
    _do(world, "dialogue:opt.leave")
    _do(world, "spell-disguise-self:dismiss:hero-wiz")
    # Travel to loft and back so visible_casting (reset: leave_location) also resets.
    _do(world, "travel:loc.loft")
    _do(world, "travel:loc.mill_floor")
    assert _view(world).reactions == []

    # Recast with a low witness roll (2 + 1 = 3 < 13) -> disguise holds!
    world.rng = _SeqRandom([2])
    _do(world, "spell-disguise-self:prompt:hero-wiz")
    _do(world, "spell-disguise-self-cast:hero-wiz:villager")
    view3 = _do(world, "talk:actor.wren")
    assert any("without recognizing anything amiss" in line for line in view3.log_new)


def test_alter_self_uses_insight_vs_deception_and_persists_through_snapshot():
    ir = load_drowned_mill()
    # Witness Insight roll 20 + 2 = 22 vs Deception roll 2 + 5 = 7 -> spotted!
    world = WorldSession(ir, party=_make_caster_party(sorcerer=True), rng=_SeqRandom([20, 2]))
    _do(world, "spell-alter-self:prompt:hero-sorc")
    _do(world, "spell-alter-self-cast:hero-sorc:villager")
    view = _do(world, "talk:actor.wren")
    assert any("shadow doesn't sit right" in line for line in view.log_new)
    assert any(r.witness_id == "actor.wren" for r in view.reactions)

    # Save & restore via WorldSnapshot preserves reaction_state verbatim.
    snap = world.snapshot()
    assert snap.reaction_state
    restored = WorldSession(ir, snapshot=snap, party=_make_caster_party(sorcerer=True))
    assert any(r.witness_id == "actor.wren" for r in _view(restored).reactions)
    # Cached recognition persists across reload (no re-roll on repeat talk).
    _do(restored, "dialogue:opt.leave")
    view_after = _do(restored, "talk:actor.wren")
    assert not any("shadow doesn't sit right" in line for line in view_after.log_new)


# ------------------------------------------------------------------
# 3. Visible casting & Sorcerer exploration Subtle Spell toggle
# ------------------------------------------------------------------


def test_subtle_spell_suppresses_vs_visible_casting_but_not_costly_material():
    ir = load_drowned_mill()
    party = _make_caster_party(sorcerer=True)
    world = WorldSession(ir, party=party, rng=_SeqRandom([10, 10]))
    world.currency = 600  # 600 sp = 60 gp in Drowned Mill for Continual Flame ruby dust.

    # Ready Subtle Spell (does not spend SP until spell is cast).
    actions = {a.id for a in _view(world).actions}
    assert "spell-subtle:ready:hero-sorc" in actions
    sp_before = world._resource_units()["hero-sorc"].feature_uses["sorcery_points"]
    _do(world, "spell-subtle:ready:hero-sorc")
    assert world._resource_units()["hero-sorc"].feature_uses["sorcery_points"] == sp_before

    # Cast Light (V, M non-costly firefly/moss -> suppressed by Subtle Spell!).
    view = _do(world, "spell-light:cast:hero-sorc")
    assert world._resource_units()["hero-sorc"].feature_uses["sorcery_points"] == sp_before - 1
    assert any("Subtle Spell conceals" in line for line in view.log_new)
    assert not any("hedge-magic" in line for line in view.log_new)
    assert view.reactions == []

    # Now ready Subtle Spell again and cast Continual Flame (50 gp ruby dust -> costly M -> NOT suppressed!).
    _do(world, "spell-subtle:ready:hero-sorc")
    view2 = _do(world, "spell-continual-flame:cast:hero-sorc")
    assert any("hedge-magic" in line for line in view2.log_new)
    assert any(r.witness_id == "actor.wren" and r.alert_level == "wary" for r in view2.reactions)

    # Leaving loc.mill_floor resets Wren's visible_casting (reset: leave_location).
    _do(world, "travel:loc.loft")
    _do(world, "travel:loc.mill_floor")
    assert _view(world).reactions == []


# ------------------------------------------------------------------
# 4. Hostile act (flag_set reset), suspicious sound, lighting, theft
# ------------------------------------------------------------------


def test_wren_hostile_act_and_flag_set_reset_on_feeding():
    ir = load_drowned_mill()
    world = WorldSession(ir, party=_make_caster_party(), rng=_SeqRandom([10]))
    world.inventory["item.rations"] = 1
    world.item_types["item.rations"] = "food"
    world.item_names["item.rations"] = "Rations"

    _do(world, "talk:actor.wren")
    view = _do(world, "dialogue:opt.threaten")
    assert any("Bring food if you want my voice back" in line for line in view.log_new)
    wren_rx = next(r for r in view.reactions if r.witness_id == "actor.wren")
    assert wren_rx.alert_level == "alerted"

    # Reopening via offering food sets flag.wren_fed -> resets reaction.mill.wren_hostile!
    # We are already in node.wren_shuts_down which offers opt.offer_food directly.
    _do(world, "dialogue:opt.offer_food")
    assert _view(world).reactions == []


def test_mill_suspicious_sound_alerts_kessel_and_lighting_alerts_bandits_after_sluice_open():
    ir = load_drowned_mill()
    world = WorldSession(ir, party=_make_caster_party(), rng=_SeqRandom([10, 10]))
    # Move to Sluice Gate with dogs cleared.
    world.cleared_encounters.add("encounter.dogs")
    world.location_id = "loc.sluice_gate"

    # Before flag.sluice_open: lighting does NOT alert bandits (requires flag.sluice_open).
    _do(world, "spell-light:cast:hero-wiz")
    assert "encounter.bandits" not in world.reaction_state.get("alerted_encounters", [])

    # After flag.sluice_open: casting Light / lighting alerts bandits!
    world.flags.add("flag.sluice_open")
    _do(world, "spell-light:end:hero-wiz")
    view_light = _do(world, "spell-light:cast:hero-wiz")
    assert any("low voices cut off" in line.lower() for line in view_light.log_new)
    assert "encounter.bandits" in world.reaction_state.get("alerted_encounters", [])

    # Suspicious sound (Thaumaturgy) at Sluice Gate alerts Kessel!
    view_sound = _do(world, "spell-thaumaturgy:voice:hero-clr")
    assert any("Kessel is alert" in line for line in view_sound.log_new)
    assert "encounter.kessel" in world.reaction_state.get("alerted_encounters", [])


def test_hollowbeck_theft_refuses_dialogue_until_long_rest_and_pen_guard_sound():
    ir = load_adventure("hollowbeck").model_copy(deep=True)
    smithy = next(loc for loc in ir.locations if loc.id == "loc.smithy")
    if "item.crowbar" not in smithy.contains:
        smithy.contains.append("item.crowbar")
    # High witness Perception roll (20 + 2 = 22) vs low Stealth roll (1 + 2 = 3) -> Hallam catches theft!
    world = WorldSession(ir, party=_make_caster_party(), rng=_SeqRandom([20, 1]))
    world.location_id = "loc.smithy"
    world.ground.setdefault("loc.smithy", set()).add("item.crowbar")
    view = _do(world, "take:item.crowbar")
    assert any("hands off my bench" in line.lower() for line in view.log_new)
    hallam_rx = next(r for r in view.reactions if r.witness_id == "actor.hallam")
    assert hallam_rx.alert_level == "alerted"
    assert hallam_rx.refused_dialogue is True
    # Dialogue action with Hallam is refused while alerted!
    talk_action = next(a for a in view.actions if a.id == "talk:actor.hallam")
    assert talk_action.enabled is False
    with pytest.raises(ValueError, match="Action is not available|refuses to speak"):
        _do(world, "talk:actor.hallam")

    # Taking a Long Rest clears Hallam's theft refusal (reset: long_rest)!
    world._reaction_reset_on("long_rest")
    assert _view(world).reactions == []
    talk_after = next(a for a in _view(world).actions if a.id == "talk:actor.hallam")
    assert talk_after.enabled is True

    # Mine M4 loud sound alerts encounter.pen_guard and sets flag.alarm_raised!
    world.location_id = "loc.m4"
    view_m4 = _do(world, "spell-thaumaturgy:voice:hero-clr")
    assert "flag.alarm_raised" in world.flags
    assert "encounter.pen_guard" in world.reaction_state.get("alerted_encounters", [])
    assert any("iron clanks by the prisoner pen" in line.lower() for line in view_m4.log_new)


def test_short_rest_and_elapsed_rounds_reset_rules():
    ir = load_drowned_mill().model_copy(deep=True)
    ir.reactions = [
        NpcReactionRule(
            id="reaction.test.short_rest",
            trigger="visible_casting",
            locations=["loc.mill_floor"],
            witnesses=[ReactionWitnessSpec(actor_id="actor.wren")],
            check=ReactionCheckSpec(mode="automatic"),
            on_detected=ReactionConsequence(alert_level="wary", message_ref="mill.reaction.wren_casting"),
            persistence="until_reset",
            reset="short_rest",
        ),
        NpcReactionRule(
            id="reaction.test.timed",
            trigger="lighting",
            locations=["loc.mill_floor"],
            witnesses=[ReactionWitnessSpec(encounter_id="encounter.dogs", locations=["loc.mill_floor"])],
            check=ReactionCheckSpec(mode="automatic"),
            on_detected=ReactionConsequence(alert_level="alerted", message_ref="mill.reaction.bandits_light"),
            persistence="until_reset",
            reset="elapsed_rounds",
            reset_rounds=10,
        ),
    ]
    world = WorldSession(ir, party=_make_caster_party(), rng=_SeqRandom([10]))
    _do(world, "spell-light:cast:hero-wiz")
    assert len(_view(world).reactions) == 2

    # Advancing 10 rounds expires the elapsed_rounds rule, keeping the short_rest rule.
    world._elapse(10)
    ids = {r.witness_id for r in _view(world).reactions}
    assert ids == {"actor.wren"}

    # Short rest clears the short_rest rule.
    world._reaction_reset_on("short_rest")
    assert _view(world).reactions == []


# ------------------------------------------------------------------
# 5. Opt-in ConditionMechanic & NoisePenaltySpec
# ------------------------------------------------------------------


def test_opt_in_condition_mechanic_and_noise_penalty_spec():
    ir = load_drowned_mill().model_copy(deep=True)
    # Opt in to concrete mechanics on this copy (Drowned Mill itself stays inert!).
    ir.condition_mechanics = [
        ConditionMechanic(
            id="injured_shoulder",
            label="Injured Shoulder",
            disadvantage_abilities=["strength"],
            attack_disadvantage_abilities=["strength"],
            clears_on=["short_rest", "magical_healing"],
            duration_rounds=600,
        )
    ]
    bandits = next(e for e in ir.encounters if e.id == "encounter.bandits")
    bandits.terrain.noise_penalty_spec = NoisePenaltySpec(
        perception_hearing_disadvantage=True,
        stealth_advantage=True,
        suppresses_suspicious_sounds=True,
        description="Rushing water drowns out footsteps and masks loud noises.",
    )
    # Add a suspicious_sound rule in loc.undercroft to verify masking.
    ir.reactions.append(
        NpcReactionRule(
            id="reaction.test.masked_sound",
            trigger="suspicious_sound",
            locations=["loc.undercroft"],
            witnesses=[ReactionWitnessSpec(encounter_id="encounter.bandits", locations=["loc.undercroft"], requires_sight=False, requires_hearing=True)],
            check=ReactionCheckSpec(mode="automatic"),
            on_detected=ReactionConsequence(alert_level="alerted", message_ref="mill.reaction.kessel_noise"),
        )
    )
    # Contract audits both as supported!
    findings = audit_executable_contract(ir).findings
    assert any(f.category == "condition_mechanic" and f.status == "supported" for f in findings)
    assert any(f.operation == "noise_penalty_spec" and f.status == "supported" for f in findings)

    world = WorldSession(ir, party=_make_caster_party(), rng=_SeqRandom([10, 10]))
    world._record_authored_condition("injured_shoulder")
    assert world._authored_condition_disadvantage(ability="strength")[0] is True
    assert world._authored_condition_disadvantage(skill="athletics")[0] is True
    assert world._authored_condition_disadvantage(ability="dexterity")[0] is False

    # Entering combat copies authored_attack_disadvantage onto party units!
    world.location_id = "loc.grain_store"
    world._start_combat(next(e for e in ir.encounters if e.id == "encounter.dogs"))
    assert world.game is not None
    wiz_arena = world.game.units["hero-wiz"]
    assert wiz_arena.spell_modifiers.get("authored_attack_disadvantage") == {
        "abilities": ["strength"],
        "sources": ["injured_shoulder"],
    }

    # Reset back to explore and verify clearing on magical_healing!
    world.mode = "explore"
    world.game.clear_arena()
    world._clear_authored_conditions_on("magical_healing")
    assert "injured_shoulder" not in world.party_conditions
    assert world._authored_condition_disadvantage(ability="strength")[0] is False

    # Re-apply and verify duration expiry via _elapse!
    world._record_authored_condition("injured_shoulder")
    world._elapse(600)
    assert "injured_shoulder" not in world.party_conditions

    # NoisePenaltySpec masks suspicious_sound in loc.undercroft!
    world.location_id = "loc.undercroft"
    assert world._authored_noise_spec("loc.undercroft") is not None
    assert "Rushing water drowns out footsteps" in _view(world).description
    view = _do(world, "spell-thaumaturgy:voice:hero-clr")
    assert not any("Kessel is alert" in line for line in view.log_new)
    assert "encounter.bandits" not in world.reaction_state.get("alerted_encounters", [])
