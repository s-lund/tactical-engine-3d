"""Integrated end-to-end tests for Blackmarsh — Atacyl's Legacy shared hooks & live API.

Verifies the real production code paths wired during sequential integration:
1. Live GameSession._hurt + _native_reduce_hp_max honoring Aura of Life (SRD 5.2 p. 111).
2. Live combat.attack_roll_preview + resolve_unit_attack honoring Sunlight Sensitivity (pp. 324, 338, 340)
   under live Daylight (L3), Sunbeam (L6), and room sun-shutters ('in_sunlight').
3. Live GameSession._try_resolve_combat honoring Darkheart's Parry Reaction (+3 AC).
4. Live GameSession._block_turn_plan honoring Wraith Create Specter, Darkheart Commander's Order,
   and Darkheart Multiattack (capped at max 1 Life Drain/turn).
5. Live FastAPI TestClient(app) end-to-end playtest of /legacy/slice1/* with Schema-13 K1/K3 sync
   and ?check=darkheart_wraith demo placement.
"""
from __future__ import annotations

from dataclasses import replace

from fastapi.testclient import TestClient

from adventure.k1_factions import (
    BLACKMARSH_ALL_KNOWLEDGE,
    BLACKMARSH_FACTIONS,
    FactionLedgerState,
    validate_faction_ledger,
)
from adventure.k3_travel import BLACKMARSH_ALL_LEGS, BLACKMARSH_LEGACY_LEGS
from combat import attack_roll_preview, resolve_unit_attack
from game import GameSession
from main import app
from models import Unit, Vec2, Vec3
from srd.abilities import ABILITIES, AbilityDef
from srd.c5_l4_l6_spells import install_c5_l4_l6_abilities, set_spell_slots
from srd.creatures_legacy import DARKHEART_WRAITH, WRAITH, apply_legacy_block
from srd.dice import Dice, ScriptedRng
from srd.monsters_v5 import WIGHT, apply_v5_block

L4_L6_ABILITIES: dict[str, AbilityDef] = {}
install_c5_l4_l6_abilities(L4_L6_ABILITIES)


def _hero(uid: str, name: str, kit: str, subclass: str, x: int, y: int, *, level: int = 7, hp: int = 60) -> Unit:
    spell_ab = "intelligence" if kit == "wizard" else "wisdom" if kit == "cleric" else ""
    u = Unit(
        id=uid,
        name=name,
        kind="mage" if kit == "wizard" else "cleric" if kit == "cleric" else "fighter",
        controller="player",
        position=Vec3(x=x, y=y, z=0),
        class_kit=kit,
        subclass=subclass,
        class_level=level,
        proficiency_bonus=3 if level < 9 else 4,
        hp=hp,
        hp_max=hp,
        armor_class=16,
        strength=16,
        dexterity=14,
        constitution=14,
        intelligence=18,
        wisdom=18,
        charisma=14,
        attack_name="Longsword",
        attack_kind="melee",
        attack_bonus=6,
        damage_dice=1,
        damage_die=8,
        damage_modifier=3,
        damage_type="slashing",
        spellcasting_ability=spell_ab,
        spell_slots_3=3,
        spell_slots_3_max=3,
    )
    set_spell_slots(u, 4, 2)
    set_spell_slots(u, 5, 1)
    set_spell_slots(u, 6, 1)
    return u


def _session(units: list[Unit], rolls: list[int] | None = None) -> GameSession:
    g = GameSession(rng=ScriptedRng(rolls or [10] * 400))
    g.units = {u.id: u for u in units}
    order = [u.id for u in units if u.controller != "scenery"]
    g.initiative_order = order
    g.initiative_counts = {uid: 20 - idx for idx, uid in enumerate(order)}
    g.initiative_rolls = {uid: [15] for uid in order}
    g.initiative_index = 0
    g.active_unit_id = order[0]
    g.selected_unit_id = order[0]
    g.show_deployment_zone = False
    g.deployment_pending = False
    return g


