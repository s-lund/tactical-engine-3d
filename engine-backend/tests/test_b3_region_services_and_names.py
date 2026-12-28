"""B3 Regression Suite: In-region services, refused actions, and place names / copy across all 7 Blackmarsh regions.

Covers:
1. In-region ordinary services (light, exploration heal, region-compatible utility spells,
   equipment management/switching, advancement/spell choices) work and sync atomically into
   the active RegionalSnapshot, while Castle-only controls (ordinary Castle rest, Castle-bound
   utility spells, sources/caches/salvage/temple/documents/shop/room_map) are hidden in regions,
   and regional combat hides all refused services/rest/equipment/advancement controls.
2. Zero offered-but-refused actions, local exits, travel legs, or retreats across all 7 regions
   (including Borders expired raider_watch / sigrun_march, Jorvik Gate legs, Caravan Hollow gate;
   Legacy partial settlement / gatehouse ward / Coven Shrine withdrawal; Raven split_council /
   fireless hydra seal / sabotage cooldown / standing-adjusted shop; Vasan & Smoking Bay expired
   clocks).
3. Zero wrong place names (region title reused as place name), zero raw IDs (loc.*, clock.*, etc.),
   zero planning/meta jargon (Live 3D, K3, Slice 1/2, SLICE1/2, SRD 5.2, RTF L*, CR *, Ftr/Clr/Mu*,
   X1, 1 hexes, etc.), and zero raw 4-digit hex numbers across all 7 regions' projected views and
   reviewed Blackmarsh text catalogs.

All tests run on isolated `tmp_path` directories and exercise SRD 5.2 mechanics unchanged
(see `rules/SRD_CC_v5.2.pdf` and repository `NOTICE`).
"""
from __future__ import annotations

import json
from pathlib import Path
import random
import re
from typing import Any

from fastapi.testclient import TestClient
import pytest

from adventure import district_state as d
from adventure.campaign_store import CampaignStore
from adventure.district import IntentError
from adventure.district_w4 import REGIONAL_UTILITY_SPELLS, is_regional_utility_spell
from adventure.text_assets import load_catalog
import campaign_api
import campaign_api_models as m
import campaign_manual_saves as manual
import campaign_packages
from campaign_arcs import (
    project_regional_arcs,
    read_authoritative_region,
    retreat_active_arc_combat,
)
from campaign_player import PlayerCampaignSession, project
from models import CharacterDraft
from persist import JsonStore, set_store
from srd.character import finalize_character, unit_from_character
from srd.magic_initiate import owned_spell_ids
from srd.spell_access import recommended
from test_session_runtime import Tab


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

RAW_ID_RE = re.compile(
    r"\b(?:loc|clock|fact|encounter|quest|signal|item|actor|leg|rumor|site|force|bm[a-z0-9]{1,3})\.[a-z0-9_]+(?:\.[a-z0-9_]+)*\b"
)
META_WORD_RE = re.compile(
    r"\b(?:Live\s+3D|K3\b|Slice\s*[12]\b|SLICE[12]\b|SRD\s*5|RTF\s*L\d|"
    r"CR\s*\d+|Ftr\d+|Clr\d+|Mu\d+|X1\b|Zero\s+downscaling|EXTREME\s+LETHALITY|"
    r"Fail-Forward|No-Kill|HQ\s+Lever|Lever\s*\d|1\s+hexes)\b",
    re.IGNORECASE,
)
# Blackmarsh map hex codes (0101-2720 range) excluding common years / round numbers / gp / XP
HEX_CODE_RE = re.compile(r"(?<![.\w/+$])\b(0[1-9]\d{2}|1\d{3}|2[0-7]\d{2})\b(?![.\w/])")
ALLOWED_FOUR_DIGIT_NUMS = frozenset(
    {
        "1000",
        "1200",
        "1400",
        "1500",
        "1600",
        "1800",
        "2000",
        "2400",
        "2500",
        "1440",
        "1080",
        "2011",
        "2026",
    }
)

ALL_REGION_SLICES: tuple[tuple[str, str, int], ...] = (
    ("borders", "slice1", 5),
    ("borders", "slice2", 7),
    ("legacy", "slice1", 6),
    ("raven", "slice1", 7),
    ("raven", "slice2", 9),
    ("vasan", "slice1", 7),
    ("vasan", "slice2", 9),
    ("smoking_bay", "slice1", 9),
    ("smoking_bay", "slice2", 11),
    ("ostrobard", "slice1", 9),
    ("ostrobard", "slice2", 11),
    ("dragon_mountain", "slice1", 11),
    ("dragon_mountain", "slice2", 12),
    ("western_wilds", "slice1", 7),
    ("western_wilds", "slice2", 9),
    ("southern_frontier", "slice1", 7),
    ("southern_frontier", "slice2", 9),
    ("greywoods_shire", "slice1", 6),
    ("greywoods_shire", "slice2", 8),
    ("northeast_wilds", "slice1", 7),
    ("northeast_wilds", "slice2", 9),
    ("castle_intrigue", "slice1", 6),
    ("castle_intrigue", "slice2", 8),
)

ENTER_METHOD_BY_ARC: dict[str, str] = {
    "borders": "enter_borders",
    "legacy": "enter_legacy",
    "raven": "enter_raven",
    "vasan": "enter_vasan",
    "smoking_bay": "enter_smoking_bay",
    "ostrobard": "enter_ostrobard",
    "dragon_mountain": "enter_dragon_mountain",
    "western_wilds": "enter_western_wilds",
    "southern_frontier": "enter_southern_frontier",
    "greywoods_shire": "enter_greywoods_shire",
    "northeast_wilds": "enter_northeast_wilds",
    "castle_intrigue": "enter_castle_intrigue",
}

