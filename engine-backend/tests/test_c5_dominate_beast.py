"""Tests for Dominate Beast (TKT-70).

Grounded in Spell Descriptions -> Dominate Beast,
rules/SRD_CC_v5.2.pdf, p. 125:
  - Level 4 Enchantment (Druid, Ranger, Sorcerer), Action, 60 ft, V/S, Conc 1 min.
  - One Beast you can see makes a WIS save (Advantage if fighting) or is Charmed
    and temporarily controlled by the caster.
  - Telepathic commands (no action required) and commanded Reaction (costs both
    caster and target Reactions).
  - Damage triggers a repeat WIS save; success ends the spell and restores ownership.
  - Upcast duration: L4 1m (10r), L5 10m (100r), L6 1h (600r), L7+ 8h (4800r).
"""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from game import GameSession
from game_spells_l4_l6.dominate_beast import (
    RESOLVERS,
    on_damage,
    on_end_concentration,
    resolve_dominate_beast,
    resolve_dominate_beast_command,
    resolve_dominate_beast_reaction,
)
from models import Vec3
from srd.abilities import ABILITIES
from srd.c5_l4_l6_spells import get_spell_slots, set_spell_slots
from srd.dice import Dice, ScriptedRng
from srd.spell_matrix import load_facts, load_rows, validate_structure
from srd.spells_l4_l6.dominate_beast import (
    CLASS_LIST_ENTRIES,
    DOMINATE_BEAST_COMMAND_ID,
    DOMINATE_BEAST_COMMANDS,
    DOMINATE_BEAST_ID,
    DOMINATE_BEAST_REACTION_ID,
    SPELL_SPEC,
    dominate_beast_duration_rounds,
    granted_followups,
    is_beast_target,
)
from tactical_checks import AwaitCheck, _checks


def _setup_session(
    *,
    class_kit: str = "druid",
    target_type: str = "beast",
    slots: dict[int, int] | None = None,
):
    session = GameSession()
    session.reset()
    session.deployment_pending = False
    session.show_deployment_zone = False
    players = [u for u in session.units.values() if u.controller == "player"]
    enemies = [u for u in session.units.values() if u.controller == "ai"]
    caster = players[0]
    target = enemies[0]
    caster.class_kit = class_kit
    caster.class_level = 9
    caster.wisdom = 18
    caster.charisma = 18
    caster.proficiency_bonus = 4
    caster.position = Vec3(x=3, y=3, z=0)
    caster.hp = caster.hp_max = 50
    caster.action_available = True
    caster.bonus_available = True
    caster.reaction_available = True
    caster.conditions = []
    caster.concentrating_ability = None
    caster.concentration_target_ids = []
    slot_map = dict(slots if slots is not None else {4: 2, 5: 1, 6: 1})
    for lvl in (1, 2, 3, 4, 5, 6):
        set_spell_slots(caster, lvl, slot_map.get(lvl, 0))
    caster.granted_abilities = list({*caster.granted_abilities, DOMINATE_BEAST_ID})

    target.creature_type = target_type
    target.position = Vec3(x=5, y=3, z=0)
    target.hp = target.hp_max = 45
    target.wisdom = 10
    target.reaction_available = True
    target.conditions = []
    target.condition_immunities = []
    target.bystander = False
    session.selected_unit_id = caster.id
    session.active_unit_id = caster.id
    return session, caster, target


def _db_ability(*, paid_slot_level: int | None = None):
    ability = ABILITIES[DOMINATE_BEAST_ID]
    return replace(ability, paid_slot_level=paid_slot_level) if paid_slot_level is not None else ability


def test_metadata_auto_discovery_and_matrix_structure():
    """Auto-discovery registers Dominate Beast + followups and matrix row passes validate_structure."""
    assert SPELL_SPEC.id == DOMINATE_BEAST_ID
    assert SPELL_SPEC.level == 4
    assert SPELL_SPEC.srd_page == 125
    assert CLASS_LIST_ENTRIES[DOMINATE_BEAST_ID]["classes"] == ["druid", "ranger", "sorcerer"]
    assert DOMINATE_BEAST_ID in ABILITIES
    assert DOMINATE_BEAST_COMMAND_ID in ABILITIES
    assert DOMINATE_BEAST_REACTION_ID in ABILITIES
    assert len(RESOLVERS) == 3

    facts = load_facts()
    rows = load_rows()
    problems = [p for p in validate_structure(facts, rows) if p.startswith(f"{DOMINATE_BEAST_ID}:")]
    assert problems == []
    assert rows[DOMINATE_BEAST_ID]["status"] == "implemented"


