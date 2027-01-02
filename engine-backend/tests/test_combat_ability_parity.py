"""R6 C5a ability dispatch core and pilot parity tests.

Verifies:
1. `engine-backend/game_ability_dispatch.py` has zero top-level imports from
   `game` or `game_*` mixins, exposes deterministic ordered registries backed by
   `srd.abilities.ABILITIES`, rejects duplicate registrations, and supports
   `None`-fallthrough batch delegation for C5b migrations.
2. Targeted spell pilot (`guiding_bolt`): preview legality, arming, disarm
   cancellation, slot/action accounting, radiant damage + mark, second-slot-turn
   refusal, invalid target refusal, and disabled state when out of slots.
3. Area spell pilot (`entangle`, `fog_cloud`): preview legality, aim & disarm
   cancellation, invalid aim / individual-target / effect-color / un-aimed
   confirm failures with zero spend, slot/action/concentration/AreaEffect
   accounting, and STR-save `restrained` application.
4. Interruptible ability pilot (`magic_missile`): Shield reaction interruption
   (`PendingDecision`), blocking unrelated actions, single-spend resolution on
   both use & skip, Counterspell reaction interruption (action spent, slot
   preserved), Slow somatic disruption (d4 == 1, action spent, slot preserved),
   and split-target validation failure with zero spend.
5. Shared casting preconditions (`cantrip` slot rejection, class free-use rank
   restriction, component block refusal) and `@measured_playback` preservation.

Rules baseline: rules/SRD_CC_v5.2.pdf; attribution: root NOTICE.
"""
from __future__ import annotations

import ast
import pathlib
import pytest

from combat import apply_kind_stats
from game import GameSession, _hero
from game_ability_dispatch import (
    C5_CASTER_ABILITY_REGISTRY,
    C5_L3_ABILITY_REGISTRY,
    C5_L3_REMAINING_ABILITY_REGISTRY,
    C5_L4_L6_ABILITY_REGISTRY,
    C5_L7_L9_ABILITY_REGISTRY,
    C5_L6_12_ABILITY_REGISTRY,
    C5_MONK_ABILITY_REGISTRY,
    C5_SPECIES_ABILITY_REGISTRY,
    C5_WARLOCK_ABILITY_REGISTRY,
    DEFAULT_ABILITY_REGISTRY,
    DEFAULT_AREA_REGISTRY,
    L2_ABILITY_REGISTRY,
    AbilityResolverRegistry,
    ResolverEntry,
    spend_ability_cast,
)
from game_c5_l3 import C5_L3_CLASS_ABILITIES
from game_status import StatusAbilityMixin
from models import (
    ArmAction,
    CastAction,
    DecideAction,
    SelectAction,
    SettleCombatAction,
    Unit,
    Vec2,
    Vec3,
)
from srd.abilities import ABILITIES, NO_SLOTS_REASON, get_ability
from srd.c5_l3_remaining import (
    L3_EXPLORATION_ONLY_COMBAT_REASONS,
    L3_REMAINING_FOLLOWUPS,
    L3_REMAINING_SPELLS,
)
from srd.c5_l3_spells import C5_L3_FOLLOWUPS, C5_L3_SPELLS
from srd.c5_l4_l6_spells import L4_L6_FOLLOWUPS, L4_L6_SPELLS
from srd.spells_l7_l9 import L7_L9_FOLLOWUPS, L7_L9_SPELLS
from srd.dice import ScriptedRng

BACKEND_DIR = pathlib.Path(__file__).resolve().parents[1]
DISPATCH_FILE = BACKEND_DIR / "game_ability_dispatch.py"


def _make_caster_target_session(
    *,
    abilities: list[str],
    rolls: list[int],
    caster_pos: tuple[int, int] = (7, 7),
    target_pos: tuple[int, int] = (7, 4),
    target_controller: str = "ai",
    target_kind: str = "goblin_spear",
    slots_1: int = 3,
    slots_2: int = 2,
    target_hp: int = 40,
) -> tuple[GameSession, Unit, Unit]:
    game = GameSession(rng=ScriptedRng(rolls))
    caster = _hero("caster", "Lyra", "cleric", caster_pos, "N")
    caster.granted_abilities = list(abilities)
    caster.spell_slots_1 = slots_1
    caster.spell_slots_2 = slots_2
    caster.wisdom = 16
    caster.intelligence = 16
    caster.spellcasting_ability = "WIS"
    caster.action_available = True
    caster.bonus_available = True
    caster.reaction_available = True
    caster.leveled_spell_this_turn = False
    target = apply_kind_stats(
        Unit(
            id="target",
            name="Goblin",
            kind=target_kind,
            controller=target_controller,  # type: ignore[arg-type]
            position=Vec3(x=target_pos[0], y=target_pos[1], z=0),
            facing="S",
        )
    )
    target.creature_type = "humanoid"
    target.hp = target.hp_max = target_hp
    game.units = {caster.id: caster, target.id: target}
    game.apply(SelectAction(unit_id=caster.id))
    return game, caster, target


