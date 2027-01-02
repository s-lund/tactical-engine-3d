"""End-to-end tests for TKT-145 (Blackmarsh L4-L6 exploration spells) and TKT-147 (combat Divination & Secret Chest).

Canonical rules authority (rules/SRD_CC_v5.2.pdf; verbatim attribution in NOTICE):
- Spell Descriptions -> Divination (p. 125)
- Spell Descriptions -> Secret Chest (p. 160)
- Spell Descriptions -> All 52 Level 4-6 exploration spells (pp. 108-175)
- Spellcasting -> Casting a Spell -> Longer Casting Times & Rituals (p. 105)
"""
from __future__ import annotations

import json
from pathlib import Path
import random

import pytest

import campaign_api
import campaign_api_models as m
import campaign_manual_saves as manual
import campaign_packages
from adventure import district_services as services
from adventure import district_w5_spells
from adventure.campaign_state import CURRENT_SCHEMA, validate_snapshot
from adventure.campaign_store import CampaignStore
from adventure.district_state import Party
from campaign_player import PlayerCampaignSession, project
from models import (
    ArmAction,
    CastAction,
    CharacterDraft,
    ConfirmDeploymentAction,
    DecideAction,
    EndTurnAction,
    InitiativeOrderAction,
    MovePlayback,
    SettleCombatAction,
    SettleMoveAction,
)
from srd.character import finalize_character, unit_from_character
from srd.spell_matrix import extract
from srd.spells_l4_l6.secret_chest import DISMISS_ACTION_ID, RECALL_ACTION_ID

_SUBCLASSES = {
    "wizard": "evoker",
    "cleric": "life_domain",
    "druid": "circle_of_the_land",
    "fighter": "champion",
}

_PACKAGES_CACHE: tuple | None = None
_BASE_RECS_CACHE: list | None = None


def _packages():
    global _PACKAGES_CACHE
    if _PACKAGES_CACHE is None:
        ir, catalog, bindings, _ = campaign_packages.package()
        districts = campaign_packages.registered_districts()
        _PACKAGES_CACHE = (ir, catalog, bindings, districts)
    return _PACKAGES_CACHE


def _base_recs():
    global _BASE_RECS_CACHE
    if _BASE_RECS_CACHE is None:
        _BASE_RECS_CACHE = [
            finalize_character(
                CharacterDraft(name="Aldric", species_id="human", background_id="sage", class_id="wizard"),
                character_id="hero-wiz",
            ),
            finalize_character(
                CharacterDraft(
                    name="Mara",
                    species_id="human",
                    background_id="acolyte",
                    class_id="cleric",
                    divine_order="thaumaturge",
                ),
                character_id="hero-clr",
            ),
            finalize_character(
                CharacterDraft(
                    name="Rowan",
                    species_id="human",
                    background_id="sage",
                    class_id="druid",
                    primal_order="magician",
                ),
                character_id="hero-drd",
            ),
            finalize_character(
                CharacterDraft(name="Bram", species_id="human", background_id="soldier", class_id="fighter"),
                character_id="hero-ftr",
            ),
        ]
    return [r.model_copy(deep=True) for r in _BASE_RECS_CACHE]


