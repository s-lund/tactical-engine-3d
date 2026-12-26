"""Check public Botanical source obligations before full evaluation.

This supplements Candidate8 static validation and composition. It does not
read the withheld expectations or grant candidate admission.
"""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace

from pydantic import TypeAdapter
from yaml import safe_load

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'engine-backend'))

from adventure.candidate_v8 import Condition
from adventure.district import condition
from models import CharacterDraft, ItemStack
from srd.character import finalize_character, unit_from_character
import gear


ROOT = Path(__file__).resolve().parents[1]
ADMITTED = 'fact.bmb.admitted'
SAFE_ACCESS = 'fact.bmb.safe_access'
ANNEX_ADMITTED = 'fact.bmb.annex_admitted'
EAST_PLAN = 'fact.bmb.east_plan'
RESEARCH_METHOD = 'fact.bmb.research_method'
SAMPLES_DOC = 'flag.bmb.samples_documented'
WEST_SPAN = 'span.bmb.west'
BANKS = ('loc.bmb.fork', 'loc.bmb.glasshouse')
DETOUR_ENDPOINTS = ('loc.bmb.fork', 'loc.bmb.east_walk')
CABINET_OBJ = 'object.bmb.herbarium_cabinet'
CABINET_BOX = 'container.bmb.herbarium_cabinet'
REPORT_REWARD = 'reward.bmb.annex_report'
SAFE_ACCESS_REWARD = 'reward.bmb.safe_access'
ANNEX_REWARD = 'reward.bmb.annex'
CONDITION = TypeAdapter(Condition)


def _walk_dicts(value):
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from _walk_dicts(child)
    elif isinstance(value, list):
        for child in value:
            yield from _walk_dicts(child)


_BASE_DRAFT = None


def _mock_party(*, lit: bool = True, visual: bool = True):
    global _BASE_DRAFT
    if _BASE_DRAFT is None:
        contract = json.loads((ROOT / 'docs/focused-party-builds.json').read_text(encoding='utf-8'))
        _BASE_DRAFT = CharacterDraft.model_validate(contract['members'][0]['draft'])
    record = finalize_character(_BASE_DRAFT)
    if lit:
        record.carried.append(ItemStack(id='torch', name=gear.name('torch'), qty=1))
        gear.normalize(record)
        record.equipped.weapon_sets[record.equipped.active_set].off_hand = 'torch'
        record.light_state = {'lit': 'torch', 'fuel': {'torch': 600}}
    else:
        record.light_state = {'lit': None, 'fuel': {}}
    unit = unit_from_character(record, (0, 0), 'S', unit_id=record.id)
    if not visual:
        unit.conditions = [*unit.conditions, 'blinded']
    return SimpleNamespace(units={record.id: unit}, records={record.id: record})


def _mock_program(data):
    locations = [SimpleNamespace(id=row['id'], lighting=row.get('lighting', 'bright'))
                 for row in data.get('locations', [])]
    actors = [SimpleNamespace(id=row['id'], location=row['location'])
              for row in data.get('actors', [])]
    owner = {}
    for table in ('locations', 'actors', 'actions', 'scenes', 'encounters',
                  'quests', 'facts', 'flags', 'containers', 'authored_spans', 'authored_objects'):
        for row in data.get(table, []):
            owner[row['id']] = data.get('id', 'blackmarsh_botanical')
    for dep in data.get('extends', []):
        for row in dep.get('locations', []):
            locations.append(SimpleNamespace(id=row['id'], lighting='bright'))
            owner[row['id']] = dep['package']
        for row in dep.get('actors', []):
            actors.append(SimpleNamespace(id=row['id'], location=row['location']))
            owner[row['id']] = dep['package']
    return SimpleNamespace(locations=locations, actors=actors, owner=owner)


