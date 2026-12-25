"""TKT-87: Hallow (Level 5 Abjuration, Cleric).

Grounded strictly in Spell Descriptions -> Hallow (pp. 138-139) and Longer
Casting Times (p. 105), rules/SRD_CC_v5.2.pdf (SRD 5.2); attribution in
repo-root NOTICE. Adaptation contract: docs/c5-l4-l6-spell-adaptations.md (A1 + A4).
"""
from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from adventure.world_spells_l4_l6.hallow import (
    active_hallow_ward,
    can_enter_hallow,
    can_exit_hallow_by_teleport,
    cast_hallow,
    dispel_hallow,
    enter_hallowed_area,
    hallow_area_rules,
    leave_hallowed_area,
    utility_actions,
)
from combat import apply_kind_stats
from game import GameSession, _hero
from models import CastAction, SelectAction, Unit, Vec3
from srd import spell_access
from srd.abilities import get_ability
from srd.dice import ScriptedRng
from srd.spells_l4_l6.hallow import (
    CLASS_LIST_ENTRIES,
    HALLOW_CASTING_ROUNDS,
    HALLOW_COST_GP,
    HALLOW_EXTRA_EFFECTS,
    HALLOW_WARD_TYPES,
    validate_hallow_config,
)


class _StubWorldSession:
    """Minimal deterministic world session matching W5L4L6SpellsWorld's clock/currency/flags API."""

    def __init__(self, *, location_id: str = "loc.chapel", currency: int = 2500, elapsed_rounds: int = 100):
        self.location_id = location_id
        self.currency = currency
        self.elapsed_rounds = elapsed_rounds
        self.equipment_state: dict = {}
        self.flags: set[str] = set()
        self.log: list[str] = []

    def _w5_slot_status(self, caster: Unit, min_level: int):
        from srd.c5_l4_l6_spells import available_l4_l6_ranks
        ranks = available_l4_l6_ranks(caster, min_level)
        if ranks:
            return True, None, f"L{ranks[0]} slot"
        return False, f"No level {min_level}+ spell slots remaining.", f"L{min_level}+ slot"

    def _w5_gp_afford(self, gp: int, item_label: str):
        if self.currency >= gp:
            return True, None, f"{gp} gp"
        return False, f"Requires {item_label} worth {gp} gp (consumed by the spell).", f"{gp} gp"

    def _w5_gp_spend(self, gp: int, item_label: str) -> str:
        ok, reason, label = self._w5_gp_afford(gp, item_label)
        if not ok:
            raise ValueError(reason)
        self.currency -= gp
        return label

    def advance_time(self, rounds: int) -> None:
        self.elapsed_rounds += rounds

    def snapshot_json(self) -> str:
        return json.dumps({
            "location_id": self.location_id,
            "currency": self.currency,
            "elapsed_rounds": self.elapsed_rounds,
            "equipment_state": self.equipment_state,
        })

    @classmethod
    def restore_json(cls, payload: str) -> "_StubWorldSession":
        data = json.loads(payload)
        s = cls(
            location_id=data["location_id"],
            currency=data["currency"],
            elapsed_rounds=data["elapsed_rounds"],
        )
        s.equipment_state = data["equipment_state"]
        return s


def _make_cleric(*, slot5: int = 2, slot6: int = 1) -> Unit:
    cleric = _hero("cleric-1", "Dawn", "cleric", (4, 4), "N")
    cleric.class_level = 11
    cleric.spell_slots_5 = slot5
    cleric.spell_slots_5_max = max(slot5, 1)
    cleric.spell_slots_6 = slot6
    cleric.spell_slots_6_max = max(slot6, 1)
    cleric.granted_abilities = [*cleric.granted_abilities, "hallow"]
    return cleric


