"""W4 Batch A — Detection, Divination & Identification (7 SRD 5.2 spells).

Canonical rules: Spell Descriptions (Augury p. 111, Comprehend Languages p. 117,
Detect Evil and Good p. 123, Detect Poison and Disease p. 123, Identify p. 142,
Locate Animals or Plants p. 144, Locate Object p. 145), Spellcasting → Rituals
(p. 104), and Wizard → Ritual Adept (p. 78), rules/SRD_CC_v5.2.pdf; attribution
in NOTICE.
"""

from __future__ import annotations

from types import SimpleNamespace

from adventure.catalog import load_adventure
from adventure.ir import TrapIR
from adventure.resources import recover
from adventure.world import WorldSession
from combat import apply_kind_stats
from game import GameSession, _hero
from models import (
    CastAction,
    CharacterDraft,
    CharacterRecord,
    SelectAction,
    Unit,
    Vec3,
)
from srd.abilities import ABILITIES
from srd.character import finalize_character
from srd.components import COSTLY_OR_CONSUMED_M_SPELLS
from srd.dice import ScriptedRng
from srd.spell_access import eligible, recommended
from srd.w4_divination import (
    AUGURY_COMBAT_REASON,
    COMPREHEND_LANGUAGES_COMBAT_REASON,
    DETECT_EVIL_GOOD_EMPTY_REASON,
    DETECT_POISON_EMPTY_REASON,
    IDENTIFY_COMBAT_REASON,
    LOCATE_ANIMALS_PLANTS_COMBAT_REASON,
    LOCATE_OBJECT_COMBAT_REASON,
    W4_BATCH_A_RITUALS,
    W4_BATCH_A_SPELLS,
    is_comprehend_languages_active,
    is_detect_evil_and_good_active,
    is_detect_poison_and_disease_active,
    is_locate_object_active,
)
from srd.w4_utility import RITUAL_SPELLS


def _bare(rolls: list[int] | None = None) -> GameSession:
    session = GameSession(rng=ScriptedRng(rolls or [10] * 120))
    session.show_deployment_zone = False
    session.deployment_zone = frozenset()
    session._reachable = {}
    session._pending = None
    session._playback_queue = []
    session.selected_unit_id = None
    session.active_side = "player"
    session.clear_combat_log()
    return session


def _enemy(
    unit_id: str,
    kind: str,
    x: int,
    y: int,
    *,
    creature_type: str = "humanoid",
) -> Unit:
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
    level: int = 3,
    prepared: list[str] | None = None,
    spellbook: list[str] | None = None,
) -> CharacterRecord:
    draft = CharacterDraft(
        name=name,
        class_id=class_id,
        species_id="human",
        background_id="soldier",
        divine_order="thaumaturge" if class_id == "cleric" else "",
        primal_order="magician" if class_id == "druid" else "",
    )
    rec = finalize_character(draft)
    rec.class_level = level
    rec.spell_selection_level = level
    sel = rec.spell_selection or recommended(
        class_id,
        level,
        divine_order=rec.divine_order,
        primal_order=rec.primal_order,
    )
    updates = {}
    if prepared is not None:
        updates["prepared"] = prepared
    if spellbook is not None:
        updates["spellbook"] = spellbook
    if updates:
        sel = sel.model_copy(update=updates)
    rec.spell_selection = sel
    return rec


# ---------------------------------------------------------------------------
# 1. Catalog, class access, Ritual flags, and costly-M metadata
# ---------------------------------------------------------------------------


def test_batch_a_catalog_rituals_and_access():
    for sid in W4_BATCH_A_SPELLS:
        assert sid in ABILITIES, f"{sid} missing from ABILITIES"
        assert ABILITIES[sid].disabled_reason is None
        assert ABILITIES[sid].icon == sid

    assert W4_BATCH_A_RITUALS <= RITUAL_SPELLS
    assert "detect_evil_and_good" not in RITUAL_SPELLS
    assert "locate_object" not in RITUAL_SPELLS
    assert {"augury", "identify"} <= COSTLY_OR_CONSUMED_M_SPELLS

    # Class eligibility checks (SRD 5.2 pp. 33–82)
    assert "detect_evil_and_good" in eligible("cleric", 1)
    assert "detect_evil_and_good" in eligible("paladin", 1)
    assert "detect_poison_and_disease" in eligible("ranger", 1)
    assert "identify" in eligible("bard", 1)
    assert "identify" in eligible("wizard", 1)
    assert "comprehend_languages" in eligible("sorcerer", 1)
    assert "augury" in eligible("druid", 3)
    assert "locate_object" in eligible("cleric", 3)
    assert "locate_animals_or_plants" in eligible("bard", 3)
    assert "locate_animals_or_plants" in eligible("druid", 3)


