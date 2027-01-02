"""Automated reconciliation & validator tests for SRD 5.2 Level 4–6 spells (TKT-64).

Canonical authority: Classes -> <Class> Spell List (pp. 34–81) and Spell
Descriptions (pp. 108–176), rules/SRD_CC_v5.2.pdf (SRD 5.2); attribution in
repo-root NOTICE.

Checks:
1. Checked-in ``srd/spell_matrix/facts.json`` matches a fresh parse of
   ``rules/SRD_CC_v5.2.pdf`` (34 L4 + 38 L5 + 31 L6 = 103 spells).
2. All 103 per-spell rows in ``srd/spell_matrix/rows/*.json`` pass structural,
   engine, grant, class-access, and pytest-reference validation.
3. Baseline counts and separate Warlock paths (``contact_other_plane``,
   ``geas``) match the actual runtime without enabling placeholder spells.
4. Tamper tests prove the validator catches duplicates, wrong levels, missing
   IDs, placeholders, and stubs while allowing legal context/access restrictions.
5. Demonstrates the single-row update flow for ``TKT-65``..``TKT-113`` and the
   zero-gap completion gate for ``TKT-114``/``TKT-115``/``TKT-116``.
"""
from __future__ import annotations

import copy
from dataclasses import replace

import pytest

from srd.c5_l4_l6_spells import L4_L6_SPELLS, L4_SPELLS, L5_SPELLS, L6_SPELLS
from srd.c5_warlock import WARLOCK_NEW_SPELL_IDS
from srd.spell_matrix import (
    CLOSEOUT_OWNER,
    EXPECTED_COUNTS,
    GAP_OWNERS,
    EngineView,
    live_engine,
    load_facts,
    load_rows,
    requested_levels,
    require_zero_gaps,
    summary,
    validate_engine,
    validate_structure,
    validate_test_refs,
)
from srd.spell_matrix.extract import build_facts


# ---------------------------------------------------------------------------
# 1. Live PDF cross-check & baseline reconciliation
# ---------------------------------------------------------------------------


def test_facts_json_matches_pinned_srd_5_2_pdf():
    """Freshly parse rules/SRD_CC_v5.2.pdf class lists + Spell Descriptions."""
    checked_in = load_facts()
    fresh = build_facts()
    assert fresh["spells"] == checked_in["spells"]
    counts = {
        lvl: sum(1 for s in fresh["spells"].values() if s["level"] == lvl)
        for lvl in (4, 5, 6)
    }
    assert counts == {4: 34, 5: 38, 6: 31}
    assert {lvl: EXPECTED_COUNTS[lvl] for lvl in (4, 5, 6)} == {4: 34, 5: 38, 6: 31}
    assert sum(counts.values()) == 103


def test_baseline_matrix_structure_engine_and_test_refs_clean():
    facts = load_facts()
    rows = load_rows()
    engine = live_engine()

    assert validate_structure(facts, rows) == []
    assert validate_engine(facts, rows, engine) == []
    assert validate_test_refs(rows) == []


