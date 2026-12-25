"""Resources survive arenas and saves; rest is explicit, backend-owned recovery.

Rules Glossary → Long Rest/Concentration; Classes → Spellcasting, Second Wind,
Wild Shape; Spell Descriptions → Aid/Heroism, rules/SRD_CC_v5.2.pdf. See NOTICE.
"""

import random

import pytest
from turn_helpers import world_turn, api_turn
from fastapi.testclient import TestClient

import main
from adventure.catalog import load_adventure
from adventure.world import WorldSession
from models import (AttackAction, CastAction, SelectAction, SettleCombatAction,
                    WorldSnapshot, BackgroundAsi, CharacterDraft)
from persist import JsonStore, set_store
from srd.character import finalize_character
from srd.dice import ScriptedRng


def world(scenario="drowned_mill"):
    return WorldSession(ir=load_adventure(scenario), rng=random.Random(17))


def test_authored_treatment_clears_downed_across_checkpoint_and_next_arena():
    w = world('hollowbeck')
    w.location_id = 'loc.chapel'
    hero = w._resource_units()['mage-1']
    w.party_hp[hero.id] = (0, hero.hp_max)
    hero.hp = 0
    hero.conditions = ['downed', 'poisoned']
    hero.spell_slots_1 = 0
    service = next(service for service in w.ir.services if service.effect == 'restore_hp')
    w.do(f'service:{service.id}')
    restored = WorldSession(ir=w.ir, snapshot=w.snapshot())
    restored._start_combat(restored.ir.encounter('encounter.row_skeletons'))
    recovered = restored.game.units[hero.id]
    assert recovered.hp == recovered.hp_max
    assert 'downed' not in recovered.conditions
    assert 'poisoned' in recovered.conditions
    assert recovered.spell_slots_1 == 0


def test_positive_hp_legacy_checkpoint_drops_only_stale_downed_marker():
    w = world('hollowbeck')
    snapshot = w.snapshot()
    hero = snapshot.party_combatants['mage-1']
    hero.conditions = ['downed', 'poisoned']
    hero.spell_slots_1 = 0
    restored = WorldSession(ir=w.ir, snapshot=snapshot)
    recovered = restored._resource_units()[hero.id]
    assert recovered.hp > 0
    assert recovered.conditions == ['poisoned']
    assert recovered.spell_slots_1 == 0


def settle(w):
    for _ in range(12):
        if w.mode != "combat" or w.game.to_state().playback is None:
            return
        w.apply(SettleCombatAction())
    pytest.fail("Playback did not settle")


def win(w):
    # Bounded deterministic encounter fixture. Completion itself uses real attack
    # and settlement intents, not combat_over or a direct _finish_combat call.
    fighter = next(u for u in w.game.units.values() if u.controller == "player")
    world_turn(w, fighter.id)
    enemy = next(u for u in w.game.units.values() if u.controller == "ai")
    enemy.hp = 1
    enemy.position.x, enemy.position.y = fighter.position.x, fighter.position.y - 1
    w.game.units = {i: u for i, u in w.game.units.items() if u.controller == "player" or i == enemy.id}
    w.game.rng = ScriptedRng([20] + [6] * 40)
    w.apply(SelectAction(unit_id=fighter.id))
    w.apply(AttackAction(unit_id=fighter.id, target_id=enemy.id))
    settle(w)
    assert w.mode == "explore"


def spend(w):
    # Resource fixture: keep the dogs distant while each hero takes a real turn.
    w.game.ai_policy = 'hold_and_shoot'
    if w.game.deployment_pending:
        w.game.confirm_deployment()
    mage = w.game.units["mage-1"]
    world_turn(w, mage.id)
    w.apply(SelectAction(unit_id=mage.id))
    # Guaranteed real slot spend without depending on enemy saves or attack rolls.
    w.apply(CastAction(unit_id=mage.id, ability_id="mage_armor", target_id=mage.id))
    settle(w)
    fighter = w.game.units["fighter-1"]
    world_turn(w, fighter.id)
    fighter.hp -= 2
    w.apply(SelectAction(unit_id=fighter.id))
    w.apply(CastAction(unit_id=fighter.id, ability_id="second_wind"))
    settle(w)


def test_two_encounters_completion_and_serialized_save_keep_spending():
    w = world()
    w.do("travel:loc.grain_store")
    spend(w)
    left = w.game.units["mage-1"].spell_slots_1
    win(w)
    data = w.snapshot().model_dump_json()
    restored = WorldSession(ir=w.ir, snapshot=WorldSnapshot.model_validate_json(data))
    restored._start_combat(restored.ir.encounter("encounter.bandits"))
    assert restored.game.units["mage-1"].spell_slots_1 == left == 1
    assert restored.game.units["fighter-1"].feature_uses["second_wind"] == 1
    assert restored.game.units["mage-1"].action_available
    assert restored.game.units["mage-1"].position != restored.party_combatants["mage-1"].position
    restored.game.units["mage-1"].spell_slots_1 = 0
    assert restored.party_combatants["mage-1"].spell_slots_1 == 1