# ---------------------------------------------------------------------------
# 2. Combat consumers (Detect Evil & Good, Detect Poison & Disease, 5 disabled)
# ---------------------------------------------------------------------------


def test_combat_detect_evil_and_good_senses_unseen_undead_and_blocks_noop():
    game = _bare()
    cleric = _hero("cleric-1", "Mira", "cleric", (5, 5), "N", class_kit="cleric")
    cleric.class_level = 3
    cleric.spell_slots_1 = 4
    cleric.spell_slots_1_max = 4
    cleric.spell_slots_2 = 2
    cleric.spell_slots_2_max = 2
    cleric.granted_abilities = ["detect_evil_and_good", "augury", "locate_object"]
    bandit = _enemy("bandit", "river_bandit", 7, 5, creature_type="humanoid")
    game.units = {cleric.id: cleric, bandit.id: bandit}

    state = game.apply(SelectAction(unit_id=cleric.id))
    actions = {a.id: a for a in state.combat_actions if a.group == "spell"}
    assert not actions["detect_evil_and_good"].enabled
    assert actions["detect_evil_and_good"].reason == DETECT_EVIL_GOOD_EMPTY_REASON
    assert not actions["augury"].enabled
    assert actions["augury"].reason == AUGURY_COMBAT_REASON
    assert not actions["locate_object"].enabled
    assert actions["locate_object"].reason == LOCATE_OBJECT_COMBAT_REASON

    # Add a hidden Undead within 30 ft (3 squares NE)
    skel = _enemy("skel", "burial_skeleton", 8, 2, creature_type="undead")
    skel.conditions.append("hidden")
    game.units[skel.id] = skel
    state = game.apply(SelectAction(unit_id=cleric.id))
    actions = {a.id: a for a in state.combat_actions if a.group == "spell"}
    assert actions["detect_evil_and_good"].enabled

    slots_before = cleric.spell_slots_1
    state = game.apply(CastAction(unit_id=cleric.id, ability_id="detect_evil_and_good"))
    assert cleric.spell_slots_1 == slots_before - 1
    assert cleric.concentrating_ability == "detect_evil_and_good"
    assert is_detect_evil_and_good_active(cleric)
    assert any(
        "Unseen Undead" in entry.text and "(8, 2)" in entry.text
        for entry in state.combat_log
    )


def test_combat_detect_poison_and_disease_and_exploration_only_reasons():
    game = _bare()
    wiz = _hero("wiz-1", "Alden", "mage", (5, 5), "N", class_kit="wizard")
    wiz.class_level = 3
    wiz.spell_slots_1 = 4
    wiz.spell_slots_1_max = 4
    wiz.spell_slots_2 = 2
    wiz.spell_slots_2_max = 2
    wiz.granted_abilities = [
        "detect_poison_and_disease",
        "identify",
        "comprehend_languages",
        "locate_animals_or_plants",
    ]
    goblin = _enemy("gob", "goblin_spear", 7, 5, creature_type="humanoid")
    game.units = {wiz.id: wiz, goblin.id: goblin}

    state = game.apply(SelectAction(unit_id=wiz.id))
    actions = {a.id: a for a in state.combat_actions if a.group == "spell"}
    assert not actions["detect_poison_and_disease"].enabled
    assert actions["detect_poison_and_disease"].reason == DETECT_POISON_EMPTY_REASON
    assert actions["identify"].reason == IDENTIFY_COMBAT_REASON
    assert actions["comprehend_languages"].reason == COMPREHEND_LANGUAGES_COMBAT_REASON
    assert actions["locate_animals_or_plants"].reason == LOCATE_ANIMALS_PLANTS_COMBAT_REASON

    # Poison the goblin and add a venomous Giant Spider within 30 ft
    goblin.conditions.append("poisoned")
    spider = Unit(
        id="spider",
        name="Giant Spider",
        kind="giant_spider_natural",
        controller="ai",
        position=Vec3(x=6, y=4, z=0),
        facing="S",
        hp=26,
        hp_max=26,
        creature_type="beast",
        damage_type="poison",
    )
    game.units[spider.id] = spider
    state = game.apply(SelectAction(unit_id=wiz.id))
    assert {a.id: a for a in state.combat_actions if a.group == "spell"}["detect_poison_and_disease"].enabled

    slots_before = wiz.spell_slots_1
    state = game.apply(CastAction(unit_id=wiz.id, ability_id="detect_poison_and_disease"))
    assert wiz.spell_slots_1 == slots_before - 1
    assert is_detect_poison_and_disease_active(wiz)
    assert any(
        "Poisoned condition" in entry.text and "venomous creature" in entry.text
        for entry in state.combat_log
    )


