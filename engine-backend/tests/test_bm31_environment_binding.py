"""Repaired-span art projection through actual diagnostic span operations."""
import pytest

from adventure.district_presentation import Presentation, build_maps, build_scene
from test_bm29b_operations import perform, resume, session


BASE = '/assets/test/apron.png'
DESCRIPTION = '/assets/test/apron-described.png'
REPAIRED = '/assets/test/apron-repaired.png'


def presentation(host):
    return Presentation.model_validate({
        'package_id': host.program.id,
        'supplemental_assets': [dict(id='art.apron', role='background', subjects=['hub'],
                                     visibility='exterior')],
        'assets': [dict(request='map', url='/assets/test/site.png'),
                   dict(request='art.apron', url=BASE,
                        variants=[dict(description_text_id='description', url=DESCRIPTION)],
                        repaired_span=dict(span='span.probe', url=REPAIRED))],
        'maps': [dict(id='site', site='site', title_text_id='label', background='map',
                      nodes=[dict(location='hub', x=20, y=30, image='art.apron')])],
    })


def assert_art(host, data, expected):
    before, rng, work = host.state, host.rng_state(), host._work
    assert build_scene(host, data).background_url == expected
    assert build_maps(host, data)[0].nodes[0].image_url == expected
    assert host.state == before and host.rng_state() == rng and host._work is work


def test_apron_art_follows_actual_span_after_detour_and_resume(tmp_path):
    host = session(tmp_path, seed=5)
    data = presentation(host)
    assert_art(host, data, DESCRIPTION)

    host.execute('accept', expected_revision=host.state.revision)
    perform(host, 'detour', hero=None)
    assert host.state.flags['open'] and 'support' in host.state.facts
    assert host.state.authored_spans['span.probe'].phase == 'prepared'
    assert_art(host, data, DESCRIPTION)

    perform(host, 'repair')
    span = host.state.authored_spans['span.probe']
    assert span.phase == 'repaired' and span.attempts[-1].roll.success
    assert_art(host, data, REPAIRED)
    assert_art(resume(host, tmp_path), data, REPAIRED)


def test_pending_and_failed_repair_keep_base_art():
    host = session(seed=1)
    data = presentation(host)
    data.assets[1].variants.clear()
    assert_art(host, data, BASE)

    pending = perform(host, 'repair').pending_check
    assert pending is not None and pending.kind == 'tactical_mind'
    assert_art(host, data, BASE)
    host.decide_check(pending.id, 'skip', expected_revision=host.state.revision)
    assert host.state.authored_spans['span.probe'].phase == 'needs_preparation'
    assert_art(host, data, BASE)


@pytest.mark.parametrize('fault, error', [
    ('missing_span', 'presentation_span_variant_scope'),
    ('foreign_owner', 'presentation_span_variant_scope'),
    ('foreign_site', 'presentation_span_variant_scope'),
    ('site_subject', 'presentation_span_variant_scope'),
    ('unguarded_reuse', 'presentation_shared_span_variant'),
    ('base_reuse', 'presentation_shared_span_variant'),
])
def test_repaired_art_rejects_out_of_scope_spans_and_unguarded_urls(fault, error):
    host = session()
    data = presentation(host)
    if fault == 'missing_span':
        data.assets[1].repaired_span.span = 'span.missing'
    elif fault == 'foreign_owner':
        host.program.owner['span.probe'] = 'other.district'
    elif fault == 'foreign_site':
        host.locations['room'].site = 'other.site'
    elif fault == 'site_subject':
        data.supplemental_assets[0].subjects.append('site')
    elif fault == 'unguarded_reuse':
        data.assets[0].url = REPAIRED
    elif fault == 'base_reuse':
        data.assets[1].url = REPAIRED
    with pytest.raises(ValueError, match=error):
        build_scene(host, data)
