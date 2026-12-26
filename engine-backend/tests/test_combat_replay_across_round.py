"""Regression tests for B2: combat optional-check replay and preview across round wraps.

Rules citations (rules/SRD_CC_v5.2.pdf; see NOTICE):
- Paladin → Oath of Devotion → Level 3: Sacred Weapon (choice of Radiant or normal
  weapon damage type occurs on hit, never during read-only target preview).
- Bard → College of Lore → Level 3: Cutting Words (Reaction on a creature's attack
  roll, ability check, or damage roll).
- Initiative / Rounds (Combat, rules/SRD_CC_v5.2.pdf): round wrap advances elapsed
  time once per committed round; speculative `@optional_checks` rollbacks unwind
  uncommitted wrap observations and replay against the pre-wrap baseline and RNG.
"""
from __future__ import annotations

import random

import pytest

import campaign_packages
from adventure import district_state as d
from adventure.district import DistrictSession
from combat_preview import weapon_target_preview
from models import (
    AttackAction,
    CharacterDraft,
    ConfirmDeploymentAction,
    DecideAction,
    EndTurnAction,
    InitiativeOrderAction,
    MoveAction,
    SelectAction,
    SettleCombatAction,
    SettleMoveAction,
    Vec2,
    Vec3,
)
from srd.character import finalize_character, unit_from_character
from srd.magic_initiate import owned_spell_ids
from srd.spell_access import recommended
from tactical_checks import _checks
import undercastle_l2_support as driver


_XP = {1: 0, 2: 300, 3: 900, 4: 2700, 5: 6500}


def _hero_party(specs: list[tuple[str, str, str, str, str | None, str | None]], *, level: int = 4) -> d.Party:
    records, units = {}, {}
    for class_id, name, species_id, background_id, subclass, lineage in specs:
        who = f"hero-{class_id}"
        rec = finalize_character(
            CharacterDraft(
                name=name,
                species_id=species_id,
                lineage=lineage,
                background_id=background_id,
                class_id=class_id,
            ),
            character_id=who,
        )
        rec.class_level = level
        rec.xp = _XP[level]
        rec.subclass = subclass if level >= 3 else None
        rec.hp = rec.hp_max = (10 * level + 10) if class_id in ("fighter", "paladin", "barbarian") else (8 * level + 8)
        rec.gold_gp = 200 if class_id == "fighter" else 0
        if class_id in ("cleric", "sorcerer", "paladin", "bard"):
            probe = unit_from_character(rec, (0, 0), "N", unit_id=who)
            picked = recommended(
                class_id,
                level=level,
                divine_order=rec.divine_order,
                primal_order=rec.primal_order,
                excluded_spells=owned_spell_ids(probe),
            )
            rec.spell_selection = picked
            rec.spell_selection_level = level
        records[who] = rec
        units[who] = unit_from_character(rec, (0, 0), "N", unit_id=who)
        units[who].hp = units[who].hp_max = rec.hp_max
    return d.Party(records=records, units=units, currency_gp=200, xp_remainder=0)


def _hall_combat_session(specs, *, seed: int = 36, level: int = 4) -> DistrictSession:
    ir, catalog, bindings, _ = campaign_packages.package()
    party = _hero_party(specs, level=level)
    s = DistrictSession(
        ir,
        party,
        catalog=catalog,
        bindings=bindings,
        districts=campaign_packages.registered_districts(),
        rng=random.Random(7),
    )
    driver.level_one(s)
    driver.talk(s, "actor.bmu.ilvaren")
    driver.act(s, "action.bmu2.ask_seal")
    driver.act(s, "action.bmu2.accept_commission")
    driver.descend(s, "hall")
    assert s.state.location == "loc.bmu2.hall"
    s._work.rng.seed(seed)
    s.execute("action.bmu2.attack_hall", confirmed=True, expected_revision=s.state.revision)
    return s


_AUTOPLAY_PARTY = [
    ("cleric", "Mira", "elf", "acolyte", "life_domain", "high_elf"),
    ("fighter", "Tobren", "dwarf", "soldier", "champion", None),
    ("paladin", "Ysolde", "human", "soldier", "devotion", None),
    ("barbarian", "Garrick", "orc", "soldier", "berserker", None),
]

_LORE_BARD_PARTY = [
    ("fighter", "Tobren", "dwarf", "soldier", "champion", None),
    ("bard", "Lira", "human", "sage", "college_of_lore", None),
]


