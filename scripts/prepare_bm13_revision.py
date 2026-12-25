"""One-time evaluator/source scaffolding for the authorized BM13 revision.

Run before freezing or generation. Never reads or writes a candidate output.
"""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / 'docs/adventures/blackmarsh'
OLD = DOC / 'imports/undercastle'
NEW = DOC / 'imports/undercastle-v2'


def write(path, text):
    if path.exists():
        raise ValueError(f'already exists: {path}')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8', newline='\n')


def copy(name, replacements=()):
    text = (OLD / name).read_text(encoding='utf-8')
    for a, b in replacements:
        assert a in text, (name, a)
        text = text.replace(a, b)
    write(NEW / name, text)


def main():
    version = [('adventure_candidates_v2.py', 'adventure_candidates_v3.py'),
               ('undercastle-freeze.json', 'undercastle-v2-freeze.json'),
               ('candidate-contract-v2-freeze.json', 'candidate-contract-v3-freeze.json')]
    copy('evaluate_raw.py', version)
    copy('map_evaluation.py', [('undercastle-expectations.json', 'undercastle-expectations-v2.json')])
    copy('negative_probes.py', [('candidate_v2', 'candidate_v3'), ('adventure.composition import', 'adventure.composition_current import')])
    copy('run_routes.py', [('tmp/bm13', 'tmp/bm13-v2')])
    copy('route_harness.py', [
        ('candidate_v2', 'candidate_v3'),
        ('adventure.composition import', 'adventure.composition_current import'),
        ('import test_undercastle_routes as routes', 'import revised_routes as routes'),
        ('import test_undercastle_devices as devices', 'import revised_devices as devices'),
        ('import test_undercastle_combat as combat', 'import revised_combat as combat'),
        ('    navigation = {}', '    navigation = {}\n    # Typed v3 navigation must remain candidate-owned; no test-only injection.'),
        ('    for a in ir.actions:\n        if a.label.text_id == "bmu.choice.leave":', '    for a in []:\n        if a.label.text_id == "bmu.choice.leave":'),
        ('    path = BASE / f"run-{number:02d}/candidate.yaml"\n    ir = load_candidate_v3(path)',
         '    path = BASE / f"run-{number:02d}/candidate.yaml"\n    if number == 0:\n        from undercastle_v3_support import district\n        ir = district().ir\n    else:\n        ir = load_candidate_v3(path)'),
        ('def test_bm12_route_for_raw_import(candidate, case):', 'def test_revised_route_for_raw_import(candidate, case):'),
        ('    for a in []:', '    for a in []:')])
    copy('supplemental_routes.py', [
        ('    assert s.state.party.currency_gp == gold + 40',
         '    assert s.state.party.currency_gp == gold\n    s.collect_container("container.bmu.strongbox", "shade", expected_revision=s.state.revision)\n    assert s.state.party.currency_gp == gold + 40'),
        ('    routes.back_to_gate(s)\n    support.talk(s, "actor.bmu.ilvaren")\n    support.act(s, "action.bmu.deliver_papers")  # Papers before full report.',
         '    s.collect_container("container.bmu.strongbox", "ada", expected_revision=s.state.revision)\n    routes.back_to_gate(s)\n    support.talk(s, "actor.bmu.ilvaren")\n    support.act(s, "action.bmu.deliver_papers")  # Papers before full report.')])
    for source, dest in [('routes', 'revised_routes'), ('devices', 'revised_devices'), ('combat', 'revised_combat')]:
        text = (ROOT / f'engine-backend/tests/test_undercastle_{source}.py').read_text(encoding='utf-8')
        text = '# Revised source oracle for BM13 revision 2. Original BM12 tests remain unchanged.\n' + text
        if source == 'routes':
            text = text.replace("assert 'bmu.mara.potions' in [p.id for p in s.view().paragraphs]", "assert 'bmu.mara.potions' in [m.id for m in s.view().messages]")
            for event in ('ossuary', 'pens', 'loyalists'):
                text = text.replace(f"'reward.bmu.{event}': 'resolved'", f"'reward.bmu.{event}': s.rewards['reward.bmu.{event}'].variants[0].id")
        elif source == 'devices':
            text = text.replace("'bmu.choice.search_gallery' not in labels(s)", "'bmu.choice.search_gallery' in labels(s)")
            text = text.replace("'bmu.choice.search_box' not in labels(s)", "'bmu.choice.search_box' in labels(s)")
            text = text.replace('    assert s.state.party.currency_gp == gold + 40',
                                '    assert s.state.party.currency_gp == gold\n    s.collect_container("container.bmu.strongbox", "shade", expected_revision=s.state.revision)\n    assert s.state.party.currency_gp == gold + 40')
            text = text.replace("    assert s.state.mode == 'explore' and s.state.party.currency_gp == gold + 40",
                                "    assert s.state.mode == 'explore' and s.state.party.currency_gp == gold\n    assert not s.state.containers['container.bmu.strongbox'].taken")
            text = text.replace("    assert view.messages[0].id == 'bmu.box.needle_triggered'", "    assert view.messages[0].id == 'bmu.box.needle_triggered'\n    assert 'bmu.box.needle_disarmed' not in [m.id for m in view.messages]")
        else:
            start = text.index('def test_opening_fights_never_offer_accept_defeat():')
            text = text[:start] + text[start:].replace('    assert s.view().accept_defeat is None', '    assert s.view().accept_defeat is not None').replace(
                "    with pytest.raises(ValueError, match='accept_defeat_unavailable'):\n        s.accept_defeat(expected_revision=s.state.revision, confirmed=True)",
                "    s.accept_defeat(expected_revision=s.state.revision, confirmed=True)\n    assert s.state.mode == 'explore'")
            text = text.replace('test_opening_fights_never_offer_accept_defeat', 'test_opening_fights_offer_campaign_accept_defeat')
        write(NEW / f'{dest}.py', text)
    harness = NEW / 'route_harness.py'
    text = harness.read_text(encoding='utf-8').replace('test_opening_fights_never_offer_accept_defeat', 'test_opening_fights_offer_campaign_accept_defeat')
    # Remove the old evaluator's inferred navigation altogether.
    start, end = text.index('    navigation = {}'), text.index('    return Package.of(ir, bindings=bindings), action_map')
    text = text[:start] + '    bindings = Bindings()\n' + text[end:]
    harness.write_text(text, encoding='utf-8', newline='\n')
    oracle = json.loads((DOC / 'undercastle-expectations.json').read_text(encoding='utf-8'))
    oracle.update(format='blackmarsh-authoring-expectations-v2',
                  scope='UNDERCASTLE.md v1, UNDERCASTLE_CONTRACTS_V2.md and unchanged reviewed catalog; candidate v3.',
                  reviewer='Codex primary agent; reviewed before fresh generation, not an independent-model review.')
    amendments = {
        2: ' Letter acquired once; readable anywhere through typed document view; only Mara message on acquisition.',
        3: ' Same portable document behavior after partial survey.',
        10: ' Search remains repeatable at maximum discovery and after disarm. Known disarm still requires light.',
        11: ' Wedging requires carried light for the whole minute even after plate discovery.',
        13: ' Disarmed success message excludes triggered/inert failure. Open box contents remain optional; explicit collection grants gp and potion together once, subject to capacity.',
        14: ' Opening succeeds without potion capacity; the optional contents remain inside.',
        15: ' Quiet opening does not automatically collect contents.',
        16: ' First lit pens chart/cache attempt remains possible after partial/abandon.',
        17: ' Only departure dialogue is a result message; departed description remains a location variant.',
        20: ' Admission persists and later first charting/cache access remains available.',
        21: ' Admission persists and later first charting/cache access remains available.',
        22: ' Available-source listing and found paragraph require light; carried papers remain visible.',
        23: ' The 125 gp route explicitly collects the optional box; report plus papers alone pays 85 gp.',
        24: ' Introduction emits once on first conversation after admission, even without purchase; persisted across restart.',
        25: ' Resale restricted to eligible stock item kinds; reject priced equipment outside stock.',
        26: ' Campaign concession includes opening encounters when this package is joined.',
        27: ' Package version 2 with imported harbor entry; original opening pin unchanged.'}
    for case in oracle['cases']:
        case['then'] += amendments.get(int(case['id'].split('U')[1]), '')
    oracle['revision_2'] = dict(package_version=2, schema_version=3, document_portable=True,
                              disarm_requires_light=True, potion_intro='first_conversation_after_admission',
                              contents_policy='take_action', buys_scope='stock', accept_defeat_scope='campaign')
    write(DOC / 'undercastle-expectations-v2.json', json.dumps(oracle, ensure_ascii=False, indent=2) + '\n')


if __name__ == '__main__':
    main()
