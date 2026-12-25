"""TKT-104: Instant Summons (Level 6 Conjuration Ritual, Wizard).

Canonical source: Spell Descriptions -> Instant Summons (p. 143),
Spellcasting -> Rituals (p. 105), rules/SRD_CC_v5.2.pdf (SRD 5.2);
adaptation contracts A1 + A4 in docs/c5-l4-l6-spell-adaptations.md;
attribution in repo-root NOTICE.
"""
from __future__ import annotations

import pytest

from adventure.world import WorldSession
from adventure.world_spells_l4_l6.instant_summons import (
    INSTANT_SUMMONS_PENDING_KEY,
    INSTANT_SUMMONS_STATE_KEY,
    bind_instant_summons,
    crush_sapphire,
    dispel_instant_summons,
    stash_marked_item,
    transfer_marked_item_to_holder,
    utility_actions,
)
from game import GameSession
from game_ability_dispatch import DEFAULT_ABILITY_REGISTRY
from game_spells_l4_l6.instant_summons import RESOLVERS
from models import CastAction, CharacterDraft, WorldDoAction, WorldSnapshot
from srd.abilities import ABILITIES, get_ability
from srd.c5_l4_l6_spells import get_spell_slots, set_spell_slots
from srd.character import finalize_character
from srd.spell_matrix import load_facts, load_rows, validate_structure
from srd.spells_l4_l6.instant_summons import (
    CLASS_LIST_ENTRIES,
    EXPLORATION_IDS,
    INSTANT_SUMMONS_ID,
    INSTANT_SUMMONS_PAID_ROUNDS,
    INSTANT_SUMMONS_RITUAL_ROUNDS,
    INSTANT_SUMMONS_SAPPHIRE_MIN_GP,
    SAPPHIRE_ITEM_ID,
    SPELL_SPEC,
)


def _wizard_world(*, sapphires: int = 2, l6_slots: int = 2):
    record = finalize_character(
        CharacterDraft(
            name="Aldric",
            species_id="human",
            background_id="sage",
            class_id="wizard",
        )
    )
    world = WorldSession(party=[record])
    caster = world._resource_units()[record.id]
    caster.class_level = 11
    set_spell_slots(caster, 6, l6_slots)
    if INSTANT_SUMMONS_ID not in caster.granted_abilities:
        caster.granted_abilities.append(INSTANT_SUMMONS_ID)
    if sapphires > 0:
        world.inventory[SAPPHIRE_ITEM_ID] = sapphires
    return world, record, caster


# ---------------------------------------------------------------------------
# Auto-discovery, metadata, combat fail-closed parity & matrix structure
# ---------------------------------------------------------------------------


def test_auto_discovery_metadata_combat_fail_closed_and_matrix_structure() -> None:
    """SRD 5.2 p. 143 metadata (Wizard L6 Ritual), combat fail-closed guard, and matrix validation."""
    assert SPELL_SPEC.id == INSTANT_SUMMONS_ID
    assert SPELL_SPEC.level == 6
    assert SPELL_SPEC.school == "conjuration"
    assert SPELL_SPEC.srd_page == 143
    assert SPELL_SPEC.concentration is False
    assert SPELL_SPEC.material_cost_gp == INSTANT_SUMMONS_SAPPHIRE_MIN_GP
    assert CLASS_LIST_ENTRIES[INSTANT_SUMMONS_ID]["classes"] == ["wizard"]
    assert INSTANT_SUMMONS_ID in EXPLORATION_IDS
    assert INSTANT_SUMMONS_ID in ABILITIES
    assert len(RESOLVERS) == 1

    ability = get_ability(INSTANT_SUMMONS_ID)
    entry = DEFAULT_ABILITY_REGISTRY.lookup(ability, phase="mixin")
    assert entry is not None and entry.name == f"c5_l4_l6:{INSTANT_SUMMONS_ID}"

    # Live GameSession.apply(CastAction) fails closed atomically with 0 slot & 0 Action spent.
    session = GameSession()
    session.reset()
    session.deployment_pending = False
    session.show_deployment_zone = False
    caster = next(u for u in session.units.values() if u.controller == "player")
    caster.class_kit = "wizard"
    caster.class_level = 11
    caster.action_available = True
    set_spell_slots(caster, 6, 1)
    caster.granted_abilities = list({*caster.granted_abilities, INSTANT_SUMMONS_ID})
    session.selected_unit_id = caster.id
    session.active_unit_id = caster.id

    with pytest.raises(ValueError, match="1 minute"):
        session.apply(CastAction(unit_id=caster.id, ability_id=INSTANT_SUMMONS_ID, confirm=True))
    assert get_spell_slots(caster, 6) == 1
    assert caster.action_available is True

    facts = load_facts()
    rows = load_rows()
    problems = [p for p in validate_structure(facts, rows) if p.startswith(f"{INSTANT_SUMMONS_ID}:")]
    assert problems == []
    assert rows[INSTANT_SUMMONS_ID]["status"] == "implemented"


