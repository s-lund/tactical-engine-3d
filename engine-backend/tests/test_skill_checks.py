"""Skill/tool checks. Playing the Game → D20 Tests / Skill Proficiencies.

rules/SRD_CC_v5.2.pdf.
"""

from __future__ import annotations

import pytest

from adventure.world import WorldSession
from game import _hero
from models import CharacterDraft
from srd.character import character_options, finalize_character
from srd.checks import check_bonus, passive_perception, resolve_skill_check
from srd.dice import Dice, ScriptedRng


def test_expertise_doubles_proficiency_bonus() -> None:
    """Rules Glossary → Expertise. Rogue L1 doubles PB on Stealth."""
    rogue = _hero("rogue-1", "Elf Rogue", "elf_rogue", (5, 12), "N")
    assert "stealth" in rogue.expertise_skills
    # DEX 17 → +3; PB 2 doubled.
    assert check_bonus(rogue, "stealth") == 7
    assert check_bonus(rogue, "perception") == 2


def test_thieves_tools_uses_dex_and_pb() -> None:
    rogue = _hero("rogue-1", "Elf Rogue", "elf_rogue", (5, 12), "N")
    assert "thieves_tools" in rogue.tools
    assert check_bonus(rogue, "thieves_tools") == 5


def test_fighter_passive_perception() -> None:
    fighter = _hero("fighter-1", "Fighter", "fighter", (7, 12), "N")
    assert passive_perception(fighter) == 12


def test_resolve_skill_check_vs_dc() -> None:
    rogue = _hero("rogue-1", "Elf Rogue", "elf_rogue", (5, 12), "N")
    result = resolve_skill_check(Dice(ScriptedRng([10])), rogue, "stealth", dc=15)
    assert result.d20 == 10
    assert result.total == 17
    assert result.success is True


def test_finalize_rogue_defaults_expertise_and_keen_senses() -> None:
    """Classes → Rogue Expertise; Character Origins → Elf Keen Senses."""
    record = finalize_character(
        CharacterDraft(
            name="Vex",
            species_id="elf",
            lineage="wood_elf",
            background_id="criminal",
            class_id="rogue",
        )
    )
    assert "stealth" in record.expertise_skills
    assert "sleight_of_hand" in record.expertise_skills
    assert "perception" in record.skills
    assert record.keen_senses_skill == "perception"
    assert "thieves_tools" in record.tools
    rogue = next(item for item in character_options().classes if item.id == "rogue")
    assert rogue.expertise_count == 2


def test_expertise_must_already_be_proficient() -> None:
    with pytest.raises(ValueError, match="proficient"):
        finalize_character(
            CharacterDraft(
                name="Vex",
                species_id="elf",
                lineage="wood_elf",
                background_id="criminal",
                class_id="rogue",
                skills=[
                    "stealth",
                    "sleight_of_hand",
                    "acrobatics",
                    "athletics",
                    "deception",
                    "insight",
                    "perception",
                ],
                expertise_skills=["stealth", "arcana"],
            )
        )


def _mill(rolls: list[int] | None = None) -> WorldSession:
    world = WorldSession(rng=ScriptedRng(rolls or [20] * 40))
    world.do("travel:loc.grain_store")
    enemies = [
        unit
        for unit in world.game.units.values()
        if unit.controller == "ai" and unit.hp > 0
    ]
    for unit in enemies:
        unit.hp = 0
        world.game._remove_dead(unit.id)
    world.game._check_surrender()
    world.game._check_combat_over()
    world._finish_combat()
    return world


def test_examine_sluice_rolls_investigation() -> None:
    world = _mill([20])
    world.do("travel:loc.sluice_gate")
    world.do("examine:obstacle.sluice")
    assert any("Investigation" in line for line in world.log)


def test_pick_lock_uses_thieves_tools() -> None:
    world = _mill([20, 20, 20, 20, 20])  # Four entry Perception checks, then the lock.
    world.do("travel:loc.sluice_gate")
    world.do("travel:loc.millers_room")
    world.do("search:container.strongbox")
    world.do("open:container.strongbox:pick")
    assert any("Thieves Tools" in line for line in world.log)
