"""C1 & C4 ten-class L1–L4 progression, rest recovery, legacy review, and cross-adventure acceptance.

Canonical rules: Character Creation, Level Advancement, Classes (Barbarian, Bard, Cleric,
Druid, Fighter, Paladin, Ranger, Rogue, Sorcerer, Wizard), Feats, and Resting in
rules/SRD_CC_v5.2.pdf; attribution in repo-root NOTICE.
"""

from __future__ import annotations

import pytest

from adventure.advancement import preview
from adventure.catalog import load_adventure
from adventure.level_choices import apply_level_choices
from adventure.progression import XP_TO_LEVEL
from adventure.resources import (
    advance_level,
    arcane_recovery_options,
    feature_capacity,
    recover,
    recover_short_rest,
    spend_hit_die,
    use_arcane_recovery,
)
from adventure.world import WorldSession
from combat import effective_ac
from game import GameSession
from models import (
    CastAction,
    CharacterDraft,
    DecideAction,
    LevelUpAction,
    SpellChoicesAction,
    Unit,
    Vec2,
    Vec3,
    WorldSnapshot,
)
from parties import begin_adventure, checkpoint, new_party
from persist import JsonStore
from srd.abilities import granted_ability_ids_for
from srd.character import character_options, finalize_character, unit_from_character
from srd.dice import Dice, ScriptedRng
from srd.kits import CLASS_SPECS
from srd.spell_access import pending_view

ALL_TEN_CLASSES = (
    "barbarian",
    "bard",
    "cleric",
    "druid",
    "fighter",
    "paladin",
    "ranger",
    "rogue",
    "sorcerer",
    "wizard",
)


def _draft_for(class_id: str, *, background_id: str = "soldier") -> CharacterDraft:
    return CharacterDraft(
        name=f"C4 {class_id.title()}",
        species_id="human",
        background_id=background_id,
        class_id=class_id,
        divine_order="thaumaturge" if class_id == "cleric" else "",
        primal_order="magician" if class_id == "druid" else "",
    )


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


def _advance_to_level(
    world: WorldSession,
    hero_id: str,
    target_level: int,
    *,
    overrides: dict[int, dict[str, list[str]]] | None = None,
) -> list[int]:
    overrides = overrides or {}
    needed = XP_TO_LEVEL[target_level] * max(1, len(world.party_slots))
    delta = needed - world.party_xp
    if delta > 0:
        world._award(f"c4_xp_l{target_level}", delta)
    visited: list[int] = []
    while True:
        state = world.to_state()
        pending_spells = [sc for sc in state.spell_choices if sc.unit_id == hero_id]
        if pending_spells:
            sc = pending_spells[0]
            world.apply(
                SpellChoicesAction(
                    unit_id=hero_id,
                    revision=sc.revision,
                    selection=sc.recommended.model_copy(deep=True),
                )
            )
            continue
        adv = next(a for a in state.advancement if a.unit_id == hero_id)
        if adv.current_level >= target_level and not adv.ready:
            break
        if not adv.ready or adv.target_level > target_level:
            break
        lvl = adv.target_level
        visited.append(lvl)
        # Truthful preview checks on every level gain.
        assert any("Maximum HP" in g for g in adv.gains)
        assert not any("Subclass coverage is incomplete" in lim for lim in adv.limitations)
        if adv.class_id == "druid" and lvl in {2, 4}:
            assert any(("Wolf and Rat" if lvl == 2 else "Black Bear") in gain for gain in adv.gains)
        # Atomic stale-revision rejection must change nothing.
        before_dump = world._resource_units()[hero_id].model_dump()
        with pytest.raises(ValueError):
            world.apply(
                LevelUpAction(
                    unit_id=hero_id,
                    target_level=lvl,
                    revision=adv.revision + 99,
                    selection=adv.spells.recommended.model_copy(deep=True) if adv.spells else None,
                    choices=_auto_choices(adv, overrides.get(lvl)),
                )
            )
        assert world._resource_units()[hero_id].model_dump() == before_dump
        world.apply(
            LevelUpAction(
                unit_id=hero_id,
                target_level=lvl,
                revision=adv.revision,
                selection=adv.spells.recommended.model_copy(deep=True) if adv.spells else None,
                choices=_auto_choices(adv, overrides.get(lvl)),
            )
        )
    return visited