# ---------------------------------------------------------------------------
# AC1: Size/weight boundaries & unique 1-to-1 sapphire-item pairs
# ---------------------------------------------------------------------------


def test_size_weight_boundaries_and_distinct_sapphire_pairs() -> None:
    """AC1: Exact 10 lb / 6 ft boundaries succeed; over-weight/over-length/duplicate-sapphire reject;
    different pairs cannot retrieve one another's objects."""
    world, _, caster = _wizard_world(sapphires=3, l6_slots=3)
    world.inventory["heavy_anvil"] = 1
    world.inventory["long_pike"] = 1
    world.inventory["silver_key"] = 1
    world.inventory["oak_staff"] = 1

    # >10 lb and >6 ft reject atomically with 0 slot & 0 sapphire spent.
    with pytest.raises(ValueError, match="10-pound"):
        bind_instant_summons(world, caster, "heavy_anvil", weight_lb=10.5, longest_dimension_ft=1.0)
    with pytest.raises(ValueError, match="6-foot"):
        bind_instant_summons(world, caster, "long_pike", weight_lb=6.0, longest_dimension_ft=6.5)
    assert get_spell_slots(caster, 6) == 3
    assert world.inventory[SAPPHIRE_ITEM_ID] == 3

    # Exact boundaries (10.0 lb and 6.0 ft) succeed on two distinct sapphires.
    pair_a = bind_instant_summons(
        world, caster, "silver_key", item_name="Silver Key", weight_lb=0.5, longest_dimension_ft=0.5,
        sapphire_id="sapphire_alpha",
    )
    # Reusing the same sapphire ID rejects atomically (SRD 5.2 p. 143: must use a different sapphire).
    with pytest.raises(ValueError, match="already bound"):
        bind_instant_summons(
            world, caster, "oak_staff", weight_lb=10.0, longest_dimension_ft=6.0,
            sapphire_id="sapphire_alpha",
        )
    pair_b = bind_instant_summons(
        world, caster, "oak_staff", item_name="Oak Staff", weight_lb=10.0, longest_dimension_ft=6.0,
        sapphire_id="sapphire_beta",
    )
    assert pair_a["sapphire_id"] == "sapphire_alpha"
    assert pair_b["sapphire_id"] == "sapphire_beta"
    assert world.inventory[SAPPHIRE_ITEM_ID] == 1

    # Stash both items; attempting to retrieve oak_staff with sapphire_alpha fails without crushing sapphire_alpha!
    stash_marked_item(world, "sapphire_alpha", location_id="loc.loft")
    stash_marked_item(world, "sapphire_beta", location_id="loc.wheel_pit")
    with pytest.raises(ValueError, match="inscribed for 'silver_key'"):
        crush_sapphire(world, caster, "sapphire_alpha", expected_item_id="oak_staff")
    assert world.equipment_state[INSTANT_SUMMONS_STATE_KEY]["sapphires"]["sapphire_alpha"]["status"] == "bound"
    assert world.inventory.get("oak_staff", 0) == 0