def test_rejects_non_beast_and_applies_conditional_save_advantage():
    """AC1: rejects non-Beast atomically; fighting target gets WIS save Advantage, non-fighting does not."""
    # Non-Beast (Humanoid) rejected BEFORE spending slot or Action.
    session, caster, humanoid = _setup_session(target_type="humanoid", slots={4: 1})
    assert is_beast_target(humanoid) is False
    with pytest.raises(ValueError, match="only affects a Beast"):
        resolve_dominate_beast(session, caster, _db_ability(), [humanoid])
    assert get_spell_slots(caster, 4) == 1
    assert caster.action_available is True

    # Fighting Beast rolls 2 d20s (Advantage): low first roll (2) + high second roll (19) -> resists!
    session_fight, caster_fight, wolf = _setup_session(class_kit="druid", target_type="beast")
    assert is_beast_target(wolf) is True
    resolve_dominate_beast(
        session_fight,
        caster_fight,
        _db_ability(),
        [wolf],
        dice=Dice(ScriptedRng([2, 19])),
    )
    assert wolf.controller == "ai"  # resisted thanks to fighting Advantage (19 >= DC)
    assert caster_fight.concentrating_ability is None

    # Non-fighting bystander Beast rolls 1 d20 (no Advantage): roll 2 -> fails and is Dominated!
    session_calm, caster_calm, stag = _setup_session(class_kit="sorcerer", target_type="beast")
    stag.bystander = True
    resolve_dominate_beast(
        session_calm,
        caster_calm,
        _db_ability(),
        [stag],
        dice=Dice(ScriptedRng([2, 19])),  # 19 must NOT be consumed because no Advantage!
    )
    assert stag.controller == "player"
    assert caster_calm.concentrating_ability == DOMINATE_BEAST_ID
    assert "dominated" in stag.conditions and "charmed" in stag.conditions


def test_telepathic_commands_and_dual_reaction_control():
    """AC1: telepathic command costs no action/slot; commanding Reaction spends BOTH reactions."""
    session, caster, wolf = _setup_session(target_type="beast")
    resolve_dominate_beast(
        session, caster, _db_ability(), [wolf], dice=Dice(ScriptedRng([2, 3]))
    )
    assert wolf.controller == "player"
    assert set(granted_followups(caster)) == {DOMINATE_BEAST_COMMAND_ID, DOMINATE_BEAST_REACTION_ID}
    assert get_spell_slots(caster, 4) == 1

    # Telepathic command requires NO action and NO slot.
    caster.action_available = False
    caster.bonus_available = False
    resolve_dominate_beast_command(session, caster, command="attack")
    assert wolf.spell_modifiers[DOMINATE_BEAST_ID]["command"] == "attack"
    assert get_spell_slots(caster, 4) == 1

    # Commanded Reaction spends BOTH caster and target Reactions.
    assert caster.reaction_available is True and wolf.reaction_available is True
    resolve_dominate_beast_reaction(session, caster)
    assert caster.reaction_available is False
    assert wolf.reaction_available is False

    # Rejects when caster lacks Reaction (and does not consume target's Reaction).
    wolf.reaction_available = True
    with pytest.raises(ValueError, match="requires your own Reaction"):
        resolve_dominate_beast_reaction(session, caster)
    assert wolf.reaction_available is True