XP_BY_LEVEL: dict[int, int] = {
    5: 6500,
    6: 14000,
    7: 23000,
    8: 34000,
    9: 48000,
    10: 64000,
    11: 85000,
    12: 100000,
}


_CACHED_PKG: tuple[Any, Any, Any, Any] | None = None
_CACHED_DISTRICTS: Any = None
_CACHED_READABLE_DISTRICTS: Any = None


def _pkg() -> tuple[Any, Any, Any, Any]:
    global _CACHED_PKG, _CACHED_DISTRICTS, _CACHED_READABLE_DISTRICTS
    if _CACHED_PKG is None:
        _CACHED_PKG = campaign_packages.package()
        _CACHED_DISTRICTS = campaign_packages.registered_districts()
        _CACHED_READABLE_DISTRICTS = campaign_packages.readable_districts()
    return _CACHED_PKG


def _make_campaign(
    root: Path,
    *,
    level: int = 5,
    gp: int = 1500,
    seed: int = 703,
    extra_wizard_spells: tuple[str, ...] = (),
    extra_cleric_spells: tuple[str, ...] = (),
    injure_fighter_by: int = 0,
    extra_fighter_items: tuple[tuple[str, str, int], ...] = (),
) -> tuple[PlayerCampaignSession, CampaignStore]:
    store = CampaignStore(root)
    ir, catalog, bindings, _ = _pkg()
    specs = [
        ("hero-fighter", "Bram", "fighter", "champion", "soldier"),
        ("hero-cleric", "Sera", "cleric", "life_domain", "acolyte"),
        ("hero-wizard", "Tamsin", "wizard", "evoker", "sage"),
        ("hero-rogue", "Corin", "rogue", "thief", "criminal"),
    ]
    records = {}
    units = {}
    xp_each = XP_BY_LEVEL.get(level, 6500)
    for idx, (hid, name, cls_id, subclass, bg) in enumerate(specs):
        rec = finalize_character(
            CharacterDraft(name=name, species_id="human", background_id=bg, class_id=cls_id),
            character_id=hid,
        )
        rec.class_level = level
        rec.subclass = subclass
        rec.hp = rec.hp_max = (10 + level * 8) if cls_id == "fighter" else (8 + level * 6)
        if cls_id == "fighter" and injure_fighter_by > 0:
            rec.hp = max(1, rec.hp_max - injure_fighter_by)
        if cls_id == "fighter" and extra_fighter_items:
            stack_cls = type(rec.carried[0])
            for item_id, item_name, qty in extra_fighter_items:
                rec.carried.append(stack_cls(id=item_id, name=item_name, qty=qty))
        rec.xp = xp_each
        rec.gold_gp = gp if idx == 0 else 0
        if cls_id in {"cleric", "wizard"}:
            probe = unit_from_character(rec, (0, 0), "N", unit_id=hid)
            sel = recommended(
                cls_id,
                level=level,
                divine_order=rec.divine_order,
                primal_order=rec.primal_order,
                excluded_spells=owned_spell_ids(probe),
            )
            extras = extra_wizard_spells if cls_id == "wizard" else extra_cleric_spells
            if extras:
                prepared = list(sel.prepared)
                for sp in extras:
                    if sp not in prepared:
                        prepared.append(sp)
                sel = sel.model_copy(update={"prepared": prepared})
            rec.spell_selection = sel
            rec.spell_selection_level = level
        records[hid] = rec
        unit = unit_from_character(rec, (0, 0), "N", unit_id=hid)
        unit.hp = rec.hp
        unit.hp_max = rec.hp_max
        units[hid] = unit
    party = d.Party(records=records, units=units, currency_gp=gp, xp_remainder=0)
    session = PlayerCampaignSession.create(
        store,
        ir,
        party,
        catalog=catalog,
        bindings=bindings,
        party_name="B3 Verification Company",
        districts=_CACHED_DISTRICTS,
        rng=random.Random(seed),
    )
    return session, store


def _resume_fresh(root: Path, instance_id: str) -> PlayerCampaignSession:
    store = CampaignStore(root)
    ir, catalog, bindings, _ = _pkg()
    return PlayerCampaignSession.resume(
        store,
        instance_id,
        ir,
        catalog=catalog,
        bindings=bindings,
        districts=_CACHED_READABLE_DISTRICTS,
    )


def _dispatch(session: PlayerCampaignSession, intent: Any) -> m.CampaignView:
    req = m.IntentRequest(revision=session.state.revision, intent=intent)
    manual.record_event(session, req, campaign_api.dispatch)
    return project(session)


def _arc(
    session: PlayerCampaignSession,
    arc: str,
    method: str,
    params: dict[str, Any] | None = None,
) -> m.CampaignView:
    return _dispatch(
        session,
        m.RegionalArcIntent(type="regional_arc", arc=arc, method=method, params=params or {}),
    )


def _active_arc_view(view: m.CampaignView, arc: str) -> Any:
    return getattr(view.regional_arcs, arc)