def _mock_state(
    data,
    *,
    location: str,
    campaign_facts: set[str] | None = None,
    facts: set[str] | None = None,
    flags: dict[str, bool] | None = None,
    quests: dict[str, str] | None = None,
    encounters: dict[str, str] | None = None,
    sources: dict[str, str] | None = None,
    containers: dict[str, tuple[str, bool]] | None = None,
    span_phase: str = 'prepared',
    actor_outcomes: dict[str, str] | None = None,
    used_actions: set[str] | None = None,
    lit: bool = True,
    visual: bool = True,
):
    all_flags = {row['id']: bool(row.get('initial', False)) for row in data.get('flags', [])}
    if flags:
        all_flags.update(flags)
    all_quests = {row['id']: row.get('initial', 'unavailable') for row in data.get('quests', [])}
    if quests:
        all_quests.update(quests)
    all_encounters = {row['id']: 'unresolved' for row in data.get('encounters', [])}
    if encounters:
        all_encounters.update(encounters)
    all_sources = {
        row['id']: SimpleNamespace(status='available' if row.get('initially_revealed', True) else 'hidden')
        for row in data.get('item_sources', [])
    }
    if sources:
        for sid, status in sources.items():
            all_sources[sid] = SimpleNamespace(status=status)
    all_containers = {
        row['id']: SimpleNamespace(status='locked', taken=False)
        for row in data.get('containers', [])
    }
    if containers:
        for cid, (status, taken) in containers.items():
            all_containers[cid] = SimpleNamespace(status=status, taken=taken)
    all_actors = {row['id']: 'alive' for row in data.get('actors', [])}
    for dep in data.get('extends', []):
        for row in dep.get('actors', []):
            all_actors[row['id']] = 'alive'
    if actor_outcomes:
        all_actors.update(actor_outcomes)
    all_spans = {
        row['id']: SimpleNamespace(phase=span_phase)
        for row in data.get('authored_spans', [])
    }
    all_caches = {
        row['id']: SimpleNamespace(revealed=False)
        for row in data.get('caches', [])
    }
    return SimpleNamespace(
        location=location,
        campaign_facts=set(campaign_facts or set()),
        facts=set(facts or set()),
        flags=all_flags,
        quests=all_quests,
        encounters=all_encounters,
        sources=all_sources,
        containers=all_containers,
        authored_spans=all_spans,
        actor_outcomes=all_actors,
        used_actions=set(used_actions or set()),
        monster_webs={},
        attempts=set(),
        caches=all_caches,
        traps={},
        party=_mock_party(lit=lit, visual=visual),
    )


def _eval(raw_cond, state, program) -> bool:
    return condition(CONDITION.validate_python(raw_cond), state, program)


def _scene_exposes_action(data, action_id: str, state, program, *, speaker: str | None = None) -> bool:
    for scene in data.get('scenes', []):
        if scene.get('location') != state.location:
            continue
        if speaker is not None and scene.get('speaker') != speaker:
            continue
        if speaker is None and scene.get('speaker') is not None:
            continue
        if action_id in scene.get('actions', []) and _eval(scene['requires'], state, program):
            return True
    return False


def scout_matrix(data, program):
    scouts = {}
    for action in data['actions']:
        op = action['resolution'].get('operation', {})
        if op.get('op') != 'scout_span' or op.get('span') != WEST_SPAN:
            continue
        pair = (action['location'], op['jump_mode'])
        scouts.setdefault(pair, []).append(action)
    open_repairs = []
    for bank in BANKS:
        for jump in ('running', 'standing'):
            rows = scouts.get((bank, jump), [])
            admitted = _mock_state(data, location=bank, campaign_facts={ADMITTED}, span_phase='repaired')
            unadmitted = _mock_state(data, location=bank, campaign_facts=set(), span_phase='repaired')
            if (any(_eval(row['requires'], admitted, program) for row in rows)
                    and not any(_eval(row['requires'], unadmitted, program) for row in rows)):
                open_repairs.append(f'{bank}/{jump}')
    return open_repairs


def contains_text_ref(value, text_id):
    if isinstance(value, dict):
        return value.get('text_id') == text_id or any(contains_text_ref(v, text_id) for v in value.values())
    if isinstance(value, list):
        return any(contains_text_ref(v, text_id) for v in value)
    return False


def _has_claim(effects, event, variant=None):
    return any(
        e.get('op') == 'claim_reward'
        and e.get('event') == event
        and (variant is None or e.get('variant') == variant)
        for e in effects
    )


def _has_set_campaign_fact(effects, fact):
    return any(e.get('op') == 'set_campaign_fact' and e.get('fact') == fact for e in effects)


def _has_learn(effects, fact):
    return any(e.get('op') == 'learn' and e.get('fact') == fact for e in effects)


