"""Tests for Level 5 Conjuration: Teleportation Circle (`teleportation_circle`, TKT-96).

Canonical SRD 5.2 citations (`rules/SRD_CC_v5.2.pdf`; attribution in NOTICE):
- Spell Descriptions -> Teleportation Circle, `rules/SRD_CC_v5.2.pdf`, pp. 168-169
- Spellcasting -> Casting a Spell -> Longer Casting Times, `rules/SRD_CC_v5.2.pdf`, p. 105
- Classes -> Bard / Sorcerer / Warlock / Wizard Spell Lists, `rules/SRD_CC_v5.2.pdf`, pp. 34, 68, 75, 79
- User-approved gameplay adaptations A1 + A4 (`docs/c5-l4-l6-spell-adaptations.md`)
"""
from __future__ import annotations

from pathlib import Path
import random
from typing import Any

import pytest

from adventure.catalog import load_adventure
from adventure.progression import LEVEL_FIVE_SUBCLASSES, apply_class_level
from adventure.world import WorldSession
from adventure.world_spells_l4_l6.teleportation_circle import (
    STATE_KEY,
    cast_teleportation_circle,
    get_active_aperture,
    get_known_sigils,
    get_permanence_progress,
    get_registered_circles,
    grant_sigil_sequence,
    handle_world_action,
    install_teleportation_circle_runtime,
    set_current_plane,
    set_destination_occupancy,
    traverse_teleportation_circle,
    utility_actions,
)
from game import GameSession
from game_ability_dispatch import DEFAULT_ABILITY_REGISTRY
from models import (
    CastAction,
    CharacterDraft,
    ItemStack,
    WorldDoAction,
    WorldSnapshot,
)
import parties
from persist import JsonStore
from srd import c5_l4_l6_spells as c5_spells
from srd import spell_access
from srd.abilities import ABILITIES, get_ability
from srd.character import finalize_character, unit_from_character
from srd.spell_matrix import (
    EngineView,
    live_engine,
    load_facts,
    load_rows,
    validate_engine,
    validate_structure,
    validate_test_refs,
)
from srd.spells_l4_l6.teleportation_circle import (
    ABILITY_DEF,
    CLASS_LIST_ENTRIES,
    ROUNDS_PER_DAY,
    SPELL_ID,
    SPELL_LIST_ENTRY,
    SPELL_SPEC,
    TELEPORTATION_CIRCLE_APERTURE_ROUNDS,
    TELEPORTATION_CIRCLE_CAST_ROUNDS,
    TELEPORTATION_CIRCLE_COST_GP,
    TELEPORTATION_CIRCLE_DISABLED_REASON,
    TELEPORTATION_CIRCLE_PERMANENCE_DAYS,
    TELEPORTATION_CIRCLE_STUDY_ROUNDS,
    day_index_from_rounds,
    resolve_arrival_space,
    resolve_party_arrival_spaces,
)


