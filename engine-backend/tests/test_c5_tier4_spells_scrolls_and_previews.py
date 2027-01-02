"""Tests for all 15 Level 7-9 spells, L7-L9 Spell Scrolls (+ Thief Use Magic Device),
P9 hover previews, and the ?check=c5_tier4 Level-20 showcase arena.

All mechanics grounded in Spell Descriptions, Spell Scrolls (pp. 103, 241-242), and Rogue Thief
(p. 64), rules/SRD_CC_v5.2.pdf; see NOTICE.
"""
from __future__ import annotations

import random
import pytest

from adventure.progression import apply_class_level
from adventure.resources import recover
from combat_preview import ability_target_preview
from game import GameSession
from models import ArmAction, CastAction, DecideAction, SettleCombatAction, Vec3
from srd.abilities import ABILITIES
from srd.c5_scrolls import (
    SCRIBE_COSTS,
    max_attunement_slots,
    scroll_cast_eligibility,
    scroll_stats,
    set_unit_scrolls,
)
from srd.c5_tier4 import TIER4_ICON_IDS, sync_tier4_traits


def _l20_wizard_session(seed: int = 7) -> GameSession:
    s = GameSession(rng=random.Random(seed))
    s.place_ability_demo("c5_tier4")
    return s


def _settle(s: GameSession) -> None:
    while s._pending is not None:
        s.apply(SettleCombatAction(playback_id=s._pending.id))
    s._spell_slot_turn.reset()
    for u in s.units.values():
        u.leveled_spell_this_turn = False


def test_all_15_l7_l9_spells_registered_and_have_bespoke_icons():
    """All 15 Tier-4 spells exist in ABILITIES with their own dedicated icons."""
    expected_spells = {
        "finger_of_death": 7,
        "forcecage": 7,
        "etherealness": 7,
        "fire_storm": 7,
        "power_word_stun": 8,
        "dominate_monster": 8,
        "befuddlement": 8,
        "sunburst": 8,
        "power_word_heal": 9,
        "power_word_kill": 9,
        "wish": 9,
        "weird": 9,
        "foresight": 9,
        "meteor_swarm": 9,
        "mass_heal": 9,
    }
    for sid, rank in expected_spells.items():
        ab = ABILITIES[sid]
        assert ab.slot_level == rank
        assert ab.icon == sid
        assert sid in TIER4_ICON_IDS