def test_creator_catalog_and_class_specs_reflect_ten_class_readiness() -> None:
    opts = character_options()
    by_id = {c.id: c for c in opts.classes}
    for class_id in ALL_TEN_CLASSES:
        assert by_id[class_id].selectable is True
        assert by_id[class_id].reason is None
        assert CLASS_SPECS[class_id].subclasses_unwired == ()
        assert CLASS_SPECS[class_id].unwired_l1 == ()
    # C5 expanded: Monk and Warlock are now live alongside the original 10 classes (12/12 SRD 5.2 classes).
    for expanded in ("monk", "warlock"):
        assert by_id[expanded].selectable is True
        assert by_id[expanded].reason is None
        assert CLASS_SPECS[expanded].subclasses_unwired == ()
        assert CLASS_SPECS[expanded].unwired_l1 == ()
    # Cleric Thaumaturge & Druid Magician are live and must not show unwired warnings.
    for order in by_id["cleric"].divine_orders:
        assert order.selectable is True
        assert order.reason is None
    for order in by_id["druid"].primal_orders:
        assert order.selectable is True
        assert order.reason is None
    # All four backgrounds have wired origin feats.
    assert all(bg.feat_wired for bg in opts.backgrounds)


@pytest.mark.parametrize(
    "class_id,spend_resource,level_overrides,expected_subclass,sheet_keyword,combat_ability",
    [
        ("barbarian", "rage", {4: {"ability_score_improvement": ["Constitution +2"]}}, "berserker", "Frenzy", "rage"),
        ("bard", "bardic", {4: {"ability_score_improvement": ["Charisma +2"]}}, "college_of_lore", "Cutting Words", "vicious_mockery"),
        ("cleric", "slot1", {4: {"ability_score_improvement": ["Wisdom +2"]}}, "life_domain", "Preserve Life", "sacred_flame"),
        ("druid", "slot1", {4: {"ability_score_improvement": ["Wisdom +2"]}}, "circle_of_the_land", "Land's Aid", "lands_aid"),
        ("fighter", "second_wind", {4: {"ability_score_improvement": ["Strength +2"]}}, "champion", "Tactical Mind", "second_wind"),
        ("paladin", "lay_on_hands", {2: {"fighting_style": ["blessed_warrior"]}, 4: {"ability_score_improvement": ["Strength +2"]}}, "devotion", "Oath of Devotion", "divine_sense"),
        ("ranger", "hunters_mark_free", {2: {"fighting_style": ["druidic_warrior"]}, 4: {"ability_score_improvement": ["Dexterity +2"]}}, "hunter", "Hunter's Lore", "hunters_mark"),
        ("rogue", None, {4: {"ability_score_improvement": ["Dexterity +2"]}}, "thief", "Fast Hands", "steady_aim"),
        ("sorcerer", "innate_sorcery", {2: {"metamagic": ["subtle", "quickened"]}, 4: {"ability_score_improvement": ["Charisma +2"]}}, "draconic_sorcery", "Draconic Resilience", "innate_sorcery"),
        ("wizard", "slot1", {4: {"ability_score_improvement": ["Intelligence +2"]}}, "evoker", "Evocation Savant", "fire_bolt"),
    ],
)
def test_ten_class_full_progression_persistence_and_cross_adventure_journey(
    tmp_path,
    class_id: str,
    spend_resource: str | None,
    level_overrides: dict[int, dict[str, list[str]]],
    expected_subclass: str,
    sheet_keyword: str,
    combat_ability: str,
) -> None:
    store = JsonStore(tmp_path)
    record = finalize_character(_draft_for(class_id))
    store.put_character(record)
    party = new_party(f"Party {class_id.title()}", [record])
    store.put_party(party)

    # 1. Start Drowned Mill with SavedParty and spend an L1 resource before advancing.
    world = begin_adventure(party, "drowned_mill")
    u1 = world._resource_units()[record.id]
    if spend_resource == "slot1":
        u1.spell_slots_1 -= 1
    elif spend_resource == "lay_on_hands":
        u1.feature_uses["lay_on_hands"] -= 3
    elif spend_resource is not None:
        u1.feature_uses[spend_resource] -= 1

    # 2. Sequential L1 -> L2 -> L3 -> L4 advancement.
    visited = _advance_to_level(world, record.id, 4, overrides=level_overrides)
    assert visited[:3] == [2, 3, 4] or 4 in visited

    u4 = world._resource_units()[record.id]
    assert u4.class_level == 4
    assert u4.subclass == expected_subclass
    assert u4.level_four_feat == "ability_score_improvement"
    assert pending_view(u4) is None

    # Spent L1 resource stayed spent through L1 -> L4 (never refunded).
    cap4 = feature_capacity(u4)
    if spend_resource == "slot1":
        assert u4.spell_slots_1 == u4.spell_slots_1_max - 1
    elif spend_resource == "lay_on_hands":
        assert u4.feature_uses["lay_on_hands"] == cap4["lay_on_hands"] - 3
    elif spend_resource is not None:
        assert u4.feature_uses[spend_resource] == cap4[spend_resource] - 1

    # Truthful L4 cap sheet preview includes class feature summary.
    final_adv = next(a for a in world.to_state().advancement if a.unit_id == record.id)
    assert final_adv.ready is False
    assert any(sheet_keyword in line for line in final_adv.gains), final_adv.gains

    # Ranger Deft Explorer languages must be synced onto slot.record immediately.
    if class_id == "ranger":
        assert len(world.party_slots[0].record.languages) >= 5  # 3 starting + 2 Deft Explorer

    # Sorcerer Metamagic choice label no longer claims Subtle is unwired.
    if class_id == "sorcerer":
        assert "subtle" in u4.metamagic_choices
        assert any("Subtle" in line for line in final_adv.gains)

    # 3. Durable checkpoint + JsonStore reload + cross-adventure departure to Hollowbeck.
    updated_party, save_rec = checkpoint(world, party, f"save-{class_id}", "drowned_mill")
    store.commit_party(updated_party, save_rec)

    fresh_store = JsonStore(tmp_path)
    loaded_save = fresh_store.get_save(f"save-{class_id}")
    loaded_party = fresh_store.get_party(party.id)
    reloaded = WorldSession(
        ir=load_adventure("drowned_mill"),
        party=loaded_party.members,
        snapshot=WorldSnapshot.model_validate_json(loaded_save.world.model_dump_json()),
    )
    ru4 = reloaded._resource_units()[record.id]
    assert ru4.class_level == 4
    assert ru4.subclass == expected_subclass
    assert ru4.level_four_feat == "ability_score_improvement"
    assert ru4.hp_max == u4.hp_max
    assert ru4.languages == u4.languages

    # Cross-adventure entry into Hollowbeck preserves earned L4, XP, and spent resources.
    hollowbeck = begin_adventure(loaded_party, "hollowbeck")
    assert hollowbeck.entry_earned_levels[record.id] == 4
    hu4 = hollowbeck._resource_units()[record.id]
    assert hu4.class_level == 4
    assert hu4.subclass == expected_subclass
    if spend_resource == "slot1":
        assert hu4.spell_slots_1 == hu4.spell_slots_1_max - 1
    elif spend_resource == "lay_on_hands":
        assert hu4.feature_uses["lay_on_hands"] == cap4["lay_on_hands"] - 3
    elif spend_resource is not None:
        assert hu4.feature_uses[spend_resource] == cap4[spend_resource] - 1

    # 4. Reconstructed L4 character enters live combat and activates its signature ability.
    rebuilt = unit_from_character(loaded_party.members[0], (5, 5), "N")
    if class_id == "druid":
        from srd.wild_shape import known_forms
        expected = ["wolf", "rat", "black_bear"]
        assert loaded_party.members[0].wild_shape_forms == expected
        for projection in (u4, ru4, hu4, rebuilt):
            assert [form.id for form in known_forms(projection)] == expected
    rebuilt.hp = max(1, rebuilt.hp_max - 4)  # Ensure Second Wind / heals have room.
    gob = Unit(
        id="gob", name="Goblin", kind="goblin_spear", controller="ai",
        position=Vec3(x=5, y=3, z=0), hp=30, hp_max=30, armor_class=10, melee_defense=10,
    )
    game = GameSession(rng=ScriptedRng([6, 5, 5, 5, 5, 5]))
    game.units = {rebuilt.id: rebuilt, gob.id: gob}
    game.deployment_pending = False
    game.show_deployment_zone = False
    game.deployment_zone = frozenset()
    game.selected_unit_id = rebuilt.id

    assert combat_ability in granted_ability_ids_for(rebuilt)
    if combat_ability in {"rage", "second_wind", "divine_sense", "steady_aim", "innate_sorcery"}:
        game.apply(CastAction(unit_id=rebuilt.id, ability_id=combat_ability))
    elif combat_ability == "lands_aid":
        game.apply(CastAction(unit_id=rebuilt.id, ability_id=combat_ability, target=Vec2(x=5, y=3), confirm=True))
        if game.pending_decision is not None:
            game.apply(DecideAction(decision_id=game.pending_decision.id, option_id=game.pending_decision.options[0].id))
    else:
        game.apply(CastAction(unit_id=rebuilt.id, ability_id=combat_ability, target_id=gob.id))
        while game.pending_decision is not None:
            game.apply(DecideAction(decision_id=game.pending_decision.id, option_id=game.pending_decision.options[-1].id))
    # Ability actually spent its action or bonus action.
    after_hero = game.units[rebuilt.id]
    assert not (after_hero.action_available and after_hero.bonus_available)