def check_safe_access_split(data, program):
    issues = []
    repairs = [a for a in data['actions']
               if a['resolution'].get('operation', {}).get('op') == 'attempt_repair'
               and a['resolution'].get('operation', {}).get('span') == WEST_SPAN]
    for bank in BANKS:
        local = [a for a in repairs if a['location'] == bank]
        s_first = _mock_state(data, location=bank, campaign_facts={ADMITTED}, span_phase='prepared')
        s_after = _mock_state(data, location=bank, campaign_facts={ADMITTED, SAFE_ACCESS}, span_phase='prepared')
        e_first = [a for a in local if _eval(a['requires'], s_first, program)
                   and _scene_exposes_action(data, a['id'], s_first, program)]
        e_after = [a for a in local if _eval(a['requires'], s_after, program)
                   and _scene_exposes_action(data, a['id'], s_after, program)]
        if not e_first or not all(
            _has_claim(a['resolution']['success'].get('effects', []), SAFE_ACCESS_REWARD, 'repair')
            and _has_set_campaign_fact(a['resolution']['success'].get('effects', []), SAFE_ACCESS)
            for a in e_first
        ):
            issues.append(f'repair_first_missing_or_unclaimed:{bank}')
        if not e_after or any(
            _has_claim(a['resolution']['success'].get('effects', []), SAFE_ACCESS_REWARD)
            for a in e_after
        ):
            issues.append(f'repair_post_claim_missing_or_double_claims:{bank}')

    detours = [a for a in data['actions']
               if a['resolution'].get('operation', {}).get('op') == 'survey_detour'
               and a['resolution'].get('operation', {}).get('span') == WEST_SPAN]
    for endpoint in DETOUR_ENDPOINTS:
        local = [a for a in detours if a['location'] == endpoint]
        s_first = _mock_state(data, location=endpoint, campaign_facts={ADMITTED}, facts=set())
        s_after = _mock_state(data, location=endpoint, campaign_facts={ADMITTED, SAFE_ACCESS}, facts=set())
        e_first = [a for a in local if _eval(a['requires'], s_first, program)
                   and _scene_exposes_action(data, a['id'], s_first, program)]
        e_after = [a for a in local if _eval(a['requires'], s_after, program)
                   and _scene_exposes_action(data, a['id'], s_after, program)]
        if not e_first or not all(
            _has_claim(a['resolution']['success'].get('effects', []), SAFE_ACCESS_REWARD, 'detour')
            and _has_set_campaign_fact(a['resolution']['success'].get('effects', []), SAFE_ACCESS)
            and _has_learn(a['resolution']['success'].get('effects', []), EAST_PLAN)
            for a in e_first
        ):
            issues.append(f'detour_first_missing_or_unclaimed:{endpoint}')
        if not e_after or any(
            _has_claim(a['resolution']['success'].get('effects', []), SAFE_ACCESS_REWARD)
            for a in e_after
        ) or not all(
            _has_learn(a['resolution']['success'].get('effects', []), EAST_PLAN)
            for a in e_after
        ):
            issues.append(f'detour_post_claim_missing_or_double_claims:{endpoint}')
    return issues


def check_background_map_layers(data):
    issues = []
    locations = {row['id']: row for row in data.get('locations', [])}
    annex = locations.get('loc.bmb.annex')
    if annex is None or annex.get('map_layer') != 'exterior':
        issues.append('loc.bmb.annex.map_layer_not_exterior')
    for asset in data.get('assets', []):
        if asset.get('role') != 'background':
            continue
        room_subjects = [s for s in asset.get('subjects', []) if s in locations]
        if len(room_subjects) != 1:
            issues.append(f"background_room_subject_count:{asset['id']}")
            continue
        loc = locations[room_subjects[0]]
        expected_vis = 'revealed_interior' if loc.get('map_layer') == 'interior' else 'exterior'
        if asset.get('visibility') != expected_vis:
            issues.append(f"background_visibility_mismatch:{asset['id']}:{loc['id']}:{loc.get('map_layer')}!={asset.get('visibility')}")
    return issues