def test_live_cast_l7_l9_spells_in_game_session():
    """Resolve representative L7, L8, and L9 spells end-to-end through GameSession."""
    s = _l20_wizard_session(seed=11)
    mage = s.units["mage-1"]
    enemies = [u for u in s.units.values() if u.controller == "ai"]
    e0, e1, e2, e3 = enemies[0], enemies[1], enemies[2], enemies[3]

    # 1. L7 Finger of Death
    before0 = e0.hp
    s.apply(CastAction(unit_id=mage.id, ability_id="finger_of_death", target_id=e0.id, slot_level=7))
    _settle(s)
    assert e0.hp < before0
    assert mage.spell_slots_7 == 1

    # 2. L7 Forcecage creates persistent force area & cages occupant
    mage.action_available = True
    mage.leveled_spell_this_turn = False
    s._spell_slot_turn.reset()
    s.apply(CastAction(unit_id=mage.id, ability_id="forcecage", target={"x": e3.position.x, "y": e3.position.y}, slot_level=7))
    st_fc = s.apply(CastAction(unit_id=mage.id, ability_id="forcecage", confirm=True))
    dec = st_fc.pending_decision or s.pending_decision
    if dec is not None:
        cage_opt = next((o for o in dec.options if o.id == "cage"), dec.options[0])
        s.apply(DecideAction(decision_id=dec.id, option_id=cage_opt.id))
    _settle(s)
    mage = s.units["mage-1"]
    e0, e1, e2, e3 = s.units[e0.id], s.units[e1.id], s.units[e2.id], s.units[e3.id]
    assert any(a.ability_id == "forcecage" for a in mage.area_effects)
    assert mage.spell_slots_7 == 0

    # 3. L8 Power Word Stun (<=150 HP auto-stuns!)
    mage.action_available = True
    mage.leveled_spell_this_turn = False
    s._spell_slot_turn.reset()
    assert e2.hp <= 150
    s.apply(CastAction(unit_id=mage.id, ability_id="power_word_stun", target_id=e2.id, slot_level=8))
    _settle(s)
    assert "stunned" in e2.conditions
    assert mage.spell_slots_8 == 0

    # 4. L9 Meteor Swarm blasts area & spends L9 slot
    mage.action_available = True
    mage.leveled_spell_this_turn = False
    s._spell_slot_turn.reset()
    before_e0 = e0.hp
    s.apply(CastAction(unit_id=mage.id, ability_id="meteor_swarm", target={"x": e0.position.x, "y": e0.position.y}, slot_level=9))
    st_ms = s.apply(CastAction(unit_id=mage.id, ability_id="meteor_swarm", confirm=True))
    while (dec_ms := st_ms.pending_decision or s.pending_decision) is not None:
        st_ms = s.apply(DecideAction(decision_id=dec_ms.id, option_id=dec_ms.options[0].id))
    _settle(s)
    mage = s.units["mage-1"]
    e0, e1, e2, e3 = s.units[e0.id], s.units[e1.id], s.units[e2.id], s.units[e3.id]
    assert e0.hp < before_e0
    assert mage.spell_slots_9 == 0

    # 5. L9 Power Word Kill (<=100 HP instant slay!) via Bard
    bard = s.units["cleric-1"]
    s._focus_hero(bard.id)
    assert e1.hp <= 100
    s.apply(CastAction(unit_id=bard.id, ability_id="power_word_kill", target_id=e1.id, slot_level=9))
    if s.armed_action_id == "power_word_kill":
        s.apply(CastAction(unit_id=bard.id, ability_id="power_word_kill", confirm=True))
    _settle(s)
    assert e1.hp == 0

    # 6. L9 Power Word Heal & Mass Heal restore wounded Paladin
    pal = s.units["fighter-1"]
    pal.hp = 10
    bard.action_available = True
    bard.leveled_spell_this_turn = False
    s._spell_slot_turn.reset()
    bard.spell_slots_9 = 1
    s.apply(CastAction(unit_id=bard.id, ability_id="power_word_heal", target_id=pal.id, slot_level=9))
    if s.armed_action_id == "power_word_heal":
        s.apply(CastAction(unit_id=bard.id, ability_id="power_word_heal", confirm=True))
    _settle(s)
    assert pal.hp == pal.hp_max

    pal.hp = 20
    bard.action_available = True
    bard.leveled_spell_this_turn = False
    s._spell_slot_turn.reset()
    bard.spell_slots_9 = 1
    st_mh = s.apply(CastAction(unit_id=bard.id, ability_id="mass_heal", slot_level=9))
    if s.armed_action_id == "mass_heal":
        st_mh = s.apply(CastAction(unit_id=bard.id, ability_id="mass_heal", target={"x": pal.position.x, "y": pal.position.y}, slot_level=9))
        if s.armed_action_id == "mass_heal" and s._pending is None:
            st_mh = s.apply(CastAction(unit_id=bard.id, ability_id="mass_heal", confirm=True))
    while (dec_mh := st_mh.pending_decision or s.pending_decision) is not None:
        st_mh = s.apply(DecideAction(decision_id=dec_mh.id, option_id=dec_mh.options[0].id))
    _settle(s)
    pal = s.units["fighter-1"]
    assert pal.hp == pal.hp_max

    # 7. L8 Sunburst, L8 Befuddlement, L8 Dominate Monster, L9 Weird, L7 Etherealness, L7 Fire Storm, L9 Wish
    mage = s.units["mage-1"]
    e0, e3 = s.units[e0.id], s.units[e3.id]
    mage.action_available = True
    mage.leveled_spell_this_turn = False
    s._spell_slot_turn.reset()
    mage.spell_slots_7 = 2
    mage.spell_slots_8 = 3
    mage.spell_slots_9 = 3
    mage.granted_abilities = list(dict.fromkeys([*mage.granted_abilities, "fire_storm", "befuddlement", "dominate_monster", "weird"]))
    s._focus_hero(mage.id)

    s.apply(CastAction(unit_id=mage.id, ability_id="etherealness", slot_level=7))
    if s.armed_action_id == "etherealness":
        s.apply(CastAction(unit_id=mage.id, ability_id="etherealness", confirm=True))
    _settle(s)
    mage = s.units["mage-1"]
    assert "ethereal" in mage.conditions or "etherealness" in mage.conditions
    # Dismiss Etherealness to return to the Material Plane for subsequent attacks
    mage.action_available = True
    s.apply(CastAction(unit_id=mage.id, ability_id="end_etherealness"))
    _settle(s)
    mage = s.units["mage-1"]
    assert "etherealness" not in mage.conditions

    mage = s.units["mage-1"]
    mage.action_available = True
    mage.leveled_spell_this_turn = False
    s._spell_slot_turn.reset()
    e0 = s.units[e0.id]
    e0.dead = False
    e0.hp = e0.hp_max = 180
    s.apply(CastAction(unit_id=mage.id, ability_id="fire_storm", target={"x": e0.position.x, "y": e0.position.y}, slot_level=7))
    st_fs = s.apply(CastAction(unit_id=mage.id, ability_id="fire_storm", confirm=True))
    while (dec := st_fs.pending_decision or s.pending_decision) is not None:
        st_fs = s.apply(DecideAction(decision_id=dec.id, option_id=dec.options[0].id))
    _settle(s)
    mage, e0, e3 = s.units["mage-1"], s.units[e0.id], s.units[e3.id]
    assert e0.hp < 180

    mage.action_available = True
    mage.leveled_spell_this_turn = False
    s._spell_slot_turn.reset()
    e3.dead = False
    e3.hp = e3.hp_max = 180
    s.apply(CastAction(unit_id=mage.id, ability_id="sunburst", target={"x": e3.position.x, "y": e3.position.y}, slot_level=8))
    st_sb = s.apply(CastAction(unit_id=mage.id, ability_id="sunburst", confirm=True))
    while (dec := st_sb.pending_decision or s.pending_decision) is not None:
        st_sb = s.apply(DecideAction(decision_id=dec.id, option_id=dec.options[0].id))
    _settle(s)
    mage, e3 = s.units["mage-1"], s.units[e3.id]
    assert e3.hp < 180
    # Clear any self-blinding from casting a 60-ft Sunburst within 30 ft so caster can see targets for targeted spells.
    from srd.status import remove_status
    remove_status(mage, spell="sunburst")
    remove_status(mage, spell="sunburst_blind")
    mage.spell_modifiers.pop("sunburst_blind", None)
    mage.conditions = [c for c in mage.conditions if c not in {"blinded", "sunburst_blind"}]
    mage.timed_conditions.pop("blinded", None)
    mage.timed_conditions.pop("sunburst_blind", None)
    mage.managed_conditions = [c for c in mage.managed_conditions if c not in {"blinded", "sunburst_blind"}]

    mage.action_available = True
    mage.leveled_spell_this_turn = False
    s._spell_slot_turn.reset()
    e3.dead = False
    e3.hp = e3.hp_max = 180
    before_bef = e3.hp
    st_bf = s.apply(CastAction(unit_id=mage.id, ability_id="befuddlement", target_id=e3.id, slot_level=8))
    while (dec := st_bf.pending_decision or s.pending_decision) is not None:
        st_bf = s.apply(DecideAction(decision_id=dec.id, option_id=dec.options[0].id))
    _settle(s)
    mage, e3 = s.units["mage-1"], s.units[e3.id]
    assert e3.hp < before_bef

    mage.action_available = True
    mage.leveled_spell_this_turn = False
    s._spell_slot_turn.reset()
    e0 = s.units[e0.id]
    e0.dead = False
    e0.conditions = []
    e0.hp = e0.hp_max = 180
    st_dm = s.apply(CastAction(unit_id=mage.id, ability_id="dominate_monster", target_id=e0.id, slot_level=8))
    while (dec := st_dm.pending_decision or s.pending_decision) is not None:
        st_dm = s.apply(DecideAction(decision_id=dec.id, option_id=dec.options[0].id))
    _settle(s)

    mage, e0 = s.units["mage-1"], s.units[e0.id]
    mage.action_available = True
    mage.leveled_spell_this_turn = False
    s._spell_slot_turn.reset()
    s.apply(CastAction(unit_id=mage.id, ability_id="weird", target={"x": e0.position.x, "y": e0.position.y}, slot_level=9))
    st_wd = s.apply(CastAction(unit_id=mage.id, ability_id="weird", confirm=True))
    while (dec := st_wd.pending_decision or s.pending_decision) is not None:
        st_wd = s.apply(DecideAction(decision_id=dec.id, option_id=dec.options[0].id))
    _settle(s)

    mage, pal = s.units["mage-1"], s.units["fighter-1"]
    mage.action_available = True
    mage.leveled_spell_this_turn = False
    s._spell_slot_turn.reset()
    pal.hp = 1
    st_w = s.apply(CastAction(unit_id=mage.id, ability_id="wish", slot_level=9))
    if s.armed_action_id == "wish":
        st_w = s.apply(CastAction(unit_id=mage.id, ability_id="wish", confirm=True))
    while (dec := st_w.pending_decision or s.pending_decision) is not None:
        opt = next((o for o in dec.options if o.id in {"lvl_6", "heal", pal.id} or "heal" in o.id or "restore" in o.id), dec.options[0])
        st_w = s.apply(DecideAction(decision_id=dec.id, option_id=opt.id))
    _settle(s)


