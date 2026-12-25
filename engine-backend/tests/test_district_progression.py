"""BM08 progression adapters; backend routes, not normal-UI acceptance.

Reuse Character Advancement/class Spellcasting from rules/SRD_CC_v5.2.pdf;
see NOTICE. Synthetic XP/resource/fault probes are explicitly marked.
"""
import json
import random

import pytest

from adventure.campaign import CampaignSession
from adventure.campaign_store import CampaignStore
from adventure.district import DistrictSession
from adventure.district_progression import advancement_views, spell_choice_views
from models import CharacterDraft, LevelUpAction, SpellChoicesAction, SpellSelection
from srd.character import finalize_character
from test_campaign import resume
from test_district import ROOT, opening, accept, execute, travel


BUILD = json.loads((ROOT / 'docs/focused-party-builds.json').read_text(encoding='utf-8'))


def quartet(root, *, xp=0):
    records = [finalize_character(CharacterDraft.model_validate(member['draft']),
                                 character_id=member['draft']['class_id'])
               for member in BUILD['members']]
    for record in records:
        record.xp = xp  # Nonzero values below are labelled synthetic XP fixtures.
    base = DistrictSession(opening().ir, records)
    return CampaignSession.create(CampaignStore(root), base.ir, base.state.party,
                                  rng=random.Random(10))


def action_for(session, hero):
    view = next(v for v in advancement_views(session) if v.unit_id == hero)
    step = next(m for m in BUILD['members'] if m['draft']['class_id'] == hero)['advancement'][str(view.target_level)]
    return LevelUpAction(unit_id=hero, target_level=view.target_level, revision=view.revision,
                         choices=step['choices'], selection=SpellSelection.model_validate(step['spells'])
                         if 'spells' in step else None)


def assert_unchanged(session, before, rng, root):
    assert session.state == before
    assert session.rng_state() == rng
    assert resume(session, root).state == before


def test_intended_quartet_earns_and_confirms_level_two_then_restarts(tmp_path):
    session = quartet(tmp_path)
    # Existing optional Fighter style review can be pending at L1; XP cannot
    # advance any hero before the authored settlement.
    assert all(view.current_level == view.target_level == 1 for view in advancement_views(session))
    accept(session, supplies=False)
    execute(session, 'exterior')
    execute(session, 'agree')
    travel(session, 'tower')
    travel(session, 'beacon')
    execute(session, 'beacon')
    travel(session, 'tower')
    travel(session, 'lower')
    execute(session, 'lower')
    for location in ['tower', 'landing', 'harbor', 'temple']:
        travel(session, location)
    execute(session, 'full')
    assert all(v.xp == 325 and v.target_level == 2 and v.can_confirm for v in advancement_views(session))
    before_time, before_money = session.state.elapsed_rounds, session.state.party.currency_gp
    for hero in ['fighter', 'sorcerer', 'cleric', 'rogue']:
        session.level_up(action_for(session, hero), expected_revision=session.state.revision)
        session = resume(session, tmp_path)
        unit, record = session.state.party.units[hero], session.state.party.records[hero]
        assert unit.class_level == record.class_level == 2
        assert unit.hp == record.hp and unit.hp_max == record.hp_max
        assert unit.granted_abilities == record.granted_abilities
        assert unit.spell_selection == record.spell_selection
        assert unit.spell_selection_level == record.spell_selection_level
        assert record.xp == 325
    assert session.state.party.units['sorcerer'].metamagic_choices == ['empowered', 'quickened']
    assert all(v.current_level == v.target_level == 2 for v in advancement_views(session))
    assert not spell_choice_views(session)
    assert session.state.elapsed_rounds == before_time
    assert session.state.party.currency_gp == before_money


def test_level_gain_preserves_expended_resources_and_injury(tmp_path):
    # Synthetic earned-XP and spent-resource fixture; use the normal commit path.
    initial = quartet(tmp_path / 'initial', xp=325)
    party = initial.state.party
    for key, unit in party.units.items():
        unit.hp -= 2
        party.records[key].hp = unit.hp
        unit.hit_dice_spent = 1
        if unit.spell_slots_1_max:
            unit.spell_slots_1 -= 1
    party.units['fighter'].feature_uses['second_wind'] = 0
    session = CampaignSession.create(CampaignStore(tmp_path / 'spent'), initial.ir, party)
    for hero in party.records:
        session.level_up(action_for(session, hero), expected_revision=session.state.revision)
        unit = session.state.party.units[hero]
        assert unit.hp_max - unit.hp == 2
        assert unit.hit_dice_spent == 1
        if unit.spell_slots_1_max:
            assert unit.spell_slots_1_max - unit.spell_slots_1 == 1
    assert session.state.party.units['fighter'].feature_uses['second_wind'] == 0
    assert resume(session, tmp_path / 'spent').state == session.state