def test_saved_party_spending_survives_completion_reload_and_next_encounter(tmp_path, monkeypatch):
    """API regression for arena resource refills, using disposable saved heroes.

    Existing Mage Armor/Second Wind fixtures: Spell Descriptions / Classes,
    rules/SRD_CC_v5.2.pdf. This tests persistence, not new rule resolution.
    """
    store = JsonStore(tmp_path)
    set_store(store)
    for key, value in (("world_session", None), ("session", main.GameSession()),
                       ("active_save_id", None), ("active_scenario_id", None)):
        monkeypatch.setattr(main, key, value)
    try:
        heroes = []
        for name, kit, background, ability in (
            ("Rook", "fighter", "soldier", "strength"),
            ("Voss", "wizard", "sage", "intelligence"),
        ):
            hero = finalize_character(CharacterDraft(
                name=name, species_id="human", background_id=background, class_id=kit,
                background_asi=BackgroundAsi(mode="plus2_plus1", plus2=ability, plus1="constitution"),
            ))
            store.put_character(hero)
            heroes.append(hero)
        fighter, wizard = heroes
        client = TestClient(main.app)

        def act(**action):
            response = client.post("/game/action", json={"action": action})
            assert response.status_code == 200, response.text
            return response.json()

        def settle_api():
            for _ in range(12):
                state = client.get("/game/state").json()
                if state["mode"] != "combat" or state.get("playback") is None:
                    return
                act(type="settle_combat")
            pytest.fail("API playback did not settle")

        assert client.post("/game/start", json={
            "scenario_id": "drowned_mill", "party_ids": [h.id for h in heroes],
        }).status_code == 200
        act(type="world", action_id="travel:loc.grain_store")
        main.world_session.game.ai_policy = 'hold_and_shoot'
        act(type="confirm_deployment")
        game = main.world_session.game
        api_turn(client, wizard.id)
        act(type="select", unit_id=wizard.id)
        act(type="cast", unit_id=wizard.id, ability_id="mage_armor", target_id=wizard.id)
        settle_api()
        game.units[fighter.id].hp -= 2
        api_turn(client, fighter.id)
        act(type="select", unit_id=fighter.id)
        act(type="cast", unit_id=fighter.id, ability_id="second_wind")
        settle_api()
        assert game.units[wizard.id].spell_slots_1 == 1
        assert game.units[fighter.id].feature_uses["second_wind"] == 1

        # Bounded combat fixture, not a full player-journey acceptance test.
        # Only setup edits enemy HP/placement; victory uses attack + settlement.
        enemy = next(u for u in game.units.values() if u.controller == "ai")
        hero = game.units[fighter.id]
        enemy.hp = 1
        enemy.position.x, enemy.position.y = hero.position.x, hero.position.y - 1
        game.units = {i: u for i, u in game.units.items() if u.controller == "player" or i == enemy.id}
        game.rng = ScriptedRng([20] + [6] * 40)
        act(type="attack", unit_id=fighter.id, target_id=enemy.id)
        settle_api()
        assert main.world_session.mode == "explore"
        save_id = main.active_save_id

        # Reopen the actual JSON store and replace the current adventure before
        # loading, so an in-memory unit cannot accidentally satisfy the checks.
        set_store(JsonStore(tmp_path))
        assert client.post("/game/start", json={
            "scenario_id": "sandbox", "party_ids": [h.id for h in heroes],
        }).status_code == 200
        assert client.post(f"/saves/{save_id}/load").status_code == 200
        restored = main.world_session._resource_units()
        assert restored[wizard.id].spell_slots_1 == 1
        assert restored[fighter.id].feature_uses["second_wind"] == 1

        act(type="world", action_id="take:item.pry_bar")
        act(type="world", action_id="travel:loc.sluice_gate")
        act(type="world", action_id="solve:obstacle.sluice:sol.lever")
        act(type="world", action_id="travel:loc.undercroft")
        assert main.world_session.mode == "combat"
        units = main.world_session.game.units
        assert units[wizard.id].spell_slots_1 == 1
        assert units[fighter.id].feature_uses["second_wind"] == 1
        assert units[wizard.id].action_available
        assert units[fighter.id].bonus_available
    finally:
        set_store(None)