# ---------------------------------------------------------------------------
# AC2: Unattended recall, carried-item info only, sapphire consumption,
#      and zero duplicate retrieval across WorldSnapshot reload
# ---------------------------------------------------------------------------


def test_unattended_recall_held_info_consumption_and_no_duplicate_on_reload() -> None:
    """AC2: Crushing sapphire recalls unattended item across planes (exclusive ownership),
    gives holder+location only for carried item without transport, consumes only that sapphire,
    and prevents duplicate retrieval after WorldSnapshot reload."""
    world, record, caster = _wizard_world(sapphires=2, l6_slots=2)
    world.inventory["spellbook_backup"] = 1
    world.inventory["signet_ring"] = 1

    bind_instant_summons(world, caster, "spellbook_backup", item_name="Backup Spellbook", sapphire_id="sap_book")
    bind_instant_summons(world, caster, "signet_ring", item_name="Signet Ring", sapphire_id="sap_ring")

    # Stash Backup Spellbook unattended on another plane; transfer Signet Ring to a creature.
    stash_marked_item(world, "sap_book", location_id="loc.astral_vault", plane="astral")
    transfer_marked_item_to_holder(
        world, "sap_ring", holder_name="Bandit Captain", holder_location="loc.wheel_pit"
    )
    assert world.inventory.get("spellbook_backup", 0) == 0
    assert world.inventory.get("signet_ring", 0) == 0

    # Save & reload WorldSnapshot BEFORE crushing -> bindings survive reload cleanly.
    snap1 = WorldSnapshot.model_validate_json(world.snapshot().model_dump_json())
    reloaded = WorldSession(party=[world.party_slots[0].record], snapshot=snap1)
    rcaster = reloaded._resource_units()[record.id]

    # Crush sap_book -> recalls Backup Spellbook exclusively across planes, consumes sap_book only.
    res_book = crush_sapphire(reloaded, rcaster, "sap_book")
    assert res_book["outcome"] == "recalled" and res_book["recalled"] is True
    assert reloaded.inventory.get("spellbook_backup") == 1
    assert reloaded.equipment_state[INSTANT_SUMMONS_STATE_KEY]["sapphires"]["sap_book"]["status"] == "crushed"
    assert reloaded.equipment_state[INSTANT_SUMMONS_STATE_KEY]["sapphires"]["sap_ring"]["status"] == "bound"

    # Save & reload AFTER crushing -> duplicate retrieval is blocked, inventory count stays 1!
    snap2 = WorldSnapshot.model_validate_json(reloaded.snapshot().model_dump_json())
    reloaded2 = WorldSession(party=[reloaded.party_slots[0].record], snapshot=snap2)
    rcaster2 = reloaded2._resource_units()[record.id]
    with pytest.raises(ValueError, match="already been crushed"):
        crush_sapphire(reloaded2, rcaster2, "sap_book")
    assert reloaded2.inventory.get("spellbook_backup") == 1

    # Crush sap_ring (held by Bandit Captain) -> does NOT transport item; reveals holder + location!
    res_ring = crush_sapphire(reloaded2, rcaster2, "sap_ring")
    assert res_ring["outcome"] == "held_by_creature" and res_ring["recalled"] is False
    assert res_ring["holder_name"] == "Bandit Captain"
    assert res_ring["holder_location"] == "loc.wheel_pit"
    assert reloaded2.inventory.get("signet_ring", 0) == 0
    assert reloaded2.equipment_state[INSTANT_SUMMONS_STATE_KEY]["sapphires"]["sap_ring"]["status"] == "crushed"


# ---------------------------------------------------------------------------
# AC3: WorldSession WorldDoAction open/cancel/paid/ritual & atomic rejections
# ---------------------------------------------------------------------------


