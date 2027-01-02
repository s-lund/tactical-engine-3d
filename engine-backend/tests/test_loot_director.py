"""Deterministic simulation, fairness, rotation, economy & future-wave tests for the
Party-Fitted Major Loot Director (`adventure/loot_director.py`) and Rotating Merchant Stock
(`adventure/merchants.py`).

Rules authority: rules/SRD_CC_v5.2.1.pdf
- Classes -> Core Traits (Weapon Proficiencies & Armor Training, pp. 28-77)
- Equipment -> Weapons & Armor (pp. 91-92)
- Magic Items -> Rarities, Attunement, Identification, Spell Scrolls (pp. 204-253)
- Rogue -> Thief -> Level 13: Use Magic Device (p. 64)
See repo-root NOTICE for required CC-BY-4.0 attribution.
"""
from __future__ import annotations

from copy import deepcopy
import random
from pathlib import Path

import pytest

import campaign_packages
from adventure import loot_director as ld
from adventure import merchants
from adventure.campaign_store import CampaignStore
from campaign_api import dispatch
from campaign_api_models import Barter, BarterBuyLine, BarterSellLine, IntentRequest
from campaign_player import PlayerCampaignSession, portable_party
from models import CharacterDraft, SavedParty
from srd import item_registry as reg
from srd.abilities import ABILITIES
from srd.c5_scrolls import is_spell_scroll, scroll_cast_eligibility, scroll_spell_id
from srd.character import finalize_character, unit_from_character
from srd.gear_pool import ENCOUNTER_LOOT_DROPS, EXTRA_ITEM_NAMES
from srd.item_registry import RegistryItem, get_item
from srd.magic_items import attunement_eligibility, new_item_stack


# ---------------------------------------------------------------------------
# Helpers: Diverse Party Builders
# ---------------------------------------------------------------------------


_DEFAULT_SUBCLASS: dict[str, str] = {
    "fighter": "champion",
    "sorcerer": "draconic_sorcery",
    "cleric": "life_domain",
    "rogue": "thief",
    "wizard": "evoker",
    "barbarian": "berserker",
    "bard": "college_of_lore",
    "paladin": "devotion",
    "ranger": "hunter",
    "druid": "circle_of_the_land",
    "monk": "warrior_of_the_open_hand",
    "warlock": "fiend_patron",
}


def _hero(
    name: str,
    class_id: str,
    *,
    hero_id: str | None = None,
    level: int = 7,
    species_id: str = "human",
    background_id: str = "soldier",
    subclass: str | None = None,
    divine_order: str = "",
    primal_order: str = "",
    fighting_style: str = "",
    scores: dict[str, int] | None = None,
    mastery_weapons: list[str] | None = None,
    main_hand: str | None = None,
    off_hand: str | None = None,
    armor: str | None = None,
    unarmored: bool = False,
):
    draft = CharacterDraft(
        name=name,
        species_id=species_id,
        lineage="high_elf" if species_id == "elf" else "",
        size="small" if species_id == "halfling" else "medium",
        background_id=background_id,
        class_id=class_id,
        score_method="class_array",
    )
    rec = finalize_character(draft, character_id=hero_id)
    rec.class_level = level
    sub = _DEFAULT_SUBCLASS.get(class_id, "") if subclass is None else subclass
    if sub and level >= 3:
        rec.subclass = sub
    if scores:
        for ab, val in scores.items():
            setattr(rec, ab, int(val))
    if divine_order:
        rec.divine_order = divine_order
    if primal_order:
        rec.primal_order = primal_order
    if fighting_style:
        rec.fighting_style = fighting_style
    if mastery_weapons is not None:
        rec.mastery_weapons = list(mastery_weapons)
    if unarmored:
        rec.equipped.armor = None
        rec.equipped.shield = False
        if rec.equipped.weapon_sets:
            rec.equipped.weapon_sets[0].off_hand = None
    elif armor is not None:
        rec.equipped.armor = armor
    if main_hand is not None and rec.equipped.weapon_sets:
        rec.equipped.weapon_sets[0].main_hand = main_hand
        rec.equipped.weapon = main_hand
    if off_hand is not None and rec.equipped.weapon_sets:
        rec.equipped.weapon_sets[0].off_hand = off_hand
        rec.equipped.shield = reg.is_shield_item(off_hand)
    return rec


def _make_session(tmp_path: Path, members: list, *, gold_gp: int = 5000):
    combatants = {}
    synced_members = []
    for m in members:
        u = unit_from_character(m, (0, 0), "N", unit_id=m.id)
        m_copy = m.model_copy(update={"hp_max": u.hp_max, "hp": u.hp})
        combatants[m_copy.id] = u
        synced_members.append(m_copy)
    saved = SavedParty(
        id=f"party-{tmp_path.name}",
        name="Simulation Party",
        members=synced_members,
        combatants=combatants,
        money_cp=gold_gp * 100,
        updated_at="2027-01-02T00:00:00Z",
    )
    ir, cat, bind, _ = campaign_packages.package()
    return PlayerCampaignSession.create(
        CampaignStore(tmp_path),
        ir,
        portable_party(saved),
        catalog=cat,
        bindings=bind,
        party_name=saved.name,
        districts=campaign_packages.registered_districts(),
    )


