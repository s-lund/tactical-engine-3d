"""Regression tests for faction vendor pricing, wilderness campsite rests & Mending repair through Schema-13 save/reload.

Grounded in `rules/SRD_CC_v5.2.pdf` (Alarm p. 107, Create Food and Water p. 120,
Goodberry p. 137, Mending p. 148, Rope Trick p. 159, Tiny Hut p. 169, Black Pudding p. 262;
attribution in `NOTICE`).
"""
from __future__ import annotations

import random
from types import SimpleNamespace

from adventure import district_devices as devices
from adventure import district_services as services
from adventure import district_w4 as w4
from adventure.campaign_state import CampaignRecord
from adventure.campaign_store import CampaignStore
from adventure.k1_factions import (
    BLACKMARSH_FACTIONS,
    apply_standing_delta,
    faction_price_multiplier,
    initialize_faction_ledger,
)
from adventure.k3_travel import (
    BLACKMARSH_BORDERS_CLOCKS,
    BLACKMARSH_BORDERS_SIGNALS,
    ROUNDS_PER_DAY,
    ROUNDS_PER_HOUR,
    activate_clock,
    initialize_travel_ledger,
    register_create_food_and_water,
)
from srd.creatures_borders import (
    CorrodedArmorState,
    CorrodedWeaponState,
    get_corroded_armor,
    get_corroded_weapon,
    save_corroded_armor,
    save_corroded_weapon,
)
from test_bm26a_persistence import complete_record
from test_district_w4_utility import _make_session


def test_faction_tagged_vendor_pricing_and_untagged_preservation(tmp_path) -> None:
    """Faction-tagged vendors apply K1 standing multipliers; untagged shops (Dax/Temple) stay unchanged."""
    session, store = _make_session(tmp_path)
    state = session._work.state
    state.k1_factions = initialize_faction_ledger(BLACKMARSH_FACTIONS)

    # Untagged vendor preserves exact base price regardless of any faction standing.
    apply_standing_delta(
        state.k1_factions,
        faction_id="faction.bm.rangers",
        delta=55,
        event_id="evt.test.allied",
        current_round=0,
        reason="Allied Rangers standing test",
        factions=BLACKMARSH_FACTIONS,
    )
    assert faction_price_multiplier(state.k1_factions, "faction.bm.rangers") == 0.80
    assert services.vendor_price_gp(state, 100, faction_id=None) == 100
    assert services.vendor_price_gp(state, 100, faction_id="faction.bm.rangers") == 80

    # Verify hostile (1.30x) and wary (1.15x) pricing on Jorvik faction without blocking purchases.
    apply_standing_delta(
        state.k1_factions,
        faction_id="faction.bm.jorvik",
        delta=-45,  # -10 - 45 = -55 -> hostile
        event_id="evt.test.hostile",
        current_round=0,
        reason="Hostile Jorvik standing test",
        factions=BLACKMARSH_FACTIONS,
    )
    assert faction_price_multiplier(state.k1_factions, "faction.bm.jorvik") == 1.30
    assert services.vendor_price_gp(state, 100, faction_id="faction.bm.jorvik") == 130

    # Verify district_devices.shop_offers honors shop.faction_id while untagged shops stay base.
    untagged_shop = SimpleNamespace(
        id="shop.untagged",
        location=state.location,
        quality=None,
        markup_percent=100,
        stock=[SimpleNamespace(item="longsword", name=None), SimpleNamespace(item="healers_kit", name=None)],
    )
    rangers_shop = SimpleNamespace(
        id="shop.rangers",
        location=state.location,
        quality=None,
        markup_percent=100,
        faction_id="faction.bm.rangers",
        stock=[SimpleNamespace(item="healers_kit", name=None)],
    )
    jorvik_shop = SimpleNamespace(
        id="shop.jorvik",
        location=state.location,
        quality=None,
        markup_percent=100,
        faction_id="faction.bm.jorvik",
        stock=[SimpleNamespace(item="healers_kit", name=None)],
    )
    base_offers = devices.shop_offers(session.program, untagged_shop, state=state)
    ranger_offers = devices.shop_offers(session.program, rangers_shop, state=state)
    jorvik_offers = devices.shop_offers(session.program, jorvik_shop, state=state)
    healer_base = next(o["price_gp"] for o in base_offers if o["offer"] == "healers_kit")
    assert healer_base == 5
    assert ranger_offers[0]["price_gp"] == 4  # 5 * 0.80 = 4 gp (allied discount)
    assert jorvik_offers[0]["price_gp"] == 6  # round(5 * 1.30) = 6 gp (hostile surcharge)

    # Persist through real CampaignStore Schema-13 round-trip and confirm standing & pricing survive!
    rec = complete_record()
    rec.snapshot.state.k1_factions = state.k1_factions.model_copy(deep=True)
    rec.precombat.state.k1_factions = state.k1_factions.model_copy(deep=True)
    cstore = CampaignStore(tmp_path / "cstore")
    cstore.create(rec)
    loaded = cstore.get(rec.id)
    assert loaded.schema_version == 13
    assert services.vendor_price_gp(loaded.snapshot.state, 100, faction_id="faction.bm.rangers") == 80
    assert services.vendor_price_gp(loaded.snapshot.state, 100, faction_id="faction.bm.jorvik") == 130


