"""Tests for Commune with Nature (TKT-83).

Grounded in:
  - Spell Descriptions -> Commune with Nature, rules/SRD_CC_v5.2.pdf, pp. 116-117
  - Longer Casting Times & Rituals, rules/SRD_CC_v5.2.pdf, p. 105
  - Adaptation contract A2 in docs/c5-l4-l6-spell-adaptations.md
"""
from __future__ import annotations

from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from adventure.catalog import load_adventure
from adventure.world import WorldSession
from adventure.world_spells_l4_l6.commune_with_nature import (
    cast_commune_with_nature_in_world,
    derive_environment_kind,
    handle_action,
    utility_actions,
)
from models import CharacterDraft, Unit, Vec3, WorldDoAction
from srd.abilities import ABILITIES
from srd.character import finalize_character
from srd.c5_l4_l6_spells import get_spell_slots, set_spell_slots
from srd.spell_matrix import load_facts, load_rows, validate_structure
from srd.spells_l4_l6.commune_with_nature import (
    CLASS_LIST_ENTRIES,
    COMMUNE_WITH_NATURE_ID,
    COMMUNE_WITH_NATURE_PAID_ROUNDS,
    COMMUNE_WITH_NATURE_RITUAL_ROUNDS,
    OUTDOOR_RADIUS_FEET,
    SPELL_SPEC,
    TerritoryFact,
    UNDERGROUND_RADIUS_FEET,
    radius_for_environment,
    validate_fact_choices,
)


def _druid(*, slots_l5: int = 1) -> Unit:
    u = Unit(
        id="druid-1",
        name="Mira",
        kind="woodland_druid",
        controller="player",
        position=Vec3(x=0, y=0, z=0),
        class_kit="druid",
        class_level=9,
        hp=60,
        hp_max=60,
        granted_abilities=[COMMUNE_WITH_NATURE_ID],
    )
    set_spell_slots(u, 5, slots_l5)
    return u


def test_metadata_auto_discovery_and_matrix_structure():
    """Auto-discovery registers combat-restricted Commune with Nature (Druid/Ranger) and matrix passes."""
    assert SPELL_SPEC.id == COMMUNE_WITH_NATURE_ID
    assert SPELL_SPEC.level == 5
    assert SPELL_SPEC.school == "divination"
    assert SPELL_SPEC.srd_page == 116
    assert SPELL_SPEC.casting_time == "1 minute or Ritual"
    assert CLASS_LIST_ENTRIES[COMMUNE_WITH_NATURE_ID]["classes"] == ["druid", "ranger"]
    assert COMMUNE_WITH_NATURE_ID in ABILITIES
    assert ABILITIES[COMMUNE_WITH_NATURE_ID].disabled_reason is not None

    facts = load_facts()
    rows = load_rows()
    problems = [p for p in validate_structure(facts, rows) if p.startswith(f"{COMMUNE_WITH_NATURE_ID}:")]
    assert problems == []
    assert rows[COMMUNE_WITH_NATURE_ID]["status"] == "implemented"


def test_fact_choices_limit_and_environment_distinction():
    """AC1: enforces 3-fact limit, distinct permitted categories, and outdoor/underground/built rules."""
    assert radius_for_environment("outdoor") == OUTDOOR_RADIUS_FEET == 15840
    assert radius_for_environment("natural_underground") == UNDERGROUND_RADIUS_FEET == 300
    with pytest.raises(ValueError, match="replaced by construction"):
        radius_for_environment("built")

    # 3 distinct permitted choices pass.
    assert validate_fact_choices(["settlements", "bodies_of_water", "prevalent_beast"]) == (
        "settlements",
        "bodies_of_water",
        "prevalent_beast",
    )
    # >3 choices, 0 choices, duplicates, and unknown categories rejected.
    with pytest.raises(ValueError, match="at most 3"):
        validate_fact_choices(["settlements", "portals", "bodies_of_water", "prevalent_plant"])
    with pytest.raises(ValueError, match="up to three"):
        validate_fact_choices([])
    with pytest.raises(ValueError, match="distinct"):
        validate_fact_choices(["settlements", "settlements"])
    with pytest.raises(ValueError, match="Unknown Commune with Nature fact category"):
        validate_fact_choices(["secret_password"])


