"""Render a reviewed source ledger as a readable coverage table; no source interpretation."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "engine-backend"))
from adventure.source_intake import SourceInventory
from adventure.source_review import SourceReview, validate_review


def render(review: SourceReview, inventory: SourceInventory) -> str:
    documents = {d.path: d for d in inventory.documents}
    rows = [f"# {review.campaign_id.title()} source coverage", "",
            "Generated from `coverage.json`; edit the reviewed ledger, then rerender.",
            "These are source requirements, not implemented locations or runtime IR.",
            "Display labels for unnamed locales are editorial descriptions. Source spans",
            "retain the complete original text and statistics; no conversion is implied.", "",
            f"Reviewer: {review.reviewer}.", "",
            "Source attribution and decisions: [SOURCE_REVIEW.md](SOURCE_REVIEW.md).", ""]
    for kind in review.expected_counts:
        rows.extend([f"## {kind.title()} ({review.expected_counts[kind]})", "",
                     "| ID | Source subject | Stage | Required work | Source lines |",
                     "| --- | --- | --- | --- | --- |"])
        for item in review.entries:
            if item.kind != kind:
                continue
            ref = item.source
            text_file = documents[ref.document].text_file
            link = quote(f"intake/{text_file}", safe="/")
            title = item.title.replace("|", "\\|").replace("\n", " ")
            rows.append(f"| `{item.id}` | {title} | {item.stage} | {', '.join(item.needs)} | [L{ref.line_start}–{ref.line_end}]({link}#L{ref.line_start}) |")
        rows.append("")
    return "\n".join(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="Contains coverage.json and intake/sources.json")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    review = SourceReview.model_validate_json((args.directory / "coverage.json").read_text(encoding="utf-8"))
    inventory = SourceInventory.model_validate_json((args.directory / "intake/sources.json").read_text(encoding="utf-8"))
    errors = validate_review(review, inventory, args.directory / "intake")
    if errors:
        print("\n".join(errors))
        return 1
    target = args.directory / "SOURCE_COVERAGE.md"
    expected = render(review, inventory)
    if args.check:
        if not target.exists() or target.read_text(encoding="utf-8") != expected:
            print(f"Stale coverage table: {target}")
            return 1
    else:
        target.write_text(expected, encoding="utf-8")
    print(f"PASS: {len(review.entries)} coverage rows")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
