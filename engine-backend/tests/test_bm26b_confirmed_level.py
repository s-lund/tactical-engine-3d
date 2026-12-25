"""Actual sequential district confirmation with SYNTHETIC XP; no earned proof.

Character Advancement and class Spellcasting, SRD_CC_v5.2.pdf. See NOTICE.
"""
from copy import deepcopy

import pytest

from adventure.district_level_gate import confirmed_party_level
from test_bm26a_advancement import attained_four, level_five_action


def test_actual_committed_quartet_and_choices_gate_annex_without_mutation(tmp_path):
    session = attained_four(tmp_path)
    assert all(record.xp == 6500 for record in session.state.party.records.values())
    assert not confirmed_party_level(session.state.party)  # XP alone is insufficient.
    for hero in ('fighter', 'sorcerer', 'cleric', 'rogue'):
        session.level_up(level_five_action(session, hero), expected_revision=session.state.revision)
        assert confirmed_party_level(session.state.party) == (hero == 'rogue')
    party = session.state.party
    before, rng = deepcopy(party), session.rng_state()
    assert confirmed_party_level(party)
    assert party == before and session.rng_state() == rng
    for mutate in (
        lambda p: setattr(p.records['fighter'], 'class_level', 4),
        lambda p: setattr(p.units['fighter'], 'class_level', 4),
        lambda p: setattr(p.units['fighter'], 'subclass', 'unsupported'),
        lambda p: setattr(p.units['fighter'], 'proficiency_bonus', 2),
        lambda p: setattr(p.units['rogue'], 'level_four_feat', ''),
        lambda p: setattr(p.units['sorcerer'], 'metamagic_choices', ['unknown', 'also_unknown']),
        lambda p: setattr(p.units['cleric'], 'spell_selection_level', 4),
        lambda p: setattr(p.units['cleric'], 'spell_selection', None),
        lambda p: p.units['sorcerer'].spell_selection.prepared.pop(),
        lambda p: p.records.pop('cleric'),
    ):
        invalid = deepcopy(party)
        mutate(invalid)
        assert not confirmed_party_level(invalid)
    # An optional rest-replacement window is not an unconfirmed attained level.
    party = deepcopy(party)
    party.units['cleric'].spell_rest_pending = True
    party.units['fighter'].mastery_rest_pending = True
    assert confirmed_party_level(party)
    with pytest.raises(ValueError, match='confirmed level-five'):
        confirmed_party_level(party, True)
