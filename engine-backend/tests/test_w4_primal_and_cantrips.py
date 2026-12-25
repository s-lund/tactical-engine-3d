"""W4 tests for Barbarian Primal Knowledge exploration checks and the 3 cantrips.

Canonical rules (rules/SRD_CC_v5.2.pdf; attribution in NOTICE):
- Classes → Barbarian → Level 1: Rage & Level 3: Primal Knowledge (pp. 28–29)
- Spell Descriptions → Druidcraft (p. 126), Prestidigitation (p. 154),
  Thaumaturgy (p. 169).
"""

from __future__ import annotations

import pytest

from adventure.world import WorldSession
from game import GameSession
from models import (
    CastAction,
    CharacterDraft,
    DecideAction,
    HideAction,
    ItemStack,
    LevelUpAction,
    SelectAction,
    SettleCombatAction,
    SpellSelection,
    Unit,
    Vec3,
    WorldDoAction,
)
from srd.barbarian import PRIMAL_KNOWLEDGE_SKILLS, raging
from srd.character import finalize_character
from srd.checks import resolve_skill_check
from srd.dice import Dice, ScriptedRng
from srd.effects import collect_unit_effects
from srd.hide import has_hide_condition


def _make_barbarian_world(name: str = "Bram", *, level: int = 3, rng=None) -> tuple[WorldSession, object]:
    record = finalize_character(
        CharacterDraft(
            name=name,
            species_id="human",
            background_id="soldier",
            class_id="barbarian",
            abilities={
                "strength": 16,
                "dexterity": 12,
                "constitution": 14,
                "intelligence": 8,
                "wisdom": 10,
                "charisma": 8,
            },
        )
    )
    world = WorldSession(party=[record], rng=rng or ScriptedRng([10, 10]))
    if level >= 2:
        world.hero_xp = {record.id: 300}
        v2 = world.to_state().advancement[0]
        world.apply(LevelUpAction(unit_id=record.id, target_level=2, revision=v2.revision, choices={}))
    if level >= 3:
        world.hero_xp = {record.id: 900}
        v3 = world.to_state().advancement[0]
        pk = next(g for g in v3.choices if g.id == "primal_knowledge")
        chosen = "perception" if "perception" in pk.options else pk.options[0]
        world.apply(
            LevelUpAction(
                unit_id=record.id,
                target_level=3,
                revision=v3.revision,
                choices={"primal_knowledge": [chosen]},
            )
        )
    return world, record


def _make_caster(
    name: str, class_id: str, cantrips: list[str], prepared: list[str],
    spellbook: list[str] | None = None, *, character_id: str | None = None,
):
    return finalize_character(
        CharacterDraft(
            name=name,
            species_id="human",
            background_id="soldier",
            class_id=class_id,
            cantrips=cantrips,
            prepared=prepared,
            spellbook=list(spellbook if spellbook is not None else (prepared if class_id == "wizard" else [])),
        ),
        character_id=character_id,
    )


def _equip_unlit_torch_without_tinderbox(record) -> None:
    import gear

    record.carried = [
        item for item in record.carried if item.id not in {"tinderbox", "explorers_pack", "dungeoneers_pack", "burglars_pack", "priests_pack", "torch"}
    ]
    record.carried.append(ItemStack(id="torch", name="Torch", qty=2))
    record.light_state = {"supplies_checked": True}
    gear.normalize(record)
    preset = record.equipped.weapon_sets[record.equipped.active_set]
    preset.off_hand = "torch"


def _bare_combat(rolls: list[int] | None = None) -> GameSession:
    session = GameSession(rng=ScriptedRng(rolls or [10, 10, 10]))
    session.units = {}
    session.selected_unit_id = None
    session.deployment_pending = False
    session.show_deployment_zone = False
    session.initiative_order = []
    session.active_unit_id = None
    return session


def _hero_unit(
    uid: str,
    name: str,
    kind: str,
    class_kit: str,
    pos: tuple[int, int],
    abilities: list[str],
    *,
    equipped_weapon_id: str = "",
    carried_light: dict | None = None,
) -> Unit:
    return Unit(
        id=uid,
        name=name,
        kind=kind,
        controller="player",
        class_kit=class_kit,
        class_level=3,
        position=Vec3(x=pos[0], y=pos[1], z=0),
        facing="N",
        hp=24,
        hp_max=24,
        armor_class=14,
        melee_defense=14,
        speed_feet=30,
        movement_remaining=6,
        proficiency_bonus=2,
        strength=12,
        dexterity=12,
        constitution=12,
        intelligence=14,
        wisdom=16,
        charisma=14,
        granted_abilities=list(abilities),
        equipped_weapon_id=equipped_weapon_id,
        carried_light=dict(carried_light or {}),
    )