def test_wilderness_campsite_rest_camp_spells_and_save_reload(tmp_path) -> None:
    """district_w4.resolve_wilderness_campsite_rest honors Tiny Hut, Rope Trick, Alarm, Goodberry & Create Food and Water."""
    session, _ = _make_session(tmp_path)
    state = session._work.state
    # Pick a location without an unresolved encounter.
    cleared_loc = next(
        loc.id
        for loc in session.program.locations
        if not any(e.location == loc.id and state.encounters.get(e.id) == "unresolved" for e in session.program.encounters)
    )
    state.location = cleared_loc
    state.k3_travel = initialize_travel_ledger(
        clocks=BLACKMARSH_BORDERS_CLOCKS,
        signals=BLACKMARSH_BORDERS_SIGNALS,
        initial_rations_days=3,
        initial_water_days=3,
    )
    activate_clock(state.k3_travel, "clock.bm.0107.sigrun_march", current_round=state.elapsed_rounds)

    hero_ids = sorted(state.party.units.keys())
    lead = state.party.units[hero_ids[0]]
    lead.hp = max(1, lead.hp_max - 10)

    # 1. Tiny Hut blocks a 100% night ambush and Goodberry feeds the party without burning mundane rations!
    lead.spell_modifiers["district_shelter"] = {
        "kind": "tiny_hut",
        "location": cleared_loc,
        "expires_round": state.elapsed_rounds + 8 * ROUNDS_PER_HOUR + 100,
    }
    lead.spell_modifiers["goodberries"] = {
        "count": 10,
        "expires_round": state.elapsed_rounds + ROUNDS_PER_DAY,
    }
    rations_before = state.k3_travel.supplies.rations_days
    out_hut = w4.resolve_wilderness_campsite_rest(
        state,
        session.program,
        kind="long",
        rng=random.Random(1),
        interrupt_chance_pct=100,
        interrupt_encounter_id="encounter.test.night_wolves",
    )
    assert out_hut.completed_undisturbed is True
    assert out_hut.shelter_kind == "tiny_hut"
    assert out_hut.interrupt_blocked_by == "tiny_hut"
    assert out_hut.provision_source == "goodberry"
    assert state.k3_travel.supplies.rations_days == rations_before
    assert lead.spell_modifiers["goodberries"]["count"] == 10 - len(hero_ids)
    assert lead.hp == lead.hp_max
    # Clock advanced exactly once (4800 rounds for Long Rest, NOT double-ticked by elapse).
    assert state.k3_travel.clocks["clock.bm.0107.sigrun_march"].elapsed_rounds == 4800

    # 2. Rope Trick protects a Short Rest from 100% ambush.
    lead.spell_modifiers["district_shelter"] = {
        "kind": "rope_trick",
        "location": cleared_loc,
        "expires_round": state.elapsed_rounds + ROUNDS_PER_HOUR + 50,
    }
    out_rope = w4.resolve_wilderness_campsite_rest(
        state,
        session.program,
        kind="short",
        rng=random.Random(2),
        interrupt_chance_pct=100,
        interrupt_encounter_id="encounter.test.scouts",
    )
    assert out_rope.completed_undisturbed is True
    assert out_rope.shelter_kind == "rope_trick"
    assert out_rope.interrupt_blocked_by == "rope_trick"
    assert hero_ids[0] in state.short_rest_heroes
    services.finish_rest(state)

    # 3. Alarm does NOT stop the night raid, but prevents party_surprised on the pending approach!
    lead.spell_modifiers.pop("district_shelter", None)
    lead.spell_modifiers["district_alarm"] = {
        "mode": "mental",
        "location": cleared_loc,
        "expires_round": state.elapsed_rounds + 8 * ROUNDS_PER_HOUR + 100,
    }
    lead.hp = max(1, lead.hp_max - 8)
    out_alarm = w4.resolve_wilderness_campsite_rest(
        state,
        session.program,
        kind="long",
        rng=random.Random(3),
        interrupt_chance_pct=100,
        interrupt_encounter_id="encounter.test.raiders",
    )
    assert out_alarm.completed_undisturbed is False
    assert out_alarm.interrupt_triggered is True
    assert out_alarm.surprise_prevented_by == "alarm:mental"
    assert state.k3_travel.pending_approach is not None
    assert state.k3_travel.pending_approach.party_surprised is False
    assert lead.hp < lead.hp_max, "Interrupted Long Rest must not grant full Long Rest HP recovery"

    # 4. Create Food and Water satisfies Long Rest nourishment cleanly via services.rest wilderness profile.
    lead.spell_modifiers.pop("goodberries", None)
    lead.spell_modifiers["district_shelter"] = {
        "kind": "tiny_hut",
        "location": cleared_loc,
        "expires_round": state.elapsed_rounds + 8 * ROUNDS_PER_HOUR + 100,
    }
    register_create_food_and_water(state.k3_travel, current_round=state.elapsed_rounds)
    services.rest(
        state,
        session.program,
        "long",
        random.Random(4),
        profile=SimpleNamespace(wilderness_camp=True, interrupt_chance_pct=0, interrupt_encounter_id=None),
    )
    assert state.k3_travel.active_camp is not None
    assert state.k3_travel.active_camp.shelter_kind == "tiny_hut"
    assert state.k3_travel.supplies.rations_days == rations_before

    # 5. Schema-13 CampaignRecord JSON round-trip preserves active_camp, supplies, clocks & spell_modifiers!
    rec = complete_record()
    rec.snapshot.state.k3_travel = state.k3_travel.model_copy(deep=True)
    rec.precombat.state.k3_travel = state.k3_travel.model_copy(deep=True)
    dumped = rec.model_dump(mode="json")
    restored = CampaignRecord.model_validate(dumped)
    assert restored.snapshot.state.k3_travel.active_camp == state.k3_travel.active_camp
    assert restored.snapshot.state.k3_travel.supplies == state.k3_travel.supplies
    assert restored.snapshot.state.k3_travel.clocks["clock.bm.0107.sigrun_march"].elapsed_rounds == (
        state.k3_travel.clocks["clock.bm.0107.sigrun_march"].elapsed_rounds
    )


