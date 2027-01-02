"""Exact spell and feat coverage against the pinned rules PDF (TKT-132).

Classes -> <Class> Spell List and Feats -> Feat Descriptions, rules/SRD_CC_v5.2.pdf;
attribution in NOTICE. Levels 4-6 have their own matrix (test_spell_matrix_l4_l6.py).
These tests read the PDF again, so a spell or feat missing from a project list cannot
hide behind a count.
"""
import inspect
import json
import re
from pathlib import Path

import pytest

from adventure import district_w4
from adventure.level_choices import FIGHTING_STYLE_FEAT_LABELS, choices_for
from srd.abilities import ABILITIES
from srd.backgrounds import ORIGIN_FEAT_NAMES
from srd.magic_initiate import eligible_level_four_labels
from srd.spell_matrix import extract
from test_tkt117_origin_feats import _fighter

pytest.importorskip('pypdf')

LEVELS = range(7)
COUNTS = {0: 27, 1: 57, 2: 57, 3: 42, 4: 34, 5: 38, 6: 31}
SCHOOLS = '|'.join(extract.SCHOOLS)
HEAD = re.compile(r'^(?:Cantrips \(Level 0 (\w+) Spells\)|Level (\d) (\w+) Spells)$')
# False Life's row prints an en dash where every other row has an em dash.
ROW = re.compile(rf'^(.+?) (?:{SCHOOLS}) (?:[\u2013\u2014]|[CRM](?:, [CRM])*)$')
DESCRIPTION = re.compile(rf'^(?:Level (\d) (?:{SCHOOLS})|(?:{SCHOOLS}) Cantrip)(?: \(Ritual\))? \((.*)$')
FEAT_KIND = re.compile(r'^(Origin|General|Fighting Style|Epic Boon) Feat(?: \(|$)')


def table_spells():
    """{id: (level, classes)} from the class tables, levels 0-6."""
    found, level, cls = {}, None, None
    for _, line in extract._lines(extract.page_texts(extract.CLASS_LIST_PAGES)):
        if head := HEAD.match(line):
            level, cls = int(head[2] or 0), (head[1] or head[3]).lower()
        elif level in LEVELS and (row := ROW.match(line)):
            known, classes = found.setdefault(extract.spell_id(row[1]), (level, set()))
            assert known == level, line
            classes.add(cls)
    return found


def described_spells():
    """{id: (level, classes)} from Spell Descriptions, levels 0-6."""
    found = {}
    lines = [line for _, line in extract._lines(extract.page_texts(extract.SPELL_DESCRIPTION_PAGES))]
    for at, line in enumerate(lines):
        head = DESCRIPTION.match(line)
        if head and int(head[1] or 0) in LEVELS:
            classes = ' '.join([head[2], *lines[at + 1:at + 4]]).split(')')[0]
            found[extract.spell_id(lines[at - 1])] = (
                int(head[1] or 0), {name.strip().lower() for name in classes.split(',')})
    return found


def pdf_feats():
    """{category: {name}}; a feat's name is the line above its category line."""
    found, previous = {}, ''
    for _, line in extract._lines(extract.page_texts(range(87, 89))):
        if kind := FEAT_KIND.match(line):
            found.setdefault(kind[1], set()).add(previous)
        previous = line
    return found


def project_spells():
    path = extract.PDF_PATH.parents[1] / 'engine-backend/srd/spell_lists.json'
    rows = json.loads(path.read_text(encoding='utf-8'))['spells']
    return {sid: (row['level'], set(row['classes'])) for sid, row in rows.items()}


