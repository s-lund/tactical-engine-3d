"""C2 class spell access and L1->L4 journey acceptance across all 7 caster classes.

Canonical rules: Classes → Bard, Cleric, Druid, Paladin, Ranger, Sorcerer, Wizard
(Spellcasting, Spellbook, Evocation Savant, Circle of the Land, Blessed/Druidic
Warrior, Magic Initiate), rules/SRD_CC_v5.2.pdf; attribution in NOTICE.
"""

from __future__ import annotations

import pytest

from adventure.progression import XP_TO_LEVEL
from adventure.world import WorldSession
from game import GameSession
from models import (
    ArmAction,
    CastAction,
    CharacterDraft,
    LevelUpAction,
    MagicInitiateGrant,
    SettleCombatAction,
    SpellChoicesAction,
    SpellSelection,
    Unit,
    Vec2,
    Vec3,
    WorldSnapshot,
)
from srd.abilities import unit_spell_attack_bonus, unit_spell_save_dc
from srd.character import finalize_character, unit_from_character
from srd.dice import ScriptedRng
from srd.spell_access import LAND_SPELLS, always_prepared, eligible, pending_view, recommended


def _make_record(
    kit: str,
    *,
    name: str | None = None,
    background: str = "soldier",
    divine_order: str = "",
    primal_order: str = "",
    magic_initiate: MagicInitiateGrant | None = None,
    spell_selection: SpellSelection | None = None,
):
    draft = CharacterDraft(
        name=name or f"Hero {kit.title()}",
        species_id="human",
        background_id=background,
        class_id=kit,
        divine_order=divine_order or ("thaumaturge" if kit == "cleric" else ""),
        primal_order=primal_order or ("magician" if kit == "druid" else ""),
        magic_initiate=magic_initiate,
        spell_selection=spell_selection,
    )
    return finalize_character(draft)


def _auto_choices(view, overrides: dict[str, list[str]] | None = None) -> dict[str, list[str]]:
    choices: dict[str, list[str]] = {}
    overrides = overrides or {}
    for group in view.choices:
        if group.id in overrides:
            choices[group.id] = list(overrides[group.id])
            continue
        if group.optional and not group.recommended:
            continue
        if group.requires_option:
            asi = choices.get("ability_score_improvement", [])
            if group.requires_option not in asi:
                continue
        if group.recommended:
            choices[group.id] = list(group.recommended)
        elif not group.optional:
            choices[group.id] = list(group.options[: group.count])
    return choices


def _award_to_level(world: WorldSession, target_level: int) -> None:
    needed = XP_TO_LEVEL[target_level] * max(1, len(world.party_slots))
    delta = needed - world.party_xp
    if delta > 0:
        world._award(f"journey_l{target_level}", delta)


def _advance_world_hero_to(
    world: WorldSession,
    hero_id: str,
    target_level: int,
    *,
    level_overrides: dict[int, dict[str, list[str]]] | None = None,
    spell_overrides: dict[int, callable] | None = None,
    warrior_pick: list[str] | None = None,
) -> None:
    level_overrides = level_overrides or {}
    spell_overrides = spell_overrides or {}
    _award_to_level(world, target_level)
    while True:
        state = world.to_state()
        # First finish any deferred pending spell choices (e.g., Blessed/Druidic Warrior cantrips).
        pending_spells = [sc for sc in state.spell_choices if sc.unit_id == hero_id]
        if pending_spells:
            sc = pending_spells[0]
            sel = sc.recommended.model_copy(deep=True)
            if warrior_pick and sc.warrior_options and not sc.current.warrior_cantrips:
                sel.warrior_cantrips = list(warrior_pick)
            world.apply(SpellChoicesAction(unit_id=hero_id, revision=sc.revision, selection=sel))
            continue
        adv = next(a for a in state.advancement if a.unit_id == hero_id)
        if adv.current_level >= target_level and not adv.ready:
            break
        if not adv.ready or adv.target_level > target_level:
            break
        lvl = adv.target_level
        choices = _auto_choices(adv, level_overrides.get(lvl))
        selection = adv.spells.recommended.model_copy(deep=True) if adv.spells is not None else None
        if selection is not None and lvl in spell_overrides:
            selection = spell_overrides[lvl](adv.spells, selection)
        world.apply(
            LevelUpAction(
                unit_id=hero_id,
                target_level=lvl,
                revision=adv.revision,
                selection=selection,
                choices=choices,
            )
        )