def test_l7_l9_spell_scrolls_srd_costs_dcs_and_thief_use_magic_device():
    """SRD 5.2 pp. 103, 241-242 Spell Scrolls L7-L9 & Rogue Thief L13 Use Magic Device (p. 64)."""
    assert SCRIBE_COSTS[7] == (50, 12500)
    assert SCRIBE_COSTS[8] == (60, 15000)
    assert SCRIBE_COSTS[9] == (120, 50000)
    assert scroll_stats("finger_of_death")[2:] == (18, 10)
    assert scroll_stats("sunburst")[2:] == (18, 10)
    assert scroll_stats("power_word_kill")[2:] == (19, 11)

    s = _l20_wizard_session()
    mage = s.units["mage-1"]
    assert scroll_cast_eligibility(mage, "power_word_kill") == (True, None, False)
    ok_fs, reason_fs, _ = scroll_cast_eligibility(mage, "fire_storm")
    assert ok_fs is False and reason_fs

    # Rogue Thief L13 Use Magic Device: 4 attunement slots & can cast ANY scroll via INT!
    rog = s.units["rogue-1"]
    rog.class_kit, rog.subclass = "rogue", "thief"
    apply_class_level(rog, 13)
    assert max_attunement_slots(rog) == 4
    # Cantrip / L1 scroll automatic; L9 scroll requires INT (Arcana) check
    assert scroll_cast_eligibility(rog, "fire_bolt") == (True, None, False)
    assert scroll_cast_eligibility(rog, "cure_wounds") == (True, None, False)
    assert scroll_cast_eligibility(rog, "mass_heal") == (True, None, True)


