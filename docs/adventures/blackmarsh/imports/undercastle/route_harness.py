"""BM13 test-only reuse of BM12 route assertions against untouched raw imports.

Action requests are resolved by reviewed label plus location, not fixture IDs.
The development fixture supplies only the OLD test driver's label lookup, never
candidate content. Registration is monkeypatched only during each test.
SRD 5.2 rules/SRD_CC_v5.2.pdf; see repository NOTICE.
"""
import json
import os
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[5]
BASE = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT / "engine-backend"), str(ROOT / "engine-backend/tests")]
from adventure.candidate_v2 import load_candidate_v2
from adventure.composition import Package
from adventure.district_state import Bindings
from adventure.text_assets import read_yaml
import campaign_packages
import undercastle_support as support
import test_undercastle_routes as routes
import test_undercastle_devices as devices
import test_undercastle_combat as combat
import test_undercastle_api as api
import test_campaign_district_saves as saves
from test_campaign_api import client  # noqa: F401: original isolated API fixture


def cases():
    result = []
    for module in (routes, devices):
        for name, function in vars(module).items():
            if not name.startswith("test_") or function.__module__ != module.__name__:
                continue
            marks = getattr(function, "pytestmark", [])
            param = next((m for m in marks if m.name == "parametrize"), None)
            if param:
                key, values = param.args
                result.extend((f"{name}[{value}]", function, {key: value}) for value in values)
            else:
                result.append((name, function, {}))
    for name in ("test_real_seeded_pens_fight_uses_the_exact_ghoul",
                 "test_real_seeded_chapel_fight_uses_fanatic_spells_and_riders",
                 "test_lost_fight_is_conceded_with_accept_defeat",
                 "test_opening_fights_never_offer_accept_defeat"):
        result.append((name, getattr(combat, name), {}))
    return result


CASES = cases()


def loaded(number):
    path = BASE / f"run-{number:02d}/candidate.yaml"
    ir = load_candidate_v2(path)
    old = read_yaml(campaign_packages.UNDERCASTLE_DEV)
    action_map = {}
    for row in old["actions"]:
        if row.get("trigger", "player") != "player":
            continue
        matches = [a for a in ir.actions if a.trigger == "player" and a.location == row["location"] and a.label.text_id == row["label"]["text_id"]]
        if len(matches) == 1:
            action_map[row["id"]] = matches[0].id
    navigation = {}
    for a in ir.actions:
        if a.label.text_id == "bmu.choice.leave":
            navigation[a.id] = {"kind": "dismiss"}
        if a.label.text_id == "bmu.choice.read_recommendation":
            doc = next(d for d in ir.documents if d.text.text_id == "bmu.document.recommendation")
            if a.location == doc.location:
                navigation[a.id] = {"kind": "document", "document": doc.id}
    bindings = Bindings.model_validate({"navigation": navigation})
    return Package.of(ir, bindings=bindings), action_map


@pytest.fixture
def candidate(monkeypatch):
    number = int(os.environ["BM13_RUN"])
    package, mapping = loaded(number)
    monkeypatch.setattr(support, "district", lambda: package)
    monkeypatch.setattr(campaign_packages, "registered_districts", lambda: [package])
    def act(session, action_id, **kwargs):
        actual = mapping[action_id] if action_id.startswith("action.bmu.") else action_id
        return session.execute(actual, expected_revision=session.state.revision, **kwargs)
    for module in (support, routes, devices, combat):
        monkeypatch.setattr(module, "act", act)
    original_do = api.do
    def do(tab, action, **kwargs):
        return original_do(tab, mapping[action] if action.startswith("action.bmu.") else action, **kwargs)
    monkeypatch.setattr(api, "do", do)
    return package, mapping


@pytest.mark.parametrize("case", CASES, ids=[c[0] for c in CASES])
def test_bm12_route_for_raw_import(candidate, case):
    _, function, kwargs = case
    function(**kwargs)


API_CASES = [v for k, v in vars(api).items() if k.startswith("test_") and v.__module__ == api.__name__]
SAVE_CASES = [getattr(saves, name) for name in (
    "test_legacy_autosave_resumes_and_joins_through_the_api",
    "test_interrupted_legacy_combat_recovers_before_joining",
    "test_legacy_exploration_manual_save_loads_as_a_joined_branch",
    "test_legacy_combat_manual_save_is_refused_with_a_clear_message",
    "test_manual_save_of_a_joined_expedition_round_trips_both_pins")]


@pytest.mark.parametrize("function", API_CASES + SAVE_CASES, ids=lambda f: f.__name__)
def test_api_and_migration_for_raw_import(candidate, client, function):
    function(client, candidate[0])


@pytest.mark.parametrize("order", ["before_full", "after_partial", "after_abandon"])
def test_papers_are_independent_of_chart_order(candidate, order):
    s = support.session(seed=11)
    support.admitted(s)
    if order == "after_abandon":
        support.act(s, "action.bmu.abandon", confirmed=True)
    elif order == "after_partial":
        support.go(s, "loc.bmu.stair")
        support.act(s, "action.bmu.chart_stair")
        support.go(s, "loc.bmu.gate")
        support.talk(s, "actor.bmu.ilvaren")
        support.act(s, "action.bmu.report_partial", confirmed=True)
    # chart_all attempts to chart the stair a second time on the partial route;
    # independently travel to the study instead, using candidate-driven actions.
    support.go(s, "loc.bmu.stair")
    support.go(s, "loc.bmu.ossuary")
    support.act(s, "action.bmu.attack_ossuary", confirmed=True)
    support.win(s, "encounter.bmu.ossuary")
    support.light(s)
    support.go(s, "loc.bmu.gallery")
    for _ in range(20):
        if "bmu.choice.deface" in routes.labels(s):
            break
        support.act(s, "action.bmu.search_gallery")
    support.act(s, "action.bmu.deface")
    support.go(s, "loc.bmu.study")
    support.act(s, "action.bmu.take_papers")
    routes.back_to_gate(s)
    support.talk(s, "actor.bmu.ilvaren")
    before = s.state
    support.act(s, "action.bmu.deliver_papers")
    assert s.state.quests["quest.bmu.chart"] == before.quests["quest.bmu.chart"]
    assert s.state.quests["quest.bmu.papers"] == "delivered"
    assert s.state.party.currency_gp == before.party.currency_gp + 25
    assert s.state.party.records["ada"].xp == before.party.records["ada"].xp + 75
    routes.rejected(s, lambda: support.act(s, "action.bmu.deliver_papers"))


def test_action_mapping_is_explicit(candidate):
    package, mapping = candidate
    required = {"action.bmu." + suffix for suffix in (
        "request_recommendation", "ask_further_work", "read_recommendation", "accept_commission",
        "buy_potion", "report_full", "report_partial", "abandon", "deliver_papers", "take_papers",
        "attack_ossuary", "attack_pens", "attack_loyalists", "let_leave", "search_gallery",
        "deface", "wedge", "search_box", "disarm_needle", "pick_lock", "force_box")}
    required |= {"action.bmu.chart_" + room for room in routes.ROOMS}
    assert required <= mapping.keys(), sorted(required - mapping.keys())
    ids = {a.id for a in package.ir.actions}
    assert set(mapping.values()) <= ids
