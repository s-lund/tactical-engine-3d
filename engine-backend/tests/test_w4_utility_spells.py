"""W4 exploration and tactical utility spells (7 icon-ready SRD 5.2 spells).

Canonical rules: Spell Descriptions (Light p. 144, Dancing Lights p. 121,
Detect Magic p. 123, Speak with Animals p. 164, Mage Hand p. 145, Knock p. 143,
Find Traps p. 131), Spellcasting → Rituals (p. 104), Wizard → Ritual Adept
(p. 78), and Rules Glossary → Influence (p. 184), rules/SRD_CC_v5.2.pdf;
attribution in NOTICE.
"""

from __future__ import annotations

import pytest

from adventure.catalog import load_adventure
from adventure.world import WorldSession
from combat import apply_kind_stats
from game import GameSession, _hero
from models import (
    ArmAction,
    CastAction,
    CharacterDraft,
    CharacterRecord,
    DecideAction,
    EndTurnAction,
    ItemStack,
    SelectAction,
    SettleCombatAction,
    SpellSelection,
    Unit,
    Vec2,
    Vec3,
)
from srd.character import finalize_character
from srd.dice import ScriptedRng
from srd.spell_access import recommended
from srd.hunter_devotion import light_cells
from srd.w4_utility import (
    DANCING_LIGHTS_LIT_REASON,
    DETECT_MAGIC_EMPTY_REASON,
    FIND_TRAPS_COMBAT_REASON,
    KNOCK_COMBAT_REASON,
    LIGHT_LIT_REASON,
    MAGE_HAND_EMPTY_REASON,
    SPEAK_ANIMALS_EMPTY_REASON,
)


def _bare(rolls: list[int] | None = None, *, dark: bool = False) -> GameSession:
    session = GameSession(rng=ScriptedRng(rolls or [10] * 120))
    session.show_deployment_zone = False
    session.deployment_zone = frozenset()
    session._reachable = {}
    session._pending = None
    session._playback_queue = []
    session.selected_unit_id = None
    session.active_side = "player"
    session.arena_dark = dark
    session.clear_combat_log()
    return session


def _enemy(unit_id: str, kind: str, x: int, y: int, *, creature_type: str = "humanoid") -> Unit:
    unit = apply_kind_stats(
        Unit(
            id=unit_id,
            name=kind.replace("_", " ").title(),
            kind=kind,
            controller="ai",
            position=Vec3(x=x, y=y, z=0),
            facing="S",
        )
    )
    unit.creature_type = creature_type
    return unit


def _make_hero(
    class_id: str,
    *,
    name: str = "Hero",
    level: int = 1,
    cantrips: list[str] | None = None,
    prepared: list[str] | None = None,
    spellbook: list[str] | None = None,
    character_id: str | None = None,
) -> CharacterRecord:
    draft = CharacterDraft(
        name=name,
        class_id=class_id,
        species_id="human",
        background_id="soldier",
        divine_order="thaumaturge" if class_id == "cleric" else "",
        primal_order="magician" if class_id == "druid" else "",
    )
    rec = finalize_character(draft, character_id=character_id)
    rec.class_level = level
    rec.spell_selection_level = level
    sel = rec.spell_selection or recommended(
        class_id,
        level,
        subclass=rec.subclass,
        divine_order=rec.divine_order,
        primal_order=rec.primal_order,
    )
    updates = {}
    if cantrips is not None:
        updates["cantrips"] = cantrips
    if prepared is not None:
        updates["prepared"] = prepared
    if spellbook is not None:
        updates["spellbook"] = spellbook
    if updates:
        sel = sel.model_copy(update=updates)
    rec.spell_selection = sel
    return rec


# ---------------------------------------------------------------------------
# 1. Light & Dancing Lights — combat lighting, Darkness dispel, exploration
# ---------------------------------------------------------------------------