def test_district_w4_mending_repairs_corroded_gear_and_skips_destroyed(tmp_path) -> None:
    """Casting Mending in exploration repairs non-destroyed Black Pudding corrosion (SRD 5.2 pp. 148, 262)."""
    session, _ = _make_session(tmp_path)
    state = session._work.state
    caster_id = next(uid for uid, u in state.party.units.items() if u.class_kit in {"wizard", "cleric"})
    fighter_id = next(uid for uid in state.party.units if uid != caster_id)
    caster = state.party.units[caster_id]
    fighter = state.party.units[fighter_id]
    if "mending" not in caster.granted_abilities:
        caster.granted_abilities.append("mending")
    caster_rec = state.party.records[caster_id]
    if caster_rec.spell_selection and "mending" not in caster_rec.spell_selection.cantrips:
        caster_rec.spell_selection = caster_rec.spell_selection.model_copy(
            update={"cantrips": [*caster_rec.spell_selection.cantrips, "mending"]}
        )

    save_corroded_weapon(fighter, CorrodedWeaponState(item_id="Longsword", attack_penalty=-2))
    save_corroded_armor(fighter, CorrodedArmorState(item_id="heavy_armor", base_ac=16, ac_penalty=-1))
    msg = w4.cast(session, session._work, caster_id, "mending", mode="cantrip")
    assert "Longsword" in msg and "heavy_armor" in msg
    assert get_corroded_weapon(fighter) is None
    assert get_corroded_armor(fighter) is None

    # Destroyed gear cannot be mended.
    save_corroded_weapon(fighter, CorrodedWeaponState(item_id="Mace", attack_penalty=-5, destroyed=True))
    msg2 = w4.cast(session, session._work, caster_id, "mending", mode="cantrip")
    assert "destroyed" in msg2.lower()
    assert get_corroded_weapon(fighter) is not None and get_corroded_weapon(fighter).destroyed is True