def test_p9_hover_previews_tier4_spells_overchannel_and_foe_slayer():
    """P9 hover preview reflects L7-L9 spells, Overchannel MAX, and Tier-4 damage bounds."""
    s = _l20_wizard_session()
    mage = s.units["mage-1"]
    enemy = next(u for u in s.units.values() if u.controller == "ai")

    from srd.c5_slots import paid_definition
    from srd.c5_tier4 import update_tier4_meta
    p_fod = ability_target_preview(s, mage, paid_definition(ABILITIES["finger_of_death"], 7), enemy)
    assert p_fod is not None and (p_fod.save_ability or "").upper() == "CON"
    assert "7d8+30" in (p_fod.damage_formula or "")

    p_pwk = ability_target_preview(s, mage, paid_definition(ABILITIES["power_word_kill"], 9), enemy)
    assert p_pwk is not None

    # Evoker Overchannel arms MAX damage preview on Fireball
    update_tier4_meta(mage, overchannel_armed=True)
    p_oc = ability_target_preview(s, mage, paid_definition(ABILITIES["fireball"], 3), enemy)
    assert p_oc is not None and "MAX" in (p_oc.damage_formula or "")


def test_c5_tier4_showcase_arena_boots_with_l7_l9_slot_choices():
    """?check=c5_tier4 showcases L20 heroes with L7-L9 slots, Mystic Arcanum, and scrolls."""
    s = _l20_wizard_session()
    st = s.to_state()
    assert st.selected_unit_id == "mage-1"
    spell_levels = {a.spell_level for a in st.combat_actions if a.spell_level is not None}
    assert {7, 8, 9} <= spell_levels

    st_fb = s.apply(ArmAction(unit_id="mage-1", action_id="fireball"))
    assert st_fb.cast_slot_choices == [3, 4, 5, 6, 7, 8, 9]
    st_fod = s.apply(ArmAction(unit_id="mage-1", action_id="finger_of_death"))
    assert st_fod.cast_slot_choices == [7, 8, 9]
