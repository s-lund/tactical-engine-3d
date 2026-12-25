"""Post-freeze diagnostics; never substitutes for frozen failures or repairs IR.

Synthetic discovery/inventory isolates darkness; combat settlement is synthetic.
SRD 5.2 rules/SRD_CC_v5.2.pdf; see NOTICE.
"""
import pytest
from route_harness import candidate, support, routes, devices
from adventure.candidate_v3 import TrapStatus
from adventure.district import condition
from models import ItemStack


@pytest.mark.parametrize('method', ['deface', 'wedge', 'disarm_needle'])
def test_dark_disarm_is_atomic_without_error_word_assumption(candidate, method):
    s = devices.to_study() if method == 'disarm_needle' else devices.to_gallery()
    trap = 'trap.bmu.needle' if method == 'disarm_needle' else 'trap.bmu.statue'
    s._work.state.traps[trap].found = ['needle'] if method == 'disarm_needle' else ['glyph', 'plate']
    s._work.state.party.records['ada'].carried.append(ItemStack(id='iron_spikes', name='Iron Spikes', qty=10))
    s.light('snuff', 'ember', 'torch', expected_revision=s.state.revision)
    before, rng = s.state.model_copy(deep=True), s.rng_state()
    with pytest.raises(ValueError):
        support.act(s, 'action.bmu.' + method, **({'hero': 'shade'} if method == 'disarm_needle' else {}))
    assert s.state == before and s.rng_state() == rng
    pred = TrapStatus(op='trap_status', trap=trap, state='disarmed')
    for status in ['armed', 'inert', 'disarmed']:
        s._work.state.traps[trap].status = status
        assert condition(pred, s.state) == (status == 'disarmed')


def test_abandon_pays_zero_without_assuming_ledger_shape(candidate):
    s = support.session()
    support.admitted(s)
    before = s.state.party.model_copy(deep=True)
    support.act(s, 'action.bmu.abandon', confirmed=True)
    assert s.state.party == before
    assert s.state.quests['quest.bmu.chart'] == 'abandoned'
    routes.rejected(s, lambda: support.act(s, 'action.bmu.abandon', confirmed=True))
