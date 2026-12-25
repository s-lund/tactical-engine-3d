"""Authoring invariants and runtime continuity; no provider or model calls."""

from copy import deepcopy
import importlib.util
import json
from pathlib import Path

import pytest
import yaml

from adventure.ir import AdventureIR
from adventure.loader import DROWNED_MILL_PATH, load_drowned_mill, load_hollowbeck, load_ir
from adventure.text_assets import (
    TEXT_ROOT, TextCatalog, read_yaml, resolve_text_assets,
)
from adventure.world import WorldSession
from srd.dice import ScriptedRng

ROOT = Path(__file__).resolve().parents[2]


def draft():
    return read_yaml(TEXT_ROOT / "drowned_mill.yaml")


def approve(payload):
    catalog = TextCatalog.model_validate(payload)
    for asset in catalog.assets:
        asset.review.status = "approved"
        asset.review.digest = catalog.digest(asset)
    return catalog


def test_pilot_loads_and_keeps_runtime_contract():
    payload = read_yaml(DROWNED_MILL_PATH)
    original = deepcopy(payload)
    resolved = resolve_text_assets(payload)
    assert payload == original  # source stays intact
    assert "text_catalog" not in resolved
    ir = load_drowned_mill()
    assert ir == AdventureIR.model_validate(resolved)
    assert isinstance(ir.location("loc.mill_floor").description_seed, str)
    assert len(ir.actor("actor.wren").dialogue.nodes) == 3
    assert ir.actor("actor.wren").dialogue.nodes[1].grants_knowledge == [
        "know.raiders", "know.kessel", "know.sluice"]
    assert ir.location("loc.loft").contains == []
    assert load_hollowbeck().adventure.id == "adv.hollowbeck"


@pytest.mark.parametrize("field", ["text", "context", "source"])
def test_copy_or_context_edit_invalidates_review(field):
    catalog = approve(draft())
    setattr(catalog.assets[0], field, "Changed input")
    with pytest.raises(ValueError, match="stale text review"):
        catalog.require_approved()


def test_delivery_and_profile_changes_invalidate_only_affected_fingerprints():
    catalog = approve(draft())
    original = {a.id: catalog.digest(a) for a in catalog.assets}
    catalog.speakers[0].voice.accents["en"] = "Different direction"
    for asset in catalog.assets:
        assert (catalog.digest(asset) != original[asset.id]) == (asset.speaker == "actor.wren")
    with pytest.raises(ValueError, match="stale text review"):
        catalog.require_approved()
    catalog = approve(draft())
    catalog.assets[0].delivery.emotion = "anger"
    with pytest.raises(ValueError, match="stale text review"):
        catalog.require_approved()


def test_review_bookkeeping_and_yaml_format_do_not_change_digest():
    catalog = approve(draft())
    first = catalog.assets[0]
    digest = catalog.digest(first)
    first.review.record = "docs/another-review.md"
    first.review.status = "draft"
    assert catalog.digest(first) == digest
    with pytest.raises(ValueError, match="not approved"):
        catalog.require_approved()
    roundtrip = TextCatalog.model_validate(yaml.safe_load(yaml.safe_dump(catalog.model_dump())))
    assert roundtrip.digest(roundtrip.assets[0]) == digest


@pytest.mark.parametrize("mutation,match", [
    ("duplicate", "duplicate text ID"),
    ("speaker", "unknown speaker"),
    ("delivery", "dialogue needs speaker and delivery"),
    ("extra", "Extra inputs"),
    ("locale", "Input should be 'en'"),
])
def test_invalid_catalog_is_rejected(mutation, match):
    payload = draft()
    if mutation == "duplicate":
        payload["assets"].append(deepcopy(payload["assets"][0]))
    elif mutation == "speaker":
        payload["assets"][0]["speaker"] = "actor.unknown"
    elif mutation == "delivery":
        payload["assets"][0].pop("delivery")
    elif mutation == "extra":
        payload["assets"][0]["grants_gold"] = 10
    else:
        payload["source_locale"] = "de"
    with pytest.raises(ValueError, match=match):
        TextCatalog.model_validate(payload)


@pytest.mark.parametrize("mutation,match", [
    ("missing", "unknown text ID"),
    ("mechanics", "outside a supported presentation field"),
    ("extra", "outside a supported presentation field"),
    ("wrong_kind", "wrong text kind"),
    ("speaker", "speaker mismatch"),
    ("no_catalog", "unknown text ID"),
    ("path", "Invalid text catalog name"),
])
def test_invalid_references_fail_before_ir(mutation, match):
    payload = read_yaml(DROWNED_MILL_PATH)
    node = payload["actors"][0]["dialogue"]["nodes"][0]
    if mutation == "missing":
        node["line"]["text_id"] = "mill.missing"
    elif mutation == "mechanics":
        payload["quests"][0]["completion"]["on_complete"][0]["grant_currency"] = node["line"]
    elif mutation == "extra":
        node["line"]["fallback"] = "Do not hide broken references"
    elif mutation == "wrong_kind":
        node["line"]["text_id"] = "mill.floor.description"
    elif mutation == "speaker":
        node["speaker"] = "actor.dead_miller"
    elif mutation == "no_catalog":
        payload.pop("text_catalog")
    else:
        payload["text_catalog"] = "../drowned_mill"
    with pytest.raises(ValueError, match=match):
        resolve_text_assets(payload)


