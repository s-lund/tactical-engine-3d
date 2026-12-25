"""Appearance routing and relative preview placement; no new game mechanics."""
import pytest

from game import GameSession, _hero
from srd.character import suggest_kind


@pytest.mark.parametrize(("class_id", "human_kind"), [("wizard", "mage"), ("sorcerer", "sorcerer")])
def test_elf_caster_appearance_preserves_class_kit(class_id, human_kind):
    assert suggest_kind("elf", class_id) == "elf_mage"
    assert suggest_kind("human", class_id) == human_kind
    elf = _hero("elf", "Elf", "elf_mage", (0, 0), "S", class_kit=class_id)
    original = _hero("original", "Original", human_kind, (0, 0), "S", class_kit=class_id)
    assert elf.class_kit == original.class_kit == class_id
    appearance = {"id", "name", "kind"}
    assert elf.model_dump(exclude=appearance) == original.model_dump(exclude=appearance)


@pytest.mark.parametrize("encounter", ["attacking", "defended", "stumble"])
@pytest.mark.parametrize("approach", ["N", "S", "E", "W"])
def test_preview_places_elf_next_to_current_mage(encounter, approach):
    session = GameSession()
    session.reset(encounter=encounter, approach=approach)
    original_positions = {uid: u.position.model_copy() for uid, u in session.units.items()}
    session.place_elf_mage_demo()
    hero, mage = session.units["elf-mage-1"], session.units["mage-1"]
    assert hero.kind == "elf_mage" and hero.class_kit == "wizard"
    assert max(abs(hero.position.x - mage.position.x), abs(hero.position.y - mage.position.y)) == 1
    assert all(session.units[uid].position == pos for uid, pos in original_positions.items())
    assert sum(u.position == hero.position for u in session.units.values()) == 1
    assert any(p.kind == "elf_mage" for p in session.to_state().party)
