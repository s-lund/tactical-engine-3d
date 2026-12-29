"""Regression tests for the regional combat and state faults fixed on 28 December 2026.

Root causes: learnings/2026-12-28-regional-server-fixes.md. The sweep over every regional
battle is in `test_regional_encounter_sweep.py`; this file holds the single mechanisms.

Rules, all rules/SRD_CC_v5.2.pdf: Animals -> Swarm of Venomous Snakes (p. 359); Monsters ->
Ghost (p. 285), Weretiger (p. 336); Playing the Game -> Underwater Combat (p. 16); Magic
Items A-Z -> Weapon, +1, +2, or +3 (p. 250). See repo-root NOTICE.
"""
from __future__ import annotations

from pathlib import Path
import random

import pytest

from campaign_arcs import retreat_active_arc_combat
from campaign_player import project
from combat_preview import weapon_target_preview
from game_monsters import block_for
from models import AreaEffect, AttackAction, CastAction, EndTurnAction, Unit, Vec2, Vec3
from regional_fix_helpers import assert_saves_and_loads, enter, launch, let_foes_act, win
from srd.abilities import ABILITIES
from srd.dice import Dice, ScriptedRng
from srd.regional_preps import BOG_WADERS, WEAPON_DAMAGE_EDGES
from test_c1_sorcerer_paladin_ranger import arena, decide, settle
from test_raven_integrated_api_and_combat import _confirm_and_clear_pending
from test_regional_downed_recovery import _send_arc


def _foes(game, kind: str = "") -> list[Unit]:
    return [u for u in game.units.values() if u.controller == "ai" and (not kind or kind in u.id or kind in u.stat_block)]


# ------------------------------------------------------------------ Priority 0


