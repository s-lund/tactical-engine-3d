"""Stage 1 tests: Canonical SRD 5.2.1 item registry, Schema 15 migration, and locked Barter/Item API contracts.

Rules authority: rules/SRD_CC_v5.2.1.pdf (Equipment pp. 89–103; Magic Items pp. 204–253; see NOTICE).
"""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import importlib.util

import pytest

from adventure.campaign_state import (
    CURRENT_SCHEMA,
    RECORD_V14_TO_V15,
    CampaignRecord,
)
from campaign_api_models import Attune, Barter, BarterBuyLine, BarterSellLine, IdentifyItem, IntentRequest, UseItem
from campaign_manual_saves import _legacy_shape
from models import SCHEMA15_ITEM_STACK_DEFAULTS
from srd import item_registry as reg

ROOT = Path(__file__).resolve().parents[2]


def test_registry_srd_521_coverage_and_pricing():
    assert len(reg.ITEMS) >= 240
    # SRD 5.2.1 p. 205-206: +1 Plate = 4000 + 1500 = 5500 gp; +1 Longsword = 400 + 15 = 415 gp.
    assert reg.get_item("plate_plus1").base_gp == 5500
    assert reg.get_item("longsword_plus1").base_gp == 415
    assert reg.get_item("item.potion_healing").base_gp == 50
    assert reg.get_item("potion_greater_healing").base_gp == 200
    assert reg.get_item("potion_superior_healing").base_gp == 2000
    assert reg.get_item("potion_supreme_healing").base_gp == 20000
    # SRD 5.2.1 newly added items present
    for iid in (
        "bead_of_nourishment", "cloak_of_invisibility", "elixir_of_health", "energy_bow",
        "gloves_of_thievery", "hat_of_many_spells", "potion_of_invulnerability",
        "potion_of_vitality", "quarterstaff_of_the_acrobat", "rod_of_resurrection",
        "sending_stones", "sentinel_shield", "shield_of_the_cavalier", "thunderous_greatclub",
    ):
        assert reg.get_item(iid) is not None, f"Missing SRD 5.2.1 item: {iid}"
    # Dynamic Spell Scrolls L0-L9
    fb = reg.get_item("spell_scroll:fireball")
    assert fb is not None and fb.base_gp == 300 and fb.rarity == "uncommon"
    wish = reg.get_item("spell_scroll:wish")
    assert wish is not None and wish.base_gp == 100000 and wish.rarity == "legendary"
    # Unidentified display masks magic name
    assert reg.item_display_name("flame_tongue_longsword", identified=False) == "Unidentified Magic Weapon"
    assert reg.item_display_name("flame_tongue_longsword", identified=True) == "Flame Tongue Longsword"


def test_gear_parity_script_passes():
    spec = importlib.util.spec_from_file_location("gear_parity", ROOT / "scripts/gear_parity.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    text, errors = mod.build_report()
    assert errors == []
    assert "Total registered items:" in text


def test_schema_14_to_15_migration_and_legacy_shape():
    from test_bm26a_persistence import complete_record

    current = complete_record()
    assert current.schema_version == CURRENT_SCHEMA == 15

    v14 = current.model_dump(mode="json")
    v14["schema_version"] = 14
    for ckpt in ("snapshot", "precombat"):
        v14[ckpt]["state"].pop("merchants")
        v14[ckpt]["state"].pop("next_acquired_seq")
        for rec in v14[ckpt]["state"]["party"]["records"].values():
            for stack in rec["carried"]:
                for k in SCHEMA15_ITEM_STACK_DEFAULTS:
                    stack.pop(k)

    migrated = CampaignRecord.model_validate(v14)
    assert migrated.schema_version == 15
    assert migrated.migrations[-1] == RECORD_V14_TO_V15
    assert migrated.snapshot.state.merchants == {}
    assert migrated.snapshot.state.next_acquired_seq == 1

    # Corrupt v14 save already containing Schema 15 fields is rejected.
    corrupt = deepcopy(v14)
    corrupt["snapshot"]["state"]["merchants"] = {}
    with pytest.raises(ValueError, match="invalid_v14_campaign_state"):
        CampaignRecord.model_validate(corrupt)

    # _legacy_shape strips default v15 fields for v14 digest comparison, retains populated ones.
    state_dict = current.snapshot.state.model_dump(mode="python")
    stripped = _legacy_shape(deepcopy(state_dict), 14)
    assert "merchants" not in stripped and "next_acquired_seq" not in stripped
    for rec in stripped["party"]["records"].values():
        for stack in rec["carried"]:
            assert not (SCHEMA15_ITEM_STACK_DEFAULTS.keys() & stack.keys())


def test_locked_barter_and_magic_item_intents_validate():
    barter_req = IntentRequest.model_validate({
        "revision": 3,
        "intent": {
            "type": "barter",
            "shop": "shop.bmu.dax",
            "buyer_hero": "hero-1",
            "buy": [{"offer": "longsword_plus1", "qty": 1}],
            "sell": [{"hero": "hero-1", "item": "dagger", "qty": 1}],
        },
    })
    assert isinstance(barter_req.intent, Barter)
    assert isinstance(barter_req.intent.buy[0], BarterBuyLine)
    assert isinstance(barter_req.intent.sell[0], BarterSellLine)

    for payload, cls in [
        ({"type": "attune", "hero": "hero-1", "item": "cloak_of_protection"}, Attune),
        ({"type": "identify_item", "hero": "hero-2", "owner_hero": "hero-1", "item": "sun_blade", "method": "spell"}, IdentifyItem),
        ({"type": "use_item", "hero": "hero-1", "item": "potion_greater_healing", "target": "hero-1"}, UseItem),
    ]:
        parsed = IntentRequest.model_validate({"revision": 1, "intent": payload})
        assert isinstance(parsed.intent, cls)