@pytest.mark.parametrize("scenario,action,cost", [
    ("drowned_mill", "rest:long", 0), ("hollowbeck", "service:svc.rest", 1),
])
def test_both_scenarios_offer_rest_and_recover(scenario, action, cost):
    w = world(scenario)
    units = w._resource_units()
    units["mage-1"].spell_slots_1 = 0
    units["fighter-1"].feature_uses["second_wind"] = 0
    w.party_hp["fighter-1"] = (2, units["fighter-1"].hp_max)
    before = w.currency
    assert action in {a.id for a in w.to_state().world.actions if a.enabled}
    w.do(action)
    assert w.currency == before - cost
    assert units["mage-1"].spell_slots_1 == units["mage-1"].spell_slots_1_max
    assert units["fighter-1"].feature_uses["second_wind"] == 2
    assert w.party_hp["fighter-1"][0] == w.party_hp["fighter-1"][1]
    reloaded = WorldSession(ir=w.ir, snapshot=w.snapshot())
    assert reloaded.last_rest_round == w.elapsed_rounds
    assert reloaded._rest_duration() >= 24 * 600


def test_invalid_rest_does_not_charge_or_advance_time():
    w = world("hollowbeck")
    w.currency = 0
    with pytest.raises(ValueError):
        w.do("service:svc.rest")
    assert w.elapsed_rounds == 0
    w = world()
    w.do("travel:loc.loft")
    before = w.snapshot()
    with pytest.raises(ValueError):
        w.do("rest:long")
    assert w.snapshot() == before
    w.do("travel:loc.mill_floor")
    w.do("travel:loc.grain_store")
    with pytest.raises(ValueError):
        w.do("rest:long")


def test_healing_is_not_recovery_and_rest_does_not_revive():
    w = world("hollowbeck")
    w._resource_units()["mage-1"].spell_slots_1 = 0
    w._service("svc.healing")
    assert w._resource_units()["mage-1"].spell_slots_1 == 0
    w.party_hp["mage-1"] = (0, w.party_hp["mage-1"][1])
    w.do("service:svc.rest")
    assert w.party_hp["mage-1"][0] == 0
    assert w._resource_units()["mage-1"].spell_slots_1 == 0


def test_level_capacity_does_not_refund_spent_resources():
    from models import LevelUpAction

    def level_party(w):
        for view in w.to_state().advancement:
            w.apply(LevelUpAction(unit_id=view.unit_id, target_level=view.target_level,
                revision=view.revision, choices={c.id: c.recommended for c in view.choices},
                selection=view.spells.recommended if view.spells else None))

    w = world()
    units = w._resource_units()
    units["mage-1"].spell_slots_1 = 0
    units["fighter-1"].feature_uses["second_wind"] = 0
    w.party_level = 2
    level_party(w)
    units = w._resource_units()
    assert units["mage-1"].spell_slots_1 == 1
    assert units["fighter-1"].feature_uses["second_wind"] == 0
    assert units["fighter-1"].feature_uses["action_surge"] == 1
    units["fighter-1"].feature_uses["action_surge"] = 0
    w.party_level = 3
    level_party(w)
    units = w._resource_units()
    assert w._resource_units()["fighter-1"].feature_uses["action_surge"] == 0
    assert units["mage-1"].spell_slots_2 == 2


def test_concentration_and_long_buffs_survive_save_then_expire_with_time():
    w = world()
    units = w._resource_units()
    cleric, fighter = units["cleric-1"], units["fighter-1"]
    cleric.concentrating_ability = "shield_of_faith"
    cleric.concentration_target_ids = [fighter.id]
    cleric.concentration_rounds_left = 100
    fighter.conditions = ["shield_of_faith", "mage_armor"]
    fighter.timed_conditions = {"mage_armor": 4800}
    restored = WorldSession(ir=w.ir, snapshot=w.snapshot())
    restored.do("travel:loc.loft")
    units = restored._resource_units()
    assert units["cleric-1"].concentration_rounds_left == 90
    assert "shield_of_faith" in units["fighter-1"].conditions
    restored._elapse(90)
    assert "shield_of_faith" not in units["fighter-1"].conditions
    assert "mage_armor" in units["fighter-1"].conditions
    restored.do("travel:loc.mill_floor")
    restored.do("rest:long")
    assert "mage_armor" not in units["fighter-1"].conditions


def test_aid_expiry_and_ongoing_damage_are_resolved_in_exploration():
    w = world()
    fighter = w._resource_units()["fighter-1"]
    hp, mx = w.party_hp[fighter.id]
    w.party_hp[fighter.id] = (hp + 5, mx + 5)
    fighter.conditions = ["aid", "acid_arrow"]
    fighter.timed_conditions = {"aid": 1, "acid_arrow": 1}
    fighter.feature_uses["aid_bonus"] = 5
    with pytest.raises(ValueError):
        w.do("rest:long")
    w._elapse(1)
    assert w.party_hp[fighter.id][1] == mx
    assert w.party_hp[fighter.id][0] < hp + 5
    assert not fighter.timed_conditions