def check_completion_guards(data, program):
    issues = []
    detours = [a for a in data['actions']
               if a['resolution'].get('operation', {}).get('op') == 'survey_detour']
    for endpoint in DETOUR_ENDPOINTS:
        local = [a for a in detours if a['location'] == endpoint]
        for cf in ({ADMITTED}, {ADMITTED, SAFE_ACCESS}):
            done_state = _mock_state(data, location=endpoint, campaign_facts=cf, facts={EAST_PLAN})
            if any(_eval(a['requires'], done_state, program) for a in local):
                issues.append(f'detour_still_eligible_after_east_plan:{endpoint}')

    cab_actions = [a for a in data['actions']
                   if a['resolution'].get('operation', {}).get('op') == 'damage_authored_object'
                   and a['resolution'].get('operation', {}).get('object') == CABINET_OBJ]
    locked_state = _mock_state(
        data, location='loc.bmb.herbarium', campaign_facts={ADMITTED},
        containers={CABINET_BOX: ('locked', False)}, lit=True, visual=True,
    )
    open_state = _mock_state(
        data, location='loc.bmb.herbarium', campaign_facts={ADMITTED},
        containers={CABINET_BOX: ('open', False)}, lit=True, visual=True,
    )
    if not any(_eval(a['requires'], locked_state, program) for a in cab_actions):
        issues.append('cabinet_damage_not_eligible_when_locked')
    if any(_eval(a['requires'], open_state, program) for a in cab_actions):
        issues.append('cabinet_damage_still_eligible_when_open')
    return issues


def check_neutral_bases_and_glasshouse_span(data, program):
    issues = []
    locations = {row['id']: row for row in data.get('locations', [])}
    for lid, expected_id in (
        ('loc.bmb.glasshouse', 'bmb.glasshouse.neutral'),
        ('loc.bmb.court', 'bmb.court.neutral'),
        ('loc.bmb.annex', 'bmb.annex.neutral'),
    ):
        loc = locations.get(lid)
        if loc is None:
            issues.append(f'missing_location:{lid}')
            continue
        desc = loc.get('description', {})
        if desc.get('fallback', {}).get('text_id') != expected_id:
            issues.append(f'neutral_fallback_mismatch:{lid}')
        if desc.get('variants'):
            issues.append(f'neutral_replaced_by_variants:{lid}')

    g_scenes = [s for s in data.get('scenes', []) if s.get('location') == 'loc.bmb.glasshouse' and s.get('speaker') is None]
    unrep_scenes = [s for s in g_scenes if contains_text_ref(s, 'bmb.fork.unrepaired')]
    rep_scenes = [s for s in g_scenes if contains_text_ref(s, 'bmb.fork.repaired')]
    st_prep = _mock_state(data, location='loc.bmb.glasshouse', campaign_facts={ADMITTED}, span_phase='prepared')
    st_need = _mock_state(data, location='loc.bmb.glasshouse', campaign_facts={ADMITTED}, span_phase='needs_preparation')
    st_rep = _mock_state(data, location='loc.bmb.glasshouse', campaign_facts={ADMITTED}, span_phase='repaired')
    if not (
        any(_eval(s['requires'], st_prep, program) for s in unrep_scenes)
        and any(_eval(s['requires'], st_need, program) for s in unrep_scenes)
        and not any(_eval(s['requires'], st_rep, program) for s in unrep_scenes)
    ):
        issues.append('glasshouse_unrepaired_span_narration_invalid')
    if not (
        any(_eval(s['requires'], st_rep, program) for s in rep_scenes)
        and not any(_eval(s['requires'], st_prep, program) for s in rep_scenes)
    ):
        issues.append('glasshouse_repaired_span_narration_invalid')
    return issues


def check_annex_method_variants(data):
    issues = []
    annex_reward = next((r for r in data.get('rewards', []) if r['id'] == ANNEX_REWARD), None)
    annex_enc = next((e for e in data.get('encounters', []) if e['id'] == 'encounter.bmb.annex'), None)
    if annex_reward is None or annex_enc is None:
        return ['missing_annex_reward_or_encounter']
    variants = {v['id']: (v['party_xp'], v['gp'], v.get('quest_status')) for v in annex_reward.get('variants', [])}
    if variants != {'peaceful': (900, 0, None), 'combat': (900, 0, None)}:
        issues.append(f'annex_reward_variants_mismatch:{sorted(variants.items())}')
    if annex_enc.get('reward_event') != ANNEX_REWARD:
        issues.append('annex_encounter_wrong_reward_event')
    if annex_enc.get('resolution_reward_variants') != {'peaceful': 'peaceful', 'combat': 'combat'}:
        issues.append(f"annex_encounter_resolution_reward_variants:{annex_enc.get('resolution_reward_variants')}")
    return issues