def test_weapon_target_preview_is_pure_for_sacred_weapon_inside_optional_checks():
    """Sacred Weapon damage choice (Oath of Devotion, rules/SRD_CC_v5.2.pdf) must never
    raise AwaitCheck during read-only combat_preview.weapon_target_preview()."""
    s = _hall_combat_session(_AUTOPLAY_PARTY, seed=36)
    s.combat(ConfirmDeploymentAction(), expected_revision=s.state.revision)
    game = s._work.game
    if game.initiative_ties:
        s.combat(InitiativeOrderAction(unit_ids=list(game.initiative_ties[0])), expected_revision=s.state.revision)
        game = s._work.game
    paladin = game.units["hero-paladin"]
    zombie = game.units["actor.bmu2.zombie_1"]
    paladin.sacred_weapon = {"weapon": paladin.attack_name, "weapon_id": paladin.equipped_weapon_id}
    paladin.timed_conditions["sacred_weapon"] = 100
    zombie.position = Vec3(x=paladin.position.x, y=paladin.position.y - 1, z=0)

    token = _checks.set({"host": game, "answers": [], "index": 0})
    try:
        preview = weapon_target_preview(game, paladin, zombie)
    finally:
        _checks.reset(token)
    assert preview.unit_id == zombie.id
    assert preview.damage_type == "radiant"


def test_sacred_weapon_move_settle_does_not_crash_in_hall():
    """Moving a Devotion Paladin with Sacred Weapon into melee reach must settle cleanly
    without weapon_target_preview() raising AwaitCheck inside SettleMoveAction."""
    s = _hall_combat_session(_AUTOPLAY_PARTY, seed=36)
    s.combat(ConfirmDeploymentAction(), expected_revision=s.state.revision)
    if s._work.game.initiative_ties:
        s.combat(
            InitiativeOrderAction(unit_ids=list(s._work.game.initiative_ties[0])),
            expected_revision=s.state.revision,
        )

    game = s._work.game
    paladin = game.units["hero-paladin"]
    zombie = game.units["actor.bmu2.zombie_4"]
    paladin.sacred_weapon = {"weapon": paladin.attack_name, "weapon_id": paladin.equipped_weapon_id}
    paladin.timed_conditions["sacred_weapon"] = 99
    for uid, u in game.units.items():
        if uid not in {"hero-paladin", "actor.bmu2.zombie_4", "hero-fighter", "hero-cleric", "hero-barbarian"}:
            u.hp = 0
            u.dead = True
    game.initiative_order = ["hero-paladin", "actor.bmu2.zombie_4"]
    game.initiative_index = 0
    game.round_number = 1
    game.active_unit_id = "hero-paladin"
    game.selected_unit_id = "hero-paladin"
    game.active_side = "player"
    game._pending = None
    game._playback_queue = []
    game.pending_decision = None
    game._decision_queue = []
    paladin.position = Vec3(x=6, y=9, z=0)
    zombie.position = Vec3(x=6, y=6, z=0)
    paladin.movement_remaining = 6.0
    paladin.action_available = True
    game._recompute_reachable(paladin)

    s.combat(MoveAction(unit_id="hero-paladin", target=Vec2(x=6, y=7)), expected_revision=s.state.revision)
    assert s._work.game._pending is not None
    s.combat(SettleMoveAction(), expected_revision=s.state.revision)
    assert s._work.game.pending_decision is None
    assert s._work.game.units["hero-paladin"].position == Vec3(x=6, y=7, z=0)


