"""W4 Batch D — Social, Mind & Messaging (6 SRD 5.2 spells).

Canonical rules: Spell Descriptions (Animal Messenger p. 108, Detect Thoughts
p. 123, Enthrall p. 128, Illusory Script p. 142, Message pp. 148–149, Zone of
Truth p. 175), Spellcasting → Rituals (p. 104), and Wizard → Ritual Adept
(p. 78), rules/SRD_CC_v5.2.pdf; attribution in NOTICE.
"""

from __future__ import annotations

import random

from adventure.catalog import load_adventure
from adventure.world import WorldSession
from combat import apply_kind_stats
from game import GameSession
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
from srd.spell_access import SPELLS, eligible, recommended
from srd.w4_social import (
    ANIMAL_MESSENGER_COMBAT_REASON,
    DETECT_THOUGHTS_EMPTY_REASON,
    ENTHRALL_COMBAT_REASON,
    ILLUSORY_SCRIPT_COMBAT_REASON,
    MESSAGE_COMBAT_REASON,
    TEN_DAYS_ROUNDS,
    TEN_MINUTES_ROUNDS,
    TWENTY_FOUR_HOURS_ROUNDS,
    W4_BATCH_D_RITUALS,
    W4_BATCH_D_SPELLS,
    ZONE_OF_TRUTH_COMBAT_REASON,
    is_detect_thoughts_active,
    is_enthrall_active,
)
from srd.w4_utility import RITUAL_SPELLS
from srd.wave_b import NON_VERBAL_SPELLS


class _ScriptedRng(random.Random):
    """Deterministic RNG yielding scripted randint values in order."""

    def __init__(self, rolls: list[int] | None = None):
        super().__init__(0)
        self._rolls = list(rolls or [])

    def __deepcopy__(self, memo):
        return _ScriptedRng(list(self._rolls))

    def randint(self, a: int, b: int) -> int:
        if self._rolls:
            v = self._rolls.pop(0)
            return max(a, min(b, v))
        return a