# ---------------------------------------------------------------------------
# 3. Exploration: Detect Evil & Good, Detect Poison & Disease, Comprehend Languages
# ---------------------------------------------------------------------------


def test_exploration_detect_evil_and_good_and_hallow_hook():
    cleric = _make_hero(
        "cleric",
        name="Mira",
        level=3,
        prepared=["detect_evil_and_good", "detect_poison_and_disease", "augury", "locate_object"],
    )
    world = WorldSession(ir=load_adventure("hollowbeck"), party=[cleric], rng=ScriptedRng([50] * 40))
    # Ensure no Ritual action for Detect Evil and Good
    action_ids = {a.id for a in world._available_actions()}
    assert f"spell-detect-evil-good:slot:{cleric.id}" in action_ids
    assert not any(aid.startswith("spell-detect-evil-good:ritual:") for aid in action_ids)

    # Tavern: clean room, no Hallow
    world.do(f"spell-detect-evil-good:slot:{cleric.id}")
    assert "No Aberrations, Celestials, Elementals, Fey, Fiends, or Undead" in world.log[-1]
    assert "No Hallow effect" in world.log[-1]

    # Trigger reusable Hallow hook + move to Crypt (uncleared Ghoul Undead)
    world.flags.add("flag.hallow.loc.crypt")
    world.location_id = "loc.crypt"
    world.do(f"spell-detect-evil-good:slot:{cleric.id}")
    assert "Undead presence here" in world.log[-1]
    assert "Hallow consecration is active" in world.log[-1]


def test_exploration_detect_poison_ritual_traps_and_lead_box():
    druid = _make_hero(
        "druid",
        name="Rowan",
        level=3,
        prepared=["detect_poison_and_disease", "locate_animals_or_plants", "augury"],
    )
    world = WorldSession(ir=load_adventure("hollowbeck"), party=[druid], rng=ScriptedRng([50] * 40))
    # Move to Crypt (sealed lead box + add a typed poisoned_needle trap to verify hook)
    world.location_id = "loc.crypt"
    poison_trap = TrapIR(
        id="trap.test_needle",
        kind="poisoned_needle",
        location="loc.crypt",
        tier="1-4",
        label="Needle Lock",
    )
    world.ir.traps.append(poison_trap)
    slots_before = world._resource_units()[druid.id].spell_slots_1
    rounds_before = world.elapsed_rounds

    world.do(f"spell-detect-poison:ritual:{druid.id}")
    assert world._resource_units()[druid.id].spell_slots_1 == slots_before  # Ritual spends no slot
    assert world.elapsed_rounds == rounds_before + 100
    assert "Poison mechanism detected here: Needle Lock" in world.log[-1]
    assert "thin sheet of lead" in world.log[-1]


def test_exploration_comprehend_languages_ritual_adept_persistence_and_cipher():
    # Wizard has comprehend_languages in spellbook ONLY (not prepared) → Ritual Adept!
    wizard = _make_hero(
        "wizard",
        name="Alden",
        level=3,
        prepared=["magic_missile", "shield", "mage_armor", "misty_step"],
        spellbook=[
            "magic_missile",
            "shield",
            "mage_armor",
            "misty_step",
            "comprehend_languages",
            "identify",
            "augury",
            "detect_magic",
        ],
    )
    world = WorldSession(ir=load_adventure("drowned_mill"), party=[wizard], rng=ScriptedRng([50] * 40))
    action_ids = {a.id for a in world._available_actions()}
    assert f"spell-comprehend-lang:ritual:{wizard.id}" in action_ids
    assert f"spell-comprehend-lang:slot:{wizard.id}" not in action_ids

    slots_before = world._resource_units()[wizard.id].spell_slots_1
    log_before = len(world.log)
    world.do(f"spell-comprehend-lang:ritual:{wizard.id}")
    assert world._resource_units()[wizard.id].spell_slots_1 == slots_before
    assert is_comprehend_languages_active(world._resource_units()[wizard.id])
    assert any("already in Common" in entry for entry in world.log[log_before:])

    # Save snapshot and restore — 1-hour buff persists
    snap = world.snapshot()
    restored = WorldSession(ir=load_adventure("drowned_mill"), party=[wizard], snapshot=snap)
    assert is_comprehend_languages_active(restored._resource_units()[wizard.id])

    # Verify reusable foreign-language & cipher refusal hooks without mutating fixture files
    restored.clues.add("clue.cipher_test")
    restored.ir.clues.append(
        SimpleNamespace(id="clue.cipher_test", text="X9-K2", language="Elvish", is_cipher=True)
    )
    report = restored._w4_comprehend_languages_report()
    assert "does not decode secret messages" in report