def test_hall_of_oaths_sacred_weapon_enemy_round_wrap_does_not_hang():
    """Reproduces the Hall of oaths hang (loc.bmu2.hall, action.bmu2.attack_hall):
    Settling the last enemy's turn of Round 1 into a Sacred Weapon Paladin's
    Round 2 turn must advance cleanly instead of failing every confirmation with
    native_elapsed_actual_same_interval_combat_replay_required.
    """
    s = _hall_combat_session(_AUTOPLAY_PARTY, seed=36)
    s.combat(ConfirmDeploymentAction(), expected_revision=s.state.revision)
    if s._work.game.initiative_ties:
        s.combat(
            InitiativeOrderAction(unit_ids=list(s._work.game.initiative_ties[0])),
            expected_revision=s.state.revision,
        )

    game = s._work.game
    paladin = game.units["hero-paladin"]
    zombie = game.units["actor.bmu2.zombie_4"]
    paladin.sacred_weapon = {"weapon": paladin.attack_name, "weapon_id": paladin.equipped_weapon_id}
    paladin.timed_conditions["sacred_weapon"] = 99
    for uid, u in game.units.items():
        if uid not in {"hero-paladin", "actor.bmu2.zombie_4", "hero-fighter", "hero-cleric", "hero-barbarian"}:
            u.hp = 0
            u.dead = True
    game.initiative_order = ["hero-paladin", "actor.bmu2.zombie_4"]
    game.initiative_index = 0
    game.round_number = 1
    game.active_unit_id = "hero-paladin"
    game.selected_unit_id = "hero-paladin"
    game.active_side = "player"
    game._pending = None
    game._playback_queue = []
    game.pending_decision = None
    game._decision_queue = []
    paladin.position = Vec3(x=6, y=7, z=0)
    zombie.position = Vec3(x=6, y=6, z=0)
    paladin.action_available = True

    clock_before = s.state.elapsed_rounds
    s.combat(EndTurnAction(), expected_revision=s.state.revision)
    for _ in range(10):
        g = s._work.game
        if g.round_number == 2 and g.active_unit_id == "hero-paladin":
            break
        if g._pending is not None:
            act = SettleMoveAction() if g._pending.kind == "move" else SettleCombatAction()
            s.combat(act, expected_revision=s.state.revision)
        elif g.pending_decision is not None:
            s.combat(
                DecideAction(decision_id=g.pending_decision.id, option_id=g.pending_decision.options[-1].id),
                expected_revision=s.state.revision,
            )
        else:
            break

    assert s.state.mode == "combat"
    assert s._work.game.round_number == 2
    assert s._work.game.active_unit_id == "hero-paladin"
    assert s._work.game.pending_decision is None
    assert s.state.elapsed_rounds == clock_before + 1

    # Actual hit still prompts Sacred Weapon damage (Oath of Devotion, rules/SRD_CC_v5.2.pdf).
    s._work.rng.seed(1)
    s._work.game.units["actor.bmu2.zombie_4"].armor_class = 5
    s.combat(
        AttackAction(unit_id="hero-paladin", target_id="actor.bmu2.zombie_4"),
        expected_revision=s.state.revision,
    )
    if s._work.game.pending_decision is not None and s._work.game.pending_decision.label == "Sacred Weapon":
        s.combat(
            DecideAction(decision_id=s._work.game.pending_decision.id, option_id="skip"),
            expected_revision=s.state.revision,
        )
    assert s._work.game.pending_decision is not None
    assert s._work.game.pending_decision.label == "Sacred Weapon damage"
    s.combat(
        DecideAction(decision_id=s._work.game.pending_decision.id, option_id="radiant"),
        expected_revision=s.state.revision,
    )
    assert s._work.game.pending_decision is None


def test_genuine_cutting_words_reaction_across_round_wrap_replays_cleanly_in_hall():
    """A genuine SRD 5.2 Reaction AwaitCheck (Cutting Words, Bard → College of Lore,
    rules/SRD_CC_v5.2.pdf) triggered on an enemy's attack immediately after an
    initiative round wrap must suspend cleanly and replay across the round wrap once."""
    s = _hall_combat_session(_LORE_BARD_PARTY, seed=11, level=4)
    s.combat(ConfirmDeploymentAction(), expected_revision=s.state.revision)
    if s._work.game.initiative_ties:
        s.combat(
            InitiativeOrderAction(unit_ids=list(s._work.game.initiative_ties[0])),
            expected_revision=s.state.revision,
        )

    game = s._work.game
    fighter = game.units["hero-fighter"]
    bard = game.units["hero-bard"]
    skeleton = game.units["actor.bmu2.skeleton_1"]
    for uid, u in game.units.items():
        if uid not in {"hero-fighter", "hero-bard", "actor.bmu2.skeleton_1"}:
            u.hp = 0
            u.dead = True
    # Put skeleton_1 at index 0 (first in Round 2) and hero-fighter at index 1 (last in Round 1).
    game.initiative_order = ["actor.bmu2.skeleton_1", "hero-fighter", "hero-bard"]
    game.initiative_index = 2
    game.round_number = 1
    game.active_unit_id = "hero-bard"
    game.selected_unit_id = "hero-bard"
    game.active_side = "player"
    game._pending = None
    game._playback_queue = []
    game.pending_decision = None
    game._decision_queue = []
    # Place fighter adjacent to skeleton_1, bard within 60 ft with LOS and Cutting Words ready.
    skeleton.position = Vec3(x=6, y=5, z=0)
    fighter.position = Vec3(x=6, y=6, z=0)
    fighter.armor_class = 10  # Ensure skeleton_1 hits so Cutting Words triggers.
    bard.position = Vec3(x=7, y=7, z=0)
    bard.reaction_available = True
    bard.feature_uses["bardic"] = 3

    # Pick a seed where skeleton_1 rolls a non-critical hit against AC 10.
    chosen_seed = None
    for probe_seed in range(1, 50):
        rng_probe = random.Random(probe_seed)
        roll = rng_probe.randint(1, 20)
        if 6 <= roll <= 19:
            chosen_seed = probe_seed
            break
    assert chosen_seed is not None
    s._work.rng.seed(chosen_seed)
    clock_before = s.state.elapsed_rounds
    bardic_before = bard.feature_uses["bardic"]

    # Ending bard's Round 1 turn wraps Round 1 -> Round 2 and starts skeleton_1's attack,
    # triggering Cutting Words (AwaitCheck) AFTER native_combat_round_wrap() ran!
    s.combat(EndTurnAction(), expected_revision=s.state.revision)
    assert s._work.game.pending_decision is not None
    assert s._work.game.pending_decision.label == "Cutting Words"
    # Pre-wrap state is cleanly preserved while waiting for the reaction choice.
    assert s._work.game.round_number == 1
    assert s.state.elapsed_rounds == clock_before

    # Answering Use replays cleanly across Round 1 -> Round 2 and debits exactly 1 round.
    s.combat(
        DecideAction(decision_id=s._work.game.pending_decision.id, option_id="use"),
        expected_revision=s.state.revision,
    )
    assert s._work.game.round_number == 2
    assert s.state.elapsed_rounds == clock_before + 1
    assert s._work.game.units["hero-bard"].feature_uses["bardic"] == bardic_before - 1
    assert not s._work.game.units["hero-bard"].reaction_available