def test_every_printed_spell_of_levels_0_to_6_is_listed_for_exactly_its_classes():
    printed, tables = described_spells(), table_spells()
    assert {n: sum(level == n for level, _ in printed.values()) for n in LEVELS} == COUNTS
    # The PDF contradicts itself twice. A class chooses from its own table, so the table
    # wins where it lists the spell; a spell in no table keeps the classes it is described with.
    assert set(printed) - set(tables) == {'phantasmal_force'}  # p. 151; in no class table.
    assert {sid: printed[sid][1] ^ classes for sid, (_, classes) in tables.items()
            if printed[sid] != tables[sid]} == {'mind_spike': {'sorcerer'}}  # p. 149; not in the p. 69 table.
    listed_l0_6 = {sid: info for sid, info in project_spells().items() if info[0] in LEVELS}
    assert listed_l0_6 == {**printed, **tables}


def test_every_listed_l7_to_l9_spell_matches_the_printed_pdf():
    """Every Tier-4 (levels 7-9) spell in spell_lists.json matches the PDF class tables & descriptions."""
    high_levels = range(7, 10)
    listed = {sid: info for sid, info in project_spells().items() if info[0] in high_levels}
    assert len(listed) >= 15
    # Parse class tables for levels 7-9 directly from rules/SRD_CC_v5.2.pdf
    found, level, cls = {}, None, None
    for _, line in extract._lines(extract.page_texts(extract.CLASS_LIST_PAGES)):
        if head := HEAD.match(line):
            level, cls = int(head[2] or 0), (head[1] or head[3]).lower()
        elif level in high_levels and (row := ROW.match(line)):
            known, classes = found.setdefault(extract.spell_id(row[1]), (level, set()))
            assert known == level, line
            classes.add(cls)
    for sid, (lvl, classes) in listed.items():
        assert sid in found, f'{sid} not printed in SRD 5.2 L7-L9 class tables'
        assert found[sid] == (lvl, classes), f'{sid}: expected {found[sid]}, got {(lvl, classes)}'


def test_every_printed_epic_boon_feat_is_offered_at_level_19():
    """All 7 printed Epic Boon feats (SRD 5.2 pp. 87-88) are offered at level 19 (Spell Recall requires Spellcasting)."""
    printed = pdf_feats()
    assert len(printed['Epic Boon']) == 7
    # Non-Spellcasting classes (including Warlock, which has Pact Magic rather than Spellcasting) get 6/7.
    for kit in ('barbarian', 'fighter', 'monk', 'rogue', 'warlock'):
        hero = _fighter(18)
        hero.class_kit = kit
        hero.strength = hero.dexterity = hero.charisma = 20
        offered = next(row for row in choices_for(hero, 19) if row.id == 'ability_score_improvement').options
        boons = {re.sub(r': .*$', '', label) for label in offered if label.startswith('Boon of ')}
        assert boons == printed['Epic Boon'] - {'Boon of Spell Recall'}, kit
    # All 7 Spellcasting-feature classes get all 7/7 printed Epic Boons.
    for kit in ('bard', 'cleric', 'druid', 'paladin', 'ranger', 'sorcerer', 'wizard'):
        caster = _fighter(18)
        caster.class_kit = kit
        caster.intelligence = caster.wisdom = caster.charisma = 20
        offered = next(row for row in choices_for(caster, 19) if row.id == 'ability_score_improvement').options
        boons = {re.sub(r': .*$', '', label) for label in offered if label.startswith('Boon of ')}
        assert boons == printed['Epic Boon'], kit
    # Below level 19, zero Epic Boons are offered.
    hero16 = _fighter(15)
    offered16 = next(row for row in choices_for(hero16, 16) if row.id == 'ability_score_improvement').options
    assert not any(label.startswith('Boon of ') for label in offered16)


def test_every_listed_spell_has_a_catalog_entry_of_its_level():
    listed = project_spells()
    assert sorted(set(listed) - set(ABILITIES)) == []
    assert {sid: ABILITIES[sid].slot_level for sid in listed} == {sid: level for sid, (level, _) in listed.items()}
    # A spell that combat refuses says why; it is never an unexplained stub.
    assert all(ABILITIES[sid].disabled_reason is None or ABILITIES[sid].disabled_reason.strip() for sid in listed)