def test_native_game_session_aura_of_life_blocks_wraith_life_drain_and_halves_necrotic():
    """Real GameSession._hurt + _native_reduce_hp_max honor live Aura of Life on Wraith Life Drain."""
    cleric = _hero("dawn", "Dawn", "cleric", "life_domain", 4, 5, level=7, hp=56)
    fighter = _hero("ada", "Ada", "fighter", "champion", 5, 5, level=7, hp=60)
    wraith = apply_legacy_block(
        Unit(id="w1", name="Wraith", kind="specter", controller="ai", position=Vec3(x=6, y=5, z=0), hp=1, hp_max=1),
        WRAITH,
    )
    g = _session([cleric, fighter, wraith])

    # Cast live Aura of Life via real GameSession mixin
    g._resolve_c5_l4_l6_ability(cleric, L4_L6_ABILITIES["aura_of_life"], [])
    assert g._aura_of_life_protects(fighter) is True

    # Real GameSession._hurt must halve Necrotic damage (24 -> 12), and _block_drain must block max-HP drop!
    taken = g._hurt(fighter, 24, Dice(g.rng), damage_type="necrotic", source=wraith)
    assert taken == 12
    assert fighter.hp == 48
    g._block_drain(wraith, fighter, taken)
    assert fighter.hp_max == 60
    assert fighter.hp_max_reduction == 0

    # Once Aura of Life concentration ends, Wraith Life Drain deals full damage & reduces hp_max!
    g._end_concentration(cleric.id)
    taken2 = g._hurt(fighter, 20, Dice(g.rng), damage_type="necrotic", source=wraith)
    assert taken2 == 20
    g._block_drain(wraith, fighter, taken2)
    assert fighter.hp_max == 40
    assert fighter.hp_max_reduction == 20


def test_native_combat_sunlight_sensitivity_in_daylight_sunbeam_and_open_shutter():
    """Real attack_roll_preview & resolve_unit_attack enforce Sunlight Sensitivity in live sunlight."""
    cleric = _hero("dawn", "Dawn", "cleric", "life_domain", 2, 5, level=11)
    wizard = _hero("sable", "Sable", "wizard", "evoker", 2, 6, level=11)
    fighter = _hero("ada", "Ada", "fighter", "champion", 5, 5, level=7)
    wraith = apply_legacy_block(
        Unit(id="w1", name="Wraith", kind="specter", controller="ai", position=Vec3(x=6, y=5, z=0), hp=1, hp_max=1),
        WRAITH,
    )
    darkheart = apply_legacy_block(
        Unit(id="dh", name="Sir Autse Darkheart", kind="darkheart_wraith", controller="ai", position=Vec3(x=6, y=6, z=0), hp=1, hp_max=1),
        DARKHEART_WRAITH,
    )
    g = _session([cleric, wizard, fighter, wraith, darkheart], rolls=[4] * 6 + [2, 10])

    # Dark room -> no Disadvantage
    before = attack_roll_preview(wraith, fighter, g.units.values())
    assert before.disadvantage is False

    # Cast live Daylight (L3, 60-ft sunlight sphere) -> real attack_roll_preview & resolve_unit_attack get Disadvantage!
    g._resolve_c5_l3_ability(cleric, ABILITIES["daylight"], [], aim=Vec2(x=6, y=5))
    after_daylight = attack_roll_preview(wraith, fighter, g.units.values())
    assert after_daylight.disadvantage is True
    assert attack_roll_preview(darkheart, fighter, g.units.values()).disadvantage is True
    # Actual roll uses Disadvantage (rolls 18 and 4 -> picks 4!)
    res = resolve_unit_attack(wraith, fighter, Dice(ScriptedRng([18, 4])), g.units.values())
    assert res.disadvantage is True and res.d20 == 4

    # Clear Daylight; open room sun-shutter ('in_sunlight') also triggers Disadvantage
    cleric.area_effects.clear()
    assert attack_roll_preview(wraith, fighter, g.units.values()).disadvantage is False
    wraith.conditions.append("in_sunlight")
    assert attack_roll_preview(wraith, fighter, g.units.values()).disadvantage is True
    wraith.conditions.remove("in_sunlight")

    # Cast live Sunbeam (L6, 30-ft sunlight mote) -> Darkheart within 30 ft gets Disadvantage!
    g._resolve_c5_l4_l6_ability(wizard, L4_L6_ABILITIES["sunbeam"], [], aim=Vec2(x=6, y=6))
    assert attack_roll_preview(darkheart, fighter, g.units.values()).disadvantage is True