def test_measured_two_room_round_wrap_await_rolls_back_foreign_room_and_ticks_once():
    """In a two-room measured botanical session, an AwaitCheck after a round wrap
    (Death Saving Throw + Bardic Inspiration, rules/SRD_CC_v5.2.pdf pp. 17-18) must
    roll back the foreign native room's uncommitted tick and tick it exactly once on replay."""
    from test_bm29_native_scene_elapsed import combat_step, source_session, start_combat

    session = source_session(two_rooms=True, combat_routes=True)
    session.travel(session.program.routes[0].id, expected_revision=session.state.revision)
    session.travel(session.program.routes[0].id, expected_revision=session.state.revision)
    assert len(session.state.native_scene_receipts) == 2
    foreign_loc = next(loc for loc in session.state.native_scene_receipts if loc != session.state.location)
    # Give a foreign native unit a timed condition (5 rounds left) so we can count exact ticks.
    foreign_receipt = session._work.state.native_scene_receipts[foreign_loc]
    foreign_unit_id = foreign_receipt.units[0].id
    foreign_receipt.units[0].timed_conditions["dodge"] = 5
    foreign_receipt.units[0].reaction_available = False

    start_combat(session)
    combat_step(session, ConfirmDeploymentAction())
    if session._work.game.initiative_ties:
        combat_step(session, InitiativeOrderAction(unit_ids=list(session._work.game.initiative_ties[0])))

    game = session._work.game
    fighter = game.units["fighter"]
    rogue = game.units["rogue"]
    fighter.hp = 0
    if "unconscious" not in fighter.conditions:
        fighter.conditions.append("unconscious")
    if "bardic_inspiration" not in fighter.conditions:
        fighter.conditions.append("bardic_inspiration")
    fighter.spell_modifiers["bardic_meta"] = {"die": 6}
    fighter.death_successes = 0
    fighter.death_failures = 0
    fighter.stable = False

    game.initiative_order = ["fighter", "rogue"]
    game.initiative_index = 1
    game.round_number = 1
    game.active_unit_id = "rogue"
    game.selected_unit_id = "rogue"
    game.active_side = "player"
    game._pending = None
    game._playback_queue = []
    game.pending_decision = None
    game._decision_queue = []

    # Pick a seed where fighter's Round 2 Death Saving Throw rolls 2..9 (fails and offers Inspiration).
    chosen_seed = None
    for probe_seed in range(1, 50):
        if 2 <= random.Random(probe_seed).randint(1, 20) <= 9:
            chosen_seed = probe_seed
            break
    assert chosen_seed is not None
    session._work.rng.seed(chosen_seed)
    clock_before = session.state.elapsed_rounds

    # End Round 1 -> wraps to Round 2 -> ticks foreign room -> fighter fails death save -> Bardic Inspiration AwaitCheck!
    combat_step(session, EndTurnAction())
    assert session._work.game.pending_decision is not None
    assert session._work.game.pending_decision.label == "Bardic Inspiration"
    assert session._work.game.round_number == 1
    assert session.state.elapsed_rounds == clock_before
    # Foreign room was rolled back to its exact pre-wrap state!
    foreign_after_pause = session.state.native_scene_receipts[foreign_loc].units[0]
    assert foreign_after_pause.id == foreign_unit_id
    assert foreign_after_pause.timed_conditions["dodge"] == 5
    assert foreign_after_pause.reaction_available is False

    # Confirm Bardic Inspiration -> replays across Round 1 -> Round 2 -> ticks foreign room EXACTLY ONCE.
    combat_step(
        session,
        DecideAction(decision_id=session._work.game.pending_decision.id, option_id="use"),
    )
    assert session._work.game.round_number == 2
    assert session.state.elapsed_rounds == clock_before + 1
    assert "bardic_inspiration" not in session._work.game.units["fighter"].conditions
    foreign_after_replay = session.state.native_scene_receipts[foreign_loc].units[0]
    assert foreign_after_replay.timed_conditions["dodge"] == 4
    assert foreign_after_replay.reaction_available is True