def _classic_party(level: int = 7) -> list:
    return [
        _hero("Alden", "fighter", hero_id="hero-1-alden", level=level, fighting_style="dueling", mastery_weapons=["longsword", "warhammer", "greatsword"], main_hand="longsword", off_hand="shield"),
        _hero("Elara", "wizard", hero_id="hero-2-elara", level=level, species_id="elf", background_id="sage"),
        _hero("Bram", "cleric", hero_id="hero-3-bram", level=level, species_id="dwarf", background_id="acolyte", divine_order="protector"),
        _hero("Kira", "rogue", hero_id="hero-4-kira", level=level, species_id="halfling", background_id="criminal", mastery_weapons=["dagger", "shortsword"]),
    ]


def _all_martial_str_party(level: int = 9) -> list:
    return [
        _hero("Garrick", "fighter", hero_id="hero-1-garrick", level=level, fighting_style="great_weapon_fighting", scores={"strength": 16, "dexterity": 10, "constitution": 14, "intelligence": 8, "wisdom": 12, "charisma": 10}, mastery_weapons=["greatsword", "maul", "halberd"], main_hand="greatsword", off_hand=None),
        _hero("Helga", "barbarian", hero_id="hero-2-helga", level=level, scores={"strength": 16, "dexterity": 14, "constitution": 15, "intelligence": 8, "wisdom": 10, "charisma": 8}, mastery_weapons=["greataxe", "battleaxe"], main_hand="greataxe", off_hand=None, unarmored=True),
        _hero("Ser Roland", "paladin", hero_id="hero-3-roland", level=level, fighting_style="dueling", scores={"strength": 16, "dexterity": 10, "constitution": 14, "intelligence": 8, "wisdom": 10, "charisma": 14}, mastery_weapons=["longsword", "warhammer"], main_hand="longsword", off_hand="shield"),
        _hero("Tormund", "cleric", hero_id="hero-4-tormund", level=level, species_id="dwarf", background_id="acolyte", divine_order="protector", scores={"strength": 15, "dexterity": 10, "constitution": 14, "intelligence": 8, "wisdom": 15, "charisma": 10}, main_hand="mace", off_hand="shield"),
    ]


def _all_dex_stealth_party(level: int = 9) -> list:
    return [
        _hero("Shade", "rogue", hero_id="hero-1-shade", level=level, species_id="halfling", background_id="criminal", scores={"strength": 8, "dexterity": 16, "constitution": 14, "intelligence": 12, "wisdom": 12, "charisma": 10}, mastery_weapons=["rapier", "shortbow"]),
        _hero("Sylva", "ranger", hero_id="hero-2-sylva", level=level, species_id="elf", background_id="soldier", fighting_style="archery", scores={"strength": 10, "dexterity": 16, "constitution": 13, "intelligence": 10, "wisdom": 14, "charisma": 8}, mastery_weapons=["longbow", "shortsword"], main_hand="longbow", off_hand=None),
        _hero("Vex", "fighter", hero_id="hero-3-vex", level=level, fighting_style="two_weapon_fighting", scores={"strength": 10, "dexterity": 16, "constitution": 14, "intelligence": 10, "wisdom": 12, "charisma": 8}, mastery_weapons=["scimitar", "shortsword", "longbow"], main_hand="scimitar", off_hand="shortsword", armor="studded_leather"),
        _hero("Lyra", "bard", hero_id="hero-4-lyra", level=level, background_id="acolyte", scores={"strength": 8, "dexterity": 15, "constitution": 13, "intelligence": 12, "wisdom": 10, "charisma": 16}),
    ]


def _all_caster_party(level: int = 11) -> list:
    return [
        _hero("Aurelia", "wizard", hero_id="hero-1-aurelia", level=level, species_id="elf", background_id="sage"),
        _hero("Ignis", "sorcerer", hero_id="hero-2-ignis", level=level, background_id="sage"),
        _hero("Malakor", "warlock", hero_id="hero-3-malakor", level=level, background_id="sage"),
        _hero("Rowan", "druid", hero_id="hero-4-rowan", level=level, background_id="acolyte", primal_order="magician"),
    ]


