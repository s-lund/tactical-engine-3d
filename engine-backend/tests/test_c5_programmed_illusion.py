"""Spell Descriptions -> Programmed Illusion, rules/SRD_CC_v5.2.pdf p. 156."""
import pytest
from l4_closeout_support import FixedRandom, cast, drain, enter_fight, learned_world, restore, save, start_turn
from models import CastAction, DecideAction
from srd.spells_l4_l6.programmed_illusion import DISPEL, SPELL_ID, STUDY, phase


def test_journey():
    w, c, a = learned_world("wizard", SPELL_ID, 11, 11)
    key = f"spell-w5:{SPELL_ID}:{c}:"
    w.currency = 249
    with pytest.raises(ValueError):
        w.do(key + "buy")
    assert w._resource_units()[c].spell_slots_6 == 1
    w.currency = 250
    w.do(key + "buy")
    with pytest.raises(ValueError):
        w.do(key + "cast:forged:clap")
    w.do(key + "cast:bell:clap")
    assert not w.currency and not w._resource_units()[c].spell_slots_6
    def image():
        return w._resource_units()[c].spell_modifiers[SPELL_ID][w.location_id]
    assert phase(image(), w.elapsed_rounds) == "ready"
    w.do(key + "cue:" + c)
    w = restore(*save(w))
    assert phase(image(), w.elapsed_rounds) == "playing" and image()["script"] == "bell"
    w.do(f"spell-w5:{SPELL_ID}:{a}:touch:{c}")
    assert image()["seen"] == [a]
    w.rng = FixedRandom(20)
    w.do(key + "study:" + c)
    assert c in image()["seen"]
    w._elapse(7)
    w = restore(*save(w))
    assert phase(image(), w.elapsed_rounds) == "dormant"
    with pytest.raises(ValueError):
        w.do(key + "cue:" + c)
    w._elapse(100)
    w.do(key + "cue:" + c)
    u = w._resource_units()[c]
    if "dispel_magic" not in u.granted_abilities:
        u.granted_abilities.append("dispel_magic")
    w.rng = FixedRandom(20)
    w.do(key + "dispel:" + c + ":3")
    assert w.location_id not in u.spell_modifiers[SPELL_ID]


def test_battle():
    w, c, a = learned_world("bard", SPELL_ID, 11, 11)
    w.currency = 250
    w.do(f"spell-w5:{SPELL_ID}:{c}:buy")
    enter_fight(w, c)
    cast(w, c, SPELL_ID, 6)
    u = w.game.units[c]
    image = u.spell_modifiers[SPELL_ID][w.location_id]
    assert image["start"] is None
    w.game._c5_l4_l6_on_unit_moved(u)
    assert c in image["seen"]


def staged_fight():
    """A wizard's image waits in a fight, cast on an earlier turn, with Dispel Magic ready."""
    w, c, a = learned_world("wizard", SPELL_ID, 11, 11)
    w.currency = 250
    w.do(f"spell-w5:{SPELL_ID}:{c}:buy")
    enter_fight(w, c)
    cast(w, c, SPELL_ID, 6)
    for uid in (c, a):
        unit = w.game.units[uid]
        if "dispel_magic" not in unit.granted_abilities:
            unit.granted_abilities.append("dispel_magic")
    w.game._spell_slot_turn.reset()
    start_turn(w, c)
    return w, c, a


def here(w, c):
    return w.game.units[c].spell_modifiers[SPELL_ID].get(w.location_id)


def controls(w):
    return {row.id: row for row in w.to_state().combat_actions}


def use(w, c, ability_id, *answers, **fields):
    state = w.apply(CastAction(unit_id=c, ability_id=ability_id, confirm=True, **fields))
    for answer in answers:
        assert answer == "skip" or answer in {o.id for o in state.pending_decision.options}
        state = w.apply(DecideAction(decision_id=state.pending_decision.id, option_id=answer))
    return drain(w, state)[0]


def test_combat_dispel_control_stops_future_activations():
    w, c, a = staged_fight()
    slots = w.game.units[c].spell_slots_3
    assert controls(w)[DISPEL].enabled
    use(w, c, DISPEL, "skip")
    assert here(w, c) and w.game.units[c].action_available and w.game.units[c].spell_slots_3 == slots
    w.game.rng = FixedRandom(20)
    use(w, c, DISPEL, "3")
    unit = w.game.units[c]
    assert here(w, c) is None and not unit.action_available and unit.spell_slots_3 == slots - 1
    logged = len(w.game.combat_log)
    w.game._c5_l4_l6_on_unit_moved(unit)
    assert len(w.game.combat_log) == logged and DISPEL not in controls(w)


def test_combat_dispel_check_can_fail_and_a_high_slot_cannot():
    w, c, a = staged_fight()
    w.game.rng = FixedRandom(1)
    use(w, c, DISPEL, "3")
    assert here(w, c)
    w.game._spell_slot_turn.reset()
    start_turn(w, c).spell_slots_6 = 1
    use(w, c, DISPEL, "6")
    assert here(w, c) is None


def test_combat_dispel_magic_on_the_owner_asks_first():
    w, c, a = staged_fight()
    slots = w.game.units[c].spell_slots_3
    use(w, c, "dispel_magic", "skip", target_id=c, slot_level=3)
    assert here(w, c) and w.game.units[c].spell_slots_3 == slots and w.game.units[c].action_available
    w.game.rng = FixedRandom(20)
    use(w, c, "dispel_magic", "image", target_id=c, slot_level=3)
    assert here(w, c) is None and w.game.units[c].spell_slots_3 == slots - 1


def test_combat_dispel_on_the_creature_leaves_the_image():
    w, c, a = staged_fight()
    w.game.units[c].concentrating_ability = "haste"
    use(w, c, "dispel_magic", "creature", target_id=c, slot_level=3)
    assert here(w, c) and not w.game.units[c].concentrating_ability


def test_combat_dispel_needs_range_and_a_free_slot_this_turn():
    w, c, a = staged_fight()
    image = here(w, c)
    x = image["x"]
    image["x"] = w.game.units[c].position.x + 25
    assert DISPEL not in controls(w)
    with pytest.raises(ValueError):
        w.apply(CastAction(unit_id=c, ability_id=DISPEL, confirm=True))
    here(w, c)["x"] = x
    w.game._spell_slot_turn.record(c, 1)
    assert not controls(w)[DISPEL].enabled


def test_combat_study_is_offered_per_observer_only_while_playing():
    w, c, a = staged_fight()
    assert STUDY not in controls(w)  # Hidden until its cue, so nothing gives it away.
    from game_spells_l4_l6.programmed_illusion import clock
    here(w, c)["start"] = clock(w.game)
    assert controls(w)[STUDY].enabled
    w.game.rng = FixedRandom(1)
    use(w, c, STUDY)
    assert here(w, c)["seen"] == [] and not w.game.units[c].action_available
    assert not controls(w)[STUDY].enabled
    start_turn(w, a)
    w.game.rng = FixedRandom(20)
    w.game.units[a].intelligence = 20
    use(w, a, STUDY)
    assert here(w, c)["seen"] == [a] and STUDY not in controls(w)
    start_turn(w, c)
    assert STUDY in controls(w)
    here(w, c)["start"] -= 10
    assert STUDY not in controls(w)
