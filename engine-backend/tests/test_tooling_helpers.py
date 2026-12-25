import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_grill_returns_pending_questions_without_reading_stdin(monkeypatch):
    def forbidden(*args):
        raise AssertionError("MCP transport must never be read as user input")
    monkeypatch.setattr("builtins.input", forbidden)
    helper = load("tooling", "mcp-skills/tooling.py")
    result = helper.clarification_request("movement", ["What happens on interruption?"])
    assert result["status"] == "needs_user_input"
    assert result["questions"] == ["What happens on interruption?"]
    assert "human_answers" not in result


def test_discovery_preserves_rich_metadata_and_never_writes_manifest(tmp_path):
    helper = load("tooling", "mcp-skills/tooling.py")
    metadata = {"known.png": {"frames": 8, "poses": {"hit": "hit.png"}, "custom": {"keep": True}}}
    manifest = tmp_path / "assets_index.json"
    manifest.write_text(json.dumps(metadata))
    before = manifest.read_bytes()
    (tmp_path / "known.png").touch()
    (tmp_path / "new.png").touch()
    (tmp_path / "raw_frames").mkdir()
    (tmp_path / "raw_frames/ignore.png").touch()
    result = helper.asset_discovery(tmp_path)
    assert result["manifest"]["known.png"] == metadata["known.png"]
    assert result["new_paths"] == ["new.png"]
    assert manifest.read_bytes() == before


def test_agent_adapters_detect_drift_and_preserve_local_files(tmp_path):
    helper = load("sync_agent_config", "scripts/sync_agent_config.py")
    (tmp_path / "config").mkdir()
    (tmp_path / "config/mcp.json").write_text('{"mcpServers": {}}')
    (tmp_path / "AGENTS.md").write_text("Project instructions")
    rules = tmp_path / ".agents/rules"
    rules.mkdir(parents=True)
    (rules / "workflow.md").write_text("Canonical workflow")
    assert len(helper.synchronize(tmp_path)) == 3
    assert helper.synchronize(tmp_path, write=True) == []
    assert helper.synchronize(tmp_path) == []
    assert not (tmp_path / "CLAUDE.md").exists()
    adapter = tmp_path / ".cursor/mcp.json"
    adapter.write_text("stale")
    extra = tmp_path / ".cursor/rules/local.mdc"
    extra.write_text("preserve")
    retired = tmp_path / "CLAUDE.md"
    retired.write_text("@AGENTS.md\n")
    assert len(helper.synchronize(tmp_path)) == 3
    assert len(helper.synchronize(tmp_path, write=True)) == 2
    assert extra.read_text() == "preserve"
    assert retired.read_text() == "@AGENTS.md\n"
    retired.unlink()
    assert adapter.read_bytes() == (tmp_path / "config/mcp.json").read_bytes()
    assert (rules / "workflow.md").read_text() == "Canonical workflow"
    assert not (tmp_path / ".cursor/skills").exists()
    assert json.loads((tmp_path / ".mcp.json").read_text()) == {"mcpServers": {}}


def test_claude_adapter_launches_cwd_servers_from_the_repository_root():
    helper = load("sync_agent_config", "scripts/sync_agent_config.py")
    config = {"mcpServers": {"tools": {"command": "uv", "args": ["run", "server.py"], "cwd": "./mcp-skills"},
                             "browser": {"command": "npx", "args": ["-y", "pkg"]}}}
    assert json.loads(helper.claude_servers(config)) == {"mcpServers": {
        "tools": {"command": "uv", "args": ["run", "--project", "mcp-skills", "python", "mcp-skills/server.py"]},
        "browser": {"command": "npx", "args": ["-y", "pkg"]}}}


def test_agent_adapters_require_canonical_sources(tmp_path):
    helper = load("sync_agent_config", "scripts/sync_agent_config.py")
    assert helper.synchronize(tmp_path, write=True)
    assert not (tmp_path / ".cursor").exists()