def _unarmored_party(level: int = 11) -> list:
    return [
        _hero("Sora", "monk", hero_id="hero-1-sora", level=level, background_id="acolyte", unarmored=True),
        _hero("Krag", "barbarian", hero_id="hero-2-krag", level=level, scores={"strength": 16, "dexterity": 14, "constitution": 15, "intelligence": 8, "wisdom": 10, "charisma": 8}, main_hand="greataxe", off_hand=None, unarmored=True),
        _hero("Nyx", "sorcerer", hero_id="hero-3-nyx", level=level, background_id="sage", unarmored=True),
        _hero("Vael", "wizard", hero_id="hero-4-vael", level=level, species_id="elf", background_id="sage", unarmored=True),
    ]


# ---------------------------------------------------------------------------
# 1. Diverse-Party 100+ Hoard Simulation (Zero Unusable Major Drops)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("party_label", "party_builder"),
    [
        ("classic", _classic_party),
        ("all_martial_str", _all_martial_str_party),
        ("all_dex_stealth", _all_dex_stealth_party),
        ("all_caster", _all_caster_party),
        ("unarmored", _unarmored_party),
    ],
)
def test_major_loot_simulation_zero_unusable_drops_across_all_tiers(tmp_path: Path, party_label: str, party_builder):
    """Simulate 25+ hoards per party comp (= 125+ total hoards) across Tiers 1-4 and assert
    100% SRD 5.2.1 usability on every single drop (zero 'Sai of Death' dead loot)."""
    tier_specs = [
        ("tier1_wilds", ld.HoardSpec(tier=1, rarities=("uncommon",), theme_tags=("wilds", "martial"), major_count=1, consumable_count=1, scroll_count=1)),
        ("tier2_fire", ld.HoardSpec(tier=2, rarities=("rare", "uncommon"), theme_tags=("fire", "martial"), major_count=2, consumable_count=1, scroll_count=1)),
        ("tier2_stealth", ld.HoardSpec(tier=2, rarities=("rare", "uncommon"), theme_tags=("stealth", "undercastle"), major_count=2, scroll_count=1)),
        ("tier3_arcane", ld.HoardSpec(tier=3, rarities=("very_rare", "rare"), theme_tags=("arcane", "force"), major_count=2, consumable_count=1, scroll_count=1)),
        ("tier4_dragon", ld.HoardSpec(tier=4, rarities=("legendary", "very_rare"), theme_tags=("fire", "holy", "arcane"), major_count=2, consumable_count=1, scroll_count=1)),
    ]

    total_drops = 0
    for idx, (label, spec) in enumerate(tier_specs):
        lvl = {1: 3, 2: 7, 3: 13, 4: 18}[spec.tier]
        session = _make_session(tmp_path / f"{party_label}_{label}", party_builder(level=lvl))
        state = session._work.state

        # Run 5 distinct hoards per tier (25 hoards per party comp -> 125 hoards total!)
        for run in range(5):
            rng = random.Random(1000 * idx + run * 37 + len(party_label))
            drops = ld.roll_hoard(state, spec, encounter_id=f"sim.{party_label}.{label}.{run}", rng=rng)
            assert drops, f"Expected non-empty hoard for {party_label} {label}"
            for d in drops:
                total_drops += 1
                item = get_item(d.item_id)
                assert item is not None, f"Unknown item dropped: {d.item_id}"
                rec = state.party.records[d.recipient_hero]
                unit = state.party.units[d.recipient_hero]
                ok, score = ld.can_hero_use_item(rec, item, unit)
                assert ok and score > 0, (
                    f"UNUSABLE DROP in {party_label}/{label}: {d.item_id} assigned to {rec.name} ({rec.class_id})"
                )

                # Independent SRD 5.2.1 invariant assertions per category
                if item.requires_attunement:
                    probe_rec = rec.model_copy(update={"carried": []})
                    probe_stack = new_item_stack(item.id, identified=True)
                    att_ok, reason = attunement_eligibility(probe_rec, probe_stack, unit)
                    assert att_ok, f"Attunement mismatch for {item.id} on {rec.class_id}: {reason}"
                if item.weapon is not None and item.category == "weapon":
                    assert ld.hero_proficient_with_weapon(rec, item)
                    if rec.class_id == "rogue":
                        assert item.weapon.get("finesse") or item.weapon.get("attack_kind") == "ranged_weapon"
                    if rec.class_id == "monk":
                        assert item.weapon.get("attack_kind") == "melee" and not item.weapon.get("two_handed")
                    if rec.class_id in {"wizard", "sorcerer", "warlock"}:
                        pytest.fail(f"Pure arcane caster {rec.class_id} received martial weapon {item.id}")
                    if party_label == "all_dex_stealth":
                        assert item.weapon.get("finesse") or item.weapon.get("attack_kind") == "ranged_weapon"
                if item.armor is not None and item.armor.get("armor_category") != "none":
                    assert rec.class_id not in {"monk", "wizard", "sorcerer"}
                    smin = item.armor.get("strength_min")
                    if smin and not item.modifiers.get("ignore_strength_min"):
                        assert rec.strength >= int(smin)
                    if rec.class_id == "rogue":
                        assert not item.armor.get("stealth_disadvantage")
                if item.category == "shield":
                    assert rec.class_id in {"fighter", "paladin", "barbarian", "cleric", "druid", "ranger"}
                if item.modifiers.get("unarmored_ac_bonus"):
                    assert not rec.equipped.armor and not rec.equipped.shield
                if is_spell_scroll(item.id):
                    sid = scroll_spell_id(item.id)
                    assert sid is not None and sid in ABILITIES and not ABILITIES[sid].disabled_reason
                    sc_ok, sc_reason, _ = scroll_cast_eligibility(unit, sid)
                    assert sc_ok, f"Unreadable scroll {item.id} assigned to {rec.class_id}: {sc_reason}"

                # Persist drop into party state so spotlight & anti-duplication exercise across hoards
                merchants.acquire_item(state, rec, d.item_id, qty=1, identified=d.identified)

    assert total_drops >= 75


