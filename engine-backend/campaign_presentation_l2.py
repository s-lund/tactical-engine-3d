"""BM22 reviewed level-two package and companion, registered for players in BM23.

The retained BM21 raw candidate stays unchanged; BM22 also has an explicit preview.
SRD 5.2 rules/SRD_CC_v5.2.pdf; see repository NOTICE.
"""
from functools import lru_cache

from adventure.candidate_v5 import load_candidate_v5
from adventure.composition_current import Package
from adventure.district_presentation import imported_description_ids, load_presentation
from adventure.district_state import Bindings
from campaign_packages import ROOT, FIXTURES

CANDIDATE = ROOT / 'docs/adventures/blackmarsh/imports/undercastle-l2-v2/run-01/candidate.yaml'
BINDINGS = FIXTURES / 'blackmarsh_undercastle_l2.bindings.json'
MANIFEST = FIXTURES / 'blackmarsh_undercastle_l2.presentation.json'


@lru_cache(maxsize=1)
def level_two_package() -> Package:
    bindings = Bindings.model_validate_json(BINDINGS.read_text(encoding='utf-8'))
    return Package.of(load_candidate_v5(CANDIDATE), bindings=bindings)


def level_two_presentation(session):
    catalog = session.catalog.model_copy(update={'assets': list(session.texts.values())})
    return load_presentation(MANIFEST, session.program, catalog, require_complete=True,
                             description_variants=imported_description_ids(session))