def test_primal_knowledge_exploration_rage_lifecycle_and_checks() -> None:
    """Barbarian L3 Primal Knowledge sustains Rage up to 10 min in exploration and swaps all 5 skills to STR + Adv."""
    # L2 Barbarian must NOT get Primal Knowledge exploration action.
    world_l2, _ = _make_barbarian_world("Young Bram", level=2, rng=ScriptedRng([10, 10]))
    assert not any(
        a.id.startswith("primal-knowledge:") for a in world_l2.to_state().world.actions
    )

    # L3 Barbarian gets Primal Knowledge exploration action.
    # Script low-then-high rolls so Advantage visibly picks the higher die on every check.
    world, barb = _make_barbarian_world(
        "Bram",
        level=3,
        rng=ScriptedRng([4, 15, 3, 14, 2, 16, 5, 13, 6, 17, 11, 2, 18]),
    )
    unit = world._resource_units()[barb.id]
    assert unit.feature_uses["rage"] == 3

    start_action = next(
        a for a in world.to_state().world.actions if a.id == f"primal-knowledge:start:{barb.id}"
    )
    assert start_action.enabled and start_action.verb == "utility_spell"

    world.apply(WorldDoAction(action_id=start_action.id))
    assert raging(unit)
    assert unit.feature_uses["rage"] == 2
    assert unit.feature_uses["rage_rounds_left"] == 100
    assert unit.feature_uses.get("rage_sustained") == 1

    # Advancing 30 rounds (3 minutes) sustains exploration Rage instead of dropping after 2 rounds.
    world._elapse(30)
    assert raging(unit)
    assert unit.feature_uses["rage_rounds_left"] == 70

    # All 5 Primal Knowledge skills use Strength (+3) with Advantage (d20_low recorded).
    for skill in sorted(PRIMAL_KNOWLEDGE_SKILLS):
        res = world._roll_party_skill(skill, dc=15)
        assert res.d20_low is not None, f"{skill} should roll with Advantage"
        assert res.modifier >= 3, f"{skill} should use Strength (+3), got {res.modifier}"
        assert "Primal Knowledge: Strength, Advantage" in world.log[-1]

    # Non-Primal-Knowledge skill (Investigation) does NOT use Strength or Rage Advantage.
    from srd.dice import ability_modifier

    inv = world._roll_party_skill("investigation", dc=15)
    assert inv.d20_low is None
    assert inv.modifier == ability_modifier(unit.intelligence)
    assert "Primal Knowledge" not in world.log[-1]

    # Raw Strength obstacle check (sluice gate) gets Rage Strength Advantage.
    world.location_id = "loc.sluice_gate"
    world.apply(WorldDoAction(action_id="solve:obstacle.sluice:sol.force"))
    # Scripted rolls were [2, 18] -> Advantage picks 18 + 3 = 21 vs Hard DC 20 -> success!
    assert "obstacle.sluice" in world.open_obstacles

    # Remaining 60 rounds (10 already elapsed by solve:) expire the 10-minute Rage without refunding the use.
    world._elapse(60)
    assert not raging(unit)
    assert unit.feature_uses["rage"] == 2

    # Manual dismissal ends exploration Rage early without refunding the spent use.
    world.apply(WorldDoAction(action_id=f"primal-knowledge:start:{barb.id}"))
    assert raging(unit) and unit.feature_uses["rage"] == 1
    end_action = next(
        a for a in world.to_state().world.actions if a.id == f"primal-knowledge:end:{barb.id}"
    )
    assert end_action.enabled
    world.apply(WorldDoAction(action_id=end_action.id))
    assert not raging(unit)
    assert unit.feature_uses["rage"] == 1