# ---------------------------------------------------------------------------
# 2. GM "Share the Spotlight" Fairness & Unique Anti-Duplication
# ---------------------------------------------------------------------------


def test_spotlight_fairness_and_unique_anti_duplication(tmp_path: Path):
    session = _make_session(tmp_path / "spotlight", _classic_party(level=9))
    state = session._work.state
    rng = random.Random(4242)

    all_nonconsumable_ids: list[str] = []
    specs = list(ld.ENCOUNTER_HOARD_SPECS.items())[:12]
    for enc_id, spec in specs:
        notes = ld.grant_encounter_hoard(state, enc_id, rng=rng)
        assert notes

    counts_by_hero: dict[str, int] = {}
    for hid, rec in state.party.records.items():
        magic_gear = [
            s.id
            for s in rec.carried
            if s.qty > 0 and (m := get_item(s.id)) is not None and m.magic and not m.consumable
        ]
        counts_by_hero[hid] = len(magic_gear)
        all_nonconsumable_ids.extend(magic_gear)

    # Every single hero received magic items, and spotlight spread stays tightly balanced!
    assert min(counts_by_hero.values()) >= 2, f"Unbalanced spotlight counts: {counts_by_hero}"
    assert max(counts_by_hero.values()) - min(counts_by_hero.values()) <= 2, f"Spotlight skew: {counts_by_hero}"
    # Zero exact duplicate non-consumable magic items across the whole party!
    assert len(all_nonconsumable_ids) == len(set(all_nonconsumable_ids)), (
        f"Duplicate unique magic items dropped: {all_nonconsumable_ids}"
    )


# ---------------------------------------------------------------------------
# 3. Spell Scroll Filtering, Non-Caster Fallback & Thief L13 Use Magic Device
# ---------------------------------------------------------------------------


def test_spell_scroll_filtering_noncaster_fallback_and_thief_umd(tmp_path: Path):
    # A) All-martial party with zero casters & no Thief L13: scroll_count converts cleanly to usable potions!
    martial_only = [
        _hero("Alden", "fighter", hero_id="m-1", level=7),
        _hero("Krag", "barbarian", hero_id="m-2", level=7, unarmored=True),
        _hero("Sora", "monk", hero_id="m-3", level=7, unarmored=True),
        _hero("Kira", "rogue", hero_id="m-4", level=7),  # L7 < L13 -> no UMD yet
    ]
    sess_m = _make_session(tmp_path / "noncaster", martial_only)
    spec = ld.HoardSpec(tier=2, rarities=("rare", "uncommon"), theme_tags=("arcane",), major_count=1, scroll_count=2)
    drops_m = ld.roll_hoard(sess_m._work.state, spec, encounter_id="test.scroll_fallback", rng=random.Random(99))
    assert not any(is_spell_scroll(d.item_id) for d in drops_m)
    assert sum(1 for d in drops_m if d.kind == "consumable") == 2

    # B) Solo Thief Rogue L13 (SRD 5.2.1 p. 64 Use Magic Device): CAN receive Spell Scrolls and class items!
    thief_13 = [_hero("Vesper", "rogue", level=13, subclass="thief")]
    sess_u = _make_session(tmp_path / "thief_umd", thief_13)
    drops_u = ld.roll_hoard(sess_u._work.state, spec, encounter_id="test.umd_scroll", rng=random.Random(99))
    scroll_drops = [d for d in drops_u if is_spell_scroll(d.item_id)]
    assert len(scroll_drops) == 2
    thief_unit = sess_u._work.state.party.units[thief_13[0].id]
    for sd in scroll_drops:
        sid = scroll_spell_id(sd.item_id)
        assert sid is not None
        ok, _reason, _chk = scroll_cast_eligibility(thief_unit, sid)
        assert ok is True


# ---------------------------------------------------------------------------
# 4. Registered-Variant Weapon Mastery Fitting (No "Sai of Death")
# ---------------------------------------------------------------------------


