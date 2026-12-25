"""BM21 evaluator erratum 1 of the frozen revision-2 harness.py (user decision, 1 October 2026).

Two changes only, both marked ERRATUM: BASE names the unchanged revision-2 evidence
directory, and trap discovery tiers are resolved from the candidate's own disarm
methods instead of the BM20 fixture's literal IDs. See ERRATUM.md.
"""
"""BM21 driver harness: run frozen checks against one untouched raw level-two import.

`BM21_RUN=N` selects `run-NN/candidate.yaml`; `BM21_RUN=0` selects the BM20
hand-authored development fixture, used only for preflight before the seal (it
is never generator input or a fresh-import pass). The raw candidate is loaded
with empty integration bindings: journal visibility and objectives are BM22
presentation bindings, so checks assert quest status, not the journal.

Player intents are resolved by reviewed label at the current location, never by
candidate or fixture IDs: `pick` executes the single offered action carrying
that label. Two offered actions with one label is a failure. A label that is not
offered falls back to every declared player action with that label here, so a
rejection check really attempts the candidate's own action. Level-one steps use
the registered blackmarsh_undercastle@3 unchanged. `win` (BM20 support) is a
labelled SYNTHETIC settlement; real seeded fights are in fights.py.
SRD 5.2 rules/SRD_CC_v5.2.pdf; see NOTICE.
"""
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[5]
BASE = Path(__file__).resolve().parent.parent / 'undercastle-l2-v2'  # ERRATUM: the unchanged revision-2 raw output
for path in (ROOT / 'engine-backend', ROOT / 'engine-backend/tests'):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from adventure.candidate_v5 import load_candidate_v5  # noqa: E402
from adventure.composition_current import Package  # noqa: E402
from adventure.district import IntentError, condition  # noqa: E402
from adventure.district_state import Bindings  # noqa: E402
import campaign_packages  # noqa: E402
import undercastle_l2_support as support  # noqa: E402

RUN = int(os.environ.get('BM21_RUN', '0'))
GATE, CHAPEL = 'loc.bmu.gate', 'loc.bmu.chapel'
L2 = 'quest.bmu2.chart'
DARTS = 'trap.bmu2.darts'


def candidate_path(number=RUN):
    if number == 0:
        return campaign_packages.UNDERCASTLE_L2_DEV
    return BASE / f'run-{number:02d}/candidate.yaml'


_PACKAGE = None


def candidate():
    global _PACKAGE
    if _PACKAGE is None:
        _PACKAGE = Package.of(load_candidate_v5(candidate_path()), bindings=Bindings())
    return _PACKAGE


# Every BM20 support helper (session, campaign, resume, level one, promote,
# light, win) now composes the raw candidate instead of the fixture.
support.undercastle_l2_development_package = candidate
campaign_packages.undercastle_l2_development_package = candidate

session, campaign, resume_campaign = support.session, support.campaign, support.resume_campaign
go, talk, light, promote, win = support.go, support.talk, support.light, support.promote, support.win
level_one, quartet, skip_optional, hp = support.level_one, support.quartet, support.skip_optional, support.hp


def here_declared(s, label):
    return [a for a in s.program.actions if getattr(a, 'trigger', 'player') == 'player'
            and a.location == s.state.location and a.label.text_id == label]


def labels(s):
    return {c.label.id for c in s.view().actions}


def choice(s, label):
    found = [c for c in s.view().actions if c.label.id == label]
    assert len(found) <= 1, f'ambiguous offered label {label}: {[c.id for c in found]}'
    return found[0] if found else None


def pick(s, label, **kwargs):
    offered = choice(s, label)
    if offered is not None:
        return skip_optional(s, s.execute(offered.id, expected_revision=s.state.revision, **kwargs))
    declared = here_declared(s, label)
    if not declared:
        raise IntentError(f'no_declared_action:{label}')
    errors = []
    for action in declared:
        try:
            return skip_optional(s, s.execute(action.id, expected_revision=s.state.revision, **kwargs))
        except (IntentError, ValueError) as exc:
            errors.append(exc)
    raise errors[0]


def talk_if(s, actor):
    """Open the conversation when the actor is a speaker here (dialogue scenes)."""
    if actor in s.view().speakers:
        return talk(s, actor)
    return s.view()


def message_ids(view):
    return [m.id for m in view.messages]


