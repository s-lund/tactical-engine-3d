"""Bard Spell List and Spell Descriptions → Mislead, rules/SRD_CC_v5.2.pdf."""

from adventure.progression import LEVEL_FIVE_SUBCLASSES
from adventure.resources import advance_level
from game import GameSession
from models import CastAction, CharacterDraft
from srd.character import finalize_character, unit_from_character
from srd.spell_access import apply_choices, pending_view


def prepare_mislead_bard(session: GameSession):
    session.reset()
    hero = next(u for u in session.units.values() if u.controller == "player")
    record = finalize_character(CharacterDraft(
        name="Lyra", species_id="human", class_id="bard", background_id="criminal"
    ))
    bard = unit_from_character(record, (hero.position.x, hero.position.y), "S")
    for level in range(2, 10):
        if level == 3:
            bard.subclass = LEVEL_FIVE_SUBCLASSES["bard"]
        advance_level(bard, level)
        view = pending_view(bard)
        assert view is not None and view.level == level
        assert ("mislead" in {option.id for option in view.options}) == (level == 9)
        selection = view.recommended.model_copy(deep=True)
        if level == 9 and "mislead" not in selection.prepared:
            selection.prepared[-1] = "mislead"
        apply_choices(bard, selection, view.revision)
    assert "mislead" in bard.granted_abilities
    del session.units[hero.id]
    session.units[bard.id] = bard
    session.active_unit_id = session.selected_unit_id = bard.id
    session.deployment_pending = session.show_deployment_zone = False
    session._refresh_visibility()
    session._recompute_reachable(bard)
    return bard


def test_bard_selects_mislead_at_ninth_level_and_casts():
    session = GameSession()
    bard = prepare_mislead_bard(session)
    assert bard.spell_slots_5 == 1
    session.apply(CastAction(unit_id=bard.id, ability_id="mislead"))
    assert bard.spell_slots_5 == 0
    assert bard.concentrating_ability == "mislead"
    assert "invisible" in bard.conditions
    assert any(area.ability_id == "mislead" for area in bard.area_effects)
