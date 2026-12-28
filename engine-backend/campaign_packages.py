"""Registered candidate packages remain distinct from legacy AdventureIR files.

A Blackmarsh campaign pins an ordered package set: the opening first, then any
registered districts. Registration is explicit and versioned through each
package's pin; existing campaigns receive a new district only through the
campaign join migration (adventure/campaign.py:join_districts). A corrected
package version reaches them through the upgrade migration (upgrade_districts).
"""
from functools import lru_cache
from pathlib import Path

from adventure.composition_current import Package
from adventure.loader import load_candidate, load_catalog_fast as load_catalog, read_yaml_fast as read_yaml
from adventure.district_state import Bindings
from adventure.district_presentation import load_presentation

ROOT = Path(__file__).resolve().parents[1]
SCENARIO_ID = 'blackmarsh_opening'
FIXTURES = ROOT / 'engine-backend/adventure/fixtures'
# BM11/BM12 hand-authored DEVELOPMENT fixture for the undercastle. It is not one
# of the five BM13 imports and is never registered for player campaigns.
UNDERCASTLE_DEV = FIXTURES / 'development/blackmarsh_undercastle.yaml'
UNDERCASTLE_DEV_BINDINGS = FIXTURES / 'development/blackmarsh_undercastle.bindings.json'
# BM15 registered the unchanged, accepted BM13 revision-3 run-01 import
# (blackmarsh_undercastle@2). BM17 retires it: it stays readable so that saves
# pinned to it can resume and upgrade, but it is never joined or created again.
# Its raw file is never edited here.
UNDERCASTLE_R2 = ROOT / 'docs/adventures/blackmarsh/imports/undercastle-v3/run-01/candidate.yaml'
# BM17: blackmarsh_undercastle@3 is run-01 plus the recorded study-side statue
# erratum (candidate contract v4); see undercastle-r3/ERRATUM.md.
UNDERCASTLE = ROOT / 'docs/adventures/blackmarsh/undercastle-r3/candidate.yaml'
# BM20 hand-authored DEVELOPMENT fixture for the undercastle's second level
# (candidate v5). It is not a BM21 import and is never registered for players.
UNDERCASTLE_L2_DEV = FIXTURES / 'development/blackmarsh_undercastle_l2.yaml'
UNDERCASTLE_L2_DEV_BINDINGS = FIXTURES / 'development/blackmarsh_undercastle_l2.bindings.json'
COMPOSED_PRESENTATION = FIXTURES / 'blackmarsh_undercastle.presentation.json'
# Player objectives and quest visibility beside the immutable import, like the
# opening's BM08 bindings. Part of the pinned package fingerprint.
UNDERCASTLE_BINDINGS = FIXTURES / 'blackmarsh_undercastle.bindings.json'


@lru_cache(maxsize=1)
def package():
    ir = load_candidate(ROOT / 'docs/adventures/blackmarsh/imports/v2/run-01/candidate.yaml')
    catalog = load_catalog(ir.text_catalog)
    catalog.require_approved()
    bindings = Bindings.model_validate_json((FIXTURES / 'blackmarsh_opening.bindings.json').read_text(encoding='utf-8'))
    presentation = load_presentation(FIXTURES / 'blackmarsh_opening.presentation.json',
                                     ir, catalog, require_complete=True)
    return ir, catalog, bindings, presentation


@lru_cache(maxsize=1)
def primary_package() -> Package:
    ir, catalog, bindings, _ = package()
    return Package.of(ir, catalog, bindings)


def _undercastle_bindings():
    return Bindings.model_validate_json(UNDERCASTLE_BINDINGS.read_text(encoding='utf-8'))


@lru_cache(maxsize=1)
def undercastle_package() -> Package:
    from adventure.candidate_v4 import load_candidate_v4
    return Package.of(load_candidate_v4(UNDERCASTLE), bindings=_undercastle_bindings())


@lru_cache(maxsize=1)
def retired_undercastle_package() -> Package:
    from adventure.candidate_v3 import load_candidate_v3
    return Package.of(load_candidate_v3(UNDERCASTLE_R2), bindings=_undercastle_bindings())


def registered_districts() -> list[Package]:
    """Districts that new player campaigns pin and existing ones join, in dependency order.

    BM17 provides the corrected undercastle, BM23 the lower works and BM33
    the authored Botanical Dwellings.
    Tests may substitute the development fixture explicitly.
    """
    from campaign_presentation_botanical import botanical_package
    from campaign_presentation_l2 import level_two_package
    return [undercastle_package(), level_two_package(), botanical_package()]