def test_primal_knowledge_cache_perception_and_combat_handoff() -> None:
    """Exploration Rage applies to cache Perception and hands off cleanly to combat turn-by-turn Rage."""
    # Perception check on concealed cache rolls [2, 16] -> Advantage picks 16 + 3 (STR) + 2 (prof) = 21 vs DC 10!
    world, barb = _make_barbarian_world("Bram", level=3, rng=ScriptedRng([2, 16, 12, 12]))
    unit = world._resource_units()[barb.id]
    world.apply(WorldDoAction(action_id=f"primal-knowledge:start:{barb.id}"))
    assert raging(unit)

    # Travel to Miller's Room where a concealed perception cache exists (perception_dc: 10).
    world.location_id = "loc.millers_room"
    world._perceive_caches()
    assert any(world.equipment_state["perception"].values())
    assert any(
        r["total"] >= 20
        for rolls in world.equipment_state["perception"].values()
        for r in rolls
    )

    # Entering combat preserves active Rage and remaining rounds, but clears exploration auto-sustenance.
    enc = world.ir.encounter_at("loc.grain_store")
    assert enc is not None
    world._start_combat(enc)
    combat_unit = world.game.units[barb.id]
    assert raging(combat_unit)
    assert "rage_sustained" not in combat_unit.feature_uses
    assert combat_unit.feature_uses["rage_rounds_left"] > 0


def test_thaumaturgy_booming_voice_combat_and_exploration() -> None:
    """Thaumaturgy grants Booming Voice (1 min Advantage on Intimidation) in both combat and exploration."""
    # Combat: casts Thaumaturgy, keeps 'thunder' log & sound delivery, applies status & Intimidation Advantage.
    game = _bare_combat([3, 17, 10])
    cleric = _hero_unit("cleric-1", "Mira", "cleric", "cleric", (7, 10), ["thaumaturgy"])
    game.units = {cleric.id: cleric}
    game.apply(SelectAction(unit_id=cleric.id))
    state = game.apply(CastAction(unit_id=cleric.id, ability_id="thaumaturgy"))

    assert cleric.action_available is False
    assert "thaumaturgy" in cleric.conditions
    assert "thunder" in game.combat_log[0].text.lower()
    assert "intimidation" in game.combat_log[0].text.lower()
    assert state.playback is not None and state.playback.delivery == "sound"

    effects = collect_unit_effects(cleric, list(game.units.values()))
    assert any(e.id == "thaumaturgy" and e.icon == "thaumaturgy" for e in effects)

    # Intimidation gets Advantage (rolls 3, 17 -> 17); Persuasion does NOT.
    intim = resolve_skill_check(Dice(game.rng), cleric, "intimidation", dc=15)
    assert intim.d20 == 17 and intim.d20_low == 3
    pers = resolve_skill_check(Dice(game.rng), cleric, "persuasion", dc=15)
    assert pers.d20 == 10 and pers.d20_low is None

    # Exploration: Utility drawer action activates Booming Voice for 10 rounds & boosts party Intimidation.
    cleric_rec = _make_caster(
        "Mira", "cleric", ["guidance", "sacred_flame", "thaumaturgy"], ["bless", "cure_wounds", "guiding_bolt", "shield_of_faith"]
    )
    world = WorldSession(party=[cleric_rec], rng=ScriptedRng([2, 18]))
    voice_action = next(
        a for a in world.to_state().world.actions if a.id == f"spell-thaumaturgy:voice:{cleric_rec.id}"
    )
    assert voice_action.enabled and voice_action.verb == "utility_spell"
    world.apply(WorldDoAction(action_id=voice_action.id))
    assert "thaumaturgy" in world._resource_units()[cleric_rec.id].conditions

    # Already active shows disabled truthful reason.
    active_action = next(
        a for a in world.to_state().world.actions if a.id == f"spell-thaumaturgy:active:{cleric_rec.id}"
    )
    assert not active_action.enabled and "already active" in (active_action.reason or "").lower()

    res = world._roll_party_skill("intimidation", dc=15)
    assert res.d20 == 18 and res.d20_low == 2
    assert "Thaumaturgy Booming Voice: Advantage" in world.log[-1]

    # Expires cleanly after 10 rounds (1 minute).
    world._elapse(10)
    assert "thaumaturgy" not in world._resource_units()[cleric_rec.id].conditions