def _build_party(
    spells: tuple[str, ...],
    *,
    gold: int = 10000,
    dead_ally: bool = False,
    hurt_ally: bool = False,
    hp_drain: bool = False,
    with_familiar: bool = False,
) -> Party:
    recs = _base_recs()
    for rec in recs:
        rec.class_level = 11
        rec.subclass = _SUBCLASSES[rec.class_id]
        rec.hp = rec.hp_max = 60
        rec.gold_gp = 0
    recs[0].gold_gp = gold
    units = {}
    for rec in recs:
        u = unit_from_character(rec, (0, 0), "N", unit_id=rec.id)
        u.class_level = 11
        u.subclass = rec.subclass
        u.hp = u.hp_max = 60
        for lvl in range(1, 7):
            setattr(u, f"spell_slots_{lvl}", 3)
            setattr(u, f"spell_slots_{lvl}_max", 3)
        if rec.id != "hero-ftr":
            for sp in spells:
                if sp not in u.granted_abilities:
                    u.granted_abilities.append(sp)
                if u.spell_selection is not None and sp not in u.spell_selection.prepared:
                    u.spell_selection.prepared.append(sp)
        units[rec.id] = u
    if dead_ally:
        units["hero-ftr"].hp = 0
        units["hero-ftr"].dead = True
        units["hero-ftr"].death_round = 0
        recs[3].hp = 0
    elif hurt_ally:
        units["hero-ftr"].hp = 20
        recs[3].hp = 20
    if hp_drain:
        units["hero-ftr"].hp_max = 45
        units["hero-ftr"].hp = 45
        units["hero-ftr"].hp_max_reduction = 15
        recs[3].hp_max = 45
        recs[3].hp = 45
        recs[3].hp_max_reduction = 15
    if with_familiar:
        units["hero-wiz"].familiar_state = {
            "active": True,
            "dismissed": False,
            "form": "owl",
            "creature_type": "fey",
            "source": "find_familiar",
        }
    return Party(records={r.id: r for r in recs}, units=units, currency_gp=gold)


def _new_campaign(tmp_path: Path, spells: tuple[str, ...], **party_kwargs):
    ir, catalog, bindings, districts = _packages()
    store = CampaignStore(tmp_path)
    sess = PlayerCampaignSession.create(
        store,
        ir,
        _build_party(spells, **party_kwargs),
        catalog=catalog,
        bindings=bindings,
        party_name="Blackmarsh L4-L6 Test",
        districts=districts,
        rng=random.Random(42),
    )
    return sess, store


def _resume(store: CampaignStore, instance_id: str) -> PlayerCampaignSession:
    ir, catalog, bindings, districts = _packages()
    return PlayerCampaignSession.resume(
        store,
        instance_id,
        ir,
        catalog=catalog,
        bindings=bindings,
        districts=districts,
    )


def _matrix_exploration_spells() -> list[str]:
    matrix = Path(extract.__file__).parent
    facts = json.loads((matrix / "facts.json").read_text(encoding="utf-8"))["spells"]
    rows = [
        r for p in sorted((matrix / "rows").glob("*.json"))
        for r in (json.loads(p.read_text(encoding="utf-8")),)
        if int(facts[r["id"]]["level"]) in (4, 5, 6)
    ]
    return sorted(r["id"] for r in rows if r["contexts"]["exploration"]["status"] == "supported")