def test_light_and_dancing_lights_combat_dark_arena_move_and_darkness_dispel() -> None:
    """Spell Descriptions → Light p. 144, Dancing Lights p. 121, Darkness p. 122."""
    # Sunlit arena: both disabled with truthful reasons.
    lit_session = _bare(dark=False)
    mage = _hero("mage-1", "Mage", "mage", (5, 10), "N", class_kit="wizard")
    mage.granted_abilities = ["fire_bolt", "light", "dancing_lights", "darkness"]
    mage.spell_slots_2 = 2
    mage.spell_slots_2_max = 2
    lit_session.units = {mage.id: mage}
    state = lit_session.apply(SelectAction(unit_id=mage.id))
    by_id = {a.id: a for a in state.combat_actions if a.group == "spell"}
    assert by_id["light"].enabled is False
    assert by_id["light"].reason == LIGHT_LIT_REASON
    assert by_id["dancing_lights"].enabled is False
    assert by_id["dancing_lights"].reason == DANCING_LIGHTS_LIT_REASON

    # Dark arena: Light casts on ally (20/20 ft), recasting replaces prior Light, Darkness dispels.
    dark_session = _bare(dark=True)
    wizard = _hero("mage-1", "Wizard", "mage", (5, 10), "N", class_kit="wizard")
    wizard.granted_abilities = ["light", "dancing_lights", "darkness"]
    wizard.spell_slots_2 = 2
    wizard.spell_slots_2_max = 2
    fighter = _hero("fighter-1", "Fighter", "fighter", (6, 10), "N", class_kit="fighter")
    dark_session.units = {wizard.id: wizard, fighter.id: fighter}

    dark_session.apply(SelectAction(unit_id=wizard.id))
    dark_session.apply(CastAction(unit_id=wizard.id, ability_id="light", target_id=fighter.id))
    dark_session.apply(SettleCombatAction())
    assert "light" in fighter.conditions
    bright, dim = light_cells(dark_session)
    assert (6, 10) in bright and (10, 10) in bright and (14, 10) in dim

    # Recasting Light on self ends Light on Fighter (SRD p. 144: ends if cast again).
    wizard.action_available = True
    dark_session.apply(CastAction(unit_id=wizard.id, ability_id="light", target_id=wizard.id))
    dark_session.apply(SettleCombatAction())
    assert "light" not in fighter.conditions
    assert "light" in wizard.conditions

    # Cast Dancing Lights at (10, 6) -> 10-ft Dim Light + dynamic Bonus Action move_dancing_lights.
    wizard.action_available = True
    wizard.bonus_available = True
    dark_session.apply(ArmAction(unit_id=wizard.id, action_id="dancing_lights"))
    dark_session.apply(
        CastAction(unit_id=wizard.id, ability_id="dancing_lights", target=Vec2(x=10, y=6), confirm=True)
    )
    dark_session.apply(SettleCombatAction())
    assert wizard.concentrating_ability == "dancing_lights"
    assert any(a.ability_id == "dancing_lights" for a in wizard.area_effects)
    _bright, dim = light_cells(dark_session)
    assert (10, 6) in dim and (12, 6) in dim

    # Move Dancing Lights with Bonus Action to (4, 6) — within 60 ft of (10, 6) & 120 ft of wizard.
    state = dark_session.apply(SelectAction(unit_id=wizard.id))
    by_id = {a.id: a for a in state.combat_actions if a.group == "spell"}
    assert "move_dancing_lights" in by_id and by_id["move_dancing_lights"].enabled is True
    dark_session.apply(ArmAction(unit_id=wizard.id, action_id="move_dancing_lights"))
    dark_session.apply(
        CastAction(
            unit_id=wizard.id,
            ability_id="move_dancing_lights",
            target=Vec2(x=4, y=6),
            confirm=True,
        )
    )
    dark_session.apply(SettleCombatAction())
    assert wizard.bonus_available is False
    area = next(a for a in wizard.area_effects if a.ability_id == "dancing_lights")
    assert (area.origin.x, area.origin.y) == (4, 6)

    # Casting Darkness overlapping Light & Dancing Lights dispels both L0 light spells (SRD p. 122).
    caster2 = _hero("sorc-1", "Sorcerer", "mage", (5, 8), "N", class_kit="sorcerer")
    caster2.granted_abilities = ["darkness"]
    caster2.spell_slots_2 = 2
    caster2.spell_slots_2_max = 2
    dark_session.units[caster2.id] = caster2
    dark_session.apply(SelectAction(unit_id=caster2.id))
    dark_session.apply(ArmAction(unit_id=caster2.id, action_id="darkness"))
    dark_session.apply(
        CastAction(unit_id=caster2.id, ability_id="darkness", target=Vec2(x=5, y=8), confirm=True)
    )
    dark_session.apply(SettleCombatAction())
    assert "light" not in wizard.conditions
    assert not any(a.ability_id == "dancing_lights" for a in wizard.area_effects)