def test_world_session_do_action_open_cancel_paid_and_ritual_flow() -> None:
    """AC3: Eligible Wizard selects/casts via WorldDoAction (verb='utility_spell'), cancel spends 0,
    Ritual spends 0 slots (+110 rounds), paid spends 1 L6 slot (+10 rounds), missing sapphire rejects."""
    world, _, caster = _wizard_world(sapphires=2, l6_slots=1)
    world.inventory["lantern"] = 1
    world.inventory["compass"] = 1

    # Idle actions emit verb='utility_spell' and NO idle Cancel.
    idle = utility_actions(world, {caster.id: caster})
    assert all(a.verb == "utility_spell" for a in idle)
    assert not any(":cancel" in a.id for a in idle)
    open_act = next(a for a in idle if a.id == f"spell-w5:{INSTANT_SUMMONS_ID}:{caster.id}:open")
    assert open_act.enabled is True

    # Open -> Cancel spends 0 slots, 0 sapphires, 0 rounds.
    rounds0 = world.elapsed_rounds
    world.apply(WorldDoAction(action_id=open_act.id))
    assert INSTANT_SUMMONS_PENDING_KEY in world.equipment_state
    pending = utility_actions(world, {caster.id: caster})
    assert all(a.verb == "utility_spell" for a in pending)
    cancel_act = next(a for a in pending if a.id.endswith(":cancel"))
    world.apply(WorldDoAction(action_id=cancel_act.id))
    assert INSTANT_SUMMONS_PENDING_KEY not in world.equipment_state
    assert get_spell_slots(caster, 6) == 1
    assert world.inventory[SAPPHIRE_ITEM_ID] == 2
    assert world.elapsed_rounds == rounds0

    # Open -> Ritual bind lantern (0 slots spent, +110 rounds, 1 sapphire reserved).
    world.apply(WorldDoAction(action_id=open_act.id))
    world.apply(WorldDoAction(action_id=f"spell-w5:{INSTANT_SUMMONS_ID}:{caster.id}:bind_ritual:lantern"))
    assert get_spell_slots(caster, 6) == 1
    assert world.elapsed_rounds == rounds0 + INSTANT_SUMMONS_RITUAL_ROUNDS
    assert world.inventory[SAPPHIRE_ITEM_ID] == 1

    # Open -> Paid bind compass (1 L6 slot spent, +10 rounds, last sapphire reserved).
    world.apply(WorldDoAction(action_id=open_act.id))
    world.apply(WorldDoAction(action_id=f"spell-w5:{INSTANT_SUMMONS_ID}:{caster.id}:bind:compass"))
    assert get_spell_slots(caster, 6) == 0
    assert world.elapsed_rounds == rounds0 + INSTANT_SUMMONS_RITUAL_ROUNDS + INSTANT_SUMMONS_PAID_ROUNDS
    assert world.inventory.get(SAPPHIRE_ITEM_ID, 0) == 0

    # Stash lantern and crush via WorldDoAction!
    stash_marked_item(world, "sapphire_1", location_id="loc.loft")
    assert world.inventory.get("lantern", 0) == 0
    world.apply(WorldDoAction(action_id=f"spell-w5:{INSTANT_SUMMONS_ID}:{caster.id}:crush:sapphire_1"))
    assert world.inventory.get("lantern") == 1

    # Dispel sapphire_2 cleanly without crushing.
    assert dispel_instant_summons(world, "sapphire_2") is True
    assert dispel_instant_summons(world, "sapphire_2") is False

    # No unbound sapphire left -> disabled in utility_actions and atomic ValueError on cast.
    idle_end = utility_actions(world, {caster.id: caster})
    open_end = next(a for a in idle_end if a.id.endswith(":open"))
    assert open_end.enabled is False and "1000+ gp" in (open_end.reason or "").lower().replace(",", "")
    with pytest.raises(ValueError, match="sapphire"):
        bind_instant_summons(world, caster, "lantern", ritual=True)