def test_all_52_l4_l6_exploration_spells_offer_cast_validate_and_persist_in_blackmarsh(tmp_path: Path) -> None:
    """TKT-145: Every single one of the 52 L4-L6 exploration spells offers, casts, validates & saves in Blackmarsh."""
    exp_spells = _matrix_exploration_spells()
    assert len(exp_spells) == 52
    assert set(exp_spells) == district_w5_spells.ALL_DISTRICT_L4_L6_EXPLORATION_SPELLS

    sess, store = _new_campaign(tmp_path, ("divination",))
    baseline = sess.state.model_copy(deep=True)

    for sp in exp_spells:
        loc = "loc.bm.harbor"
        visited_extra: tuple[str, ...] = ()
        if sp in ("move_earth", "commune_with_nature", "geas"):
            loc = "loc.bm.landing"
        elif sp == "transport_via_plants":
            loc = "loc.bm.landing"
            visited_extra = ("loc.bm.harbor",)
        elif sp == "find_the_path":
            visited_extra = ("loc.bm.temple",)

        st = baseline.model_copy(deep=True)
        st.revision = sess.state.revision
        st.party = _build_party(
            (sp,),
            dead_ally=(sp in ("raise_dead", "reincarnate")),
            hurt_ally=(sp in ("heal", "mass_cure_wounds")),
            hp_drain=(sp == "greater_restoration"),
            with_familiar=(sp == "planar_binding"),
        )
        st.location = loc
        st.known_locations.add(loc)
        st.visited_locations.add(loc)
        for extra in visited_extra:
            st.known_locations.add(extra)
            st.visited_locations.add(extra)
        if sp == "transport_via_plants":
            for u in st.party.units.values():
                u.spell_modifiers.setdefault("seen_plants", {})["loc.bm.harbor"] = "blackmarsh_opening"

        sess._work.state = st
        sess._work.rng = random.Random(42)

        view = project(sess)
        svc_rows = [s for s in view.services if s.intent.type == "utility_spell" and s.intent.spell == sp]
        assert svc_rows, f"{sp} was not offered in Blackmarsh services"
        enabled = [s for s in svc_rows if s.enabled]
        assert enabled, f"{sp} had no enabled rows: {[r.reason for r in svc_rows[:3]]}"

        pick = enabled[0]
        assert pick.icon, f"{sp} missing icon"
        sess.cast_utility(
            pick.intent.hero,
            pick.intent.spell,
            mode=pick.intent.mode,
            target=pick.intent.target,
            expected_revision=sess.state.revision,
        )

        # Follow up to 2 multi-step active choices when a spell opens a prompt/portal/acquire step.
        view2 = project(sess)
        for _ in range(2):
            active_rows = [
                s
                for s in view2.services
                if s.intent.type == "utility_spell"
                and s.intent.spell == sp
                and s.category == "utility:active"
                and s.enabled
                and "cancel" not in s.id.lower()
                and "decline" not in s.id.lower()
                and ":end" not in s.id.lower()
                and ":dismiss" not in s.id.lower()
                and ":destroy_replica" not in s.id.lower()
            ]
            if not active_rows:
                break
            pick2 = active_rows[0]
            sess.cast_utility(
                pick2.intent.hero,
                pick2.intent.spell,
                mode=pick2.intent.mode,
                target=pick2.intent.target,
                expected_revision=sess.state.revision,
            )
            view2 = project(sess)

        saved = store.get(sess.instance_id)
        assert saved.schema_version == CURRENT_SCHEMA and CURRENT_SCHEMA >= 13
        validate_snapshot(saved.snapshot, sess)

    reloaded = _resume(store, sess.instance_id)
    assert project(reloaded).id == sess.instance_id


def test_blackmarsh_divination_cancel_repeat_risk_reload_and_long_rest_reset(tmp_path: Path) -> None:
    """Divination in Blackmarsh: cancel-before-spend, 25 gp spend, SQLite reload, and Long Rest reset (SRD p. 125)."""
    sess, store = _new_campaign(tmp_path, ("divination",), gold=500)

    view = project(sess)
    open_paid = next(
        s
        for s in view.services
        if s.intent.type == "utility_spell"
        and s.intent.spell == "divination"
        and s.intent.hero == "hero-clr"
        and ":paid" in (s.intent.target or "")
    )
    assert open_paid.enabled

    # 1. Open topic menu -> active choices appear in utility:active -> Cancel spends nothing.
    sess.cast_utility(
        open_paid.intent.hero,
        open_paid.intent.spell,
        mode=open_paid.intent.mode,
        target=open_paid.intent.target,
        expected_revision=sess.state.revision,
    )
    v_open = project(sess)
    active = [s for s in v_open.services if s.category == "utility:active" and s.intent.type == "utility_spell"]
    assert len(active) >= 2
    cancel = next(s for s in active if "cancel" in s.id.lower())
    sess.cast_utility(
        cancel.intent.hero,
        cancel.intent.spell,
        mode=cancel.intent.mode,
        target=cancel.intent.target,
        expected_revision=sess.state.revision,
    )
    assert sess.state.party.currency_gp == 500
    assert sess.state.party.units["hero-clr"].spell_slots_4 == 3
    assert sess.state.party.units["hero-clr"].feature_uses.get("divination_casts", 0) == 0

    # 2. Open again and ask a topic -> spends 25 gp + L4 slot + increments repeat counter.
    sess.cast_utility(
        open_paid.intent.hero,
        open_paid.intent.spell,
        mode=open_paid.intent.mode,
        target=open_paid.intent.target,
        expected_revision=sess.state.revision,
    )
    v_open2 = project(sess)
    topic = next(
        s
        for s in v_open2.services
        if s.category == "utility:active"
        and s.intent.type == "utility_spell"
        and "cancel" not in s.id.lower()
    )
    sess.cast_utility(
        topic.intent.hero,
        topic.intent.spell,
        mode=topic.intent.mode,
        target=topic.intent.target,
        expected_revision=sess.state.revision,
    )
    assert sess.state.party.currency_gp == 475
    assert sess.state.party.units["hero-clr"].spell_slots_4 == 2
    assert sess.state.party.units["hero-clr"].feature_uses["divination_casts"] == 1
    assert any("Divination" in msg.text or "omen" in msg.text.lower() or "Blackmarsh" in msg.text for msg in project(sess).view.messages)

    # 3. Reload from SQLite and confirm repeat counter persisted.
    reloaded = _resume(store, sess.instance_id)
    assert reloaded.state.party.currency_gp == 475
    assert reloaded.state.party.units["hero-clr"].feature_uses["divination_casts"] == 1

    # 4. Travel to Scholar's Inn (loc.bm.inn) and take a Long Rest -> repeat counter resets cleanly.
    reloaded._work.state.location = "loc.bm.inn"
    reloaded._work.state.known_locations.add("loc.bm.inn")
    reloaded._work.state.visited_locations.add("loc.bm.inn")
    reloaded.rest("long", expected_revision=reloaded.state.revision)
    assert reloaded.state.party.units["hero-clr"].feature_uses.get("divination_casts", 0) == 0


