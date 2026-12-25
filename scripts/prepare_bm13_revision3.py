"""One-time revision3 driver preparation before any generation; no raw outputs read."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OLD = ROOT / 'docs/adventures/blackmarsh/imports/undercastle-v2'
NEW = OLD.parent / 'undercastle-v3'

def write(name, text):
    target = NEW / name
    assert not target.exists(), target
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding='utf-8', newline='\n')

for name in ['evaluate_raw.py', 'map_evaluation.py', 'run_routes.py', 'route_harness.py',
             'revised_routes.py', 'revised_devices.py', 'revised_combat.py',
             'supplemental_routes.py', 'revision_checks.py', 'negative_probes.py',
             'record_support.py', 'inspect_semantics.py']:
    text = (OLD / name).read_text(encoding='utf-8')
    if name == 'run_routes.py':
        text = text.replace('tmp/bm13-v2', 'tmp/bm13-v3')
    if name == 'record_support.py':
        text = text.replace('/root/bm13_v2_run', '/root/bm13_v3_run')
    if name == 'revised_routes.py':
        old = "    assert 'reward.bmu.chart' not in s.state.claimed_rewards"
        assert old in text
        start = text.index('def test_abandon_only_without_observations_and_pays_nothing():')
        head, tail = text[:start], text[start:]
        tail = tail.replace('    gold = s.state.party.currency_gp', '    before_party = s.state.party.model_copy(deep=True)\n    gold = s.state.party.currency_gp', 1)
        tail = tail.replace(old, "    assert s.state.party == before_party\n    rejected(s, lambda: act(s, 'action.bmu.abandon', confirmed=True))", 1)
        text = head + tail
    if name == 'revision_checks.py':
        text = text.replace("and name != 'test_v3_rejects_invalid_new_constructs'", "and name not in {'test_v3_rejects_invalid_new_constructs',\n                          'test_known_disarm_requires_light_and_failure_is_not_success_copy'}")
        diagnostic = (OLD / 'followup_diagnostics.py').read_text(encoding='utf-8')
        start = diagnostic.index("@pytest.mark.parametrize('method'")
        end = diagnostic.index('\n\ndef test_abandon_pays_zero', start)
        text += '\n\nfrom models import ItemStack\nfrom adventure.candidate_v3 import TrapStatus\nfrom adventure.district import condition\n\n' + diagnostic[start:end] + '\n'
    if name == 'negative_probes.py':
        text = text.replace('Six BM13 evaluator mutations', 'Fifteen BM13 revision3 evaluator mutations')
        at = text.index('\n\nfor arg in sys.argv[1:]:')
        extra = '''
    for index in range(2):
        for mode in ('missing', 'null', 'empty'):
            changed = deepcopy(original)
            trap = changed['traps'][index]
            if mode == 'missing':
                trap.pop('adaptation', None)
            else:
                trap['adaptation'] = None if mode == 'null' else ''
            yield f'trap_{index}_{mode}_adaptation', changed, 'Every supported SRD trap requires its own nonempty adaptation'
'''
        text = text[:at] + '\n' + extra + text[at:]
    write(name, text)
print('Prepared separate revision3 drivers; no prior candidate read or modified.')