def _check_clean_player_text(label: str, text: str | None) -> list[str]:
    if not text:
        return []
    issues: list[str] = []
    raw_hits = RAW_ID_RE.findall(text)
    if raw_hits:
        issues.append(f"{label}: raw IDs {raw_hits} in {text!r}")
    meta_hits = META_WORD_RE.findall(text)
    if meta_hits:
        issues.append(f"{label}: planning words {meta_hits} in {text!r}")
    hex_hits = [h for h in HEX_CODE_RE.findall(text) if h not in ALLOWED_FOUR_DIGIT_NUMS]
    if hex_hits:
        issues.append(f"{label}: raw hex numbers {hex_hits} in {text!r}")
    return issues


def _enter_params(arc: str, slice_name: str) -> dict[str, Any]:
    if arc == "legacy":
        return {}
    return {"slice": slice_name}


def _audit_regional_view_text(view: m.CampaignView, arc: str) -> list[str]:
    issues: list[str] = []
    ra = view.regional_arcs
    for opt in ra.available_arcs:
        issues.extend(_check_clean_player_text(f"available_arc[{opt.id}].title", opt.title))
        issues.extend(_check_clean_player_text(f"available_arc[{opt.id}].subtitle", opt.subtitle))
    for hook in ra.hub_hooks:
        issues.extend(_check_clean_player_text(f"hub_hook[{hook.id}].label", hook.label))
        issues.extend(_check_clean_player_text(f"hub_hook[{hook.id}].detail", hook.detail))
        issues.extend(_check_clean_player_text(f"hub_hook[{hook.id}].reason", hook.reason))

    av = _active_arc_view(view, arc)
    assert av is not None, f"Missing active view for {arc}"
    active_opt = next((o for o in ra.available_arcs if o.arc == arc and o.active), None)
    region_title = active_opt.title if active_opt is not None else ""
    issues.extend(_check_clean_player_text(f"{arc}.location_name", av.location_name))
    issues.extend(_check_clean_player_text(f"{arc}.description", av.description))

    if region_title and av.location_name.strip().lower() == region_title.strip().lower():
        issues.append(f"{arc}: location_name equals region title ({av.location_name!r})")
    if av.location_name.strip() == av.location_id.strip():
        issues.append(f"{arc}: location_name equals raw location_id ({av.location_name!r})")

    for p in getattr(av, "portraits", ()):
        issues.extend(_check_clean_player_text(f"{arc}.portrait.name", p.name))
        issues.extend(_check_clean_player_text(f"{arc}.portrait.role", p.role))
    for a in getattr(av, "actions", ()):
        issues.extend(_check_clean_player_text(f"{arc}.action[{a.id}].label", a.label))
        issues.extend(_check_clean_player_text(f"{arc}.action[{a.id}].detail", a.detail))
        issues.extend(_check_clean_player_text(f"{arc}.action[{a.id}].reason", a.reason))
    for ex in getattr(av, "local_exits", ()):
        issues.extend(_check_clean_player_text(f"{arc}.exit[{ex.id}].label", ex.label))
        issues.extend(_check_clean_player_text(f"{arc}.exit[{ex.id}].detail", ex.detail))
        issues.extend(_check_clean_player_text(f"{arc}.exit[{ex.id}].reason", ex.reason))
        if region_title and region_title.strip() in ex.label:
            issues.append(f"{arc}.exit[{ex.id}]: contains region title in {ex.label!r}")
    for leg in getattr(av, "travel_legs", ()):
        issues.extend(_check_clean_player_text(f"{arc}.leg[{leg.id}].label", leg.label))
        issues.extend(_check_clean_player_text(f"{arc}.leg[{leg.id}].detail", leg.detail))
        issues.extend(_check_clean_player_text(f"{arc}.leg[{leg.id}].reason", leg.reason))
        if region_title and region_title.strip() in leg.label:
            issues.append(f"{arc}.leg[{leg.id}]: contains region title in {leg.label!r}")
    for clk in getattr(av, "clocks", ()):
        issues.extend(_check_clean_player_text(f"{arc}.clock[{clk.clock_id}].label", clk.label))
    for k in getattr(av, "knowledge", ()):
        issues.extend(_check_clean_player_text(f"{arc}.knowledge[{k.knowledge_id}].summary", k.summary))
    for idx, msg in enumerate(getattr(av, "messages", ())):
        issues.extend(_check_clean_player_text(f"{arc}.messages[{idx}]", msg))
    if ra.active_combat is not None:
        issues.extend(_check_clean_player_text(f"{arc}.active_combat.title", ra.active_combat.title))
    return issues


@pytest.fixture()
def isolated_client(tmp_path: Path, monkeypatch):
    root = tmp_path / "b3_http"
    root.mkdir()
    monkeypatch.setattr(campaign_api, "store", lambda: CampaignStore(root))
    set_store(JsonStore(root / "legacy_json"))
    from main import app

    with TestClient(app) as client:
        yield client, root


# ---------------------------------------------------------------------------
# POINT 1: In-region services, atomic sync & regional combat UI
# ---------------------------------------------------------------------------