def test_radius_filtering_ritual_timing_and_hidden_unrelated_locations():
    """AC2: facts match location & radius (3mi vs 300ft), Ritual takes 11m/0 slots, unrelated hidden."""
    druid = _druid(slots_l5=1)
    authored = [
        TerritoryFact("bodies_of_water", "Underground spring 180 ft north.", 180, "cavern_alpha"),
        TerritoryFact("settlements", "Surface town 2,000 ft away.", 2000, "cavern_alpha"),
        TerritoryFact("powerful_creature", "CR 11 Fey lurks 250 ft east.", 250, "cavern_alpha"),
        TerritoryFact("powerful_creature", "Second CR 12 Fiend 290 ft west.", 290, "cavern_alpha"),
        TerritoryFact("portals", "Unrelated distant region portal.", 100, "other_region_secret"),
    ]

    # Natural underground (300-ft radius) cast as Ritual: 0 slots spent, 110 rounds (11 min).
    clock: list[int] = []
    report_ug = cast_commune_with_nature_in_world(
        druid,
        region_id="cavern_alpha",
        environment="natural_underground",
        choices=["bodies_of_water", "settlements", "powerful_creature"],
        facts=authored,
        ritual=True,
        clock_advance_cb=clock.append,
    )
    assert get_spell_slots(druid, 5) == 1  # Ritual spends 0 slots!
    assert clock == [COMMUNE_WITH_NATURE_RITUAL_ROUNDS]
    assert report_ug.radius_feet == 300
    assert report_ug.facts["bodies_of_water"] == ["Underground spring 180 ft north."]
    # 2,000 ft settlement is OUTSIDE the 300-ft underground radius -> hidden!
    assert "Surface town" not in " ".join(report_ug.facts["settlements"])
    # SRD p. 117: location of ONE CR 10+ creature only.
    assert len(report_ug.facts["powerful_creature"]) == 1

    # Outdoor (3-mile radius) paid cast: spends 1 L5 slot, 10 rounds (1 min); reveals 2,000 ft town,
    # still hides unrelated `other_region_secret` portal!
    report_out = cast_commune_with_nature_in_world(
        druid,
        region_id="cavern_alpha",
        environment="outdoor",
        choices=["settlements", "portals", "bodies_of_water"],
        facts=authored,
        ritual=False,
        clock_advance_cb=clock.append,
    )
    assert get_spell_slots(druid, 5) == 0
    assert clock[-1] == COMMUNE_WITH_NATURE_PAID_ROUNDS
    assert report_out.facts["settlements"] == ["Surface town 2,000 ft away."]
    assert "Unrelated distant" not in " ".join(report_out.facts["portals"])


def test_world_session_route_cost_rejection_and_cancellation():
    """AC3: playable WorldSession route (drowned_mill), atomic rejections, and cancel before spend."""
    world = WorldSession(ir=load_adventure("drowned_mill"))
    druid = _druid(slots_l5=1)
    actions = utility_actions(world, [druid])
    assert any(a.id.endswith(":open") and a.enabled for a in actions)

    # Cancel spends neither slot nor clock.
    before_rounds = world.elapsed_rounds
    assert handle_action(
        world,
        f"spell-w5:{COMMUNE_WITH_NATURE_ID}:{druid.id}:cancel",
        spell_id=COMMUNE_WITH_NATURE_ID,
        caster=druid,
    ) is True
    assert get_spell_slots(druid, 5) == 1
    assert world.elapsed_rounds == before_rounds

    # Built environment rejects atomically before spending slot or advancing clock.
    with pytest.raises(ValueError, match="replaced by construction"):
        cast_commune_with_nature_in_world(
            druid,
            region_id="drowned_mill",
            environment="built",
            choices=["settlements", "bodies_of_water", "prevalent_plant"],
        )
    assert get_spell_slots(druid, 5) == 1

    # Real WorldSession Ritual action advances clock by 110 rounds and populates truthful facts.
    assert handle_action(
        world,
        f"spell-w5:{COMMUNE_WITH_NATURE_ID}:{druid.id}:ritual:settlements,bodies_of_water,prevalent_plant",
        spell_id=COMMUNE_WITH_NATURE_ID,
        caster=druid,
    ) is True
    assert get_spell_slots(druid, 5) == 1
    assert world.elapsed_rounds == before_rounds + COMMUNE_WITH_NATURE_RITUAL_ROUNDS
    assert "Hollowbeck" in " ".join(world.last_commune_with_nature.facts["settlements"])

    # Missing L5+ slot rejects paid cast atomically without advancing clock.
    set_spell_slots(druid, 5, 0)
    with pytest.raises(ValueError, match="no level 5\\+ spell slot"):
        cast_commune_with_nature_in_world(
            druid,
            region_id="drowned_mill",
            environment="outdoor",
            choices=["settlements"],
            ritual=False,
        )


