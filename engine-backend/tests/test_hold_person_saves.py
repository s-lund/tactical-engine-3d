"""Hold Person: a creature that saves is not Paralyzed.

Spell Descriptions -> Hold Person, rules/SRD_CC_v5.2.pdf: only a target that fails the Wisdom
save has the Paralyzed condition, and a later success ends the spell on that target. Found in
a live fight against the Ochre Empire (2618): a hero saved against Archon Devers and still
could not act for the rest of the battle. See NOTICE.
"""
from __future__ import annotations

from models import Vec3
from srd.abilities import get_ability
from srd.status import sync_status
from test_c1_sorcerer_paladin_ranger import arena


def _cast(rolls: list[int], *, targets: int):
    game, caster, first = arena(rolls=rolls)
    first.creature_type = "humanoid"
    held = [first]
    if targets == 2:
        second = first.model_copy(deep=True, update={"id": "other", "position": Vec3(x=6, y=4, z=0)})
        game.units[second.id] = second
        held.append(second)
    game._resolve_hold_people(caster, get_ability("hold_person"), held)
    return game, caster, held


def _is_held(unit) -> bool:
    sync_status(unit)  # Whatever reads the unit next must come to the same answer.
    return bool({"paralyzed", "incapacitated"} & set(unit.conditions))


def test_a_successful_save_leaves_the_target_free() -> None:
    _game, caster, (target,) = _cast([19] * 10, targets=1)
    assert not _is_held(target)
    assert target.status_sources == []
    assert not caster.concentrating_ability and not caster.concentration_target_ids


def test_only_the_target_that_fails_is_held() -> None:
    _game, caster, (saves, fails) = _cast([19, 2] + [10] * 10, targets=2)
    assert not _is_held(saves)
    assert _is_held(fails)
    assert caster.concentrating_ability == "hold_person"
    assert caster.concentration_target_ids == [fails.id]


def test_a_later_save_frees_one_target_and_keeps_the_other() -> None:
    game, caster, (first, second) = _cast([2, 2, 19] + [2] * 10, targets=2)
    assert _is_held(first) and _is_held(second)
    game._pending = None
    game.initiative_order = [caster.id, first.id, second.id]
    game.initiative_counts = {uid: 10 for uid in game.initiative_order}
    game.initiative_rolls = {uid: [10] for uid in game.initiative_order}
    game.active_unit_id = first.id
    game._end_individual_turn(first)
    assert not _is_held(first)
    assert _is_held(second)
    assert caster.concentration_target_ids == [second.id]