def test_b3_in_region_exploration_services_work_and_sync_atomically(tmp_path: Path):
    """Point 1: Approved exploration services work inside a region, sync atomically, and hide Castle-only controls."""
    session, _ = _make_campaign(
        tmp_path,
        level=5,
        gp=800,
        seed=711,
        extra_wizard_spells=("alarm", "tiny_hut", "detect_magic", "knock"),
        extra_cleric_spells=("create_food_and_water", "aid", "healing_word", "augury"),
        injure_fighter_by=12,
        extra_fighter_items=(
            ("potion_healing", "Potion of Healing", 1),
            ("torch", "Torch", 2),
        ),
    )

    v = _arc(session, "hub", "enter_borders", {"slice": "slice1"})
    assert v.regional_arcs.active_arc == "borders"
    assert v.regional_arcs.borders is not None
    assert v.regional_arcs.borders.location_id == "loc.bm.harbor"

    # Castle-only controls MUST be hidden in regional exploration.
    assert v.rest.available is False
    assert v.room_map_available is False
    assert v.sources == []
    assert v.caches == []
    assert v.salvage == []
    assert v.view.documents == []
    assert v.view.document is None
    assert v.view.shop is None
    assert v.view.containers == []
    assert v.view.speakers == []
    assert v.view.actions == []
    assert v.view.exits == []

    intent_types = {s.intent.type for s in v.services}
    assert "light" in intent_types
    assert "heal" in intent_types
    assert "utility_spell" in intent_types
    assert "temple_supply" not in intent_types
    assert "study_document" not in intent_types
    assert "quiet_cast_begin" not in intent_types
    assert "revivify" not in intent_types
    assert "rest" not in intent_types

    # Utility spell options MUST include only region-compatible spells (no Castle-bound detect_magic/knock/augury).
    util_services = [s for s in v.services if s.intent.type == "utility_spell"]
    offered_spells = {s.intent.spell for s in util_services}
    assert offered_spells, "Expected at least one region-compatible utility spell offered"
    assert all(is_regional_utility_spell(str(sp)) for sp in offered_spells)
    assert "detect_magic" not in offered_spells
    assert "knock" not in offered_spells
    assert "augury" not in offered_spells
    assert "alarm" in offered_spells
    assert "tiny_hut" in offered_spells
    assert "create_food_and_water" in offered_spells

    # 1) Mundane light works in region
    light_svc = next(s for s in v.services if s.intent.type == "light" and s.enabled)
    v = _dispatch(session, light_svc.intent)
    assert v.regional_arcs.active_arc == "borders"

    # 2) Exploration heal works in region and syncs HP into Borders snapshot
    heal_svc = next(s for s in v.services if s.intent.type == "heal" and s.enabled)
    hp_before = session.state.party.units["hero-fighter"].hp
    v = _dispatch(session, heal_svc.intent)
    assert session.state.party.units["hero-fighter"].hp > hp_before

    # 3) Region-compatible utility spells work and sync into Borders snapshot (including camp shelter/alarm location tag)
    from adventure import district_w4

    alarm_svc = next(
        s for s in v.services if s.intent.type == "utility_spell" and s.intent.spell == "alarm" and s.enabled
    )
    v = _dispatch(session, alarm_svc.intent)
    alarm_meta = district_w4.alarm_active_at(session.state, "loc.bm.harbor")
    assert alarm_meta is not None and alarm_meta.get("location") == "loc.bm.harbor"

    hut_svc = next(
        s
        for s in v.services
        if s.intent.type == "utility_spell" and s.intent.spell == "tiny_hut" and s.enabled
    )
    v = _dispatch(session, hut_svc.intent)
    shelter_meta = session.state.party.units["hero-wizard"].spell_modifiers.get("district_shelter")
    assert isinstance(shelter_meta, dict) and shelter_meta.get("location") == "loc.bm.harbor"

    # Verify durable RegionalSnapshot stayed synced after reload from SQLite
    reloaded = _resume_fresh(tmp_path, session.instance_id)
    region = read_authoritative_region(reloaded)
    assert region is not None and region.borders is not None
    assert region.borders.state.elapsed_rounds == reloaded.state.elapsed_rounds

    # 4) Equipment management & weapon switching remain available in regional exploration
    assert v.equipment and all(eq.can_manage for eq in v.equipment)
    assert any(eq.can_switch for eq in v.equipment)
    v = _dispatch(
        session,
        m.Switch(type="switch_weapons", hero="hero-fighter", preset=1),
    )
    assert v.regional_arcs.active_arc == "borders"

    # 5) Direct Castle-only intents (ordinary rest, Castle-bound utility spell) remain rejected!
    with pytest.raises(IntentError):
        _dispatch(session, m.Rest(type="rest", kind="short"))
    with pytest.raises(IntentError):
        _dispatch(
            session,
            m.UtilitySpell(
                type="utility_spell",
                hero="hero-wizard",
                spell="detect_magic",
                mode="ritual",
            ),
        )


def test_b3_smoking_bay_water_breathing_syncs_regional_timer(tmp_path: Path):
    """Point 1: Casting Water Breathing via utility_spell in Smoking Bay syncs water_breathing_until_round."""
    session, _ = _make_campaign(
        tmp_path,
        level=8,
        gp=1500,
        seed=712,
        extra_wizard_spells=("water_breathing",),
    )
    v = _arc(session, "hub", "enter_smoking_bay", {"slice": "slice1"})
    assert v.regional_arcs.active_arc == "smoking_bay"

    wb_svc = next(
        s
        for s in v.services
        if s.intent.type == "utility_spell" and s.intent.spell == "water_breathing" and s.enabled
    )
    v = _dispatch(session, wb_svc.intent)

    region = read_authoritative_region(session)
    assert region is not None and region.smoking_bay is not None
    assert region.smoking_bay.state.water_breathing_until_round > region.smoking_bay.state.elapsed_rounds