def test_weapon_mastery_and_style_drive_registered_variant_fitting(tmp_path: Path):
    # DEX Archery Ranger must NEVER get a Greataxe/Maul/Warhammer and strongly favors bows/finesse!
    ranger = _hero(
        "Sylva",
        "ranger",
        level=9,
        species_id="elf",
        fighting_style="archery",
        scores={"strength": 10, "dexterity": 18, "constitution": 14, "intelligence": 10, "wisdom": 14, "charisma": 8},
        mastery_weapons=["longbow", "shortbow"],
        main_hand="longbow",
        off_hand=None,
    )
    sess = _make_session(tmp_path / "archer", [ranger])
    spec = ld.HoardSpec(tier=2, rarities=("rare", "uncommon"), theme_tags=("martial", "frontier"), major_count=1)
    weapons_found: list[str] = []
    for seed in range(60):
        drops = ld.roll_hoard(sess._work.state, spec, encounter_id=f"arch.{seed}", rng=random.Random(seed))
        for d in drops:
            it = get_item(d.item_id)
            assert it is not None
            if it.weapon is not None:
                weapons_found.append(it.id)
                assert it.weapon.get("attack_kind") == "ranged_weapon" or it.weapon.get("finesse"), (
                    f"Archery Ranger received non-finesse melee weapon: {it.id}"
                )
    assert any("bow" in wid for wid in weapons_found), f"Expected bow drops for Archery Ranger, got {weapons_found}"

    # Regression (caught during live playtest): Sword-and-Board STR Fighter must NEVER be handed
    # plain simple weapons like +1/+2/+3 Quarterstaff, Mace, or Dagger unless mastered/equipped!
    fighter = _hero(
        "Alden",
        "fighter",
        hero_id="reg-fighter",
        level=7,
        fighting_style="dueling",
        mastery_weapons=["longsword", "greatsword", "warhammer"],
        main_hand="longsword",
        off_hand="shield",
    )
    sess_f = _make_session(tmp_path / "fighter_martial_gate", [fighter])
    fire_spec = ld.ENCOUNTER_HOARD_SPECS["encounter.bmgw.0605_planar_fire_breach"]
    for seed in range(60):
        drops = ld.roll_hoard(sess_f._work.state, fire_spec, encounter_id=f"freg.{seed}", rng=random.Random(seed))
        for d in drops:
            it = get_item(d.item_id)
            assert it is not None
            if it.weapon is not None and it.category == "weapon":
                assert not it.id.startswith(("quarterstaff_plus", "mace_plus", "dagger_plus", "spear_plus")), (
                    f"STR Martial Fighter received plain simple weapon: {it.id}"
                )


# ---------------------------------------------------------------------------
# 5. 100% Determinism (Hoards & Rotating Merchant Stock)
# ---------------------------------------------------------------------------


def test_determinism_identical_seed_produces_identical_hoards_and_shops(tmp_path: Path):
    s1 = _make_session(tmp_path / "det1", _classic_party(level=9))
    s2 = _make_session(tmp_path / "det2", _classic_party(level=9))
    # Align IDs for clean comparison
    ids1 = sorted(s1._work.state.party.records)
    ids2 = sorted(s2._work.state.party.records)
    for k1, k2 in zip(ids1, ids2):
        assert s1._work.state.party.records[k1].class_id == s2._work.state.party.records[k2].class_id

    for enc_id in ("encounter.bmgw.0605_planar_fire_breach", "encounter.bmdm.1309_wizard_defiance_lethal", "encounter.bmr.rinisar_camp"):
        d1 = ld.roll_hoard(s1._work.state, ld.ENCOUNTER_HOARD_SPECS[enc_id], encounter_id=enc_id, rng=random.Random(777))
        d2 = ld.roll_hoard(s2._work.state, ld.ENCOUNTER_HOARD_SPECS[enc_id], encounter_id=enc_id, rng=random.Random(777))
        assert [(x.item_id, x.kind, x.identified) for x in d1] == [(x.item_id, x.kind, x.identified) for x in d2]

        # Deterministic fallback when rng=None (seeded from elapsed_rounds, next_acquired_seq, encounter_id)
        f1 = ld.roll_hoard(s1._work.state, ld.ENCOUNTER_HOARD_SPECS[enc_id], encounter_id=enc_id, rng=None)
        f2 = ld.roll_hoard(s2._work.state, ld.ENCOUNTER_HOARD_SPECS[enc_id], encounter_id=enc_id, rng=None)
        assert [(x.item_id, x.kind, x.identified) for x in f1] == [(x.item_id, x.kind, x.identified) for x in f2]


# ---------------------------------------------------------------------------
# 6. Channel A Diegetic Enemy Drops Remain 100% Unchanged & Unfitted
# ---------------------------------------------------------------------------