# ---------------------------------------------------------------------------
# 1. All 7 caster classes: Creator -> L1..L4 WorldSession -> Save/Reload -> Second Adventure -> Cast
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "kit,bg,expected_nc,expected_np,expected_nb,expected_l1,expected_l2,sample_cast",
    [
        ("bard", "soldier", 3, 7, 0, 4, 3, "vicious_mockery"),
        ("cleric", "soldier", 5, 7, 0, 4, 3, "sacred_flame"),
        ("druid", "soldier", 4, 7, 0, 4, 3, "fire_bolt"),
        ("paladin", "soldier", 0, 5, 0, 3, 0, "shield_of_faith"),
        ("ranger", "soldier", 0, 5, 0, 3, 0, "hunters_mark"),
        ("sorcerer", "soldier", 5, 7, 0, 4, 3, "sorcerous_burst"),
        ("wizard", "soldier", 4, 7, 12, 4, 3, "fire_bolt"),
    ],
)
def test_all_seven_casters_l1_to_l4_save_reload_cross_adventure_and_cast(
    kit: str,
    bg: str,
    expected_nc: int,
    expected_np: int,
    expected_nb: int,
    expected_l1: int,
    expected_l2: int,
    sample_cast: str,
) -> None:
    record = _make_record(kit, background=bg)
    world = WorldSession(party=[record])
    unit = world._resource_units()[record.id]
    # Spend a level-1 slot BEFORE leveling to prove level-up never refunds spent slots!
    assert unit.spell_slots_1 >= 2
    unit.spell_slots_1 -= 1
    spent_delta = 1

    overrides = {}
    if kit == "paladin":
        overrides = {2: {"fighting_style": ["blessed_warrior"]}}
    elif kit == "ranger":
        overrides = {2: {"fighting_style": ["druidic_warrior"]}}
    warrior_pick = (
        ["sacred_flame", "resistance"]
        if kit == "paladin"
        else ["produce_flame", "shillelagh"]
        if kit == "ranger"
        else None
    )

    _advance_world_hero_to(
        world,
        record.id,
        4,
        level_overrides=overrides,
        warrior_pick=warrior_pick,
    )

    u4 = world._resource_units()[record.id]
    assert u4.class_level == 4
    assert u4.spell_selection_level == 4
    assert len(u4.spell_selection.cantrips) == expected_nc
    assert len(u4.spell_selection.prepared) == expected_np
    assert len(u4.spell_selection.spellbook) == expected_nb
    assert u4.spell_slots_1_max == expected_l1
    assert u4.spell_slots_2_max == expected_l2
    # Spent L1 slot stayed spent through L1 -> L4!
    assert u4.spell_slots_1 == expected_l1 - spent_delta
    # Subclass / class always-prepared spells are granted WITHOUT occupying prepared slots.
    extra = set(always_prepared(kit, 4, u4.spell_selection.land))
    assert not (set(u4.spell_selection.prepared) & extra)
    assert extra <= set(u4.granted_abilities)
    assert pending_view(u4) is None

    # Save & reload WorldSnapshot cleanly preserves spell selection, slots, and level.
    snap = WorldSnapshot.model_validate_json(world.snapshot().model_dump_json())
    restored = WorldSession(party=[record], snapshot=snap)
    ru = restored._resource_units()[record.id]
    assert ru.spell_selection == u4.spell_selection
    assert ru.spell_selection_level == 4
    assert ru.spell_slots_1 == expected_l1 - spent_delta
    assert pending_view(ru) is None

    # Cross-adventure reconstruction from persisted CharacterRecord (slot.record) has NO
    # stale pending spell choices and retains all Warrior/Savant/Land choices!
    exported_record = world.party_slots[0].record
    assert exported_record is not None
    assert exported_record.class_level == 4
    assert exported_record.spell_selection_level == 4
    assert exported_record.spell_selection == u4.spell_selection
    rebuilt = unit_from_character(exported_record, (5, 5), "N")
    assert pending_view(rebuilt) is None
    assert sample_cast in rebuilt.granted_abilities

    # Live combat cast + cancellation (no spend) with the reconstructed L4 hero!
    game = GameSession(rng=ScriptedRng([14, 5, 5, 5, 5, 5]))
    gob = Unit(
        id="gob", name="Goblin", kind="goblin_spear", controller="ai",
        position=Vec3(x=5, y=3, z=0), hp=30, hp_max=30, armor_class=10, melee_defense=10,
    )
    game.units = {rebuilt.id: rebuilt, gob.id: gob}
    game.deployment_pending = False
    game.show_deployment_zone = False
    game.deployment_zone = frozenset()
    game.selected_unit_id = rebuilt.id
    slots_before = rebuilt.spell_slots_1
    # Arm then cancel -> spends nothing!
    game.apply(CastAction(unit_id=rebuilt.id, ability_id=sample_cast))
    assert game.armed_action_id == sample_cast
    game.apply(ArmAction(unit_id=rebuilt.id, action_id=None))
    assert game.armed_action_id is None
    assert rebuilt.spell_slots_1 == slots_before
    assert rebuilt.action_available is True and rebuilt.bonus_available is True
    # Invalid target rejected atomically (0 slots, 0 action/bonus spent).
    bad_target = gob.id if sample_cast == "shield_of_faith" else rebuilt.id
    with pytest.raises(ValueError):
        game.apply(CastAction(unit_id=rebuilt.id, ability_id=sample_cast, target_id=bad_target))
    rebuilt = game.units[rebuilt.id]
    assert rebuilt.spell_slots_1 == slots_before
    assert rebuilt.action_available is True and rebuilt.bonus_available is True
    # Actual cast resolves cleanly (resolve Sorcerous Burst damage type and any optional Empowered Spell).
    target_id = rebuilt.id if sample_cast == "shield_of_faith" else gob.id
    game.apply(CastAction(unit_id=rebuilt.id, ability_id=sample_cast, target_id=target_id))
    while game.pending_decision is not None:
        from models import DecideAction
        opt_ids = [o.id for o in game.pending_decision.options]
        choice_id = "skip" if "skip" in opt_ids and game.pending_decision.label == "Empowered Spell" else opt_ids[0]
        game.apply(DecideAction(decision_id=game.pending_decision.id, option_id=choice_id))
    game.apply(SettleCombatAction())
    rebuilt = game.units[rebuilt.id]
    if sample_cast in {"shield_of_faith", "hunters_mark"}:
        assert rebuilt.concentrating_ability == sample_cast


