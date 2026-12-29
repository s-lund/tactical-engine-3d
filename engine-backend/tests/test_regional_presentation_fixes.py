"""Regression tests for the regional texts, portraits and labels fixed on 28 December 2026.

The player may read a rumor as people tell it. That it is false, who has died, and what the
party has never heard of is not for the screen before the party finds out. Root causes:
learnings/2026-12-28-regional-server-fixes.md.

Rules: Rules Glossary -> Charmed (p. 178) and Poisoned (p. 186); Playing the Game ->
Underwater Combat (p. 16); Spell Descriptions -> Lightning Bolt, rules/SRD_CC_v5.2.pdf.
See repo-root NOTICE.
"""
from __future__ import annotations

import importlib
from pathlib import Path
import random
import re

import pytest

from adventure import k1_factions
from adventure.vasan_operations import VasanWorldState, succession_ending_id
from campaign_arcs import project_regional_arcs
from game import GameSession
from models import Unit, Vec3
from regional_fix_helpers import SPEC_ARCS, enter, launch, warp, win
from srd.effects import collect_unit_effects
from srd.underwater import assess_dive_readiness
from test_regional_downed_recovery import _make_campaign, _send_arc

VERDICT = re.compile(r"\bfalse\b|\brumor claiming\b|\bslander\b|\bactual(ly)?\b", re.IGNORECASE)
RUMORS = {f"rumor.bm.{n:02d}" for n in range(1, 21)}


def _declarations() -> list[tuple[str, dict]]:
    out = []
    for name in (*SPEC_ARCS, "vasan", "borders"):
        module = importlib.import_module(f"adventure.{name}_operations")
        out += [(name, v) for k, v in vars(module).items() if k.endswith("_KNOWLEDGE") and isinstance(v, dict)]
    out += [("k1", v) for k, v in vars(k1_factions).items() if k.endswith("_KNOWLEDGE") and isinstance(v, dict)]
    return out


def test_no_rumor_text_gives_away_its_own_truth() -> None:
    seen = set()
    for source, table in _declarations():
        for kid, decl in table.items():
            if kid in RUMORS:
                seen.add(kid)
                assert not VERDICT.search(decl.summary), f"{source} {kid}: {decl.summary}"
    assert seen == RUMORS


@pytest.mark.parametrize("arc", [*SPEC_ARCS, "vasan", "raven"])
def test_region_view_lists_only_knowledge_the_party_has_met(tmp_path: Path, arc: str) -> None:
    session = enter(tmp_path, arc)
    entries = getattr(project_regional_arcs(session), arc).knowledge
    assert all(e.status != "unheard" for e in entries)
    ledger = session.state.k1_factions.knowledge
    listed = {e.knowledge_id for e in entries}
    assert not {kid for kid in listed if kid in ledger and ledger[kid].status == "unheard"}


def test_shire_gossip_is_heard_on_arrival_and_stays_heard(tmp_path: Path) -> None:
    session = enter(tmp_path, "greywoods_shire")

    def statuses() -> dict[str, str]:
        view = project_regional_arcs(session).greywoods_shire
        return {e.knowledge_id: e.status for e in view.knowledge}

    for _ in range(2):
        assert statuses()["rumor.bm.03"] == "rumor_heard"
        assert statuses()["rumor.bm.04"] == "rumor_heard"
        _send_arc(session, "greywoods_shire", "brief_greenton_0610")