def _combat_action(state, action_id: str):
    return next((a for a in state.combat_actions if a.id == action_id), None)


def _rng_state(game: GameSession):
    if hasattr(game.rng, "getstate"):
        return game.rng.getstate()
    return tuple(game.rng._rolls)  # type: ignore[attr-defined]


# ---------------------------------------------------------------------------
# 1. Dispatch core boundary, registry order & catalog integrity
# ---------------------------------------------------------------------------


def test_dispatch_module_has_zero_top_level_game_imports() -> None:
    tree = ast.parse(DISPATCH_FILE.read_text(encoding="utf-8"))
    offenders: list[str] = []
    for node in tree.body:
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name == "game" or alias.name.startswith("game_"):
                    offenders.append(alias.name)
        elif isinstance(node, ast.ImportFrom) and node.module:
            if node.module == "game" or node.module.startswith("game_"):
                offenders.append(node.module)
    assert offenders == [], f"Top-level game imports in game_ability_dispatch.py: {offenders}"


def test_default_registries_catalog_integrity_and_pilot_routes() -> None:
    assert DEFAULT_ABILITY_REGISTRY.validate_catalog_ids(ABILITIES.keys()) == []
    assert DEFAULT_AREA_REGISTRY.validate_catalog_ids(ABILITIES.keys()) == []

    ability_routes = DEFAULT_ABILITY_REGISTRY.describe_routes()
    area_routes = DEFAULT_AREA_REGISTRY.describe_routes()
    assert len({r["name"] for r in ability_routes}) == len(ability_routes)
    assert len({r["name"] for r in area_routes}) == len(area_routes)

    guiding_entry = DEFAULT_ABILITY_REGISTRY.lookup(get_ability("guiding_bolt"), phase="core")
    assert guiding_entry is not None
    assert guiding_entry.name == "guiding_bolt"
    assert guiding_entry.pilot is True

    missile_entry = DEFAULT_ABILITY_REGISTRY.lookup(get_ability("magic_missile"), phase="core")
    assert missile_entry is not None
    assert missile_entry.name == "magic_missile"
    assert missile_entry.pilot is True

    for zone_id in ("entangle", "fog_cloud", "web"):
        zone_entry = DEFAULT_AREA_REGISTRY.lookup(get_ability(zone_id), phase="area")
        assert zone_entry is not None
        assert zone_entry.name == "zone_area"
        assert zone_entry.pilot is True


def test_registry_rejects_duplicates_supports_batch_fallthrough_and_replace() -> None:
    registry = AbilityResolverRegistry()
    calls: list[str] = []

    def make_entry(name: str, order: int, result):
        return ResolverEntry(
            name=name,
            phase="mixin",
            order=order,
            match=lambda a: a.id == "guiding_bolt",
            resolve=lambda _s, _c, _a, _t: (calls.append(name), result)[1],
        )

    registry.register(make_entry("first_batch", 10, None))
    registry.register(make_entry("second_batch", 20, "handled"))
    with pytest.raises(ValueError, match="Duplicate ability resolver registration"):
        registry.register(make_entry("first_batch", 30, "other"))

    out = registry.dispatch(None, None, get_ability("guiding_bolt"), [], phase="mixin")
    assert out == "handled"
    assert calls == ["first_batch", "second_batch"]

    calls.clear()
    registry.register(make_entry("first_batch", 5, "migrated"), replace_existing=True)
    out2 = registry.dispatch(None, None, get_ability("guiding_bolt"), [], phase="mixin")
    assert out2 == "migrated"
    assert calls == ["first_batch"]


def test_disabled_catalog_entries_stay_disabled_and_fail_closed() -> None:
    disabled = [ability for ability in ABILITIES.values() if ability.disabled_reason]
    assert disabled, "Expected at least one disabled catalog entry to verify fail-closed guard"
    game, caster, target = _make_caster_target_session(
        abilities=[disabled[0].id],
        rolls=[10] * 20,
    )
    sample = disabled[0]
    before_slots = caster.spell_slots_1
    before_action = caster.action_available
    with pytest.raises(ValueError, match=sample.disabled_reason or ""):
        game._resolve_ability(caster, sample, [target])
    assert caster.spell_slots_1 == before_slots
    assert caster.action_available == before_action


def test_measured_playback_wrapper_preserved_on_dispatch_entry_points() -> None:
    assert hasattr(GameSession._resolve_ability, "__wrapped__")
    assert hasattr(StatusAbilityMixin._cast_status_area, "__wrapped__")


