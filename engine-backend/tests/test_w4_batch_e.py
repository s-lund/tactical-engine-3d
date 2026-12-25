"""W4 Batch E — Sensory & Illusion Utility (4 SRD 5.2 spells).

Canonical rules: Spell Descriptions (Disguise Self p. 124, Elementalism p. 127,
Minor Illusion pp. 149–150, Silent Image p. 162), rules/SRD_CC_v5.2.pdf;
attribution in NOTICE.
"""

from __future__ import annotations

import random

from adventure.catalog import load_adventure
from adventure.world import WorldSession
from combat import apply_kind_stats
from game import GameSession
from models import (
    AreaEffect,
    CastAction,
    CharacterDraft,
    CharacterRecord,
    DecideAction,
    ItemStack,
    MagicInitiateGrant,
    MoveAction,
    SelectAction,
    SettleCombatAction,
    Unit,
    Vec2,
    Vec3,
    WorldDoAction,
    WorldSnapshot,
)
from srd.abilities import ABILITIES
from srd.character import finalize_character
from srd.components import COSTLY_OR_CONSUMED_M_SPELLS
from srd.effects import collect_unit_effects
from srd.hide import observer_can_see
from srd.spell_access import SPELLS, eligible, recommended, special_pools
from srd.w4_illusion import (
    DISGUISE_SELF_COMBAT_REASON,
    ONE_HOUR_ROUNDS,
    ONE_MINUTE_ROUNDS,
    TEN_MINUTES_ROUNDS,
    W4_BATCH_E_AREAS,
    W4_BATCH_E_FOLLOWUPS,
    W4_BATCH_E_SPELLS,
    is_disguise_self_active,
    is_silent_image_active,
    minor_illusion_area_for,
    silent_image_area_for,
)
from srd.w4_utility import RITUAL_SPELLS, combat_magic_auras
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
    background_id: str = "soldier",
    cantrips: list[str] | None = None,
    prepared: list[str] | None = None,
    spellbook: list[str] | None = None,
    magic_initiate: MagicInitiateGrant | None = None,
) -> CharacterRecord:
    draft = CharacterDraft(
        name=name,
        class_id=class_id,
        species_id="human",
        background_id=background_id,
        divine_order="thaumaturge" if class_id == "cleric" else "",
        primal_order="magician" if class_id == "druid" else "",
        magic_initiate=magic_initiate,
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
    return WorldSession(load_adventure(slug), rng=rng or random.Random(31), party=records)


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
    senses: list[str] | None = None,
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
    if senses is not None:
        u.senses = list(senses)
    u.spell_slots_1 = u.spell_slots_1_max = slot1
    u.spell_slots_2 = u.spell_slots_2_max = slot2
    u.free_hands = 2
    return u


def _bare_combat(units: list[Unit], *, seed: int = 17) -> GameSession:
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


def _act(world: WorldSession, action_id: str) -> None:
    world.apply(WorldDoAction(action_id=action_id))


def _equip_unlit_torch(record: CharacterRecord) -> None:
    import gear

    record.carried = [
        item
        for item in record.carried
        if item.id not in {"tinderbox", "explorers_pack", "dungeoneers_pack", "burglars_pack", "priests_pack", "torch"}
    ]
    record.carried.append(ItemStack(id="torch", name="Torch", qty=2))
    record.light_state = {"supplies_checked": True}
    gear.normalize(record)
    preset = record.equipped.weapon_sets[record.equipped.active_set]
    preset.off_hand = "torch"


def test_batch_e_catalog_closes_all_135_eligible_srd_spells() -> None:
    # All 4 Batch E spells + Move Silent Image are registered & enabled with icons.
    for spell_id in W4_BATCH_E_SPELLS | W4_BATCH_E_FOLLOWUPS:
        assert spell_id in ABILITIES
        ab = ABILITIES[spell_id]
        assert ab.disabled_reason is None
        assert ab.icon

    # Non-verbal, Ritual & costly-M tags match SRD 5.2 pp. 124, 127, 149, 162.
    assert "minor_illusion" in NON_VERBAL_SPELLS
    for verbal_spell in ("elementalism", "disguise_self", "silent_image"):
        assert verbal_spell not in NON_VERBAL_SPELLS
    assert not (W4_BATCH_E_SPELLS & RITUAL_SPELLS)
    assert not (W4_BATCH_E_SPELLS & COSTLY_OR_CONSUMED_M_SPELLS)

    # Class spell lists & Druidic Warrior pool include Batch E.
    for kit in ("druid", "sorcerer", "wizard"):
        assert "elementalism" in eligible(kit, 1, cantrip=True)
    for kit in ("bard", "sorcerer", "wizard"):
        assert "minor_illusion" in eligible(kit, 1, cantrip=True)
        assert "disguise_self" in eligible(kit, 1)
        assert "silent_image" in eligible(kit, 1)
    _, _, druidic_warrior = special_pools("ranger", 2, "druidic_warrior")
    assert "elementalism" in druidic_warrior

    # Exhaustive C2 + Warlock/C5 milestone: all 139 L0-L2 SRD 5.2 class-list spells are now enabled!
    eligible_l0_l2 = [
        key
        for key, row in SPELLS.items()
        if row["level"] <= 2
        and (
            row["level"] <= 1
            or any(c in {"bard", "cleric", "druid", "sorcerer", "warlock", "wizard"} for c in row["classes"])
        )
    ]
    assert len(eligible_l0_l2) == 139
    missing = [k for k in eligible_l0_l2 if k not in ABILITIES]
    disabled = [k for k in eligible_l0_l2 if ABILITIES[k].disabled_reason]
    assert missing == []
    assert disabled == []


def test_elementalism_combat_beckon_fire_lights_only_and_skip_is_zero_spend() -> None:
    druid = _combat_unit("p1", "Sylva", "cleric", "druid", 3, 5, granted=["elementalism"])
    ally = _combat_unit("p2", "Bram", "fighter", "fighter", 5, 5, granted=[])
    goblin = _combat_unit("e1", "Goblin", "goblin_spear", "goblin", 9, 5, controller="ai", granted=[])
    game = _bare_combat([druid, ally, goblin])
    game.arena_dark = True
    game.w4_held_torch_ids = {"p2"}

    # Casting with an unlit held torch in 30 ft opens Beckon Fire decision.
    game.apply(SelectAction(unit_id="p1"))
    st = game.apply(CastAction(unit_id="p1", ability_id="elementalism"))
    assert st.pending_decision is not None
    opt_ids = {o.id for o in st.pending_decision.options}
    assert "ignite:p2" in opt_ids
    assert "display" in opt_ids

    # Skip cancels without spending Action.
    st = game.apply(DecideAction(decision_id=st.pending_decision.id, option_id="skip"))
    assert game.units["p1"].action_available is True
    assert not game.units["p2"].carried_light

    # Choose Beckon Fire to light ally's Torch.
    st = game.apply(CastAction(unit_id="p1", ability_id="elementalism"))
    st = game.apply(DecideAction(decision_id=st.pending_decision.id, option_id="ignite:p2"))
    game.apply(SettleCombatAction())
    assert game.units["p1"].action_available is False
    assert game.units["p2"].carried_light.get("item") == "torch"
    assert ("p2", "ignite") in game.w4_torch_events

    # SRD 5.2 p. 127: Beckon Fire lights torches/lamps — it does NOT snuff an already-lit torch.
    game.units["p1"].action_available = True
    st = game.apply(CastAction(unit_id="p1", ability_id="elementalism"))
    assert st.pending_decision is None
    assert game.units["p2"].carried_light.get("item") == "torch"
    assert any("Elementalism" in entry.text for entry in st.combat_log)


def test_elementalism_exploration_light_drawer_and_sculpt_persistence() -> None:
    druid = _make_record("h1", "Sylva", "druid", cantrips=["elementalism", "guidance"])
    fighter = _make_record("h2", "Bram", "fighter")
    _equip_unlit_torch(fighter)
    world = _world_with("hollowbeck", [druid, fighter])

    actions = _drawer_map(world)
    ignite_id = "spell-elementalism:ignite:h1:h2"
    assert ignite_id in actions and actions[ignite_id].enabled
    # Light only: never emits a snuff action for Elementalism.
    assert not any(aid.startswith("spell-elementalism:snuff:") for aid in actions)

    _act(world, ignite_id)
    assert fighter.light_state.get("lit") == "torch"
    assert not any(aid.startswith("spell-elementalism:ignite:h1:h2") for aid in _drawer_map(world))

    # Open sticky prompt, test zero-spend Cancel, then cast Sculpt Element (1 hour).
    start_rounds = world.elapsed_rounds
    _act(world, "spell-elementalism:prompt:h1")
    prompt = world.to_state().world.utility_prompt
    assert prompt is not None and prompt.id == "elementalism:h1"
    assert len(prompt.options) == 5  # 5 SRD modes + cancel_action_id
    assert prompt.cancel_action_id == "spell-prompt:cancel"
    _act(world, "spell-prompt:cancel")
    assert world.to_state().world.utility_prompt is None
    assert world.elapsed_rounds == start_rounds

    _act(world, "spell-elementalism:prompt:h1")
    _act(world, "spell-elementalism-cast:h1:sculpt_element")
    assert len(world.equipment_state.get("elemental_sculpts", [])) == 1
    assert any("Transmutation" in f for f in world._w4_illusion_magic_auras_here())

    # Persists across WorldSnapshot save/reload and expires cleanly after 1 hour.
    snap = world.snapshot()
    restored = _world_with("hollowbeck", [druid, fighter])
    restored._restore(WorldSnapshot.model_validate(snap.model_dump()))
    assert len(restored.equipment_state.get("elemental_sculpts", [])) == 1
    restored._elapse(ONE_HOUR_ROUNDS)
    assert restored.equipment_state.get("elemental_sculpts", []) == []


def test_minor_illusion_combat_nonverbal_concealment_physical_interaction_and_recast() -> None:
    wiz = _combat_unit("p1", "Lyra", "mage", "wizard", 2, 5, granted=["minor_illusion", "detect_magic"])
    foe = _combat_unit("e1", "Bandit", "bandit_short_sword", "bandit", 6, 5, controller="ai", granted=[])
    truesight_foe = _combat_unit(
        "e2", "Watcher", "bandit_short_sword", "bandit", 6, 6, controller="ai", granted=[], senses=["truesight"]
    )
    game = _bare_combat([wiz, foe, truesight_foe])

    # Place caster inside Silence AND Hidden + concentrating on another spell:
    # SRD 5.2 pp. 149-150: Minor Illusion is S, M (non-Verbal) and non-Concentration!
    wiz.conditions.extend(["silenced", "hidden"])
    wiz.concentrating_ability = "detect_magic"
    wiz.concentration_rounds_left = 100

    acts = _actions_for(game, "p1")
    assert acts["minor_illusion"].enabled is True

    # Cast Image mode at (4, 5) directly between caster (2, 5) and foe (6, 5).
    st = game.apply(CastAction(unit_id="p1", ability_id="minor_illusion", target=Vec2(x=4, y=5), confirm=True))
    assert st.pending_decision is not None
    # Skip does not spend Action or break Hide.
    st = game.apply(DecideAction(decision_id=st.pending_decision.id, option_id="skip"))
    assert game.units["p1"].action_available is True
    assert "hidden" in game.units["p1"].conditions

    st = game.apply(CastAction(unit_id="p1", ability_id="minor_illusion", target=Vec2(x=4, y=5), confirm=True))
    st = game.apply(DecideAction(decision_id=st.pending_decision.id, option_id="image"))
    game.apply(SettleCombatAction())
    wiz = game.units["p1"]
    foe = game.units["e1"]
    truesight_foe = game.units["e2"]
    assert wiz.action_available is False
    # Non-Verbal cast preserves Hidden; non-Concentration preserves Concentration!
    assert "hidden" in wiz.conditions
    assert wiz.concentrating_ability == "detect_magic"

    area = minor_illusion_area_for(wiz)
    assert area is not None
    assert area.meta["mode"] == "image"
    assert area.meta["non_concentration"] is True
    assert area.meta["rounds_left"] == ONE_MINUTE_ROUNDS

    # Vision check: foe cannot see caster through the 5-ft illusory crate, while caster & Truesight foe see through it.
    wiz.conditions.remove("hidden")
    game._refresh_area_projection()
    assert (4, 5) in foe.obscured_cells
    assert (4, 5) not in wiz.obscured_cells
    assert (4, 5) not in truesight_foe.obscured_cells
    assert observer_can_see(foe, wiz, game.units.values()) is False
    assert observer_can_see(wiz, foe, game.units.values()) is True
    assert observer_can_see(truesight_foe, wiz, game.units.values()) is True

    # Detect Magic senses the Illusion aura in combat.
    auras = combat_magic_auras(game, wiz)
    assert any("Minor Illusion (Illusion)" in a for a in auras)

    # Physical interaction: foe steps into (4, 5), immediately discerning the illusion!
    game._w4_illusion_walk_step(foe, (4, 5), planning=False)
    assert "e1" in area.meta["disbelieved_by"]
    assert (4, 5) not in foe.obscured_cells
    assert observer_can_see(foe, wiz, game.units.values()) is True

    # Recasting Minor Illusion replaces prior Minor Illusion without touching Grease!
    wiz.area_effects.append(
        AreaEffect(
            id="grease-1",
            ability_id="grease",
            source_id="p1",
            origin=Vec2(x=1, y=1),
            tiles=[Vec2(x=1, y=1)],
            slot_level=1,
            meta={"non_concentration": True, "rounds_left": 10},
        )
    )
    wiz.action_available = True
    st = game.apply(CastAction(unit_id="p1", ability_id="minor_illusion", target=Vec2(x=3, y=4), confirm=True))
    st = game.apply(DecideAction(decision_id=st.pending_decision.id, option_id="sound"))
    game.apply(SettleCombatAction())
    wiz = game.units["p1"]
    mi_areas = [a for a in wiz.area_effects if a.ability_id == "minor_illusion"]
    assert len(mi_areas) == 1
    assert mi_areas[0].meta["mode"] == "sound"
    assert mi_areas[0].origin == Vec2(x=3, y=4)
    assert any(a.ability_id == "grease" for a in wiz.area_effects)

    # Ticks down and expires after 10 rounds (1 min).
    for _ in range(ONE_MINUTE_ROUNDS):
        game._tick_non_concentration_areas("player", unit_id="p1")
    assert minor_illusion_area_for(game.units["p1"]) is None


def test_disguise_self_combat_disabled_and_exploration_deception_advantage() -> None:
    # Combat: disabled truthfully before spend (No-effect hybrid rule).
    bard = _combat_unit("p1", "Vesper", "mage", "bard", 3, 5, granted=["disguise_self"])
    foe = _combat_unit("e1", "Goblin", "goblin_spear", "goblin", 7, 5, controller="ai", granted=[])
    game = _bare_combat([bard, foe])
    acts = _actions_for(game, "p1")
    assert acts["disguise_self"].enabled is False
    assert acts["disguise_self"].reason == DISGUISE_SELF_COMBAT_REASON

    # Exploration: supports Magic Initiate free cast, zero-spend Cancel, 1-hr no-Conc, Advantage on Deception/Performance.
    mi = MagicInitiateGrant(
        spell_list="wizard",
        ability="intelligence",
        cantrips=["minor_illusion", "elementalism"],
        level_1_spell="disguise_self",
    )
    rogue = _make_record("h1", "Sable", "rogue", level=3, background_id="sage", magic_initiate=mi)
    fighter = _make_record("h2", "Bram", "fighter", level=3)
    world = _world_with("drowned_mill", [rogue, fighter], rng=_ScriptedRng([4, 17, 3, 18]))

    # Prompt & Cancel leaves Magic Initiate free use untouched.
    _act(world, "spell-disguise-self:prompt:h1")
    prompt = world.to_state().world.utility_prompt
    assert prompt is not None and prompt.id == "disguise_self:h1"
    _act(world, "spell-prompt:cancel")
    assert world._resource_units()["h1"].feature_uses.get("magic_initiate_wizard_free", 0) == 1

    # Cast Disguise Self using Magic Initiate free cast.
    _act(world, "spell-disguise-self:prompt:h1")
    _act(world, "spell-disguise-self-cast:h1:merchant")
    u_rogue = world._resource_units()["h1"]
    assert u_rogue.feature_uses.get("magic_initiate_wizard_free", 0) == 0
    assert is_disguise_self_active(u_rogue)
    assert any(e.id == "disguise_self" for e in collect_unit_effects(u_rogue, [u_rogue]))
    assert any("Disguise Self (Illusion" in f for f in world._w4_illusion_magic_auras_here())

    # Deception and Performance checks roll with Advantage (taking higher of 4/17 and 3/18).
    res_dec = world._roll_party_skill("deception", 15)
    assert res_dec.d20 == 17
    assert any("Disguise Self: Advantage" in line for line in world.log)
    res_perf = world._roll_party_skill("performance", 15)
    assert res_perf.d20 == 18

    # Persists across WorldSnapshot save/reload, survives Concentration end, and expires at 1 hour.
    snap = world.snapshot()
    restored = _world_with("drowned_mill", [rogue, fighter])
    restored._restore(WorldSnapshot.model_validate(snap.model_dump()))
    assert restored._w4_disguise_active_for(restored._resource_units()["h1"]) is not None
    restored._w4_clear_illusion_concentration_for("h1")
    assert restored._w4_disguise_active_for(restored._resource_units()["h1"]) is not None
    restored._elapse(ONE_HOUR_ROUNDS)
    assert restored._w4_disguise_active_for(restored._resource_units()["h1"]) is None


def test_silent_image_combat_15ft_cube_move_and_concentration() -> None:
    sorc = _combat_unit("p1", "Vael", "mage", "sorcerer", 2, 5, granted=["silent_image"])
    foe = _combat_unit("e1", "Bandit", "bandit_short_sword", "bandit", 8, 5, controller="ai", granted=[])
    game = _bare_combat([sorc, foe])

    # Before casting, move_silent_image is not offered.
    assert "move_silent_image" not in _actions_for(game, "p1")

    # Cast Silent Image centered at (5, 5) -> 3x3 = 9 tiles (15-ft Cube).
    st = game.apply(CastAction(unit_id="p1", ability_id="silent_image", target=Vec2(x=5, y=5), confirm=True))
    assert st.pending_decision is not None
    # Skip does not spend Action or slot.
    st = game.apply(DecideAction(decision_id=st.pending_decision.id, option_id="skip"))
    assert game.units["p1"].action_available is True
    assert game.units["p1"].spell_slots_1 == 4

    st = game.apply(CastAction(unit_id="p1", ability_id="silent_image", target=Vec2(x=5, y=5), confirm=True))
    st = game.apply(DecideAction(decision_id=st.pending_decision.id, option_id="stone_screen"))
    game.apply(SettleCombatAction())
    sorc = game.units["p1"]
    foe = game.units["e1"]
    assert sorc.action_available is False
    assert sorc.spell_slots_1 == 3
    assert sorc.concentrating_ability == "silent_image"
    assert sorc.concentration_rounds_left == TEN_MINUTES_ROUNDS

    area = silent_image_area_for(sorc)
    assert area is not None
    assert len(area.tiles) == 9
    assert (5, 5) in foe.obscured_cells
    assert (5, 5) not in sorc.obscured_cells
    assert observer_can_see(foe, sorc, game.units.values()) is False

    # Dynamic follow-up move_silent_image appears and relocates the 3x3 cube with no slot spend, even in Silence!
    sorc.action_available = True
    sorc.conditions.append("silenced")
    acts = _actions_for(game, "p1")
    assert "move_silent_image" in acts and acts["move_silent_image"].enabled is True

    st = game.apply(CastAction(unit_id="p1", ability_id="move_silent_image", target=Vec2(x=7, y=5), confirm=True))
    game.apply(SettleCombatAction())
    sorc = game.units["p1"]
    foe = game.units["e1"]
    area = silent_image_area_for(sorc)
    assert sorc.spell_slots_1 == 3  # No additional slot spent!
    assert area.origin == Vec2(x=7, y=5)
    # Moving the 3x3 cube over foe at (8, 5) triggers immediate physical interaction!
    assert "e1" in area.meta["disbelieved_by"]
    assert (7, 5) not in foe.obscured_cells

    # Ending Concentration removes the Silent Image area and move_silent_image follow-up.
    game._end_concentration("p1")
    assert silent_image_area_for(game.units["p1"]) is None
    assert "move_silent_image" not in _actions_for(game, "p1")


def test_minor_illusion_and_silent_image_exploration_prompts_advantage_and_persistence() -> None:
    wiz = _make_record(
        "h1",
        "Lyra",
        "wizard",
        cantrips=["minor_illusion", "fire_bolt", "light"],
        prepared=["silent_image", "disguise_self", "mage_armor", "sleep"],
        spellbook=["silent_image", "disguise_self", "mage_armor", "sleep", "detect_magic", "shield"],
    )
    # Scripted RNG: Hollowbeck inn has 3 living NPCs (Bettan, Kellow, Wat):
    # 3 NPC Investigation rolls (2,2,2 fail vs DC 13) -> Stealth Advantage (3, 18)
    # -> 3 NPC Investigation rolls (2,2,2 fail) -> Deception Advantage (2, 19).
    world = _world_with("hollowbeck", [wiz], rng=_ScriptedRng([2, 2, 2, 3, 18, 2, 2, 2, 2, 19]))

    # 1. Minor Illusion (Sound) grants Advantage on Stealth & Sleight of Hand.
    _act(world, "spell-minor-illusion:prompt:h1")
    assert world.to_state().world.utility_prompt.id == "minor_illusion:h1"
    _act(world, "spell-minor-illusion-cast:h1:sound")
    assert world._w4_minor_illusion_active_here() is not None
    assert any("Minor Illusion (Illusion" in f for f in world._w4_illusion_magic_auras_here())
    res_stealth = world._roll_party_skill("stealth", 15)
    assert res_stealth.d20 == 18
    assert any("Minor Illusion: Advantage" in line for line in world.log)

    # 2. Silent Image (Conc 10 min) coexists with non-Conc Minor Illusion, unlocks Move & End, grants Deception Adv.
    _act(world, "spell-silent-image:prompt:h1")
    assert world.to_state().world.utility_prompt.id == "silent_image:h1"
    _act(world, "spell-silent-image-cast:h1:phantom_sentinel")
    assert world._w4_silent_image_active_here() is not None
    assert world._w4_minor_illusion_active_here() is not None  # Non-Conc Minor Illusion stays alive!
    assert any("Silent Image (Illusion" in f for f in world._w4_illusion_magic_auras_here())

    drawer = _drawer_map(world)
    assert "spell-silent-image:move:h1" in drawer and drawer["spell-silent-image:move:h1"].enabled
    assert "spell-silent-image:dismiss:h1" in drawer

    res_dec = world._roll_party_skill("deception", 15)
    assert res_dec.d20 == 19
    assert any("Silent Image: Advantage" in line for line in world.log)

    # Move Silent Image costs no slot.
    slots_before = world._resource_units()["h1"].spell_slots_1
    _act(world, "spell-silent-image:move:h1")
    assert world._resource_units()["h1"].spell_slots_1 == slots_before

    # Persists across WorldSnapshot save/reload.
    snap = world.snapshot()
    restored = _world_with("hollowbeck", [wiz])
    restored._restore(WorldSnapshot.model_validate(snap.model_dump()))
    assert restored._w4_silent_image_active_here() is not None
    assert restored._w4_minor_illusion_active_here() is not None

    # Ending Silent Image clears Silent Image Concentration while leaving Minor Illusion alive.
    _act(restored, "spell-silent-image:dismiss:h1")
    assert restored._w4_silent_image_active_here() is None
    assert restored._w4_minor_illusion_active_here() is not None
    restored._elapse(ONE_MINUTE_ROUNDS)
    assert restored._w4_minor_illusion_active_here() is None
