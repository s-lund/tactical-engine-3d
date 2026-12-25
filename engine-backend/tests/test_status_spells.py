"""Spell Descriptions / Conditions, rules/SRD_CC_v5.2.pdf. Attribution: NOTICE."""
import pytest
from game import GameSession, _hero
from models import Unit, Vec3, CastAction, ArmAction, SelectAction, SettleCombatAction
from combat import apply_kind_stats, resolve_unit_attack, hit_chance, can_attack_target
from srd.dice import ScriptedRng, Dice
from srd.abilities import get_ability
from srd.hide import observer_can_see, notice_hidden, concealed_from_player
from srd.status import remove_status, sync_status
from srd.saves import resolve_save
from srd.status_catalog import STATUS_SPELLS


def battle(rolls=None):
    game = GameSession(rng=ScriptedRng(rolls or [1]*500))
    caster = _hero("mage", "Mage", "mage", (7, 7), "N")
    caster.granted_abilities = sorted(STATUS_SPELLS) + ["lesser_restoration", "fire_bolt"]
    caster.spell_slots_1 = caster.spell_slots_2 = 10
    target = apply_kind_stats(Unit(id="enemy", name="Enemy", kind="goblin_spear", controller="ai", position=Vec3(x=7,y=6,z=0), facing="S"))
    target.creature_type = "humanoid"
    target.hp = target.hp_max = 100
    game.units = {caster.id: caster, target.id: target}
    game.apply(SelectAction(unit_id=caster.id))
    return game, caster, target


def cast(game, caster, spell, target=None, **kwargs):
    return game.apply(CastAction(unit_id=caster.id, ability_id=spell,
        target_id=target.id if target else None, **kwargs))


@pytest.mark.parametrize("spell", sorted(STATUS_SPELLS))
def test_nine_spells_have_live_catalog_entries(spell):
    assert get_ability(spell).disabled_reason is None


@pytest.mark.parametrize("condition", ["blinded", "deafened"])
def test_blindness_choice_is_free_then_applies_and_saves_at_turn_end(condition):
    game, caster, target = battle()
    before = caster.spell_slots_2
    state = cast(game,caster,"blindness_deafness",target)
    assert state.condition_choices == ["blinded", "deafened"]
    assert caster.spell_slots_2 == before
    cast(game,caster,"blindness_deafness",target,condition=condition)
    assert condition in target.conditions
    assert caster.spell_slots_2 == before-1
    game.rng = ScriptedRng([20]*20)
    game._status_tick("ai",end=True)
    assert condition not in target.conditions


def test_protection_cures_and_protects_even_without_poison():
    game,caster,target = battle()
    target.conditions.append("poisoned")
    cast(game,caster,"protection_from_poison",target)
    assert "poisoned" not in target.conditions
    before=target.hp
    game._hurt(target,11,Dice(ScriptedRng([10])),damage_type="poison")
    assert target.hp == before-5
    save=resolve_save(Dice(ScriptedRng([1,20])),score=10,dc=15,ability="CON",target=target,condition="poisoned")
    assert save.success and save.advantage


def test_sleep_preview_selection_wake_and_prone():
    game,caster,target=battle()
    game.apply(ArmAction(unit_id=caster.id,action_id="sleep"))
    state=game.apply(CastAction(unit_id=caster.id,ability_id="sleep",target={"x":7,"y":6}))
    assert state.ability_tiles and caster.action_available
    assert caster.id not in state.selected_target_ids
    cast(game,caster,"sleep",confirm=True)
    assert "incapacitated" in target.conditions
    assert "unconscious" not in target.conditions
    game._status_tick("ai",end=True)
    assert "unconscious" in target.conditions and target.dropped_weapon
    game.apply(SettleCombatAction())
    caster.action_available=True
    cast(game,caster,"wake",target)
    assert "unconscious" not in target.conditions
    assert "prone" in target.conditions