def xp(s):
    return {key: r.xp for key, r in s.state.party.records.items()}


def source_of(s, item):
    found = [row for row in s.program.item_sources if row.item == item]
    assert len(found) == 1, f'expected one source of {item}: {[r.id for r in found]}'
    return found[0]


def source_status(s, item):
    return s.state.sources[source_of(s, item).id].status


def listed(s, item):
    """The player projection's available-source rule (campaign_player.py)."""
    row = source_of(s, item)
    status = s.state.sources[row.id].status
    return status == 'carried' or (status == 'available' and row.location == s.state.location
                                   and (getattr(row, 'visible_when', None) is None
                                        or condition(row.visible_when, s.state)))


def paragraphs(s):
    return {p.id for p in s.view().paragraphs}


def exits(s):
    return {e.destination for e in s.view().exits}


def exit_to(s, destination):
    return next(e for e in s.view().exits if e.destination == destination)


def unchanged(s, attempt):
    import pytest
    before, rng = s.state, s.rng_state()
    with pytest.raises((IntentError, ValueError)):
        attempt()
    assert s.state == before and s.rng_state() == rng


def to_gate_and_talk(s):
    back_to_gate(s)
    return talk(s, 'actor.bmu.ilvaren')


def back_to_gate(s):
    path = {'loc.bmu2.hall': 'loc.bmu2.descent', 'loc.bmu2.descent': CHAPEL, CHAPEL: 'loc.bmu.ossuary',
            'loc.bmu.ossuary': 'loc.bmu.stair', 'loc.bmu.stair': GATE, 'loc.bmu2.archive': 'loc.bmu2.hall',
            'loc.bmu2.ring': 'loc.bmu2.hall', 'loc.bmu2.cistern': 'loc.bmu2.hall',
            'loc.bmu2.castellan': 'loc.bmu2.cistern', 'loc.bmu2.workroom': 'loc.bmu2.castellan'}
    while s.state.location != GATE:
        go(s, path[s.state.location], confirmed=True)


def offer(s):
    talk(s, 'actor.bmu.ilvaren')
    return pick(s, 'bmu2.choice.ask_seal')


def admitted(s, *, promote_to=3, outcome='partial'):
    """Level one through real @3 intents (BM20 support), promotion, then the
    level-two offer asked for and accepted at the gate by label."""
    level_one(s, outcome)
    if promote_to:
        promote(s, level=promote_to)
    offer(s)
    return pick(s, 'bmu2.choice.accept_commission')


def descend(s, room='hall'):
    for place in ('loc.bmu.stair', 'loc.bmu.ossuary', CHAPEL, 'loc.bmu2.descent'):
        go(s, place)
    if room != 'descent':
        go(s, 'loc.bmu2.hall')


def clear(s, label, encounter):
    pick(s, label, confirmed=True)
    win(s, encounter)


def clear_hall(s):
    clear(s, 'bmu2.choice.attack_hall', 'encounter.bmu2.hall')


def tier_id(s, concept):
    """ERRATUM: the candidate's own discovery tier for the contract's 'plate' (the
    tier the item disarm requires) or 'holes' (the tier the no-item disarm requires)."""
    trap = next(t for t in s.program.traps if t.id == DARTS)
    method = 'consume_item' if concept == 'plate' else 'no_item'
    return next(m.requires_tier for m in trap.disarm if m.method == method)


def search_until(s, label, tier='plate', limit=20):
    tier = tier_id(s, tier)
    for _ in range(limit):
        if tier in s.state.traps[DARTS].found:
            return
        pick(s, label)
    raise AssertionError(f'{tier} not found in {limit} searches')


def chart(s):
    pick(s, 'bmu2.choice.chart')
    room = s.state.location.rsplit('.', 1)[1]
    assert f'observation.bmu2.{room}' in s.state.facts


def lit_hall(seed=7):
    s = session(seed)
    admitted(s)
    descend(s)
    clear_hall(s)
    light(s)
    return s


def castellan_reached(s):
    """From a lit, cleared hall: the cistern (synthetic win) then the castellan's hall."""
    go(s, 'loc.bmu2.cistern')
    clear(s, 'bmu2.choice.attack_cistern', 'encounter.bmu2.cistern')
    view = go(s, 'loc.bmu2.castellan')
    return view
