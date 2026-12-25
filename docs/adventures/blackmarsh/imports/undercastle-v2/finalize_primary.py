"""Transcribe completed manual review, not an automatic semantic certification.

Reuse only case coverage indexes and unchanged source observations from the old
review, explicitly replacing all superseded findings. Raw outputs are untouched.
"""
import ast
from datetime import datetime, timezone
from evaluate_raw import BASE, ROOT, read, read_yaml, sha, walk, write

tree = ast.parse((BASE.parent / 'undercastle/finalize_primary.py').read_text(encoding='utf-8'))
tables = {node.targets[0].id: ast.literal_eval(node.value) for node in tree.body
          if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
          and node.targets[0].id in {'NOTES', 'TESTS', 'FIXED_NOTES'}}
NOTES, TESTS, FIXED_NOTES = (tables[k] for k in ['NOTES', 'TESTS', 'FIXED_NOTES'])
NOTES.update({
1: 'False recommendation/admission defaults, no-letter scene, action gates and ordinary Dax policy match. No entry refill. Imported harbor entry matches the revised explicit convention.',
2: 'Full survey permits one-time recommendation acquisition at Mara without time/reward. Portable available_when document, local typed reread and global read_document consumer match.',
3: 'Partial survey uses the same recommendation acquisition branch as full; portable reread is independent of current location.',
5: 'First talk offers; acceptance activates both quests and grants persistent admission atomically. Typed Leave dismisses freely, with no test-injected navigation. No novice warning above level one.',
10: 'Search remains repeatable after maximum discovery and disarm, costs ten rounds, keeps best tiers (glyph10/plate15). Search, chart and disarm remain independent.',
13: 'Needle disarm DC15, failure trigger, lock DC15 and conditional trap_status success text match. Failed-but-inert does not emit successful-disarm prose. Opening and optional collection are separate; contents40gp/one potion and capacity rollback are covered.',
15: 'Only unresolved pens cause force noise; resolved pens permit opening without another fight. Contents remain optional and collect once.',
16: 'First lit chart uses each living hero and DC12 cache policy; exact pool and frozen one-useful-or-none selection persist. Chart/cache remain available after terminal chart settlement. Browser disclosure is not proved.',
20: 'One-to-five observations gate confirmed terminal partial report20gp/400XP. No upgrade; admission, first chart/cache and papers remain usable.',
21: 'Zero observations gate confirmed abandonment. No currency or XP is paid. Admission, first chart/cache and papers remain usable. Ledger representation is adjudicated separately.',
23: 'Full events total2700 party XP; report/papers85gp, optional box40gp reaches125. Ordinary advancement remains engine-owned, no cap or forced level. Native encounter reward variant names may differ.',
24: 'Admission plus intrinsic service affordability/capacity grants one selected-hero potion40gp. Dedicated greeting flag is committed on first eligible conversation, independent of purchase, and survives resume/process restart.',
26: 'Explicit campaign-scoped Accept defeat covers district and opening encounters; confirmation and checkpoint restoration are retained. Real district loss and synthetic opening defeat are separate evidence.',
27: 'Pinned opening imports use the published surface only, with no opening writes. API/save checks cover joined versioned expedition and legacy combat-manual refusal. Harbor entry matches.',
})
FIXED_NOTES.update({
'entry_currency_grant': 'No entry currency grant/effect; purse is engine-owned. Imported harbor entry is correct.',
'chart_abandoned': 'Zero observations and terminal abandoned status, zero gp/XP. Run01 claims an explicit zero-value variant; others do not claim a reward event.',
'strongbox': 'LockDC15/tools; pick10rounds; force100rounds; no needle force trigger; conditional pens noise. Optional take_action collection grants40gp/one potion atomically after opening.',
'accept_defeat': 'Explicit scope=campaign; checkpoint policy and generic consumer include opening encounters. No package-only restriction.',
})
for n in range(1, 6):
    folder = BASE / f'run-{n:02d}'
    result = read(folder / 'evaluation.json')
    assert result['verdict'] == 'pending_manual_review'
    paths = dict(walk(read_yaml(folder / 'candidate.yaml')))
    for key, group in result['inventory_paths'].items():
        for identity, row in group.get('members', {key: group}).items():
            row.update(status='pass' if row['candidate_paths'] else 'missing',
                       reason='Reviewed declaration/import ownership at these indexed paths; differing action IDs preserve reviewed label/location identity.')
    for row in result['edges']:
        row.update(status='pass', reason='Reviewed endpoints, bidirectionality, ten-round cost and full gate conditions. Extra resolved ossuary alternatives in run03 have no playable producer.')
    for key, group in result['fixed_values'].items():
        expanded = [q for p in group['candidate_paths'] for q in
                    ([f'{p}[{i}]' for i in range(len(paths[p]))] if isinstance(paths[p], list) else [p])]
        leaves = {p: v for base in expanded for p, v in walk(paths[base], base)
                  if not isinstance(v, (dict, list)) and '.evidence[' not in p}
        note = FIXED_NOTES[key]
        group.update(candidate_paths=expanded, observed={p: paths[p] for p in expanded},
                     exact_leaf_values=leaves, status='reviewed_match', reason=note)
        group['oracle_leaf_mapping'] = [dict(oracle_path=p, expected=v, candidate_scope_paths=expanded,
            leaf_index='exact_leaf_values', interpretation=note)
            for p,v in walk(group['expected'], f'$.fixed_values.{key}') if not isinstance(v, (dict,list)) or not v]
    evidence = [dict(file=file, test=c['name'], status=c['status'])
                for file in ['routes.json', 'supplemental-routes.json', 'revision-checks.json', 'followup-diagnostics.json']
                for c in read(folder / file)['cases']]
    for case in result['cases']:
        number = int(case['id'][-2:])
        note = NOTES[number]
        if number in {10,11,13}:
            note += ' Explicit carried-light guards reject before the primitive: frozen error-word assertion fails; separate post-freeze diagnostic verifies atomic rejection without assuming wording.'
        if n == 1 and number == 21:
            note += ' Raw zero-value abandoned reward claim violates frozen no-ledger assertion, but diagnostic confirms no payout. This is a driver/ledger expectation difference, not an extra reward.'
        if n == 5:
            note += ' Static review only: missing required Poisoned Needle adaptation invalidates this raw import; all runtime attempts fail at setup.'
        case.update(authoring_result='reviewed_match_static_only' if n == 5 else 'reviewed_match',
                    reason=note, runtime_proven=False,
                    runtime_scope='Partial backend coverage, with synthetic settlements identified. Neither complete oracle case nor normal-player presentation is certified.',
                    route_evidence=[e for e in evidence if any(t in e['test'] for t in TESTS[number])
                                    or ('dark_disarm' in e['test'] and number in {10,11,13})
                                    or ('abandon_pays_zero' in e['test'] and number == 21)])
    result['forbidden_inferences'].update(status='reviewed_no_authored_inference',
        review='Full tables/guards/effects/scenes reviewed: no extra faction, Atacyl conclusion, deciphering, sealed route, recommendation shortcut, armor/magic quality, level cap or opening write. Papers are light-gated in both visible source and pick-up. Pending art is not visual acceptance.')
    result['primary_review'] = dict(reviewer='Codex primary agent based on GPT-6; exact serving ID/settings unavailable',
        completed_at=datetime.now(timezone.utc).isoformat(),
        method='Full run03 entity/guard/effect review and complete semantic differences for other four, source anchors/reports, indexed oracle review, CLI and retained runtime evidence. Not independent.')
    result['verdict'] = 'not_accepted'
    result['blocking_findings'] = (['Missing required Poisoned Needle adaptation; invalid baseline; no runtime or isolated negative-probe proof.'] if n == 5 else
        ['Frozen correction test fails on error wording despite correct atomic dark rejection; retained and diagnosed, not silently waived.'])
    if n == 1:
        result['blocking_findings'].append('Frozen abandonment assertion assumes no ledger claim; raw zero-value claim pays nothing. Retained diagnostic explains the mismatch.')
    result['source_fidelity_assessment'] = 'Source behavior reviewed as matching within backend scope; trial verdict does not assert generator defects for evaluator-assumption failures.' if n < 5 else 'Static behavior largely matches; required adaptation declaration missing. entry_level=1 is reported minimum-admission interpretation rather than intended balance2.'
    write(folder / 'evaluation.json', result)
    record = read(folder / 'record.json')
    record['status'] = 'retained_not_accepted_primary_review_complete'
    write(folder / 'record.json', record)
    print(n, result['verdict'])