def district_upgrades() -> list[tuple[Package, Package]]:
    """(retired, successor) pairs: saves pinned to the retired package upgrade at
    their next quiet exploration checkpoint (adventure/campaign.py:upgrade_districts)."""
    return [(retired_undercastle_package(), undercastle_package())]


def readable_districts() -> list[Package]:
    """Every package a stored record may still pin: the registered ones plus the
    retired ones, so deferred records and older manual saves resume before upgrading."""
    return [*registered_districts(), *(old for old, _ in district_upgrades())]


def upgrade_notes(steps, state) -> list[str]:
    """One-time interface lines after an upgrade (BM17). They report the change
    only: the statue detail appears only to a party that already knows the trap."""
    notes = []
    for old, new in steps:
        if (old.id, old.ir.package_version, new.ir.package_version) != ('blackmarsh_undercastle', 2, 3):
            continue
        line = 'This expedition now uses the corrected undercastle. Your progress is unchanged.'
        trap = state.traps.get('trap.bmu.statue')
        if trap is not None and (trap.triggers or trap.found):
            line += ' The statue passage can now also be searched and disarmed from the study.'
        notes.append(line)
    return notes


def presentation_for(session, *, verified_pins=None):
    """The reviewed art manifest for exactly this session's pinned package set.

    An opening-only campaign keeps the BM07 manifest. The BM14 companion is
    validated against the composed program and only applies to an exact
    registered or retired undercastle pin. BM23 selects the BM22 companion for
    the exact undercastle@3 plus accepted lower-works pins; other district sets
    (including test fixtures) receive the opening manifest without district art.
    """
    _, _, _, opening = package()
    if len(session.packages) <= 1:
        return opening
    pkg_fps = (
        tuple(row.fingerprint for row in verified_pins)
        if verified_pins is not None and len(verified_pins) == len(session.packages)
        else tuple(p.fingerprint() for p in session.packages)
    )
    cached = _composed.get(pkg_fps)
    if cached is not None:
        return cached
    districts = session.packages[1:]
    from campaign_presentation_l2 import level_two_package, level_two_presentation
    uc = undercastle_package()
    l2 = level_two_package()
    if any(p.id == 'blackmarsh_botanical' for p in districts):
        from campaign_presentation_botanical import botanical_package, botanical_presentation
        expected = (uc, l2, botanical_package())
        if (len(districts) == 3 and districts[0] is expected[0]
                and districts[1] is expected[1] and districts[2] is expected[2]):
            if pkg_fps not in _composed:
                _composed[pkg_fps] = botanical_presentation(session)
            return _composed[pkg_fps]
        pins = {(p.id, fp) for p, fp in zip(districts, pkg_fps[1:])}
        if pins == {(district.id, district.fingerprint()) for district in expected}:
            if pkg_fps not in _composed:
                _composed[pkg_fps] = botanical_presentation(session)
            return _composed[pkg_fps]
    else:
        if len(districts) == 2 and districts[0] is uc and districts[1] is l2:
            if pkg_fps not in _composed:
                _composed[pkg_fps] = level_two_presentation(session)
            return _composed[pkg_fps]
        if len(districts) == 1 and (districts[0] is uc or districts[0] is retired_undercastle_package()):
            return _composed_presentation(session, key=pkg_fps)
        pins = {(p.id, fp) for p, fp in zip(districts, pkg_fps[1:])}
    if pins == {(d.id, d.fingerprint()) for d in (uc, l2)}:
        if pkg_fps not in _composed:
            _composed[pkg_fps] = level_two_presentation(session)
        return _composed[pkg_fps]
    if not any(pins == {(d.id, d.fingerprint())} for d in (uc, retired_undercastle_package())):
        return opening
    return _composed_presentation(session, key=pkg_fps)


_composed = {}


def _composed_presentation(session, *, key=None):
    # An exact pin fixes the composed program, so one validated copy per pin serves
    # all sessions; build_maps/build_scene still revalidate on every projection.
    if key is None:
        key = tuple(p.fingerprint() for p in session.packages)
    if key not in _composed:
        catalog = session.catalog.model_copy(update={'assets': list(session.texts.values())})
        _composed[key] = load_presentation(COMPOSED_PRESENTATION, session.program, catalog, require_complete=True)
    return _composed[key]


@lru_cache(maxsize=1)
def undercastle_development_package() -> Package:
    from adventure.candidate_v2 import load_candidate_v2
    ir = load_candidate_v2(UNDERCASTLE_DEV)
    bindings = Bindings.model_validate_json(UNDERCASTLE_DEV_BINDINGS.read_text(encoding='utf-8'))
    return Package.of(ir, load_catalog(ir.text_catalog), bindings)


