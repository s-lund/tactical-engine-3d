"""Additional BM13 coverage after retained BM12 assertions stopped early.

Does not replace, edit or reclassify any original test outcome. Synthetic fight
settlement and scripted device rolls are explicit. Candidate IDs stay native.
SRD 5.2 rules/SRD_CC_v5.2.pdf; see NOTICE.
"""
import pytest
from route_harness import candidate, support, routes, devices  # noqa: F401
from srd.dice import ScriptedRng


@pytest.mark.parametrize("outcome", ["full", "partial"])
def test_recommendation_state_and_reread_after_extra_text(candidate, outcome):
    s = support.session()
    support.survey(s, outcome)
    support.talk(s, "actor.bm.mara")
    before = s.state
    view = support.act(s, "action.bmu.request_recommendation")
    assert "bmu.mara.recommendation" in [m.id for m in view.messages]
    assert s.state.quests == before.quests
    assert s.state.party == before.party and s.state.elapsed_rounds == before.elapsed_rounds
    assert s.state.campaign_facts == {"fact.bm.temple_recommendation"}
    routes.rejected(s, lambda: support.act(s, "action.bmu.request_recommendation"))
    support.go(s, "loc.bm.harbor")
    support.go(s, routes.GATE)
    support.talk(s, "actor.bmu.ilvaren")
    assert s.state.quests["quest.bmu.chart"] == "offered"
    assert support.act(s, "action.bmu.read_recommendation").document.id == "bmu.document.recommendation"


def test_statue_deface_and_warning_after_repeatable_search(candidate):
    s = devices.to_gallery()
    for _ in range(20):
        if "plate" in s.state.traps["trap.bmu.statue"].found:
            break
        support.act(s, "action.bmu.search_gallery")
    assert s.state.traps["trap.bmu.statue"].found == ["glyph", "plate"]
    assert devices.exit_to(s, devices.STUDY).confirmation.id == "bmu.warning.statue_cross"
    routes.rejected(s, lambda: support.go(s, devices.STUDY), "confirmation_required")
    assert "bmu.choice.wedge" not in routes.labels(s)
    before = s.state.elapsed_rounds
    support.act(s, "action.bmu.deface")
    assert s.state.elapsed_rounds == before + 10
    assert s.state.traps["trap.bmu.statue"].status == "disarmed"
    before_hp = devices.hp(s)
    support.go(s, devices.STUDY)
    assert devices.hp(s) == before_hp
    assert devices.exit_to(s, devices.GALLERY).confirmation is None


def test_needle_success_then_contents_once(candidate):
    s = devices.to_study()
    for _ in range(20):
        if "needle" in s.state.traps["trap.bmu.needle"].found:
            break
        support.act(s, "action.bmu.search_box")
    assert "needle" in s.state.traps["trap.bmu.needle"].found
    original_rng = s._work.rng
    s._work.rng = ScriptedRng([20] * 20)  # SYNTHETIC successful checks.
    before_hp = devices.hp(s)
    support.act(s, "action.bmu.disarm_needle", hero="shade")
    assert s.state.traps["trap.bmu.needle"].status == "disarmed"
    assert devices.hp(s) == before_hp
    gold = s.state.party.currency_gp
    support.act(s, "action.bmu.pick_lock", hero="shade")
    assert s.state.party.currency_gp == gold
    s.collect_container("container.bmu.strongbox", "shade", expected_revision=s.state.revision)
    assert s.state.party.currency_gp == gold + 40
    assert s.state.containers["container.bmu.strongbox"].taken
    assert sum(i.id == "item.potion_healing" for r in s.state.party.records.values() for i in r.stash) == 1
    s._work.rng = original_rng  # Rejection helper requires the production RNG API.
    routes.rejected(s, lambda: support.act(s, "action.bmu.pick_lock", hero="shade"))


@pytest.mark.parametrize("settlement", ["partial", "abandoned"])
def test_uncharted_room_remains_chartable_after_settlement(candidate, settlement):
    s = support.session(seed=11)
    support.admitted(s)
    if settlement == "partial":
        support.go(s, routes.STAIR)
        support.act(s, "action.bmu.chart_stair")
        support.go(s, routes.GATE)
        support.talk(s, "actor.bmu.ilvaren")
        support.act(s, "action.bmu.report_partial", confirmed=True)
    else:
        support.act(s, "action.bmu.abandon", confirmed=True)
    support.go(s, routes.STAIR)
    support.go(s, routes.OSSUARY)
    support.act(s, "action.bmu.attack_ossuary", confirmed=True)
    support.win(s, "encounter.bmu.ossuary")  # SYNTHETIC settlement.
    support.light(s)
    support.act(s, "action.bmu.chart_ossuary")
    assert "observation.bmu.ossuary" in s.state.facts
    assert s.state.quests["quest.bmu.chart"] == settlement


def test_full_reward_ledger_uses_candidate_variant_ids(candidate):
    package, _ = candidate
    s = support.session(seed=11)
    support.admitted(s)
    before = s.state
    routes.chart_all(s)
    # Collect optional strongbox to check the oracle's 125 gp total.
    support.act(s, "action.bmu.force_box")  # Pens already resolved.
    s.collect_container("container.bmu.strongbox", "ada", expected_revision=s.state.revision)
    routes.back_to_gate(s)
    support.talk(s, "actor.bmu.ilvaren")
    support.act(s, "action.bmu.deliver_papers")  # Papers before full report.
    support.act(s, "action.bmu.report_full")
    assert s.state.party.currency_gp == before.party.currency_gp + 125
    assert all(s.state.party.records[k].xp == r.xp + 675 for k, r in before.party.records.items())
    expected = {r.id: r.variants[0].id for r in package.ir.rewards
                if r.id in {"reward.bmu.ossuary", "reward.bmu.pens", "reward.bmu.loyalists"}}
    expected.update({"reward.bmu.chart": "full", "reward.bmu.papers": "delivered"})
    assert {k: v for k, v in s.state.claimed_rewards.items() if k.startswith("reward.bmu.")} == expected
    routes.rejected(s, lambda: support.act(s, "action.bmu.report_full"))
    routes.rejected(s, lambda: support.act(s, "action.bmu.deliver_papers"))


def test_departure_outcomes_after_extra_message(candidate):
    s = support.session()
    support.admitted(s)
    support.go(s, routes.STAIR)
    support.go(s, routes.OSSUARY)
    support.act(s, "action.bmu.attack_ossuary", confirmed=True)
    support.win(s, "encounter.bmu.ossuary")  # SYNTHETIC settlement.
    support.go(s, "loc.bmu.chapel")
    support.talk(s, "actor.bmu.sefton")
    before = s.state.party.records["ada"].xp
    support.act(s, "action.bmu.let_leave")
    assert s.state.encounters["encounter.bmu.loyalists"] == "departed"
    assert s.state.party.records["ada"].xp == before + 125
    assert "encounter.bmu.loyalists" not in s.state.salvage
    assert s.view().description.id == "bmu.chapel.after_departed"
    assert not s.view().speakers
    routes.rejected(s, lambda: support.act(s, "action.bmu.attack_loyalists", confirmed=True))