def test_prestidigitation_fire_play_and_sensory_combat_and_explore() -> None:
    """Prestidigitation lights/snuffs held torches without a tinderbox (10 ft in combat) or performs a sensory trick."""
    wizard_rec = _make_caster(
        "Elara",
        "wizard",
        ["fire_bolt", "prestidigitation", "mage_hand"],
        ["magic_missile", "mage_armor", "shield", "sleep"],
        spellbook=["magic_missile", "mage_armor", "shield", "sleep", "burning_hands", "detect_magic"],
    )
    _equip_unlit_torch_without_tinderbox(wizard_rec)
    world = WorldSession(party=[wizard_rec], rng=ScriptedRng([10, 10]))

    # Mundane ignite is blocked (no tinderbox, no hearth fire), but Prestidigitation Fire Play is enabled!
    actions = {a.id: a for a in world.to_state().world.actions}
    mundane = actions[f"light:ignite:{wizard_rec.id}:torch"]
    assert not mundane.enabled and "tinderbox" in (mundane.reason or "").lower()

    ignite_id = f"spell-fireplay:ignite:prestidigitation:{wizard_rec.id}:{wizard_rec.id}"
    assert actions[ignite_id].enabled and actions[ignite_id].verb == "light"
    world.apply(WorldDoAction(action_id=ignite_id))
    assert wizard_rec.light_state.get("lit") == "torch"
    assert wizard_rec.light_state["fuel"]["torch"] == 599
    assert world._resource_units()[wizard_rec.id].carried_light.get("item") == "torch"

    # Snuff with Prestidigitation Fire Play.
    snuff_id = f"spell-fireplay:snuff:prestidigitation:{wizard_rec.id}:{wizard_rec.id}"
    assert world.to_state().world.actions
    world.apply(WorldDoAction(action_id=snuff_id))
    assert wizard_rec.light_state.get("lit") is None

    # Utility drawer sensory trick.
    trick_id = f"spell-prestidigitation:trick:{wizard_rec.id}"
    world.apply(WorldDoAction(action_id=trick_id))
    assert "shower of sparks" in world.log[-1].lower()

    # Combat: ally within 10 ft (2 sq) holding a torch triggers decision dialog; Skip spends no Action!
    game = _bare_combat()
    wiz = _hero_unit("wiz-1", "Elara", "mage", "wizard", (7, 10), ["prestidigitation"])
    ally_near = _hero_unit("ally-1", "Rowan", "fighter", "fighter", (7, 8), [], equipped_weapon_id="torch")
    ally_far = _hero_unit("ally-2", "Far", "fighter", "fighter", (7, 7), [], equipped_weapon_id="torch")
    game.units = {wiz.id: wiz, ally_near.id: ally_near, ally_far.id: ally_far}
    game.apply(SelectAction(unit_id=wiz.id))

    state = game.apply(CastAction(unit_id=wiz.id, ability_id="prestidigitation"))
    assert state.pending_decision is not None
    opt_ids = [o.id for o in state.pending_decision.options]
    assert f"ignite:{ally_near.id}" in opt_ids
    assert f"ignite:{ally_far.id}" not in opt_ids  # 15 ft > 10 ft range!
    assert "sensory" in opt_ids

    # Skip cancels without spending Action.
    state = game.apply(DecideAction(decision_id=state.pending_decision.id, option_id="skip"))
    assert state.pending_decision is None
    assert game.units[wiz.id].action_available is True
    assert not game.units[ally_near.id].carried_light

    # Choose Fire Play ignite -> lights ally's torch and spends Action.
    state = game.apply(CastAction(unit_id=wiz.id, ability_id="prestidigitation"))
    assert state.pending_decision is not None
    state = game.apply(DecideAction(decision_id=state.pending_decision.id, option_id=f"ignite:{ally_near.id}"))
    assert game.units[wiz.id].action_available is False
    assert game.units[ally_near.id].carried_light.get("item") == "torch"
    assert (ally_near.id, "ignite") in game.w4_torch_events
    assert "fire play" in game.combat_log[-1].text.lower()


