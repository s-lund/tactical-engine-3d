"""Extract a numbered PART from a story fixture markdown file."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path


def extract_part(text: str, part: int) -> str:
    pattern = rf"^## PART {part}\b.*$"
    match = re.search(pattern, text, flags=re.MULTILINE)
    if match is None:
        raise ValueError(f"PART {part} heading not found")
    start = match.start()
    nxt = re.search(r"^## PART \d+\b", text[match.end() :], flags=re.MULTILINE)
    end = match.end() + nxt.start() if nxt else len(text)
    return text[start:end].strip() + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("part", type=int)
    args = parser.parse_args()
    body = args.path.read_text(encoding="utf-8")
    sys.stdout.write(extract_part(body, args.part))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