def check_court_and_dark_herbarium(data, program):
    issues = []
    actions_by_id = {a['id']: a for a in data.get('actions', [])}
    court_ready = _mock_state(
        data,
        location='loc.bmb.court',
        campaign_facts={ADMITTED},
        facts={RESEARCH_METHOD},
        flags={SAMPLES_DOC: True},
        quests={'quest.bmb.survey': 'active'},
        encounters={'encounter.bmb.court': 'unresolved'},
        actor_outcomes={'actor.bmb.court_tree_1': 'alive', 'actor.bmb.court_tree_2': 'alive'},
        lit=True,
        visual=True,
    )
    agree_ids = {
        a['id'] for a in data.get('actions', [])
        if a['location'] == 'loc.bmb.court'
        and a['resolution'].get('kind') == 'fixed'
        and any(
            e.get('op') == 'resolve_encounter'
            and e.get('encounter') == 'encounter.bmb.court'
            and e.get('method') == 'peaceful'
            for e in a['resolution'].get('result', {}).get('effects', [])
        )
    }
    for tree in ('actor.bmb.court_tree_1', 'actor.bmb.court_tree_2'):
        sp_scenes = [s for s in data.get('scenes', [])
                     if s.get('location') == 'loc.bmb.court' and s.get('speaker') == tree]
        eligible_sp = [s for s in sp_scenes if _eval(s['requires'], court_ready, program)]
        if not eligible_sp:
            issues.append(f'court_speaker_unavailable_when_ready:{tree}')
        for s in sp_scenes:
            attached_agree = [aid for aid in s.get('actions', []) if aid in agree_ids]
            if attached_agree and not (
                _eval(s['requires'], court_ready, program)
                and any(_eval(actions_by_id[aid]['requires'], court_ready, program) for aid in attached_agree)
            ):
                issues.append(f"court_speaker_agree_contradiction:{s['id']}")
    any_agree_reachable = any(
        _eval(s['requires'], court_ready, program)
        and any(aid in agree_ids and _eval(actions_by_id[aid]['requires'], court_ready, program)
                for aid in s.get('actions', []))
        for s in data.get('scenes', [])
        if s.get('location') == 'loc.bmb.court'
    )
    if not any_agree_reachable:
        issues.append('court_agree_unreachable_when_ready')

    herb_dark = _mock_state(
        data,
        location='loc.bmb.herbarium',
        campaign_facts={ADMITTED},
        encounters={'encounter.bmb.herbarium': 'unresolved'},
        actor_outcomes={'actor.bmb.spider_1': 'alive', 'actor.bmb.spider_2': 'alive'},
        lit=False,
        visual=False,
    )
    herb_atk = [
        a for a in data.get('actions', [])
        if a['location'] == 'loc.bmb.herbarium'
        and a['resolution'].get('kind') == 'fixed'
        and any(
            e.get('op') == 'start_encounter' and e.get('encounter') == 'encounter.bmb.herbarium'
            for e in a['resolution'].get('result', {}).get('effects', [])
        )
    ]
    if not any(
        _eval(a['requires'], herb_dark, program)
        and _scene_exposes_action(data, a['id'], herb_dark, program)
        for a in herb_atk
    ):
        issues.append('herbarium_ordinary_attack_blocked_in_dark')
    return issues


def check_sample_doc_and_noops(data, program):
    issues = []
    sample_doc = next((d for d in data.get('documents', []) if d['id'] == 'document.bmb.sample_record'), None)
    if sample_doc is None:
        issues.append('missing_sample_record_document')
    else:
        st_avail = _mock_state(
            data, location='loc.bmb.cistern', campaign_facts={ADMITTED},
            flags={SAMPLES_DOC: True}, sources={'source.bmb.sample_record': 'available'},
            lit=True, visual=True,
        )
        st_carried = _mock_state(
            data, location='loc.bmb.cistern', campaign_facts={ADMITTED},
            flags={SAMPLES_DOC: True}, sources={'source.bmb.sample_record': 'carried'},
            lit=True, visual=True,
        )
        if not _eval(sample_doc['available_when'], st_avail, program):
            issues.append('sample_record_unreadable_while_available')
        if not _eval(sample_doc['available_when'], st_carried, program):
            issues.append('sample_record_unreadable_while_carried')

    completed_refs = {node['action'] for node in _walk_dicts(data) if node.get('op') == 'action_completed'}
    for action in data.get('actions', []):
        res = action.get('resolution', {})
        if res.get('kind') != 'fixed' or action.get('trigger', 'player') != 'player':
            continue
        result = res.get('result', {})
        if (
            not result.get('effects')
            and not result.get('messages')
            and action.get('navigation') is None
            and action['id'] not in completed_refs
        ):
            issues.append(f"empty_noop_action:{action['id']}")
    return issues