def _make_leveled_caster(
    *,
    name: str,
    species_id: str,
    class_id: str,
    background_id: str,
    level: int = 9,
    lineage: str | None = None,
    prepare_circle: bool = True,
) -> tuple[Any, Any]:
    install_teleportation_circle_runtime()
    from srd.backgrounds import BACKGROUNDS
    from srd.classes import CLASS_SKILLS

    skill_count, allowed_skills = CLASS_SKILLS[class_id]
    bg_skills = set(BACKGROUNDS[background_id].skills)
    picked_skills = [s for s in allowed_skills if s not in bg_skills][:skill_count]
    draft = CharacterDraft(
        name=name,
        species_id=species_id,
        lineage=lineage or "",
        size="medium",
        class_id=class_id,
        background_id=background_id,
        ability_method="standard_array",
        base_abilities={
            "strength": 8,
            "dexterity": 13,
            "constitution": 14,
            "intelligence": 15 if class_id == "wizard" else 10,
            "wisdom": 12,
            "charisma": 15 if class_id != "wizard" else 10,
        },
        class_skills=picked_skills,
        keen_senses_skill="perception" if species_id == "elf" else "",
        fighting_style="defense" if class_id == "fighter" else "",
        skillful_skill="stealth" if species_id == "human" else "",
        versatile_feat="alert" if species_id == "human" else "",
        equipment_choice="a",
        spells=spell_access.recommended(class_id, level=1) if class_id in spell_access.PREPARED else None,
    )
    record = finalize_character(draft)
    if level >= 3 and class_id in LEVEL_FIVE_SUBCLASSES:
        record.subclass = LEVEL_FIVE_SUBCLASSES[class_id]
    if prepare_circle and class_id in ("bard", "sorcerer", "warlock", "wizard"):
        rec_sel = spell_access.recommended(class_id, level=level)
        prep = list(rec_sel.prepared)
        book = list(rec_sel.spellbook)
        if class_id == "wizard" and SPELL_ID not in book:
            replaced = next(s for s in reversed(book) if s not in prep)
            book[book.index(replaced)] = SPELL_ID
        if SPELL_ID not in prep:
            prep[-1] = SPELL_ID
        sel = spell_access.validate(
            class_id,
            level,
            rec_sel.model_copy(update={"prepared": prep, "spellbook": book}),
        )
        record.spell_selection = sel.model_copy(deep=True)
    unit = unit_from_character(record, (0, 0), "S")
    if level >= 3 and class_id in LEVEL_FIVE_SUBCLASSES:
        unit.subclass = LEVEL_FIVE_SUBCLASSES[class_id]
    apply_class_level(unit, level)
    if record.spell_selection is not None:
        unit.spell_selection = record.spell_selection.model_copy(deep=True)
        for sid in record.spell_selection.prepared:
            if sid not in unit.granted_abilities:
                unit.granted_abilities.append(sid)
    record.class_level = level
    record.hp = unit.hp
    record.hp_max = unit.hp_max
    return record, unit


def _make_hollowbeck_world(tmp_path: Path, *, seed: int = 101) -> tuple[JsonStore, Any, WorldSession]:
    install_teleportation_circle_runtime()
    store = JsonStore(tmp_path / "store")
    wiz_rec, _ = _make_leveled_caster(
        name="Mirela", species_id="elf", lineage="high_elf", class_id="wizard", background_id="sage", level=9
    )
    war_rec, _ = _make_leveled_caster(
        name="Veyra", species_id="tiefling", lineage="infernal", class_id="warlock", background_id="criminal", level=9,
        prepare_circle=False,
    )
    ftr_rec, _ = _make_leveled_caster(
        name="Garrick", species_id="dwarf", class_id="fighter", background_id="soldier", level=9,
        prepare_circle=False,
    )
    ftr_rec.carried.append(ItemStack(id="rope_hempen", name="Hempen Rope", qty=1))
    for rec in (wiz_rec, war_rec, ftr_rec):
        store.put_character(rec)
    saved_party = parties.new_party("Circle Wayfarers", [wiz_rec, war_rec, ftr_rec])
    store.put_party(saved_party)
    world = WorldSession(
        load_adventure("hollowbeck"),
        rng=random.Random(seed),
        party=[wiz_rec, war_rec, ftr_rec],
    )
    world.saved_party = saved_party
    world.currency = 500  # 500 gp in Hollowbeck
    return store, saved_party, world


# ---------------------------------------------------------------------------
# Metadata, Auto-Discovery, Class Access, Matrix & Live Combat Rejection
# ---------------------------------------------------------------------------