def _make_creature(uid: str, name: str, creature_type: str, *, resistances: list[str] | None = None) -> Unit:
    u = apply_kind_stats(
        Unit(
            id=uid,
            name=name,
            kind="goblin_spear",
            controller="ai",
            position=Vec3(x=6, y=6, z=0),
            facing="S",
        )
    )
    u.creature_type = creature_type
    u.damage_resistances = list(resistances or [])
    return u


# ---------------------------------------------------------------------------
# AC1: Cost, creature exclusions, extra effects & overlapping area rejection
# ---------------------------------------------------------------------------


def test_hallow_cast_cost_exclusions_extra_effects_and_overlap_rejection():
    """Hallow (p. 138): 24h cast, 1,000 GP incense, L5+ slot, overlap fails before spend."""
    world = _StubWorldSession(location_id="loc.sanctum", currency=2500, elapsed_rounds=50)
    cleric = _make_cleric(slot5=2)

    ward = cast_hallow(
        world,
        cleric,
        excluded_types=["fiend", "undead", "aberration"],
        extra_effect="resistance",
        affected_types=["humanoid"],
        damage_type="necrotic",
        radius_feet=60,
        units={cleric.id: cleric},
    )
    assert ward["excluded_types"] == ["aberration", "fiend", "undead"]
    assert ward["extra_effect"] == "resistance"
    assert ward["damage_type"] == "necrotic"
    assert cleric.spell_slots_5 == 1
    assert world.currency == 2500 - HALLOW_COST_GP
    assert world.elapsed_rounds == 50 + HALLOW_CASTING_ROUNDS
    assert "necrotic" in cleric.damage_resistances

    # Overlapping cast in the same Hallowed area fails BEFORE spending slot, GP, or clock!
    with pytest.raises(ValueError, match="already under the effect of Hallow"):
        cast_hallow(world, cleric, excluded_types=["fey"], extra_effect="daylight")
    assert cleric.spell_slots_5 == 1
    assert world.currency == 1500
    assert world.elapsed_rounds == 50 + HALLOW_CASTING_ROUNDS

    # World utility action shows disabled when current location is already hallowed.
    rows = utility_actions(world, {cleric.id: cleric})
    assert len(rows) == 1
    assert rows[0].enabled is False
    assert "already under the effect of Hallow" in (rows[0].reason or "")


# ---------------------------------------------------------------------------
# AC2: Entry/departure (matching vs exempt), save/reload & dispel with 0 residue
# ---------------------------------------------------------------------------