def test_blackmarsh_teleportation_circle_portal_persists_and_travels(tmp_path: Path) -> None:
    """Teleportation Circle opens a portal to Temple of Thor, survives reload, and moves the party (SRD pp. 168-169)."""
    sess, store = _new_campaign(tmp_path, ("teleportation_circle",), gold=500)
    assert sess.state.location == "loc.bm.harbor"

    view = project(sess)
    open_tc = next(
        s
        for s in view.services
        if s.intent.type == "utility_spell"
        and s.intent.spell == "teleportation_circle"
        and ":open" in (s.intent.target or "")
    )
    sess.cast_utility(
        open_tc.intent.hero,
        open_tc.intent.spell,
        mode=open_tc.intent.mode,
        target=open_tc.intent.target,
        expected_revision=sess.state.revision,
    )
    v_menu = project(sess)
    cast_temple = next(
        s
        for s in v_menu.services
        if s.intent.type == "utility_spell"
        and s.intent.spell == "teleportation_circle"
        and s.category == "utility:active"
        and "circle.blackmarsh.temple" in (s.intent.target or "")
    )
    sess.cast_utility(
        cast_temple.intent.hero,
        cast_temple.intent.spell,
        mode=cast_temple.intent.mode,
        target=cast_temple.intent.target,
        expected_revision=sess.state.revision,
    )
    assert sess.state.party.currency_gp == 450

    # Reload from SQLite before stepping through the shimmering portal.
    reloaded = _resume(store, sess.instance_id)
    v2 = project(reloaded)
    enter = next(
        s
        for s in v2.services
        if s.intent.type == "utility_spell"
        and s.intent.spell == "teleportation_circle"
        and s.category == "utility:active"
        and s.enabled
    )
    reloaded.cast_utility(
        enter.intent.hero,
        enter.intent.spell,
        mode=enter.intent.mode,
        target=enter.intent.target,
        expected_revision=reloaded.state.revision,
    )
    assert reloaded.state.location == "loc.bm.temple"
    assert "loc.bm.temple" in reloaded.state.known_locations
    assert "loc.bm.temple" in reloaded.state.visited_locations
    validate_snapshot(store.get(reloaded.instance_id).snapshot, reloaded)