def test_diegetic_foe_drops_remain_strictly_diegetic():
    # Every foe encounter in srd/gear_pool.py keeps its exact diegetic enemy gear untouched.
    assert set(ENCOUNTER_LOOT_DROPS["encounter.bmww.0616_ruchill_gorge_bridge"]) == {
        "warlord_half_plate",
        "hammer_hobgoblin",
        "shield_heater_warlord",
    }
    assert {iid for drops in ENCOUNTER_LOOT_DROPS.values() for iid in drops} == set(EXTRA_ITEM_NAMES)
    # Diegetic-only relics/foe pieces never enter `major_hoard` unless explicitly tagged major_hoard.
    diegetic_only_items = [
        it for it in reg.ITEMS.values() if "diegetic_only" in it.pools and "major_hoard" not in it.pools
    ]
    assert len(diegetic_only_items) >= 50
    for it in diegetic_only_items:
        assert it not in reg.query_items(pools=("major_hoard",))


# ---------------------------------------------------------------------------
# 7. Rotating Merchant Stock, Restock Clock, World-Theme Purity & Economy Purse
# ---------------------------------------------------------------------------


def test_rotating_merchants_rotate_on_clock_preserve_core_and_buyback_and_stay_world_themed(tmp_path: Path):
    # A) Every merchant shows a curated rotating window (never dumps the whole rotating pool),
    # preserves 100% of core staples, and rotates deterministically when campaign days advance!
    for sid, prof in merchants.MERCHANT_PROFILES.items():
        core_ids = {it.id for it in merchants.core_pool(prof)} | {e.item_id for e in prof.core_stock}
        rot_pool_ids = {it.id for it in merchants.rotating_pool(prof)}
        assert len(rot_pool_ids) >= 12, f"{sid} rotating pool too small ({len(rot_pool_ids)})"

        d0 = merchants.resolved_stock(prof, refresh_day=0)
        d3 = merchants.resolved_stock(prof, refresh_day=3)
        d6 = merchants.resolved_stock(prof, refresh_day=6)
        assert core_ids.issubset({e.item_id for e in d0})
        assert core_ids.issubset({e.item_id for e in d3})
        assert core_ids.issubset({e.item_id for e in d6})

        rot0 = {e.item_id for e in d0 if e.rotating}
        rot3 = {e.item_id for e in d3 if e.rotating}
        rot6 = {e.item_id for e in d6 if e.rotating}
        assert 0 < len(rot0) < len(rot_pool_ids), f"{sid} should rotate a subset, not dump all {len(rot_pool_ids)}"
        assert rot0.issubset(rot_pool_ids)
        assert rot0 != rot3 or rot3 != rot6, f"{sid} rotating stock never changed across refresh cycles"
        # Identical day -> identical window
        assert [e.item_id for e in d3] == [e.item_id for e in merchants.resolved_stock(prof, refresh_day=3)]

    # B) Purely world-themed shops (Step 0 A3): 4 Wizards and 4 STR Martials see identical shop stock!
    s_wiz = _make_session(tmp_path / "shop_wiz", _all_caster_party(level=7))
    s_str = _make_session(tmp_path / "shop_str", _all_martial_str_party(level=7))
    for sid in ("shop.bmu.dax", "shop.bm.emporium", "shop.region.raven"):
        v_wiz = merchants.project_merchant_view(s_wiz.state, s_wiz.program, shop_id=sid)
        v_str = merchants.project_merchant_view(s_str.state, s_str.program, shop_id=sid)
        assert v_wiz and v_str
        assert [o.item for o in v_wiz.offers] == [o.item for o in v_str.offers]

    # C) Live restock cycle via elapsed_rounds: rotates curios, refills gold, preserves buyback!
    session = _make_session(tmp_path / "restock_live", _classic_party(level=7), gold_gp=5000)
    fid = next(iter(session.state.party.records))
    spare = merchants.acquire_item(session._work.state, session._work.state.party.records[fid], "warhammer_plus1", qty=1, identified=True)

    dax0 = merchants.project_merchant_view(session.state, session.program, shop_id="shop.bmu.dax")
    assert dax0 is not None
    assert dax0.max_gold_gp == round(merchants.TIER_MERCHANT_GOLD[2] * 1.2)
    rot_before = {o.item for o in dax0.offers if o.rotating}
    assert len(rot_before) > 0

    # Sell spare +1 Warhammer so buyback queue has an entry & merchant purse drops
    dispatch(
        session,
        IntentRequest(
            revision=session.state.revision,
            intent=Barter(
                type="barter",
                shop="shop.bmu.dax",
                buyer_hero=fid,
                sell=[BarterSellLine(hero=fid, item="warhammer_plus1", qty=1, instance_id=spare.instance_id)],
            ),
        ),
    )
    dax_sold = merchants.project_merchant_view(session.state, session.program, shop_id="shop.bmu.dax")
    assert dax_sold is not None and len(dax_sold.buyback) == 1
    assert dax_sold.gold_gp < dax_sold.max_gold_gp

    # Advance across Tier-2 refresh interval (4 days)
    session._work.state.elapsed_rounds += merchants.TIER_REFRESH_DAYS[2] * merchants.ROUNDS_PER_DAY
    dax_after = merchants.project_merchant_view(session.state, session.program, shop_id="shop.bmu.dax")
    assert dax_after is not None
    rot_after = {o.item for o in dax_after.offers if o.rotating}
    assert rot_after != rot_before, "Rotating curios must refresh when TIER_REFRESH_DAYS elapses"
    assert dax_after.gold_gp == dax_after.max_gold_gp
    assert any(bb.item == "warhammer_plus1" for bb in dax_after.buyback), "Buyback must persist across restocks"