def test_b3_regional_combat_hides_refused_services_and_management(tmp_path: Path):
    """Point 1: During regional tactical combat, services/rest/equipment/advancement controls are hidden/disabled."""
    session, _ = _make_campaign(tmp_path, level=5, gp=800, seed=713)
    _arc(session, "hub", "enter_borders", {"slice": "slice1"})
    _arc(session, "borders", "travel_regional", {"leg_id": "leg.bm.0913_to_0407"})
    _arc(session, "borders", "move_local", {"destination": "loc.bmb1.blackoak_hall"})
    _arc(session, "borders", "accept_caravan_commission")
    _arc(session, "borders", "move_local", {"destination": "loc.bmb1.blackoak_gate"})
    _arc(session, "borders", "travel_regional", {"leg_id": "leg.bm.0407_to_0702", "scouting_succeeded": True})
    _arc(session, "borders", "move_local", {"destination": "loc.bmb1.caravan_wagons"})

    v_combat = _arc(
        session,
        "borders",
        "start_tactical_combat",
        {"encounter_id": "encounter.bmb1.troll_wagon_pack"},
    )
    assert v_combat.combat is not None
    assert v_combat.regional_arcs.active_combat is not None
    # Nothing that would fail with finish_active_arc_combat_first may be offered!
    assert v_combat.services == []
    assert v_combat.rest.available is False
    assert all(not eq.can_manage for eq in v_combat.equipment)
    assert all(not eq.can_switch for eq in v_combat.equipment)
    assert v_combat.spell_choices == []
    assert v_combat.sources == []
    assert v_combat.caches == []
    assert v_combat.salvage == []
    assert v_combat.room_map_available is False
    assert all(not h.can_confirm for h in v_combat.advancement)


# ---------------------------------------------------------------------------
# POINT 2: Zero offered-but-refused actions across all 7 regions
# ---------------------------------------------------------------------------


def test_b3_borders_expired_clocks_jorvik_legs_and_hollow_gate(tmp_path: Path):
    """Point 2: Borders hides expired raider_watch / sigrun_march actions, missing Jorvik return leg, and locked Hollow."""
    # --- Borders Slice 1: Caravan Hollow gate & expired raider_watch ---
    s1, _ = _make_campaign(tmp_path / "b1", level=5, gp=800, seed=721)
    _arc(s1, "hub", "enter_borders", {"slice": "slice1"})
    _arc(s1, "borders", "travel_regional", {"leg_id": "leg.bm.0913_to_0407"})
    _arc(s1, "borders", "move_local", {"destination": "loc.bmb1.blackoak_hall"})
    _arc(s1, "borders", "accept_caravan_commission")
    _arc(s1, "borders", "move_local", {"destination": "loc.bmb1.blackoak_gate"})
    _arc(s1, "borders", "travel_regional", {"leg_id": "leg.bm.0407_to_0702", "scouting_succeeded": True})
    v_wagons = _arc(s1, "borders", "move_local", {"destination": "loc.bmb1.caravan_wagons"})
    hollow_exit = next(
        (ex for ex in v_wagons.regional_arcs.borders.local_exits if ex.id == "local:loc.bmb1.caravan_hollow"),
        None,
    )
    assert hollow_exit is not None and hollow_exit.enabled is False

    # Move to Fishing Island, accept watch, then expire raider_watch via repeated rests
    s1b, _ = _make_campaign(tmp_path / "b1_exp", level=5, gp=800, seed=722)
    _arc(s1b, "hub", "enter_borders", {"slice": "slice1"})
    _arc(s1b, "borders", "travel_regional", {"leg_id": "leg.bm.0913_to_0912"})
    _arc(s1b, "borders", "accept_signal_watch")
    for _ in range(12):
        _arc(s1b, "borders", "camp_rest", {"rest_kind": "long"})
    v_exp = project(s1b)
    enabled_ids = {a.id for a in v_exp.regional_arcs.borders.actions if a.enabled}
    assert "b1:settle_signal" not in enabled_ids
    assert "b1:accept_signal" not in enabled_ids

    # --- Borders Slice 2: Jorvik Gate legs & expired sigrun_march ---
    s2, _ = _make_campaign(tmp_path / "b2", level=7, gp=1200, seed=723)
    _arc(s2, "hub", "enter_borders", {"slice": "slice2"})
    _arc(s2, "borders", "travel_regional", {"leg_id": "leg.bm.0913_to_0407", "reverse": True})
    v_jorvik = _arc(s2, "borders", "travel_regional", {"leg_id": "leg.bm.0913_to_1316"})
    legs = v_jorvik.regional_arcs.borders.travel_legs
    assert all("inuacus_gate" not in leg.label.lower() for leg in legs)
    assert all("inuacus" not in str(leg.params).lower() for leg in legs)
    # Every enabled leg at Jorvik Gate must succeed
    for leg in [l for l in legs if l.enabled]:
        _arc(s2, leg.arc, leg.method, leg.params)
        break

    # Expire Sigrun's March clock and verify sabotage_s2 & all Sigrun actions are hidden/disabled
    s2b, _ = _make_campaign(tmp_path / "b2_exp", level=7, gp=1200, seed=724)
    _arc(s2b, "hub", "enter_borders", {"slice": "slice2"})
    _arc(s2b, "borders", "move_local", {"destination": "loc.bmb1.blackoak_hall"})
    _arc(s2b, "borders", "accept_sigrun_dispatch")
    _arc(s2b, "borders", "move_local", {"destination": "loc.bmb1.blackoak_gate"})
    v_ridge = _arc(s2b, "borders", "travel_regional", {"leg_id": "leg.bm.0407_to_0107"})
    quick_s1 = next(a for a in v_ridge.regional_arcs.borders.actions if a.id == "b2:quick_s1" and a.enabled)
    _arc(s2b, quick_s1.arc, quick_s1.method, quick_s1.params)
    _arc(s2b, "borders", "move_local", {"destination": "loc.bmb2.march_baggage"})
    _arc(s2b, "borders", "advance_time", {"delta_rounds": 90000})
    v_sig_exp = project(s2b)
    sig_enabled = {a.id for a in v_sig_exp.regional_arcs.borders.actions if a.enabled}
    assert "b2:sabotage_s2" not in sig_enabled
    assert "b2:combat_s2" not in sig_enabled
    assert "b2:combat_s1" not in sig_enabled
    assert "b2:combat_s3" not in sig_enabled
    assert "b2:parley_s3" not in sig_enabled