def test_bloodied_snake_swarms_bite_for_several_rounds(tmp_path: Path) -> None:
    session = enter(tmp_path, "greywoods_shire", seed=302)
    game = launch(session, "greywoods_shire", "encounter.bmgw.0302_rednut_snakes")
    swarms = _foes(game, "swarm")
    assert swarms
    heroes = [u for u in game.units.values() if u.controller == "player"]
    for swarm in swarms:
        for hp, die in ((swarm.hp_max // 2, 4), (swarm.hp_max // 2 + 1, 8)):
            swarm.hp = hp
            game._block_turn_plan(swarm, heroes, heroes[0])
            assert swarm.damage_die == die, f"{hp} of {swarm.hp_max}"
    for unit in game.units.values():
        if unit.controller == "player":
            unit.hp = unit.hp_max = 500  # Nobody may fall while the swarms bite on.
            unit.armor_class = 5
    names = {s.name for s in swarms}

    game.deployment_pending = True
    _confirm_and_clear_pending(game)
    bites: list = []
    for _ in range(40):
        for swarm in swarms:
            swarm.hp = swarm.hp_max // 2
        game.apply(EndTurnAction())
        _confirm_and_clear_pending(game)
        bites = [e for e in game.combat_log if e.kind == "attack" and e.actor in names]
        if game.round_number >= 4 and len(bites) >= 2:
            break
    assert game.round_number >= 4 and len(bites) >= 2

    win(session, game)
    assert_saves_and_loads(session)


class _Dice(Dice):
    """Every d20 shows the same face."""

    def __init__(self, face: int) -> None:
        super().__init__(random.Random(1))
        self.face = face

    def d20(self) -> int:
        return self.face


def test_weretiger_curse_immunity_settles_and_loads(tmp_path: Path) -> None:
    session = enter(tmp_path, "southern_frontier", seed=1709)
    game = launch(session, "southern_frontier", "encounter.bmsf.1709_weretiger_monolith")
    first, second = _foes(game, "weretiger")[:2]
    hero = game.units["hero-fighter"]
    for tiger in (first, second):
        game._use_block_attack(tiger, "bite")
        game._block_on_hit(tiger, hero, _Dice(20))
    assert "weretiger_curse" not in hero.conditions
    assert hero.spell_modifiers["weretiger_curse_immune"] == {"attacker_ids": [first.id, second.id]}

    # The same weretiger cannot curse this hero again for 24 hours.
    game._block_on_hit(first, hero, _Dice(1))
    assert "weretiger_curse" not in hero.conditions

    win(session, game)
    record = assert_saves_and_loads(session)
    saved = record.snapshot.state.party.units["hero-fighter"].spell_modifiers["weretiger_curse_immune"]
    assert saved == {"attacker_ids": [first.id, second.id]}


def test_old_bare_immunity_shapes_still_read() -> None:
    from game_monsters import horrific_visage_immune, weretiger_curse_immune_ids

    hero = Unit(id="h", name="H", kind="fighter", controller="player", position=Vec3(x=1, y=1, z=0), facing="N")
    assert weretiger_curse_immune_ids(hero) == [] and not horrific_visage_immune(hero, "g1")
    hero.spell_modifiers = {"weretiger_curse_immune": ["wt1"], "hv_immune_g1": True}  # type: ignore[dict-item]
    assert weretiger_curse_immune_ids(hero) == ["wt1"]
    assert horrific_visage_immune(hero, "g1") and not horrific_visage_immune(hero, "g2")
    hero.spell_modifiers = {"weretiger_curse_immune": {"attacker_ids": ["wt1"]}, "hv_immune_g1": {"immune": True}}
    assert weretiger_curse_immune_ids(hero) == ["wt1"]
    assert horrific_visage_immune(hero, "g1")


def test_horrific_visage_save_settles_and_loads(tmp_path: Path) -> None:
    session = enter(tmp_path, "northeast_wilds", seed=2201)
    game = launch(session, "northeast_wilds", "encounter.bmnw.2201_cursed_castle_fullmoon")
    ghost = next(u for u in _foes(game) if getattr(block_for(u), "horrific_visage", None))
    heroes = [u for u in game.units.values() if u.controller == "player"]
    for hero in heroes:
        hero.position = Vec3(x=ghost.position.x, y=ghost.position.y, z=0)  # Certainly inside the cone.
        hero.wisdom = 40  # Every save succeeds.
    ghost.action_available = True
    game._block_turn_plan(ghost, heroes, heroes[0])
    immune = [h for h in heroes if h.spell_modifiers.get(f"hv_immune_{ghost.id}") == {"immune": True}]
    assert immune, "No hero saved against Horrific Visage."

    win(session, game)
    record = assert_saves_and_loads(session)
    for hero in immune:
        assert record.snapshot.state.party.units[hero.id].spell_modifiers[f"hv_immune_{ghost.id}"] == {"immune": True}


def test_shadow_strength_drain_settles_and_loads(tmp_path: Path) -> None:
    """Monsters -> Shadow, Draining Swipe (p. 320), rules/SRD_CC_v5.2.pdf."""
    from srd.dice import Dice

    session = enter(tmp_path, "castle_intrigue", seed=913)
    strength = session.state.party.units["hero-fighter"].strength
    game = launch(session, "castle_intrigue", "encounter.bmci.deep_vault_scriptorium")
    shadow = next(u for u in _foes(game) if u.stat_block == "ci_shadow")
    hero = game.units["hero-fighter"]
    game._use_block_attack(shadow, "draining_swipe")
    for _ in range(2):
        game._block_on_hit(shadow, hero, Dice(rng=random.Random(1)))
    assert hero.spell_modifiers["ci_str_drain"] == {"amount": strength - hero.strength}
    assert 2 <= strength - hero.strength <= 8

    win(session, game)
    hero = session.state.party.units["hero-fighter"]
    assert hero.strength == strength and "ci_str_drain" not in hero.spell_modifiers
    assert_saves_and_loads(session)


@pytest.mark.parametrize(
    ("encounter_id", "drain"),
    [
        ("encounter.bmci.deep_vault_scriptorium", "Vampire Bite: "),
        ("encounter.bmci.deep_vault_crucible", "Clay Golem Acid Slam: "),
    ],
)
def test_vampire_and_clay_golem_lower_the_hit_point_maximum(tmp_path: Path, encounter_id: str, drain: str) -> None:
    """Monsters -> Vampire Spawn (p. 332) and Clay Golem (p. 271), rules/SRD_CC_v5.2.pdf."""
    session = enter(tmp_path, "castle_intrigue", seed=913)
    game = launch(session, "castle_intrigue", encounter_id)
    let_foes_act(game, rounds=4)
    assert any(e.text.startswith(drain) for e in game.combat_log)
    heroes = [u for u in game.units.values() if u.controller == "player"]
    assert any(0 < u.hp_max_reduction == 2000 - u.hp_max for u in heroes)


@pytest.mark.parametrize(
    ("arc", "encounter_id", "expected"),
    [
        ("smoking_bay", "encounter.bmsb.2618_ochre_ship", "slice2"),
        ("western_wilds", "encounter.bmww.0515_lake_king_court", "slice1"),
        ("western_wilds", "encounter.bmww.0415_nixie_sisters", "slice1"),
    ],
)
def test_slice1_victory_is_stored_as_the_part_it_leads_to(tmp_path: Path, arc: str, encounter_id: str, expected: str) -> None:
    """The Ochre ship opens the second part, so its settlement must be stored as that part."""
    session = enter(tmp_path, arc, seed=2618)
    win(session, launch(session, arc, encounter_id, part="slice1"))
    region = session.saved_region()
    assert region is not None and getattr(region, arc).slice == expected
    assert_saves_and_loads(session)


def test_field_services_work_while_a_vasan_clock_runs(tmp_path: Path) -> None:
    import campaign_api
    import campaign_api_models as m
    import campaign_manual_saves as manual

    session = enter(tmp_path, "vasan", level=8, seed=1406)
    _send_arc(session, "vasan", "travel", {"leg_id": "leg.bmv.2411_to_2707"})
    _send_arc(session, "vasan", "kostbera_omen", {"omen_kind": "red_tide_1406"})
    clock = "clock.bm.1406.sunrise_raid"
    assert session.state.k3_travel.clocks[clock].status == "active"
    session._work.state.party.units["hero-fighter"].hp = 10
    session._work.state.party.records["hero-fighter"].hp = 10

    done = set()
    for kind in ("heal", "utility_spell", "light"):
        service = next((s for s in project(session).services if s.intent.type == kind and s.enabled), None)
        if service is None:
            continue
        req = m.IntentRequest(revision=session.state.revision, intent=service.intent)
        manual.record_event(session, req, campaign_api.dispatch)
        done.add(kind)
        payload = session.saved_region().vasan.payload
        assert payload.k3_travel == payload.vasan_state.k3_travel
        assert payload.k1_factions == payload.vasan_state.k1_factions
        assert payload.k3_travel.clocks[clock] == session.state.k3_travel.clocks[clock]
    assert "heal" in done and "utility_spell" in done
    assert_saves_and_loads(session)


# ------------------------------------------------------------------ Priority 1


def _hero_attack(game, attacker, defender) -> list:
    """One scripted hit; returns the log lines of that attack."""
    before = len(game.combat_log)
    game.apply(AttackAction(unit_id=attacker.id, target_id=defender.id))
    while game.pending_decision is not None:
        decide(game, game.pending_decision.options[0].id)
    return game.combat_log[before:]


def test_damage_riders_are_logged_after_the_attack() -> None:
    game, actor, enemy = arena("paladin", [15] + [3] * 40)
    actor.origin_feat = ""
    actor.conditions.append("divine_favor")
    log = _hero_attack(game, actor, enemy)
    kinds = [e.kind for e in log]
    rider = next(i for i, e in enumerate(log) if e.text.startswith("Divine Favor"))
    assert kinds.index("attack") < rider
    assert log[rider].damage == 3

    game, actor, enemy = arena("ranger", [15] + [4] * 40)
    actor.origin_feat = ""
    actor.hunters_prey = "colossus_slayer"
    enemy.hp = 40
    log = _hero_attack(game, actor, enemy)
    kinds = [e.kind for e in log]
    rider = next(i for i, e in enumerate(log) if e.text.startswith("Colossus Slayer"))
    assert kinds.index("attack") < rider


@pytest.mark.parametrize(
    ("prep", "name", "foe_block"),
    [
        ("ci_alchemist_tinder", "Alchemical Fire-Flasks", "ci_flesh_golem"),
        ("nw_cold_iron_pitch", "Pitch-Soaked Torch Brand", ""),
        ("gw_viz_flask", "Water Susceptibility", "fire_elemental"),
    ],
)
@pytest.mark.parametrize("hero_class", ["fighter", "rogue"])
def test_damage_of_a_preparation_is_logged_after_the_attack(hero_class: str, prep: str, name: str, foe_block: str) -> None:
    game, actor, enemy = arena(hero_class, [15] + [3] * 40)
    actor.origin_feat = ""
    actor.conditions.append(prep)
    enemy.hp = enemy.hp_max = 80
    if foe_block == "fire_elemental":
        enemy.spell_modifiers = {"greywoods_shire_traits": {"water_susceptibility_cold_dice": 1}}
    else:
        enemy.stat_block = foe_block
    log = _hero_attack(game, actor, enemy)
    attack = next(i for i, e in enumerate(log) if e.kind == "attack")
    extra = next(i for i, e in enumerate(log) if e.attack_name == name)
    assert attack < extra and log[extra].damage == 3
    recoil = [i for i, e in enumerate(log) if e.attack_name == "Aversion to Fire"]
    assert bool(recoil) == (foe_block == "ci_flesh_golem") and all(attack < i for i in recoil)
    numbers = [e.seq for e in game.combat_log]
    assert numbers == list(range(numbers[0], numbers[0] + len(numbers)))


@pytest.mark.parametrize("underwater", [False, True])
def test_underwater_fire_reports_the_damage_dealt(underwater: bool) -> None:
    game, actor, enemy = arena("sorcerer", [15] + [8] * 40)
    enemy.position = Vec3(x=5, y=2, z=0)
    enemy.creature_type = "beast"
    if underwater:
        game.configure_underwater_arena(depth_feet=40)
    before = enemy.hp
    state = game.apply(CastAction(unit_id=actor.id, ability_id="fire_bolt", target_id=enemy.id))
    while game.pending_decision is not None:
        state = decide(game, game.pending_decision.options[0].id)
    assert state.playback is not None
    shown = state.playback.damage
    line = next(e for e in game.combat_log if e.kind == "damage" and e.attack_name == "Fire Bolt")
    settle(game)
    dealt = before - game.units[enemy.id].hp
    assert dealt > 0 and shown == dealt and line.damage == dealt
    assert ("underwater Resistance" in line.text) is underwater


@pytest.mark.parametrize("edge", sorted(WEAPON_DAMAGE_EDGES))
def test_weapon_edge_adds_one_damage_and_shows_it_in_the_preview(edge: str) -> None:
    dealt, ranges = [], []
    for armed in (False, True):
        game, actor, enemy = arena("fighter", [15] + [3] * 40)
        actor.origin_feat = ""
        if armed:
            actor.conditions.append(edge)
        preview = weapon_target_preview(game, actor, enemy)
        ranges.append((preview.damage_min, preview.damage_max))
        before = enemy.hp
        _hero_attack(game, actor, enemy)
        settle(game)
        dealt.append(before - game.units[enemy.id].hp)
    assert dealt[1] == dealt[0] + 1
    assert ranges[1] == (ranges[0][0] + 1, ranges[0][1] + 1)


@pytest.mark.parametrize(
    ("arc", "encounter_id", "flag", "condition", "attack"),
    [
        ("western_wilds", "encounter.bmww.0214_young_black_dragon", "viz_alloy_edge_armed", "ww_viz_alloy_edge", 1),
        ("southern_frontier", "encounter.bmsf.1709_weretiger_monolith", "silver_edge_armed", "sf_silver_edge", 1),
        ("greywoods_shire", "encounter.bmgw.0605_planar_fire_breach", "ash_ward_armed", "gw_ash_ward", 1),
        ("greywoods_shire", "encounter.bmgw.0409_strangeholms_oozes", "alkali_lime_armed", "gw_alkali_lime", 0),
        ("northeast_wilds", "encounter.bmnw.2401_ant_queen_chamber", "ant_balm_armed", "nw_ant_balm", 1),
        ("castle_intrigue", "encounter.bmci.deep_vault_crucible", "vault_anchor_armed", "ci_vault_anchor_ward", 1),
    ],
)
def test_prep_bonus_is_given_and_taken_back(
    tmp_path: Path, arc: str, encounter_id: str, flag: str, condition: str, attack: int
) -> None:
    session = enter(tmp_path, arc)
    before = {hid: (u.attack_bonus, u.armor_class) for hid, u in session.state.party.units.items()}
    game = launch(session, arc, encounter_id, **{flag: True})
    for hid, (bonus, _ac) in before.items():
        assert condition in game.units[hid].conditions
        assert game.units[hid].attack_bonus == bonus + attack
    win(session, game)
    for hid, stats in before.items():
        hero = session.state.party.units[hid]
        assert condition not in hero.conditions
        assert (hero.attack_bonus, hero.armor_class) == stats
    assert_saves_and_loads(session)


def test_bog_waders_ignore_the_causeway_snares(tmp_path: Path) -> None:
    session = enter(tmp_path, "southern_frontier")
    game = launch(session, "southern_frontier", "encounter.bmsf.1609_shelleater_ambush", bog_waders_armed=True)
    snares = set(game.difficult_terrain)
    assert snares, "The ambush needs snared ground."
    hero = game.units["hero-fighter"]
    foe = _foes(game)[0]
    assert BOG_WADERS in hero.conditions

    def slowed(unit) -> bool:
        _blocked, _no_stand, difficult = game._move_layers(unit)
        return snares <= difficult

    assert not slowed(hero)
    assert slowed(foe)
    hero.conditions.remove(BOG_WADERS)
    assert slowed(hero)


@pytest.mark.parametrize("how", ["win", "withdraw"])
def test_concentration_on_the_arena_ends_with_the_fight(tmp_path: Path, how: str) -> None:
    """Rules Glossary -> Concentration (p. 179), rules/SRD_CC_v5.2.pdf."""
    session = enter(tmp_path, "southern_frontier", seed=1306)
    game = launch(session, "southern_frontier", "encounter.bmsf.1306_smuggler_cove")
    foe = _foes(game)[0]
    fighter, cleric, wizard, rogue = (game.units[f"hero-{k}"] for k in ("fighter", "cleric", "wizard", "rogue"))
    spells = {name: next(a for a in ABILITIES.values() if a.id == name)
              for name in ("hold_person", "bless", "fog_cloud", "summon_dragon")}
    game._begin_concentration(fighter, spells["hold_person"], [foe])
    game._begin_concentration(cleric, spells["bless"], [wizard, foe])
    game._begin_concentration(wizard, spells["fog_cloud"], [])
    tile = Vec2(x=1, y=1)
    wizard.area_effects = [AreaEffect(id="fog", ability_id="fog_cloud", source_id=wizard.id,
                                      origin=tile, tiles=[tile], slot_level=1)]
    game._begin_concentration(rogue, spells["summon_dragon"], [rogue])

    if how == "win":
        win(session, game)
    else:
        retreat_active_arc_combat(session, expected_revision=session.state.revision)
    after = session.state.party.units
    for uid in ("hero-fighter", "hero-wizard", "hero-rogue"):
        hero = after[uid]
        assert (hero.concentrating_ability, hero.concentration_rounds_left, hero.concentration_target_ids) == ("", 0, []), uid
        assert hero.area_effects == []
    # A blessing on the party itself goes on, without the foe it also held.
    assert after["hero-cleric"].concentrating_ability == "bless"
    assert after["hero-cleric"].concentration_target_ids == ["hero-wizard"]
    assert "blessed" in after["hero-wizard"].conditions
    # The settlement works on a copy, so a refused one leaves the fight as it was.
    assert fighter.concentrating_ability == "hold_person"
    assert_saves_and_loads(session)


def test_combat_only_conditions_end_with_the_fight(tmp_path: Path) -> None:
    for how in ("win", "withdraw"):
        session = enter(tmp_path / how, "southern_frontier", seed=1306)
        game = launch(session, "southern_frontier", "encounter.bmsf.1306_smuggler_cove")
        foe = _foes(game)[0]
        hero, cleric = game.units["hero-fighter"], game.units["hero-cleric"]
        for spell, condition in (
            ("pirate_charm", "charmed"),
            ("frightful_presence", "frightened"),
            ("horrific_visage", "frightened"),
            ("stone_golem_slow", "slowed"),
        ):
            game._add_status(foe, hero, spell, [condition], rounds=10, target_turn_ends=1)
        hero.conditions.append("innate_sorcery")
        hero.timed_conditions["innate_sorcery"] = 9
        # An ally's lasting spell and a curse are not the arena's to end.
        game._add_status(cleric, hero, "bless", ["bless"], rounds=10)
        game._add_status(foe, hero, "bestow_curse", ["cursed"], rounds=100)
        assert {"charmed", "frightened", "slowed", "innate_sorcery"} <= set(hero.conditions)

        if how == "win":
            win(session, game)
        else:
            retreat_active_arc_combat(session, expected_revision=session.state.revision)
        after = session.state.party.units["hero-fighter"]
        assert not {"charmed", "frightened", "slowed", "innate_sorcery"} & set(after.conditions), how
        assert not {"charmed", "frightened", "slowed", "innate_sorcery"} & set(after.managed_conditions), how
        assert "innate_sorcery" not in after.timed_conditions
        assert {e["spell"] for e in after.status_sources} == {"bless", "bestow_curse"}, how
        assert_saves_and_loads(session)


@pytest.mark.parametrize("stage", ["partial", "coalescing"])
def test_crystalline_colossus_completes_on_one_long_wait(stage: str) -> None:
    from adventure.k3_travel import ROUNDS_PER_DAY
    from adventure.smoking_bay_operations import SmokingBaySession

    clock = "clock.bm.2714.crystalline_rebuild"

    def session_at(stage_name: str) -> SmokingBaySession:
        sess = SmokingBaySession()
        sess.state.slice_unlocked = 2
        sess.state.location_id = "loc.bmsb.crystalline_2714"
        sess.survey_crystalline_2714()
        assert sess.state.k3.clocks[clock].status == "active"
        sess.state.crystalline_stage = stage_name  # type: ignore[assignment]
        return sess

    sess = session_at(stage)
    sess._advance_rounds(ROUNDS_PER_DAY * 40)  # Past the deadline in a single step.
    assert sess.state.k3.clocks[clock].status == "expired"
    assert sess.state.crystalline_stage == "complete"

    # A skeleton the party has already dealt with stays as it is.
    solved = session_at(stage)
    solved.state.crystalline_resolved = True
    solved._advance_rounds(ROUNDS_PER_DAY * 40)
    assert solved.state.crystalline_stage == stage