def test_live_world_do_action_custom_fact_selection_and_environment_derivation():
    """Rework regression: players pick any 3 permitted facts via WorldDoAction and environment derives from real IR locations."""
    rec = finalize_character(
        CharacterDraft(name="Mira", species_id="human", background_id="sage", class_id="druid")
    )

    # 1) Hollowbeck distinguishes built village vs outdoor grounds vs natural underground mine!
    hb = WorldSession(ir=load_adventure("hollowbeck"), party=[rec])
    druid = hb._resource_units()[rec.id]
    druid.class_level = 9
    druid.spell_slots_5 = 2
    druid.spell_slots_5_max = 2
    druid.granted_abilities.append(COMMUNE_WITH_NATURE_ID)

    # Village tavern/street -> built (ineligible per SRD p. 117)
    hb.location_id = "loc.tavern"
    assert derive_environment_kind(hb) == "built"
    built_rows = [r for r in hb._w5_l4_l6_utility_actions() if r.id.startswith(f"spell-w5:{COMMUNE_WITH_NATURE_ID}:")]
    assert len(built_rows) == 1 and built_rows[0].enabled is False and "construction" in (built_rows[0].reason or "")

    # Cemetery grounds -> outdoor (3-mile radius)
    hb.location_id = "loc.grounds"
    assert derive_environment_kind(hb) == "outdoor"

    # Flooded mine drift -> natural_underground (300-ft radius)
    hb.location_id = "loc.m3"
    assert derive_environment_kind(hb) == "natural_underground"

    # 2) Interactive open -> toggle 3 non-default facts (portals, powerful_creature, prevalent_mineral) -> 4th blocked -> cancel -> cast!
    hb.apply(WorldDoAction(action_id=f"spell-w5:{COMMUNE_WITH_NATURE_ID}:{druid.id}:open"))
    hb.apply(WorldDoAction(action_id=f"spell-w5:{COMMUNE_WITH_NATURE_ID}:{druid.id}:toggle:portals"))
    hb.apply(WorldDoAction(action_id=f"spell-w5:{COMMUNE_WITH_NATURE_ID}:{druid.id}:toggle:powerful_creature"))
    hb.apply(WorldDoAction(action_id=f"spell-w5:{COMMUNE_WITH_NATURE_ID}:{druid.id}:toggle:prevalent_mineral"))
    menu = [r for r in hb._w5_l4_l6_utility_actions() if r.id.startswith(f"spell-w5:{COMMUNE_WITH_NATURE_ID}:")]
    assert all(r.verb == "utility_spell" for r in menu)
    # 4th unselected category is disabled (3-fact limit enforced!)
    beast_toggle = next(r for r in menu if r.id.endswith(":toggle:prevalent_beast"))
    assert beast_toggle.enabled is False

    # Cast as Ritual in natural_underground -> 0 slots spent, 110 rounds, 300-ft radius, exact 3 chosen categories!
    before_rounds = hb.elapsed_rounds
    hb.apply(WorldDoAction(action_id=f"spell-w5:{COMMUNE_WITH_NATURE_ID}:{druid.id}:cast:ritual"))
    assert druid.spell_slots_5 == 2
    assert hb.elapsed_rounds == before_rounds + COMMUNE_WITH_NATURE_RITUAL_ROUNDS
    report = hb.last_commune_with_nature
    assert report.environment == "natural_underground"
    assert report.radius_feet == UNDERGROUND_RADIUS_FEET
    assert set(report.facts.keys()) == {"portals", "powerful_creature", "prevalent_mineral"}
    assert "Limestone" in " ".join(report.facts["prevalent_mineral"])

    # 3) Drowned Mill also distinguishes outdoor (loc.sluice_gate), underground (loc.undercroft), and built (loc.millers_room)
    dm = WorldSession(ir=load_adventure("drowned_mill"), party=[rec])
    dm.location_id = "loc.sluice_gate"
    assert derive_environment_kind(dm) == "outdoor"
    dm.location_id = "loc.undercroft"
    assert derive_environment_kind(dm) == "natural_underground"
    dm.location_id = "loc.millers_room"
    assert derive_environment_kind(dm) == "built"