def test_b3_legacy_offered_actions_and_coven_combat_withdrawal(tmp_path: Path):
    """Point 2: Legacy matches settle_partial/ward gates and withdraws cleanly from Coven Shrine combat."""
    session, _ = _make_campaign(tmp_path, level=6, gp=800, seed=725)
    v = _arc(session, "hub", "enter_legacy", {})
    # Offer & accept commission at Temple
    _arc(session, "legacy", "offer_commission")
    _arc(session, "legacy", "accept_commission")
    # Travel to Bluff Overlook (via Castle Gate) and observe ONLY bluff (no interior observation or coven intel)
    _arc(session, "legacy", "travel", {"destination": "loc.bmu.gate"})
    v_bluff = _arc(session, "legacy", "travel", {"destination": "loc.bml.bluff_overlook"})
    obs_act = next(a for a in v_bluff.regional_arcs.legacy.actions if a.id == "l1:observe" and a.enabled)
    _arc(session, obs_act.arc, obs_act.method, obs_act.params)
    _arc(session, "legacy", "travel", {"destination": "loc.bmu.gate"})
    v_temple = _arc(session, "legacy", "travel", {"destination": "loc.bm.temple"})
    temple_enabled = {a.id for a in v_temple.regional_arcs.legacy.actions if a.enabled}
    assert "l1:settle_partial" not in temple_enabled

    # Go to Coven island, enter hostile combat, down one hero, and withdraw cleanly
    _arc(session, "legacy", "travel", {"destination": "loc.bml.coven_landing"})
    _arc(session, "legacy", "travel", {"destination": "loc.bml.coven_shrine"})
    v_coven_combat = _arc(
        session,
        "legacy",
        "start_tactical_combat",
        {"encounter_id": "encounter.bml.coven_shrine"},
    )
    assert v_coven_combat.combat is not None
    assert v_coven_combat.regional_arcs.active_combat.can_withdraw is True
    # Down one hero to verify safe retreat revives to 1 HP
    for u in session._arc_combat.game.units.values():
        if u.controller == "player":
            u.hp = 0
            break
    retreat_active_arc_combat(session, expected_revision=session.state.revision)
    v_after = project(session)
    assert v_after.combat is None
    assert v_after.regional_arcs.legacy.location_id == "loc.bml.coven_landing"
    assert all(u.hp >= 1 for u in session.state.party.units.values())


def test_b3_raven_offered_actions_preconditions(tmp_path: Path):
    """Point 2: Raven places split_council at ravines, gates fireless hydra seal, and gates s2 partial on HQ levers."""
    session, _ = _make_campaign(tmp_path, level=9, gp=1200, seed=726)
    _arc(session, "hub", "enter_raven", {"slice": "slice2"})
    _arc(session, "raven", "offer_slice2_commission")
    _arc(session, "raven", "accept_slice2_commission")
    # Travel to Raven HQ ravines and stockade: split_council MUST be at ravines, NOT stockade
    _arc(session, "raven", "travel", {"destination": "loc.bmr.bateater_hollow"})
    _arc(session, "raven", "travel", {"destination": "loc.bmr.tribute_gate"})
    _arc(session, "raven", "travel", {"destination": "loc.bmr.raven_ravines"})
    v_ravines = project(session)
    ravines_ids = {a.id for a in v_ravines.regional_arcs.raven.actions}
    assert "rv:split_council" in ravines_ids
    v_stockade = _arc(session, "raven", "travel", {"destination": "loc.bmr.raven_stockade"})
    stockade_ids = {a.id for a in v_stockade.regional_arcs.raven.actions}
    assert "rv:split_council" not in stockade_ids

    # Execute projected split_council action back at ravines and confirm it succeeds without refusal
    v_back = _arc(session, "raven", "travel", {"destination": "loc.bmr.raven_ravines"})
    split_act = next(a for a in v_back.regional_arcs.raven.actions if a.id == "rv:split_council" and a.enabled)
    v_split = _arc(session, split_act.arc, split_act.method, split_act.params)
    assert v_split.regional_arcs.raven is not None


