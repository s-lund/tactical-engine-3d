from __future__ import annotations

import copy

import pytest
import yaml

from adventure.catalog import collect_srd_refs, load_adventure
from adventure.derive_assets import derive_manifest
from adventure.loader import HOLLOWBECK_PATH, load_hollowbeck, load_ir
from adventure.srd_ref import UnresolvedSrdRef, assert_ir_srd_refs
from adventure.validate import validate_structure


def test_hollowbeck_golden_loads_and_passes_structural_checks() -> None:
    ir = load_hollowbeck()
    assert validate_structure(ir) == []
    assert ir.adventure.id == "adv.hollowbeck"
    assert ir.adventure.entry_location == "loc.tavern"
    assert {site.id for site in ir.sites} == {
        "site.village",
        "site.cemetery",
        "site.mine",
    }
    assert ir.clock is not None and ir.clock.total == 12
    assert {gate.id for gate in ir.gates} == {"gate.mine_located"}


def test_hollowbeck_srd_refs_resolve() -> None:
    ir = load_hollowbeck()
    names = collect_srd_refs(ir)
    assert "Skeleton" in names
    assert "Cultist Fanatic" in names
    assert "Swarm of Rats" in names
    assert "Potion of Healing" in names
    assert "Wand of Magic Missiles" in names
    load_adventure("hollowbeck")


def test_unresolvable_srd_ref_fails_loudly() -> None:
    from adventure.text_assets import TEXT_ROOT, resolve_text_assets

    with pytest.raises(UnresolvedSrdRef, match="Skelleton"):
        assert_ir_srd_refs(["Skelleton"])
    payload = copy.deepcopy(yaml.safe_load(HOLLOWBECK_PATH.read_text(encoding="utf-8")))
    payload["encounters"][0]["combatants"][0]["srd_ref"] = "Skelleton"
    ir = load_hollowbeck().__class__.model_validate(resolve_text_assets(payload, TEXT_ROOT))
    with pytest.raises(UnresolvedSrdRef, match="Skelleton"):
        assert_ir_srd_refs(collect_srd_refs(ir))


def test_derived_hollowbeck_manifest_has_village_reuse() -> None:
    ir = load_hollowbeck()
    manifest = derive_manifest(ir)
    by_id = {
        item["id"]: item
        for key in ("environments", "characters", "props")
        for item in manifest[key]
    }
    assert by_id["asset.env.tavern"]["reuse_key"] == "village_interior"
    assert by_id["asset.env.m3"]["reuse_key"] == "mine_wet"
    assert "mill_interior_dry" not in {
        item.get("reuse_key") for item in manifest["environments"]
    }
    assert manifest["style"]["register"] == "mundane"
