"""Noninteractive MCP helpers; safe to import without an MCP transport."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def clarification_request(context: str, questions: list[str]) -> dict:
    return {"status": "needs_user_input", "context": context, "questions": questions,
            "instruction": "Ask these questions in the conversation and wait for the user's answers. This response is not approval."}


def asset_discovery(folder: Path) -> dict:
    """Return a candidate manifest without touching either maintained manifest."""
    if not folder.is_dir():
        raise ValueError(f"Asset folder does not exist: {folder}")
    manifest = folder / "assets_index.json"
    index = json.loads(manifest.read_text(encoding="utf-8")) if manifest.exists() else {}
    if not isinstance(index, dict):
        raise ValueError("Existing manifest must be an object")
    added = []
    for path in sorted(folder.rglob("*")):
        if (path.is_file() and path.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}
                and not {"raw_frames", "source_renders"}.intersection(path.parts)):
            key = path.relative_to(folder).as_posix()
            if key not in index:
                index[key] = {"type": "image", "status": "needs_metadata_review"}
                added.append(key)
    return {"manifest": index, "new_paths": added,
            "instruction": "Review new metadata and merge into both rich manifests; this candidate is not an authoritative index."}