# ---------------------------------------------------------------------------
# 2. Pilot 1: Targeted spell (guiding_bolt)
# ---------------------------------------------------------------------------


def test_pilot_targeted_guiding_bolt_preview_cancel_cast_and_failures() -> None:
    # Attack roll 18 (hit), 4d6 radiant damage (3+4+5+2 = 14)
    game, caster, target = _make_caster_target_session(
        abilities=["guiding_bolt", "fire_bolt"],
        rolls=[18, 3, 4, 5, 2, 10, 10, 10],
        slots_1=1,
        slots_2=1,
    )
    state = game.to_state()
    action_view = _combat_action(state, "guiding_bolt")
    assert action_view is not None and action_view.enabled is True
    assert action_view.category == "spell"
    assert action_view.spell_level == 1

    # Arming previews slot/targets without spending resources or advancing RNG.
    rng_before = _rng_state(game)
    armed = game.apply(ArmAction(unit_id=caster.id, action_id="guiding_bolt"))
    assert armed.armed_action_id == "guiding_bolt"
    assert any(t.unit_id == target.id for t in armed.attackable_unit_ids)
    assert caster.spell_slots_1 == 1
    assert caster.action_available is True
    assert _rng_state(game) == rng_before

    # Disarming cancels cleanly with zero mutation.
    cancelled = game.apply(ArmAction(unit_id=caster.id, action_id=None))
    assert cancelled.armed_action_id is None
    assert caster.spell_slots_1 == 1
    assert caster.action_available is True
    assert _rng_state(game) == rng_before

    # Invalid target fails closed with zero spend or RNG drift.
    with pytest.raises(ValueError, match="Unknown unit"):
        game.apply(CastAction(unit_id=caster.id, ability_id="guiding_bolt", target_id="missing"))
    assert caster.spell_slots_1 == 1
    assert caster.action_available is True
    assert _rng_state(game) == rng_before

    # Valid cast spends 1 slot + 1 Action, deals radiant damage, marks target, queues playback.
    cast_state = game.apply(
        CastAction(unit_id=caster.id, ability_id="guiding_bolt", target_id=target.id)
    )
    assert caster.spell_slots_1 == 0
    assert caster.action_available is False
    assert caster.leveled_spell_this_turn is True
    assert caster.id in game._spell_slot_turn.paid_casts
    assert target.hp == 40 - 14
    assert target.guiding_bolt_advantage_sides > 0
    assert target.guiding_bolt_source_id == caster.id
    assert cast_state.playback is not None

    # Second leveled spell with a slot on the same turn is rejected with zero drift.
    game.apply(SettleCombatAction())
    caster.action_available = True
    rng_after_cast = _rng_state(game)
    with pytest.raises(ValueError):
        game.apply(
            CastAction(
                unit_id=caster.id,
                ability_id="guiding_bolt",
                target_id=target.id,
                slot_level=2,
            )
        )
    assert caster.spell_slots_2 == 1
    assert caster.action_available is True
    assert _rng_state(game) == rng_after_cast


def test_pilot_targeted_guiding_bolt_out_of_slots_is_disabled() -> None:
    game, caster, target = _make_caster_target_session(
        abilities=["guiding_bolt"],
        rolls=[10] * 10,
        slots_1=0,
        slots_2=0,
    )
    view = _combat_action(game.to_state(), "guiding_bolt")
    assert view is not None and view.enabled is False
    assert view.reason == NO_SLOTS_REASON
    with pytest.raises(ValueError, match="unavailable"):
        game.apply(CastAction(unit_id=caster.id, ability_id="guiding_bolt", target_id=target.id))


# ---------------------------------------------------------------------------
# 3. Pilot 2: Area spell (entangle, fog_cloud)
# ---------------------------------------------------------------------------