def test_tier_economy_purses_support_tier_appropriate_barter_resale(tmp_path: Path):
    """Verify Tiers 1-4 merchant purses accommodate selling tier-matched rare/VR/legendary salvage."""
    cases = [
        (1, 3, "longsword_plus1", 207),        # Tier 1 Uncommon resale
        (2, 7, "flame_tongue_longsword", 2007), # Tier 2 Rare resale (previously blocked by 1500 gp cap!)
        (3, 13, "frost_brand_longsword", 20007), # Tier 3 Very Rare resale (previously blocked by 5000 gp cap!)
        (4, 18, "cloak_of_invisibility", 100000), # Tier 4 Legendary resale (previously blocked by 15000 gp cap!)
    ]
    for tier, lvl, item_id, expected_min_sell in cases:
        sess = _make_session(tmp_path / f"econ_t{tier}", _classic_party(level=lvl), gold_gp=100)
        fid = next(iter(sess.state.party.records))
        st = merchants.acquire_item(sess._work.state, sess._work.state.party.records[fid], item_id, qty=1, identified=True)
        gold_before = sess.state.party.currency_gp
        dispatch(
            sess,
            IntentRequest(
                revision=sess.state.revision,
                intent=Barter(
                    type="barter",
                    shop="shop.bmu.dax",
                    buyer_hero=fid,
                    sell=[BarterSellLine(hero=fid, item=item_id, qty=1, instance_id=st.instance_id)],
                ),
            ),
        )
        assert sess.state.party.currency_gp >= gold_before + expected_min_sell


# ---------------------------------------------------------------------------
# 8. Future-Wave Zero-Code-Edit Compatibility
# ---------------------------------------------------------------------------


def test_future_wave_item_enters_rotating_shops_and_hoards_automatically(tmp_path: Path):
    """Adding a newly tagged RegistryItem immediately surfaces in rotating shops and
    party-fitted major hoards with ZERO edits to merchants.py or loot_director.py."""
    synthetic = RegistryItem(
        id="wave99_runic_battleaxe_plus2",
        name="Runic Frost-Bane +2 Battleaxe",
        category="weapon",
        slot="main_hand",
        rarity="rare",
        base_gp=4010,
        weight_lb=4.0,
        srd_ref="Magic Items -> Weapon, +1, +2, or +3 (p. 253, rules/SRD_CC_v5.2.1.pdf)",
        magic=True,
        consumable=False,
        stackable=False,
        requires_attunement=False,
        attunement_classes=(),
        attunement_spellcaster=False,
        max_charges=None,
        recharge_dice=None,
        burnout_on_one=False,
        weapon={
            "base_weapon": "battleaxe",
            "attack_kind": "melee",
            "damage_dice": 1,
            "damage_die": 8,
            "damage_type": "slashing",
            "range_feet": 5,
            "finesse": False,
            "light": False,
            "two_handed": False,
            "versatile": True,
            "reach": False,
            "mastery": "Topple",
            "attack_bonus": 2,
            "damage_bonus": 2,
        },
        armor=None,
        shield_ac_bonus=0,
        modifiers={},
        granted_abilities=(),
        exploration_effect=None,
        description="Future wave test battleaxe.",
        mesh_ref={"kind": "held", "id": "axe_bearded", "keep_head": False, "hide_hair": False, "non_metallic": False},
        shader_fx={"preset": "plus2"},
        model_status="tinted_standin",
        icon_source="tinted_3d",
        icon_key="bearded_battleaxe",
        tier=3,
        shop_tier=2,
        pools=("merchant_rotating", "major_hoard"),
        merchant_tags=("martial", "region:raven"),
        theme_tags=("nordic", "cold", "martial"),
        srd_base_weapon="battleaxe",
        srd_base_armor=None,
    )
    reg.ITEMS[synthetic.id] = synthetic
    try:
        # 1) Immediately enters Raven rotating pool and surfaces across refresh days!
        raven_prof = merchants.MERCHANT_PROFILES["shop.region.raven"]
        assert synthetic.id in {it.id for it in merchants.rotating_pool(raven_prof)}
        appeared_in_shop = any(
            synthetic.id in {e.item_id for e in merchants.resolved_stock(raven_prof, refresh_day=day)}
            for day in range(0, 60, 3)
        )
        assert appeared_in_shop, "Future-wave item never surfaced in rotating Raven merchant window"

        # 2) Immediately enters party-fitted Major Loot Director hoards for a battleaxe-mastery Barbarian!
        barb = _hero(
            "Ragnar",
            "barbarian",
            level=9,
            subclass="berserker",
            scores={"strength": 18, "dexterity": 12, "constitution": 16, "intelligence": 8, "wisdom": 10, "charisma": 8},
            mastery_weapons=["battleaxe"],
            main_hand="battleaxe",
            off_hand=None,
            unarmored=True,
        )
        sess = _make_session(tmp_path / "wave99_hoard", [barb])
        spec = ld.HoardSpec(tier=2, rarities=("rare",), theme_tags=("nordic", "cold", "martial"), major_count=1)
        appeared_in_hoard = any(
            any(d.item_id == synthetic.id for d in ld.roll_hoard(sess._work.state, spec, encounter_id=f"w99.{i}", rng=random.Random(i)))
            for i in range(40)
        )
        assert appeared_in_hoard, "Future-wave item never dropped from matching thematic hoard"
    finally:
        reg.ITEMS.pop(synthetic.id, None)