def test_hallow_entry_departure_matching_vs_exempt_save_reload_and_dispel():
    """Hallow (pp. 138-139): entry/departure, reload persistence, dispel leaves zero residue."""
    world = _StubWorldSession(location_id="loc.crypt", currency=1500, elapsed_rounds=10)
    cleric = _make_cleric(slot5=1)
    cast_hallow(
        world,
        cleric,
        excluded_types=["undead", "fiend"],
        extra_effect="resistance",
        affected_types=["humanoid"],
        damage_type="fire",
    )

    # Save & reload world flags across JSON serialization (single world clock preserved).
    reloaded = _StubWorldSession.restore_json(world.snapshot_json())
    assert active_hallow_ward(reloaded, "loc.crypt") is not None
    assert reloaded.elapsed_rounds == 10 + HALLOW_CASTING_ROUNDS

    # 1. Excluded creature (Undead) cannot willingly enter.
    undead = _make_creature("u1", "Skeleton", "undead")
    ok, reason = can_enter_hallow(reloaded, undead, "loc.crypt")
    assert ok is False and "undead" in (reason or "").lower()
    with pytest.raises(ValueError, match="bars undead"):
        enter_hallowed_area(reloaded, undead, "loc.crypt")
    assert "hallow_active" not in undead.spell_modifiers

    # 2. Matching exempt creature (Humanoid with innate cold resistance + fiend-sourced frightened):
    #    gains fire resistance and has fiend-sourced frightened suppressed while inside.
    ally = _make_creature("a1", "Guard", "humanoid", resistances=["cold"])
    ally.conditions.append("frightened")
    ally.spell_modifiers["frightened_source_type"] = "fiend"
    enter_hallowed_area(reloaded, ally, "loc.crypt")
    assert "fire" in ally.damage_resistances and "cold" in ally.damage_resistances
    assert "frightened" not in ally.conditions

    # 3. Non-matching allowed creature (Beast): enters freely without gaining humanoid-only resistance.
    wolf = _make_creature("b1", "Wolf", "beast")
    enter_hallowed_area(reloaded, wolf, "loc.crypt")
    assert "fire" not in wolf.damage_resistances

    # 4. Departure removes ONLY Hallow-added modifiers (innate cold resistance intact, zero residue).
    leave_hallowed_area(ally)
    assert "fire" not in ally.damage_resistances
    assert "cold" in ally.damage_resistances
    assert "frightened" in ally.conditions  # Suppressed condition returns outside ward.
    assert "hallow_active" not in ally.spell_modifiers

    # 5. Re-enter, then dispel: ward removed and zero residual modifiers remain.
    enter_hallowed_area(reloaded, ally, "loc.crypt")
    assert "fire" in ally.damage_resistances
    assert dispel_hallow(reloaded, "loc.crypt", units={ally.id: ally, wolf.id: wolf}) is True
    assert active_hallow_ward(reloaded, "loc.crypt") is None
    assert "fire" not in ally.damage_resistances
    assert "cold" in ally.damage_resistances
    assert "hallow_active" not in ally.spell_modifiers
    assert "hallow_active" not in wolf.spell_modifiers
    # Previously barred Undead can now enter after dispel!
    assert can_enter_hallow(reloaded, undead, "loc.crypt") == (True, None)


def test_hallow_all_ten_srd_extra_effects_and_validation():
    """Verify all 10 exact SRD 5.2 Extra Effects (pp. 138-139) and validation guards."""
    assert set(HALLOW_WARD_TYPES) == {"aberration", "celestial", "elemental", "fey", "fiend", "undead"}
    assert len(HALLOW_EXTRA_EFFECTS) == 10
    for effect in HALLOW_EXTRA_EFFECTS:
        dmg = "radiant" if effect in {"resistance", "vulnerability"} else ""
        cfg = validate_hallow_config(excluded_types=["fiend"], extra_effect=effect, damage_type=dmg)
        assert cfg["extra_effect"] == effect

    # Exercise Extradimensional Interference, Darkness, Daylight, Peaceful Rest, Silence, Fear, Vulnerability.
    world = _StubWorldSession(location_id="loc.gate", currency=5000)
    cleric = _make_cleric(slot5=3)
    cast_hallow(
        world,
        cleric,
        excluded_types=["fiend"],
        extra_effect="extradimensional_interference",
        affected_types=["humanoid"],
    )
    hum = _make_creature("h1", "Scout", "humanoid")
    assert can_enter_hallow(world, hum, "loc.gate", teleport=True)[0] is False
    assert can_exit_hallow_by_teleport(world, hum, "loc.gate")[0] is False
    assert can_enter_hallow(world, hum, "loc.gate", teleport=False)[0] is True

    dispel_hallow(world, "loc.gate")
    cast_hallow(world, cleric, excluded_types=["undead"], extra_effect="darkness", slot_level=6)
    rules = hallow_area_rules(world, "loc.gate")
    assert rules["lighting"] == "dark" and rules["blocks_light_below_level"] == 6

    dispel_hallow(world, "loc.gate")
    cast_hallow(world, cleric, excluded_types=["undead"], extra_effect="peaceful_rest")
    assert hallow_area_rules(world, "loc.gate")["blocks_undead_animation"] is True

    # Invalid configs rejected cleanly.
    with pytest.raises(ValueError, match="damage type"):
        validate_hallow_config(excluded_types=["undead"], extra_effect="vulnerability", damage_type="")
    with pytest.raises(ValueError, match="radius"):
        validate_hallow_config(excluded_types=["undead"], extra_effect="silence", radius_feet=65)
    with pytest.raises(ValueError, match="ward types"):
        validate_hallow_config(excluded_types=["humanoid"], extra_effect="silence")