@pytest.mark.parametrize(
    ("arc", "site", "gone", "stays", "outcome"),
    [
        ("smoking_bay", "loc.bmsb.maelstrom_0909", {"maelstrom"}, set(), {"maelstrom_defeated": True}),
        ("smoking_bay", "loc.bmsb.imperial_fleet_1112", {"serpent"}, set(), {"imperial_wreck_cleared": True}),
        ("smoking_bay", "loc.bmsb.ochre_ship_2618", {"travvarn", "devers"}, set(), {"ochre_ship_outcome": "defeated"}),
        ("smoking_bay", "loc.bmsb.azure_grottos_2416", {"azure_king", "sapphire"}, set(), {"azure_audience_outcome": "confronted_defeated"}),
        ("smoking_bay", "loc.bmsb.crystalline_2714", {"crystalline"}, set(), {"crystalline_resolved": True}),
        ("smoking_bay", "loc.bmsb.dragon_turtle_1914", {"dragon_turtle"}, set(), {"dragon_turtle_outcome": "defeated"}),
        ("ostrobard", "loc.bmo.egberts_farm_1503", {"hippogriff"}, {"egbert"}, {"egbert_1503_outcome": "flock_defeated"}),
        ("ostrobard", "loc.bmo.camden_1302", {"griffon"}, {"varxis"}, {"camden_1302_outcome": "mines_cleared_combat"}),
        ("dragon_mountain", "loc.bmdm.scytheback_caverns_2105", {"red_dragon"}, set(), {"alliance_2105_outcome": "scytheback_slain"}),
        ("dragon_mountain", "loc.bmdm.wizards_isle_1309", {"wizard_of_the_isle", "cee_three"}, set(), {"wizard_1309_outcome": "defiance_victory"}),
        ("western_wilds", "loc.bmww.lake_king_court_0515", {"lake_king", "nixie"}, set(), {"lake_king_0515_outcome": "lake_king_defeated"}),
        ("western_wilds", "loc.bmww.black_dragon_fen_0214", {"black_dragon"}, set(), {"dragon_0214_outcome": "both_slain"}),
        ("southern_frontier", "loc.bmsf.chimera_island_1014", {"chimera"}, set(), {"chimera_1014_outcome": "chimerae_slain"}),
        ("southern_frontier", "loc.bmsf.weretiger_monolith_1709", {"weretiger"}, set(), {"monolith_1709_outcome": "weretigers_defeated"}),
        ("greywoods_shire", "loc.bmgw.rednut_snake_dens_0302", {"giant_constrictor_snake"}, set(), {"rednut_0302_outcome": "brood_cleared"}),
        ("greywoods_shire", "loc.bmgw.planar_fire_breach_0605", {"fire_elemental", "salamander"}, set(), {"breach_0605_outcome": "vanguard_broken"}),
        ("northeast_wilds", "loc.bmnw.black_stone_castle_2201", {"raven_castellan_shade"}, set(), {"castle_2201_outcome": "host_banished"}),
        ("northeast_wilds", "loc.bmnw.ant_warrens_2401", {"giant_ant"}, set(), {"warrens_2401_queen_outcome": "queen_slain"}),
        ("castle_intrigue", "loc.bmci.honorable_men_cellar", {"varek_vance", "honorable_assassin"}, set(), {"honorable_men_outcome": "raided_combat"}),
    ],
)
def test_beaten_foe_has_no_portrait(tmp_path: Path, arc: str, site: str, gone: set, stays: set, outcome: dict) -> None:
    session = enter(tmp_path, arc)
    opened = {"slice_unlocked": 2} if arc in {"smoking_bay", "ostrobard"} else {"slice2_unlocked": True, "slice_id": "slice2"}

    def shown() -> str:
        return " ".join(p.url for p in getattr(project_regional_arcs(session), arc).portraits)

    warp(session, arc, part="slice2", location_id=site, **opened)
    before = shown()
    assert before, "The foe is there at first."
    warp(session, arc, **outcome)
    after = shown()
    assert len(after.split()) == len(before.split()) - len(gone)
    assert len(after.split()) == len(stays)


def test_egil_leaves_the_anchorage_when_he_yields_or_agrees_to_a_truce() -> None:
    from campaign_arcs_vasan import _portrait_keys

    for change in ({"egil_truced": True}, {"egil_yielded": True}, {"egil_alive": False}):
        state = VasanWorldState(slice_id="blackmarsh_vasan_slice1", location="loc.bmv.egil_anchorage")
        assert _portrait_keys(state) == ["egil"]
        for field, value in change.items():
            setattr(state, field, value)
        assert _portrait_keys(state) == []