def test_native_darkheart_parry_multiattack_commanders_order_and_wraith_create_specter():
    """Live GameSession exercises Darkheart Parry, Commander's Order, Multiattack cap, and Wraith Create Specter."""
    fighter = _hero("ada", "Ada", "fighter", "champion", 5, 5, level=7, hp=60)
    darkheart = apply_legacy_block(
        Unit(id="dh", name="Sir Autse Darkheart", kind="darkheart_wraith", controller="ai", position=Vec3(x=6, y=5, z=0), hp=1, hp_max=1),
        DARKHEART_WRAITH,
    )
    wight = apply_v5_block(
        Unit(id="wg", name="Wight", kind="wight", controller="ai", position=Vec3(x=5, y=6, z=0), hp=1, hp_max=1),
        WIGHT,
    )
    wraith = apply_legacy_block(
        Unit(id="w1", name="Wraith", kind="specter", controller="ai", position=Vec3(x=8, y=5, z=0), hp=1, hp_max=1),
        WRAITH,
    )
    fallen = _hero("corpse", "Fallen Scout", "fighter", "champion", 8, 6, level=5, hp=0)
    fallen.dead = True
    fallen.hp_max = 0
    fallen.death_round = 1

    # Fighter rolls 12 + 6 = 18 vs Darkheart AC 16 -> Parry raises AC to 19 and turns it into a miss!
    g = _session([fighter, darkheart, wight, wraith, fallen], rolls=[12, 5, 5, 5, 5, 5])
    g.round_number = 3
    dh_hp_before = darkheart.hp
    combat = g._try_resolve_combat("ada", "dh")
    assert combat is not None and combat.outcome == "miss"
    assert darkheart.hp == dh_hp_before
    assert darkheart.reaction_available is False
    assert any(e.attack_name == "Parry" for e in g.combat_log)

    # Darkheart's turn plan triggers Commander's Order on adjacent Wight & plans max 1 Life Drain!
    darkheart.action_available = True
    darkheart.bonus_available = True
    wight.reaction_available = True
    plan = g._block_turn_plan(darkheart, [fighter], fighter)
    assert plan == ["spectral_greatsword", "life_drain"]
    assert darkheart.bonus_available is False
    assert wight.reaction_available is False
    assert any(e.attack_name == "Commander's Order" for e in g.combat_log)

    # Wraith's turn plan sees recent Humanoid corpse within 10 ft and uses Create Specter!
    wraith.action_available = True
    wraith_plan = g._block_turn_plan(wraith, [fighter], fighter)
    assert wraith_plan == 0
    assert wraith.feature_uses["controlled_specters"] == 1
    assert "raised_as_specter" in fallen.conditions
    assert any(u.stat_block == "specter" and u.id.startswith("specter_w1_") for u in g.units.values())