def test_every_printed_feat_below_level_19_is_offered_and_nothing_else_is():
    printed = pdf_feats()
    # Epic Boon feats need level 19; characters stop at level 12.
    assert len(printed.pop('Epic Boon')) == 7
    assert printed == {
        'Origin': {'Alert', 'Magic Initiate', 'Savage Attacker', 'Skilled'},
        'General': {'Ability Score Improvement', 'Grappler'},
        'Fighting Style': {'Archery', 'Defense', 'Great Weapon Fighting', 'Two-Weapon Fighting'},
    }
    fighter = _fighter(3)
    fighter.strength = 16
    fighter.fighting_style = fighter.origin_feat = ''  # Owns no feat yet, so every feat is offered.
    offered = next(row for row in choices_for(fighter, 4) if row.id == 'ability_score_improvement').options
    names = set()
    for label in offered:
        if re.match(r'(Strength|Dexterity|Constitution|Intelligence|Wisdom|Charisma) \+', label):
            names.add('Ability Score Improvement')
        else:
            names.add(re.sub(r'^Fighting Style: | \((Cleric|Druid|Wizard)\)$|: \w+ \+1$', '', label))
    assert names == set().union(*printed.values())


def test_backgrounds_and_feat_lists_name_only_printed_feats():
    printed = pdf_feats()
    origin = {re.sub(r' \(\w+\)$', '', name) for name in ORIGIN_FEAT_NAMES.values()}
    assert origin <= printed['Origin']
    assert {label.split(': ')[1] for label in FIGHTING_STYLE_FEAT_LABELS} == printed['Fighting Style']
    assert set(eligible_level_four_labels(_fighter(3))) == {
        f'Magic Initiate ({name})' for name in ('Cleric', 'Druid', 'Wizard')}


def test_recorded_level_4_to_6_limits_match_the_code():
    """Update "Remaining limitations" in docs/c5-l4-l6-spell-matrix.md when this fails.

    Casting times: Spell Descriptions, rules/SRD_CC_v5.2.pdf (pp. 125 and 160).
    """
    from adventure import district_w5_spells

    matrix = Path(extract.__file__).parent
    facts = json.loads((matrix / "facts.json").read_text(encoding="utf-8"))["spells"]
    rows = [
        row for path in (matrix / "rows").glob("*.json")
        for row in (json.loads(path.read_text(encoding="utf-8")),)
        if int(facts[row["id"]]["level"]) in (4, 5, 6)
    ]
    contexts = {row["id"]: row["contexts"] for row in rows}
    in_combat = {spell for spell, context in contexts.items() if context["combat"]["status"] == "supported"}
    exploration = {spell for spell, context in contexts.items() if context["exploration"]["status"] == "supported"}

    # TKT-145: Blackmarsh districts support all 52 L4-L6 exploration spells (8 native in district_w4 + 44 bridged in district_w5_spells).
    native_named = set(re.findall(r'"([a-z_]+)"', inspect.getsource(district_w4.cast)))
    district_supported = (native_named & district_w5_spells.NATIVE_DISTRICT_L4_L6) | district_w5_spells.BRIDGED_L4_L6_SPELLS
    missing = exploration - district_supported
    assert (len(exploration), len(missing), len(missing - in_combat)) == (52, 0, 0)

    # TKT-146 remains open (two borrowed icons; zero image generation in TKT-145/TKT-147).
    borrowed = {row["id"]: row["presentation"]["icon"] for row in rows if row["presentation"]["icon"] != row["id"]}
    assert borrowed == {"magic_jar": "dominate_person", "wind_walk": "gaseous_form"}

    # TKT-147: Divination and Secret Chest (1-Action SRD 5.2 spells) are supported in combat; 0 Action spells refused.
    short = {spell for spell in contexts if re.search("action", facts[spell]["casting_time"], re.I)}
    assert short - in_combat == set()
