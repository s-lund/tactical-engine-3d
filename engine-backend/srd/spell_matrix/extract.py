"""Extract the level 4-9 spell facts straight from the pinned PDF.

Sources, both in rules/SRD_CC_v5.2.1.pdf (SRD 5.2.1; attribution in NOTICE):

* Classes -> <Class> Spell List ("Level N <Class> Spells" tables): level,
  school, the Concentration / Ritual / Material flags, and class membership.
* Spell Descriptions: the printed page of each spell, the school and the
  "(Class, Class)" line under the spell name, which is an independent second
  source for class membership.

`pypdf` is a dev dependency, so this module is imported lazily and only by
the generator (`python -m srd.spell_matrix.extract --write`) and by the PDF
cross-check test. The checked-in `facts.json` is what everything else reads.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

PDF_PATH = Path(__file__).resolve().parents[3] / "rules" / "SRD_CC_v5.2.1.pdf"
FACTS_PATH = Path(__file__).with_name("facts.json")

SCHOOLS = (
    "Abjuration", "Conjuration", "Divination", "Enchantment",
    "Evocation", "Illusion", "Necromancy", "Transmutation",
)
CLASSES = ("bard", "cleric", "druid", "paladin", "ranger", "sorcerer", "warlock", "wizard")
LEVELS = (4, 5, 6, 7, 8, 9)

# PDF page window of "Classes -> <Class> Spell List" tables and of Spell Descriptions.
CLASS_LIST_PAGES = range(30, 90)
SPELL_DESCRIPTION_PAGES = range(105, 178)

_ROW = re.compile(r"^(?P<name>.+?) (?P<school>%s) (?P<special>\u2014|[CRM](?:, [CRM])*)$" % "|".join(SCHOOLS))
_CLASS_HEAD = re.compile(r"^Level (?P<level>[0-9]) (?P<cls>%s) Spells$" % "|".join(c.title() for c in CLASSES))
_DESC_HEAD = re.compile(r"^Level (?P<level>[4-9]) (?P<school>%s)(?: \(Ritual\))? \((?P<classes>.*)$" % "|".join(SCHOOLS))


def spell_id(name: str) -> str:
    """Canonical ID: lower-case, apostrophes dropped, other punctuation to '_'."""
    return re.sub(r"[^a-z0-9]+", "_", name.lower().replace("'", "").replace("\u2019", "")).strip("_")


def casting_kind(raw: str) -> str:
    """Normalise the Casting Time line (wrapped prose after a comma is dropped)."""
    text = raw.split(",")[0].replace(" or Ritual", "").strip().lower()
    if text.startswith("bonus action"):
        return "bonus_action"
    if text.startswith("reaction"):
        return "reaction"
    if text.startswith("action"):
        return "action"
    return text.replace(" ", "_")


def page_texts(pages: range | list[int]) -> dict[int, str]:
    from pypdf import PdfReader

    reader = PdfReader(str(PDF_PATH))
    return {n: (reader.pages[n - 1].extract_text() or "") for n in pages if n <= len(reader.pages)}


def _lines(texts: dict[int, str]):
    for page in sorted(texts):
        for raw in texts[page].splitlines():
            yield page, raw.strip()


def parse_class_lists(texts: dict[int, str]) -> dict[str, dict]:
    """Return {id: {name, level, school, special, classes, pages}} for levels 4-6."""
    out: dict[str, dict] = {}
    level, cls = None, None
    for page, line in _lines(texts):
        head = _CLASS_HEAD.match(line)
        if head:
            level, cls = int(head["level"]), head["cls"].lower()
            continue
        if line.startswith(("Level ", "Cantrips (")) or line in {"Spell School Special"}:
            if not head and line.startswith("Cantrips ("):
                level, cls = 0, None
            continue
        if level not in LEVELS or cls is None:
            continue
        row = _ROW.match(line)
        if not row:
            continue
        name = row["name"].strip()
        sid = spell_id(name)
        entry = out.setdefault(
            sid,
            {
                "name": name,
                "level": level,
                "school": row["school"].lower(),
                "special": row["special"].strip(),
                "classes": [],
                "pages": [],
            },
        )
        entry["pages"].append(page)
        if entry["level"] != level:
            raise ValueError(f"{sid}: listed at levels {entry['level']} and {level}")
        if cls not in entry["classes"]:
            entry["classes"].append(cls)
    for entry in out.values():
        entry["classes"].sort()
    return out


def parse_descriptions(texts: dict[int, str]) -> dict[str, dict]:
    """Return {id: {name, level, school, page, classes}} for levels 4-6."""
    out: dict[str, dict] = {}
    lines = list(_lines(texts))
    for idx, (page, line) in enumerate(lines):
        head = _DESC_HEAD.match(line)
        if not head or idx == 0:
            continue
        rest = head["classes"]
        look = idx
        while ")" not in rest and look + 1 < len(lines):
            look += 1
            rest += " " + lines[look][1]
        classes = sorted(c.strip().lower() for c in rest.split(")")[0].split(",") if c.strip())
        name = lines[idx - 1][1]
        sid = spell_id(name)
        if sid in out:
            raise ValueError(f"duplicate Spell Description heading: {name}")
        window = " ".join(text for _p, text in lines[idx + 1 : idx + 14])
        casting = re.search(r"Casting Time:\s*(.*?)\s*Range:", window)
        duration = re.search(r"Duration:\s*(.*?)(?:\s{2,}|$)", window)
        out[sid] = {
            "name": name,
            "level": int(head["level"]),
            "school": head["school"].lower(),
            "page": page,
            "classes": classes,
            "casting_time": casting_kind(casting.group(1) if casting else ""),
            "duration_concentration": bool(duration and duration.group(1).startswith("Concentration")),
        }
    return out


def build_facts() -> dict:
    """Join both PDF sources; raise if they disagree."""
    class_rows = parse_class_lists(page_texts(CLASS_LIST_PAGES))
    descriptions = parse_descriptions(page_texts(SPELL_DESCRIPTION_PAGES))
    problems: list[str] = []
    if set(class_rows) != set(descriptions):
        problems.append(
            f"class-list only: {sorted(set(class_rows) - set(descriptions))}; "
            f"description only: {sorted(set(descriptions) - set(class_rows))}"
        )
    spells: dict[str, dict] = {}
    for sid in sorted(set(class_rows) & set(descriptions), key=lambda s: (descriptions[s]["level"], descriptions[s]["name"])):
        lst, desc = class_rows[sid], descriptions[sid]
        for key in ("level", "school", "classes"):
            if lst[key] != desc[key]:
                problems.append(f"{sid}: {key} differs, list={lst[key]} description={desc[key]}")
        special = {part.strip() for part in lst["special"].split(",")}
        if ("C" in special) != desc["duration_concentration"]:
            problems.append(f"{sid}: Concentration flag differs between class list and description")
        spells[sid] = {
            "name": desc["name"],
            "level": desc["level"],
            "school": desc["school"],
            "page": desc["page"],
            "classes": desc["classes"],
            "casting_time": desc["casting_time"],
            "concentration": "C" in special,
            "ritual": "R" in special,
            "material": "M" in special,
        }
    if problems:
        raise ValueError("PDF sources disagree:\n  " + "\n  ".join(problems))
    class_pages = sorted({p for row in class_rows.values() for p in row["pages"]})
    desc_pages = sorted(d["page"] for d in descriptions.values())
    return {
        "class_list_pages": [class_pages[0], class_pages[-1]],
        "description_pages": [desc_pages[0], desc_pages[-1] + 1],
        "source": (
            "Classes -> <Class> Spell List and Spell Descriptions, rules/SRD_CC_v5.2.1.pdf "
            "(SRD 5.2.1); attribution in NOTICE. Generated by srd/spell_matrix/extract.py."
        ),
        "spells": spells,
    }


def main(argv: list[str]) -> int:
    facts = build_facts()
    counts = {lvl: sum(1 for s in facts["spells"].values() if s["level"] == lvl) for lvl in LEVELS}
    print(f"extracted {len(facts['spells'])} spells: {counts}")
    if "--write" in argv:
        FACTS_PATH.write_text(json.dumps(facts, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"wrote {FACTS_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))


