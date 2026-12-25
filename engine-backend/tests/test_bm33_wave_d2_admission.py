"""District combat custody for Unseen Servant and arena summons (SRD 5.2 p. 171, NOTICE)."""

import pytest

import test_bm29_native_scene_elapsed as native
from models import (
    CastAction,
    CharacterDraft,
    MagicInitiateGrant,
    SettleCombatAction,
    Unit,
    Vec3,
)
from srd.abilities import get_ability
from srd.character import finalize_character


def _sage_sorcerer_session(monkeypatch):
    def build(draft, *, character_id):
        if character_id == 'sorcerer':
            draft = CharacterDraft(
                name=draft.name, species_id='human', background_id='sage', class_id='sorcerer',
                cantrips=['fire_bolt', 'shocking_grasp', 'sorcerous_burst', 'acid_splash'],
                prepared=['burning_hands', 'charm_person'],
                magic_initiate=MagicInitiateGrant(
                    spell_list='wizard', ability='charisma',
                    cantrips=['mage_hand', 'light'], level_1_spell='unseen_servant'),
            )
        return finalize_character(draft, character_id=character_id)

    monkeypatch.setattr(native, 'finalize_character', build)
    session = native.source_session(combat_routes=True)
    native.start_combat(session)
    native.combat_until(session, lambda current: (
        current._work.game.active_unit_id == 'sorcerer'
        and not current._work.game.deployment_pending
        and not current._work.game.initiative_ties
        and current._work.game._pending is None))
    return session


def test_native_roster_admits_unseen_servant_with_separate_custody(monkeypatch):
    session = _sage_sorcerer_session(monkeypatch)
    game = session._work.game
    caster = game.units['sorcerer']
    available = session.combat_state().combat_actions
    action = next(row for row in available if row.id == 'unseen_servant')
    assert action.enabled and action.reason is None

    tiles = game._wave_d2_empty_tiles(caster, get_ability('unseen_servant'))
    assert tiles
    # Live solid cabinet at (5, 10) and walls must never appear as legal summon tiles.
    assert not any((t.x, t.y) == (5, 10) for t in tiles)
    tile = tiles[0]

    session.combat(
        CastAction(unit_id=caster.id, ability_id='unseen_servant', target=tile),
        expected_revision=session.state.revision,
    )
    if session._work.game._pending is not None:
        session.combat(SettleCombatAction(), expected_revision=session.state.revision)

    servant_id = f'servant-{caster.id}'
    assert servant_id in session._work.game.units
    servant = session._work.game.units[servant_id]
    assert servant.summon_kind == 'unseen_servant'
    assert servant.summon_owner_id == caster.id
    # Durable party state stays exact and untouched by ephemeral arena summons.
    assert set(session.state.party.units) == {'fighter', 'sorcerer', 'cleric', 'rogue'}
    assert servant_id not in session.state.party.units
    # Read-only combat_state projection re-validates full measured object + native custody.
    view = session.combat_state()
    assert any(u.id == servant_id for u in view.units)
    assert all(p.id != servant_id for p in view.party)
    # Bonus Action command moves the servant cleanly under measured custody.
    cmd_tiles = session._work.game._wave_d2_empty_tiles(
        session._work.game.units[caster.id], get_ability('command_unseen_servant')
    )
    assert cmd_tiles
    dest = next((t for t in cmd_tiles if (t.x, t.y) != (tile.x, tile.y)), cmd_tiles[0])
    session.combat(
        CastAction(unit_id=caster.id, ability_id='command_unseen_servant', target=dest),
        expected_revision=session.state.revision,
    )
    while session._work.game._pending is not None:
        from game_playback import PendingMove
        from models import SettleMoveAction
        intent = SettleMoveAction() if isinstance(session._work.game._pending, PendingMove) else SettleCombatAction()
        session.combat(intent, expected_revision=session.state.revision)
    assert (session._work.game.units[servant_id].position.x, session._work.game.units[servant_id].position.y) == (dest.x, dest.y)


def test_native_roster_still_rejects_forged_player_unit(monkeypatch):
    session = _sage_sorcerer_session(monkeypatch)
    game = session._work.game
    game.units['forged-hero'] = Unit(
        id='forged-hero', name='Forged', kind='fighter', controller='player',
        position=Vec3(x=6, y=10, z=0),
    )
    with pytest.raises(ValueError, match='native_elapsed_complete_actual_combat_party_required|measured_object_actual_party_required|district_summon'):
        session.combat_state()