def test_druidcraft_fire_play_weather_and_combat_range() -> None:
    """Druidcraft lights/snuffs torches up to 30 ft, predicts 24-hr weather in exploration, and breaks Hide on sensory sign."""
    druid_rec = _make_caster(
        "Sylva", "druid", ["druidcraft", "produce_flame"],
        ["cure_wounds", "entangle", "fog_cloud", "healing_word"],
        character_id="00000000-0000-4000-8000-000000000001",
    )
    _equip_unlit_torch_without_tinderbox(druid_rec)
    world = WorldSession(party=[druid_rec], rng=ScriptedRng([10, 10]))

    # Weather Sensor in Drowned Mill.
    weather_id = f"spell-druidcraft:weather:{druid_rec.id}"
    log_before = len(world.log)
    world.apply(WorldDoAction(action_id=weather_id))
    weather_entries = "\n".join(world.log[log_before:]).lower()
    assert "24 hours" in weather_entries
    assert "mill valley" in weather_entries

    # Fire Play ignite & snuff without tinderbox.
    world.apply(WorldDoAction(action_id=f"spell-fireplay:ignite:druidcraft:{druid_rec.id}:{druid_rec.id}"))
    assert druid_rec.light_state.get("lit") == "torch"
    world.apply(WorldDoAction(action_id=f"spell-fireplay:snuff:druidcraft:{druid_rec.id}:{druid_rec.id}"))
    assert druid_rec.light_state.get("lit") is None

    # Combat: Druidcraft reaches 30 ft (6 sq) to light an ally's torch, and sensory cast breaks Hide.
    game = _bare_combat([20])
    druid = _hero_unit("druid-1", "Sylva", "elf_mage", "druid", (7, 12), ["druidcraft"])
    ally_30ft = _hero_unit("ally-1", "Bram", "barbarian", "barbarian", (7, 6), [], equipped_weapon_id="torch")
    game.units = {druid.id: druid, ally_30ft.id: ally_30ft}
    game.apply(SelectAction(unit_id=druid.id))

    state = game.apply(CastAction(unit_id=druid.id, ability_id="druidcraft"))
    assert state.pending_decision is not None
    assert any(o.id == f"ignite:{ally_30ft.id}" for o in state.pending_decision.options)
    state = game.apply(DecideAction(decision_id=state.pending_decision.id, option_id=f"ignite:{ally_30ft.id}"))
    assert game.units[ally_30ft.id].carried_light.get("item") == "torch"
    assert game.units[druid.id].action_available is False
    if state.playback is not None:
        game.apply(SettleCombatAction(playback_id=state.playback.id))

    # No torch left unlit/lit -> remove ally to test direct sensory sign + Hide break.
    del game.units[ally_30ft.id]
    live_druid = game.units[druid.id]
    live_druid.action_available = True
    live_druid.conditions.append("hidden")
    assert has_hide_condition(live_druid)
    state = game.apply(CastAction(unit_id=druid.id, ability_id="druidcraft"))
    assert state.pending_decision is None
    assert game.units[druid.id].action_available is False
    assert not has_hide_condition(game.units[druid.id])
    assert "falling leaves" in game.combat_log[-1].text.lower()


def test_world_combat_fire_play_sync_and_heavy_armor_primal_block() -> None:
    """Combat Fire Play syncs torch light_state back to WorldSession; Heavy armor blocks Primal Knowledge Rage."""
    druid_rec = _make_caster(
        "Sylva", "druid", ["druidcraft", "produce_flame"],
        ["cure_wounds", "entangle", "fog_cloud", "healing_word"],
        # Initiative draws by participant ID. Sylva receives the first roll.
        character_id="00000000-0000-4000-8000-000000000001",
    )
    _equip_unlit_torch_without_tinderbox(druid_rec)
    barb_world, barb_rec = _make_barbarian_world("Bram", level=3, rng=ScriptedRng([10, 10]))
    barb_unit = barb_world._resource_units()[barb_rec.id]
    barb_unit.armor_category = "heavy"
    start_act = next(
        a for a in barb_world.to_state().world.actions if a.id == f"primal-knowledge:start:{barb_rec.id}"
    )
    assert not start_act.enabled and "heavy armor" in (start_act.reason or "").lower()

    # WorldSession combat Fire Play: Druid lights own held torch in Grain Store combat -> syncs to record.light_state.
    world = WorldSession(party=[druid_rec], rng=ScriptedRng([15, 5, 10, 10]))
    enc = world.ir.encounter_at("loc.grain_store")
    assert enc is not None
    world._start_combat(enc)
    from models import ConfirmDeploymentAction

    world.apply(ConfirmDeploymentAction())
    assert world.game.active_unit_id == druid_rec.id
    world._sync_lights()
    assert druid_rec.id in world.game.w4_held_torch_ids
    state = world.apply(CastAction(unit_id=druid_rec.id, ability_id="druidcraft"))
    assert state.pending_decision is not None
    world.apply(DecideAction(decision_id=state.pending_decision.id, option_id=f"ignite:{druid_rec.id}"))
    assert druid_rec.light_state.get("lit") == "torch"
    assert druid_rec.light_state["fuel"]["torch"] == 600
    assert world.game.units[druid_rec.id].carried_light.get("item") == "torch"