def test_light_and_dancing_lights_exploration_hollowbeck_dark_room_and_persistence() -> None:
    """Light (1 hr, hands free) & Dancing Lights (1 min, Conc) illuminate dark rooms & persist."""
    wizard = _make_hero(
        "wizard",
        name="Aldric",
        level=3,
        cantrips=["fire_bolt", "light", "dancing_lights"],
        prepared=["detect_magic", "mage_armor", "magic_missile", "shield", "knock", "misty_step"],
        spellbook=["detect_magic", "mage_armor", "magic_missile", "shield", "knock", "misty_step", "sleep", "web"],
    )
    world = WorldSession(ir=load_adventure("hollowbeck"), rng=ScriptedRng([10] * 80), party=[wizard])
    world.location_id = "loc.crypt"
    world.cleared_encounters.add("encounter.ghoul")
    assert world._dark_without_light() is True

    # Cast Dancing Lights -> lights dark room for 10 rounds, expires after 10 rounds.
    world.do(f"spell-dlights:cast:{wizard.id}")
    assert world._dark_without_light() is False
    assert "Dancing Lights" in world._lighting_description()
    world._elapse(10)
    assert world._dark_without_light() is True

    # Cast Light -> lights dark room for 600 rounds (1 hr), survives save/reload!
    world.do(f"spell-light:cast:{wizard.id}")
    assert world._dark_without_light() is False
    assert "Light" in world._lighting_description()
    snap = world.snapshot()
    reloaded = WorldSession(
        ir=load_adventure("hollowbeck"),
        rng=ScriptedRng([10] * 80),
        party=[wizard],
        snapshot=snap,
    )
    assert reloaded._dark_without_light() is False
    assert "Light" in reloaded._lighting_description()

    # Dismissing Light returns room to dark.
    reloaded.do(f"spell-light:end:{wizard.id}")
    assert reloaded._dark_without_light() is True


# ---------------------------------------------------------------------------
# 2. Detect Magic — Ritual, Wizard Ritual Adept, lead shielding, combat scan
# ---------------------------------------------------------------------------


def test_detect_magic_exploration_ritual_adept_and_hollowbeck_lead_box() -> None:
    """Detect Magic p. 123 (blocked by thin lead) & Wizard Ritual Adept p. 78."""
    # Wizard has detect_magic in spellbook ONLY (not prepared) -> Ritual Adept allows Ritual!
    wizard = _make_hero(
        "wizard",
        name="Aldric",
        level=3,
        cantrips=["fire_bolt", "light", "mage_hand"],
        prepared=["mage_armor", "magic_missile", "shield", "misty_step", "knock", "web"],
        spellbook=["detect_magic", "mage_armor", "magic_missile", "shield", "misty_step", "knock", "web", "sleep"],
    )
    world = WorldSession(ir=load_adventure("hollowbeck"), rng=ScriptedRng([10] * 80), party=[wizard])
    world.location_id = "loc.crypt"
    world.cleared_encounters.add("encounter.ghoul")

    actions = {a.id: a for a in world._available_actions()}
    assert f"spell-detect-magic:slot:{wizard.id}" not in actions  # not prepared
    assert f"spell-detect-magic:ritual:{wizard.id}" in actions
    assert "Ritual Adept" in actions[f"spell-detect-magic:ritual:{wizard.id}"].label

    unit = world._resource_units()[wizard.id]
    slots_before = unit.spell_slots_1
    rounds_before = world.elapsed_rounds
    world.do(f"spell-detect-magic:ritual:{wizard.id}")
    assert unit.spell_slots_1 == slots_before  # Ritual spends 0 slots!
    assert world.elapsed_rounds == rounds_before + 100  # +10 minutes
    assert any("thin sheet of lead" in line.lower() for line in world.log[-3:])

    # After opening lead_box (grants Potion of Healing), Detect Magic detects Abjuration aura!
    world.do(f"spell-mage-hand:open:{wizard.id}:container.lead_box")
    world.do(f"spell-detect-magic:ritual:{wizard.id}")
    assert any("Potion of Healing (Abjuration)" in line for line in world.log[-3:])

    # In M7 (Vale + Grey Sphere), detects Wand (Evocation), Potion (Abjuration), inert Grey Sphere.
    world.location_id = "loc.m7"
    world.do(f"spell-detect-magic:ritual:{wizard.id}")
    recent = " ".join(world.log[-3:])
    assert "Wand of Magic Missiles (Evocation" in recent
    assert "Grey Sphere" in recent