@pytest.mark.parametrize(
    ("ragnar", "yngvar", "suffix", "dead"),
    [(True, True, "", ()), (False, True, ".ragnar_slain", ("Ragnar",)), (True, False, ".yngvar_slain", ("Yngvar",)),
     (False, False, ".both_slain", ("Ragnar", "Yngvar"))],
)
def test_contested_moot_does_not_name_a_dead_claimant_as_ruling(ragnar: bool, yngvar: bool, suffix: str, dead: tuple) -> None:
    from adventure.text_assets import load_catalog

    texts = {a.id: a.text for a in load_catalog("blackmarsh_vasan_slice2").assets}
    here = {"slice_id": "blackmarsh_vasan_slice2", "location": "loc.bmv.thingstead_council"}
    state = VasanWorldState(**here, succession_outcome="contested_standoff", ragnar_alive=ragnar, yngvar_alive=yngvar)
    ending = succession_ending_id(state)
    assert ending == f"bmv2.ending.contested_standoff{suffix}"
    for name in dead:
        assert re.search(rf"{name} (is|and Yngvar are both) dead|are both dead", texts[ending])
    other = VasanWorldState(**here, succession_outcome="yngvar_ascendant", ragnar_alive=False)
    assert succession_ending_id(other) == "bmv2.ending.yngvar_ascendant"


def test_ragnar_battle_ends_in_a_victory_text_and_names_huscarls(tmp_path: Path) -> None:
    session, _store = _make_campaign(tmp_path)
    _send_arc(session, "hub", "enter_vasan", {"slice": "slice2"})
    _send_arc(session, "vasan", "start_tactical_combat", {"encounter_id": "encounter.bmv.taldane_ragnar", "mode": "combat"})
    game = session._arc_combat.game
    huscarls = [u for u in game.units.values() if "huscarl" in u.id]
    assert huscarls and all(re.fullmatch(r"Vasan Huscarl \d+", u.name) for u in huscarls)
    game.deployment_pending = False
    win(session, game)

    view = project_regional_arcs(session).vasan
    said = " ".join(view.messages)
    assert "Ragnar lies still" in said
    assert "slumps" not in view.description and "sits upright" not in view.description
    assert view.portraits == []


def _unit(uid: str, x: int, controller: str = "player") -> Unit:
    return Unit(id=uid, name=uid.title(), kind="fighter", controller=controller, position=Vec3(x=x, y=5, z=0),  # type: ignore[arg-type]
                facing="E", hp=40, hp_max=40)


def test_status_effects_have_their_own_label_and_an_icon() -> None:
    hero = _unit("ada", 3)
    hero.conditions = ["underwater", "suffocating", "water_breathing"]
    by_label = {e.label: e for e in collect_unit_effects(hero, [hero])}
    assert by_label["Underwater"].icon == "water_breathing"
    assert by_label["Suffocating"].icon == "ray_of_enfeeblement"
    assert by_label["Water Breathing"].icon == "water_breathing"
    assert "Ray of Enfeeblement" not in by_label

    game = GameSession(rng=random.Random(1))
    foe = _unit("foe", 4, "ai")
    game.units = {hero.id: hero, foe.id: foe}
    game._add_status(foe, hero, "hill_giant_trash_lob", ["poisoned"], rounds=10, target_turn_ends=1)
    game._add_status(foe, hero, "pirate_charm", ["charmed"], rounds=10, target_turn_ends=1)
    effects = {e.id: e for e in collect_unit_effects(hero, [hero, foe])}
    icons = Path(__file__).parents[2] / "map-visualizer" / "lib" / "generated-assets.ts"
    known = icons.read_text(encoding="utf-8")
    for spell in ("hill_giant_trash_lob", "pirate_charm"):
        assert effects[spell].icon and f'"{effects[spell].icon}":' in known
        assert effects[spell].detail


