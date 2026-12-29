"""Inventory a source folder and extract reviewable text, without producing game IR."""

from __future__ import annotations

import argparse
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "engine-backend"))

from adventure.source_intake import check_output, inventory_sources, write_output
from adventure.source_review import SourceReview, validate_review


def git_ignored(source: Path) -> set[str]:
    """Root-relative files that Git ignores: local-only material, absent from every other checkout."""
    if not source.is_dir():
        return set()
    listing = subprocess.run(["git", "ls-files", "--others", "--ignored", "--exclude-standard", "-z"],
                             cwd=source, capture_output=True, check=False)
    return {name for name in listing.stdout.decode("utf-8").split("\0") if name}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--check", action="store_true", help="Check generated inventory/text without writing")
    parser.add_argument("--review", type=Path, help="Validate an authored coverage ledger against the extraction")
    args = parser.parse_args()
    try:
        skipped = git_ignored(args.source)
        if skipped:
            print(f"Skipped {len(skipped)} git-ignored local file(s); they are not part of the reviewed source.")
        inventory, payloads = inventory_sources(args.source, skipped)
        if args.check:
            mismatches = check_output(args.output, payloads)
            if mismatches:
                print("Stale or missing source extraction: " + ", ".join(mismatches))
                return 1
        else:
            write_output(args.source, args.output, payloads)
        if args.review:
            review = SourceReview.model_validate_json(args.review.read_text(encoding="utf-8"))
            errors = validate_review(review, inventory, args.output)
            if errors:
                print("\n".join(errors))
                return 1
            print(f"Coverage traceability: {len(review.entries)} entries; semantic review remains separate.")
        for document in inventory.documents:
            print(f"{document.status}: {document.path} ({len(document.units)} text units)")
            for issue in document.issues:
                page = f" page {issue.page}" if issue.page is not None else ""
                print(f"  {issue.code}{page}: {issue.detail}")
        print("Extraction only: source fidelity, rights, maps, rules conversion and playability require separate review.")
        return int(any(document.status in {"error", "unsupported"} for document in inventory.documents))
    except (OSError, ValueError, RuntimeError) as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