def test_detect_magic_combat_auras_and_unseen_invisible_presence() -> None:
    """Detect Magic p. 123: disabled without auras; reveals schools & unseen Illusion presence."""
    session = _bare()
    mage = _hero("mage-1", "Mage", "mage", (5, 10), "N", class_kit="wizard")
    mage.granted_abilities = ["detect_magic", "mage_armor"]
    goblin = _enemy("gob-1", "goblin_spear", 6, 8)
    session.units = {mage.id: mage, goblin.id: goblin}

    # No active magic auras -> disabled truthfully.
    state = session.apply(SelectAction(unit_id=mage.id))
    by_id = {a.id: a for a in state.combat_actions if a.group == "spell"}
    assert by_id["detect_magic"].enabled is False
    assert by_id["detect_magic"].reason == DETECT_MAGIC_EMPTY_REASON

    # Add Mage Armor on self + Invisible enemy within 30 ft -> detects both!
    mage.conditions.append("mage_armor")
    goblin.conditions.append("invisible")
    state = session.apply(SelectAction(unit_id=mage.id))
    by_id = {a.id: a for a in state.combat_actions if a.group == "spell"}
    assert by_id["detect_magic"].enabled is True
    slots_before = mage.spell_slots_1
    session.apply(CastAction(unit_id=mage.id, ability_id="detect_magic"))
    assert mage.spell_slots_1 == slots_before - 1
    assert mage.concentrating_ability == "detect_magic"
    log_text = " ".join(entry.text for entry in session.combat_log)
    assert "Mage Armor (Abjuration)" in log_text
    assert "Unseen magical presence within 30 ft (Illusion" in log_text


# ---------------------------------------------------------------------------
# 3. Mage Hand — safe trap opening in exploration & dropped weapon pickup
# ---------------------------------------------------------------------------


def test_mage_hand_exploration_safely_springs_crypt_trap_and_refuses_locked_strongbox() -> None:
    """Mage Hand p. 145: opens unlocked trapped box at 30 ft (0 dmg); cannot open locked boxes."""
    wizard = _make_hero(
        "wizard",
        name="Aldric",
        level=1,
        cantrips=["fire_bolt", "mage_hand", "light"],
        prepared=["mage_armor", "magic_missile", "shield", "detect_magic"],
    )
    # Hollowbeck Crypt: unlocked trapped lead_box
    hb = WorldSession(ir=load_adventure("hollowbeck"), rng=ScriptedRng([10] * 80), party=[wizard])
    hb.location_id = "loc.crypt"
    hb.cleared_encounters.add("encounter.ghoul")
    hp_before = hb.party_hp[wizard.id][0]
    actions = {a.id: a for a in hb._available_actions()}
    mh_id = f"spell-mage-hand:open:{wizard.id}:container.lead_box"
    assert mh_id in actions and actions[mh_id].enabled is True
    assert "safely springs trap" in actions[mh_id].label
    hb.do(mh_id)
    assert "container.lead_box" in hb.opened
    assert hb.equipment_state["traps"]["container.lead_box"] == "triggered"
    assert hb.party_hp[wizard.id][0] == hp_before  # 0 damage!
    assert hb._has_item("item.potion_healing")

    # Drowned Mill Miller's Room: strongbox is LOCKED -> Mage Hand NOT offered and rejected.
    mill = WorldSession(ir=load_adventure("drowned_mill"), rng=ScriptedRng([10] * 80), party=[wizard])
    mill.location_id = "loc.millers_room"
    mill.revealed_containers.add("container.strongbox")
    mill_actions = {a.id: a for a in mill._available_actions()}
    assert f"spell-mage-hand:open:{wizard.id}:container.strongbox" not in mill_actions
    with pytest.raises(ValueError, match="not available|unlocked"):
        mill.do(f"spell-mage-hand:open:{wizard.id}:container.strongbox")