def test_duplicate_yaml_key_and_stale_catalog_rejected_at_load(tmp_path):
    duplicate = tmp_path / "duplicate.yaml"
    duplicate.write_text("adventure: {}\nadventure: {}\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Duplicate YAML key"):
        load_ir(duplicate)
    catalog = approve(draft())
    catalog.assets[0].text = "Unreviewed replacement"
    (tmp_path / "drowned_mill.yaml").write_text(yaml.safe_dump(catalog.model_dump()), encoding="utf-8")
    with pytest.raises(ValueError, match="stale text review"):
        resolve_text_assets(read_yaml(DROWNED_MILL_PATH), tmp_path)


@pytest.mark.parametrize("choice", ["opt.offer_food", "opt.promise_escort", "opt.threaten"])
def test_wren_choices_and_checkpoint_keep_knowledge_boundary(choice):
    world = WorldSession(rng=ScriptedRng([20] * 80))
    world.do("talk:actor.wren")
    intro = world.to_state().world.dialogue
    assert intro.node_id == "node.wren_intro" and intro.speaker == "actor.wren"
    assert "flag.knows_kessel" not in world.flags
    world.do(f"dialogue:{choice}")
    assert ("flag.knows_kessel" in world.flags) == (choice != "opt.threaten")
    if choice != "opt.threaten":
        assert "flag.knows_sluice_trick" in world.flags
    restored = WorldSession(snapshot=world.snapshot())
    assert restored.to_state().world.dialogue == world.to_state().world.dialogue
    assert restored.flags == world.flags
    assert restored.inventory == world.inventory


def test_source_only_comparison_resolves_refs_but_not_effects():
    spec = importlib.util.spec_from_file_location("text_semantic_diff", ROOT / ".agents/skills/story-to-game/scripts/structural_diff.py")
    diff = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(diff)
    linked = read_yaml(DROWNED_MILL_PATH)
    inline = resolve_text_assets(linked)
    assert not diff.semantic_diff(resolve_text_assets(linked), inline)
    inline["quests"][0]["completion"]["on_complete"][0]["grant_currency"] += 1
    assert diff.semantic_diff(resolve_text_assets(linked), inline)


def test_inventory_blocks_inline_edits_and_new_prose(tmp_path):
    spec = importlib.util.spec_from_file_location("text_inventory", ROOT / "scripts/text_assets.py")
    command = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(command)
    assert command.check() == []
    fixtures = tmp_path / "engine-backend/adventure/fixtures"
    fixtures.mkdir(parents=True)
    catalogs = tmp_path / "content/text"
    catalogs.mkdir(parents=True)
    raw = {"adventure": {"id": "adv.example", "title": "Example", "entry_location": "loc.a"},
           "locations": [{"id": "loc.a", "description_seed": "Existing prose."}]}
    path = fixtures / "example.yaml"
    path.write_text(yaml.safe_dump(raw), encoding="utf-8")
    allowance = command.inline_inventory(fixtures)
    (catalogs / "legacy-inline.json").write_text(json.dumps(allowance), encoding="utf-8")
    assert command.check(tmp_path) == []
    raw["locations"][0]["description_seed"] = "Unreviewed replacement."
    raw["locations"].append({"id": "loc.b", "description_seed": "New prose."})
    path.write_text(yaml.safe_dump(raw), encoding="utf-8")
    errors = command.check(tmp_path)
    assert len(errors) == 2 and all("new/changed inline text" in e for e in errors)


def test_import_comparator_checks_contamination_after_reference_resolution(tmp_path, monkeypatch, capsys):
    from functools import partial
    import sys
    spec = importlib.util.spec_from_file_location("text_bleed_diff", ROOT / ".agents/skills/story-to-game/scripts/structural_diff.py")
    diff = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(diff)
    payload = draft()
    payload["assets"][3]["text"] = "The ledger names eleven crossings."
    catalog = approve(payload)
    (tmp_path / "drowned_mill.yaml").write_text(yaml.safe_dump(catalog.model_dump()), encoding="utf-8")
    fixture = {"text_catalog": "drowned_mill", "locations": [
        {"id": "loc.example", "description_seed": {"text_id": "mill.floor.description"}}]}
    candidate = tmp_path / "candidate.yaml"
    candidate.write_text(yaml.safe_dump(fixture), encoding="utf-8")
    golden = tmp_path / "hollowbeck.yaml"
    golden.write_text("locations: []\n", encoding="utf-8")
    monkeypatch.setattr(diff, "resolve_text_assets", partial(resolve_text_assets, root=tmp_path))
    monkeypatch.setattr(sys, "argv", ["structural_diff.py", str(candidate), str(golden)])
    assert diff.main() == 1
    assert "text catalog contains" in capsys.readouterr().out