def test_feature_specific_short_and_long_rest_recovery_across_all_classes() -> None:
    # Build L4 heroes across classes with distinct rest mechanics.
    heroes: dict[str, Unit] = {}
    for class_id in ("fighter", "barbarian", "cleric", "paladin", "druid", "wizard", "bard", "sorcerer", "ranger"):
        rec = finalize_character(_draft_for(class_id, background_id="acolyte" if class_id == "fighter" else "soldier"))
        unit = unit_from_character(rec, (0, 0), "N")
        advance_level(unit, 4)
        if class_id == "paladin":
            unit.subclass = "devotion"
            unit.feature_uses["channel_divinity"] = 2
        heroes[class_id] = unit

    # Spend resources across all heroes.
    heroes["fighter"].feature_uses["second_wind"] = 0
    heroes["fighter"].feature_uses["action_surge"] = 0
    heroes["fighter"].feature_uses["magic_initiate_cleric_free"] = 0
    heroes["fighter"].hp -= 10
    heroes["barbarian"].feature_uses["rage"] = 0
    heroes["cleric"].feature_uses["channel_divinity"] = 0
    heroes["paladin"].feature_uses["channel_divinity"] = 0
    heroes["paladin"].feature_uses["lay_on_hands"] = 2
    heroes["paladin"].feature_uses["divine_smite_free"] = 0
    heroes["druid"].feature_uses["wild_shape"] = 0
    heroes["druid"].familiar_state = {"kind": "familiar_owl", "spirit_type": "fey", "expires_on_long_rest": True}
    heroes["wizard"].spell_slots_1 = 2
    heroes["wizard"].spell_slots_2 = 2
    heroes["bard"].feature_uses["bardic"] = 0
    heroes["sorcerer"].feature_uses["innate_sorcery"] = 0
    heroes["sorcerer"].feature_uses["sorcery_points"] = 0
    heroes["ranger"].feature_uses["hunters_mark_free"] = 0

    # Short Rest: +1 Second Wind, full Action Surge, +1 Rage, +1 Channel Divinity (Cleric & Paladin),
    # +1 Wild Shape, Ranger Hunter's Prey swap flag, Hit Point Die spend, Wizard Arcane Recovery (1/LR).
    for unit in heroes.values():
        recover_short_rest(unit)

    assert heroes["fighter"].feature_uses["second_wind"] == 1
    assert heroes["fighter"].feature_uses["action_surge"] == 1
    assert heroes["fighter"].feature_uses["magic_initiate_cleric_free"] == 0  # Long Rest only
    assert heroes["barbarian"].feature_uses["rage"] == 1
    assert heroes["cleric"].feature_uses["channel_divinity"] == 1
    assert heroes["paladin"].feature_uses["channel_divinity"] == 1
    assert heroes["paladin"].feature_uses["lay_on_hands"] == 2  # Long Rest only
    assert heroes["paladin"].feature_uses["divine_smite_free"] == 0  # Long Rest only
    assert heroes["druid"].feature_uses["wild_shape"] == 1
    assert heroes["druid"].familiar_state.get("kind") == "familiar_owl"  # Persists across Short Rest
    assert heroes["bard"].feature_uses["bardic"] == 0  # L1–L4 Bardic Inspiration is Long Rest
    assert heroes["sorcerer"].feature_uses["sorcery_points"] == 0  # L1–L4 Sorcery Points are Long Rest
    assert heroes["ranger"].hunter_rest_pending is True
    assert heroes["ranger"].feature_uses["hunters_mark_free"] == 0  # Long Rest only

    # Hit Point Die spending works one at a time.
    healed = spend_hit_die(heroes["fighter"], Dice(ScriptedRng([6])))
    assert healed > 0 and heroes["fighter"].hit_dice_spent == 1

    # Wizard L4 Arcane Recovery budget = ceil(4/2) = 2 -> (2, 0) or (0, 1).
    options = arcane_recovery_options(heroes["wizard"])
    assert (0, 1) in options and (2, 0) in options
    use_arcane_recovery(heroes["wizard"], 0, 1)
    assert heroes["wizard"].spell_slots_2 == 3
    assert arcane_recovery_options(heroes["wizard"]) == []  # Once per Long Rest

    # Long Rest: restores everything, expires Wild Companion familiar, resets Arcane Recovery & Hit Dice.
    heroes["fighter"].hp_max_reduction = 5
    for class_id, unit in heroes.items():
        fresh = unit.model_copy(deep=True)
        recover(unit, fresh)

    assert heroes["fighter"].feature_uses["second_wind"] == 3
    assert heroes["fighter"].feature_uses["magic_initiate_cleric_free"] == 1
    assert heroes["fighter"].hit_dice_spent == 0
    assert heroes["fighter"].hp_max_reduction == 0
    assert heroes["barbarian"].feature_uses["rage"] == 3
    assert heroes["cleric"].feature_uses["channel_divinity"] == 2
    assert heroes["paladin"].feature_uses["channel_divinity"] == 2
    assert heroes["paladin"].feature_uses["lay_on_hands"] == 20
    assert heroes["paladin"].feature_uses["divine_smite_free"] == 1
    assert heroes["druid"].feature_uses["wild_shape"] == 2
    assert heroes["druid"].familiar_state == {}  # Wild Companion expires on Long Rest
    assert heroes["wizard"].feature_uses.get("arcane_recovery_used") is None
    assert heroes["bard"].feature_uses["bardic"] == feature_capacity(heroes["bard"])["bardic"]
    assert heroes["sorcerer"].feature_uses["innate_sorcery"] == 2
    assert heroes["sorcerer"].feature_uses["sorcery_points"] == 4
    assert heroes["ranger"].feature_uses["hunters_mark_free"] == 2