# ---------------------------------------------------------------------------
# 4. Two-step prompts: Identify, Augury, Locate Object, Locate Animals or Plants
# ---------------------------------------------------------------------------


def test_identify_two_step_prompt_cancel_ritual_adept_objects_and_creatures():
    wizard = _make_hero(
        "wizard",
        name="Alden",
        level=3,
        prepared=["identify", "comprehend_languages", "light", "magic_missile"],
        spellbook=[
            "identify",
            "comprehend_languages",
            "magic_missile",
            "shield",
            "mage_armor",
            "augury",
            "locate_object",
            "misty_step",
        ],
    )
    world = WorldSession(ir=load_adventure("hollowbeck"), party=[wizard], rng=ScriptedRng([50] * 40))
    world._grant_item("item.wand")
    world._grant_item("item.potion_healing")
    world.wand_charges = 5

    # Step 1: open prompt -> NO slot/round spend; Cancel -> NO slot/round spend
    slots_before = world._resource_units()[wizard.id].spell_slots_1
    rounds_before = world.elapsed_rounds
    world.do(f"spell-identify-open:slot:{wizard.id}")
    view = world.to_state().world
    assert view is not None and view.utility_prompt is not None
    assert view.utility_prompt.id == f"identify:slot:{wizard.id}"
    assert world._resource_units()[wizard.id].spell_slots_1 == slots_before
    assert world.elapsed_rounds == rounds_before

    world.do("spell-prompt:cancel")
    assert world.to_state().world.utility_prompt is None
    assert world._resource_units()[wizard.id].spell_slots_1 == slots_before

    # Identify Wand of Magic Missiles via 11-min Ritual (no slot)
    world.do(f"spell-identify-open:ritual:{wizard.id}")
    world.do(f"spell-identify-pick:ritual:{wizard.id}:item:item.wand")
    assert world.to_state().world.utility_prompt is None
    assert world._resource_units()[wizard.id].spell_slots_1 == slots_before
    assert world.elapsed_rounds == rounds_before + 110
    assert "5/7 charges" in world.log[-1]
    assert "no Attunement" in world.log[-1]

    # Cast Comprehend Languages on Alden, then Identify Alden (creature mode) via L1 slot
    world.do(f"spell-comprehend-lang:ritual:{wizard.id}")
    world.do(f"spell-identify-open:slot:{wizard.id}")
    world.do(f"spell-identify-pick:slot:{wizard.id}:unit:{wizard.id}")
    assert world._resource_units()[wizard.id].spell_slots_1 == slots_before - 1
    assert "Comprehend Languages" in world.log[-1]


def test_augury_omens_cumulative_no_answer_and_long_rest_reset():
    cleric = _make_hero(
        "cleric",
        name="Mira",
        level=3,
        prepared=["augury", "locate_object", "cure_wounds", "bless"],
    )
    # Scripted d100 rolls: 2nd cast rolls 15 (<= 25% → no answer), 3rd cast rolls 80 (> 50% → answers)
    world = WorldSession(ir=load_adventure("drowned_mill"), party=[cleric], rng=ScriptedRng([15, 80, 10]))
    l2_before = world._resource_units()[cleric.id].spell_slots_2

    # 1st cast (guaranteed answer) on going to Grain Store (uncleared dogs + iron pry bar → Weal and woe)
    world.do(f"spell-augury-open:slot:{cleric.id}")
    view = world.to_state().world
    assert view is not None and view.utility_prompt is not None
    assert "guaranteed answer" in view.utility_prompt.description
    world.do(f"spell-augury-pick:slot:{cleric.id}:exit:loc.grain_store")
    assert world._resource_units()[cleric.id].spell_slots_2 == l2_before - 1
    assert "Omen — Weal and woe" in world.log[-1]
    assert world._resource_units()[cleric.id].feature_uses.get("augury_casts") == 1

    # 2nd cast (25% risk; scripted roll 15 <= 25 → no answer) via Ritual
    world.do(f"spell-augury-open:ritual:{cleric.id}")
    assert "25% cumulative chance" in world.to_state().world.utility_prompt.description
    world.do(f"spell-augury-pick:ritual:{cleric.id}:exit:loc.grain_store")
    assert "no answer" in world.log[-1]
    assert world._resource_units()[cleric.id].feature_uses.get("augury_casts") == 2

    # 3rd cast (50% risk; scripted roll 80 > 50 → answers!) on empty loft → Indifference
    world.do(f"spell-augury-open:ritual:{cleric.id}")
    world.do(f"spell-augury-pick:ritual:{cleric.id}:exit:loc.loft")
    assert "Omen — Indifference" in world.log[-1]

    # Long Rest resets augury_casts to 0
    unit = world._resource_units()[cleric.id]
    recover(unit, unit.model_copy(deep=True))
    assert unit.feature_uses.get("augury_casts", 0) == 0