def test_pilot_area_entangle_preview_cancel_failures_and_resolution() -> None:
    # Target fails STR save (roll 1).
    game, caster, target = _make_caster_target_session(
        abilities=["entangle", "fog_cloud"],
        rolls=[1, 1, 1, 1, 1],
        caster_pos=(7, 7),
        target_pos=(7, 5),
        slots_1=2,
        slots_2=0,
    )
    view = _combat_action(game.to_state(), "entangle")
    assert view is not None and view.enabled is True
    rng_before = _rng_state(game)

    # Confirming without choosing an area fails closed.
    with pytest.raises(ValueError, match="Choose an area first"):
        game.apply(CastAction(unit_id=caster.id, ability_id="entangle", confirm=True))
    assert caster.spell_slots_1 == 2
    assert caster.action_available is True

    # Invalid outline color choice fails closed.
    with pytest.raises(ValueError, match="outline color"):
        game.apply(
            CastAction(
                unit_id=caster.id,
                ability_id="entangle",
                target=Vec2(x=7, y=5),
                effect_color="green",
            )
        )
    assert caster.spell_slots_1 == 2

    # Aiming previews tiles & occupants without spending slot/action/RNG.
    armed = game.apply(ArmAction(unit_id=caster.id, action_id="entangle"))
    assert armed.armed_action_id == "entangle"
    preview = game.apply(
        CastAction(unit_id=caster.id, ability_id="entangle", target=Vec2(x=7, y=5))
    )
    assert preview.ability_tiles
    assert target.id in preview.selected_target_ids
    assert caster.spell_slots_1 == 2
    assert caster.action_available is True
    assert _rng_state(game) == rng_before

    # Disarming cancels cleanly with zero state leak.
    cancelled = game.apply(ArmAction(unit_id=caster.id, action_id=None))
    assert cancelled.armed_action_id is None
    assert game.status_aim is None
    assert caster.spell_slots_1 == 2
    assert caster.concentrating_ability == ""
    assert _rng_state(game) == rng_before

    # Re-aim; selecting individual targets is rejected on zone spells.
    game.apply(CastAction(unit_id=caster.id, ability_id="entangle", target=Vec2(x=7, y=5)))
    with pytest.raises(ValueError, match="individual targets cannot be selected"):
        game.apply(
            CastAction(
                unit_id=caster.id,
                ability_id="entangle",
                confirm=True,
                target_ids=[target.id],
            )
        )
    assert caster.spell_slots_1 == 2
    assert caster.action_available is True

    # Out-of-range aim fails closed.
    with pytest.raises(ValueError, match="Choose a point in range"):
        game.apply(CastAction(unit_id=caster.id, ability_id="entangle", target=Vec2(x=99, y=99)))
    assert caster.spell_slots_1 == 2

    # Valid confirmation spends 1 slot + 1 Action, creates AreaEffect, starts concentration, restrains target.
    result = game.apply(CastAction(unit_id=caster.id, ability_id="entangle", confirm=True))
    assert caster.spell_slots_1 == 1
    assert caster.action_available is False
    assert caster.concentrating_ability == "entangle"
    assert len(caster.area_effects) == 1
    assert caster.area_effects[0].ability_id == "entangle"
    assert "restrained" in target.conditions
    assert result.playback is not None


def test_pilot_area_fog_cloud_creates_area_without_saving_throws() -> None:
    game, caster, _target = _make_caster_target_session(
        abilities=["fog_cloud"],
        rolls=[10] * 10,
        caster_pos=(7, 7),
        target_pos=(7, 4),
        slots_1=1,
    )
    rng_before = _rng_state(game)
    game.apply(CastAction(unit_id=caster.id, ability_id="fog_cloud", target=Vec2(x=7, y=5)))
    game.apply(CastAction(unit_id=caster.id, ability_id="fog_cloud", confirm=True))
    assert caster.spell_slots_1 == 0
    assert caster.action_available is False
    assert caster.concentrating_ability == "fog_cloud"
    assert [a.ability_id for a in caster.area_effects] == ["fog_cloud"]
    assert _rng_state(game) == rng_before


# ---------------------------------------------------------------------------
# 4. Pilot 3: Interruptible ability (magic_missile)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("shield_choice", ["use_1", "skip"])
def test_pilot_interruptible_magic_missile_shield_reaction(shield_choice: str) -> None:
    # 3 darts: 4, 3, 2 => total damage 12 if unshielded, 0 if shielded.
    game, hero, ai_caster = _make_caster_target_session(
        abilities=["shield"],
        rolls=[4, 3, 2, 10, 10],
        slots_1=1,
        slots_2=0,
        target_hp=40,
    )
    hero.hp = hero.hp_max = 40
    hero.reaction_available = True
    ai_caster.name = "Enemy Mage"
    ai_caster.granted_abilities = ["magic_missile"]
    ai_caster.spell_slots_1 = 2
    ai_caster.action_available = True
    ai_caster.leveled_spell_this_turn = False
    game.active_side = "enemy"
    paused = game._resolve_ability(ai_caster, get_ability("magic_missile"), [hero])
    assert paused.pending_decision is not None
    assert ai_caster.spell_slots_1 == 1
    assert ai_caster.action_available is False
    assert hero.hp == 40
    with pytest.raises(ValueError):
        game.apply(SelectAction(unit_id=hero.id))
    resolved = game.apply(
        DecideAction(decision_id=paused.pending_decision.id, option_id=shield_choice)
    )
    assert resolved.pending_decision is None
    if shield_choice == "use_1":
        assert hero.hp == 40
        assert hero.reaction_available is False
        assert hero.spell_slots_1 == 0
    else:
        assert hero.hp == 40 - 12
        assert hero.reaction_available is True


