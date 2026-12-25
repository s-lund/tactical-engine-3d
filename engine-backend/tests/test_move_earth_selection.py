"""Sorcerer Spell List and Spell Descriptions → Move Earth, rules/SRD_CC_v5.2.pdf."""

from adventure.progression import LEVEL_FIVE_SUBCLASSES
from adventure.resources import advance_level
from game import GameSession
from models import CastAction, CharacterDraft, DecideAction, Vec2
from srd.character import finalize_character
from srd.spell_access import apply_choices, pending_view


def prepare_earth_sorcerer(session: GameSession):
    record = finalize_character(CharacterDraft(
        name="Terra", species_id="human", class_id="sorcerer", background_id="criminal"
    ))
    session.reset(party=[record])
    caster = session.units[record.id]
    for level in range(2, 12):
        if level == 3:
            caster.subclass = LEVEL_FIVE_SUBCLASSES["sorcerer"]
        advance_level(caster, level)
        view = pending_view(caster)
        assert view is not None and view.level == level
        assert ("move_earth" in {option.id for option in view.options}) == (level == 11)
        selection = view.recommended.model_copy(deep=True)
        if level == 11 and "move_earth" not in selection.prepared:
            selection.prepared[-1] = "move_earth"
        apply_choices(caster, selection, view.revision)
    assert "move_earth" in caster.granted_abilities
    session.move_earth_surface = "dirt"
    session.active_unit_id = session.selected_unit_id = caster.id
    session.deployment_pending = session.show_deployment_zone = False
    session._refresh_visibility()
    session._recompute_reachable(caster)
    return caster


def test_sorcerer_selects_move_earth_at_level_eleven_and_commits():
    session = GameSession()
    caster = prepare_earth_sorcerer(session)
    session.apply(CastAction(
        unit_id=caster.id, ability_id="move_earth", target=Vec2(x=6, y=6), confirm=True,
    ))
    caster = session.units[caster.id]
    assert caster.spell_slots_6 == 1 and caster.action_available
    session.apply(DecideAction(decision_id=session.pending_decision.id, option_id="raise"))
    caster = session.units[caster.id]
    assert caster.spell_slots_6 == 0 and not caster.action_available
    assert caster.concentrating_ability == "move_earth"
    assert caster.concentration_rounds_left == 1200