def test_deadline_and_dawn_advance_without_consumable_replenishment():
    w = world("hollowbeck")
    w.clock_started = True
    w.inventory["item.wand"] = 1
    w.inventory["item.potion_healing"] = 0
    w.wand_charges = 0
    w.do("service:svc.rest")
    assert w.clock_elapsed == 1
    assert w.wand_charges == 0  # First 12 hours have not crossed the next dawn.
    w.do("service:svc.rest")
    assert w.clock_elapsed >= 3
    assert 2 <= w.wand_charges <= 7
    assert w.inventory["item.potion_healing"] == 0


def test_legacy_checkpoint_has_explicit_fresh_resource_default():
    w = world()
    data = w.snapshot().model_dump()
    data.pop("party_combatants")
    loaded = WorldSession(ir=w.ir, snapshot=WorldSnapshot.model_validate(data))
    assert loaded._resource_units()["mage-1"].spell_slots_1 == 2


def test_saved_character_checkpoint_via_api(tmp_path, monkeypatch):
    store = JsonStore(tmp_path)
    set_store(store)
    monkeypatch.setattr(main, "world_session", None)
    monkeypatch.setattr(main, "session", main.GameSession())
    monkeypatch.setattr(main, "active_save_id", None)
    monkeypatch.setattr(main, "active_scenario_id", None)
    try:
        hero = finalize_character(CharacterDraft(name="Ash", species_id="human",
            background_id="soldier", class_id="fighter",
            background_asi=BackgroundAsi(mode="plus2_plus1", plus2="strength", plus1="constitution")))
        store.put_character(hero)
        client = TestClient(main.app)
        assert client.post("/game/start", json={"scenario_id":"drowned_mill", "party_ids":[hero.id]}).status_code == 200
        main.world_session._resource_units()[hero.id].feature_uses["second_wind"] = 0
        main.world_session.party_hp[hero.id] = (2, hero.hp_max)
        assert client.post("/saves").status_code == 200
        save_id = main.active_save_id
        assert client.post(f"/saves/{save_id}/load").status_code == 200
        assert main.world_session._resource_units()[hero.id].feature_uses["second_wind"] == 0
        result = client.post("/game/action", json={"action":{"type":"world", "action_id":"rest:long"}})
        assert result.status_code == 200
        assert store.get_character(hero.id).hp == hero.hp_max
        assert client.post(f"/saves/{save_id}/load").status_code == 200
        assert main.world_session._resource_units()[hero.id].feature_uses["second_wind"] == 2
    finally:
        set_store(None)


def test_wild_shape_keeps_form_and_duration_until_expiry():
    from adventure.progression import apply_class_level
    from models import Unit, Vec3
    from srd.sheets import apply_sheet
    w = world()
    w.do("travel:loc.grain_store")
    w.game.ai_policy = 'hold_and_shoot'
    w.game.confirm_deployment()
    placement = w.game.units["mage-1"]
    druid = apply_class_level(apply_sheet(Unit(
        id="mage-1", name="Druid", kind="mage", class_kit="druid",
        controller="player", position=placement.position)), 2)
    w.game.units[druid.id] = druid
    world_turn(w, druid.id)
    w.apply(SelectAction(unit_id=druid.id))
    w.apply(CastAction(unit_id=druid.id, ability_id="wild_shape"))
    settle(w)
    win(w)
    loaded = WorldSession(ir=w.ir, snapshot=w.snapshot())
    shaped = loaded._resource_units()[druid.id]
    assert shaped.kind == "wild_shape_wolf"
    assert shaped.feature_uses["wild_shape"] == 1
    loaded._elapse(600)
    assert shaped.kind == "mage"
    assert not shaped.wild_shape_backup
    assert shaped.feature_uses["wild_shape"] == 1


@pytest.mark.parametrize("kit,key,capacity", [
    ("cleric", "channel_divinity", 2), ("sorcerer", "sorcery_points", 3),
    ("paladin", "lay_on_hands", 15), ("druid", "wild_shape", 2),
])
def test_class_specific_long_rest_capacity(kit, key, capacity):
    from adventure.progression import apply_class_level
    from adventure.resources import recover
    from models import Unit, Vec3
    from srd.sheets import apply_sheet
    fresh = apply_class_level(apply_sheet(Unit(id="hero", name="Hero", kind="mage",
        class_kit=kit, controller="player", position=Vec3(x=0, y=0, z=0))), 3)
    spent = fresh.model_copy(deep=True)
    spent.feature_uses[key] = 0
    spent.spell_slots_2 = 0
    recover(spent, fresh)
    assert spent.feature_uses[key] == capacity
    assert spent.spell_slots_2 == spent.spell_slots_2_max
