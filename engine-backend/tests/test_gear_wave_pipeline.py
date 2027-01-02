"""Tests for the drop-in gear wave pipeline, dynamic tag-driven merchants, mastery, and Wave 2 gear.

Rules authority: rules/SRD_CC_v5.2.1.pdf (Equipment pp. 89–103; Magic Items pp. 204–253; see NOTICE).
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

import campaign_packages
import gear
from adventure import merchants
from adventure.campaign_store import CampaignStore
from campaign_api import dispatch
from campaign_api_models import Barter, BarterBuyLine, IntentRequest
from campaign_player import PlayerCampaignSession, portable_party, project
from models import CharacterDraft, SavedParty
from srd import gear_pool, mastery, w7_equipment
from srd.character import armor_class, finalize_character, unit_from_character
from srd.item_registry import (
    ITEMS,
    get_item,
    mastery_base_weapon,
    query_items,
)

ROOT = Path(__file__).resolve().parents[2]


def _load_script(name: str):
    path = ROOT / "scripts" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"test_script_{name}", path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ---------------------------------------------------------------------------
# 1. Declarative Wave JSON Schema Validation & Merging
# ---------------------------------------------------------------------------


def test_wave_schema_validation_and_override_merging(tmp_path: Path):
    builder = _load_script("build_item_registry")

    # Valid additive wave + stand-in override merges cleanly without editing Python code
    valid_wave = {
        "wave_id": "wave_99_test",
        "srd_pin": "rules/SRD_CC_v5.2.1.pdf",
        "overrides": {
            "greatclub": {
                "mesh_ref": {"kind": "held", "id": "club_brute_tree", "non_metallic": True},
                "model_status": "dedicated",
            }
        },
        "items": [
            {
                "id": "test_nordic_axe",
                "name": "Test Nordic Battleaxe",
                "category": "weapon",
                "rarity": "mundane",
                "srd_base_weapon": "battleaxe",
                "srd_ref": "Equipment -> Weapons (Battleaxe, p. 91, rules/SRD_CC_v5.2.1.pdf)",
                "mesh_ref": {"kind": "held", "id": "axe_bearded", "non_metallic": False},
                "pools": ["merchant_core"],
                "merchant_tags": ["martial", "region:raven"],
                "theme_tags": ["nordic"],
            }
        ],
    }
    (tmp_path / "wave_99_test.json").write_text(json.dumps(valid_wave), encoding="utf-8")
    reg = builder.build_registry(waves_dir=tmp_path)
    by_id = {r["id"]: r for r in reg["items"]}
    assert "wave_99_test" in reg["waves"]
    assert by_id["greatclub"]["mesh_ref"]["id"] == "club_brute_tree"
    assert by_id["greatclub"]["mesh_ref"]["non_metallic"] is True
    assert by_id["greatclub"]["model_status"] == "dedicated"
    axe = by_id["test_nordic_axe"]
    assert axe["slot"] == "main_hand"
    assert axe["base_gp"] == 10 and axe["weight_lb"] == 4.0
    assert axe["weapon"]["base_weapon"] == "battleaxe"
    assert axe["weapon"]["damage_dice"] == 1 and axe["weapon"]["damage_die"] == 8
    assert axe["weapon"]["versatile"] is True and axe["weapon"]["mastery"] == "Topple"

    # Reject invalid pool tag
    bad_pool = json.loads(json.dumps(valid_wave))
    bad_pool["items"][0]["pools"] = ["invented_pool"]
    (tmp_path / "wave_99_test.json").write_text(json.dumps(bad_pool), encoding="utf-8")
    with pytest.raises(ValueError, match="invalid pools"):
        builder.build_registry(waves_dir=tmp_path)

    # Reject invalid merchant tag
    bad_mtag = json.loads(json.dumps(valid_wave))
    bad_mtag["items"][0]["merchant_tags"] = ["region:mars"]
    (tmp_path / "wave_99_test.json").write_text(json.dumps(bad_mtag), encoding="utf-8")
    with pytest.raises(ValueError, match="invalid merchant_tags"):
        builder.build_registry(waves_dir=tmp_path)

    # Reject unknown srd_base_weapon
    bad_bw = json.loads(json.dumps(valid_wave))
    bad_bw["items"][0]["srd_base_weapon"] = "laser_rifle"
    (tmp_path / "wave_99_test.json").write_text(json.dumps(bad_bw), encoding="utf-8")
    with pytest.raises(ValueError, match="unknown srd_base_weapon"):
        builder.build_registry(waves_dir=tmp_path)

    # Reject forbidden trademark in name/description
    bad_tm = json.loads(json.dumps(valid_wave))
    bad_tm["items"][0]["name"] = "D&D Battleaxe"
    (tmp_path / "wave_99_test.json").write_text(json.dumps(bad_tm), encoding="utf-8")
    with pytest.raises(ValueError, match="forbidden trademark"):
        builder.build_registry(waves_dir=tmp_path)

    # Reject duplicate ID against base registry
    bad_dup = json.loads(json.dumps(valid_wave))
    bad_dup["items"][0]["id"] = "longsword"
    (tmp_path / "wave_99_test.json").write_text(json.dumps(bad_dup), encoding="utf-8")
    with pytest.raises(ValueError, match="duplicate item id"):
        builder.build_registry(waves_dir=tmp_path)


def test_wave_02_registered_items_and_visual_flags():
    # Stand-in upgrade: greatclub uses dedicated club_brute_tree + non_metallic
    gc = get_item("greatclub")
    assert gc is not None
    assert gc.mesh_ref["id"] == "club_brute_tree"
    assert gc.mesh_ref["non_metallic"] is True
    assert gc.model_status == "dedicated"

    # Spot-check Wave 2 keep_head / hide_hair / non_metallic visual metadata
    elana = get_item("autarch_scale_armor")
    assert elana is not None and elana.mesh_ref["id"] == "autarch_elana"
    assert elana.mesh_ref["keep_head"] is False and elana.mesh_ref["hide_hair"] is False

    sun_plate = get_item("sun_guard_plate")
    assert sun_plate is not None and sun_plate.mesh_ref["id"] == "sun_guard"
    assert sun_plate.mesh_ref["keep_head"] is True and sun_plate.mesh_ref["hide_hair"] is True
    assert sun_plate.armor is not None and sun_plate.armor["base_ac"] == 18 and sun_plate.armor["strength_min"] == 15

    bard = get_item("bard_doublet_attire")
    assert bard is not None and bard.mesh_ref["keep_head"] is True and bard.mesh_ref["hide_hair"] is False

    warlock = get_item("coven_warlock_robes")
    assert warlock is not None and warlock.mesh_ref["keep_head"] is True and warlock.mesh_ref["hide_hair"] is True

    basalt_helm = get_item("helm_basalt_horned")
    assert basalt_helm is not None and basalt_helm.slot == "head"
    assert basalt_helm.mesh_ref["hide_hair"] is True and basalt_helm.mesh_ref["non_metallic"] is True

    turtle_sh = get_item("shield_turtle_shell")
    assert turtle_sh is not None and turtle_sh.shield_ac_bonus == 2 and turtle_sh.mesh_ref["non_metallic"] is True

    forked = get_item("forked_druidic_staff")
    assert forked is not None and forked.srd_base_weapon == "quarterstaff" and forked.mesh_ref["non_metallic"] is True

    # Forward-compatibility check: Loot Director pool separation (major_hoard vs diegetic_only)
    hoard_ids = {i.id for i in query_items(pools=("major_hoard",))}
    assert {"flame_tongue_longsword", "sun_guard_plate", "trident_of_the_reef_plus1"}.issubset(hoard_ids)
    merchant_ids = {i.id for i in query_items(pools=("merchant_core", "merchant_rotating"))}
    assert "trident_of_the_reef_plus1" not in merchant_ids
    assert "cloak_of_the_tides" not in merchant_ids


# ---------------------------------------------------------------------------
# 2. Weapon Mastery Resolution for Registry-Only, Wave 2 & Magic Weapons
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("weapon_id", "display_name", "expected_base", "expected_prop"),
    [
        ("rapier", "Rapier", "rapier", "vex"),
        ("battleaxe", "Battleaxe", "battleaxe", "topple"),
        ("warhammer", "Warhammer", "warhammer", "push"),
        ("greatclub", "Greatclub", "greatclub", "push"),
        ("longsword_plus1", "+1 Longsword", "longsword", "sap"),
        ("longsword_plus2", "+2 Longsword", "longsword", "sap"),
        ("greatsword_plus3", "+3 Greatsword", "greatsword", "graze"),
        ("flame_tongue_greatsword", "Flame Tongue Greatsword", "greatsword", "graze"),
        ("sun_blade", "Sun Blade", "longsword", "sap"),
        ("staff_of_power", "Staff of Power", "quarterstaff", "topple"),
        ("bearded_battleaxe", "Bearded Battleaxe", "battleaxe", "topple"),
        ("dane_long_axe", "Dane Long-Axe", "greataxe", "cleave"),
        ("bastard_longsword", "Hand-and-a-Half Longsword", "longsword", "sap"),
        ("den_notched_falchion", "Notched Den Falchion", "scimitar", "nick"),
        ("parrying_dagger", "Parrying Dagger", "dagger", "nick"),
        ("tide_barbed_harpoon", "Barbed Tide Harpoon", "trident", "topple"),
        ("marcher_barbed_spear", "Barbed Marcher Spear", "spear", "sap"),
        ("forked_druidic_staff", "Forked Druidic Staff", "quarterstaff", "topple"),
    ],
)
def test_weapon_mastery_resolves_for_registry_magic_and_wave_weapons(
    weapon_id: str,
    display_name: str,
    expected_base: str,
    expected_prop: str,
):
    assert mastery_base_weapon(weapon_id) == expected_base
    assert mastery_base_weapon(display_name) == expected_base
    assert gear_pool.mastery_base_weapon(weapon_id) == expected_base
    assert gear_pool.mastery_base_weapon(display_name) == expected_base

    hero = finalize_character(
        CharacterDraft(
            name="MasteryTester",
            species_id="human",
            background_id="soldier",
            class_id="fighter",
            score_method="class_array",
        )
    )
    unit = unit_from_character(hero, (1, 1), "S")
    unit.mastery_weapons = [expected_base]
    unit.equipped_weapon_id = weapon_id
    unit.attack_name = display_name
    assert mastery.property_for(unit) == expected_prop
    assert mastery.property_for(unit, weapon_id) == expected_prop
    assert mastery.property_for(unit, display_name) == expected_prop

    # Without mastery in that weapon kind, property_for returns None
    unit.mastery_weapons = []
    assert mastery.property_for(unit) is None


# ---------------------------------------------------------------------------
# 3. Dynamic Tag-Driven Merchants Surfacing Wave 2 Gear + Live Barter & Equip
# ---------------------------------------------------------------------------


def _make_campaign(tmp_path: Path, *, level: int = 1, gold_gp: int = 2000):
    fighter = finalize_character(
        CharacterDraft(name="Alden", species_id="human", background_id="soldier", class_id="fighter", score_method="class_array")
    )
    monk = finalize_character(
        CharacterDraft(name="Sora", species_id="human", background_id="acolyte", class_id="monk", score_method="class_array")
    )
    wizard = finalize_character(
        CharacterDraft(name="Elara", species_id="elf", lineage="high_elf", background_id="sage", class_id="wizard", score_method="class_array")
    )
    cleric = finalize_character(
        CharacterDraft(name="Bram", species_id="dwarf", background_id="acolyte", class_id="cleric", score_method="class_array")
    )
    fighter.id = "hero-2-alden"
    monk.id = "hero-3-sora"
    wizard.id = "hero-4-elara"
    cleric.id = "hero-1-bram"
    for rec in (fighter, monk, wizard, cleric):
        rec.class_level = level
    saved = SavedParty(
        id="party-wave2-test",
        name="Wave 2 Testers",
        members=[fighter, monk, wizard, cleric],
        money_cp=gold_gp * 100,
        updated_at="2027-01-01T00:00:00Z",
    )
    ir, cat, bind, _ = campaign_packages.package()
    session = PlayerCampaignSession.create(
        CampaignStore(tmp_path),
        ir,
        portable_party(saved),
        catalog=cat,
        bindings=bind,
        party_name=saved.name,
        districts=campaign_packages.registered_districts(),
    )
    return session, fighter.id, monk.id, wizard.id, cleric.id


def test_dynamic_merchants_surface_wave_2_gear_and_barter_equip_ac_attacks(tmp_path: Path):
    session, fid, mid, wid, cid = _make_campaign(tmp_path, level=1, gold_gp=2500)

    # Hub merchants dynamically surface Wave 2 gear via registry.json tags
    dax_view = merchants.project_merchant_view(session.state, session.program, shop_id="shop.bmu.dax")
    temple_view = merchants.project_merchant_view(session.state, session.program, shop_id="shop.bm.temple")
    emp_view = merchants.project_merchant_view(session.state, session.program, shop_id="shop.bm.emporium")
    assert dax_view and temple_view and emp_view

    dax_items = [o.item for o in dax_view.offers]
    # Zero duplicate plain offer items between Dax fixture shop and dynamic registry query
    assert len(dax_items) == len(set(dax_items))
    # Core Wave 2 staples are always present in hub & regional shops; rotating Wave 2 curios live in rotating_pool
    assert {"marcher_ridged_cuirass", "bearded_battleaxe", "dane_long_axe", "shield_sunhammer", "helm_basalt_horned"}.issubset(set(dax_items))
    assert "sun_guard_plate" in {it.id for it in merchants.rotating_pool(merchants.MERCHANT_PROFILES["shop.bmu.dax"])}
    assert {"monk_saffron_robes", "templar_surcoat_mail", "shield_sunhammer", "cleric_stole_hauberk"}.issubset({o.item for o in temple_view.offers})
    assert "sun_guard_plate" in {it.id for it in merchants.rotating_pool(merchants.MERCHANT_PROFILES["shop.bm.temple"])}
    assert {"mage_hooded_robes", "coven_warlock_robes", "sapphire_enchantress_robes", "bone_bound_staff", "forked_druidic_staff"}.issubset({o.item for o in emp_view.offers})

    # Regional outfitters dynamically surface Wave 1 & Wave 2 core staples + rotating curios
    raven_view = merchants.project_merchant_view(session.state, session.program, shop_id="shop.region.raven")
    bay_view = merchants.project_merchant_view(session.state, session.program, shop_id="shop.region.smoking_bay")
    assert raven_view and bay_view
    assert {"vasan_huscarl_mail", "bearded_battleaxe", "dane_long_axe", "shield_round_vasan", "greatclub"}.issubset({o.item for o in raven_view.offers})
    assert {"shore_vine_raiment", "tide_barbed_harpoon", "shield_round_azure"}.issubset({o.item for o in bay_view.offers})
    assert {"sea_king_scale_plate", "azure_king_scale"}.issubset({it.id for it in merchants.rotating_pool(merchants.MERCHANT_PROFILES["shop.region.smoking_bay"])})

    # Advance to a deterministic refresh day where rotating curio `sun_guard_plate` is in Dax's window
    sg_day = next(
        day for day in range(0, 120, 3)
        if "sun_guard_plate" in {e.item_id for e in merchants.resolved_stock(merchants.MERCHANT_PROFILES["shop.bmu.dax"], refresh_day=day)}
    )
    session._work.state.elapsed_rounds = sg_day * merchants.ROUNDS_PER_DAY

    # Buy Wave 2 rotating plate, core helm, battleaxe, shield & monk robes via live Staged Barter Cart!
    dispatch(
        session,
        IntentRequest(
            revision=session.state.revision,
            intent=Barter(
                type="barter",
                shop="shop.bmu.dax",
                buyer_hero=fid,
                buy=[
                    BarterBuyLine(offer="sun_guard_plate", qty=1),
                    BarterBuyLine(offer="helm_basalt_horned", qty=1),
                    BarterBuyLine(offer="bearded_battleaxe", qty=1),
                    BarterBuyLine(offer="shield_sunhammer", qty=1),
                ],
            ),
        ),
    )
    dispatch(
        session,
        IntentRequest(
            revision=session.state.revision,
            intent=Barter(
                type="barter",
                shop="shop.bm.temple",
                buyer_hero=mid,
                buy=[BarterBuyLine(offer="monk_saffron_robes", qty=1)],
            ),
        ),
    )

    # Equip Wave 2 plate + helm + battleaxe + shield on Fighter and verify AC, STR, Stealth, attacks
    f_rec = session._work.state.party.records[fid]
    f_rec.equipped.armor = "sun_guard_plate"
    f_rec.equipped.head = "helm_basalt_horned"
    f_rec.equipped.weapon_sets[0].main_hand = "bearded_battleaxe"
    f_rec.equipped.weapon_sets[0].off_hand = "shield_sunhammer"
    gear.validate(f_rec)
    f_unit = unit_from_character(f_rec, (1, 1), "S")
    expected_fighter_ac = 20 + (1 if f_rec.fighting_style == "defense" else 0)  # Plate 18 + Shield +2 (+ Defense)
    assert armor_class(f_rec) == expected_fighter_ac
    assert f_unit.armor_class == expected_fighter_ac
    assert w7_equipment.armor_stealth_disadvantage(f_rec) is True
    assert f_unit.attack_name == "Bearded Battleaxe"
    assert f_unit.damage_dice == 1 and f_unit.damage_die == 8 and f_unit.damage_type == "slashing"
    assert gear_pool.is_shield("shield_sunhammer") is True

    # Equip Wave 2 unarmored Monk robes on Monk and verify Unarmored Defense is preserved!
    m_rec = session._work.state.party.records[mid]
    expected_monk_ac = 10 + (m_rec.dexterity - 10) // 2 + (m_rec.wisdom - 10) // 2
    assert gear_pool.is_unarmored_attire("monk_saffron_robes") is True
    assert "monk_saffron_robes" in gear.options(m_rec, "armor")
    m_rec.equipped.armor = "monk_saffron_robes"
    gear.validate(m_rec)
    m_unit = unit_from_character(m_rec, (1, 2), "S")
    assert w7_equipment.is_untrained_armor(m_rec) is False
    assert armor_class(m_rec) == expected_monk_ac
    assert m_unit.armor_class == expected_monk_ac

    # Verify visual descriptor projection carries keep_head / hide_hair / non_metallic
    vis = merchants.hero_equipped_visual(f_rec)
    assert vis["armor"]["mesh_ref"]["id"] == "sun_guard"
    assert vis["armor"]["mesh_ref"]["keep_head"] is True
    assert vis["head"]["mesh_ref"]["id"] == "helm_basalt_horned"
    assert vis["head"]["mesh_ref"]["non_metallic"] is True
    assert vis["main_hand"]["mesh_ref"]["id"] == "axe_bearded"
    assert vis["off_hand"]["mesh_ref"]["id"] == "shield_sunhammer"


# ---------------------------------------------------------------------------
# 4. Gear Parity Check (0 unwired playable gear, docs/gear-parity.md fresh)
# ---------------------------------------------------------------------------


def test_wave_03_dedicated_standins_and_zero_plain_standins():
    # Plain stand-in armors upgraded to dedicated shared-skin outfits
    bp = get_item("breastplate")
    bp1 = get_item("breastplate_plus1")
    rm = get_item("ring_mail")
    assert bp is not None and bp.mesh_ref["id"] == "breastplate_steel" and bp.model_status == "dedicated"
    assert bp1 is not None and bp1.mesh_ref["id"] == "breastplate_steel" and bp1.model_status == "tinted_standin"
    assert rm is not None and rm.mesh_ref["id"] == "ring_mail_coat" and rm.model_status == "dedicated"

    # All 7 wands upgraded off crystal_focus to bespoke medieval wand silhouettes + 3D-rendered icons
    expected_wands = {
        "wand_of_magic_missiles": ("wand_arcane_missile", "dedicated"),
        "wand_of_web": ("wand_web_spindle", "dedicated"),
        "wand_of_fireballs": ("wand_ember_brazier", "dedicated"),
        "wand_of_lightning_bolts": ("wand_storm_fork", "dedicated"),
        "wand_of_the_war_mage_plus1": ("wand_war_mage", "dedicated"),
        "wand_of_the_war_mage_plus2": ("wand_war_mage", "tinted_standin"),
        "wand_of_the_war_mage_plus3": ("wand_war_mage", "tinted_standin"),
    }
    for wid, (mesh_id, status) in expected_wands.items():
        it = get_item(wid)
        assert it is not None, f"Missing {wid}"
        assert it.mesh_ref["kind"] == "held" and it.mesh_ref["id"] == mesh_id
        assert it.mesh_ref["non_metallic"] is False
        assert it.model_status == status
        assert it.icon_source == "tinted_3d"

    # Legendary Rod of Resurrection upgraded to dedicated 70 cm ceremonial scepter
    rod = get_item("rod_of_resurrection")
    assert rod is not None
    assert rod.mesh_ref["kind"] == "held" and rod.mesh_ref["id"] == "rod_resurrection_scepter"
    assert rod.mesh_ref["non_metallic"] is False
    assert rod.model_status == "dedicated" and rod.icon_source == "tinted_3d"

    # Displaced workshop meshes preserved as mundane SRD-grounded items
    for iid, kind, mid in (
        ("veteran_fighter_brigandine", "outfit", "as_fighter"),
        ("riveted_mail_hauberk", "outfit", "mail"),
        ("arcane_crystal_focus", "held", "crystal_focus"),
        ("owl_carved_quarterstaff", "held", "staff_owl"),
    ):
        it = get_item(iid)
        assert it is not None and it.mesh_ref["kind"] == kind and it.mesh_ref["id"] == mid and it.model_status == "dedicated"


def test_gear_parity_report_is_fresh_and_zero_unwired_playable():
    parity = _load_script("gear_parity")
    text, errors = parity.build_report()
    assert not errors, f"gear_parity errors: {errors}"
    assert "plain stand-in `0`" in text
    assert "Unwired playable 3D outfit sets (0):" in text
    assert "Unwired playable 3D held meshes (0):" in text
    out_md = ROOT / "docs/gear-parity.md"
    assert out_md.exists() and out_md.read_text(encoding="utf-8") == text
