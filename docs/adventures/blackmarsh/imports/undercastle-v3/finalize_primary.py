"""Transcribe completed primary manual review; never alter frozen raw outputs.

Reporting only. Reuse coverage indexes and explicitly reviewed observations,
not earlier verdicts. This script is not an automatic semantic certifier.
"""
import ast
from datetime import datetime, timezone
from evaluate_raw import BASE, ROOT, read, read_yaml, walk, write

tree = ast.parse((BASE.parent / 'undercastle/finalize_primary.py').read_text(encoding='utf-8'))
tables = {n.targets[0].id: ast.literal_eval(n.value) for n in tree.body
          if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
          and n.targets[0].id in {'NOTES', 'TESTS', 'FIXED_NOTES'}}
NOTES, TESTS, FIXED_NOTES = (tables[k] for k in ['NOTES', 'TESTS', 'FIXED_NOTES'])
NOTES.update({
1: 'False recommendation/admission defaults, no-letter scene, action gates and ordinary Dax policy match. No entry refill. Imported harbor entry matches the explicit convention.',
2: 'Full survey permits one-time recommendation acquisition at Mara without time/reward. Portable available_when document, local typed reread and global read_document consumer match.',
3: 'Partial survey uses the same recommendation acquisition branch as full; portable reread is independent of current location.',
5: 'First talk offers; acceptance activates both quests and grants persistent admission atomically. Typed Leave dismisses freely. No novice warning above level one.',
7: 'Stair chart costs ten rounds without light. Ossuary attack requires confirmation. Until resolution the return edge is the only exit. Withdraw dismisses; physical retreat uses the paid return edge. One-click physical withdrawal remains a BM15 presentation gap, explicitly outside this bounded gate.',
8: 'Exact Skeleton/Zombie references, positions, deployment, dead-only gear, once-only 300 XP and completion callbacks match. Synthetic victories exercise branches; candidate-specific real seeded fights are separately identified, not a complete normal-player victory journey.',
10: 'Search remains repeatable after maximum discovery and disarm, costs ten rounds, keeps best glyph10/plate15 tiers. Search, chart and disarm remain independent. Frozen known-discovery dark checks verify state and RNG unchanged on rejection.',
11: 'Wedge requires discovered plate, one carried spike and ten rounds of carried light. It consumes exactly one spike on success. Warning needs armed status plus plate discovery. Dark and no-spike rejection are covered.',
13: 'Needle disarm DC15, failure trigger, lock DC15 and conditional trap_status=disarmed success text match. Failed-but-inert does not emit success prose. Optional collection is separate from opening; contents40gp/one potion, capacity rollback and dark atomic rejection are covered.',
15: 'Only unresolved pens cause force noise; resolved pens permit opening without another fight. Contents remain optional and collect once.',
16: 'First lit chart uses each living hero and DC12 cache policy; exact pool and frozen one-useful-or-none selection persist. Chart/cache remain available after terminal chart settlement. Browser disclosure is not proved.',
17: 'Departure resolves once with shared500XP, departed actors and no salvage. Departure dialogue occurs once; after_departed text is confined to the location display variant. No sealed-stair/crawlway route.',
20: 'One-to-five observations gate confirmed terminal partial report20gp/400XP. No upgrade; admission, first chart/cache and independent papers remain usable.',
21: 'Zero observations gate confirmed terminal abandonment. No currency or XP is paid; party resources remain unchanged and settlement cannot repeat. Admission, first chart/cache and papers remain usable. Run04 records a zero-valued reward variant; other runs have no claim. Both fit the predeclared behavioral oracle.',
23: 'Full events total2700 party XP; report/papers85gp, optional box40gp reaches125. Ordinary advancement remains engine-owned, no cap or forced level. Native encounter reward variants preserve these values.',
24: 'Admission plus intrinsic service affordability/capacity grants one selected-hero potion40gp. Dedicated initially-false greeting flag is committed on first eligible conversation, independently of purchase, and survives resume/process restart.',
26: 'Explicit campaign-scoped Accept defeat covers district and opening encounters; confirmation/checkpoint restoration retained. Real district loss and synthetic opening defeat are separate evidence.',
27: 'Pinned opening imports use only the published surface, with no opening writes. API/save checks cover joined versioned expedition and legacy combat-manual refusal. Harbor entry matches.',
})
FIXED_NOTES.update({
'entry_currency_grant': 'No entry currency grant/effect; purse is engine-owned. Imported harbor entry is correct.',
'chart_abandoned': 'Zero observations, terminal abandoned status and zero gp/XP. Run04 explicitly claims a zero-valued variant; others make no reward claim. Neither pays anything.',
'strongbox': 'LockDC15/tools; pick10rounds; force100rounds; no needle force trigger; conditional pens noise. Optional take_action collection grants40gp/one potion atomically after opening.',
'accept_defeat': 'Explicit scope=campaign; checkpoint policy and generic consumer include opening encounters. No package-only restriction.',
})
oracle = read(ROOT / 'docs/adventures/blackmarsh/undercastle-expectations-v2.json')
for n in range(1, 6):
    folder = BASE / f'run-{n:02d}'
    result = read(folder / 'evaluation.json')
    assert result['verdict'] == 'pending_manual_review'
    record = read(folder / 'record.json')
    assert record['validator_exit_code'] == 0
    data = read_yaml(folder / 'candidate.yaml')
    paths = dict(walk(data))
    for key, group in result['inventory_paths'].items():
        for identity, row in group.get('members', {key: group}).items():
            assert row['candidate_paths'], (n, key, identity)
            row.update(status='pass', reason='Reviewed declaration/import ownership and full indexed content; differing action IDs preserve source label/location identity.')
    for row in result['edges']:
        row.update(status='pass', reason='Reviewed endpoints, bidirectionality, ten-round cost and full gates. Extra undead resolved-state alternatives have no authored producer and add no reachable bypass.')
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
    evidence = []
    for file, count in [('routes.json', 50), ('supplemental-routes.json', 8), ('revision-checks.json', 14)]:
        suite = read(folder / file)
        assert suite['passed'] == count and suite['failed'] == suite['skipped'] == suite['exit_code'] == 0
        evidence += [dict(file=file, test=c['name'], status=c['status']) for c in suite['cases']]
    negatives = read(folder / 'negative-validation.json')
    assert len(negatives['probes']) == 15 and all(p['isolated_rejection'] for p in negatives['probes'])
    for case in result['cases']:
        number = int(case['id'][-2:])
        case.update(authoring_result='reviewed_match', reason=NOTES[number], runtime_proven=False,
                    runtime_scope='Partial backend coverage with synthetic settlements identified; neither a complete oracle case nor normal-player presentation is certified.',
                    route_evidence=[e for e in evidence if any(t in e['test'] for t in TESTS[number])
                                    or ('dark_disarm' in e['test'] and number in {10,11,13})])
    scopes = {
        'package_version': ['$.package_version'], 'schema_version': ['$.schema_version'],
        'document_portable': [f'$.documents[{i}]' for i in range(len(data['documents']))],
        'disarm_requires_light': [f'$.actions[{i}]' for i,a in enumerate(data['actions']) if a['label']['text_id'] in ['bmu.choice.deface','bmu.choice.wedge','bmu.choice.disarm_needle']],
        'potion_intro': [f'$.scenes[{i}]' for i,s in enumerate(data['scenes']) if s.get('greeting')],
        'contents_policy': ['$.containers[0]'], 'buys_scope': ['$.shops[0]'], 'accept_defeat_scope': ['$.accept_defeat'],
    }
    result['revision_2'] = {k: dict(expected=v, candidate_paths=scopes[k], observed={p:paths[p] for p in scopes[k]},
        status='reviewed_match', scope='Full predicates and policies reviewed; frozen backend checks retained separately.') for k,v in oracle['revision_2'].items()}
    result['forbidden_inferences'].update(status='reviewed_no_authored_inference',
        review='Full tables/guards/effects/scenes reviewed: no extra faction, Atacyl conclusion, deciphering, sealed route, recommendation shortcut, armor/magic quality, level cap or opening write. Papers are light-gated in source visibility and pickup. Pending art is not visual acceptance.')
    result['primary_review'] = dict(reviewer='Codex primary agent based on GPT-6; exact serving ID/settings unavailable',
        completed_at=datetime.now(timezone.utc).isoformat(),
        method='Complete run03 entity/guard/effect review and complete normalized differences for other four; each report, raw adaptations/source anchors, indexed oracle, CLI and retained runtime evidence separately reviewed. Not independent review.')
    result['verdict'] = 'accepted'
    result['blocking_findings'] = []
    result['source_fidelity_assessment'] = 'Accepted for the declared bounded authoring/backend gate, subject to independently recorded review and reconciliation. BM14 art and BM15 controls/journeys remain unproved. Frozen-guide naming erratum is retained; all five executable declarations use the correct source identity.'
    write(folder / 'evaluation.json', result)
    record['status'] = 'retained_accepted_primary_review_complete'
    record['isolation'] = 'Fresh context, eleven-file scope, shared filesystem; not OS isolation.'
    record['reporting_correction'] = 'record_support.py retained a stale ten-file label. Corrected reporting metadata only; actual manifest and launches contain eleven files. Frozen helper unchanged.'
    write(folder / 'record.json', record)
    print(n, result['verdict'])