def test_locate_object_direction_and_hollowbeck_lead_box_blocking():
    cleric = _make_hero(
        "cleric",
        name="Mira",
        level=3,
        prepared=["locate_object", "augury", "cure_wounds", "bless"],
    )
    # 1) Drowned Mill: Locate Keys from Mill Floor → points toward Miller's Room (strongbox key / wheel key)
    mill = WorldSession(ir=load_adventure("drowned_mill"), party=[cleric], rng=ScriptedRng([50] * 20))
    # Not a Ritual!
    mill_ids = {a.id for a in mill._available_actions()}
    assert f"spell-locate-object-open:slot:{cleric.id}" in mill_ids
    assert not any(aid.startswith("spell-locate-object-open:ritual:") for aid in mill_ids)

    mill.do(f"spell-locate-object-open:slot:{cleric.id}")
    mill.do(f"spell-locate-object-pick:{cleric.id}:keys")
    assert is_locate_object_active(mill._resource_units()[cleric.id])
    assert "Key" in mill.log[-1]
    assert "Unexplored passage" in mill.log[-1] or "Miller's Room" in mill.log[-1]
    assert "via Unexplored passage toward Unexplored passage" not in mill.log[-1]

    # 2) Hollowbeck Crypt: sealed lead_box contains Potion of Healing & Silver Holy Symbol
    # Clear Vale so only the lead_box has magic_items — Locate Object MUST be blocked by lead!
    hb = WorldSession(ir=load_adventure("hollowbeck"), party=[cleric], rng=ScriptedRng([50] * 20))
    hb.cleared_encounters.add("encounter.vale")
    hb.location_id = "loc.crypt"
    hb.do(f"spell-locate-object-open:slot:{cleric.id}")
    hb.do(f"spell-locate-object-pick:{cleric.id}:magic_items")
    assert "No unobstructed object" in hb.log[-1]
    assert "lead" in hb.log[-1].lower()


def test_locate_animals_or_plants_beasts_flora_and_cleared_update():
    druid = _make_hero(
        "druid",
        name="Rowan",
        level=3,
        prepared=["locate_animals_or_plants", "augury", "cure_wounds", "entangle"],
    )
    mill = WorldSession(ir=load_adventure("drowned_mill"), party=[druid], rng=ScriptedRng([50] * 20))
    l2_before = mill._resource_units()[druid.id].spell_slots_2

    # Ritual finds scavenger dogs via discovery-safe unvisited label (no duplicate phrasing)
    mill.do(f"spell-locate-nature-open:ritual:{druid.id}")
    assert mill.to_state().world.utility_prompt is not None
    mill.do(f"spell-locate-nature-pick:ritual:{druid.id}:dogs")
    assert mill._resource_units()[druid.id].spell_slots_2 == l2_before
    assert "scavenger dogs" in mill.log[-1]
    assert "Unexplored passage" in mill.log[-1]
    assert "via " not in mill.log[-1]

    # Nonmagical wild plants report Mill flora
    mill.do(f"spell-locate-nature-open:slot:{druid.id}")
    mill.do(f"spell-locate-nature-pick:slot:{druid.id}:wild_plants")
    assert mill._resource_units()[druid.id].spell_slots_2 == l2_before - 1
    assert "river sedge" in mill.log[-1]

    # Clearing dogs updates Locate Animals or Plants truthfully
    mill.cleared_encounters.add("encounter.dogs")
    mill.do(f"spell-locate-nature-open:ritual:{druid.id}")
    mill.do(f"spell-locate-nature-pick:ritual:{druid.id}:dogs")
    assert "No living" in mill.log[-1]