# ---------------------------------------------------------------------------
# AC3: Eligible Cleric access, combat restriction & atomic refusals
# ---------------------------------------------------------------------------


def test_hallow_eligible_cleric_access_combat_restriction_and_atomic_refusals(monkeypatch):
    """Hallow (p. 138, p. 105): Cleric L9+ access, combat restricted, atomic GP/slot refusals."""
    monkeypatch.setitem(spell_access.SPELLS, "hallow", CLASS_LIST_ENTRIES["hallow"])
    assert "hallow" in spell_access.eligible("cleric", 9)
    assert "hallow" not in spell_access.eligible("cleric", 8)
    assert "hallow" not in spell_access.eligible("wizard", 9)
    assert "hallow" not in spell_access.eligible("druid", 9)

    # 1. Combat-restricted due to 24-hour casting time (zero spend).
    game = GameSession(rng=ScriptedRng([10, 10]))
    game.deployment_pending = False
    game.show_deployment_zone = False
    cleric = _make_cleric(slot5=1)
    game.units = {cleric.id: cleric}
    game.active_side = "player"
    game.apply(SelectAction(unit_id=cleric.id))
    assert get_ability("hallow").disabled_reason is not None
    with pytest.raises(ValueError, match="24-hour"):
        game.apply(CastAction(unit_id=cleric.id, ability_id="hallow"))
    assert cleric.spell_slots_5 == 1
    assert cleric.action_available is True

    # 2. Insufficient GP (< 1,000 GP incense) rejects BEFORE spending slot or clock.
    poor_world = _StubWorldSession(location_id="loc.ruin", currency=999, elapsed_rounds=20)
    with pytest.raises(ValueError, match="1000 gp"):
        cast_hallow(poor_world, cleric, excluded_types=["undead"], extra_effect="courage")
    assert cleric.spell_slots_5 == 1
    assert poor_world.currency == 999
    assert poor_world.elapsed_rounds == 20
    assert active_hallow_ward(poor_world, "loc.ruin") is None

    # 3. Missing 5th+ slot rejects BEFORE spending GP or clock.
    rich_world = _StubWorldSession(location_id="loc.ruin", currency=2000, elapsed_rounds=20)
    cleric.spell_slots_5 = 0
    cleric.spell_slots_6 = 0
    with pytest.raises(ValueError, match="level 5"):
        cast_hallow(rich_world, cleric, excluded_types=["undead"], extra_effect="courage")
    assert rich_world.currency == 2000
    assert rich_world.elapsed_rounds == 20
    assert active_hallow_ward(rich_world, "loc.ruin") is None