def test_pilot_interruptible_magic_missile_counterspell_and_slow_preserve_slot() -> None:
    # Counterspell interrupts after Action spend, preserving slot and rolling no darts.
    game, caster, target = _make_caster_target_session(
        abilities=["magic_missile"],
        rolls=[4, 4, 4],
        slots_1=2,
        slots_2=0,
    )
    rng_before = _rng_state(game)
    game._offer_counterspell = lambda _caster, _ability: True  # type: ignore[attr-defined]
    game.apply(CastAction(unit_id=caster.id, ability_id="magic_missile", target_id=target.id))
    assert caster.spell_slots_1 == 2
    assert caster.action_available is False
    assert game.armed_action_id is None
    assert target.hp == 40
    assert _rng_state(game) == rng_before

    # Slow somatic disruption (d4 == 1) spends Action, disarms, leaves slot unspent.
    game2, caster2, target2 = _make_caster_target_session(
        abilities=["magic_missile"],
        rolls=[1, 4, 4, 4],
        slots_1=2,
        slots_2=0,
    )
    caster2.conditions.append("slowed")
    state = game2.apply(
        CastAction(unit_id=caster2.id, ability_id="magic_missile", target_id=target2.id)
    )
    assert caster2.spell_slots_1 == 2
    assert caster2.action_available is False
    assert game2.armed_action_id is None
    assert target2.hp == 40
    assert any("Slow disrupts" in entry.text for entry in state.combat_log)


def test_pilot_interruptible_magic_missile_split_failure_zero_mutation() -> None:
    game, caster, target = _make_caster_target_session(
        abilities=["magic_missile"],
        rolls=[4, 4, 4],
        slots_1=2,
    )
    other = apply_kind_stats(
        Unit(
            id="target2",
            name="Goblin 2",
            kind="goblin_spear",
            controller="ai",
            position=Vec3(x=8, y=4, z=0),
            facing="S",
        )
    )
    other.hp = other.hp_max = 20
    game.units[other.id] = other
    caster.magic_missile_split = False
    rng_before = _rng_state(game)
    with pytest.raises(ValueError, match="All three darts must hit one creature"):
        game.apply(
            CastAction(
                unit_id=caster.id,
                ability_id="magic_missile",
                target_ids=[target.id, other.id],
            )
        )
    assert caster.spell_slots_1 == 2
    assert caster.action_available is True
    assert _rng_state(game) == rng_before


# ---------------------------------------------------------------------------
# 5. Shared casting preconditions & spend accounting
# ---------------------------------------------------------------------------


def test_shared_preconditions_cantrip_slot_and_free_use_rank_guards() -> None:
    game, caster, target = _make_caster_target_session(
        abilities=["fire_bolt", "hunters_mark"],
        rolls=[10] * 10,
        slots_1=1,
        slots_2=1,
    )
    with pytest.raises(ValueError, match="Cantrips do not use spell slots"):
        game.apply(
            CastAction(
                unit_id=caster.id,
                ability_id="fire_bolt",
                target_id=target.id,
                slot_level=1,
            )
        )
    caster.feature_uses["hunters_mark_free"] = 1
    with pytest.raises(ValueError, match="base level"):
        game.apply(
            CastAction(
                unit_id=caster.id,
                ability_id="hunters_mark",
                target_id=target.id,
                slot_level=2,
            )
        )
    assert caster.spell_slots_1 == 1
    assert caster.spell_slots_2 == 1
    assert caster.feature_uses["hunters_mark_free"] == 1


def test_spend_ability_cast_blocks_silenced_verbal_spell_with_zero_spend() -> None:
    game, caster, _target = _make_caster_target_session(
        abilities=["guiding_bolt"],
        rolls=[10] * 5,
        slots_1=2,
    )
    caster.conditions.append("silenced")
    with pytest.raises(ValueError):
        spend_ability_cast(game, caster, get_ability("guiding_bolt"))
    assert caster.spell_slots_1 == 2
    assert caster.action_available is True


# ---------------------------------------------------------------------------
# 6. C5b exhaustive catalog resolver reachability & disabled-entry parity
# ---------------------------------------------------------------------------