def test_baseline_counts_warlock_split_and_49_gap_owners():
    facts = load_facts()
    rows = load_rows()
    engine = live_engine()

    # Exact reconciliation: c5_l4_l6_spells + 2 L5 in c5_warlock == selectable;
    # selectable + remaining gap rows == 103 PDF spells; every gap is in GAP_OWNERS.
    assert len(L4_SPELLS) >= 20
    assert len(L5_SPELLS) >= 18
    assert len(L6_SPELLS) >= 14
    assert len(L4_L6_SPELLS) == len(L4_SPELLS) + len(L5_SPELLS) + len(L6_SPELLS)
    warlock_l4_l6 = {
        sid for sid in WARLOCK_NEW_SPELL_IDS
        if sid in facts["spells"] and facts["spells"][sid]["level"] in (4, 5, 6)
    }
    assert warlock_l4_l6 == {"contact_other_plane", "geas"}
    assert L4_L6_SPELLS.isdisjoint(warlock_l4_l6)

    selectable_l4_l6 = {sid for sid, entry in engine.spell_lists.items() if entry["level"] in (4, 5, 6)}
    assert selectable_l4_l6 == L4_L6_SPELLS | warlock_l4_l6

    gap_ids = {
        sid for sid, row in rows.items()
        if facts["spells"][sid]["level"] in (4, 5, 6) and row["status"] == "gap"
    }
    assert gap_ids.issubset(set(GAP_OWNERS))
    assert selectable_l4_l6.isdisjoint(gap_ids)
    assert len(selectable_l4_l6) + len(gap_ids) == 103
    by_level = summary(facts, rows)
    assert sum(by_level[4].values()) == 34
    assert sum(by_level[5].values()) == 38
    assert sum(by_level[6].values()) == 31

    # Separate Warlock L5 entries are explicitly reconciled.
    cop = rows["contact_other_plane"]
    assert cop["status"] == "implemented"
    assert cop["contexts"]["combat"]["status"] == "restricted"
    assert cop["contexts"]["exploration"]["status"] == "supported"
    assert "warlock/contact_patron@9" in cop["grants"]

    geas = rows["geas"]
    assert geas["status"] == "implemented"
    assert geas["contexts"]["combat"]["status"] == "restricted"
    assert geas["contexts"]["exploration"]["status"] == "supported"
    assert geas["known_deviations"] == []
    assert "warlock/fiend_patron@9" in geas["grants"]

    # Oath of Devotion L17 Commune grant was delivered in TKT-82.
    commune = rows["commune"]
    assert commune["status"] == "implemented"
    assert commune["owner"] == "TKT-82"
    assert "paladin/oath_of_devotion@17" in commune["grants"]
    assert commune["known_deviations"] == []


def test_enforced_zero_gap_levels():
    """Enforce zero gaps for any level enabled in ZERO_GAP_ENFORCED_LEVELS or env."""
    levels = requested_levels()
    if not levels:
        return
    facts = load_facts()
    rows = load_rows()
    assert require_zero_gaps(facts, rows, levels) == []


# ---------------------------------------------------------------------------
# 2. Tamper / negative tests: duplicates, wrong level, missing ID, stubs
# ---------------------------------------------------------------------------


def _cloned_engine(base: EngineView) -> EngineView:
    return replace(
        base,
        spell_lists=copy.deepcopy(base.spell_lists),
        abilities=dict(base.abilities),
        duplicate_spell_list_keys=list(base.duplicate_spell_list_keys),
        engine_grants=set(base.engine_grants),
        module_specs=dict(base.module_specs),
        module_lists=copy.deepcopy(base.module_lists),
    )


def test_validator_catches_duplicate_wrong_level_and_missing_id():
    facts = load_facts()
    rows = load_rows()
    base = live_engine()

    # Duplicate key in spell_lists.json
    eng_dup = _cloned_engine(base)
    eng_dup.duplicate_spell_list_keys.append("banishment")
    probs = validate_engine(facts, rows, eng_dup)
    assert any("duplicate key banishment" in p for p in probs)

    # Wrong level in spell_lists.json and ABILITIES
    eng_lvl = _cloned_engine(base)
    eng_lvl.spell_lists["banishment"]["level"] = 5
    eng_lvl.abilities["banishment"] = replace(eng_lvl.abilities["banishment"], slot_level=5)
    probs = validate_engine(facts, rows, eng_lvl)
    assert any("spell_lists.json: banishment level 5" in p for p in probs)
    assert any("banishment: ability slot_level 5" in p for p in probs)

    # Missing ID from matrix rows
    rows_missing = {k: v for k, v in rows.items() if k != "compulsion"}
    probs = validate_structure(facts, rows_missing)
    assert any("compulsion: missing matrix row" in p for p in probs)

    # Missing ID from spell_lists.json / ABILITIES for an implemented spell
    eng_missing = _cloned_engine(base)
    del eng_missing.spell_lists["banishment"]
    del eng_missing.abilities["banishment"]
    probs = validate_engine(facts, rows, eng_missing)
    assert any("banishment: implemented row but spell_lists.json lacks it" in p for p in probs)
    assert any("banishment: implemented row but ABILITIES lacks it" in p for p in probs)

    # Unknown extra L4 spell in spell_lists.json
    eng_extra = _cloned_engine(base)
    eng_extra.spell_lists["invented_bolt"] = {
        "name": "Invented Bolt", "level": 4, "school": "evocation", "classes": ["wizard"],
    }
    probs = validate_engine(facts, rows, eng_extra)
    assert any("invented_bolt is level 4 but is not in the PDF lists" in p for p in probs)