def test_hallow_live_world_travel_reload_and_start_combat_integration():
    """TKT-87 r2: Live WorldSession travel, departure, reload re-entry, barred entry, and _start_combat."""
    from adventure.catalog import load_adventure
    from adventure.world import WorldSession
    from models import CharacterDraft, WorldSnapshot
    from srd.c5_l4_l6_spells import set_spell_slots
    from srd.character import finalize_character

    adv = load_adventure("drowned_mill")
    cleric = finalize_character(
        CharacterDraft(
            name="Dawn",
            class_id="cleric",
            species_id="human",
            background_id="acolyte",
            divine_order="thaumaturge",
        )
    )
    cleric.class_level = 9
    cleric.subclass = "life_domain"
    cleric.hp = 66
    cleric.hp_max = 66
    world = WorldSession(adv, party=[cleric], rng=ScriptedRng([10] * 20))
    world.currency = 30000  # 3,000 gp in silver pieces (10 sp = 1 gp)
    hero = world._resource_units()[cleric.id]
    hero.granted_abilities = [*hero.granted_abilities, "hallow"]
    set_spell_slots(hero, 5, 2)

    # 1. Cast Hallow at loc.mill_floor (resistance: fire for humanoid; exclude undead/fiend).
    cast_hallow(
        world,
        hero,
        excluded_types=["undead", "fiend"],
        extra_effect="resistance",
        affected_types=["humanoid"],
        damage_type="fire",
        units=world._resource_units(),
    )
    assert "fire" in hero.damage_resistances
    assert hero.spell_modifiers["hallow_active"]["location_id"] == "loc.mill_floor"

    # 2. Live WorldSession._travel out of loc.mill_floor -> loc.loft strips Hallow modifiers!
    world._travel("loc.loft")
    assert world.location_id == "loc.loft"
    assert "fire" not in hero.damage_resistances
    assert "hallow_active" not in hero.spell_modifiers

    # 3. Save & reload via WorldSnapshot JSON round-trip.
    saved = WorldSnapshot.model_validate_json(world.snapshot().model_dump_json())
    reloaded = WorldSession(load_adventure("drowned_mill"), party=[cleric], snapshot=saved)
    r_hero = reloaded._resource_units()[cleric.id]
    assert reloaded.location_id == "loc.loft"
    assert active_hallow_ward(reloaded, "loc.mill_floor") is not None
    assert "fire" not in r_hero.damage_resistances

    # 4. Excluded creature type is barred from live travel back into loc.mill_floor (atomic).
    r_hero.creature_type = "undead"
    before_round = reloaded.elapsed_rounds
    with pytest.raises(ValueError, match="bars undead"):
        reloaded._travel("loc.mill_floor")
    assert reloaded.location_id == "loc.loft"
    assert reloaded.elapsed_rounds == before_round
    assert "hallow_active" not in r_hero.spell_modifiers

    # 5. Matching humanoid re-enters loc.mill_floor via live _travel -> Hallow auto-reapplies!
    r_hero.creature_type = "humanoid"
    reloaded._travel("loc.mill_floor")
    assert reloaded.location_id == "loc.mill_floor"
    assert "fire" in r_hero.damage_resistances
    assert r_hero.spell_modifiers["hallow_active"]["location_id"] == "loc.mill_floor"

    # 6. Dispel strips modifiers with zero residue.
    assert dispel_hallow(reloaded, "loc.mill_floor", units=reloaded._resource_units()) is True
    assert "fire" not in r_hero.damage_resistances
    assert "hallow_active" not in r_hero.spell_modifiers

    # 7. Live WorldSession._start_combat at a Hallowed encounter location applies ward & rules!
    reloaded.currency = 20000  # 2,000 gp in silver pieces
    set_spell_slots(r_hero, 5, 1)
    cast_hallow(
        reloaded,
        r_hero,
        excluded_types=["fiend"],
        extra_effect="resistance",
        affected_types=["humanoid"],
        damage_type="necrotic",
        location_id="loc.grain_store",
    )
    enc_dogs = next(e for e in reloaded.ir.encounters if e.location == "loc.grain_store")
    reloaded._start_combat(enc_dogs)
    assert reloaded.mode == "combat"
    assert reloaded.game.hallow_rules["hallowed"] is True
    assert reloaded.game.hallow_rules["extra_effect"] == "resistance"
    combat_hero = reloaded.game.units[cleric.id]
    assert "necrotic" in combat_hero.damage_resistances
    assert combat_hero.spell_modifiers["hallow_active"]["location_id"] == "loc.grain_store"
    # Non-humanoid enemy (beast dogs) does NOT get humanoid-only necrotic resistance.
    ai_units = [u for u in reloaded.game.units.values() if u.controller == "ai"]
    assert ai_units and all("necrotic" not in u.damage_resistances for u in ai_units)