def test_c5b_every_migrated_ability_id_maps_to_explicit_resolver() -> None:
    """Every C5 L3, L3-remaining, L4-L6, and early Aid ID reaches its own ResolverEntry."""
    # Early phase
    for early_id, expected_name in (("aid", "aid"), ("mass_healing_word", "mass_healing_word")):
        entry = DEFAULT_ABILITY_REGISTRY.lookup(get_ability(early_id), phase="early")
        assert entry is not None and not entry.is_batch, f"Missing early entry for {early_id}"
        assert entry.name == expected_name

    # C5 L3 (excluding counterspell which is a reaction, not cast via _resolve_ability)
    c5_l3_expected = (C5_L3_SPELLS | C5_L3_FOLLOWUPS | C5_L3_CLASS_ABILITIES) - {"counterspell"}
    for ability_id in sorted(c5_l3_expected):
        ability = get_ability(ability_id)
        entry = DEFAULT_ABILITY_REGISTRY.lookup(ability, phase="mixin")
        sub_entry = C5_L3_ABILITY_REGISTRY.lookup(ability, phase="mixin")
        assert entry is not None and not entry.is_batch, f"No specific registry entry for {ability_id}"
        assert entry.group == "c5_l3", f"Unexpected group for {ability_id}: {entry.group}"
        assert sub_entry is not None and sub_entry.name == entry.name

    # C5 L3 remaining (all 22 spells + 5 follow-ups)
    c5_l3_rem_expected = L3_REMAINING_SPELLS | L3_REMAINING_FOLLOWUPS
    for ability_id in sorted(c5_l3_rem_expected):
        ability = get_ability(ability_id)
        entry = DEFAULT_ABILITY_REGISTRY.lookup(ability, phase="mixin")
        sub_entry = C5_L3_REMAINING_ABILITY_REGISTRY.lookup(ability, phase="mixin")
        assert entry is not None and not entry.is_batch, f"No specific registry entry for {ability_id}"
        assert entry.group == "c5_l3_remaining", f"Unexpected group for {ability_id}: {entry.group}"
        assert sub_entry is not None and sub_entry.name == entry.name

    # C5 L4-L6 (all 52 spells + 13 follow-ups)
    c5_l4_l6_expected = L4_L6_SPELLS | L4_L6_FOLLOWUPS
    for ability_id in sorted(c5_l4_l6_expected):
        ability = get_ability(ability_id)
        entry = DEFAULT_ABILITY_REGISTRY.lookup(ability, phase="mixin")
        sub_entry = C5_L4_L6_ABILITY_REGISTRY.lookup(ability, phase="mixin")
        assert entry is not None and not entry.is_batch, f"No specific registry entry for {ability_id}"
        assert entry.group == "c5_l4_l6", f"Unexpected group for {ability_id}: {entry.group}"
        assert sub_entry is not None and sub_entry.name == entry.name

    # C5 L7-L9 (all 35 spells + 10 follow-ups)
    c5_l7_l9_expected = L7_L9_SPELLS | L7_L9_FOLLOWUPS
    for ability_id in sorted(c5_l7_l9_expected):
        ability = get_ability(ability_id)
        entry = DEFAULT_ABILITY_REGISTRY.lookup(ability, phase="mixin")
        sub_entry = C5_L7_L9_ABILITY_REGISTRY.lookup(ability, phase="mixin")
        assert entry is not None and not entry.is_batch, f"No specific registry entry for {ability_id}"
        assert entry.group == "c5_l7_l9", f"Unexpected group for {ability_id}: {entry.group}"
        assert sub_entry is not None and sub_entry.name == entry.name

    # C5 L6-12 active class features
    c5_l6_12_expected = (
        "abjure_foes",
        "brutal_strike",
        "tactical_master",
        "tireless",
        "divine_intervention",
        "natural_recovery_cast",
        "sorcery_incarnate",
    )
    for ability_id in c5_l6_12_expected:
        ability = get_ability(ability_id)
        entry = DEFAULT_ABILITY_REGISTRY.lookup(ability, phase="mixin")
        sub_entry = C5_L6_12_ABILITY_REGISTRY.lookup(ability, phase="mixin")
        assert entry is not None and not entry.is_batch, f"No specific registry entry for {ability_id}"
        assert entry.group == "c5_l6_12"
        assert sub_entry is not None and sub_entry.name == entry.name

    # C5 active species abilities
    for ability_id in (
        "breath_weapon",
        "draconic_flight",
        "stonecunning",
        "clouds_jaunt",
        "large_form",
        "adrenaline_rush",
    ):
        ability = get_ability(ability_id)
        entry = DEFAULT_ABILITY_REGISTRY.lookup(ability, phase="mixin")
        sub_entry = C5_SPECIES_ABILITY_REGISTRY.lookup(ability, phase="mixin")
        assert entry is not None and not entry.is_batch, f"No specific registry entry for {ability_id}"
        assert entry.group == "c5_species"
        assert sub_entry is not None and sub_entry.name == entry.name

    # C5 active Monk abilities
    for ability_id in (
        "martial_arts_strike",
        "flurry_of_blows",
        "patient_defense",
        "step_of_the_wind",
        "uncanny_metabolism",
        "wholeness_of_body",
    ):
        ability = get_ability(ability_id)
        entry = DEFAULT_ABILITY_REGISTRY.lookup(ability, phase="mixin")
        sub_entry = C5_MONK_ABILITY_REGISTRY.lookup(ability, phase="mixin")
        assert entry is not None and not entry.is_batch, f"No specific registry entry for {ability_id}"
        assert entry.group == "c5_monk"
        assert sub_entry is not None and sub_entry.name == entry.name

    # C5 active Warlock/spell abilities
    for ability_id in (
        "eldritch_blast",
        "hex",
        "transfer_hex",
        "phantasmal_force",
        "magical_cunning",
        "pact_of_the_blade",
        "fiendish_resilience",
    ):
        ability = get_ability(ability_id)
        entry = DEFAULT_ABILITY_REGISTRY.lookup(ability, phase="mixin")
        sub_entry = C5_WARLOCK_ABILITY_REGISTRY.lookup(ability, phase="mixin")
        assert entry is not None and not entry.is_batch, f"No specific registry entry for {ability_id}"
        assert entry.group == "c5_warlock"
        assert sub_entry is not None and sub_entry.name == entry.name

    # C5 caster continuations (conditional fallthrough to core)
    for ability_id in ("turn_undead", "sorcerous_burst"):
        ability = get_ability(ability_id)
        entry = DEFAULT_ABILITY_REGISTRY.lookup(ability, phase="mixin")
        sub_entry = C5_CASTER_ABILITY_REGISTRY.lookup(ability, phase="mixin")
        assert entry is not None and not entry.is_batch, f"No specific registry entry for {ability_id}"
        assert entry.group == "c5_caster"
        assert sub_entry is not None and sub_entry.name == entry.name

    # L2 core abilities
    for ability_id in (
        "misty_step",
        "scorching_ray",
        "acid_arrow",
        "hold_person",
        "blur",
        "magic_weapon",
        "barkskin",
        "flame_blade",
        "flame_blade_attack",
        "starry_wisp",
        "lesser_restoration",
        "divine_smite",
        "shining_smite",
        "mind_spike",
        "ray_of_enfeeblement",
        "spiritual_weapon",
        "divine_spark_heal",
        "divine_spark_harm",
        "font_convert_slot",
        "font_create_slot",
        "metamagic_empowered",
        "metamagic_quickened",
        "wild_shape",
        "wild_shape_end",
        "cunning_action_disengage",
    ):
        ability = get_ability(ability_id)
        entry = DEFAULT_ABILITY_REGISTRY.lookup(ability, phase="core")
        sub_entry = L2_ABILITY_REGISTRY.lookup(ability, phase="core")
        assert entry is not None and not entry.is_batch, f"No specific registry entry for {ability_id}"
        assert entry.group == "l2"
        assert sub_entry is not None and sub_entry.name == entry.name

    # Selection status area entries (sleep, color_spray)
    for ability_id in ("sleep", "color_spray"):
        entry = DEFAULT_AREA_REGISTRY.lookup(get_ability(ability_id), phase="area")
        assert entry is not None and not entry.is_batch
        assert entry.name == "selection_status_area"

    # No duplicate catalog_ids across all mixin entries
    seen: dict[str, str] = {}
    for entry in DEFAULT_ABILITY_REGISTRY.entries_for_phase("mixin"):
        for cid in entry.catalog_ids:
            assert cid not in seen, f"Duplicate catalog_id {cid} in {seen[cid]} and {entry.name}"
            seen[cid] = entry.name