def test_teleportation_circle_metadata_access_matrix_and_combat_restriction():
    install_teleportation_circle_runtime()
    assert SPELL_ID in c5_spells.L4_L6_SPELLS and SPELL_ID in c5_spells.L5_SPELLS
    assert SPELL_ID in c5_spells.L4_L6_EXPLORATION_SPELLS
    assert SPELL_ID in c5_spells.L4_L6_ICON_IDS
    assert SPELL_SPEC.level == 5 and SPELL_SPEC.school == "conjuration" and SPELL_SPEC.srd_page == 168
    assert SPELL_SPEC.casting_time == "1 minute" and SPELL_SPEC.range_feet == 10
    assert SPELL_SPEC.material_cost_gp == 50 and SPELL_SPEC.material_consumed is True
    assert SPELL_SPEC.duration_rounds == 1 and SPELL_SPEC.concentration is False
    assert CLASS_LIST_ENTRIES == {SPELL_ID: SPELL_LIST_ENTRY}
    assert SPELL_LIST_ENTRY["classes"] == ["bard", "sorcerer", "warlock", "wizard"]
    assert ABILITY_DEF.id == SPELL_ID and ABILITY_DEF.disabled_reason == TELEPORTATION_CIRCLE_DISABLED_REASON

    # Explicit fail-closed combat ResolverEntry in DEFAULT_ABILITY_REGISTRY (combat parity).
    entry = DEFAULT_ABILITY_REGISTRY.lookup(get_ability(SPELL_ID), phase="mixin")
    assert entry is not None and not entry.is_batch
    assert entry.group == "c5_l4_l6" and entry.name == f"c5_l4_l6:{SPELL_ID}"

    # Class eligibility across all 4 SRD classes (unlocks at L9) and non-list exclusion.
    for cls_id in ("bard", "sorcerer", "warlock", "wizard"):
        assert SPELL_ID not in spell_access.eligible(cls_id, 8)
        assert SPELL_ID in spell_access.eligible(cls_id, 9)
        _, caster = _make_leveled_caster(
            name=f"Caster_{cls_id}",
            species_id="human",
            class_id=cls_id,
            background_id="sage",
            level=9,
            prepare_circle=True,
        )
        assert caster.spell_selection is not None and SPELL_ID in caster.spell_selection.prepared
    for non_cls in ("cleric", "druid"):
        assert SPELL_ID not in spell_access.eligible(non_cls, 9)

    # Spell matrix structure, test-ref, and engine validation (with central icon stubbed).
    facts, rows = load_facts(), load_rows()
    assert rows[SPELL_ID]["status"] == "implemented"
    assert validate_structure(facts, rows) == []
    assert validate_test_refs({SPELL_ID: rows[SPELL_ID]}) == []
    eng = live_engine()
    view = EngineView(
        spell_lists={**eng.spell_lists, SPELL_ID: SPELL_LIST_ENTRY},
        abilities={**eng.abilities, SPELL_ID: ABILITIES[SPELL_ID]},
        duplicate_spell_list_keys=eng.duplicate_spell_list_keys,
        icon_exists=lambda icon: True if icon == SPELL_ID else eng.icon_exists(icon),
        ref_exists=eng.ref_exists,
        eligible=eng.eligible,
        mystic_pool=eng.mystic_pool,
        engine_grants=eng.engine_grants,
        module_specs={**eng.module_specs, SPELL_ID: SPELL_SPEC},
        module_lists={**eng.module_lists, SPELL_ID: SPELL_LIST_ENTRY},
    )
    problems = [p for p in validate_engine(facts, rows, view) if SPELL_ID in p]
    assert problems == []

    # Live GameSession.apply(CastAction(...)) rejects 1-minute cast before mutating Action or L5 slot.
    _, wizard = _make_leveled_caster(
        name="Mirela", species_id="elf", lineage="high_elf", class_id="wizard", background_id="sage", level=9
    )
    game = GameSession(random.Random(19))
    game.clear_arena()
    wizard.position.x, wizard.position.y = 2, 2
    game.units = {wizard.id: wizard}
    game.active_unit_id = wizard.id
    game.selected_unit_id = wizard.id
    state = game.to_state()
    btn = next(a for a in state.combat_actions if a.id == SPELL_ID)
    assert btn.enabled is False and "1-minute casting time" in (btn.reason or "")
    slots_before = wizard.spell_slots_5
    with pytest.raises(ValueError, match="1-minute casting time"):
        game.apply(CastAction(type="cast", unit_id=wizard.id, ability_id=SPELL_ID))
    assert wizard.spell_slots_5 == slots_before and wizard.action_available is True


# ---------------------------------------------------------------------------
# AC1: Learned Sigils, Same-Plane Gate, Component Spending, Aperture Lifetime & Arrival Spaces
# ---------------------------------------------------------------------------