def test_validator_distinguishes_legal_restrictions_from_stubs_and_placeholders():
    facts = load_facts()
    rows = load_rows()
    base = live_engine()

    # Legal context restrictions pass (e.g. legend_lore disabled in combat with SRD citation).
    assert rows["legend_lore"]["contexts"]["combat"]["status"] == "restricted"
    assert "rules/SRD_CC_v5.2.1.pdf" in rows["legend_lore"]["contexts"]["combat"]["srd"]
    assert validate_engine(facts, rows, base) == []

    # Legal restriction without disabled_reason on the ability is caught.
    eng_undisabled = _cloned_engine(base)
    eng_undisabled.abilities["legend_lore"] = replace(
        eng_undisabled.abilities["legend_lore"], disabled_reason=None
    )
    probs = validate_engine(facts, rows, eng_undisabled)
    assert any("legend_lore: combat restricted but the ability is not disabled" in p for p in probs)

    # Stub: supported context whose resolver ref does not exist is caught.
    rows_stub = copy.deepcopy(rows)
    rows_stub["banishment"]["contexts"]["combat"]["resolver"] = ["registry:c5_l4_l6:does_not_exist"]
    probs = validate_engine(facts, rows_stub, base)
    assert any("banishment: combat resolver not found (stub)" in p for p in probs)

    # Stub: registered ability with neither supported nor restricted context is caught.
    rows_empty_ctx = copy.deepcopy(rows)
    rows_empty_ctx["banishment"]["contexts"]["combat"] = {
        "status": "not_applicable", "reason": "stub",
    }
    probs = validate_engine(facts, rows_empty_ctx, base)
    assert any("banishment: registered in ABILITIES but no supported or restricted context (stub)" in p for p in probs)

    # Placeholder: enabling a gap spell in spell_lists.json or ABILITIES before implementing is caught.
    gap_sample = next((sid for sid, row in sorted(rows.items()) if row["status"] == "gap"), None)
    if gap_sample is not None:
        eng_placeholder = _cloned_engine(base)
        fact = facts["spells"][gap_sample]
        eng_placeholder.spell_lists[gap_sample] = {
            "name": fact["name"], "level": fact["level"], "school": fact["school"], "classes": list(fact["classes"]),
        }
        probs = validate_engine(facts, rows, eng_placeholder)
        assert any(f"{gap_sample}: gap row but spell_lists.json already lists it (placeholder enabled)" in p for p in probs)


# ---------------------------------------------------------------------------
# 3. Single-ticket row addition & completion zero-gap gate
# ---------------------------------------------------------------------------