def test_c5b_no_coarse_catch_all_entries_for_migrated_mixins() -> None:
    ability_batches = [
        (phase, entry.name)
        for phase in ("early", "mixin", "special", "core")
        for entry in DEFAULT_ABILITY_REGISTRY.entries_for_phase(phase)
        if entry.is_batch
    ]
    area_batches = [
        entry.name
        for entry in DEFAULT_AREA_REGISTRY.entries_for_phase("area")
        if entry.is_batch
    ]
    assert ability_batches == []
    assert area_batches == []


def test_c5b_all_disabled_catalog_entries_remain_disabled_and_fail_closed() -> None:
    disabled = [ability for ability in ABILITIES.values() if ability.disabled_reason]
    assert len(disabled) >= 18
    for sample in disabled:
        game, caster, target = _make_caster_target_session(
            abilities=[sample.id],
            rolls=[10] * 10,
        )
        rng_before = _rng_state(game)
        slots_before = (caster.spell_slots_1, caster.spell_slots_2)
        action_before = (caster.action_available, caster.bonus_available)
        with pytest.raises(ValueError):
            game._resolve_ability(caster, sample, [target])
        assert (caster.spell_slots_1, caster.spell_slots_2) == slots_before
        assert (caster.action_available, caster.bonus_available) == action_before
        assert _rng_state(game) == rng_before