def audit(path, expected_sources):
    raw = path.read_bytes()
    data = safe_load(raw)
    program = _mock_program(data)
    scout_routes = scout_matrix(data, program)
    references = [effect['variant'] for action in data['actions']
                  for effect in action['resolution'].get('result', {}).get('effects', [])
                  if effect.get('op') == 'claim_reward' and effect.get('event') == REPORT_REWARD]
    report_variants = [v for reward in data['rewards'] if reward['id'] == REPORT_REWARD for v in reward['variants']]
    art = [asset for asset in data['assets'] if 'loc.bmb.annex' in asset.get('subjects', [])]
    apron_art = [asset for asset in data['assets'] if 'loc.bmb.apron' in asset.get('subjects', [])]

    safe_access_issues = check_safe_access_split(data, program)
    bg_layer_issues = check_background_map_layers(data)
    guard_issues = check_completion_guards(data, program)
    neutral_span_issues = check_neutral_bases_and_glasshouse_span(data, program)
    annex_variant_issues = check_annex_method_variants(data)
    court_herb_issues = check_court_and_dark_herbarium(data, program)
    doc_noop_issues = check_sample_doc_and_noops(data, program)

    checks = {
        'nonempty_quest_success': all(quest.get('required_success') for quest in data['quests']),
        'repair_scout_both_banks_both_modes': len(scout_routes) == 4,
        'repaired_far_bank_narration': any(scene.get('location') == BANKS[1] and
            contains_text_ref(scene, 'bmb.fork.repaired') for scene in data['scenes']),
        'annex_report_variant': references == ['reported'] and len(report_variants) == 1 and
            all((row['id'], row['party_xp'], row['gp'], row['quest_status']) == ('reported', 0, 40, 'resolved')
                for row in report_variants),
        'outdoor_annex_art': len(art) == 1 and art[0].get('visibility') == 'exterior',
        'apron_art_one_room_binding': len(apron_art) == 1 and apron_art[0].get('subjects') == ['loc.bmb.apron'],
        # v12 additions (RECONCILIATION.md §5 items 1-7):
        'safe_access_split_actions': not safe_access_issues,
        'background_map_layer_visibility': not bg_layer_issues,
        'detour_and_cabinet_completion_guards': not guard_issues,
        'additive_neutral_bases_and_glasshouse_span_narration': not neutral_span_issues,
        'annex_encounter_method_variants': not annex_variant_issues,
        'court_ready_speakers_and_dark_herbarium_attack': not court_herb_issues,
        'sample_record_available_and_no_noop_actions': not doc_noop_issues,
    }
    if expected_sources is not None:
        checks['ordered_source_triples'] = data.get('sources') == expected_sources
    details = {
        'safe_access_split_issues': safe_access_issues,
        'background_map_layer_issues': bg_layer_issues,
        'completion_guard_issues': guard_issues,
        'neutral_and_span_issues': neutral_span_issues,
        'annex_method_variant_issues': annex_variant_issues,
        'court_and_herbarium_issues': court_herb_issues,
        'sample_doc_and_noop_issues': doc_noop_issues,
    }
    return dict(candidate=str(path), sha256=sha256(raw).hexdigest(), checks=checks,
                repaired_scout_routes=scout_routes,
                annex_art=[{'id': row['id'], 'visibility': row.get('visibility')} for row in art],
                v12_diagnostics={k: v for k, v in details.items() if v})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidates', nargs='+', type=Path)
    parser.add_argument('--input-freeze', type=Path)
    args = parser.parse_args()
    expected_sources = (json.loads(args.input_freeze.read_bytes())['generation_inputs']
                        if args.input_freeze else None)
    results = [audit(path, expected_sources) for path in args.candidates]
    print(json.dumps(results, indent=2))
    return 0 if all(all(row['checks'].values()) for row in results) else 1


if __name__ == '__main__':
    raise SystemExit(main())
