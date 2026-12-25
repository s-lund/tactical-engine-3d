"""Regression tests for scripts/check_invariants.py legal, architecture, and hygiene guards."""

from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _load_invariants():
    spec = importlib.util.spec_from_file_location("check_invariants", ROOT / "scripts/check_invariants.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _minimal_valid_repo(root: Path, required_notice: str) -> None:
    (root / "NOTICE").write_text(required_notice + "\n", encoding="utf-8")
    (root / "README.md").write_text("# Tactical Engine\n\n" + required_notice + "\n", encoding="utf-8")
    credits = root / "map-visualizer/components/StartupCredits.tsx"
    credits.parent.mkdir(parents=True)
    credits.write_text(f'const REQUIRED_NOTICE = "{required_notice}";\n', encoding="utf-8")
    (root / "engine-backend").mkdir(parents=True)
    (root / "engine-backend/game.py").write_text("# SRD 5.2 by Wizards of the Coast LLC.\n", encoding="utf-8")
    (root / "content/text").mkdir(parents=True)
    (root / "content/text/sample.yaml").write_text("text: Hello adventurer\n", encoding="utf-8")
    (root / "AGENTS.md").write_text("Read .agents/skills/asset-creation/SKILL.md\n", encoding="utf-8")


def test_live_repository_passes_all_invariants():
    mod = _load_invariants()
    assert mod.check(ROOT) == []


def test_detects_missing_or_altered_notice_and_credits(tmp_path):
    mod = _load_invariants()
    _minimal_valid_repo(tmp_path, mod.REQUIRED_NOTICE)
    assert mod.check(tmp_path) == []

    (tmp_path / "NOTICE").write_text("Modified notice\n", encoding="utf-8")
    (tmp_path / "map-visualizer/components/StartupCredits.tsx").write_text("export const x = 1;\n", encoding="utf-8")
    errors = mod.check(tmp_path)
    assert any("NOTICE must start" in err for err in errors)
    assert any("StartupCredits.tsx" in err for err in errors)


def test_detects_forbidden_trademarks_and_unauthorized_wizards_mentions(tmp_path):
    mod = _load_invariants()
    _minimal_valid_repo(tmp_path, mod.REQUIRED_NOTICE)

    (tmp_path / "content/text/bad.yaml").write_text("title: Official D&D Adventure\n", encoding="utf-8")
    (tmp_path / "map-visualizer/components/Title.tsx").write_text(
        'export const title = "Dungeons & Dragons Arena";\n', encoding="utf-8"
    )
    (tmp_path / "README.md").write_text("Powered by Wizards of the Coast.\n", encoding="utf-8")
    errors = mod.check(tmp_path)
    assert any("content/text/bad.yaml" in err for err in errors)
    assert any("map-visualizer/components/Title.tsx" in err for err in errors)
    assert any("README.md" in err and "Wizards of the Coast" in err for err in errors)


def test_detects_backend_visualizer_coupling_and_repo_hygiene_violations(tmp_path):
    mod = _load_invariants()
    _minimal_valid_repo(tmp_path, mod.REQUIRED_NOTICE)

    (tmp_path / "engine-backend/leak.py").write_text('FRONT = "../map-visualizer/public"\n', encoding="utf-8")
    bad_png = tmp_path / "mcp-skills/shot.png"
    bad_png.parent.mkdir(parents=True)
    bad_png.write_bytes(b"\x89PNG")
    rules = tmp_path / ".agents/rules/example.md"
    rules.parent.mkdir(parents=True)
    rules.write_text("See .cursor/skills/old/SKILL.md\n", encoding="utf-8")

    errors = mod.check(tmp_path)
    assert any("engine-backend/leak.py" in err for err in errors)
    assert any("mcp-skills/shot.png" in err for err in errors)
    assert any(".agents/rules/example.md" in err and ".cursor/skills" in err for err in errors)