def test_learned_sigils_same_plane_component_spending_aperture_lifetime_and_arrival_spaces(tmp_path: Path):
    _, _, world = _make_hollowbeck_world(tmp_path, seed=42)
    wiz_id = world.party_slots[0].id
    wizard = world._resource_units()[wiz_id]

    # 1. Caster automatically starts with 2 Material Plane sigils (Chapel + Kettle and Crow),
    #    and does NOT yet know Crypt (`CRP-4-OSSE-9`) or Astral (`AST-99-VOID-0`).
    known = get_known_sigils(world, wizard)
    assert known == ["AUR-VEL-3-SOL", "KET-CRW-7-ASH"]
    with pytest.raises(ValueError, match="do not know the sigil sequence"):
        cast_teleportation_circle(world, wizard, "circle.hollowbeck.crypt")

    # 2. Same-plane check: even after learning an Astral Plane sigil, linking from Material Plane fails
    #    atomically before spending 50 GP inks, L5 slot, or rounds.
    grant_sigil_sequence(world, wizard, "AST-99-VOID-0")
    gp_before = world.currency
    slots_before = wizard.spell_slots_5
    rounds_before = world.elapsed_rounds
    with pytest.raises(ValueError, match="same plane of existence"):
        cast_teleportation_circle(world, wizard, "circle.planar.astral_reliquary")
    assert world.currency == gp_before and wizard.spell_slots_5 == slots_before
    assert world.elapsed_rounds == rounds_before

    # Switching current plane to 'astral' likewise rejects Material Plane destinations!
    set_current_plane(world, "astral")
    with pytest.raises(ValueError, match="same plane of existence"):
        cast_teleportation_circle(world, wizard, "circle.hollowbeck.chapel")
    set_current_plane(world, "material")

    # 3. Component spending: physical `rare_inks_50gp` stack is consumed first without deducting coin;
    #    next cast spends 50 GP currency (`50 gp` in Hollowbeck; `500 sp` in Drowned Mill).
    world.location_id = "loc.street"
    world.party_slots[0].record.carried.append(
        ItemStack(id="rare_inks_50gp", name="Rare Inks (50 gp)", qty=1)
    )
    aperture = cast_teleportation_circle(world, wizard, "circle.hollowbeck.chapel")
    assert world.currency == gp_before  # Physical inks consumed instead of coin!
    assert all(s.id != "rare_inks_50gp" for s in world.party_slots[0].record.carried)
    assert wizard.spell_slots_5 == slots_before - 1
    assert world.elapsed_rounds == rounds_before + TELEPORTATION_CIRCLE_CAST_ROUNDS
    assert aperture["expires_round"] == world.elapsed_rounds + TELEPORTATION_CIRCLE_APERTURE_ROUNDS

    # 4. Aperture lifetime: portal stays open for 1 round and expires after 1 round elapses!
    assert get_active_aperture(world) is not None
    world._elapse(1)
    assert get_active_aperture(world) is None
    with pytest.raises(ValueError, match="No active Teleportation Circle portal"):
        traverse_teleportation_circle(world)

    # 5. Studying a discovered circle in situ takes 1 minute (10 rounds, 0 slots, 0 GP) and unlocks arrival;
    #    verify arrival within 5 ft AND overflow to nearest unoccupied space when 5-ft ring is occupied!
    wizard.spell_slots_5 = 2
    world.location_id = "loc.crypt"
    study_rows = [
        r for r in utility_actions(world)
        if r.id == f"spell-w5:{SPELL_ID}:{wiz_id}:study:circle.hollowbeck.crypt"
    ]
    assert len(study_rows) == 1 and study_rows[0].verb == "utility_spell" and study_rows[0].enabled is True
    r_before_study = world.elapsed_rounds
    gp_before_study = world.currency
    world.apply(WorldDoAction(action_id=study_rows[0].id))
    assert world.elapsed_rounds == r_before_study + TELEPORTATION_CIRCLE_STUDY_ROUNDS
    assert world.currency == gp_before_study
    assert "CRP-4-OSSE-9" in get_known_sigils(world._resource_units()[wiz_id], world._resource_units()[wiz_id]) if False else "CRP-4-OSSE-9" in get_known_sigils(world, world._resource_units()[wiz_id])

    # Pure unit check + live traversal check of 5-ft arrival & occupied fallback:
    anchor = (5, 5)
    assert max(abs(resolve_arrival_space(anchor, set())[0] - 5), abs(resolve_arrival_space(anchor, set())[1] - 5)) <= 1
    full_5ft_ring = {(5 + dx, 5 + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
    overflow = resolve_arrival_space(anchor, full_5ft_ring)
    assert overflow not in full_5ft_ring
    assert max(abs(overflow[0] - 5), abs(overflow[1] - 5)) == 2  # Nearest unoccupied ring!

    # Occupy all 9 cells within 5 ft of Crypt circle `(5, 5)`, cast from `loc.tavern` (spending 50 gp), and traverse:
    world.location_id = "loc.tavern"
    set_destination_occupancy(world, "circle.hollowbeck.crypt", occupied=full_5ft_ring, bounds=(12, 12))
    gp_pre_cast = world.currency
    cast_teleportation_circle(world, world._resource_units()[wiz_id], "circle.hollowbeck.crypt")
    assert world.currency == gp_pre_cast - TELEPORTATION_CIRCLE_COST_GP
    arrival = traverse_teleportation_circle(world)
    assert world.location_id == "loc.crypt" and "loc.crypt" in world.visited_locations
    placed = [tuple(coords) for coords in arrival["arrival_spaces"].values()]
    assert len(placed) == len(set(placed)) == 3  # Distinct unoccupied squares for all 3 party members
    assert all(cell not in full_5ft_ring for cell in placed)
    assert all(max(abs(cell[0] - 5), abs(cell[1] - 5)) == 2 for cell in placed)

    # Also verify Drowned Mill silver-piece denomination (50 gp = 500 sp) & all utility_spell verbs.
    mill_world = WorldSession(
        load_adventure("drowned_mill"),
        rng=random.Random(7),
        party=[world.party_slots[0].record.model_copy(deep=True)],
    )
    mill_world.currency = 600  # 600 sp = 60 gp
    mill_wiz = mill_world._resource_units()[mill_world.party_slots[0].id]
    mill_wiz.spell_slots_5 = 1
    assert all(r.verb == "utility_spell" for r in utility_actions(mill_world))
    cast_teleportation_circle(mill_world, mill_wiz, "circle.mill.sluice")
    assert mill_world.currency == 100  # 600 sp - 500 sp (50 gp) = 100 sp


# ---------------------------------------------------------------------------
# AC2: Party/Destination Ownership Across Traversal, 365-Day Permanence & Disrupted Progress Across Reload
# ---------------------------------------------------------------------------


def test_traversal_ownership_365_day_permanence_and_disrupted_progress_across_reload(tmp_path: Path):
    store, saved_party, world = _make_hollowbeck_world(tmp_path, seed=77)
    wiz_id = world.party_slots[0].id
    party_ids_before = [s.id for s in world.party_slots]
    world.location_id = "loc.street"
    world.escort.add("actor.prisoner_1")

    def _reload(session: WorldSession) -> WorldSession:
        raw_json = session.snapshot().model_dump_json()
        snap = WorldSnapshot.model_validate_json(raw_json)
        reloaded = WorldSession(
            load_adventure("hollowbeck"),
            rng=random.Random(99),
            party=[s.record.model_copy(deep=True) for s in session.party_slots if s.record is not None],
            snapshot=snap,
        )
        reloaded.saved_party = session.saved_party
        return reloaded

    # 1. Cast & traverse via WorldDoAction, then reload WorldSnapshot + capture SavedParty:
    #    verify party membership, escort, carried items, and destination survive with zero duplicates.
    world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{wiz_id}:open"))
    world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{wiz_id}:link:circle.hollowbeck.chapel"))
    world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{wiz_id}:traverse"))
    assert world.location_id == "loc.chapel"

    world = _reload(world)
    assert world.location_id == "loc.chapel" and "loc.chapel" in world.visited_locations
    assert [s.id for s in world.party_slots] == party_ids_before
    assert len(world._resource_units()) == 3
    assert "actor.prisoner_1" in world.escort
    garrick_items = [st.id for st in world.party_slots[2].record.carried]
    assert garrick_items.count("rope_hempen") == 1
    captured = parties.capture(world, saved_party, "save-tc-1")
    store.put_party(captured)
    assert captured.id == saved_party.id
    assert [m.id for m in store.list_parties()[0].members] == party_ids_before
    assert len(store.list_characters()) == 3

    # 2. Disrupted daily casting progress across reload:
    #    Cast at `loc.m1` on Day 0, Day 1, and Day 2 (streak = 3), reload, then skip Day 3!
    world.location_id = "loc.m1"
    for day_step in range(3):
        wiz = world._resource_units()[wiz_id]
        wiz.spell_slots_5 = 2
        world.currency = 500
        ap = cast_teleportation_circle(world, wiz, "circle.hollowbeck.chapel")
        assert ap["permanence_streak"] == day_step + 1
        if day_step < 2:
            # Advance to next day (portal closes harmlessly after 1 round).
            world._elapse(ROUNDS_PER_DAY - TELEPORTATION_CIRCLE_CAST_ROUNDS)

    world = _reload(world)
    prog_3 = get_permanence_progress(world, wiz_id, "loc.m1")
    assert prog_3 is not None and prog_3.streak_days == 3 and not prog_3.disrupted

    # Skip a full day (advance 2 days from Day 2 -> Day 4) -> streak is disrupted and persists across reload!
    world._elapse(2 * ROUNDS_PER_DAY)
    world = _reload(world)
    disrupted_prog = get_permanence_progress(world, wiz_id, "loc.m1")
    assert disrupted_prog is not None
    assert disrupted_prog.disrupted is True and disrupted_prog.broken_at_streak == 3
    assert disrupted_prog.effective_streak(day_index_from_rounds(world.elapsed_rounds)) == 0

    # Casting again on Day 4 restarts from Day 1/365; a second cast on the SAME day stays at Day 1/365.
    wiz = world._resource_units()[wiz_id]
    wiz.spell_slots_5 = 2
    world.currency = 500
    restart_ap = cast_teleportation_circle(world, wiz, "circle.hollowbeck.chapel")
    assert restart_ap["permanence_event"] == "restarted_after_disruption"
    assert restart_ap["permanence_streak"] == 1
    same_day_ap = cast_teleportation_circle(world, wiz, "circle.hollowbeck.chapel")
    assert same_day_ap["permanence_event"] == "same_day" and same_day_ap["permanence_streak"] == 1

    # 3. Complete all remaining 364 consecutive daily casts (Days 5..368 -> 365 consecutive days total!),
    #    saving and reloading mid-year at streak 180 to prove reload continuity!
    start_day = day_index_from_rounds(world.elapsed_rounds)
    for offset in range(1, TELEPORTATION_CIRCLE_PERMANENCE_DAYS):
        target_round = (start_day + offset) * ROUNDS_PER_DAY + 100
        world._elapse(target_round - world.elapsed_rounds)
        wiz = world._resource_units()[wiz_id]
        wiz.spell_slots_5 = 1
        world.currency = 200
        ap = cast_teleportation_circle(world, wiz, "circle.hollowbeck.chapel")
        assert ap["permanence_streak"] == offset + 1
        if offset + 1 == 180:
            world = _reload(world)
            mid = get_permanence_progress(world, wiz_id, "loc.m1")
            assert mid is not None and mid.streak_days == 180 and mid.permanent_circle_id is None

    done_prog = get_permanence_progress(world, wiz_id, "loc.m1")
    assert done_prog is not None and done_prog.streak_days == TELEPORTATION_CIRCLE_PERMANENCE_DAYS
    perm_circle_id = done_prog.permanent_circle_id
    assert perm_circle_id == "circle.permanent.adv.hollowbeck.loc.m1"

    # Reload after 10 idle days: completed permanent circle is NEVER disrupted and can be linked & traversed to!
    world._elapse(10 * ROUNDS_PER_DAY)
    world = _reload(world)
    circles = get_registered_circles(world)
    assert perm_circle_id in circles and circles[perm_circle_id].player_created is True
    wiz = world._resource_units()[wiz_id]
    assert circles[perm_circle_id].sigil_sequence in get_known_sigils(world, wiz)

    world.location_id = "loc.chapel"
    wiz.spell_slots_5 = 1
    world.currency = 200
    world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{wiz_id}:open"))
    world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{wiz_id}:link:{perm_circle_id}"))
    world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{wiz_id}:traverse"))
    assert world.location_id == "loc.m1"


# ---------------------------------------------------------------------------
# AC3: Playable Route Selection, Cast, Cost, Atomic Rejection & Zero-Spend Cancellation
# ---------------------------------------------------------------------------


def test_playable_hollowbeck_route_cost_rejection_and_zero_spend_cancellation(tmp_path: Path):
    _, _, world = _make_hollowbeck_world(tmp_path, seed=303)
    wiz_id = world.party_slots[0].id

    def _actions() -> list[Any]:
        wview = world.to_state().world
        assert wview is not None
        tc_rows = [a for a in wview.actions if SPELL_ID in a.id]
        assert all(a.verb == "utility_spell" for a in tc_rows)
        return list(wview.actions)

    # Start on Hollowbeck playable route (`loc.tavern` -> travel out to `loc.street`).
    exits = [a.id for a in _actions() if a.id.startswith("travel:") and a.enabled]
    assert exits
    world.apply(WorldDoAction(action_id=exits[0]))
    origin_loc = world.location_id

    open_id = f"spell-w5:{SPELL_ID}:{wiz_id}:open"
    cancel_id = f"spell-w5:{SPELL_ID}:{wiz_id}:cancel"
    link_chapel_id = f"spell-w5:{SPELL_ID}:{wiz_id}:link:circle.hollowbeck.chapel"
    traverse_id = f"spell-w5:{SPELL_ID}:{wiz_id}:traverse"

    # 1. Zero-spend cancellation via WorldDoAction (`open` -> `cancel`).
    wiz = world._resource_units()[wiz_id]
    gp_before = world.currency
    slots_before = wiz.spell_slots_5
    rounds_before = world.elapsed_rounds

    world.apply(WorldDoAction(action_id=open_id))
    menu_ids = {a.id for a in _actions()}
    assert link_chapel_id in menu_ids and cancel_id in menu_ids
    world.apply(WorldDoAction(action_id=cancel_id))
    assert world.equipment_state[STATE_KEY]["pending_cast"] is None
    assert world.currency == gp_before
    assert world._resource_units()[wiz_id].spell_slots_5 == slots_before
    assert world.elapsed_rounds == rounds_before
    assert world.location_id == origin_loc

    # 2. Atomic rejections before spend: insufficient gold (49 gp), 0 L5+ slots, Private Sanctum block.
    world.currency = 49
    disabled = next(a for a in _actions() if a.id == open_id)
    assert disabled.enabled is False and "50 gp" in (disabled.reason or "")
    with pytest.raises(ValueError, match="Action is not available"):
        world.apply(WorldDoAction(action_id=open_id))
    with pytest.raises(ValueError, match="50 gp"):
        handle_world_action(world, link_chapel_id)
    assert world._resource_units()[wiz_id].spell_slots_5 == slots_before

    world.currency = 200
    world._resource_units()[wiz_id].spell_slots_5 = 0
    disabled_slot = next(a for a in _actions() if a.id == open_id)
    assert disabled_slot.enabled is False and "level 5+" in (disabled_slot.reason or "").lower()
    with pytest.raises(ValueError, match="(?i)level 5\\+"):
        handle_world_action(world, link_chapel_id)
    assert world.currency == 200

    world._resource_units()[wiz_id].spell_slots_5 = 1
    world.equipment_state["private_sanctums"] = {
        "loc.chapel": {"location_id": "loc.chapel", "protections": ["block_teleportation"]}
    }
    with pytest.raises(ValueError, match="Private Sanctum"):
        handle_world_action(world, link_chapel_id)
    world.equipment_state.pop("private_sanctums", None)
    assert world.currency == 200 and world._resource_units()[wiz_id].spell_slots_5 == 1

    # 3. Full playable cast (`open` -> `link:circle.hollowbeck.chapel` -> `traverse`) and continue exploring!
    world.apply(WorldDoAction(action_id=open_id))
    world.apply(WorldDoAction(action_id=link_chapel_id))
    assert world.currency == 200 - TELEPORTATION_CIRCLE_COST_GP
    assert world._resource_units()[wiz_id].spell_slots_5 == 0
    assert world.elapsed_rounds == rounds_before + TELEPORTATION_CIRCLE_CAST_ROUNDS
    assert traverse_id in {a.id for a in _actions()}

    world.apply(WorldDoAction(action_id=traverse_id))
    assert world.location_id == "loc.chapel"
    assert get_active_aperture(world) is None
    next_exits = [a.id for a in _actions() if a.id.startswith("travel:") and a.enabled]
    assert next_exits
    world.apply(WorldDoAction(action_id=next_exits[0]))