def test_live_legacy_fastapi_end_to_end_route_schema13_k1_sync_and_darkheart_demo():
    """Live TestClient(app) exercises /legacy/slice1/* full route, Schema-13 K1 sync, and ?check=darkheart_wraith."""
    assert set(BLACKMARSH_LEGACY_LEGS.keys()) == {"leg.bm.0913_to_0918", "leg.bm.0913_to_1214"}
    assert "leg.bm.0913_to_0918" in BLACKMARSH_ALL_LEGS

    with TestClient(app) as client:
        # 1. Start no-Cleric L6 party via live FastAPI endpoint
        r = client.post("/legacy/slice1/start", json={"party_level": 6, "party_gp": 600, "no_cleric": True, "seed": 918})
        assert r.status_code == 200
        assert r.json()["location"] == "loc.bm.temple"

        def act(method: str, **params):
            resp = client.post("/legacy/slice1/action", json={"method": method, "params": params})
            assert resp.status_code == 200, resp.text
            return resp.json()

        # 2. Accept commission, visit 1214 Coven, seal alliance -> Rumor 13 refuted in live Schema-13 K1 ledger!
        act("offer_commission")
        act("accept_commission")
        act("travel", destination="loc.bml.coven_landing")
        act("travel", destination="loc.bml.coven_shrine")
        parley = act("coven_parley_pact")
        assert parley["session"]["k1_factions"]["knowledge"]["rumor.bm.13"]["status"] == "refuted_false"

        # 3. March to 0918, clear Gatehouse, Scriptorium, Barracks (take real drain -> retreat -> Coven 60 gp restore!)
        act("travel", destination="loc.bml.coven_landing")
        act("travel", destination="loc.bm.temple")
        act("travel", destination="loc.bmu.gate")
        act("travel", destination="loc.bml.bluff_overlook")
        act("observe_location")
        act("travel", destination="loc.bml.gatehouse")
        act("resolve_encounter", encounter_id="encounter.bml.gatehouse")
        act("travel", destination="loc.bml.scriptorium")
        act("resolve_encounter", encounter_id="encounter.bml.scriptorium")
        act("collect_document", item_id="item.bml.conclave_ledger", hero_id="garret")
        act("travel", destination="loc.bml.gatehouse")
        act("travel", destination="loc.bml.barracks")
        act("resolve_encounter", encounter_id="encounter.bml.barracks", drain_by_hero={"sable": 18})
        act("retreat_to_bluff_overlook")
        act("travel", destination="loc.bmu.gate")
        act("travel", destination="loc.bm.temple")
        act("travel", destination="loc.bml.coven_landing")
        act("travel", destination="loc.bml.coven_shrine")
        restored = act("coven_marsh_restoration", hero_id="sable")
        assert restored["result"]["gold_delta"] == -60
        assert restored["session"]["state"]["heroes"][1]["hp_max_reduction"] == 0

        # 4. Return to Sanctum with Marsh-Ward Charm, defeat Darkheart, collect Orders, deliver & settle!
        act("travel", destination="loc.bml.coven_landing")
        act("travel", destination="loc.bm.temple")
        act("travel", destination="loc.bmu.gate")
        act("travel", destination="loc.bml.bluff_overlook")
        act("travel", destination="loc.bml.gatehouse")
        act("travel", destination="loc.bml.barracks")
        act("travel", destination="loc.bml.sanctum")
        act("activate_coven_ward_boon", encounter_id="encounter.bml.darkheart")
        act("resolve_encounter", encounter_id="encounter.bml.darkheart", drain_by_hero={"sable": 24})
        act("collect_document", item_id="item.bml.darkheart_orders", hero_id="garret")
        act("retreat_to_bluff_overlook")
        act("travel", destination="loc.bmu.gate")
        act("deliver_document", item_id="item.bml.conclave_ledger")
        act("deliver_document", item_id="item.bml.darkheart_orders")
        act("travel", destination="loc.bm.temple")
        final = act("settle_commission", mode="full")["session"]

        assert final["party_xp"] == 20500
        k1 = FactionLedgerState.model_validate(final["k1_factions"])
        validate_faction_ledger(k1, factions=BLACKMARSH_FACTIONS, declarations=BLACKMARSH_ALL_KNOWLEDGE)
        assert k1.knowledge["rumor.bm.13"].status == "refuted_false"
        assert k1.knowledge["fact.bm.0918.darkheart_broken"].status == "witnessed"
        assert k1.knowledge["fact.bm.0913.deep_vault_tally"].status == "witnessed"
        assert "report.bml.rumor13_refuted_ilvaren" in k1.witness_reports
        assert "report.bml.conclave_broken_rangers" in k1.witness_reports
        assert k1.standings["faction.bm.rangers"].reputation == 15
        assert k1.standings["faction.bm.greywood_court"].reputation == 20
        assert k1.standings["faction.bm.temple_thor"].reputation == 20  # 5 initial + 5 + 10

        # 5. Snapshot restore round-trip + bindings/presentation endpoints + disallowed action refusal
        r_restore = client.post("/legacy/slice1/start", json={"from_snapshot_json": final["snapshot_json"]})
        assert r_restore.status_code == 200 and r_restore.json()["party_xp"] == 20500
        assert client.get("/legacy/slice1/bindings").status_code == 200
        assert client.get("/legacy/slice1/presentation").status_code == 200
        assert client.post("/legacy/slice1/action", json={"method": "unknown_op"}).status_code == 400

        # 6. Live ?darkheart_wraith_demo=true placement via /game/init
        demo_resp = client.post("/game/init?darkheart_wraith_demo=true")
        assert demo_resp.status_code == 200
        units = {u["id"]: u for u in demo_resp.json()["units"]}
        assert "darkheart-1" in units
        assert units["darkheart-1"]["kind"] == "darkheart_wraith"
        assert units["darkheart-1"]["hp_max"] == 127
        assert units["darkheart-1"]["armor_class"] == 16