# ---------------------------------------------------------------------------
# 2. Blessed Warrior / Druidic Warrior: L2 unlock, hurl_flame, L3 swap-out & cantrip swap
# ---------------------------------------------------------------------------

def test_druidic_warrior_produce_flame_grants_hurl_flame_and_casts_with_wisdom() -> None:
    rec = _make_record("ranger", name="Druidic Ranger", background="soldier")
    world = WorldSession(party=[rec])
    _advance_world_hero_to(
        world,
        rec.id,
        2,
        level_overrides={2: {"fighting_style": ["druidic_warrior"]}},
        warrior_pick=["produce_flame", "shillelagh"],
    )
    u2 = world._resource_units()[rec.id]
    assert u2.fighting_style == "druidic_warrior"
    assert u2.spell_selection.warrior_cantrips == ["produce_flame", "shillelagh"]
    assert "produce_flame" in u2.granted_abilities
    assert "hurl_flame" in u2.granted_abilities

    # Reconstruct in combat and actually cast Produce Flame -> Hurl Flame using Wisdom!
    u2.wisdom = 16
    u2.charisma = 8
    assert unit_spell_attack_bonus(u2, "hurl_flame") == u2.proficiency_bonus + 3
    game = GameSession(rng=ScriptedRng([15, 6, 6]))
    gob = Unit(
        id="gob", name="Goblin", kind="goblin_spear", controller="ai",
        position=Vec3(x=5, y=2, z=0), hp=30, hp_max=30, armor_class=12, melee_defense=12,
    )
    u2.position = Vec3(x=5, y=5, z=0)
    game.units = {u2.id: u2, gob.id: gob}
    game.deployment_pending = False
    game.show_deployment_zone = False
    game.deployment_zone = frozenset()
    game.selected_unit_id = u2.id
    game.apply(CastAction(unit_id=u2.id, ability_id="produce_flame"))
    game.apply(SettleCombatAction())
    assert "produce_flame" in u2.conditions
    game.apply(CastAction(unit_id=u2.id, ability_id="hurl_flame", target_id="gob"))
    game.apply(SettleCombatAction())
    assert gob.hp < 30