@pytest.mark.parametrize(
    ("spell", "condition", "turns", "label", "icon"),
    [
        ("frightful_presence", "frightened", 1, "Frightened (Frightful Presence)", "fear"),
        ("horrific_visage", "frightened", 1, "Frightened (Horrific Visage)", "fear"),
        ("sprite_charm", "charmed", 1, "Charmed (Enchanting Bow)", "charm_person"),
        ("stone_golem_slow", "slowed", 2, "Slowed (Stone Golem)", "slow"),
    ],
)
def test_a_foes_condition_shows_an_icon_and_its_real_duration(
    spell: str, condition: str, turns: int, label: str, icon: str
) -> None:
    game = GameSession(rng=random.Random(1))
    hero, foe = _unit("ada", 3), _unit("foe", 4, "ai")
    game.units = {hero.id: hero, foe.id: foe}
    game._add_status(foe, hero, spell, [condition], rounds=10, target_turn_ends=turns)
    (effect,) = collect_unit_effects(hero, [hero, foe])
    assert (effect.label, effect.icon, effect.remaining_rounds) == (label, icon, turns)
    assert effect.detail
    icons = Path(__file__).parents[2] / "map-visualizer" / "lib" / "generated-assets.ts"
    assert f'"{icon}":' in icons.read_text(encoding="utf-8")
    for left in range(turns - 1, -1, -1):
        game._status_tick("player", end=True)
        assert [e.remaining_rounds for e in collect_unit_effects(hero, [hero, foe])] == [left] * bool(left)


def test_dive_warnings_stay_away_from_dry_land(tmp_path: Path) -> None:
    hero = _unit("ada", 3)
    assert assess_dive_readiness([hero], depth_feet=0).warnings == ()
    assert assess_dive_readiness([hero], depth_feet=40).warnings
    session = enter(tmp_path, "smoking_bay")
    for site in ("loc.bmsb.harbor_viz_club", "loc.bmsb.mermaid_isle_2114"):
        warp(session, "smoking_bay", part="slice2", slice_unlocked=2, location_id=site)
        assert project_regional_arcs(session).smoking_bay.dive_warnings == []


def test_archmage_turns_his_lightning_away_from_his_own_guardian(tmp_path: Path) -> None:
    from ai_tactical import choose_best_aoe_aim

    session = enter(tmp_path, "dragon_mountain")
    game = launch(session, "dragon_mountain", "encounter.bmdm.1309_wizard_defiance_lethal")
    wizard = next(u for u in game.units.values() if "wizard" in u.id and u.controller == "ai")
    guardian = next(u for u in game.units.values() if "cee_three" in u.id)
    heroes = [u for u in game.units.values() if u.controller == "player"]
    keep = {wizard.id, guardian.id, *(h.id for h in heroes[:3])}
    game.units = {uid: u for uid, u in game.units.items() if uid in keep}
    heroes = heroes[:3]
    game.difficult_terrain = set()
    wizard.position = Vec3(x=2, y=6, z=0)
    guardian.position = Vec3(x=5, y=6, z=0)
    # Two heroes stand behind the guardian, one stands alone on a free line.
    for hero, (x, y) in zip(heroes, ((8, 6), (9, 6), (2, 2))):
        hero.position = Vec3(x=x, y=y, z=0)
    ability = game._block_ability(wizard, "lightning_bolt")
    pick = choose_best_aoe_aim(game, wizard, ability, damage_or_effect="lightning", heroes=heroes)
    assert pick is not None
    _aim, _score, hero_hits, ally_hits = pick
    assert (hero_hits, ally_hits) == (1, 0)


def test_dragon_mountain_browser_labels_cover_every_outcome() -> None:
    import typing

    from adventure.dragon_mountain_operations import DragonMountainState

    source = Path(__file__).parents[2] / "map-visualizer" / "components" / "regions" / "DragonMountainArcWorkspace.tsx"
    block = source.read_text(encoding="utf-8").split("const SITE_STATUS_LABELS", 1)[1].split("};", 1)[0]
    labels = set(re.findall(r"^\s+(\w+): \"", block, re.MULTILINE))
    needed = {"staging", "briefed", "slice1_reported", "debriefed", "perimeter_unscaled"}
    for name, field in DragonMountainState.model_fields.items():
        if name.endswith("_outcome"):
            needed |= set(typing.get_args(field.annotation))
    assert needed <= labels, sorted(needed - labels)