def test_level_four_asi_updates_offhand_profile_and_class_derived_stats() -> None:
    # Rogue equipping two Light finesse weapons (shortsword + dagger) in preset 0.
    from gear import normalize
    rogue_rec = finalize_character(_draft_for("rogue"))
    normalize(rogue_rec)
    rogue_rec.equipped.weapon_sets[0].off_hand = "dagger"
    rogue = unit_from_character(rogue_rec, (0, 0), "N")
    advance_level(rogue, 4)
    assert rogue.offhand_profile
    main_atk_before = rogue.attack_bonus
    off_atk_before = rogue.offhand_profile["attack_bonus"]
    off_dmg_before = rogue.offhand_profile["damage_modifier"]
    dex_before = rogue.dexterity

    apply_level_choices(rogue, 4, {"ability_score_improvement": ["Dexterity +2"]})
    assert rogue.dexterity == dex_before + 2
    assert rogue.attack_bonus == main_atk_before + 1
    assert rogue.offhand_profile["attack_bonus"] == off_atk_before + 1
    assert rogue.offhand_profile["damage_modifier"] == off_dmg_before + 1

    # Bard +2 CHA raises Bardic Inspiration capacity while preserving spent uses.
    bard_rec = finalize_character(_draft_for("bard"))
    bard = unit_from_character(bard_rec, (0, 0), "N")
    advance_level(bard, 4)
    bard.feature_uses["bardic"] -= 1
    before_bardic = bard.feature_uses["bardic"]
    apply_level_choices(bard, 4, {"ability_score_improvement": ["Charisma +2"]})
    assert bard.feature_uses["bardic"] == before_bardic + 1

    # Draconic Sorcerer +2 CHA raises Draconic Resilience unarmored AC.
    sorc_rec = finalize_character(_draft_for("sorcerer"))
    sorc = unit_from_character(sorc_rec, (0, 0), "N")
    advance_level(sorc, 4)
    ac_before = effective_ac(sorc)
    apply_level_choices(sorc, 4, {"ability_score_improvement": ["Charisma +2"]})
    assert effective_ac(sorc) == ac_before + 1