def test_color_spray_includes_allies_and_expires_next_caster_end():
    game,caster,target=battle()
    target.controller="player"
    game.apply(CastAction(unit_id=caster.id,ability_id="color_spray",target={"x":7,"y":5}))
    cast(game,caster,"color_spray",confirm=True)
    assert "blinded" in target.conditions
    game._status_tick("player",end=True)
    assert "blinded" in target.conditions
    game._status_tick("player",end=True)
    assert "blinded" not in target.conditions


def test_invisibility_is_not_found_by_search_and_seeing_is_observer_specific():
    game,caster,target=battle()
    cast(game,caster,"invisibility",target)
    assert not observer_can_see(caster,target,game.units.values())
    assert not notice_hidden(caster,target,game.units.values())
    caster.conditions.append("see_invisibility")
    assert observer_can_see(caster,target,game.units.values())
    ally=caster.model_copy(deep=True)
    ally.id="ally"
    ally.position=Vec3(x=8,y=7,z=0)
    ally.conditions=[]
    game.units[ally.id]=ally
    assert not observer_can_see(ally,target,game.units.values())
    assert not concealed_from_player(target,game.units.values())
    game._status_break_invisibility(target)
    assert "invisible" not in target.conditions


def test_overlapping_sources_survive_cure_or_concentration_end():
    game,caster,target=battle()
    other=caster.model_copy(deep=True)
    other.id="other"
    game.units[other.id]=other
    game._add_status(caster,target,"blindness_deafness",["blinded"])
    game._add_status(other,target,"color_spray",["blinded"],ends_left=2)
    remove_status(target,spell="color_spray",source=other.id)
    assert "blinded" in target.conditions
    remove_status(target,condition="blinded")
    assert "blinded" not in target.conditions


def test_mirror_image_intercepts_hit_and_blind_attackers_ignore_it():
    game,caster,target=battle()
    cast(game,caster,"mirror_image")
    result=resolve_unit_attack(target,caster,Dice(ScriptedRng([20,2,2,6,1,1])),game.units.values())
    assert result.outcome=="miss" and result.damage==0
    assert caster.status_sources[0]["duplicates"]==2
    target.conditions.append("blinded")
    result=resolve_unit_attack(target,caster,Dice(ScriptedRng([20,20,2,2])),game.units.values())
    assert result.outcome=="hit"


def test_charm_blocks_charmer_not_team_and_damage_ends_it():
    game,caster,target=battle()
    cast(game,caster,"charm_person",target)
    assert "charmed" in target.conditions and target.controller=="ai"
    assert not can_attack_target(game.grid,target,caster,set(),game.units.values())
    game._hurt(target,1,Dice(ScriptedRng([10])),source=caster)
    assert "charmed" not in target.conditions


def test_ensnaring_damage_escape_and_concentration_cleanup():
    game,caster,target=battle()
    caster.last_weapon_hit_id=target.id
    cast(game,caster,"ensnaring_strike",target)
    assert "restrained" in target.conditions
    before=target.hp
    game._status_tick("ai")
    assert target.hp==before-1
    game._end_concentration(caster.id)
    assert "restrained" not in target.conditions


def test_conditions_affect_hit_preview_and_strength_dexterity_saves():
    game,caster,target=battle()
    normal=hit_chance(target,caster,game.units.values())
    target.conditions.append("poisoned")
    assert hit_chance(target,caster,game.units.values()) < normal
    target.conditions.append("unconscious")
    assert not resolve_save(Dice(ScriptedRng([20])),score=20,dc=1,ability="DEX",target=target).success


def test_cancel_area_is_free_and_confirm_cannot_reuse_old_preview():
    game,caster,target=battle()
    game.apply(CastAction(unit_id=caster.id,ability_id="sleep",target={"x":7,"y":6}))
    before=caster.spell_slots_1
    game.apply(ArmAction(unit_id=caster.id,action_id=None))
    with pytest.raises(ValueError,match="area first"):
        cast(game,caster,"sleep",confirm=True)
    assert caster.action_available and caster.spell_slots_1==before