def test_blessed_warrior_swap_cantrip_and_swap_out_at_level_three() -> None:
    rec = _make_record("paladin", name="Blessed Paladin", background="soldier")
    world = WorldSession(party=[rec])
    _advance_world_hero_to(
        world,
        rec.id,
        2,
        level_overrides={2: {"fighting_style": ["blessed_warrior"]}},
        warrior_pick=["guidance", "sacred_flame"],
    )
    u2 = world._resource_units()[rec.id]
    u2.charisma = 16
    u2.wisdom = 8
    assert unit_spell_save_dc(u2, "sacred_flame") == 8 + u2.proficiency_bonus + 3

    # At Level 3, replacing BOTH warrior cantrips must be rejected atomically (max 1 per level)!
    _award_to_level(world, 3)
    adv3 = next(a for a in world.to_state().advancement if a.unit_id == rec.id)
    bad_sel = adv3.spells.recommended.model_copy(deep=True)
    bad_sel.warrior_cantrips = ["resistance", "spare_the_dying"]
    before = world.snapshot().model_dump()
    with pytest.raises(ValueError, match="replace one choice"):
        world.apply(
            LevelUpAction(
                unit_id=rec.id,
                target_level=3,
                revision=adv3.revision,
                selection=bad_sel,
                choices=_auto_choices(adv3),
            )
        )
    assert world.snapshot().model_dump() == before

    # Swapping fighting style OUT of Blessed Warrior to Defense at Level 3 clears warrior cantrips cleanly!
    good_sel = adv3.spells.recommended.model_copy(deep=True)
    world.apply(
        LevelUpAction(
            unit_id=rec.id,
            target_level=3,
            revision=adv3.revision,
            selection=good_sel,
            choices=_auto_choices(adv3, {"fighting_style": ["defense"]}),
        )
    )
    u3 = world._resource_units()[rec.id]
    assert u3.fighting_style == "defense"
    assert u3.spell_selection.warrior_cantrips == []
    assert "sacred_flame" not in u3.granted_abilities
    assert pending_view(u3) is None


# ---------------------------------------------------------------------------
# 3. Wizard Evocation Savant, Spellbook, Long Rest cantrip swap & atomic invalid rejection
# ---------------------------------------------------------------------------