# ---------------------------------------------------------------------------
# 9. End-to-End Regional Combat Settlement + Schema-15 Save/Reload Parity
# ---------------------------------------------------------------------------


def test_regional_combat_victory_settlement_awards_party_fitted_loot_and_persists_schema15(tmp_path: Path):
    """Winning a real Blackmarsh regional encounter via campaign_arcs settlement awards
    party-fitted unidentified major loot deterministically and survives Schema-15 save/reload."""
    from adventure.campaign_state import CampaignRecord
    from campaign_api_models import RegionalArcIntent
    import campaign_arcs

    session = _make_session(tmp_path / "regional_victory", _classic_party(level=7), gold_gp=1000)

    # Enter Greywoods Shire (Slice 2) and launch Planar Fire Breach encounter (0605)
    dispatch(
        session,
        IntentRequest(
            revision=session.state.revision,
            intent=RegionalArcIntent(type="regional_arc", arc="hub", method="enter_greywoods_shire", params={"slice": "slice2"}),
        ),
    )
    dispatch(
        session,
        IntentRequest(
            revision=session.state.revision,
            intent=RegionalArcIntent(
                type="regional_arc",
                arc="greywoods_shire",
                method="travel_to",
                params={"destination": "loc.bmgw.planar_fire_breach_0605"},
            ),
        ),
    )
    dispatch(
        session,
        IntentRequest(
            revision=session.state.revision,
            intent=RegionalArcIntent(
                type="regional_arc",
                arc="greywoods_shire",
                method="scout_planar_breach_0605",
                params={},
            ),
        ),
    )
    dispatch(
        session,
        IntentRequest(
            revision=session.state.revision,
            intent=RegionalArcIntent(
                type="regional_arc",
                arc="greywoods_shire",
                method="start_tactical_combat",
                params={"encounter_id": "encounter.bmgw.0605_planar_fire_breach"},
            ),
        ),
    )

    ctx = session._arc_combat
    assert ctx is not None and ctx.encounter_id == "encounter.bmgw.0605_planar_fire_breach"
    # Resolve arena as a clean player victory (confirm deployment, down all enemy units)
    ctx.game.deployment_pending = False
    for u in ctx.game.units.values():
        if u.controller != "player":
            u.hp = 0
            u.dead = True
    ctx.game._check_combat_over()
    settled = campaign_arcs.settle_active_arc_combat_if_done(session)
    assert settled is True

    # At least one hero received an unidentified, SRD-usable major magic item!
    found_unid: list[tuple[str, str]] = []
    for hid, rec in session.state.party.records.items():
        unit = session.state.party.units[hid]
        for st in rec.carried:
            if not st.identified:
                meta = get_item(st.id)
                assert meta is not None and meta.magic
                ok, _score = ld.can_hero_use_item(rec, meta, unit)
                assert ok is True, f"Unusable victory drop {st.id} on {rec.name} ({rec.class_id})"
                found_unid.append((hid, st.id))
    assert len(found_unid) >= 1

    # Persisted Schema-15 snapshot reloads cleanly via CampaignStore + CampaignRecord validator
    raw_record = session.saved_record().model_dump(mode="json")
    reloaded = CampaignRecord.model_validate(raw_record)
    assert reloaded.schema_version == 15
    for hid, iid in found_unid:
        assert any(s.id == iid and not s.identified for s in reloaded.snapshot.state.party.records[hid].carried)

