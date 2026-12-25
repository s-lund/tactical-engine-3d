"""Frozen authoring evidence and reproducible schema export, not runtime tests."""
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("candidate_cli", ROOT / "scripts/adventure_candidates.py")
cli = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cli)


def test_export_matches_current_models():
    assert cli.main(["schema", "--check"]) == 0


def test_freeze_normalizes_newlines_but_not_meaning(tmp_path, monkeypatch):
    monkeypatch.setattr(cli, "ROOT", tmp_path)
    source = tmp_path / "input.md"
    source.write_bytes(b"A note.\r\nA door.\r\n")
    freeze = tmp_path / "freeze.json"
    row = {"path": "input.md", "sha256_lf": cli.sha256_lf(source)}
    freeze.write_text(json.dumps({"generation_inputs": [row]}), encoding="utf-8")
    source.write_bytes(b"A note.\nA door.\n")
    assert cli.check_freeze(freeze) == [row]
    source.write_text("Changed meaning.\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Frozen input changed"):
        cli.check_freeze(freeze)


def test_generator_source_check_never_reads_the_withheld_oracle(tmp_path, monkeypatch):
    monkeypatch.setattr(cli, "ROOT", tmp_path)
    source = tmp_path / "input.md"
    source.write_text("Frozen input", encoding="utf-8")
    freeze = tmp_path / "freeze.json"
    row = {"path": "input.md", "sha256_lf": cli.sha256_lf(source)}
    freeze.write_text(json.dumps({"generation_inputs": [row], "withheld_oracle": {
        "path": "not-present-or-readable.json", "sha256_lf": "a" * 64}}), encoding="utf-8")
    assert cli.check_freeze(freeze, generation_only=True) == [row]
    with pytest.raises(ValueError, match="missing"):
        cli.check_freeze(freeze)


@pytest.mark.parametrize("rows", [[], [{"path": "../outside.md", "sha256_lf": "a" * 64}],
                                  [{"path": "file.md", "sha256_lf": "a" * 64}] * 2])
def test_freeze_rejects_empty_duplicate_and_outside_paths(rows, tmp_path, monkeypatch):
    monkeypatch.setattr(cli, "ROOT", tmp_path)
    path = tmp_path / "freeze.json"
    path.write_text(json.dumps({"files": rows}), encoding="utf-8")
    with pytest.raises(ValueError):
        cli.check_freeze(path)


def test_cli_returns_failure_for_invalid_candidate(tmp_path, capsys):
    path = tmp_path / "bad.yaml"
    path.write_text("format: adventure-candidate\nschema_version: true\n", encoding="utf-8")
    assert cli.main(["validate", str(path)]) == 1
    assert json.loads(capsys.readouterr().err)["status"] == "rejected"


@pytest.mark.parametrize("change", ["none", "wrong_digest", "extra_oracle"])
def test_cli_requires_exact_frozen_generation_membership(change, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cli, "ROOT", tmp_path)
    source = tmp_path / "input.md"
    source.write_text("Frozen input", encoding="utf-8")
    row = {"path": "input.md", "sha256_lf": cli.sha256_lf(source)}
    freeze = tmp_path / "freeze.json"
    freeze.write_text(json.dumps({"generation_inputs": [row], "withheld_oracle": {
        "path": "withheld.json", "sha256_lf": "b" * 64}}), encoding="utf-8")
    rows = [dict(row)]
    if change == "wrong_digest":
        rows[0]["sha256_lf"] = "c" * 64
    elif change == "extra_oracle":
        rows.append({"path": "withheld.json", "sha256_lf": "b" * 64})
    # Semantic loading has separate integration tests; this isolates CLI membership.
    monkeypatch.setattr(cli, "load_candidate", lambda _: SimpleNamespace(
        id="probe", schema_version=1, sources=[SimpleNamespace(**r) for r in rows]))
    status = cli.main(["validate", "candidate.yaml", "--input-freeze", str(freeze)])
    captured = capsys.readouterr()
    if change == "none":
        assert status == 0
        assert json.loads(captured.out)["runtime_enabled"] is False
    else:
        assert status == 1
        assert "must match exactly" in json.loads(captured.err)["error"]
