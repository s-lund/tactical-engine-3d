"""Integration contracts, EXPECTATIONS.json parity, Bindings/Presentation, and live GameSession rehearsal."""
from __future__ import annotations

import json
from pathlib import Path

from adventure.district_presentation import Presentation
from adventure.district_state import Bindings
from adventure.text_assets import TEXT_ROOT, load_catalog, read_yaml
from adventure.vasan_operations import (
    SLICE1_FIXTURE_PATH,
    SLICE1_REWARD_XP,
    SLICE2_FIXTURE_PATH,
    SLICE2_REWARD_XP,
    VASAN_KNOWLEDGE,
    VasanSlice1Session,
    VasanSlice2Session,
)
from game import GameSession
from models import Unit, Vec3
from srd.creatures_vasan import (
    BERSERKER,
    CHIEF_YNGVAR,
    EGIL_LONGHAIR,
    GIANT_CRAB,
    KING_RAGNAR,
    REEF_CRAB_MATRIARCH,
    WARRIOR_INFANTRY,
    apply_ragnar_stupor_state,
    apply_vasan_block,
    berserker_bloodied_frenzy,
    check_holmgang_yield,
    resolve_giant_crab_claw_grapple,
)
from srd.dice import ScriptedRng

REPO_ROOT = Path(__file__).resolve().parents[2]
VASAN_DOCS = REPO_ROOT / "docs" / "adventures" / "blackmarsh" / "vasan"


def test_expectations_json_and_xp_budget_parity() -> None:
    exp = json.loads((VASAN_DOCS / "EXPECTATIONS.json").read_text(encoding="utf-8"))
    assert len(exp["expectations"]) == 8
    budget = exp["xp_budget"]
    assert sum(SLICE1_REWARD_XP.values()) == budget["slice1_total"] == 80_000
    assert sum(SLICE2_REWARD_XP.values()) == budget["slice2_total"] == 120_000
    assert budget["slice1_total"] + budget["slice2_total"] == budget["combined_l6_to_l10_total"] == 200_000
    assert exp["strict_locks"]["canonical_taldane_name"] == "Castle Taldane"
    assert exp["strict_locks"]["canonical_gamla_source_key"] == "blackmarsh.hex.2509"
    assert exp["strict_locks"]["rumor_08_canonical_truth"] == "true"
    assert VASAN_KNOWLEDGE["rumor.bm.08"].canonical_truth == "true"


def test_proposed_bindings_and_presentation_validate_against_engine_schemas() -> None:
    bindings = Bindings.model_validate_json((VASAN_DOCS / "proposed_bindings.json").read_text(encoding="utf-8"))
    assert set(bindings.quest_visibility) == {
        "quest.bmv.coastal_raiders",
        "quest.bmv.crab_hunt",
        "quest.bmv.signet_ring",
        "quest.bmv.vasan_succession",
    }

    pres = Presentation.model_validate_json((VASAN_DOCS / "proposed_presentation.json").read_text(encoding="utf-8"))
    assert pres.package_id == "blackmarsh_vasan_slice1"
    assert len(pres.maps) == 1
    assert len(pres.maps[0].nodes) == 9


def test_development_fixtures_resolve_all_approved_text_ids_and_aliases() -> None:
    cat1 = load_catalog("blackmarsh_vasan_slice1", TEXT_ROOT, approved=True)
    cat2 = load_catalog("blackmarsh_vasan_slice2", TEXT_ROOT, approved=True)
    assets1 = {a.id: a for a in cat1.assets}
    assets2 = {a.id: a for a in cat2.assets}
    fix1 = read_yaml(SLICE1_FIXTURE_PATH)
    fix2 = read_yaml(SLICE2_FIXTURE_PATH)

    assert fix1["title"]["text_id"] == "bmv1.title"
    assert assets1["bmv1.title"].text
    assert fix2["title"]["text_id"] == "bmv2.title"
    assert assets2["bmv2.title"].text

    # Every text_id mentioned in Slice 1 and Slice 2 fixtures must exist in its approved catalog
    for loc in fix1["locations"]:
        for key in ("name", "description", "cleared_description", "raid_executed_description"):
            if key in loc:
                assert loc[key]["text_id"] in assets1
    for loc in fix2["locations"]:
        for key in ("name", "description", "sober_description", "cleared_description"):
            if key in loc:
                assert loc[key]["text_id"] in assets2

    sites2 = {s["id"]: s for s in fix2["sites"]}
    assert sites2["site.bmv.taldane"]["provenance_aliases"] == ["Castle Taldene"]
    assert sites2["site.bmv.gamla"]["source_key"] == "blackmarsh.hex.2509"
    assert sites2["site.bmv.gamla"]["provenance_aliases"] == ["2508"]