def test_live_world_acquire_sapphire_ritual_adept_item_measures_elapse_and_stash_crush(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """TKT-104 r3: Live WorldSession acquire_sapphire (1,000 GP), unprepared paid rejection vs Ritual Adept,
    real item weight/dimension validation in handle_action/WorldDoAction, session._elapse, and :stash -> :crush."""
    from adventure.resources import advance_level
    from adventure.world_spells_l4_l6.instant_summons import handle_action
    from models import SpellSelection

    rec = finalize_character(
        CharacterDraft(
            name="Morden",
            species_id="human",
            background_id="sage",
            class_id="wizard",
        )
    )
    world = WorldSession(party=[rec])
    wizard = world._resource_units()[rec.id]
    wizard.subclass = "evoker"
    advance_level(wizard, 11)
    set_spell_slots(wizard, 6, 2)
    wizard.granted_abilities = [a for a in wizard.granted_abilities if a != INSTANT_SUMMONS_ID]

    # Start as an UNPREPARED Wizard with Instant Summons only in spellbook (SRD p. 78 Ritual Adept).
    wizard.spell_selection = SpellSelection(
        cantrips=list(wizard.spell_selection.cantrips) if wizard.spell_selection else [],
        prepared=[],
        spellbook=[INSTANT_SUMMONS_ID],
    )
    world.inventory["silver_key"] = 1
    world.inventory["compass"] = 1
    world.inventory["heavy_anvil"] = 1
    world.inventory["pike"] = 1
    world.inventory["plate"] = 1
    world.inventory["pole_10ft"] = 1

    acquire_id = f"spell-w5:{INSTANT_SUMMONS_ID}:{wizard.id}:acquire_sapphire"
    open_id = f"spell-w5:{INSTANT_SUMMONS_ID}:{wizard.id}:open"

    # 1. With <1,000 GP and 0 sapphires, both acquire_sapphire and open are disabled.
    world.currency = 0
    poor_actions = {a.id: a for a in world.to_state().world.actions}
    assert poor_actions[acquire_id].enabled is False
    assert poor_actions[open_id].enabled is False

    # 2. Normal L11 Wizard with 50,000 GP acquires two 1,000 GP sapphires via WorldDoAction.
    cost_1000gp, _ = world._w4_gp_cost_info(1000)
    cost_50000gp, _ = world._w4_gp_cost_info(50000)
    world.currency = cost_50000gp
    world.apply(WorldDoAction(action_id=acquire_id))
    world.apply(WorldDoAction(action_id=acquire_id))
    assert world.currency == cost_50000gp - 2 * cost_1000gp
    assert world.inventory[SAPPHIRE_ITEM_ID] == 2
    assert {a.id: a for a in world.to_state().world.actions}[open_id].enabled is True

    # Spy on session._elapse to verify real clock advancement instead of raw elapsed_rounds mutation.
    elapse_calls: list[int] = []
    orig_elapse = world._elapse

    def _spy_elapse(rounds: int) -> None:
        elapse_calls.append(rounds)
        orig_elapse(rounds)

    monkeypatch.setattr(world, "_elapse", _spy_elapse)

    # 3. Unprepared spellbook-only Wizard: paid :bind:<item> is disabled & rejected; :bind_ritual:<item> is allowed!
    world.apply(WorldDoAction(action_id=open_id))
    menu_unprep = {a.id: a for a in world.to_state().world.actions}
    paid_key_id = f"spell-w5:{INSTANT_SUMMONS_ID}:{wizard.id}:bind:silver_key"
    ritual_key_id = f"spell-w5:{INSTANT_SUMMONS_ID}:{wizard.id}:bind_ritual:silver_key"
    assert menu_unprep[paid_key_id].enabled is False
    assert "prepare" in (menu_unprep[paid_key_id].reason or "").lower()
    assert menu_unprep[ritual_key_id].enabled is True

    with pytest.raises(ValueError, match="not available|prepared"):
        world.apply(WorldDoAction(action_id=paid_key_id))
    with pytest.raises(ValueError, match="prepared"):
        handle_action(
            world,
            paid_key_id,
            spell_id=INSTANT_SUMMONS_ID,
            caster=wizard,
            target=None,
            units={wizard.id: wizard},
        )
    assert get_spell_slots(wizard, 6) == 2
    assert world.inventory[SAPPHIRE_ITEM_ID] == 2

    # 4. Overweight (>10 lb: heavy_anvil, plate, pike) & oversized (>6 ft: pike, pole_10ft) items
    #    are disabled in pending menu AND rejected by handle_action / WorldDoAction!
    for bad_item in ("heavy_anvil", "pike", "plate", "pole_10ft"):
        bad_ritual_id = f"spell-w5:{INSTANT_SUMMONS_ID}:{wizard.id}:bind_ritual:{bad_item}"
        assert menu_unprep[bad_ritual_id].enabled is False
        with pytest.raises(ValueError, match="not available|10-pound|6-foot"):
            world.apply(WorldDoAction(action_id=bad_ritual_id))
        with pytest.raises(ValueError, match="10-pound|6-foot"):
            handle_action(
                world,
                bad_ritual_id,
                spell_id=INSTANT_SUMMONS_ID,
                caster=wizard,
                target=None,
                units={wizard.id: wizard},
            )
    assert world.inventory[SAPPHIRE_ITEM_ID] == 2
    assert elapse_calls == []

    # Ritual Adept bind on silver_key succeeds (0 slots spent, _elapse(110) called, 1 sapphire bound).
    world.apply(WorldDoAction(action_id=ritual_key_id))
    assert get_spell_slots(wizard, 6) == 2
    assert elapse_calls == [INSTANT_SUMMONS_RITUAL_ROUNDS]
    assert world.inventory[SAPPHIRE_ITEM_ID] == 1

    # 5. Prepare Instant Summons -> paid :bind:compass now succeeds (1 L6 slot spent, _elapse(10) called)
    #    while overweight/oversized paid :bind:plate still rejects!
    wizard.spell_selection = SpellSelection(
        cantrips=list(wizard.spell_selection.cantrips),
        prepared=[INSTANT_SUMMONS_ID],
        spellbook=[INSTANT_SUMMONS_ID],
    )
    world.apply(WorldDoAction(action_id=open_id))
    menu_prep = {a.id: a for a in world.to_state().world.actions}
    assert menu_prep[f"spell-w5:{INSTANT_SUMMONS_ID}:{wizard.id}:bind:plate"].enabled is False
    with pytest.raises(ValueError, match="10-pound"):
        handle_action(
            world,
            f"spell-w5:{INSTANT_SUMMONS_ID}:{wizard.id}:bind:plate",
            spell_id=INSTANT_SUMMONS_ID,
            caster=wizard,
            target=None,
            units={wizard.id: wizard},
        )
    world.apply(WorldDoAction(action_id=f"spell-w5:{INSTANT_SUMMONS_ID}:{wizard.id}:bind:compass"))
    assert get_spell_slots(wizard, 6) == 1
    assert elapse_calls == [INSTANT_SUMMONS_RITUAL_ROUNDS, INSTANT_SUMMONS_PAID_ROUNDS]
    assert world.inventory.get(SAPPHIRE_ITEM_ID, 0) == 0

    # 6. Playable :stash:<sid> -> move location -> :crush:<sid> recalls unattended item cleanly!
    stash_id = f"spell-w5:{INSTANT_SUMMONS_ID}:{wizard.id}:stash:sapphire_1"
    crush_id = f"spell-w5:{INSTANT_SUMMONS_ID}:{wizard.id}:crush:sapphire_1"
    assert stash_id in {a.id for a in world.to_state().world.actions}
    origin_loc = world.location_id
    world.apply(WorldDoAction(action_id=stash_id))
    assert world.inventory.get("silver_key", 0) == 0
    assert world.equipment_state[INSTANT_SUMMONS_STATE_KEY]["sapphires"]["sapphire_1"]["stashed_location"] == origin_loc
    # Once stashed, :stash:sapphire_1 disappears while :crush:sapphire_1 remains playable.
    post_stash_ids = {a.id for a in world.to_state().world.actions}
    assert stash_id not in post_stash_ids
    assert crush_id in post_stash_ids

    world.location_id = world.ir.locations[-1].id
    world.apply(WorldDoAction(action_id=crush_id))
    assert world.inventory.get("silver_key") == 1
    assert world.equipment_state[INSTANT_SUMMONS_STATE_KEY]["sapphires"]["sapphire_1"]["status"] == "crushed"