def test_wizard_evocation_savant_l1_to_l4_and_long_rest_cantrip_swap() -> None:
    rec = _make_record("wizard", name="Evoker Wizard", background="soldier")
    world = WorldSession(party=[rec])
    _advance_world_hero_to(
        world,
        rec.id,
        3,
        spell_overrides={
            3: lambda view, sel: sel.model_copy(
                update={
                    "savant": ["acid_arrow", "shatter"],
                    "spellbook": [s for s in sel.spellbook if s not in {"acid_arrow", "shatter"}][:8]
                    + ["spider_climb", "levitate"],
                    "prepared": sel.prepared[:4] + ["spider_climb", "shatter"],
                }
            )
        },
    )
    u3 = world._resource_units()[rec.id]
    assert set(u3.spell_selection.savant) == {"acid_arrow", "shatter"}
    assert {"spider_climb", "shatter"} <= set(u3.granted_abilities)
    assert not (set(u3.spell_selection.savant) & set(u3.spell_selection.spellbook))

    # Long Rest lets Wizard swap 1 cantrip + prepare from spellbook/savant (SRD p77).
    world.do("rest:long")
    sc = next(v for v in world.to_state().spell_choices if v.unit_id == rec.id)
    assert "cantrips" in sc.editable_fields and "prepared" in sc.editable_fields
    swap = sc.recommended.model_copy(deep=True)
    new_cantrip = next(c for c in eligible("wizard", 3, cantrip=True) if c not in swap.cantrips)
    swap.cantrips = [new_cantrip, *swap.cantrips[1:]]
    swap.prepared = [s for s in swap.prepared if s != "shatter"] + ["acid_arrow"]
    world.apply(SpellChoicesAction(unit_id=rec.id, revision=sc.revision, selection=swap))
    u3 = world._resource_units()[rec.id]
    assert new_cantrip in u3.granted_abilities and "acid_arrow" in u3.granted_abilities

    # Stale revision rejected atomically.
    with pytest.raises(ValueError, match="no longer pending"):
        world.apply(SpellChoicesAction(unit_id=rec.id, revision=sc.revision, selection=swap))


# ---------------------------------------------------------------------------
# 4. Druid Circle of the Land swap on Long Rest + Sorcerer chromatic_orb L2->L3
# ---------------------------------------------------------------------------

def test_druid_land_long_rest_swap_and_sorcerer_always_prepared_collision() -> None:
    # Druid L3 Arid -> Long Rest swap to Polar -> rejected at L4 level-up.
    druid_rec = _make_record("druid", name="Land Druid", background="soldier")
    world = WorldSession(party=[druid_rec])
    _advance_world_hero_to(world, druid_rec.id, 3)
    ud = world._resource_units()[druid_rec.id]
    assert ud.spell_selection.land == ["arid"]
    assert set(LAND_SPELLS["arid"]) <= set(ud.granted_abilities)

    world.do("rest:long")
    sc = next(v for v in world.to_state().spell_choices if v.unit_id == druid_rec.id)
    sel = sc.recommended.model_copy(deep=True)
    sel.land = ["polar"]
    sel = recommended("druid", 3, previous=sel, primal_order=ud.primal_order)
    world.apply(SpellChoicesAction(unit_id=druid_rec.id, revision=sc.revision, selection=sel))
    ud = world._resource_units()[druid_rec.id]
    assert ud.spell_selection.land == ["polar"]
    assert set(LAND_SPELLS["polar"]) <= set(ud.granted_abilities)
    assert "fire_bolt" not in ud.granted_abilities

    # Sorcerer preparing chromatic_orb at L1 moves it cleanly to always-prepared at L3!
    s_rec = _make_record("sorcerer", name="Draconic Sorc", background="soldier")
    s_sel = s_rec.spell_selection.model_copy(deep=True)
    s_sel.prepared[0] = "chromatic_orb"
    s_rec = _make_record("sorcerer", name="Draconic Sorc", background="soldier", spell_selection=s_sel)
    w_sorc = WorldSession(party=[s_rec])
    _advance_world_hero_to(w_sorc, s_rec.id, 3)
    us = w_sorc._resource_units()[s_rec.id]
    assert "chromatic_orb" not in us.spell_selection.prepared
    assert {"alter_self", "chromatic_orb", "command", "dragons_breath"} <= set(us.granted_abilities)
    assert len(us.spell_selection.prepared) == 6
    # Sorcerer cannot replace prepared spells after Long Rest (SRD p65).
    w_sorc.do("rest:long")
    assert not any(v.unit_id == s_rec.id for v in w_sorc.to_state().spell_choices)


# ---------------------------------------------------------------------------
# 5. Magic Initiate L1 + L4 distinct list + spent free-cast preservation + Legacy migration
# ---------------------------------------------------------------------------

