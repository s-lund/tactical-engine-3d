"""Disposable actual study HUD fixture; synthetic source, never admission."""
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine-backend/tests'))


def seed(stage='study'):
    import campaign_packages
    from campaign_api import store, activate
    from campaign_player import PlayerCampaignSession, project
    from test_bm29_document_study_integrated_api import study_packages, cache_packages, heroes
    primary, extension = study_packages() if stage == 'study' else cache_packages()
    campaign_packages.registered_districts = lambda: [extension]
    campaign_packages.readable_districts = lambda: [extension]
    session = PlayerCampaignSession.create(store(), primary.ir, heroes(), catalog=primary.catalog,
        bindings=primary.bindings, districts=[extension], party_name='Document study diagnostic', rng=random.Random(5))
    session.travel('join.study', expected_revision=0)
    session.execute('accept', expected_revision=session.state.revision)
    session.travel('door', expected_revision=session.state.revision)
    session.light('ignite', 'hero', 'torch', expected_revision=session.state.revision)
    if stage == 'study':
        session.execute('take', hero='hero', expected_revision=session.state.revision)
        session.travel('door', expected_revision=session.state.revision)
    else:
        session.execute('take.key', hero='hero', expected_revision=session.state.revision)
        session.execute('unlock.cabinet', hero='hero', expected_revision=session.state.revision)
        session.execute('inspect.cache', expected_revision=session.state.revision)
        if stage == 'cache-dark':
            session.light('snuff', 'hero', 'torch', expected_revision=session.state.revision)
    activate(session)
    return project(session)
