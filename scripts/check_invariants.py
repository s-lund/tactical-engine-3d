"""Read-only checks for legal attribution, architecture boundaries, and repo hygiene."""

from __future__ import annotations

from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]

REQUIRED_NOTICE = (
    "This work includes material from the System Reference Document 5.2.1 (“SRD 5.2.1”) "
    "by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. "
    "The SRD 5.2.1 is licensed under the Creative Commons Attribution 4.0 International License, "
    "available at https://creativecommons.org/licenses/by/4.0/legalcode."
)

FORBIDDEN_TRADEMARK_RE = re.compile(r"\bdungeons\s*(?:&|and)\s*dragons\b|\bd&d\b", re.IGNORECASE)
WIZARDS_RE = re.compile(r"\bwizards\s+of\s+the\s+coast\b", re.IGNORECASE)
SRD_CONTEXT_RE = re.compile(r"system reference document 5\.2(?:\.1)?|srd 5\.2(?:\.1)?", re.IGNORECASE)

TEXT_SUFFIXES = {".py", ".ts", ".tsx", ".css", ".json", ".yaml", ".yml", ".md"}
IGNORED_DIRS = {".git", ".venv", "__pycache__", ".pytest_cache", "node_modules", ".next"}


def _iter_files(base: Path, *, skip_dirs: set[str] = frozenset()) -> list[Path]:
    if not base.exists():
        return []
    if base.is_file():
        return [base]
    excluded = IGNORED_DIRS | skip_dirs
    results = []
    for path in sorted(base.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        rel_parts = set(path.relative_to(base).parts[:-1])
        if rel_parts & excluded:
            continue
        results.append(path)
    return results


def _check_notice_and_credits(root: Path) -> list[str]:
    errors: list[str] = []
    notice_path = root / "NOTICE"
    if not notice_path.is_file():
        errors.append("Missing required repo-root NOTICE file.")
    else:
        notice_text = notice_path.read_text(encoding="utf-8").lstrip("\ufeff")
        if not notice_text.startswith(REQUIRED_NOTICE):
            errors.append("NOTICE must start with the verbatim SRD 5.2.1 CC-BY-4.0 attribution paragraph.")

    credits_path = root / "map-visualizer/components/StartupCredits.tsx"
    if not credits_path.is_file():
        errors.append("Missing map-visualizer/components/StartupCredits.tsx.")
    else:
        credits_text = credits_path.read_text(encoding="utf-8")
        if REQUIRED_NOTICE not in credits_text:
            errors.append("map-visualizer/components/StartupCredits.tsx must quote the verbatim SRD 5.2.1 NOTICE.")
    return errors


def _check_trademarks(root: Path) -> list[str]:
    errors: list[str] = []
    scan_targets = [
        (root / "README.md", frozenset()),
        (root / "content/text", frozenset()),
        (root / "map-visualizer/app", frozenset()),
        (root / "map-visualizer/components", frozenset()),
        (root / "map-visualizer/lib", frozenset()),
        (root / "engine-backend", frozenset({"tests"})),
    ]
    for base, skip_dirs in scan_targets:
        for path in _iter_files(base, skip_dirs=skip_dirs):
            if path.name == "AGENTS.md":
                continue
            rel = path.relative_to(root).as_posix()
            try:
                lines = path.read_text(encoding="utf-8").splitlines()
            except UnicodeDecodeError:
                continue
            for idx, line in enumerate(lines):
                if FORBIDDEN_TRADEMARK_RE.search(line):
                    errors.append(
                        f"{rel}:{idx + 1}: forbidden trademark reference; do not brand as Dungeons & Dragons or D&D"
                    )
                if WIZARDS_RE.search(line):
                    window = "\n".join(lines[max(0, idx - 2) : min(len(lines), idx + 3)])
                    if not SRD_CONTEXT_RE.search(window):
                        errors.append(
                            f"{rel}:{idx + 1}: unauthorized 'Wizards of the Coast' reference outside SRD 5.2 attribution"
                        )
    return errors


def _check_backend_independence(root: Path) -> list[str]:
    errors: list[str] = []
    backend = root / "engine-backend"
    for path in _iter_files(backend, skip_dirs={"tests"}):
        if path.suffix.lower() != ".py":
            continue
        rel = path.relative_to(root).as_posix()
        for idx, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if "map-visualizer" in line:
                errors.append(f"{rel}:{idx}: engine-backend runtime must stay independent of map-visualizer")
    return errors


def _check_repo_hygiene(root: Path) -> list[str]:
    errors: list[str] = []
    mcp_dir = root / "mcp-skills"
    if mcp_dir.is_dir():
        for png in sorted(mcp_dir.rglob("*.png")):
            if set(png.relative_to(mcp_dir).parts[:-1]) & IGNORED_DIRS:
                continue
            errors.append(
                f"{png.relative_to(root).as_posix()}: do not write PNG screenshots into mcp-skills/; use tmp/visual-checks/"
            )

    agent_docs = [
        root / "AGENTS.md",
        root / "map-visualizer/AGENTS.md",
        root / "engine-backend/AGENTS.md",
        *_iter_files(root / ".agents"),
    ]
    for path in agent_docs:
        if not path.is_file() or path.suffix.lower() != ".md":
            continue
        rel = path.relative_to(root).as_posix()
        for idx, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if ".cursor/skills" in line:
                errors.append(f"{rel}:{idx}: retired .cursor/skills path; use .agents/skills/")
    return errors


def check(root: Path = ROOT) -> list[str]:
    root = Path(root)
    return [
        *_check_notice_and_credits(root),
        *_check_trademarks(root),
        *_check_backend_independence(root),
        *_check_repo_hygiene(root),
    ]


def main() -> int:
    errors = check()
    if errors:
        print("\n".join(f"ERROR: {err}" for err in errors))
        print("Invariant checks: FAILED")
        return 1
    print("PASS: project, legal, and repo-hygiene invariants")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