def test_damage_triggers_repeat_save_upcast_duration_and_concentration_cleanup():
    """AC2: damage triggers repeat WIS save; upcast scales duration; Concentration end restores ownership."""
    assert dominate_beast_duration_rounds(4) == 10
    assert dominate_beast_duration_rounds(5) == 100
    assert dominate_beast_duration_rounds(6) == 600
    assert dominate_beast_duration_rounds(7) == 4800

    # Cast at Level 5 (100 rounds) and verify failed repeat save keeps control, success breaks it.
    session, caster, wolf = _setup_session(target_type="beast", slots={4: 1, 5: 1, 6: 1})
    resolve_dominate_beast(
        session,
        caster,
        _db_ability(paid_slot_level=5),
        [wolf],
        dice=Dice(ScriptedRng([2, 3])),
    )
    assert caster.concentration_rounds_left == 100
    assert wolf.spell_modifiers[DOMINATE_BEAST_ID]["duration_rounds"] == 100
    assert wolf.controller == "player"

    # Takes damage and fails repeat WIS save (roll 2) -> stays Dominated.
    on_damage(session, wolf, 8, dice=Dice(ScriptedRng([2])))
    assert wolf.controller == "player"
    assert "dominated" in wolf.conditions

    # Takes damage and succeeds repeat WIS save (roll 20) -> ends spell & restores ownership!
    on_damage(session, wolf, 6, dice=Dice(ScriptedRng([20])))
    assert wolf.controller == "ai"
    assert "dominated" not in wolf.conditions
    assert "charmed" not in wolf.conditions
    assert caster.concentrating_ability is None

    # Cast at Level 6 (600 rounds) on next turn and end Concentration directly -> restores ownership cleanly!
    caster.action_available = True
    caster.leveled_spell_this_turn = False
    resolve_dominate_beast(
        session,
        caster,
        _db_ability(paid_slot_level=6),
        [wolf],
        dice=Dice(ScriptedRng([2, 3])),
    )
    assert caster.concentration_rounds_left == 600
    assert wolf.controller == "player"
    on_end_concentration(session, caster.id, DOMINATE_BEAST_ID)
    assert wolf.controller == "ai"
    assert "dominated" not in wolf.conditions
    assert caster.concentrating_ability is None


def test_cost_atomic_rejection_and_interactive_command_cancellation():
    """AC3: missing slot/action rejects atomically; interactive command Skip cancels cleanly."""
    # Missing slot rejects without consuming Action.
    session, caster, wolf = _setup_session(target_type="beast", slots={4: 0, 5: 0, 6: 0})
    with pytest.raises(ValueError, match="No level 4\\+ spell slot"):
        resolve_dominate_beast(session, caster, _db_ability(), [wolf])
    assert caster.action_available is True
    assert wolf.controller == "ai"

    # Missing Action rejects without spending slot.
    session2, caster2, wolf2 = _setup_session(target_type="beast", slots={4: 1})
    caster2.action_available = False
    with pytest.raises(ValueError):
        resolve_dominate_beast(session2, caster2, _db_ability(), [wolf2])
    assert get_spell_slots(caster2, 4) == 1

    # Interactive command choice prompts all 4 commands and Skip cancels without mutating command.
    caster2.action_available = True
    resolve_dominate_beast(
        session2, caster2, _db_ability(), [wolf2], dice=Dice(ScriptedRng([2, 3]))
    )
    token = _checks.set({"answers": [], "index": 0})
    try:
        with pytest.raises(AwaitCheck) as exc_info:
            resolve_dominate_beast_command(session2, caster2)
        assert tuple(opt.id for opt in exc_info.value.options) == DOMINATE_BEAST_COMMANDS
        _checks.set({"answers": [(exc_info.value.result, ("skip", {}))], "index": 0})
        resolve_dominate_beast_command(session2, caster2)
        assert wolf2.spell_modifiers[DOMINATE_BEAST_ID]["command"] == "protect_self"
    finally:
        _checks.reset(token)


def test_dominate_beast_cast_action_accepts_beast_and_rejects_humanoid():
    """Live CastAction path: visible Beast resolves; Humanoid is rejected."""
    from models import CastAction

    session, caster, wolf = _setup_session(class_kit="druid", slots={4: 1})
    session.rng = ScriptedRng([2, 3])
    humanoid = wolf.model_copy(
        update={
            "id": "bandit-1",
            "name": "Bandit",
            "creature_type": "humanoid",
            "position": Vec3(x=caster.position.x + 1, y=caster.position.y, z=0),
        }
    )
    session.units[humanoid.id] = humanoid

    with pytest.raises(ValueError, match="Cannot target that creature"):
        session.apply(CastAction(unit_id=caster.id, ability_id=DOMINATE_BEAST_ID, target_id=humanoid.id))
    assert get_spell_slots(caster, 4) == 1
    assert caster.action_available is True

    session.apply(CastAction(unit_id=caster.id, ability_id=DOMINATE_BEAST_ID, target_id=wolf.id))
    assert get_spell_slots(caster, 4) == 0
    assert caster.concentrating_ability == DOMINATE_BEAST_ID
    assert "charmed" in wolf.conditions