def test_live_game_session_vasan_combat_rehearsal() -> None:
    """Spawn Vasan SRD 5.2 & X1 blocks inside a real GameSession without editing shared game.py."""

    def _foe(uid: str, name: str, block, x: int, y: int, *, ragnar_sober: bool = True) -> Unit:
        u = Unit(
            id=uid,
            name=name,
            kind="fighter",
            controller="ai",
            position=Vec3(x=x, y=y, z=0),
            hp=1,
            hp_max=1,
        )
        return apply_vasan_block(u, block, ragnar_sober=ragnar_sober)

    hero = Unit(
        id="ada",
        name="Ada",
        kind="fighter",
        controller="player",
        position=Vec3(x=2, y=4, z=0),
        class_kit="fighter",
        subclass="champion",
        class_level=8,
        proficiency_bonus=3,
        hp=76,
        hp_max=76,
        armor_class=18,
        movement_max=6.0,
        movement_remaining=6.0,
    )
    crab = _foe("crab_1", "Giant Crab", GIANT_CRAB, 4, 4)
    matriarch = _foe("matriarch", "Reef Crab Matriarch", REEF_CRAB_MATRIARCH, 5, 4)
    bers = _foe("bers_1", "Vasan Berserker", BERSERKER, 6, 4)
    inf = _foe("inf_1", "Vasan Supply Guard", WARRIOR_INFANTRY, 7, 4)
    egil = _foe("egil", "Egil Longhair", EGIL_LONGHAIR, 8, 4)
    ragnar = _foe("ragnar", "King Ragnar", KING_RAGNAR, 9, 4, ragnar_sober=False)
    yngvar = _foe("yngvar", "Chief Yngvar", CHIEF_YNGVAR, 10, 4)

    g = GameSession(rng=ScriptedRng([12] * 100))
    units = (hero, crab, matriarch, bers, inf, egil, ragnar, yngvar)
    g.units = {u.id: u for u in units}
    order = [u.id for u in units]
    g.initiative_order = order
    g.initiative_counts = {uid: 20 - idx for idx, uid in enumerate(order)}
    g.initiative_rolls = {uid: [15] for uid in order}
    g.initiative_index = 0
    g.active_unit_id = order[0]
    g.selected_unit_id = order[0]
    g.show_deployment_zone = False
    g.deployment_pending = False

    state = g.to_state()
    by_id = {u.id: u for u in state.units}
    assert by_id["crab_1"].hp_max == 13 and by_id["crab_1"].armor_class == 15
    assert by_id["matriarch"].footprint_w == 2 and by_id["matriarch"].hp_max == 78
    assert by_id["egil"].hp_max == 119
    assert by_id["yngvar"].hp_max == 170 and by_id["yngvar"].armor_class == 18

    # Verify live unit state hooks: Ragnar stupor clears cleanly, Crab grapples max 2, Berserker frenzy at half HP.
    assert "ragnar_drunken_stupor" in g.units["ragnar"].spell_modifiers
    apply_ragnar_stupor_state(g.units["ragnar"], sober=True)
    assert "ragnar_drunken_stupor" not in g.units["ragnar"].spell_modifiers

    grab = resolve_giant_crab_claw_grapple(
        GIANT_CRAB, target_size="medium", currently_grappled_ids=[], target_id="hero_1"
    )
    assert grab.grappled is True and grab.escape_dc == 11
    assert berserker_bloodied_frenzy(BERSERKER, hp=30, hp_max=g.units["bers_1"].hp_max) is True
    assert check_holmgang_yield(CHIEF_YNGVAR, hp=40, hp_max=g.units["yngvar"].hp_max, mode="holmgang").yielded is True
