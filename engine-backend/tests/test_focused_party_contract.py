"""F1 contract validation, not F5 journey acceptance.

Existing Character Creation / Classes implementation, rules/SRD_CC_v5.2.pdf;
SRD-derived build data: docs/focused-party-builds.json, repo-root NOTICE.
"""
from dataclasses import replace
import json
from pathlib import Path

import pytest

from adventure.level_choices import apply_level_choices
from adventure.resources import advance_level
from models import CharacterDraft, CharacterRecord, SpellSelection
from srd.abilities import ABILITIES
from srd.character import character_options, finalize_character, unit_from_character
from srd.spell_access import apply_choices, choice_view, pending_view, recommended


CONTRACT = json.loads((Path(__file__).resolve().parents[2] / 'docs/focused-party-builds.json').read_text(encoding='utf-8'))


@pytest.mark.parametrize('member', CONTRACT['members'], ids=lambda m: m['draft']['class_id'])
def test_published_build_creates_and_advances_sequentially(member):
    record = finalize_character(CharacterDraft.model_validate(member['draft']))
    # Exercise the durable record format, not a permissive demo unit.
    record = CharacterRecord.model_validate_json(record.model_dump_json())
    actor = unit_from_character(record, (1, 1), 'N')
    assert actor.class_level == 1
    assert not actor.subclass
    assert record.origin_feat in {'alert', 'savage_attacker'}
    if record.class_id == 'rogue':
        assert 'thieves_tools' in record.tools
        assert any(item.id == 'thieves_tools' for item in record.carried)
        assert set(actor.expertise_skills) == {'stealth', 'sleight_of_hand'}
    for level in (2, 3, 4):
        step = member['advancement'][str(level)]
        apply_level_choices(actor, level, step['choices'])
        advance_level(actor, level)
        if 'spells' in step:
            view = pending_view(actor)
            assert view is not None and view.level == level
            apply_choices(actor, SpellSelection.model_validate(step['spells']), view.revision)
            assert pending_view(actor) is None
        if level >= 3:
            assert actor.subclass == member['subclass']
        selection = actor.spell_selection
        for key in selection.cantrips + selection.prepared:
            assert key in ABILITIES
            assert not ABILITIES[key].disabled_reason
            if key == 'thaumaturgy':
                assert key in CONTRACT['retained_spell_limits']
    assert actor.level_four_feat == 'ability_score_improvement'


def test_off_list_and_unavailable_choices_remain_truthfully_exposed():
    options = character_options()
    backgrounds = {bg.id: bg for bg in options.backgrounds}
    assert backgrounds['sage'].feat_wired
    assert backgrounds['acolyte'].feat_wired
    sorcerer = choice_view('sorcerer', 3)
    grants = {option.id: option for option in sorcerer.always_prepared_options}
    assert set(grants) == {'alter_self', 'chromatic_orb', 'command', 'dragons_breath'}
    assert not grants['command'].limitation and not grants['alter_self'].limitation
    assert not grants['chromatic_orb'].limitation and not grants['dragons_breath'].limitation
    assert not ABILITIES['metamagic_subtle'].disabled_reason
    assert set(choice_view('cleric', 3).always_prepared) == {'aid', 'bless', 'cure_wounds', 'lesser_restoration'}


@pytest.mark.parametrize('kit', ['sorcerer', 'cleric'])
def test_recommendations_prefer_live_options_without_erasing_saved_limits(kit, monkeypatch):
    for level in (1, 2, 3, 4):
        selection = recommended(kit, level)
        assert all(not ABILITIES[key].disabled_reason for key in selection.cantrips + selection.prepared)
    # All 135 eligible L0-L2 SRD 5.2 spells are now wired live (W4 Batches A-E complete).
    assert all(not option.limitation for option in choice_view(kit, 3).options)
    old_cantrip = recommended(kit)
    old_cantrip.cantrips[0] = 'light'
    assert 'light' in recommended(kit, previous=old_cantrip).cantrips
    assert not ABILITIES['light'].disabled_reason
    # Contract guard: if an option carries a disabled_reason, fresh recommendations
    # skip it while saved selections preserve it without erasure.
    baseline = recommended(kit, 3)
    target_id = baseline.prepared[0]
    reason = 'Synthetic limit for recommendation contract check.'
    monkeypatch.setitem(ABILITIES, target_id, replace(ABILITIES[target_id], disabled_reason=reason))
    fresh = recommended(kit, 3)
    assert target_id not in fresh.prepared
    assert all(not ABILITIES[key].disabled_reason for key in fresh.cantrips + fresh.prepared)
    limited = next(option for option in choice_view(kit, 3).options if option.id == target_id)
    assert limited.limitation == reason
    assert target_id in recommended(kit, 3, previous=baseline).prepared