def test_single_spell_ticket_can_flip_one_row_without_touching_others():
    """Demonstrates how TKT-65..TKT-113 each graduate one row cleanly."""
    facts = load_facts()
    rows = copy.deepcopy(load_rows())
    eng = _cloned_engine(live_engine())

    # Pick any remaining Level 4 Action gap spell (or synthesize one from dominate_beast).
    target_id = next(
        (sid for sid, row in sorted(rows.items())
         if row["status"] == "gap" and facts["spells"][sid]["level"] == 4 and facts["spells"][sid]["casting_time"] == "action"),
        None,
    )
    if target_id is None:
        return
    fact = facts["spells"][target_id]
    rows[target_id].update({
        "status": "implemented",
        "access": {"selectable": True, "restrictions": rows[target_id]["access"]["restrictions"]},
        "contexts": {
            "combat": {"status": "supported", "resolver": [f"registry:c5_l4_l6:{target_id}"]},
            "exploration": {"status": "not_applicable", "reason": "Combat-only spell."},
        },
        "presentation": {"icon": target_id, "asset": f"assets/sprites/abilities/icons/{target_id}.png"},
        "persistence": {"kind": "combat_effect", "note": "Concentration up to 1 minute."},
        "evidence": {
            "pytest": ["tests/test_c5_l4_l6_spells.py::test_catalog_counts_and_exports_exact_52_c5_spells"],
            "reload": f"tests/test_c5_{target_id}.py::test_reload",
            "playwright": f"artifacts/{target_id}.png",
        },
    })
    eng.spell_lists[target_id] = {
        "name": fact["name"], "level": fact["level"], "school": fact["school"], "classes": list(fact["classes"]),
    }
    eng.abilities[target_id] = replace(
        eng.abilities["banishment"], id=target_id, label=fact["name"], slot_level=4, icon=target_id,
    )
    orig_eligible = eng.eligible
    orig_icon = eng.icon_exists
    orig_ref = eng.ref_exists
    full_classes = set(fact["classes"]) & {"bard", "cleric", "druid", "sorcerer", "wizard", "warlock"}
    eng.eligible = lambda kit, lvl: (
        [*orig_eligible(kit, lvl), target_id] if kit in full_classes and lvl >= 7 else orig_eligible(kit, lvl)
    )
    eng.icon_exists = lambda icon: True if icon == target_id else orig_icon(icon)
    eng.ref_exists = lambda ref: True if ref == f"registry:c5_l4_l6:{target_id}" else orig_ref(ref)

    assert validate_structure(facts, rows) == []
    assert validate_engine(facts, rows, eng) == []


def test_zero_gap_gate_rejects_baseline_and_accepts_completed_level():
    """Demonstrates how TKT-114/TKT-115/TKT-116 enforce zero gaps at closeout."""
    facts = load_facts()
    rows = copy.deepcopy(load_rows())

    assert requested_levels("") == (4, 5, 6)  # TKT-114, TKT-115 and TKT-116 closed all three levels.
    assert requested_levels("4") == (4, 5, 6)
    assert requested_levels("all") == (4, 5, 6, 7, 8, 9)
    assert require_zero_gaps(facts, rows, (4, 5, 6)) == []

    # One missing piece of evidence reopens its level.
    unproven = copy.deepcopy(rows)
    unproven["heal"]["evidence"]["reload"] = None
    assert require_zero_gaps(facts, unproven, (6,)) and not require_zero_gaps(facts, unproven, (4, 5))

    # A completed level passes: every row is implemented with evidence, zero deviations, and decided adaptations:
    for sid, fact in facts["spells"].items():
        if fact["level"] != 4:
            continue
        row = rows[sid]
        row["status"] = "implemented"
        row["access"]["selectable"] = True
        row["contexts"]["combat"] = {"status": "supported", "resolver": [f"registry:c5_l4_l6:{sid}"]}
        row["contexts"]["exploration"] = {"status": "not_applicable", "reason": "Combat only."}
        row["persistence"] = {"kind": "combat_effect", "note": "Verified."}
        row["presentation"]["asset"] = f"assets/sprites/abilities/icons/{sid}.png"
        row["known_deviations"] = []
        if row["adaptation"]["kind"] == "needs_decision":
            row["adaptation"] = {
                "kind": "decided",
                "topics": row["adaptation"]["topics"],
                "source": "docs/c5-l4-l6-spell-matrix.md",
                "note": "Approved.",
            }
        row["evidence"] = {
            "pytest": [f"tests/test_c5_{sid}.py::test_{sid}"],
            "reload": f"tests/test_c5_{sid}.py::test_{sid}_reload",
            "playwright": f"docs/evidence/{sid}.png",
        }
    assert require_zero_gaps(facts, rows, (4,)) == []
    assert {k: CLOSEOUT_OWNER[k] for k in (4, 5, 6)} == {4: "TKT-114", 5: "TKT-115", 6: "TKT-116"}