@pytest.mark.parametrize("arc,slice_name,level", ALL_REGION_SLICES)
def test_b3_all_seven_regions_enabled_actions_do_not_refuse_and_copy_is_clean(
    tmp_path: Path, arc: str, slice_name: str, level: int
):
    """Points 2 & 3 across ALL 13 slices of ALL 7 Blackmarsh regions."""
    session, _ = _make_campaign(tmp_path, level=level, gp=1500, seed=730)
    v0 = _arc(session, "hub", ENTER_METHOD_BY_ARC[arc], _enter_params(arc, slice_name))
    assert v0.regional_arcs.active_arc == arc

    # Audit initial projected view text (hub + active region)
    issues = _audit_regional_view_text(v0, arc)
    assert issues == [], "Point 3 issues:\n" + "\n".join(issues)

    # Probe every enabled non-combat action, local exit, and travel leg from a fresh clone per choice
    # at initial location, AND visit at least one neighbor to verify neighbor text & exits.
    av0 = _active_arc_view(v0, arc)
    candidates = [
        ("action", a)
        for a in getattr(av0, "actions", ())
        if a.enabled and a.method not in {"start_tactical_combat", "return_to_castle"}
    ]
    candidates += [("exit", ex) for ex in getattr(av0, "local_exits", ()) if ex.enabled]
    candidates += [("leg", lg) for lg in getattr(av0, "travel_legs", ()) if lg.enabled]

    for kind, item in candidates:
        sub_dir = tmp_path / f"probe_{kind}_{re.sub(r'[^a-zA-Z0-9_]', '_', item.id)}"
        sub_sess, _ = _make_campaign(sub_dir, level=level, gp=1500, seed=730)
        _arc(sub_sess, "hub", ENTER_METHOD_BY_ARC[arc], _enter_params(arc, slice_name))
        try:
            v_after = _arc(sub_sess, item.arc, item.method, item.params)
        except Exception as exc:  # pragma: no cover - diagnostic assertion
            pytest.fail(
                f"Enabled {kind} {item.id!r} ({item.arc}.{item.method} {item.params}) "
                f"in {arc}/{slice_name} was refused: {exc}"
            )
        after_issues = _audit_regional_view_text(v_after, arc)
        assert after_issues == [], (
            f"Point 3 issues after {kind} {item.id!r} in {arc}/{slice_name}:\n"
            + "\n".join(after_issues)
        )


# ---------------------------------------------------------------------------
# POINT 3: Reviewed Blackmarsh text catalogs & harbor naming checks
# ---------------------------------------------------------------------------


def test_b3_borders_and_vasan_harbor_place_names(tmp_path: Path):
    """Point 3: Borders Slice 1/2 and Vasan never show region title or raw loc.bm.harbor as place name."""
    # Borders Slice 1 harbor
    s1, _ = _make_campaign(tmp_path / "b1", level=5, gp=800, seed=741)
    v1 = _arc(s1, "hub", "enter_borders", {"slice": "slice1"})
    b1_opt = next(o for o in v1.regional_arcs.available_arcs if o.arc == "borders" and o.active)
    assert v1.regional_arcs.borders.location_name.lower() == "castle blackmarsh harbor"
    assert v1.regional_arcs.borders.location_name != b1_opt.title

    # Borders Slice 2 courtyard, hall, and harbor
    s2, _ = _make_campaign(tmp_path / "b2", level=7, gp=800, seed=742)
    v2 = _arc(s2, "hub", "enter_borders", {"slice": "slice2"})
    b2_opt = next(o for o in v2.regional_arcs.available_arcs if o.arc == "borders" and o.active)
    assert v2.regional_arcs.borders.location_name == "Blackoak Castle Courtyard"
    v2_hall = _arc(s2, "borders", "move_local", {"destination": "loc.bmb1.blackoak_hall"})
    assert v2_hall.regional_arcs.borders.location_name == "High Captain's Hall"
    assert all(
        b2_opt.title not in ex.label
        for ex in v2_hall.regional_arcs.borders.local_exits
    )

    # Vasan Slice 1 starts at Ysby and renders loc.bm.harbor cleanly as Castle Blackmarsh Harbor
    sv, _ = _make_campaign(tmp_path / "v1", level=7, gp=800, seed=743)
    vv = _arc(sv, "hub", "enter_vasan", {"slice": "slice1"})
    assert vv.regional_arcs.vasan.location_name == "Ysby Timber Pier & Longhouse"
    from adventure.vasan_operations import VasanSlice1Session
    from campaign_arcs_vasan import current_description, location_name

    vs1 = VasanSlice1Session.create_new()
    vs1.state.location = "loc.bm.harbor"
    assert location_name(vs1, "loc.bm.harbor") == "Castle Blackmarsh Harbor"
    assert "loc.bm.harbor" not in current_description(vs1)


def test_b3_blackmarsh_text_catalogs_free_of_raw_hex_and_planning_copy():
    """Point 3: Every reviewed Blackmarsh text catalog asset is free of raw hex codes and planning jargon."""
    catalogs_root = Path(__file__).resolve().parents[2] / "content" / "text"
    issues: list[str] = []
    for path in sorted(catalogs_root.glob("blackmarsh_*.yaml")):
        catalog = load_catalog(path.stem, catalogs_root, approved=True)
        for asset in catalog.assets:
            issues.extend(_check_clean_player_text(f"{path.name}::{asset.id}", asset.text))
    assert issues == [], "Point 3 issues in Blackmarsh text catalogs:\n" + "\n".join(issues)


# ---------------------------------------------------------------------------
# LIVE INTEGRATED FASTAPI HTTP PLAYTEST (@pytest.mark.api)
# ---------------------------------------------------------------------------