def test_c5b_exploration_only_c5_spells_fail_closed_with_exact_reasons() -> None:
    for ability_id, expected_reason in sorted(L3_EXPLORATION_ONLY_COMBAT_REASONS.items()):
        game, caster, target = _make_caster_target_session(
            abilities=[ability_id],
            rolls=[10] * 5,
        )
        with pytest.raises(ValueError) as exc:
            game._resolve_c5_l3_remaining_ability(caster, get_ability(ability_id), [target])
        assert expected_reason in str(exc.value)
        assert caster.action_available is True

    for ability_id in ("legend_lore", "raise_dead", "heroes_feast"):
        game, caster, target = _make_caster_target_session(
            abilities=[ability_id],
            rolls=[10] * 5,
        )
        with pytest.raises(ValueError):
            game._resolve_c5_l4_l6_ability(caster, get_ability(ability_id), [target])
        assert caster.action_available is True


def test_c5b_aid_early_dispatch_preserved_through_mixin_and_registry(monkeypatch) -> None:
    """Verify Aid reaches the early registry once and non-Aid falls through cleanly.

    Covers both live `GameSession` (where `C5AidMixin._resolve_ability` is retired)
    and standalone non-`GameSession` composition via `StandaloneAidResolverAdapter`
    / `dispatch_aid_early`.
    """
    from dataclasses import replace

    from game_ability_dispatch import dispatch_aid_early
    from game_c5_aid import C5AidMixin, StandaloneAidResolverAdapter

    assert "_resolve_ability" not in C5AidMixin.__dict__
    assert StandaloneAidResolverAdapter not in GameSession.__mro__

    # 1. Standalone non-GameSession composition via StandaloneAidResolverAdapter
    #    and direct dispatch_aid_early entry.
    early_calls: list[str] = []
    real_dispatch = DEFAULT_ABILITY_REGISTRY.dispatch

    def _counting_dispatch(session, caster, ability, targets, *, phase):
        if phase == "early":
            early_calls.append(ability.id)
        return real_dispatch(session, caster, ability, targets, phase=phase)

    monkeypatch.setattr(DEFAULT_ABILITY_REGISTRY, "dispatch", _counting_dispatch)

    class _DummyBase:
        def _resolve_ability(self, _caster, ability, _targets):
            return f"super_called:{ability.id}"

    class _Composed(StandaloneAidResolverAdapter, C5AidMixin, _DummyBase):
        def _resolve_aid(self, _caster, ability, _targets):
            return f"aid_resolved:{ability.id}"

    composed = _Composed()
    assert composed._resolve_ability(None, get_ability("aid"), []) == "aid_resolved:aid"
    assert early_calls == ["aid"]

    # Non-Aid abilities (including another early-phase spell) fall through to base.
    assert composed._resolve_ability(None, get_ability("fire_bolt"), []) == "super_called:fire_bolt"
    assert (
        composed._resolve_ability(None, get_ability("mass_healing_word"), [])
        == "super_called:mass_healing_word"
    )
    assert early_calls == ["aid"]

    # Direct explicit early entry resolves Aid once and returns None for non-Aid.
    assert dispatch_aid_early(composed, None, get_ability("aid"), []) == "aid_resolved:aid"
    assert early_calls == ["aid", "aid"]
    assert dispatch_aid_early(composed, None, get_ability("fire_bolt"), []) is None
    assert early_calls == ["aid", "aid"]

    # 2. Live GameSession: Aid reaches early registry once; non-Aid falls through.
    early_calls.clear()
    game, caster, ally = _make_caster_target_session(
        abilities=["aid", "fire_bolt"],
        rolls=[15, 4],
        target_controller="player",
        target_kind="fighter",
        slots_2=2,
        target_hp=20,
    )
    aid_calls = 0
    real_resolve_aid = game._resolve_aid

    def _counting_resolve_aid(c, a, t):
        nonlocal aid_calls
        aid_calls += 1
        return real_resolve_aid(c, a, t)

    monkeypatch.setattr(game, "_resolve_aid", _counting_resolve_aid)
    aid_spell = replace(get_ability("aid"), slot_level=2, paid_slot_level=2)
    game._resolve_ability(caster, aid_spell, [ally])
    assert aid_calls == 1
    assert early_calls == ["aid"]
    assert ally.hp_max == 25

    early_calls.clear()
    enemy = apply_kind_stats(
        Unit(
            id="enemy",
            name="Goblin",
            kind="goblin_spear",
            controller="ai",
            position=Vec3(x=7, y=5, z=0),
            facing="S",
        )
    )
    enemy.hp = enemy.hp_max = 20
    game.units[enemy.id] = enemy
    caster.action_available = True
    game._resolve_ability(caster, get_ability("fire_bolt"), [enemy])
    assert aid_calls == 1
    assert early_calls == ["fire_bolt"]