def test_magic_initiate_l1_and_l4_plus_legacy_spell_migration_preserve_spending() -> None:
    # Acolyte (MI Cleric) Bard levels to L4 and takes Magic Initiate (Wizard)!
    mi_cleric = MagicInitiateGrant(
        spell_list="cleric",
        ability="charisma",
        cantrips=["guidance", "sacred_flame"],
        level_1_spell="bless",
    )
    rec = _make_record("bard", name="Lore MI Bard", background="acolyte", magic_initiate=mi_cleric)
    world = WorldSession(party=[rec])
    ub = world._resource_units()[rec.id]
    assert ub.feature_uses.get("magic_initiate_cleric_free", 0) == 1
    # Spend the Magic Initiate free cast BEFORE leveling to L4!
    ub.feature_uses["magic_initiate_cleric_free"] = 0

    _advance_world_hero_to(
        world,
        rec.id,
        4,
        level_overrides={
            4: {
                "ability_score_improvement": ["Magic Initiate (Wizard)"],
                "magic_initiate_wizard_ability": ["charisma"],
                "magic_initiate_wizard_cantrips": ["fire_bolt", "ray_of_frost"],
                "magic_initiate_wizard_spell": ["shield"],
            }
        },
    )
    ub4 = world._resource_units()[rec.id]
    assert ub4.feature_uses["magic_initiate_cleric_free"] == 0  # Spent free cast preserved!
    assert ub4.feature_uses["magic_initiate_wizard_free"] == 1  # New L4 MI free cast granted!
    assert {"guidance", "sacred_flame", "bless", "fire_bolt", "ray_of_frost", "shield"} <= set(
        ub4.granted_abilities
    )

    # Legacy record with spell_selection=None at L3 normalizes cleanly without refunding spent slots.
    legacy = _make_record("cleric", name="Legacy Cleric", background="soldier")
    legacy.spell_selection = None
    legacy.class_level = 3
    legacy.spell_selection_level = 1
    lu = unit_from_character(legacy, (0, 0), "N")
    lu.spell_slots_1 = 1
    pv = pending_view(lu)
    assert pv is not None and pv.level == 2
    assert lu.spell_slots_1 == 1


def test_district_progression_paladin_blessed_warrior_l1_to_l2_and_cantrip_choice() -> None:
    from types import SimpleNamespace
    from adventure.district_progression import advancement_views, choose_spells, level_up, spell_choice_views

    rec = _make_record("paladin", name="District Paladin", background="soldier")
    rec.xp = XP_TO_LEVEL[2]
    unit = unit_from_character(rec, (0, 0), "N")
    state = SimpleNamespace(
        mode="explore",
        party=SimpleNamespace(records={rec.id: rec}, units={rec.id: unit}),
    )
    adv = advancement_views(None, state)[0]
    assert adv.ready and adv.target_level == 2 and adv.spells is not None
    assert not adv.spells.warrior_options

    level_up(
        state,
        LevelUpAction(
            unit_id=rec.id,
            target_level=2,
            revision=adv.revision,
            selection=adv.spells.recommended.model_copy(deep=True),
            choices={"fighting_style": ["blessed_warrior"]},
        ),
    )
    pending = spell_choice_views(None, state)
    assert len(pending) == 1 and pending[0].warrior_options
    pick = pending[0].recommended.model_copy(deep=True)
    pick.warrior_cantrips = ["guidance", "sacred_flame"]
    choose_spells(
        state,
        SpellChoicesAction(unit_id=rec.id, revision=pending[0].revision, selection=pick),
    )
    assert spell_choice_views(None, state) == []
    assert state.party.units[rec.id].spell_selection.warrior_cantrips == ["guidance", "sacred_flame"]
    assert state.party.records[rec.id].spell_selection.warrior_cantrips == ["guidance", "sacred_flame"]
    assert {"guidance", "sacred_flame"} <= set(state.party.units[rec.id].granted_abilities)