def test_level_two_charm_selects_two_and_charges_one_level_two_slot():
    game,caster,target=battle()
    other=target.model_copy(deep=True)
    other.id="other"
    other.position=Vec3(x=8,y=6,z=0)
    game.units[other.id]=other
    cast(game,caster,"charm_person",slot_level=2)
    cast(game,caster,"charm_person",target)
    cast(game,caster,"charm_person",other)
    assert caster.action_available
    cast(game,caster,"charm_person",confirm=True)
    assert all("charmed" in unit.conditions for unit in [target,other])
    assert caster.spell_slots_1==10 and caster.spell_slots_2==9


def test_prone_crawling_costs_extra_even_in_difficult_terrain():
    game,caster,target=battle()
    caster.conditions.append("prone")
    game.difficult_terrain={(8,7)}
    game._recompute_reachable(caster)
    assert game._reachable[(8,7)].cost==3
    assert game._reachable[(6,7)].cost==2
    before=caster.movement_remaining
    game._apply_walk(caster,[(7,7),(8,7)],["E"],1)
    assert caster.movement_remaining==before-3
    cast(game,caster,"stand")
    assert "prone" not in caster.conditions


def test_magic_invisibility_survives_search_but_ends_on_damage_dealt():
    game,caster,target=battle()
    game._add_status(caster,target,"invisibility",["invisible"])
    game._hurt(caster,1,Dice(ScriptedRng([10])),source=target)
    assert "invisible" not in target.conditions


def test_sleep_immunity_refuses_whole_noop_without_spending():
    game,caster,target=battle()
    target.sleeps=False
    game.apply(CastAction(unit_id=caster.id,ability_id="sleep",target={"x":7,"y":6}))
    with pytest.raises(ValueError,match="can be affected"):
        cast(game,caster,"sleep",confirm=True)
    assert caster.action_available and caster.spell_slots_1==10


def test_sourced_spell_survives_arena_copy_and_expires_in_exploration_clock():
    from adventure.resources import durable_copy, arena_copy
    game,caster,target=battle()
    game._add_status(caster,caster,"protection_from_poison",["protection_from_poison"],rounds=2)
    saved=durable_copy(caster)
    restored=arena_copy(saved,caster)
    restored.status_sources[0]["rounds"]=1
    assert saved.status_sources[0]["rounds"]==2
    game.units={restored.id:restored}
    game._status_tick("player")
    assert "protection_from_poison" not in restored.conditions


def test_multiple_ensnaring_sources_do_not_stack_damage():
    game,caster,target=battle()
    other=caster.model_copy(deep=True)
    other.id="other"
    game.units[other.id]=other
    game._add_status(caster,target,"ensnaring_strike",["restrained"],slot=1)
    game._add_status(other,target,"ensnaring_strike",["restrained"],slot=2)
    before=target.hp
    game._status_tick("ai")
    assert target.hp==before-2
    remove_status(target,source=other.id,spell="ensnaring_strike")
    assert "restrained" in target.conditions


def test_blinded_and_invisible_do_not_make_opportunity_attacks():
    from srd.opportunity import opportunity_observers
    game,caster,target=battle()
    target.conditions.append("blinded")
    assert not opportunity_observers(caster,(7,7),(7,8),game.units.values())
    target.conditions=[]
    game._add_status(caster,caster,"invisibility",["invisible"])
    assert not opportunity_observers(caster,(7,7),(7,8),game.units.values())


def test_sleep_friendly_target_waits_until_next_full_side_end():
    game,caster,target=battle()
    target.controller="player"
    game.apply(CastAction(unit_id=caster.id,ability_id="sleep",target={"x":7,"y":6}))
    cast(game,caster,"sleep",confirm=True,target_ids=[target.id])
    game._status_tick("player",end=True)
    assert "incapacitated" in target.conditions and "unconscious" not in target.conditions
    game._status_tick("player",end=True)
    assert "unconscious" in target.conditions


def test_last_invisibility_target_ending_releases_concentration():
    game,caster,target=battle()
    cast(game,caster,"invisibility",target)
    game._status_break_invisibility(target)
    assert caster.concentrating_ability == ""