def test_blackmarsh_clock_ticking_split_and_greater_restoration_cross_recovery(tmp_path: Path) -> None:
    """Verify pre-increment, post-increment, and delta timers tick accurately on elapse, plus Greater Restoration recovery."""
    sess, store = _new_campaign(tmp_path, ("arcane_eye", "passwall", "faithful_hound", "greater_restoration"), gold=500)

    # Cast Arcane Eye (1h = 600 rds, pre-increment), Passwall (1h = 600 rds, delta), Faithful Hound (8h = 4800 rds, post-increment).
    for sp in ("arcane_eye", "passwall", "faithful_hound"):
        v = project(sess)
        pick = next(s for s in v.services if s.intent.type == "utility_spell" and s.intent.spell == sp and s.enabled)
        sess.cast_utility(
            pick.intent.hero,
            pick.intent.spell,
            mode=pick.intent.mode,
            target=pick.intent.target,
            expected_revision=sess.state.revision,
        )

    bag_before = district_w5_spells._load_w5_bag(sess.state)
    assert "arcane_eye" in bag_before["equipment_state"]
    assert bag_before["equipment_state"].get("passwall_passages")
    assert any(u.spell_modifiers.get("faithful_hound", {}).get("active") for u in sess.state.party.units.values())

    # Advance 700 rounds: Arcane Eye & Passwall expire; Faithful Hound (8h = 4800 rds) stays active!
    services.elapse(sess._work.state, 700, sess._work.rng, program=sess.program, work=sess._work)
    bag_mid = district_w5_spells._load_w5_bag(sess._work.state)
    assert "arcane_eye" not in bag_mid["equipment_state"]
    assert not bag_mid["equipment_state"].get("passwall_passages")
    assert any(u.spell_modifiers.get("faithful_hound", {}).get("active") for u in sess._work.state.party.units.values())

    # Advance another 4200 rounds: Faithful Hound expires too.
    services.elapse(sess._work.state, 4200, sess._work.rng, program=sess.program, work=sess._work)
    assert not any(u.spell_modifiers.get("faithful_hound") for u in sess._work.state.party.units.values())

    # Greater Restoration in Blackmarsh cures Contact Other Plane madness + Exhaustion.
    wiz = sess._work.state.party.units["hero-wiz"]
    wiz.status_sources.append({
        "spell": "contact_other_plane",
        "source": "hero-wiz",
        "side": "player",
        "conditions": ["incapacitated"],
        "rounds": 4800,
        "concentration": False,
        "slot": 5,
    })
    wiz.conditions.append("incapacitated")
    wiz.feature_uses["exhaustion"] = 2
    v_gr = project(sess)
    gr_row = next(
        s
        for s in v_gr.services
        if s.intent.type == "utility_spell"
        and s.intent.spell == "greater_restoration"
        and s.intent.target == "hero-wiz"
        and s.enabled
    )
    sess.cast_utility(
        gr_row.intent.hero,
        gr_row.intent.spell,
        mode=gr_row.intent.mode,
        target=gr_row.intent.target,
        expected_revision=sess.state.revision,
    )
    wiz_after = sess.state.party.units["hero-wiz"]
    assert not any(e.get("spell") == "contact_other_plane" for e in wiz_after.status_sources)
    assert wiz_after.feature_uses.get("exhaustion", 0) == 1
    validate_snapshot(store.get(sess.instance_id).snapshot, sess)


