"""W4 Batch C — Wards, Locks & Arcane Security (4 SRD 5.2 spells).

Canonical rules: Spell Descriptions (Alarm p. 107, Arcane Lock p. 110,
Arcanist's Magic Aura pp. 110–111, Magic Mouth p. 146), Knock (p. 143),
Spellcasting → Rituals (p. 104), and Wizard → Ritual Adept (p. 78),
rules/SRD_CC_v5.2.pdf; attribution in NOTICE.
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
    DecideAction,
    SelectAction,
    Unit,
    Vec3,
)
from srd.abilities import ABILITIES
from srd.character import finalize_character
from srd.components import COSTLY_OR_CONSUMED_M_SPELLS
from srd.hunter_devotion import sense as divine_sense
from srd.spell_access import eligible, recommended
from srd.status import protected_from
from srd.w4_divination import combat_evil_good_findings
from srd.w4_utility import RITUAL_SPELLS
from srd.w4_wards import (
    ALARM_COMBAT_REASON,
    ARCANE_LOCK_COMBAT_REASON,
    EIGHT_HOURS_ROUNDS,
    MAGIC_MOUTH_COMBAT_REASON,
    TWENTY_FOUR_HOURS_ROUNDS,
    W4_BATCH_C_RITUALS,
    W4_BATCH_C_SPELLS,
    effective_creature_type,
    is_magic_aura_active,
    masked_creature_type,
)


def _make_record(
    char_id: str,
    name: str,
    class_id: str,
    *,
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
    if prepared is not None:
        updates["prepared"] = prepared
    if spellbook is not None:
        updates["spellbook"] = spellbook
    if updates:
        sel = sel.model_copy(update=updates)
    rec.spell_selection = sel
    return rec


def _world_with(slug: str, records: list[CharacterRecord], *, seed: int = 23) -> WorldSession:
    return WorldSession(load_adventure(slug), rng=random.Random(seed), party=records)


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


# ---------------------------------------------------------------------------
# 1. Catalog, SRD 5.2 Ritual tags, Costly M components, Class eligibility
# ---------------------------------------------------------------------------


def test_batch_c_catalog_rituals_components_and_access():
    for sid in W4_BATCH_C_SPELLS:
        assert sid in ABILITIES
        ab = ABILITIES[sid]
        assert ab.disabled_reason is None
        assert ab.icon == sid
    assert W4_BATCH_C_RITUALS <= RITUAL_SPELLS
    assert "arcane_lock" not in RITUAL_SPELLS
    assert "arcanists_magic_aura" not in RITUAL_SPELLS
    assert {"arcane_lock", "magic_mouth"} <= COSTLY_OR_CONSUMED_M_SPELLS

    assert "alarm" in eligible("ranger", 1)
    assert "alarm" in eligible("wizard", 1)
    assert "arcane_lock" in eligible("wizard", 3)
    assert "arcanists_magic_aura" in eligible("wizard", 3)
    assert "magic_mouth" in eligible("bard", 3)
    assert "magic_mouth" in eligible("wizard", 3)


# ---------------------------------------------------------------------------
# 2. Alarm — Ritual Adept, Detect Magic Abjuration, Surprise protection, 8-hr expiry
# ---------------------------------------------------------------------------


def test_alarm_ritual_adept_detect_magic_surprise_protection_and_expiry():
    # Combat disabled truthfully (1-min casting time).
    wiz_u = _combat_unit("w1", "Eldon", "mage", "wizard", 2, 2, granted=["alarm"])
    g = _bare_combat([wiz_u])
    avail = _actions_for(g, "w1")
    assert not avail["alarm"].enabled
    assert avail["alarm"].reason == ALARM_COMBAT_REASON

    # Wizard with alarm only in spellbook (unprepared) -> Ritual Adept!
    wiz = _make_record(
        "hero-wiz",
        "Eldon",
        "wizard",
        prepared=["detect_magic"],
        spellbook=["detect_magic", "alarm"],
    )
    world = _world_with("drowned_mill", [wiz])
    actions = {a.id: a for a in world.to_state().world.actions}
    assert "spell-alarm:prompt:ritual:hero-wiz" in actions
    assert "Ritual Adept" in actions["spell-alarm:prompt:ritual:hero-wiz"].label

    # Two-step prompt + Cancel spends nothing.
    slots_before = world._resource_units()["hero-wiz"].spell_slots_1
    rounds_before = world.elapsed_rounds
    st = world.do("spell-alarm:prompt:ritual:hero-wiz")
    assert st.world.utility_prompt is not None
    assert len(st.world.utility_prompt.options) == 2
    world.do("spell-prompt:cancel")
    assert world.elapsed_rounds == rounds_before

    # Cast Mental Alarm via Ritual Adept (11 min = 110 rounds, 0 slots).
    world.do("spell-alarm:prompt:ritual:hero-wiz")
    world.do("spell-alarm-pick:ritual:hero-wiz:mental")
    assert world._resource_units()["hero-wiz"].spell_slots_1 == slots_before
    assert world.elapsed_rounds == rounds_before + 110
    assert world._w4_alarm_active_here()["mode"] == "mental"

    # Detect Magic senses the Abjuration Alarm ward.
    world.do("spell-detect-magic:slot:hero-wiz")
    assert any("Alarm (Abjuration)" in line for line in world.log[-3:])

    # Surprise protection when an encounter with surprised_unit_ids starts in the warded room.
    enc = world.ir.encounter("encounter.dogs").model_copy(
        update={"location": world.location_id, "surprised_unit_ids": ["hero-wiz"]}
    )
    world._start_combat(enc)
    assert "hero-wiz" not in world.game.surprised_unit_ids
    assert any("Surprised" in line for line in world.log[-4:])

    # Restore to explore, verify snapshot round-trip & 8-hour expiry.
    world.mode = "explore"
    snap = world.snapshot()
    reloaded = _world_with("drowned_mill", [wiz])
    reloaded._restore(snap)
    assert reloaded._w4_alarm_active_here() is not None
    reloaded._elapse(EIGHT_HOURS_ROUNDS + 1)
    assert reloaded._w4_alarm_active_here() is None


# ---------------------------------------------------------------------------
# 3. Arcane Lock — 25 gp / 250 sp cost, Detect Magic, Knock 10-min suppression
# ---------------------------------------------------------------------------


def test_arcane_lock_cost_persistence_detect_magic_and_knock_suppression():
    wiz_u = _combat_unit("w1", "Eldon", "mage", "wizard", 2, 2, granted=["arcane_lock"])
    g = _bare_combat([wiz_u])
    avail = _actions_for(g, "w1")
    assert not avail["arcane_lock"].enabled
    assert avail["arcane_lock"].reason == ARCANE_LOCK_COMBAT_REASON

    wiz = _make_record("hero-wiz", "Eldon", "wizard", prepared=["arcane_lock", "knock", "detect_magic"])
    world = _world_with("hollowbeck", [wiz])
    # Hollowbeck starts with 5 gp -> truthfully disabled (needs 25 gp).
    btn = next(a for a in world.to_state().world.actions if a.id == "spell-arcane-lock:prompt:hero-wiz")
    assert not btn.enabled
    assert "25 gp" in (btn.reason or "")

    # Give 30 gp -> open two-step prompt, Cancel spends nothing, then lock passage.
    world.currency = 30
    st = world.do("spell-arcane-lock:prompt:hero-wiz")
    assert st.world.utility_prompt is not None
    pick_id = st.world.utility_prompt.options[0].id
    world.do("spell-prompt:cancel")
    assert world.currency == 30

    world.do("spell-arcane-lock:prompt:hero-wiz")
    world.do(pick_id)
    assert world.currency == 5
    assert len(world._w4_arcane_locks_here()) == 1

    # Detect Magic senses Arcane Lock (Abjuration).
    world.do("spell-detect-magic:slot:hero-wiz")
    assert any("Arcane Lock (Abjuration)" in line for line in world.log[-3:])

    # Knock suppresses Arcane Lock for 10 minutes (100 rounds) with 300-ft knock!
    knock_btn = next(
        a for a in world.to_state().world.actions
        if a.id.startswith("spell-knock-arcane-lock:hero-wiz:")
    )
    assert knock_btn.enabled
    world.do(knock_btn.id)
    lock_row = world._w4_arcane_locks_here()[0][1]
    assert lock_row["suppressed_until"] == world.elapsed_rounds + 100
    assert any("suppressing the Arcane Lock" in line for line in world.log[-2:])

    # Persists through Long Rest & Mill silver pricing (250 sp = 25 gp).
    rest_id = next(a.id for a in world.to_state().world.actions if "long rest" in a.label.lower())
    world.do(rest_id)
    assert len(world._w4_arcane_locks_here()) == 1

    mill = _world_with("drowned_mill", [wiz])
    mill.currency = 249
    mbtn = next(a for a in mill.to_state().world.actions if a.id == "spell-arcane-lock:prompt:hero-wiz")
    assert not mbtn.enabled and "250 sp" in (mbtn.reason or "")


# ---------------------------------------------------------------------------
# 4. Arcanist's Magic Aura — Combat & Exploration Mask + Object False Aura
# ---------------------------------------------------------------------------


def test_arcanists_magic_aura_combat_mask_blocks_hold_person_and_registers_to_divination():
    wiz = _combat_unit("w1", "Eldon", "mage", "wizard", 2, 2, granted=["arcanists_magic_aura"])
    ally = _combat_unit("f1", "Bram", "fighter", "fighter", 3, 2, granted=[])
    cleric = _combat_unit("c1", "Sera", "cleric", "cleric", 2, 3, granted=["detect_evil_and_good", "hold_person"])
    enemy_caster = _combat_unit("e1", "Cultist", "mage", "wizard", 5, 2, controller="ai", granted=["hold_person", "charm_person"])
    game = _bare_combat([wiz, ally, cleric, enemy_caster])

    # Before Mask: Bram is Humanoid -> Hold Person can target him; Detect Evil & Good ignores him.
    assert effective_creature_type(ally) == "humanoid"
    assert not combat_evil_good_findings(game, cleric)

    # Eldon casts Arcanist's Magic Aura on Bram -> chooses Fey mask!
    game.apply(SelectAction(unit_id="w1"))
    st = game.apply(CastAction(unit_id="w1", ability_id="arcanists_magic_aura", target_id="f1"))
    assert st.pending_decision is not None
    opt_ids = {o.id for o in st.pending_decision.options}
    assert "fey" in opt_ids and "humanoid" not in opt_ids  # SRD p. 111: other than actual type!
    game.apply(DecideAction(decision_id=st.pending_decision.id, option_id="fey"))

    masked_ally = game.units["f1"]
    assert is_magic_aura_active(masked_ally)
    assert masked_creature_type(masked_ally) == "fey"
    assert effective_creature_type(masked_ally) == "fey"
    eff = next(e for e in masked_ally.status_sources if e["spell"] == "arcanists_magic_aura")
    assert eff["rounds"] == TWENTY_FOUR_HOURS_ROUNDS

    # Now Detect Evil and Good senses Bram as Fey, and Protection from Evil & Good treats him as Fey!
    findings = combat_evil_good_findings(game, game.units["c1"])
    assert any("Fey (Bram)" in f for f in findings)
    game.units["e1"].conditions.append("protection_from_evil_and_good")
    assert protected_from(game.units["e1"], masked_ally)

    # Hold Person cannot target Fey-masked Bram!
    from srd.abilities import legal_targets
    hp_targets = legal_targets(game.units["e1"], ABILITIES["hold_person"], list(game.units.values()))
    assert all(t.id != "f1" for t in hp_targets)

    # Masking as Undead registers to Divine Sense too!
    masked_ally.status_sources[0]["masked_type"] = "undead"
    game.units["c1"].timed_conditions["divine_sense"] = 100
    assert any(u.id == "f1" for u in divine_sense(game.units["c1"], list(game.units.values())))


def test_arcanists_magic_aura_exploration_false_aura_and_mask_persistence():
    wiz = _make_record(
        "hero-wiz",
        "Eldon",
        "wizard",
        prepared=["arcanists_magic_aura", "detect_magic", "identify"],
    )
    world = _world_with("hollowbeck", [wiz])
    # Give Eldon a Potion of Healing (Abjuration) and Crypt Key (nonmagical) in shared inventory.
    world.inventory["item.potion_healing"] = 1
    world.inventory["item.crypt_key"] = 1
    world.item_names["item.potion_healing"] = "Potion of Healing"
    world.item_names["item.crypt_key"] = "Crypt Key"

    # 1) Hide Potion of Healing's aura (False Aura -> nonmagical).
    st = world.do("spell-magic-aura:prompt:hero-wiz")
    assert st.world.utility_prompt is not None
    world.do("spell-magic-aura-stage:hero-wiz:false_aura:item.potion_healing")
    world.do("spell-magic-aura-apply:hero-wiz:false_aura:item.potion_healing:nonmagical")

    # 2) Forge a Necromancy aura on mundane Crypt Key.
    world.do("spell-magic-aura:prompt:hero-wiz")
    world.do("spell-magic-aura-stage:hero-wiz:false_aura:item.crypt_key")
    world.do("spell-magic-aura-apply:hero-wiz:false_aura:item.crypt_key:necromancy")

    # Live Detect Magic hides Potion of Healing and reports Crypt Key (Necromancy)!
    world.do("spell-detect-magic:slot:hero-wiz")
    last_dm = world.log[-1]
    assert "Potion of Healing" not in last_dm
    assert "Crypt Key (Necromancy)" in last_dm

    # Live Identify also respects False Aura!
    assert "nonmagical" in world._w4_identify_target("item", "item.potion_healing").lower()
    assert "Necromancy" in world._w4_identify_target("item", "item.crypt_key")

    # Persists through Long Rest (4800 rounds < 14400 rounds) and WorldSnapshot.
    rest_id = next(a.id for a in world.to_state().world.actions if "long rest" in a.label.lower())
    world.do(rest_id)
    assert world._w4_false_aura_for("item.crypt_key") == "necromancy"
    snap = world.snapshot()
    reloaded = _world_with("hollowbeck", [wiz])
    reloaded._restore(snap)
    assert reloaded._w4_false_aura_for("item.crypt_key") == "necromancy"


# ---------------------------------------------------------------------------
# 5. Magic Mouth — 10 gp / 100 sp jade dust, Ritual Adept, One-time vs Repeating triggers
# ---------------------------------------------------------------------------


def test_magic_mouth_ritual_adept_cost_detect_magic_and_reentry_triggers():
    wiz_u = _combat_unit("w1", "Eldon", "mage", "wizard", 2, 2, granted=["magic_mouth"])
    g = _bare_combat([wiz_u])
    avail = _actions_for(g, "w1")
    assert not avail["magic_mouth"].enabled
    assert avail["magic_mouth"].reason == MAGIC_MOUTH_COMBAT_REASON

    wiz = _make_record(
        "hero-wiz",
        "Eldon",
        "wizard",
        prepared=["detect_magic"],
        spellbook=["detect_magic", "magic_mouth"],
    )
    world = _world_with("hollowbeck", [wiz])
    # Starts at 5 gp -> truthfully disabled (needs 10 gp jade dust).
    btn = next(a for a in world.to_state().world.actions if a.id == "spell-magic-mouth:prompt:ritual:hero-wiz")
    assert not btn.enabled
    assert "10 gp" in (btn.reason or "")
    assert "Ritual Adept" in btn.label

    # Give 25 gp -> plant a One-time Magic Mouth and a Repeating Magic Mouth in Tavern via Ritual Adept (0 slots).
    world.currency = 25
    l2_before = world._resource_units()["hero-wiz"].spell_slots_2
    world.do("spell-magic-mouth:prompt:ritual:hero-wiz")
    world.do("spell-magic-mouth-pick:ritual:hero-wiz:intruder_alert:once")
    world.do("spell-magic-mouth:prompt:ritual:hero-wiz")
    world.do("spell-magic-mouth-pick:ritual:hero-wiz:rendezvous_note:repeat")
    assert world.currency == 5
    assert world._resource_units()["hero-wiz"].spell_slots_2 == l2_before

    # Detect Magic senses Magic Mouth (Illusion).
    world.do("spell-detect-magic:slot:hero-wiz")
    assert any("Magic Mouth (Illusion)" in line for line in world.log[-3:])

    # Leave Tavern -> re-enter Tavern: BOTH fire; One-time ends, Repeating stays armed!
    world._travel("loc.street")
    world._travel("loc.tavern")
    recent = " ".join(world.log[-5:])
    assert "Halt! Intruders" in recent and "One-time ward ends" in recent
    assert "We swept ahead" in recent and "Repeating ward stays armed" in recent
    assert len(world.equipment_state["magic_mouths"]["loc.tavern"]) == 1

    # Second re-entry: ONLY the Repeating Magic Mouth speaks again!
    world._travel("loc.street")
    world._travel("loc.tavern")
    recent2 = " ".join(world.log[-4:])
    assert "Halt! Intruders" not in recent2
    assert "We swept ahead" in recent2