def _make_record(
    char_id: str,
    name: str,
    class_id: str,
    *,
    level: int = 3,
    cantrips: list[str] | None = None,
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
    rec.id = char_id
    rec.class_level = level
    rec.spell_selection_level = level
    sel = rec.spell_selection or recommended(
        class_id,
        level,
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


def _world_with(
    slug: str,
    records: list[CharacterRecord],
    *,
    rng: random.Random | None = None,
) -> WorldSession:
    return WorldSession(load_adventure(slug), rng=rng or random.Random(29), party=records)


def _combat_unit(
    uid: str,
    name: str,
    kind: str,
    class_kit: str,
    x: int,
    y: int,
    *,
    controller: str = "player",
    granted: list[str] | None = None,
    slot1: int = 4,
    slot2: int = 2,
    intelligence: int | None = None,
) -> Unit:
    u = apply_kind_stats(
        Unit(
            id=uid,
            name=name,
            kind=kind,
            class_kit=class_kit,
            class_level=3,
            controller=controller,
            position=Vec3(x=x, y=y, z=0),
            facing="S",
        )
    )
    if granted is not None:
        u.granted_abilities = list(granted)
    if intelligence is not None:
        u.intelligence = intelligence
    u.spell_slots_1 = u.spell_slots_1_max = slot1
    u.spell_slots_2 = u.spell_slots_2_max = slot2
    u.free_hands = 2
    return u


def _bare_combat(units: list[Unit], *, seed: int = 11) -> GameSession:
    game = GameSession(rng=random.Random(seed))
    game.reset_arena(12, 12)
    game.deployment_pending = False
    game.show_deployment_zone = False
    game.deployment_zone = frozenset()
    game._pending = None
    game._playback_queue = []
    for u in units:
        game.units[u.id] = u
    game.initiative_order = []
    game.active_unit_id = None
    game.active_side = "player"
    game._refresh_area_projection()
    return game


def _actions_for(game: GameSession, unit_id: str) -> dict:
    st = game.apply(SelectAction(unit_id=unit_id))
    return {a.id: a for a in st.combat_actions}


def _drawer_map(world: WorldSession) -> dict:
    return {a.id: a for a in world.to_state().world.actions}


def _notes(world: WorldSession) -> list[str]:
    return list(world.log)


# ---------------------------------------------------------------------------
# 1. Catalog, Rituals, Components & Class Access
# ---------------------------------------------------------------------------


def test_batch_d_catalog_rituals_components_and_class_access():
    for sid in W4_BATCH_D_SPELLS:
        assert sid in ABILITIES, f"Missing {sid} from ABILITIES"
        assert ABILITIES[sid].disabled_reason is None
        assert ABILITIES[sid].icon == sid

    # SRD 5.2 Ritual tags: Illusory Script (p. 142) and Animal Messenger (p. 108) only.
    assert W4_BATCH_D_RITUALS == {"illusory_script", "animal_messenger"}
    assert W4_BATCH_D_RITUALS.issubset(RITUAL_SPELLS)
    assert "message" not in RITUAL_SPELLS
    assert "detect_thoughts" not in RITUAL_SPELLS
    assert "enthrall" not in RITUAL_SPELLS
    assert "zone_of_truth" not in RITUAL_SPELLS

    # Non-Verbal (S, M) & Costly-M (10 gp ink) components per SRD 5.2.
    assert "message" in NON_VERBAL_SPELLS
    assert "illusory_script" in NON_VERBAL_SPELLS
    assert "illusory_script" in COSTLY_OR_CONSUMED_M_SPELLS

    # SRD 5.2 class access verification.
    for cls_id in ("bard", "druid", "sorcerer", "wizard"):
        assert "message" in eligible(cls_id, 1, cantrip=True)
    for cls_id in ("bard", "wizard"):
        assert "illusory_script" in eligible(cls_id, 1)
    for cls_id in ("bard", "sorcerer", "wizard"):
        assert "detect_thoughts" in eligible(cls_id, 3)
    assert "enthrall" in eligible("bard", 3)
    assert "enthrall" not in eligible("wizard", 3)
    for cls_id in ("bard", "cleric"):
        assert "zone_of_truth" in eligible(cls_id, 3)
    assert "paladin" in SPELLS["zone_of_truth"]["classes"]
    for cls_id in ("bard", "druid"):
        assert "animal_messenger" in eligible(cls_id, 3)
    assert "ranger" in SPELLS["animal_messenger"]["classes"]


# ---------------------------------------------------------------------------
# 2. Combat: Detect Thoughts live + truthful disabled reasons for other 5
# ---------------------------------------------------------------------------


def test_batch_d_combat_detect_thoughts_and_disabled_reasons():
    bard = _combat_unit(
        "bard-1",
        "Lyra",
        "mage",
        "bard",
        5,
        5,
        granted=[
            "message",
            "illusory_script",
            "detect_thoughts",
            "enthrall",
            "zone_of_truth",
            "animal_messenger",
        ],
    )
    dog = _combat_unit(
        "dog-1",
        "Scavenger Dog",
        "scavenger_dog",
        "scavenger_dog",
        7,
        5,
        controller="ai",
        intelligence=3,
    )
    dog.creature_type = "beast"

    game = _bare_combat([bard, dog], seed=7)
    by_id = _actions_for(game, bard.id)

    assert not by_id["message"].enabled
    assert by_id["message"].reason == MESSAGE_COMBAT_REASON
    assert not by_id["illusory_script"].enabled
    assert by_id["illusory_script"].reason == ILLUSORY_SCRIPT_COMBAT_REASON
    assert not by_id["enthrall"].enabled
    assert by_id["enthrall"].reason == ENTHRALL_COMBAT_REASON
    assert not by_id["zone_of_truth"].enabled
    assert by_id["zone_of_truth"].reason == ZONE_OF_TRUTH_COMBAT_REASON
    assert not by_id["animal_messenger"].enabled
    assert by_id["animal_messenger"].reason == ANIMAL_MESSENGER_COMBAT_REASON

    # Only a mindless Beast within 30 ft -> Detect Thoughts truthfully disabled.
    assert not by_id["detect_thoughts"].enabled
    assert by_id["detect_thoughts"].reason == DETECT_THOUGHTS_EMPTY_REASON

    # Add an Invisible thinking Goblin and a visible wounded Bandit within 30 ft.
    goblin = _combat_unit(
        "gob-1", "Sneak Goblin", "goblin_spear", "goblin_spear", 8, 5, controller="ai", intelligence=10
    )
    goblin.conditions.append("invisible")
    bandit = _combat_unit(
        "bandit-1", "River Bandit", "bandit_short_sword", "bandit_short_sword", 6, 7, controller="ai", intelligence=10
    )
    bandit.hp = 5
    bandit.hp_max = 16
    game.units[goblin.id] = goblin
    game.units[bandit.id] = bandit

    by_id2 = _actions_for(game, bard.id)
    assert by_id2["detect_thoughts"].enabled

    slots_before = bard.spell_slots_2
    state3 = game.apply(CastAction(unit_id=bard.id, ability_id="detect_thoughts", target_id=bard.id))
    assert bard.spell_slots_2 == slots_before - 1
    assert is_detect_thoughts_active(bard)
    assert bard.concentrating_ability == "detect_thoughts"
    log_text = " ".join(e.text for e in state3.combat_log)
    assert "Unseen thinking creature 15 ft E at (8, 5)" in log_text
    assert "River Bandit" in log_text
    assert "wounded" in log_text


# ---------------------------------------------------------------------------
# 3. Exploration: Message (Cantrip, non-Verbal, sticky prompt, Cancel, Silence)
# ---------------------------------------------------------------------------


def test_message_sticky_prompt_cancel_send_and_silence_block():
    wiz = _make_record("wiz-1", "Alden", "wizard", level=3, cantrips=["message"], prepared=["detect_magic"])
    ally = _make_record("ftr-1", "Bram", "fighter", level=3)
    world = _world_with("drowned_mill", [wiz, ally])

    # Open Message prompt -> shows ally Bram and NPC Wren Halloway
    world.do(f"spell-message:prompt:{wiz.id}")
    prompt = world.to_state().world.utility_prompt
    assert prompt is not None
    labels = [o.label for o in prompt.options]
    assert any("Bram" in l for l in labels)
    assert any("Wren Halloway" in l for l in labels)

    # Zero-spend Cancel
    rounds_before = world.elapsed_rounds
    world.do("spell-prompt:cancel")
    assert world.to_state().world.utility_prompt is None
    assert world.elapsed_rounds == rounds_before

    # Send Message to Wren Halloway (2-step prompt)
    world.do(f"spell-message:prompt:{wiz.id}")
    world.do(f"spell-message-stage:{wiz.id}:npc:actor.wren")
    prompt2 = world.to_state().world.utility_prompt
    assert prompt2 is not None and "Wren Halloway" in prompt2.title
    world.do(f"spell-message-send:{wiz.id}:npc:actor.wren:reassure")
    assert world.to_state().world.utility_prompt is None
    assert world.elapsed_rounds == rounds_before + 1
    assert any("Message (non-Verbal, 120 ft) to Wren Halloway" in n for n in _notes(world))

    # Silence blocks Message per SRD 5.2 pp. 148–149
    world._resource_units()[wiz.id].conditions.append("silence")
    dm = _drawer_map(world)
    assert not dm[f"spell-message:prompt:{wiz.id}"].enabled
    assert "Silence" in (dm[f"spell-message:prompt:{wiz.id}"].reason or "")


# ---------------------------------------------------------------------------
# 4. Exploration: Illusory Script (10 gp = 100 sp Mill, Ritual Adept, Detect Magic, 10-day O(1))
# ---------------------------------------------------------------------------


def test_illusory_script_cost_ritual_adept_detect_magic_and_ten_day_persistence():
    # Wizard has illusory_script in spellbook (NOT prepared) -> Ritual Adept!
    wiz = _make_record(
        "wiz-1",
        "Alden",
        "wizard",
        level=3,
        prepared=["detect_magic"],
        spellbook=["detect_magic", "illusory_script"],
    )
    world = _world_with("drowned_mill", [wiz])

    # Short on funds (< 100 sp in Mill) -> truthfully disabled
    world.currency = 50
    dm = _drawer_map(world)
    rid = f"spell-illusory-script:prompt:ritual:{wiz.id}"
    assert rid in dm
    assert not dm[rid].enabled
    assert "100 sp (10 gp)" in (dm[rid].reason or "")

    # Fund party with 120 sp -> Ritual Adept enabled, spends 0 slots & 100 sp
    world.currency = 120
    slots_before = world._resource_units()[wiz.id].spell_slots_1
    world.do(rid)
    assert world.to_state().world.utility_prompt is not None
    world.do(f"spell-illusory-script-pick:ritual:{wiz.id}:cover_ledger")
    assert world.currency == 20
    assert world._resource_units()[wiz.id].spell_slots_1 == slots_before
    assert len(world.equipment_state.get("illusory_scripts", [])) == 1

    # Detect Magic reveals Illusion aura
    findings = world._w4_detect_magic_scan()
    assert any("Illusory Script (Illusion)" in f for f in findings)

    # Persists across a Long Rest (4,800 rounds) in O(1), expires at 10 days (144,000 rounds)
    world._elapse(4_800)
    assert len(world.equipment_state.get("illusory_scripts", [])) == 1
    world._elapse(TEN_DAYS_ROUNDS)
    assert len(world.equipment_state.get("illusory_scripts", [])) == 0


# ---------------------------------------------------------------------------
# 5. Exploration: Detect Thoughts (Sense + Lead Box + Read Surface + Probe Deeper WIS save)
# ---------------------------------------------------------------------------


def test_detect_thoughts_exploration_sense_read_probe_and_lead_box():
    bard = _make_record("bard-1", "Lyra", "bard", level=3, prepared=["detect_thoughts"])
    # Script WIS saves: first probe fails (roll 2), second probe succeeds (roll 19)
    world = _world_with("drowned_mill", [bard], rng=_ScriptedRng([2, 19]))

    # Sense Thoughts on Mill Floor: sees Wren + adjacent Undercroft bandits, NOT scavenger dogs
    world.do(f"spell-detect-thoughts:prompt:{bard.id}")
    prompt = world.to_state().world.utility_prompt
    assert prompt is not None
    assert any("Sense Thoughts" in o.label for o in prompt.options)
    assert any("Read Surface Thoughts: Wren Halloway" in o.label for o in prompt.options)
    notes_before = len(_notes(world))
    world.do(f"spell-detect-thoughts-pick:{bard.id}:sense:area")
    new_notes = _notes(world)[notes_before:]
    assert any("Wren Halloway" in n and "dogs" not in n.lower() for n in new_notes)

    # Read Surface Thoughts on Wren -> unlocks Probe Deeper -> fail reveals deep motive
    world.do(f"spell-detect-thoughts:dismiss:{bard.id}")
    world.do(f"spell-detect-thoughts:prompt:{bard.id}")
    world.do(f"spell-detect-thoughts-pick:{bard.id}:read:actor.wren")
    assert is_detect_thoughts_active(world._resource_units()[bard.id])
    probe_id = f"spell-detect-thoughts:probe:{bard.id}:actor.wren"
    assert probe_id in _drawer_map(world)

    world.do(probe_id)
    assert "fail" in _notes(world)[-1]
    assert "notices you probing" in _notes(world)[-1]
    assert is_detect_thoughts_active(world._resource_units()[bard.id])

    # Second probe: WIS save succeeds -> spell ends immediately!
    world.do(probe_id)
    assert "success" in _notes(world)[-1]
    assert "Detect Thoughts ends" in _notes(world)[-1]
    assert not is_detect_thoughts_active(world._resource_units()[bard.id])

    # Hollowbeck Crypt: unopened lead box blocks Detect Thoughts (SRD p. 123)
    hb = _world_with("hollowbeck", [_make_record("b2", "Lyra", "bard", level=3, prepared=["detect_thoughts"])])
    hb.location_id = "loc.crypt"
    hb.visited_locations.add("loc.crypt")
    hb_findings = hb._w4_sense_thoughts_scan()
    assert any("thin sheet of lead" in f for f in hb_findings)


# ---------------------------------------------------------------------------
# 6. Exploration: Enthrall (WIS save, -10 Perception -> Stealth/Sleight of Hand Advantage)
# ---------------------------------------------------------------------------


def test_enthrall_wis_save_and_stealth_sleight_of_hand_advantage():
    bard = _make_record("bard-1", "Lyra", "bard", level=3, prepared=["enthrall"])
    # Roll 2 so Wren fails WIS save, then stealth rolls (4, 17) -> Advantage picks 17!
    world = _world_with("drowned_mill", [bard], rng=_ScriptedRng([2, 4, 17, 5, 16]))

    # In empty room (Mill Loft), Enthrall is truthfully disabled
    world.location_id = "loc.loft"
    dm_empty = _drawer_map(world)
    assert not dm_empty[f"spell-enthrall:cast:{bard.id}"].enabled
    assert "No non-hostile listeners" in (dm_empty[f"spell-enthrall:cast:{bard.id}"].reason or "")

    # Back on Mill Floor with Wren Halloway -> cast Enthrall
    world.location_id = "loc.mill_floor"
    notes_before = len(_notes(world))
    world.do(f"spell-enthrall:cast:{bard.id}")
    assert is_enthrall_active(world._resource_units()[bard.id])
    assert world._w4_enthrall_active_here() is not None
    assert any("enthralled, -10 Perception" in n for n in _notes(world)[notes_before:])

    # Exploration Stealth and Sleight of Hand checks gain Advantage with explicit tag!
    stealth_res = world._roll_party_skill("stealth", dc=15)
    assert stealth_res.d20 == 17
    assert "Enthrall (-10 listener Perception): Advantage" in _notes(world)[-1]

    soh_res = world._roll_party_skill("sleight_of_hand", dc=15)
    assert soh_res.d20 == 16
    assert "Enthrall (-10 listener Perception): Advantage" in _notes(world)[-1]

    # Ending Enthrall clears the distraction immediately
    world.do(f"spell-enthrall:dismiss:{bard.id}")
    assert not is_enthrall_active(world._resource_units()[bard.id])
    assert world._w4_enthrall_active_here() is None


# ---------------------------------------------------------------------------
# 7. Exploration: Zone of Truth (CHA save disclosure, Insight Advantage, Enchantment aura)
# ---------------------------------------------------------------------------


def test_zone_of_truth_cha_save_disclosure_insight_advantage_and_aura():
    cleric = _make_record("clr-1", "Sera", "cleric", level=3, prepared=["zone_of_truth", "detect_magic"])
    # Tavern has 3 NPCs: Bettan (fail=2), Kellow (pass=19), Wat (fail=3); then Insight rolls (3, 18)
    world = _world_with("hollowbeck", [cleric], rng=_ScriptedRng([2, 19, 3, 3, 18]))
    world.location_id = "loc.tavern"
    world.visited_locations.add("loc.tavern")

    slots_before = world._resource_units()[cleric.id].spell_slots_2
    world.do(f"spell-zone-of-truth:cast:{cleric.id}")
    assert world._resource_units()[cleric.id].spell_slots_2 == slots_before - 1
    # No Concentration required (SRD p. 175)
    assert not world._resource_units()[cleric.id].concentrating_ability

    note = _notes(world)[-1]
    assert "Bettan Rus failed" in note
    assert "Odd Kellow succeeded" in note
    assert "Wat Gorney failed" in note

    # Radiates Enchantment to Detect Magic
    assert any("Zone of Truth (Enchantment)" in f for f in world._w4_detect_magic_scan())

    # Grants Advantage on Insight checks here
    insight = world._roll_party_skill("insight", dc=15)
    assert insight.d20 == 18
    assert "Zone of Truth: Advantage" in _notes(world)[-1]

    # Expires after 10 minutes (100 rounds)
    world._elapse(TEN_MINUTES_ROUNDS)
    assert world._w4_zone_of_truth_active_here() is None


# ---------------------------------------------------------------------------
# 8. Exploration: Animal Messenger (Ritual + upcast + CHA save + O(1) expiry)
# ---------------------------------------------------------------------------


def test_animal_messenger_ritual_upcast_cha_save_and_expiry():
    druid = _make_record("drd-1", "Rowan", "druid", level=3, prepared=["animal_messenger"])
    # First cast: songbird fails CHA save (roll 4); second cast (L3 upcast): fails (roll 5)
    world = _world_with("hollowbeck", [druid], rng=_ScriptedRng([4, 5]))
    world.visited_locations.add("loc.tavern")

    # Ritual cast: 0 slots, 100 rounds, 24 hr
    slots2_before = world._resource_units()[druid.id].spell_slots_2
    world.do(f"spell-animal-messenger:prompt:ritual:{druid.id}")
    prompt = world.to_state().world.utility_prompt
    assert prompt is not None
    assert any("The Kettle and Crow" in o.label for o in prompt.options)
    world.do(f"spell-animal-messenger-stage:ritual:{druid.id}:loc.tavern")
    world.do(f"spell-animal-messenger-send:ritual:{druid.id}:loc.tavern:send_aid")
    assert world._resource_units()[druid.id].spell_slots_2 == slots2_before
    messengers = world.equipment_state.get("animal_messengers", [])
    assert len(messengers) == 1
    assert messengers[0]["duration_hours"] == 24

    # Upcast with L3 slot (drain L2 slots so L3 slot is spent) -> 72 hr (24 + 48 per SRD p. 108)
    world._resource_units()[druid.id].spell_slots_2 = 0
    world._resource_units()[druid.id].spell_slots_3 = 1
    world._resource_units()[druid.id].spell_slots_3_max = 1
    world.do(f"spell-animal-messenger:prompt:slot:{druid.id}")
    world.do(f"spell-animal-messenger-stage:slot:{druid.id}:loc.tavern")
    world.do(f"spell-animal-messenger-send:slot:{druid.id}:loc.tavern:all_clear")
    assert world._resource_units()[druid.id].spell_slots_3 == 0
    messengers = world.equipment_state.get("animal_messengers", [])
    assert len(messengers) == 2
    assert messengers[1]["duration_hours"] == 72

    # O(1) elapse expires the 24-hr courier while keeping the 72-hr upcast courier active!
    world._elapse(TWENTY_FOUR_HOURS_ROUNDS)
    messengers_after = world.equipment_state.get("animal_messengers", [])
    assert len(messengers_after) == 1
    assert messengers_after[0]["duration_hours"] == 72
