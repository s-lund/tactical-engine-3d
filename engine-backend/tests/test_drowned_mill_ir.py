from __future__ import annotations

from adventure.derive_assets import derive_manifest
from adventure.loader import load_drowned_mill
from adventure.validate import validate_structure


def test_golden_ir_loads_and_passes_structural_checks() -> None:
    ir = load_drowned_mill()
    errors = validate_structure(ir)
    assert errors == []
    assert ir.adventure.entry_location == "loc.mill_floor"
    assert {loc.id for loc in ir.locations} >= {
        "loc.mill_floor",
        "loc.loft",
        "loc.grain_store",
        "loc.sluice_gate",
        "loc.millers_room",
        "loc.undercroft",
        "loc.wheel_pit",
    }


def test_derived_manifest_covers_ir_nodes_once() -> None:
    ir = load_drowned_mill()
    manifest = derive_manifest(ir)
    derived = []
    for key in ("site_map", "environments", "characters", "props"):
        derived.extend(item["derived_from"] for item in manifest[key])
    assert ir.adventure.id in derived
    for location in ir.locations:
        assert derived.count(location.id) == 1
    for actor in ir.actors:
        assert derived.count(actor.id) == 1
    for item in ir.items:
        assert derived.count(item.id) == 1
    for encounter in ir.encounters:
        for stat_ref in encounter.stats:
            assert derived.count(stat_ref) == 1
    by_id = {
        item["id"]: item
        for key in ("environments", "characters", "props")
        for item in manifest[key]
    }
    assert by_id["asset.env.mill_floor"]["reuse_key"] == "mill_interior_dry"
    assert by_id["asset.env.loft"]["reuse_key"] == "mill_interior_dry"
    assert by_id["asset.env.millers_room"]["reuse_key"] == "mill_interior_dry"
    assert by_id["asset.env.grain_store"]["arena_playable"] is True
    assert by_id["asset.env.undercroft"]["arena_playable"] is True
    assert by_id["asset.env.wheel_pit"]["arena_playable"] is True
    assert by_id["asset.env.mill_floor"]["arena_playable"] is False
    assert by_id["asset.prop.strongbox_key"]["world_model"] is False
    assert "world_model" not in by_id["asset.prop.strongbox_key"]["outputs"]
    assert by_id["asset.prop.silver_sixty"]["reuse_key"] == "currency_silver"
    assert "surrender" in by_id["asset.creature.river_bandit"]["animation_set"]
    assert "ability_undertow" in by_id["asset.creature.kessel"]["animation_set"]
    assert by_id["asset.char.wren"]["combat_capable"] is False
    assert "ledge_north" in by_id["asset.env.undercroft"]["arena_spec"]["elevation_features"]
    dry = [
        item["id"]
        for item in manifest["environments"]
        if item.get("reuse_key") == "mill_interior_dry"
    ]
    assert len(dry) == 3