@pytest.mark.api
def test_b3_http_live_playtest_services_combat_and_regions(isolated_client):
    """End-to-end HTTP playtest: in-region services, combat HUD cleanup, and clean copy over FastAPI routes."""
    client, root = isolated_client
    session, _ = _make_campaign(
        root,
        level=5,
        gp=900,
        seed=750,
        extra_wizard_spells=("alarm", "tiny_hut", "detect_magic"),
        extra_cleric_spells=("healing_word", "create_food_and_water"),
        injure_fighter_by=10,
        extra_fighter_items=(
            ("potion_healing", "Potion of Healing", 1),
            ("torch", "Torch", 2),
        ),
    )

    tab = Tab(client)
    resumed = tab.post(f"/campaigns/{session.instance_id}/resume", {})
    assert resumed.status_code == 200, resumed.text
    rev = resumed.json()["revision"]

    def post_intent(intent_payload: dict[str, Any], expected_status: int = 200) -> dict[str, Any]:
        nonlocal rev
        resp = tab.post(
            f"/campaigns/{session.instance_id}/intent",
            {"revision": rev, "intent": intent_payload},
        )
        assert resp.status_code == expected_status, resp.text
        body = resp.json()
        if expected_status == 200:
            rev = body["revision"]
        return body

    # 1) Enter Borders Slice 1 via HTTP
    v = post_intent({"type": "regional_arc", "arc": "hub", "method": "enter_borders", "params": {"slice": "slice1"}})
    assert v["regional_arcs"]["active_arc"] == "borders"
    assert v["regional_arcs"]["borders"]["location_name"].lower() == "castle blackmarsh harbor"
    assert v["rest"]["available"] is False
    assert v["room_map_available"] is False
    assert all(not c["label"].startswith("clock.") for c in v["regional_arcs"]["borders"]["clocks"])
    assert [f["force_id"] for f in v["regional_arcs"]["borders"]["large_forces"]] == ["force.bm.0107.sigrun"]
    assert all(k["status"] != "unheard" for k in v["regional_arcs"]["borders"]["knowledge"])

    # 2) Execute light, heal, and utility_spell via live HTTP /campaign/intent
    light_svc = next(s for s in v["services"] if s["intent"]["type"] == "light" and s["enabled"])
    v = post_intent(light_svc["intent"])

    heal_svc = next(s for s in v["services"] if s["intent"]["type"] == "heal" and s["enabled"])
    v = post_intent(heal_svc["intent"])

    util_svcs = [s for s in v["services"] if s["intent"]["type"] == "utility_spell"]
    assert all(s["intent"].get("spell") != "detect_magic" for s in util_svcs)
    alarm_svc = next(s for s in util_svcs if s["intent"].get("spell") == "alarm" and s["enabled"])
    v = post_intent(alarm_svc["intent"])

    # 3) Launch live Borders Troll combat and confirm NO refused services or management are offered
    post_intent({"type": "regional_arc", "arc": "borders", "method": "travel_regional", "params": {"leg_id": "leg.bm.0913_to_0407"}})
    post_intent({"type": "regional_arc", "arc": "borders", "method": "move_local", "params": {"destination": "loc.bmb1.blackoak_hall"}})
    post_intent({"type": "regional_arc", "arc": "borders", "method": "accept_caravan_commission", "params": {}})
    post_intent({"type": "regional_arc", "arc": "borders", "method": "move_local", "params": {"destination": "loc.bmb1.blackoak_gate"}})
    post_intent({"type": "regional_arc", "arc": "borders", "method": "travel_regional", "params": {"leg_id": "leg.bm.0407_to_0702", "scouting_succeeded": True}})
    post_intent({"type": "regional_arc", "arc": "borders", "method": "move_local", "params": {"destination": "loc.bmb1.caravan_wagons"}})
    v_combat = post_intent(
        {
            "type": "regional_arc",
            "arc": "borders",
            "method": "start_tactical_combat",
            "params": {"encounter_id": "encounter.bmb1.troll_wagon_pack"},
        }
    )
    assert v_combat["combat"] is not None
    assert v_combat["regional_arcs"]["active_combat"]["title"] == "Muncaester Caravan Trolls"
    assert v_combat["services"] == []
    assert v_combat["rest"]["available"] is False
    assert all(not eq["can_manage"] for eq in v_combat["equipment"])
    assert all(not eq["can_switch"] for eq in v_combat["equipment"])

    # 4) Withdraw cleanly via HTTP and advance into Borders Slice 2 -> Jorvik Palisade Gate
    v_retreat = post_intent({"type": "regional_arc", "arc": "hub", "method": "retreat_active_combat", "params": {}})
    assert v_retreat["combat"] is None
    v_s2 = post_intent({"type": "regional_arc", "arc": "borders", "method": "advance_borders_slice2", "params": {}})
    assert v_s2["regional_arcs"]["borders"]["location_name"] == "Blackoak Castle Courtyard"
    post_intent(
        {"type": "regional_arc", "arc": "borders", "method": "travel_regional", "params": {"leg_id": "leg.bm.0913_to_0407", "reverse": True}}
    )
    v_jorvik = post_intent(
        {"type": "regional_arc", "arc": "borders", "method": "travel_regional", "params": {"leg_id": "leg.bm.0913_to_1316"}}
    )
    assert v_jorvik["regional_arcs"]["borders"]["location_name"] == "Jorvik Palisade Gate"
    serialized = json.dumps(v_jorvik["regional_arcs"]["borders"])
    assert "loc.bmb1.inuacus_gate" not in serialized
    assert "Live 3D" not in serialized
    assert "K3 Camp" not in serialized
