"""Automated reconciliation & validator tests for SRD 5.2 Level 7–9 spells.

Canonical authority: Classes -> <Class> Spell List (pp. 34–81), Warlock Mystic
Arcanum (pp. 74–76), Bard Words of Creation (p. 33), and Spell Descriptions
(pp. 108–176), rules/SRD_CC_v5.2.pdf (SRD 5.2); attribution in repo-root NOTICE.
"""
from __future__ import annotations

import pytest

from srd.c5_tier4 import TIER4_SPELL_IDS
from srd.spell_matrix import (
    CLOSEOUT_OWNER,
    EXPECTED_COUNTS,
    GAP_OWNERS,
    live_engine,
    load_facts,
    load_rows,
    summary,
    validate_engine,
    validate_structure,
    validate_test_refs,
)
from srd.spell_matrix.extract import build_facts
from srd.spells_l7_l9 import L7_L9_SPELLS, L7_SPELLS, L8_SPELLS, L9_SPELLS, LONG_CAST_REASONS


def test_l7_l9_pdf_facts_match_53_printed_spells():
    checked_in = load_facts()
    fresh = build_facts()
    assert fresh["spells"] == checked_in["spells"]
    counts = {
        lvl: sum(1 for s in fresh["spells"].values() if s["level"] == lvl)
        for lvl in (4, 5, 6, 7, 8, 9)
    }
    assert counts == EXPECTED_COUNTS == {4: 34, 5: 38, 6: 31, 7: 20, 8: 17, 9: 16}
    l7_l9 = {sid for sid, f in fresh["spells"].items() if f["level"] in (7, 8, 9)}
    assert len(l7_l9) == 53


def test_l7_l9_facts_rows_and_engine_reconcile():
    facts = load_facts()
    rows = load_rows()
    engine = live_engine()

    assert validate_structure(facts, rows) == []
    assert validate_engine(facts, rows, engine) == []
    assert validate_test_refs(rows) == []

    # Exact implemented & gap counts across Levels 7-9
    assert len(L7_SPELLS) == 11
    assert len(L8_SPELLS) == 13
    assert len(L9_SPELLS) == 11
    assert len(L7_L9_SPELLS) == 35
    assert TIER4_SPELL_IDS == {"etherealness"}

    selectable_l7_l9 = {
        sid for sid, entry in engine.spell_lists.items() if entry["level"] in (7, 8, 9)
    }
    assert selectable_l7_l9 == L7_L9_SPELLS | TIER4_SPELL_IDS
    assert len(selectable_l7_l9) == 36

    gap_l7_l9 = {
        sid
        for sid, row in rows.items()
        if facts["spells"][sid]["level"] in (7, 8, 9) and row["status"] == "gap"
    }
    assert len(gap_l7_l9) == 17
    assert gap_l7_l9.issubset(set(GAP_OWNERS))
    assert selectable_l7_l9.isdisjoint(gap_l7_l9)

    by_level = summary(facts, rows)
    assert by_level[7] == {"implemented": 12, "gap": 8}
    assert by_level[8] == {"implemented": 13, "gap": 4}
    assert by_level[9] == {"implemented": 11, "gap": 5}
    assert CLOSEOUT_OWNER[7] == "TKT-207"
    assert CLOSEOUT_OWNER[8] == "TKT-208"
    assert CLOSEOUT_OWNER[9] == "TKT-209"


def test_l7_l9_longer_casting_times_and_class_grants():
    rows = load_rows()
    for sid in LONG_CAST_REASONS:
        row = rows[sid]
        assert row["status"] == "implemented"
        assert row["contexts"]["combat"]["status"] == "restricted"
        assert "rules/SRD_CC_v5.2.1.pdf" in row["contexts"]["combat"]["srd"]
        assert row["contexts"]["exploration"]["status"] == "supported"

    # Bard L20 Words of Creation grants
    assert "bard/words_of_creation@20" in rows["power_word_heal"]["grants"]
    assert "bard/words_of_creation@20" in rows["power_word_kill"]["grants"]

    # Warlock Mystic Arcanum L7-L9 grants
    assert "warlock/mystic_arcanum@13" in rows["forcecage"]["grants"]
    assert "warlock/mystic_arcanum@15" in rows["glibness"]["grants"]
    assert "warlock/mystic_arcanum@17" in rows["power_word_kill"]["grants"]