def test_blackmarsh_combat_divination_and_secret_chest_end_to_end_tkt147(tmp_path: Path) -> None:
    """TKT-147 end-to-end inside a real Blackmarsh district battle + aftermath + SQLite resume."""
    sess, store = _new_campaign(tmp_path, ("divination", "secret_chest"), gold=6000)

    # 1. Acquire linked 5,000 GP chest + 50 GP Tiny replica in Blackmarsh exploration.
    v0 = project(sess)
    acquire = next(
        s
        for s in v0.services
        if s.intent.type == "utility_spell"
        and s.intent.spell == "secret_chest"
        and s.intent.hero == "hero-wiz"
        and ":acquire" in (s.intent.target or "")
    )
    assert acquire.enabled
    sess.cast_utility(
        acquire.intent.hero,
        acquire.intent.spell,
        mode=acquire.intent.mode,
        target=acquire.intent.target,
        expected_revision=sess.state.revision,
    )
    assert sess.state.party.currency_gp == 950

    # 2. Unlock lighthouse charter, travel to Lighthouse Landing (loc.bm.landing) and enter real Blackmarsh combat.
    sess._work.state.flags["flag.bm.charter_unlocked"] = True
    sess.travel("route.bm.charter", expected_revision=sess.state.revision)
    assert sess.state.location == "loc.bm.landing"
    sess.execute("action.bm.attack_scavengers", expected_revision=sess.state.revision, confirmed=True)
    assert sess.state.mode == "combat"
    sess.combat(ConfirmDeploymentAction(), expected_revision=sess.state.revision)

    # Helper to settle playback/initiative ties.
    def _settle() -> None:
        for _ in range(25):
            cs = sess.combat_state()
            if cs is None:
                break
            if cs.initiative_ties:
                sess.combat(InitiativeOrderAction(unit_ids=list(cs.initiative_ties[0])), expected_revision=sess.state.revision)
                continue
            if cs.playback is not None:
                action = SettleMoveAction() if isinstance(cs.playback, MovePlayback) else SettleCombatAction()
                sess.combat(action, expected_revision=sess.state.revision)
                continue
            break

    _settle()
    game = sess._work.game
    assert game is not None

    # Put Cleric up first for 1-Action combat Divination.
    game.initiative_order = ["hero-clr", "hero-wiz", *(u for u in game.initiative_order if u not in {"hero-clr", "hero-wiz"})]
    game.turn_index = 0
    game.active_unit_id = game.selected_unit_id = "hero-clr"
    game.active_side = "player"
    game.units["hero-clr"].action_available = True
    game.units["hero-clr"].leveled_spell_this_turn = False
    game._spell_slot_turn.paid_casts.clear()

    # 3a. Cleric opens Divination in combat -> Skip cancels with zero spend.
    sess.combat(CastAction(unit_id="hero-clr", ability_id="divination", slot_level=4, confirm=True), expected_revision=sess.state.revision)
    cs = sess.combat_state()
    assert cs is not None and cs.pending_decision is not None and cs.pending_decision.label == "Divination"
    sess.combat(DecideAction(decision_id=cs.pending_decision.id, option_id="skip"), expected_revision=sess.state.revision)
    assert sess._work.game.units["hero-clr"].spell_slots_4 == 3
    assert sess._work.game.units["hero-clr"].action_available is True

    # 3b. Cleric casts Divination and picks strongest_threat -> spends L4 slot + Action, increments shared counter.
    sess.combat(CastAction(unit_id="hero-clr", ability_id="divination", slot_level=4, confirm=True), expected_revision=sess.state.revision)
    cs = sess.combat_state()
    assert cs is not None and cs.pending_decision is not None
    sess.combat(DecideAction(decision_id=cs.pending_decision.id, option_id="strongest_threat"), expected_revision=sess.state.revision)
    _settle()
    clr = sess._work.game.units["hero-clr"]
    assert clr.spell_slots_4 == 2
    assert clr.action_available is False
    assert clr.feature_uses["divination_casts"] == 1
    assert clr.spell_modifiers["divination_last_finding"]["answered"] is True

    # 4. Switch turn to Wizard -> 1-Action Secret Chest -> Recall Secret Chest -> Dismiss Secret Chest!
    game = sess._work.game
    game.active_unit_id = game.selected_unit_id = "hero-wiz"
    game.turn_index = 1
    game.active_side = "player"
    wiz = game.units["hero-wiz"]
    wiz.action_available = True
    wiz.leveled_spell_this_turn = False
    game._spell_slot_turn.paid_casts.clear()

    sess.combat(CastAction(unit_id="hero-wiz", ability_id="secret_chest", slot_level=4, confirm=True), expected_revision=sess.state.revision)
    _settle()
    wiz = sess._work.game.units["hero-wiz"]
    assert wiz.spell_slots_4 == 2
    assert wiz.spell_modifiers["secret_chest"]["state"] == "ethereal"

    # Next turn: Recall Secret Chest (Magic action, 0 slots) onto adjacent unoccupied ground tile.
    wiz.action_available = True
    wiz.leveled_spell_this_turn = False
    game._spell_slot_turn.paid_casts.clear()
    sess.combat(ArmAction(unit_id="hero-wiz", action_id=RECALL_ACTION_ID), expected_revision=sess.state.revision)
    cs = sess.combat_state()
    assert cs is not None and cs.area_aim_tiles
    aim = cs.area_aim_tiles[0]
    sess.combat(
        CastAction(unit_id="hero-wiz", ability_id=RECALL_ACTION_ID, target=aim, confirm=True),
        expected_revision=sess.state.revision,
    )
    _settle()
    wiz = sess._work.game.units["hero-wiz"]
    assert wiz.spell_slots_4 == 2  # 0 slots spent!
    assert wiz.spell_modifiers["secret_chest"]["state"] == "recalled"
    assert wiz.spell_modifiers["secret_chest"]["arena_spot"] == [aim.x, aim.y]

    # Next turn: Dismiss Secret Chest (Magic action, 0 slots) back to Ethereal Plane.
    wiz.action_available = True
    sess.combat(CastAction(unit_id="hero-wiz", ability_id=DISMISS_ACTION_ID), expected_revision=sess.state.revision)
    _settle()
    wiz = sess._work.game.units["hero-wiz"]
    assert wiz.spell_slots_4 == 2
    assert wiz.spell_modifiers["secret_chest"]["state"] == "ethereal"
    assert "arena_spot" not in wiz.spell_modifiers["secret_chest"]

    # 5. Finish the encounter cleanly through real `sess.combat(...)` aftermath + combat_resolved callback + SQLite reload.
    game = sess._work.game
    for u in game.units.values():
        if u.controller == "ai":
            u.hp = 0
            u.dead = True
            u.surrendered = True
    sess.combat(EndTurnAction(), expected_revision=sess.state.revision)
    assert sess.state.mode == "explore"
    assert sess.state.party.units["hero-clr"].spell_slots_4 == 2
    assert sess.state.party.units["hero-clr"].feature_uses["divination_casts"] == 1
    assert sess.state.party.units["hero-wiz"].spell_modifiers["secret_chest"]["state"] == "ethereal"
    assert "arena_spot" not in sess.state.party.units["hero-wiz"].spell_modifiers["secret_chest"]
    # Persist exploration recall & reload through SQLite.
    sess.cast_utility("hero-wiz", "secret_chest", mode="w5", target="spell-w5:secret_chest:hero-wiz:recall", expected_revision=sess.state.revision)
    reloaded = _resume(store, sess.instance_id)
    assert reloaded.state.party.units["hero-wiz"].spell_modifiers["secret_chest"]["state"] == "recalled"
    assert reloaded.state.party.units["hero-clr"].feature_uses["divination_casts"] == 1
    validate_snapshot(store.get(reloaded.instance_id).snapshot, reloaded)


def test_manual_save_branch_replay_with_bridged_l4_l6_spell(tmp_path: Path) -> None:
    """Manual save + branch replay via campaign_api.dispatch cleanly replays bridged L4-L6 UtilitySpell intents."""
    sess, store = _new_campaign(tmp_path, ("legend_lore",), gold=500)
    v = project(sess)
    row = next(
        s
        for s in v.services
        if s.intent.type == "utility_spell" and s.intent.spell == "legend_lore" and s.enabled
    )
    req = m.IntentRequest(revision=sess.state.revision, intent=row.intent)
    manual.record_event(sess, req, campaign_api.dispatch)
    assert sess.state.party.currency_gp == 250

    summary = manual.write(
        sess,
        manual.SaveRequest(name="Blackmarsh Legend Lore Checkpoint", revision=sess.state.revision),
        tmp_path,
    )
    branched, bview = manual.load_branch(
        summary.id,
        tmp_path,
        store,
        campaign_api.dispatch,
        join_registered=campaign_api.join_registered,
    )
    assert bview.id == branched.instance_id
    assert branched.state.party.currency_gp == 250
    bag = district_w5_spells._load_w5_bag(branched.state)
    assert len(bag["equipment_state"].get("legend_lore_findings", [])) == 1