def test_legacy_nonblocking_pending_reviews_preserve_spending_and_level() -> None:
    # Simulate a legacy L4 Rogue missing rogue_language and level_four_feat, with damage taken.
    rogue_rec = finalize_character(_draft_for("rogue"))
    world = WorldSession(party=[rogue_rec])
    unit = world._resource_units()[rogue_rec.id]
    advance_level(unit, 4)
    unit.rogue_language = ""
    unit.level_four_feat = ""
    unit.hp -= 5
    world.party_hp[rogue_rec.id] = (unit.hp, unit.hp_max)

    view = preview(unit, 4, 2700, 1, True, level_cap=4)
    assert view.ready is True
    assert view.current_level == 4
    assert view.target_level == 4
    choice_ids = {g.id for g in view.choices}
    assert "ability_score_improvement" in choice_ids
    assert "rogue_language" in choice_ids

    # Submitting empty choices at same level is rejected atomically.
    with pytest.raises(ValueError):
        world.apply(LevelUpAction(unit_id=rogue_rec.id, target_level=4, revision=view.revision, choices={}))

    hp_before = unit.hp
    lang_opt = next(g for g in view.choices if g.id == "rogue_language").options[0]
    world.apply(
        LevelUpAction(
            unit_id=rogue_rec.id,
            target_level=4,
            revision=view.revision,
            choices={"ability_score_improvement": ["Alert"], "rogue_language": [lang_opt]},
        )
    )
    after = world._resource_units()[rogue_rec.id]
    assert after.class_level == 4
    assert after.level_four_feat == "alert"
    assert after.rogue_language == lang_opt
    assert after.hp == hp_before  # Never heals or grants an extra level.

    # Sorcerer Metamagic choice label in preview has no stale Subtle warning.
    sorc_rec = finalize_character(_draft_for("sorcerer"))
    sorc = unit_from_character(sorc_rec, (0, 0), "N")
    v2 = preview(sorc, 2, 300, 1, True, level_cap=4)
    meta_group = next(g for g in v2.choices if g.id == "metamagic")
    assert meta_group.label == "Metamagic"
    assert "subtle" in meta_group.options