def test_unexpected_exception_after_round_wrap_preserves_original_error(monkeypatch):
    """If an unexpected exception occurs after an initiative round wrap inside @optional_checks,
    rolling back must preserve the original error instead of masking it with
    native_elapsed_actual_same_interval_combat_replay_required."""
    from game import GameSession
    from test_bm29_native_scene_elapsed import combat_step, source_session, start_combat

    session = source_session(two_rooms=True, combat_routes=True)
    start_combat(session)
    combat_step(session, ConfirmDeploymentAction())
    if session._work.game.initiative_ties:
        combat_step(session, InitiativeOrderAction(unit_ids=list(session._work.game.initiative_ties[0])))

    game = session._work.game
    game.initiative_order = ["fighter", "rogue"]
    game.initiative_index = 1
    game.round_number = 1
    game.active_unit_id = "rogue"
    game.selected_unit_id = "rogue"
    game.active_side = "player"
    game._pending = None
    game._playback_queue = []
    game.pending_decision = None
    game._decision_queue = []

    orig_start = GameSession._start_individual_turn

    def boom_in_round_two(self_game, unit):
        if self_game.round_number >= 2:
            raise RuntimeError("diagnostic_post_wrap_failure")
        return orig_start(self_game, unit)

    monkeypatch.setattr(GameSession, "_start_individual_turn", boom_in_round_two)
    before_state = session.state
    before_rng = session.rng_state()
    with pytest.raises(RuntimeError, match="diagnostic_post_wrap_failure"):
        combat_step(session, EndTurnAction())
    assert session.state == before_state
    assert session.rng_state() == before_rng


def test_rebind_native_combat_still_rejects_debited_or_corrupted_wrap_state(monkeypatch):
    """Fail-closed guard: unwinding uncommitted wrap observations never admits a
    debited, completed, or interval-mismatched combat replay."""
    import game_botanical_scene_elapsed as elapsed
    from test_bm29_native_scene_elapsed import combat_step, source_session, start_combat

    session = source_session(two_rooms=True, combat_routes=True)
    start_combat(session)
    combat_step(session, ConfirmDeploymentAction())
    if session._work.game.initiative_ties:
        combat_step(session, InitiativeOrderAction(unit_ids=list(session._work.game.initiative_ties[0])))

    orig_rebind = elapsed.rebind_native_combat_after_revival_restore

    def tampered_rebind(game, receipt):
        owner = elapsed._ACTIVE.get()
        assert owner is not None
        owner.combat_observed = 1
        owner.combat_rounds = [99]  # Does not match expected wrapped round sequence.
        owner.interval = (owner.clock, owner.clock + 1)
        return orig_rebind(game, receipt)

    monkeypatch.setattr(elapsed, "rebind_native_combat_after_revival_restore", tampered_rebind)
    from models import SearchAction

    game = session._work.game
    fighter = game.units["fighter"]
    fighter.feature_uses["second_wind"] = 1
    enemy = next(u for u in game.units.values() if u.controller == "ai" and not u.dead)
    enemy.conditions.append("hidden")
    enemy.stealth_dc = 100
    game.initiative_order = ["fighter", enemy.id]
    game.initiative_index = 0
    game.active_unit_id = "fighter"
    game.selected_unit_id = "fighter"
    game.active_side = "player"
    fighter.action_available = True

    before = session.state
    with pytest.raises(ValueError, match="native_elapsed_actual_same_interval_combat_replay_required"):
        combat_step(session, SearchAction(unit_id="fighter"))
    assert session.state == before