def test_legacy_campaign_adapter_rng_shutters_caches_partial_report_portraits_messages_rumor13(tmp_path):
    """Regressions for all 7 Legacy server bugs via live campaign adapter intents."""
    import random
    import re
    import campaign_api
    import campaign_api_models as m
    import campaign_manual_saves as manual
    import campaign_packages
    from adventure import district_state as d
    from adventure.campaign_store import CampaignStore
    from campaign_player import PlayerCampaignSession, project
    from models import CharacterDraft
    from srd.character import finalize_character, unit_from_character

    store = CampaignStore(tmp_path)
    ir, catalog, bindings, _ = campaign_packages.package()
    districts = campaign_packages.registered_districts()

    specs = [
        ("hero-fighter", "Bram", "fighter", "champion", "soldier"),
        ("hero-cleric", "Sera", "cleric", "life_domain", "acolyte"),
        ("hero-wizard", "Tamsin", "wizard", "evoker", "sage"),
        ("hero-rogue", "Corin", "rogue", "thief", "criminal"),
    ]
    records, units = {}, {}
    for idx, (hid, name, cls_id, subclass, bg) in enumerate(specs):
        rec = finalize_character(
            CharacterDraft(name=name, species_id="human", background_id=bg, class_id=cls_id),
            character_id=hid,
        )
        rec.class_level = 6
        rec.subclass = subclass
        rec.xp = 14000
        rec.gold_gp = 800 if idx == 0 else 0
        u = unit_from_character(rec, (0, 0), "N", unit_id=hid)
        rec.hp = rec.hp_max = u.hp = u.hp_max = 52
        records[hid], units[hid] = rec, u

    session = PlayerCampaignSession.create(
        store,
        ir,
        d.Party(records=records, units=units, currency_gp=800, xp_remainder=0),
        catalog=catalog,
        bindings=bindings,
        party_name="Legacy Fixes Party",
        districts=districts,
        rng=random.Random(42),
    )

    def arc(a: str, method: str, params: dict | None = None):
        req = m.IntentRequest(
            revision=session.state.revision,
            intent=m.RegionalArcIntent(type="regional_arc", arc=a, method=method, params=params or {}),
        )
        manual.record_event(session, req, campaign_api.dispatch)
        return project(session)

    # 1. Enter Legacy -> Rumor 13 is unheard; after Mara offers commission, Rumor 13 becomes rumor_heard.
    v = arc("hub", "enter_legacy")
    assert v.regional_arcs.legacy.rumor13_status == "unheard"
    v = arc("legacy", "offer_commission")
    assert v.regional_arcs.legacy.rumor13_status == "rumor_heard"
    v = arc("legacy", "accept_commission")

    # 2. Hostile Coven path: combat title is clean (not "Coven Shrine Hostile"), victory omits living-coven prose,
    #    Elder Maren's portrait disappears after defeat, and Coven Ward-Chest cache IS offered & claimable.
    arc("legacy", "travel", {"destination": "loc.bml.coven_landing"})
    v = arc("legacy", "travel", {"destination": "loc.bml.coven_shrine"})
    assert any(p.id == "maren" for p in v.regional_arcs.legacy.portraits)
    v_fight = arc("legacy", "start_tactical_combat", {"encounter_id": "encounter.bml.coven_shrine"})
    assert v_fight.regional_arcs.active_combat.title == "Atacyl's Surviving Coven"
    # Withdraw to test quick resolution + cache + portrait removal
    arc("hub", "retreat_active_combat")
    arc("legacy", "travel", {"destination": "loc.bml.coven_shrine"})
    v = arc("legacy", "resolve_encounter", {"encounter_id": "encounter.bml.coven_shrine"})
    assert not any(p.id == "maren" for p in v.regional_arcs.legacy.portraits)
    joined_msgs = " ".join(v.regional_arcs.legacy.messages)
    assert "Three gray-haired figures" not in joined_msgs
    assert "Victory in Atacyl's Surviving Coven" in joined_msgs
    coven_cache = next(a for a in v.regional_arcs.legacy.actions if a.method == "collect_cache")
    assert coven_cache.params["cache_id"] == "cache.bml.coven_chest"
    v = arc("legacy", "collect_cache", coven_cache.params)
    assert "180 gp" in " ".join(v.regional_arcs.legacy.messages)
    assert not any(a.method == "collect_cache" for a in v.regional_arcs.legacy.actions)

    # 3. Travel to Conclave Bluff Overlook -> Gatehouse.
    #    Test sun-shutter RNG advances across attempts AND reports roll/outcome feedback.
    arc("legacy", "travel", {"destination": "loc.bml.coven_landing"})
    arc("legacy", "travel", {"destination": "loc.bm.temple"})
    arc("legacy", "travel", {"destination": "loc.bmu.gate"})
    v = arc("legacy", "travel", {"destination": "loc.bml.bluff_overlook"})
    arc("legacy", "observe_location")
    v = arc("legacy", "travel", {"destination": "loc.bml.gatehouse"})

    # Interior Scout action is offered so fighting the coven does NOT lock out partial report!
    scout_act = next(a for a in v.regional_arcs.legacy.actions if a.method == "observe_location")
    v = arc("legacy", "observe_location")
    assert not any(a.method == "observe_location" for a in v.regional_arcs.legacy.actions)

    # Try sun-shutter with heroes using the persistent campaign RNG; verify roll/outcome feedback is present
    # and distinct rolls occur (not frozen at 15 every time).
    seen_rolls: list[int] = []
    shutter_acts = [a for a in v.regional_arcs.legacy.actions if a.method == "operate_sun_shutter" and a.enabled]
    assert shutter_acts
    for act_btn in shutter_acts:
        if any(s.shutter_id == "shutter.bml.gatehouse" and s.opened for s in v.regional_arcs.legacy.shutters):
            break
        v = arc("legacy", "operate_sun_shutter", act_btn.params)
        msg = " ".join(v.regional_arcs.legacy.messages)
        m_roll = re.search(r"rolled (\d+)", msg)
        assert m_roll is not None, f"Expected roll feedback in shutter message, got: {msg}"
        assert "vs DC" in msg
        assert "Wrench open the roof sun-shutter" not in msg
        seen_rolls.append(int(m_roll.group(1)))

    # 4. Resolve Gatehouse -> post-victory message omits pre-fight warning & shutters stop being offered!
    v = arc("legacy", "resolve_encounter", {"encounter_id": "encounter.bml.gatehouse"})
    gh_msgs = " ".join(v.regional_arcs.legacy.messages)
    assert "You may withdraw" not in gh_msgs
    assert "Victory in Conclave Gatehouse" in gh_msgs
    assert not any(a.method == "operate_sun_shutter" for a in v.regional_arcs.legacy.actions)

    # 5. Scriptorium: check shutter RNG produces varied rolls across requests, then resolve & claim cache.
    v = arc("legacy", "travel", {"destination": "loc.bml.scriptorium"})
    for act_btn in [a for a in v.regional_arcs.legacy.actions if a.method == "operate_sun_shutter" and a.enabled]:
        if any(s.shutter_id == "shutter.bml.scriptorium" and s.opened for s in v.regional_arcs.legacy.shutters):
            break
        v = arc("legacy", "operate_sun_shutter", act_btn.params)
        msg = " ".join(v.regional_arcs.legacy.messages)
        m_roll = re.search(r"rolled (\d+)", msg)
        assert m_roll is not None
        seen_rolls.append(int(m_roll.group(1)))
    assert len(set(seen_rolls)) > 1 or seen_rolls[0] != 15, f"Shutter RNG looks stuck at 15: {seen_rolls}"

    v = arc("legacy", "resolve_encounter", {"encounter_id": "encounter.bml.scriptorium"})
    assert not any(a.method == "operate_sun_shutter" for a in v.regional_arcs.legacy.actions)
    assert not any(p.id == "wraith" for p in v.regional_arcs.legacy.portraits)
    script_cache = next(a for a in v.regional_arcs.legacy.actions if a.method == "collect_cache")
    assert script_cache.params["cache_id"] == "cache.bml.scriptorium"
    v = arc("legacy", "collect_cache", script_cache.params)
    assert "140 gp" in " ".join(v.regional_arcs.legacy.messages)

    # 6. Retreat to Bluff Overlook message is clean prose (not choice label), and Temple offers Partial Report
    #    even though the party fought the coven instead of parleying!
    v = arc("legacy", "retreat_to_bluff_overlook")
    assert "safe daylight boundary; Short Rest available" not in " ".join(v.regional_arcs.legacy.messages)
    arc("legacy", "travel", {"destination": "loc.bmu.gate"})
    v = arc("legacy", "travel", {"destination": "loc.bm.temple"})
    partial_btn = next(a for a in v.regional_arcs.legacy.actions if a.id == "l1:settle_partial")
    v = arc("legacy", "settle_commission", partial_btn.params)
    assert v.regional_arcs.legacy.quests["quest.bml.conclave"] == "partial"