def test_mage_hand_combat_retrieves_dropped_weapon_within_30_ft() -> None:
    """Mage Hand p. 145: retrieves dropped light weapon within 30 ft; disabled when nothing dropped."""
    session = _bare()
    mage = _hero("mage-1", "Mage", "mage", (5, 10), "N", class_kit="wizard")
    mage.granted_abilities = ["mage_hand"]
    fighter = _hero("fighter-1", "Fighter", "fighter", (8, 10), "N", class_kit="fighter")
    session.units = {mage.id: mage, fighter.id: fighter}

    state = session.apply(SelectAction(unit_id=mage.id))
    by_id = {a.id: a for a in state.combat_actions if a.group == "spell"}
    assert by_id["mage_hand"].enabled is False
    assert by_id["mage_hand"].reason == MAGE_HAND_EMPTY_REASON

    # Drop Fighter's weapon 15 ft away (within 30 ft of Mage).
    fighter.dropped_weapon = True
    fighter.dropped_weapon_at = Vec2(x=8, y=10)
    state = session.apply(SelectAction(unit_id=mage.id))
    by_id = {a.id: a for a in state.combat_actions if a.group == "spell"}
    assert by_id["mage_hand"].enabled is True
    session.apply(CastAction(unit_id=mage.id, ability_id="mage_hand", target_id=fighter.id))
    assert fighter.dropped_weapon is False
    assert fighter.dropped_weapon_at is None
    assert mage.action_available is False


# ---------------------------------------------------------------------------
# 4. Knock — unlocks Mill strongbox & unsticks sluice gate with 300-ft noise
# ---------------------------------------------------------------------------


def test_knock_exploration_strongbox_and_sluice_gate_with_300ft_noise_and_combat_block() -> None:
    """Knock p. 143: unlocks locked container / unsticks sluice gate, spends L2 slot, alerts Kessel."""
    # Disabled in combat truthfully.
    combat = _bare()
    mage = _hero("mage-1", "Mage", "mage", (5, 10), "N", class_kit="wizard")
    mage.granted_abilities = ["knock"]
    mage.spell_slots_2 = 2
    mage.spell_slots_2_max = 2
    combat.units = {mage.id: mage}
    c_state = combat.apply(SelectAction(unit_id=mage.id))
    c_by_id = {a.id: a for a in c_state.combat_actions if a.group == "spell"}
    assert c_by_id["knock"].enabled is False
    assert c_by_id["knock"].reason == KNOCK_COMBAT_REASON

    # Exploration: Mill strongbox + sluice gate.
    wizard = _make_hero(
        "wizard",
        name="Aldric",
        level=3,
        cantrips=["fire_bolt", "light", "mage_hand"],
        prepared=["mage_armor", "magic_missile", "shield", "detect_magic", "knock", "misty_step"],
        spellbook=["mage_armor", "magic_missile", "shield", "detect_magic", "knock", "misty_step", "web", "sleep"],
    )
    mill = WorldSession(ir=load_adventure("drowned_mill"), rng=ScriptedRng([10] * 80), party=[wizard])
    unit = mill._resource_units()[wizard.id]
    assert unit.spell_slots_2 == 2

    # 1) Unstick jammed sluice gate with Knock -> opens obstacle, spends L2 slot, alerts Kessel.
    mill.location_id = "loc.sluice_gate"
    actions = {a.id: a for a in mill._available_actions()}
    sluice_id = f"spell-knock:obstacle:{wizard.id}:obstacle.sluice"
    assert sluice_id in actions and actions[sluice_id].enabled is True
    assert "300 ft" in actions[sluice_id].label
    mill.do(sluice_id)
    assert "obstacle.sluice" in mill.open_obstacles
    assert "flag.sluice_open" in mill.flags
    assert mill.equipment_state["alerted"].get("encounter.kessel") is True
    assert unit.spell_slots_2 == 1

    # 2) Unlock strongbox with Knock (no key, no Thieves' Tools) -> spends 2nd L2 slot!
    mill.location_id = "loc.millers_room"
    mill.revealed_containers.add("container.strongbox")
    mill.equipment_state["alerted"].clear()
    box_id = f"spell-knock:container:{wizard.id}:container.strongbox"
    mill.do(box_id)
    assert "container.strongbox" in mill.opened
    assert mill._has_item("item.wheel_key")
    assert mill.equipment_state["alerted"].get("encounter.kessel") is True
    assert unit.spell_slots_2 == 0

    # 3) With 0 L2 slots left, Knock on a locked container shows truthful disabled reason.
    mill.opened.discard("container.strongbox")
    actions_empty = {a.id: a for a in mill._available_actions()}
    assert box_id in actions_empty
    assert actions_empty[box_id].enabled is False
    assert "No level 2+" in (actions_empty[box_id].reason or "")