@pytest.mark.parametrize('damage', ['no_xp', 'skip_level', 'stale_choice', 'missing_spells', 'bad_spells', 'bad_features', 'unknown_hero'])
def test_invalid_review_never_changes_resources_rng_or_disk(tmp_path, damage):
    session = quartet(tmp_path, xp=0 if damage == 'no_xp' else 325)
    action = LevelUpAction(unit_id='sorcerer', target_level=2, revision=0,
                          choices={'metamagic': ['empowered', 'quickened']},
                          selection=SpellSelection.model_validate(BUILD['members'][1]['advancement']['2']['spells']))
    if damage == 'skip_level':
        action.target_level = 3
    elif damage == 'stale_choice':
        action.revision = 42
    elif damage == 'missing_spells':
        action.selection = None
    elif damage == 'bad_spells':
        action.selection.prepared = ['not_a_spell']
    elif damage == 'bad_features':
        action.choices = {'metamagic': ['unwritten', 'quickened']}
    elif damage == 'unknown_hero':
        action.unit_id = 'absent'
    before, rng = session.state, session.rng_state()
    with pytest.raises(ValueError):
        session.level_up(action, expected_revision=before.revision)
    assert_unchanged(session, before, rng, tmp_path)


def test_individual_xp_not_another_heros_share_controls_advancement(tmp_path):
    initial = quartet(tmp_path / 'initial')
    party = initial.state.party
    party.records['fighter'].xp = 900  # Synthetic asymmetric XP fixture.
    session = CampaignSession.create(CampaignStore(tmp_path / 'actual'), initial.ir, party)
    views = {v.unit_id: v for v in advancement_views(session)}
    assert views['fighter'].xp == 900 and views['fighter'].target_level == 2
    assert all(not views[hero].ready for hero in ['cleric', 'sorcerer', 'rogue'])


def test_rest_spell_choices_are_transactional_and_preserve_other_rest_windows(tmp_path):
    session = quartet(tmp_path)
    travel(session, 'temple')
    session.rest('long', expected_revision=session.state.revision)
    pending = next(v for v in spell_choice_views(session) if v.unit_id == 'cleric')
    before = session.state
    action = SpellChoicesAction(unit_id='cleric', revision=pending.revision, selection=pending.recommended)
    session.choose_spells(action, expected_revision=before.revision)
    after = session.state
    assert after.elapsed_rounds == before.elapsed_rounds
    assert after.party.units['fighter'].mastery_rest_pending
    assert not after.party.units['cleric'].spell_rest_pending
    assert after.party.records['cleric'].spell_selection == after.party.units['cleric'].spell_selection
    assert resume(session, tmp_path).state == after
    rng = session.rng_state()
    with pytest.raises(ValueError):
        session.choose_spells(action, expected_revision=after.revision)
    assert_unchanged(session, after, rng, tmp_path)


def test_storage_failure_rolls_back_the_complete_level_gain(tmp_path, monkeypatch):
    session = quartet(tmp_path, xp=325)  # Synthetic earned-XP fixture.
    before, rng = session.state, session.rng_state()
    write = session._store._write
    def interrupted(connection, record, revision):
        write(connection, record, revision)
        raise OSError('Simulated failure after SQL, before commit')
    monkeypatch.setattr(session._store, '_write', interrupted)
    with pytest.raises(OSError):
        session.level_up(action_for(session, 'sorcerer'), expected_revision=before.revision)
    assert_unchanged(session, before, rng, tmp_path)


def test_combat_rejects_level_and_spell_changes(tmp_path):
    session = quartet(tmp_path, xp=325)  # Synthetic earned-XP fixture.
    accept(session, supplies=False)
    execute(session, 'attack', confirmed=True)
    before, rng = session.state, session.rng_state()
    assert not any(v.can_confirm for v in advancement_views(session))
    assert not spell_choice_views(session)
    with pytest.raises(ValueError, match='requires_exploration'):
        session.level_up(action_for(session, 'fighter'), expected_revision=before.revision)
    with pytest.raises(ValueError, match='require_exploration'):
        session.choose_spells(SpellChoicesAction(unit_id='cleric', revision=0,
                             selection=SpellSelection()), expected_revision=before.revision)
    assert session.state == before and session.rng_state() == rng
