"""Session scratch for visual-check PNGs.

Screenshots are evidence for the current look-fix loop, not project files.
Default dump: <repo>/tmp/visual-checks/. Prune on every write. Never mcp-skills/.
"""

from __future__ import annotations

import time
from pathlib import Path

MAX_AGE_SECONDS = 48 * 3600
MAX_FILES = 40
LEGACY_SUBDIRS = ("drowned_mill_check", "stone_crops", "mcp-skills")


def repo_root(start: Path | None = None) -> Path:
    here = (start or Path(__file__)).resolve()
    for parent in [here, *here.parents]:
        if (parent / "assets_index.json").exists() and (parent / "mcp-skills").is_dir():
            return parent
    raise SystemExit("Could not find repo root")


def scratch_dir(repo: Path | None = None) -> Path:
    return (repo or repo_root()) / "tmp" / "visual-checks"


def _unlink(path: Path) -> None:
    try:
        path.unlink()
    except OSError:
        pass


def prune(directory: Path) -> None:
    if not directory.is_dir():
        return
    now = time.time()
    files = [p for p in directory.iterdir() if p.is_file()]
    for path in files:
        try:
            age = now - path.stat().st_mtime
        except OSError:
            continue
        if age > MAX_AGE_SECONDS:
            _unlink(path)
    files = [p for p in directory.iterdir() if p.is_file()]
    if len(files) <= MAX_FILES:
        return
    files.sort(key=lambda p: p.stat().st_mtime)
    for path in files[:-MAX_FILES]:
        _unlink(path)


def sweep_legacy_mcp_skills_pngs(repo: Path | None = None) -> None:
    """Delete PNGs that landed in the old mcp-skills dump (not .venv)."""
    root = (repo or repo_root()) / "mcp-skills"
    if not root.is_dir():
        return
    for path in root.glob("*.png"):
        _unlink(path)
    for name in LEGACY_SUBDIRS:
        folder = root / name
        if not folder.is_dir():
            continue
        for path in folder.glob("*.png"):
            _unlink(path)
        try:
            next(folder.iterdir())
        except StopIteration:
            try:
                folder.rmdir()
            except OSError:
                pass


def resolve_out_dir(out_dir: Path | None, *, repo: Path | None = None) -> Path:
    """Return the directory to write PNGs. Redirects anything under mcp-skills/."""
    repo = repo or repo_root()
    sweep_legacy_mcp_skills_pngs(repo)
    scratch = scratch_dir(repo)
    scratch.mkdir(parents=True, exist_ok=True)
    prune(scratch)
    if out_dir is None:
        return scratch
    resolved = out_dir if out_dir.is_absolute() else (Path.cwd() / out_dir).resolve()
    legacy = (repo / "mcp-skills").resolve()
    try:
        resolved.relative_to(legacy)
    except ValueError:
        resolved.mkdir(parents=True, exist_ok=True)
        return resolved
    return scratch