# ---------------------------------------------------------------------------
# 5. Find Traps — senses Hollowbeck Crypt trap, excludes M2 natural roof hazard
# ---------------------------------------------------------------------------


def test_find_traps_exploration_crypt_vs_natural_mine_roof_and_combat_block() -> None:
    """Find Traps p. 131: reveals trap presence/nature without location; ignores natural hazards."""
    combat = _bare()
    cleric = _hero("cleric-1", "Cleric", "cleric", (5, 10), "N", class_kit="cleric")
    cleric.granted_abilities = ["find_traps"]
    cleric.spell_slots_2 = 2
    cleric.spell_slots_2_max = 2
    combat.units = {cleric.id: cleric}
    c_state = combat.apply(SelectAction(unit_id=cleric.id))
    c_by_id = {a.id: a for a in c_state.combat_actions if a.group == "spell"}
    assert c_by_id["find_traps"].enabled is False
    assert c_by_id["find_traps"].reason == FIND_TRAPS_COMBAT_REASON

    cleric_rec = _make_hero(
        "cleric",
        name="Mira",
        level=3,
        cantrips=["sacred_flame", "guidance", "light"],
        prepared=["bless", "cure_wounds", "healing_word", "shield_of_faith", "find_traps", "lesser_restoration"],
    )
    hb = WorldSession(ir=load_adventure("hollowbeck"), rng=ScriptedRng([10] * 80), party=[cleric_rec])
    unit = hb._resource_units()[cleric_rec.id]
    assert unit.spell_slots_2 == 2

    # In loc.crypt with armed trap -> senses mechanical spring-blade trap, does not auto-disarm.
    hb.location_id = "loc.crypt"
    hb.cleared_encounters.add("encounter.ghoul")
    hb.do(f"spell-find-traps:slot:{cleric_rec.id}")
    assert unit.spell_slots_2 == 1
    assert "container.lead_box" not in hb.equipment_state["traps"]
    assert any("constructed mechanical trap" in line.lower() for line in hb.log[-3:])

    # In loc.m2 with unstable mine roof -> natural weakness is NOT a constructed trap (SRD p. 131).
    hb.location_id = "loc.m2"
    hb.do(f"spell-find-traps:slot:{cleric_rec.id}")
    assert unit.spell_slots_2 == 0
    assert any("natural hazards" in line.lower() for line in hb.log[-3:])


# ---------------------------------------------------------------------------
# 6. Speak with Animals — Ritual, Mill Dogs Parley (rations/skip/success/fail/wounded)
# ---------------------------------------------------------------------------


