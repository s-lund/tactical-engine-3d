"""Reviewed authored Botanical Dwellings and its presentation companion."""
import json
from functools import lru_cache

from adventure.candidate_v8 import load_candidate_v8_static
from adventure.composition_current import Package
from adventure.district_presentation import Presentation, imported_description_ids, validate_presentation
from adventure.district_state import Bindings
from campaign_packages import FIXTURES, ROOT
from campaign_presentation_l2 import MANIFEST as LOWER_WORKS_PRESENTATION

CANDIDATE = ROOT / 'docs/adventures/blackmarsh/imports/botanical-authored-v1/candidate.yaml'
BINDINGS = FIXTURES / 'blackmarsh_botanical.bindings.json'
PRESENTATION = FIXTURES / 'blackmarsh_botanical.presentation.json'


@lru_cache(maxsize=1)
def botanical_package() -> Package:
    bindings = Bindings.model_validate_json(BINDINGS.read_bytes())
    return Package.of(load_candidate_v8_static(CANDIDATE), bindings=bindings)


def botanical_presentation(session) -> Presentation:
    lower_works = json.loads(LOWER_WORKS_PRESENTATION.read_bytes())
    botanical = json.loads(PRESENTATION.read_bytes())
    for key in ('assets', 'maps', 'supplemental_assets'):
        lower_works.setdefault(key, []).extend(botanical.get(key, ()))
    presentation = Presentation.model_validate(lower_works)
    catalog = session.catalog.model_copy(update={'assets': list(session.texts.values())})
    validate_presentation(presentation, session.program, catalog, require_complete=True,
                          description_variants=imported_description_ids(session))
    return presentation