@lru_cache(maxsize=1)
def undercastle_l2_development_package() -> Package:
    """BM20 development fixture; tests pass it explicitly (never registered)."""
    from adventure.candidate_v5 import load_candidate_v5
    bindings = Bindings.model_validate_json(UNDERCASTLE_L2_DEV_BINDINGS.read_text(encoding='utf-8'))
    return Package.of(load_candidate_v5(UNDERCASTLE_L2_DEV), bindings=bindings)


@lru_cache(maxsize=1)
def optional_arc_packages() -> tuple[dict[str, object], ...]:
    """Optional L5+ Blackmarsh regional arcs reachable from Castle Blackmarsh (0913).

    Kept separate from `registered_districts()` so frozen historical Candidate
    package pins (`opening`, `undercastle@3`, `lower_works`, `blackmarsh_botanical@1`)
    and Schema-12/13 save fingerprints stay byte-identical while normal campaigns
    gain full Borders (Slice 1 + Slice 2) and Atacyl's Legacy (Slice 1) entry.
    Legacy Slice 2 (deeper Undercastle) remains intentionally deferred.
    """
    from adventure.borders_operations import load_slice1_fixture, load_slice2_fixture
    from adventure.district_presentation import Presentation
    from campaign_arcs_dragon_mountain import DRAGON_MOUNTAIN_MAP_URL, DRAGON_MOUNTAIN_SLICE2_MAP_URL
    from campaign_arcs_ostrobard import OSTROBARD_MAP_URL, OSTROBARD_SLICE2_MAP_URL
    from campaign_arcs_smoking_bay import SMOKING_BAY_MAP_URL, SMOKING_BAY_SLICE2_MAP_URL
    from campaign_arcs_western_wilds import WESTERN_WILDS_MAP_URL, WESTERN_WILDS_SLICE2_MAP_URL
    from campaign_arcs_southern_frontier import SOUTHERN_FRONTIER_MAP_URL, SOUTHERN_FRONTIER_SLICE2_MAP_URL
    from campaign_arcs_greywoods_shire import GREYWOODS_SHIRE_MAP_URL, GREYWOODS_SHIRE_SLICE2_MAP_URL
    from campaign_arcs_northeast_wilds import NORTHEAST_WILDS_MAP_URL, NORTHEAST_WILDS_SLICE2_MAP_URL
    from campaign_arcs_castle_intrigue import CASTLE_INTRIGUE_MAP_URL, CASTLE_INTRIGUE_SLICE2_MAP_URL

    b1_fix, b1_cat = load_slice1_fixture()
    b2_fix, b2_cat = load_slice2_fixture()
    legacy_path = FIXTURES / 'development/blackmarsh_legacy_slice1.yaml'
    legacy_raw = read_yaml(legacy_path)
    legacy_cat = load_catalog(legacy_raw['text_catalog'], approved=True)
    legacy_docs = ROOT / 'docs/adventures/blackmarsh/legacy'
    Bindings.model_validate_json((legacy_docs / 'proposed_bindings.json').read_text(encoding='utf-8'))
    Presentation.model_validate_json((legacy_docs / 'proposed_presentation.json').read_text(encoding='utf-8'))

    r1_raw = read_yaml(FIXTURES / 'development/blackmarsh_raven_slice1.yaml')
    r2_raw = read_yaml(FIXTURES / 'development/blackmarsh_raven_slice2.yaml')
    raven_cat = load_catalog(r1_raw['text_catalog'], approved=True)
    raven_docs = ROOT / 'docs/adventures/blackmarsh/raven'
    Bindings.model_validate_json((raven_docs / 'proposed_bindings.json').read_text(encoding='utf-8'))
    Presentation.model_validate_json((raven_docs / 'proposed_presentation.json').read_text(encoding='utf-8'))

    v1_raw = read_yaml(FIXTURES / 'development/blackmarsh_vasan_slice1.yaml')
    v2_raw = read_yaml(FIXTURES / 'development/blackmarsh_vasan_slice2.yaml')
    vasan1_cat = load_catalog(v1_raw['text_catalog'], approved=True)
    vasan2_cat = load_catalog(v2_raw['text_catalog'], approved=True)
    vasan_docs = ROOT / 'docs/adventures/blackmarsh/vasan'
    Bindings.model_validate_json((vasan_docs / 'proposed_bindings.json').read_text(encoding='utf-8'))
    Presentation.model_validate_json((vasan_docs / 'proposed_presentation.json').read_text(encoding='utf-8'))

    sb1_raw = read_yaml(FIXTURES / 'development/blackmarsh_smoking_bay_slice1.yaml')
    sb2_raw = read_yaml(FIXTURES / 'development/blackmarsh_smoking_bay_slice2.yaml')
    sb1_cat = load_catalog(sb1_raw['text_catalog'], approved=True)
    sb2_cat = load_catalog(sb2_raw['text_catalog'], approved=True)

    ost1_raw = read_yaml(FIXTURES / 'development/blackmarsh_ostrobard_slice1.yaml')
    ost2_raw = read_yaml(FIXTURES / 'development/blackmarsh_ostrobard_slice2.yaml')
    ost1_cat = load_catalog(ost1_raw['text_catalog'], approved=True)
    ost2_cat = load_catalog(ost2_raw['text_catalog'], approved=True)

    dm1_raw = read_yaml(FIXTURES / 'development/blackmarsh_dragon_mountain_slice1.yaml')
    dm2_raw = read_yaml(FIXTURES / 'development/blackmarsh_dragon_mountain_slice2.yaml')
    dm1_cat = load_catalog(dm1_raw['text_catalog'], approved=True)
    dm2_cat = load_catalog(dm2_raw['text_catalog'], approved=True)

    ww1_raw = read_yaml(FIXTURES / 'development/blackmarsh_western_wilds_slice1.yaml')
    ww2_raw = read_yaml(FIXTURES / 'development/blackmarsh_western_wilds_slice2.yaml')
    ww1_cat = load_catalog(ww1_raw['text_catalog'], approved=True)
    ww2_cat = load_catalog(ww2_raw['text_catalog'], approved=True)

    sf1_raw = read_yaml(FIXTURES / 'development/blackmarsh_southern_frontier_slice1.yaml')
    sf2_raw = read_yaml(FIXTURES / 'development/blackmarsh_southern_frontier_slice2.yaml')
    sf1_cat = load_catalog(sf1_raw['text_catalog'], approved=True)
    sf2_cat = load_catalog(sf2_raw['text_catalog'], approved=True)

    gw1_raw = read_yaml(FIXTURES / 'development/blackmarsh_greywoods_shire_slice1.yaml')
    gw2_raw = read_yaml(FIXTURES / 'development/blackmarsh_greywoods_shire_slice2.yaml')
    gw1_cat = load_catalog(gw1_raw['text_catalog'], approved=True)
    gw2_cat = load_catalog(gw2_raw['text_catalog'], approved=True)

    nw1_raw = read_yaml(FIXTURES / 'development/blackmarsh_northeast_wilds_slice1.yaml')
    nw2_raw = read_yaml(FIXTURES / 'development/blackmarsh_northeast_wilds_slice2.yaml')
    nw1_cat = load_catalog(nw1_raw['text_catalog'], approved=True)
    nw2_cat = load_catalog(nw2_raw['text_catalog'], approved=True)

    ci1_raw = read_yaml(FIXTURES / 'development/blackmarsh_castle_intrigue_slice1.yaml')
    ci2_raw = read_yaml(FIXTURES / 'development/blackmarsh_castle_intrigue_slice2.yaml')
    ci1_cat = load_catalog(ci1_raw['text_catalog'], approved=True)
    ci2_cat = load_catalog(ci2_raw['text_catalog'], approved=True)

    return (
        {
            'id': 'blackmarsh_borders_slice1',
            'arc': 'borders',
            'slice': 'slice1',
            'version': b1_fix.package_version,
            'title': 'Rangers & Disputed Borders — Slice 1 (0407 / 0702 / 0912 / 1113)',
            'subtitle': 'Blackoak Castle, Muncaester Troll Caravan, Fishing Island Signals & Inuacus Keep',
            'level_band': list(b1_fix.entry_level_band),
            'optional_entry': True,
            'hub_locations': ['loc.bm.harbor', 'loc.bm.temple', 'loc.bm.inn', 'loc.bmu.gate'],
            'text_catalog': b1_cat.id,
            'map_url': '/assets/scenes/blackmarsh_borders/borders_region_map-v1.png',
        },
        {
            'id': 'blackmarsh_borders_slice2',
            'arc': 'borders',
            'slice': 'slice2',
            'version': b2_fix.package_version,
            'title': 'Rangers & Disputed Borders — Slice 2 (0309 / 0107 / 1316)',
            'subtitle': "Ruined Wizard's Keep (Oozes), Sigrun's 3-Stage March & Jorvik Politics",
            'level_band': list(b2_fix.entry_level_band),
            'optional_entry': True,
            'hub_locations': ['loc.bm.harbor', 'loc.bm.temple', 'loc.bm.inn', 'loc.bmu.gate'],
            'text_catalog': b2_cat.id,
            'map_url': '/assets/scenes/blackmarsh_borders/wizards_ooze_keep-v1.png',
        },
        {
            'id': 'blackmarsh_legacy_slice1',
            'arc': 'legacy',
            'slice': 'slice1',
            'version': int(legacy_raw.get('package_version', 1)),
            'title': "Atacyl's Legacy — Slice 1 (0918 Conclave & 1214 Coven)",
            'subtitle': "Sir Autse Darkheart's Bluff Conclave, Sun-Shutters & Atacyl's Surviving Coven",
            'level_band': [5, 8],
            'optional_entry': True,
            'hub_locations': ['loc.bm.temple', 'loc.bmu.gate', 'loc.bm.inn', 'loc.bm.harbor'],
            'text_catalog': legacy_cat.id,
            'map_url': '/assets/scenes/blackmarsh_legacy/conclave_map-v1.png',
        },
        {
            'id': 'blackmarsh_raven_slice1',
            'arc': 'raven',
            'slice': 'slice1',
            'version': int(r1_raw.get('package_version', 1)),
            'title': 'Raven Pressure & Resistance — Slice 1 (1602 / 1905 / 1701)',
            'subtitle': "Wessex Keep Charter, Rinisar's Hydra Drive & the Five-Headed Tide-Cave Hydra",
            'level_band': list(r1_raw.get('level_band', [6, 8])),
            'optional_entry': True,
            'hub_locations': ['loc.bm.harbor', 'loc.bmu.gate', 'loc.bm.temple', 'loc.bm.inn'],
            'text_catalog': raven_cat.id,
            'map_url': '/assets/scenes/blackmarsh_raven/raven_region_map-v1.png',
        },
        {
            'id': 'blackmarsh_raven_slice2',
            'arc': 'raven',
            'slice': 'slice2',
            'version': int(r2_raw.get('package_version', 1)),
            'title': 'Raven Pressure & Resistance — Slice 2 (1911 / 2109 / 2207 / 1807)',
            'subtitle': "Orc Tribute Network, Kinkaris Double-Ledger & Autarch Elana's Three-Lever HQ Climax",
            'level_band': list(r2_raw.get('level_band', [8, 10])),
            'optional_entry': True,
            'hub_locations': ['loc.bm.harbor', 'loc.bmu.gate', 'loc.bm.temple', 'loc.bm.inn'],
            'text_catalog': raven_cat.id,
            'map_url': '/assets/scenes/blackmarsh_raven/elana_sanctum-v1.png',
        },
        {
            'id': 'blackmarsh_vasan_slice1',
            'arc': 'vasan',
            'slice': 'slice1',
            'version': int(v1_raw.get('package_version', 1)),
            'title': 'Vasan Coast — Slice 1 (2411 / 1515 / 2707 / 2706 / 2015 / 1406)',
            'subtitle': "Ysby, Tavis's Shrine, Kostbera's Omens, the Giant-Crab Shoals & Egil Longhair's Sunrise Raid",
            'level_band': [int(v1_raw.get('entry_level', 6)), int(v1_raw.get('target_exit_level', 8))],
            'optional_entry': True,
            'hub_locations': ['loc.bm.harbor', 'loc.bmu.gate', 'loc.bm.temple', 'loc.bm.inn'],
            'text_catalog': vasan1_cat.id,
            'map_url': '/assets/scenes/blackmarsh_vasan/vasan_coast_map-v1.png',
        },
        {
            'id': 'blackmarsh_vasan_slice2',
            'arc': 'vasan',
            'slice': 'slice2',
            'version': int(v2_raw.get('package_version', 1)),
            'title': 'Vasan Succession — Slice 2 (2505 / 2509 / 2704 / 0913)',
            'subtitle': "King Ragnar's Lost Signet, Daretop's Failing Chief, Chief Yngvar's Holmgang & the Thingstead",
            'level_band': [int(v2_raw.get('entry_level', 8)), int(v2_raw.get('target_exit_level', 10))],
            'optional_entry': True,
            'hub_locations': ['loc.bm.harbor', 'loc.bmu.gate', 'loc.bm.temple', 'loc.bm.inn'],
            'text_catalog': vasan2_cat.id,
            'map_url': '/assets/scenes/blackmarsh_vasan/taldane_hall-v1.png',
        },
        {
            'id': 'blackmarsh_smoking_bay_slice1',
            'arc': 'smoking_bay',
            'slice': 'slice1',
            'version': int(sb1_raw.get('package_version', 1)),
            'title': 'Smoking Bay — Slice 1 (0909 / 1107 / 1112 / 1816 / 2618)',
            'subtitle': "Maelstrom Water Elemental, King Neptar's Funeral, Imperial Wreck Fleet & Ochre Search Ship",
            'level_band': [int(sb1_raw.get('entry_level', 8)), int(sb1_raw.get('target_exit_level', 10))],
            'optional_entry': True,
            'hub_locations': ['loc.bm.harbor', 'loc.bmu.gate', 'loc.bm.temple', 'loc.bm.inn'],
            'text_catalog': sb1_cat.id,
            'map_url': SMOKING_BAY_MAP_URL,
        },
        {
            'id': 'blackmarsh_smoking_bay_slice2',
            'arc': 'smoking_bay',
            'slice': 'slice2',
            'version': int(sb2_raw.get('package_version', 1)),
            'title': 'Smoking Bay — Slice 2 (2114 / 2410 / 2416 / 2714 / 1914)',
            'subtitle': "Moonlit Mermaid Viz, Six Submerged Pillars, Azure King's Grottos, Crystalline Skeleton & Dragon Turtle",
            'level_band': [int(sb2_raw.get('entry_level', 10)), int(sb2_raw.get('target_exit_level', 12))],
            'optional_entry': True,
            'hub_locations': ['loc.bm.harbor', 'loc.bmu.gate', 'loc.bm.temple', 'loc.bm.inn'],
            'text_catalog': sb2_cat.id,
            'map_url': SMOKING_BAY_SLICE2_MAP_URL,
        },
        {
            'id': 'blackmarsh_ostrobard_slice1',
            'arc': 'ostrobard',
            'slice': 'slice1',
            'version': int(ost1_raw.get('package_version', 1)),
            'title': 'Ostrobard Heartland — Slice 1 (1305 / 1002 / 1103 / 1503)',
            'subtitle': "Muncaester & Duke Caedwine, Wedmor Cattle Settlement, Centaur Rustlers & Egbert's Hippogriffs",
            'level_band': [int(ost1_raw.get('entry_level', 5)), int(ost1_raw.get('target_exit_level', 7))],
            'optional_entry': True,
            'hub_locations': ['loc.bm.harbor', 'loc.bmu.gate', 'loc.bm.temple', 'loc.bm.inn'],
            'text_catalog': ost1_cat.id,
            'map_url': OSTROBARD_MAP_URL,
        },
        {
            'id': 'blackmarsh_ostrobard_slice2',
            'arc': 'ostrobard',
            'slice': 'slice2',
            'version': int(ost2_raw.get('package_version', 1)),
            'title': 'Ostrobard & Dragonbane — Slice 2 (1302 / 1506 / 1706)',
            'subtitle': "Camden Iron Mines (Lord Varxis), Ethanfeld Dragonbane Company & Four Rocs Over a Fallen Red Dragon",
            'level_band': [int(ost2_raw.get('entry_level', 7)), int(ost2_raw.get('target_exit_level', 10))],
            'optional_entry': True,
            'hub_locations': ['loc.bm.harbor', 'loc.bmu.gate', 'loc.bm.temple', 'loc.bm.inn'],
            'text_catalog': ost2_cat.id,
            'map_url': OSTROBARD_SLICE2_MAP_URL,
        },
        {
            'id': 'blackmarsh_dragon_mountain_slice1',
            'arc': 'dragon_mountain',
            'slice': 'slice1',
            'version': int(dm1_raw.get('package_version', 1)),
            'title': 'Dragon Alliances — Slice 1 (1506 / 1902 / 2105)',
            'subtitle': "Ethanfeld Trailhead, Scytheback's Burned Silver Mines & the 2105 Dragonbone Caverns",
            'level_band': [int(dm1_raw.get('entry_level', 10)), int(dm1_raw.get('target_exit_level', 11))],
            'optional_entry': True,
            'hub_locations': ['loc.bm.harbor', 'loc.bmu.gate', 'loc.bm.temple', 'loc.bm.inn'],
            'text_catalog': dm1_cat.id,
            'map_url': DRAGON_MOUNTAIN_MAP_URL,
        },
        {
            'id': 'blackmarsh_dragon_mountain_slice2',
            'arc': 'dragon_mountain',
            'slice': 'slice2',
            'version': int(dm2_raw.get('package_version', 1)),
            'title': 'The Mountain That Fell — Slice 2 (1307 / 1309)',
            'subtitle': "Naomi's Dryad Island, Basalt Cliff Ascent, Viz-Ledge Flyers & Wizard of the Isle / Cee-Three",
            'level_band': [int(dm2_raw.get('entry_level', 11)), int(dm2_raw.get('target_exit_level', 12))],
            'optional_entry': True,
            'hub_locations': ['loc.bm.harbor', 'loc.bmu.gate', 'loc.bm.temple', 'loc.bm.inn'],
            'text_catalog': dm2_cat.id,
            'map_url': DRAGON_MOUNTAIN_SLICE2_MAP_URL,
        },
        {
            'id': 'blackmarsh_western_wilds_slice1',
            'arc': 'western_wilds',
            'slice': 'slice1',
            'version': int(ww1_raw.get('package_version', 1)),
            'title': 'Western Wilds — Slice 1 (0217 / 0318 / 0211 / 0413 / 0415 / 0515)',
            'subtitle': "Oldan Hold & Lord Mazardan, Boar Valley, King Graptar's Crags, Cruk's Sword of Law & Nixie Courts",
            'level_band': [int(ww1_raw.get('entry_level', 6)), int(ww1_raw.get('target_exit_level', 8))],
            'optional_entry': True,
            'hub_locations': ['loc.bm.harbor', 'loc.bmu.gate', 'loc.bm.temple', 'loc.bm.inn'],
            'text_catalog': ww1_cat.id,
            'map_url': WESTERN_WILDS_MAP_URL,
        },
        {
            'id': 'blackmarsh_western_wilds_slice2',
            'arc': 'western_wilds',
            'slice': 'slice2',
            'version': int(ww2_raw.get('package_version', 1)),
            'title': 'Western Wilds — Slice 2 (0105 / 0616 / 0214)',
            'subtitle': "Daur Anthar Viz-Forge & Earth Elemental, 50-ft Ruchill Burn Gorge & Black Dragon Mother and Child",
            'level_band': [int(ww2_raw.get('entry_level', 8)), int(ww2_raw.get('target_exit_level', 11))],
            'optional_entry': True,
            'hub_locations': ['loc.bm.harbor', 'loc.bmu.gate', 'loc.bm.temple', 'loc.bm.inn'],
            'text_catalog': ww2_cat.id,
            'map_url': WESTERN_WILDS_SLICE2_MAP_URL,
        },
        {
            'id': 'blackmarsh_southern_frontier_slice1',
            'arc': 'southern_frontier',
            'slice': 'slice1',
            'version': int(sf1_raw.get('package_version', 1)),
            'title': 'Southern Frontier — Slice 1 (1518 / 1217 / 1306)',
            'subtitle': "Norbury Castle & Sir Dennis Langre, Westwall Hill Giant Steading & Smuggler Fishing Isles",
            'level_band': [int(sf1_raw.get('entry_level', 6)), int(sf1_raw.get('target_exit_level', 8))],
            'optional_entry': True,
            'hub_locations': ['loc.bm.harbor', 'loc.bmu.gate', 'loc.bm.temple', 'loc.bm.inn'],
            'text_catalog': sf1_cat.id,
            'map_url': SOUTHERN_FRONTIER_MAP_URL,
        },
        {
            'id': 'blackmarsh_southern_frontier_slice2',
            'arc': 'southern_frontier',
            'slice': 'slice2',
            'version': int(sf2_raw.get('package_version', 1)),
            'title': 'Swamp Monolith — Slice 2 (1014 / 1609 / 1709)',
            'subtitle': "Chimera Nesting Island, Six Shelleater Kobold Clans & Full-Moon Weretiger Monolith (Fallen-Mountain Stone)",
            'level_band': [int(sf2_raw.get('entry_level', 8)), int(sf2_raw.get('target_exit_level', 10))],
            'optional_entry': True,
            'hub_locations': ['loc.bm.harbor', 'loc.bmu.gate', 'loc.bm.temple', 'loc.bm.inn'],
            'text_catalog': sf2_cat.id,
            'map_url': SOUTHERN_FRONTIER_SLICE2_MAP_URL,
        },
        {
            'id': 'blackmarsh_greywoods_shire_slice1',
            'arc': 'greywoods_shire',
            'slice': 'slice1',
            'version': int(gw1_raw.get('package_version', 1)),
            'title': 'Halfling Shire & Ashdown — Greenton, Strangeholms & Retired Rangers',
            'subtitle': "Greenton & Sack woolsack market, Mayor Holbein's Strangeholms studio & Ashdown's retired Rangers",
            'level_band': [int(gw1_raw.get('entry_level', 5)), int(gw1_raw.get('target_exit_level', 7))],
            'optional_entry': True,
            'hub_locations': ['loc.bm.harbor', 'loc.bmu.gate', 'loc.bm.temple', 'loc.bm.inn'],
            'text_catalog': gw1_cat.id,
            'map_url': GREYWOODS_SHIRE_MAP_URL,
        },
        {
            'id': 'blackmarsh_greywoods_shire_slice2',
            'arc': 'greywoods_shire',
            'slice': 'slice2',
            'version': int(gw2_raw.get('package_version', 1)),
            'title': 'Greywoods & Stardell Falls — Twin Towers, Planar Fire Breach & Rednut Dens',
            'subtitle': "King Nilal & Lady Aerindel's forty-foot Viz falls, Silvanus's rock-carved temple, planar fire breach & Rednut constrictors",
            'level_band': [int(gw2_raw.get('entry_level', 7)), int(gw2_raw.get('target_exit_level', 9))],
            'optional_entry': True,
            'hub_locations': ['loc.bm.harbor', 'loc.bmu.gate', 'loc.bm.temple', 'loc.bm.inn'],
            'text_catalog': gw2_cat.id,
            'map_url': GREYWOODS_SHIRE_SLICE2_MAP_URL,
        },
        {
            'id': 'blackmarsh_northeast_wilds_slice1',
            'arc': 'northeast_wilds',
            'slice': 'slice1',
            'version': int(nw1_raw.get('package_version', 1)),
            'title': 'Crimson Hills & Canopy Wilds — Besieged Ravine & Pixie Village',
            'subtitle': "Trapped Castle Taldane berserkers vs. Bloodcrusher orcs, refuting Rumor 18 & 85 canopy pixies",
            'level_band': [int(nw1_raw.get('entry_level', 7)), int(nw1_raw.get('target_exit_level', 9))],
            'optional_entry': True,
            'hub_locations': ['loc.bm.harbor', 'loc.bmu.gate', 'loc.bm.temple', 'loc.bm.inn'],
            'text_catalog': nw1_cat.id,
            'map_url': NORTHEAST_WILDS_MAP_URL,
        },
        {
            'id': 'blackmarsh_northeast_wilds_slice2',
            'arc': 'northeast_wilds',
            'slice': 'slice2',
            'version': int(nw2_raw.get('package_version', 1)),
            'title': 'Far Northeast Wilds — Cursed Black-Stone Castle & Giant Ant Warrens',
            'subtitle': "Full-Moon Raven curse ruins, 300 giant ants with 1-in-20 Viz eggs & the buried 10'×10'×10' cube",
            'level_band': [int(nw2_raw.get('entry_level', 9)), int(nw2_raw.get('target_exit_level', 11))],
            'optional_entry': True,
            'hub_locations': ['loc.bm.harbor', 'loc.bmu.gate', 'loc.bm.temple', 'loc.bm.inn'],
            'text_catalog': nw2_cat.id,
            'map_url': NORTHEAST_WILDS_SLICE2_MAP_URL,
        },
        {
            'id': 'blackmarsh_castle_intrigue_slice1',
            'arc': 'castle_intrigue',
            'slice': 'slice1',
            'version': int(ci1_raw.get('package_version', 1)),
            'title': 'Castle Blackmarsh Quarters & the Grey Sea Isles',
            'subtitle': "Merry Legs, Temple of Thoth, Thil's Emporium, Abrams Coasters, Matthew Thanes, Honorable Men & Outer Isles",
            'level_band': [int(ci1_raw.get('entry_level', 6)), int(ci1_raw.get('target_exit_level', 8))],
            'optional_entry': True,
            'hub_locations': ['loc.bm.harbor', 'loc.bmu.gate', 'loc.bm.temple', 'loc.bm.inn'],
            'text_catalog': ci1_cat.id,
            'map_url': CASTLE_INTRIGUE_MAP_URL,
        },
        {
            'id': 'blackmarsh_castle_intrigue_slice2',
            'arc': 'castle_intrigue',
            'slice': 'slice2',
            'version': int(ci2_raw.get('package_version', 1)),
            'title': "Deeper Undercastle — Atacyl's Sealed Vaults",
            'subtitle': "Construct Gallery, Sunken Blood-Scriptorium, Sealed Viz Crucible & Governor Tyrilas's Civic Accord",
            'level_band': [int(ci2_raw.get('entry_level', 8)), int(ci2_raw.get('target_exit_level', 10))],
            'optional_entry': True,
            'hub_locations': ['loc.bm.harbor', 'loc.bmu.gate', 'loc.bm.temple', 'loc.bm.inn'],
            'text_catalog': ci2_cat.id,
            'map_url': CASTLE_INTRIGUE_SLICE2_MAP_URL,
        },
    )