def test_speak_with_animals_ritual_and_mill_dogs_parley_with_rations_and_intel() -> None:
    """Speak with Animals p. 164 + Influence p. 184: Ritual carry-over, rations Advantage, peaceful clear."""
    druid = _make_hero(
        "druid",
        name="Bramble",
        level=2,
        cantrips=["produce_flame", "shillelagh"],
        prepared=["cure_wounds", "entangle", "healing_word", "faerie_fire", "speak_with_animals"],
        character_id="a-druid",
    )
    # Give Druid rations so Parley offers the rations Advantage prompt!
    druid.carried.append(ItemStack(id="rations", name="Rations", qty=2))
    # High Initiative for Druid (20) vs Dogs (1, 1, 1), then high Influence check rolls (18, 17).
    mill = WorldSession(ir=load_adventure("drowned_mill"), rng=ScriptedRng([20, 1, 1, 1, 18, 17, 16, 15] * 20), party=[druid])
    unit = mill._resource_units()[druid.id]
    slots_before = unit.spell_slots_1

    # Cast Speak with Animals as a 10-min Ritual on Mill Floor (0 slots spent!).
    mill.do(f"spell-speak-animals:ritual:{druid.id}")
    assert unit.spell_slots_1 == slots_before
    assert "speak_with_animals" in unit.conditions
    assert any("scavenger dogs" in line.lower() for line in mill.log[-3:])

    # Travel down to Grain Store -> starts encounter.dogs where dogs are creature_type == "beast"!
    mill.do("travel:loc.grain_store")
    assert mill.mode == "combat"
    dogs = [u for u in mill.game.units.values() if u.controller == "ai"]
    assert dogs and all(d.creature_type == "beast" for d in dogs)

    # Confirm formation to enter combat turns.
    from models import ConfirmDeploymentAction

    mill.apply(ConfirmDeploymentAction())
    if mill.game.active_unit_id != druid.id:
        # Let dogs/active settle until Druid's turn if needed; force druid active for deterministic check.
        mill.game.active_unit_id = druid.id
        mill.game.active_side = "player"
        mill.game.selected_unit_id = druid.id

    state = mill.apply(SelectAction(unit_id=druid.id))
    by_id = {a.id: a for a in state.combat_actions if a.group == "spell"}
    assert "parley_beasts" in by_id and by_id["parley_beasts"].enabled is True

    # 1) Click Parley with Beasts -> pauses with rations choice; Skip cancels with 0 spend!
    state = mill.apply(CastAction(unit_id=druid.id, ability_id="parley_beasts"))
    assert state.pending_decision is not None
    assert state.pending_decision.icon == "speak_with_animals"
    assert state.pending_decision.label == "Parley with Beasts"
    state = mill.apply(DecideAction(decision_id=state.pending_decision.id, option_id="skip"))
    assert state.pending_decision is None
    assert mill.game.units[druid.id].action_available is True
    assert mill.game.w4_beast_parley_attempted is False

    # 2) Parley again and choose "food" (Offer rations -> Advantage) -> succeeds & ends combat peacefully!
    state = mill.apply(CastAction(unit_id=druid.id, ability_id="parley_beasts"))
    assert state.pending_decision is not None
    state = mill.apply(DecideAction(decision_id=state.pending_decision.id, option_id="food"))
    assert mill.mode == "explore"
    assert "encounter.dogs" in mill.cleared_encounters
    assert "flag.dogs_cleared" in mill.flags
    assert any("sluice gate west" in line.lower() for line in mill.log[-5:])


def test_speak_with_animals_parley_failure_and_wounded_beast_block() -> None:
    """Failed Influence check blocks retries (SRD p. 184); wounded Beasts refuse parley."""
    # Failure path (roll 1 -> fails DC 15)
    session = _bare(rolls=[1, 1, 1, 1])
    druid = _hero("druid-1", "Druid", "cleric", (5, 10), "N", class_kit="druid")
    druid.granted_abilities = ["speak_with_animals"]
    dog = _enemy("dog-1", "scavenger_dog", 6, 8, creature_type="beast")
    session.units = {druid.id: druid, dog.id: dog}
    session.apply(SelectAction(unit_id=druid.id))
    session.apply(CastAction(unit_id=druid.id, ability_id="speak_with_animals"))
    session.apply(SettleCombatAction())
    druid.action_available = True
    session.apply(CastAction(unit_id=druid.id, ability_id="parley_beasts"))
    session.apply(SettleCombatAction())
    assert session.w4_beast_parley_attempted is True
    assert session.combat_over is False
    # Retry is blocked
    druid.action_available = True
    state = session.apply(SelectAction(unit_id=druid.id))
    by_id = {a.id: a for a in state.combat_actions if a.group == "spell"}
    assert "parley_beasts" not in by_id

    # Wounded Beast path -> parley_beasts not offered!
    session2 = _bare(rolls=[20, 20])
    druid2 = _hero("druid-2", "Druid", "cleric", (5, 10), "N", class_kit="druid")
    druid2.granted_abilities = ["speak_with_animals"]
    druid2.conditions.append("speak_with_animals")
    dog2 = _enemy("dog-2", "scavenger_dog", 6, 8, creature_type="beast")
    dog2.hp = dog2.hp_max - 1
    session2.units = {druid2.id: druid2, dog2.id: dog2}
    state2 = session2.apply(SelectAction(unit_id=druid2.id))
    by_id2 = {a.id: a for a in state2.combat_actions if a.group == "spell"}
    assert "parley_beasts" not in by_id2
