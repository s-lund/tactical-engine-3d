"""SRD 5.2 level 4-6 spell coverage matrix (TKT-64).

Authority: Classes -> <Class> Spell List and Spell Descriptions,
rules/SRD_CC_v5.2.pdf (SRD 5.2); attribution in NOTICE. See
docs/c5-l4-l6-spell-matrix.md for the workflow.

Layout (plain data and pure validators; nothing here is imported by the game):

* ``facts.json``  - the 103 spells (34 / 38 / 31 at levels 4 / 5 / 6) generated
  from the PDF by ``extract.py``. Never hand edited.
* ``rows/<spell_id>.json`` - one hand-maintained row per spell: grants, context
  status, resolver references, presentation, persistence, evidence and any
  explicit gap. A spell ticket edits exactly its own row file.
* this module - loaders and validators. ``validate_structure`` needs only facts
  and rows; ``validate_engine`` compares them with an ``EngineView`` so tests can
  also tamper with a copy to prove each failure mode is caught.
"""
from __future__ import annotations

import importlib
import json
import os
import re
from collections import Counter
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

PACKAGE_DIR = Path(__file__).resolve().parent
FACTS_PATH = PACKAGE_DIR / "facts.json"
ROWS_DIR = PACKAGE_DIR / "rows"
BACKEND_DIR = PACKAGE_DIR.parents[1]
REPO_DIR = BACKEND_DIR.parent

PDF_NAME = "rules/SRD_CC_v5.2.1.pdf"
LEVELS = (4, 5, 6, 7, 8, 9)
EXPECTED_COUNTS = {4: 34, 5: 38, 6: 31, 7: 20, 8: 17, 9: 16}
CLOSEOUT_OWNER = {
    4: "TKT-114",
    5: "TKT-115",
    6: "TKT-116",
    7: "TKT-207",
    8: "TKT-208",
    9: "TKT-209",
}

#: Levels for which zero gaps are enforced by ``test_spell_matrix_l4_l6.py``.
#: TKT-114 adds 4, TKT-115 adds 5, TKT-116 adds 6 in the same commit that
#: closes the level. ``SPELL_MATRIX_REQUIRE_ZERO_GAPS=4,5,6`` (or ``all``)
#: enforces more locally without editing this file.
ZERO_GAP_ENFORCED_LEVELS: tuple[int, ...] = (4, 5, 6)

ROW_STATUSES = ("implemented", "partial", "gap")
CONTEXTS = ("combat", "exploration")
CONTEXT_STATUSES = ("supported", "restricted", "not_applicable", "gap")
PERSISTENCE_KINDS = ("instant", "combat_effect", "world_clock_effect", "permanent_record", "gap")
ADAPTATION_KINDS = ("none", "precedent", "needs_decision", "decided")
ADAPTATION_TOPICS = (
    "open_ended_command", "world_travel", "persistent_world_change",
    "dm_oracle", "planar_service", "possession_identity", "free_form_object",
    "illusion_appearance",
)
#: Casting Time kinds that are cast in combat (Spellcasting -> Casting a Spell).
COMBAT_CASTING = frozenset({"action", "bonus_action", "reaction"})

#: The 49 spells that were not in the selectable catalog at baseline
#: (revision 415d940a / f457c948), mapped to their implementation ticket.
GAP_OWNERS: dict[str, str] = {
    "compulsion": "TKT-65", "conjure_minor_elementals": "TKT-66", "conjure_woodland_beings": "TKT-67",
    "control_water": "TKT-68", "divination": "TKT-69", "dominate_beast": "TKT-70",
    "fabricate": "TKT-71", "faithful_hound": "TKT-72", "giant_insect": "TKT-73",
    "hallucinatory_terrain": "TKT-74", "locate_creature": "TKT-75", "private_sanctum": "TKT-76",
    "secret_chest": "TKT-77", "stone_shape": "TKT-78", "antilife_shell": "TKT-79",
    "arcane_hand": "TKT-80", "awaken": "TKT-81", "commune": "TKT-82",
    "commune_with_nature": "TKT-83", "conjure_elemental": "TKT-84", "creation": "TKT-85",
    "dream": "TKT-86", "hallow": "TKT-87", "mislead": "TKT-88", "modify_memory": "TKT-89",
    "passwall": "TKT-90", "planar_binding": "TKT-91", "reincarnate": "TKT-92", "scrying": "TKT-93",
    "seeming": "TKT-94", "telepathic_bond": "TKT-95", "teleportation_circle": "TKT-96",
    "conjure_fey": "TKT-97", "contingency": "TKT-98", "create_undead": "TKT-99",
    "find_the_path": "TKT-100", "flesh_to_stone": "TKT-101", "forbiddance": "TKT-102",
    "guards_and_wards": "TKT-103", "instant_summons": "TKT-104", "magic_jar": "TKT-105",
    "mass_suggestion": "TKT-106", "move_earth": "TKT-107", "planar_ally": "TKT-108",
    "programmed_illusion": "TKT-109", "transport_via_plants": "TKT-110", "wall_of_ice": "TKT-111",
    "wind_walk": "TKT-112", "word_of_recall": "TKT-113",
    # Level 7–9 explicit gap rows (17 remaining out of 53; 36 implemented).
    "magnificent_mansion": "TKT-210", "mirage_arcane": "TKT-211", "plane_shift": "TKT-212",
    "project_image": "TKT-213", "sequester": "TKT-214", "simulacrum": "TKT-215",
    "symbol": "TKT-216", "teleport": "TKT-217",
    "animal_shapes": "TKT-218", "clone": "TKT-219", "control_weather": "TKT-220",
    "demiplane": "TKT-221",
    "astral_projection": "TKT-222", "gate": "TKT-223", "imprisonment": "TKT-224",
    "shapechange": "TKT-225", "true_polymorph": "TKT-226",
}

#: Always-prepared grants of level 4-6 spells printed in the PDF subclass tables:
#: (class, subclass, class level) -> spells. PDF pages: Life Domain Spells p.40,
#: Circle of the Land Spells p.46 (land type is part of the subclass key), Oath
#: of Devotion Spells p.56, Draconic Spells p.70, Fiend Spells p.76, Warlock
#: Contact Patron p.76, rules/SRD_CC_v5.2.pdf.
PDF_GRANTS: dict[tuple[str, str, int], tuple[str, ...]] = {
    ("cleric", "life_domain", 7): ("aura_of_life", "death_ward"),
    ("cleric", "life_domain", 9): ("greater_restoration", "mass_cure_wounds"),
    ("druid", "circle_of_the_land:arid", 7): ("blight",),
    ("druid", "circle_of_the_land:arid", 9): ("wall_of_stone",),
    ("druid", "circle_of_the_land:polar", 7): ("ice_storm",),
    ("druid", "circle_of_the_land:polar", 9): ("cone_of_cold",),
    ("druid", "circle_of_the_land:temperate", 7): ("freedom_of_movement",),
    ("druid", "circle_of_the_land:temperate", 9): ("tree_stride",),
    ("druid", "circle_of_the_land:tropical", 7): ("polymorph",),
    ("druid", "circle_of_the_land:tropical", 9): ("insect_plague",),
    ("paladin", "oath_of_devotion", 13): ("freedom_of_movement", "guardian_of_faith"),
    ("paladin", "oath_of_devotion", 17): ("commune", "flame_strike"),
    ("sorcerer", "draconic_sorcery", 7): ("arcane_eye", "charm_monster"),
    ("sorcerer", "draconic_sorcery", 9): ("legend_lore", "summon_dragon"),
    ("warlock", "fiend_patron", 7): ("fire_shield", "wall_of_fire"),
    ("warlock", "fiend_patron", 9): ("geas", "insect_plague"),
    ("warlock", "contact_patron", 9): ("contact_other_plane",),
    ("bard", "words_of_creation", 20): ("power_word_heal", "power_word_kill"),
}

#: Highest supported character level (Tier 4 advancement: levels 1-20).
SUPPORTED_LEVEL_CAP = 20
FULL_CASTERS = ("bard", "cleric", "druid", "sorcerer", "wizard")
HALF_CASTERS = ("paladin", "ranger")
#: Class level at which each spell level first becomes selectable through
#: slots (Features tables, rules/SRD_CC_v5.2.pdf). Warlock levels 6-9 are
#: reachable only through Mystic Arcanum (pp. 74-76).
SLOT_UNLOCK_LEVEL = {4: 7, 5: 9, 6: 11, 7: 13, 8: 15, 9: 17}
HALF_CASTER_SLOT_UNLOCK_LEVEL = {4: 13, 5: 17}
MYSTIC_ARCANUM_LEVEL = 11
MYSTIC_ARCANUM_LEVELS = {6: 11, 7: 13, 8: 15, 9: 17}


# ---------------------------------------------------------------------------
# Loading
# ---------------------------------------------------------------------------


def load_facts(path: Path = FACTS_PATH) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def load_rows(rows_dir: Path = ROWS_DIR) -> dict[str, dict[str, Any]]:
    rows: dict[str, dict[str, Any]] = {}
    for path in sorted(rows_dir.glob("*.json")):
        row = json.loads(path.read_text(encoding="utf-8"))
        if row.get("id") != path.stem:
            raise ValueError(f"{path.name}: row id {row.get('id')!r} must equal the file name")
        rows[path.stem] = row
    return rows


def write_row(row: dict[str, Any], rows_dir: Path = ROWS_DIR) -> Path:
    rows_dir.mkdir(parents=True, exist_ok=True)
    path = rows_dir / f"{row['id']}.json"
    path.write_text(json.dumps(row, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


def merged_view(facts: dict[str, Any], rows: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    """One record per spell with the PDF facts and the maintained row side by side."""
    out = []
    for sid, fact in facts["spells"].items():
        row = rows.get(sid, {})
        out.append({"id": sid, **fact, **{f"row_{k}": v for k, v in row.items() if k != "id"}})
    return out


# ---------------------------------------------------------------------------
# Structural validation (facts + rows only)
# ---------------------------------------------------------------------------


def _citation_ok(text: str) -> bool:
    return PDF_NAME in text


def validate_facts(facts: dict[str, Any]) -> list[str]:
    problems: list[str] = []
    spells = facts["spells"]
    counts = Counter(s["level"] for s in spells.values())
    for level, expected in EXPECTED_COUNTS.items():
        if counts.get(level, 0) != expected:
            problems.append(f"facts: level {level} has {counts.get(level, 0)} spells, expected {expected}")
    for sid, fact in spells.items():
        if fact["level"] not in LEVELS:
            problems.append(f"facts: {sid} has level {fact['level']} outside 4-9")
        if not fact["classes"]:
            problems.append(f"facts: {sid} has no class")
    for sid in GAP_OWNERS:
        if sid not in spells:
            problems.append(f"GAP_OWNERS lists {sid}, which is not in the PDF")
    if len(set(GAP_OWNERS.values())) != len(GAP_OWNERS):
        problems.append("GAP_OWNERS maps two spells to one ticket")
    return problems


def _expected_grants(facts: dict[str, Any]) -> dict[str, set[str]]:
    expected: dict[str, set[str]] = {}
    for (kit, sub, level), ids in PDF_GRANTS.items():
        for sid in ids:
            expected.setdefault(sid, set()).add(f"{kit}/{sub}@{level}")
    for sid, fact in facts["spells"].items():
        arcanum_lvl = MYSTIC_ARCANUM_LEVELS.get(fact["level"])
        if arcanum_lvl is not None and "warlock" in fact["classes"]:
            expected.setdefault(sid, set()).add(f"warlock/mystic_arcanum@{arcanum_lvl}")
    return expected


def _validate_context(where: str, name: str, ctx: dict[str, Any]) -> list[str]:
    problems: list[str] = []
    status = ctx.get("status")
    if status not in CONTEXT_STATUSES:
        return [f"{where}: {name} status {status!r} not in {CONTEXT_STATUSES}"]
    if status == "supported" and not ctx.get("resolver"):
        problems.append(f"{where}: {name} is supported but names no resolver")
    if status in {"restricted", "not_applicable"} and not ctx.get("reason"):
        problems.append(f"{where}: {name} {status} needs a reason")
    if status == "restricted" and not _citation_ok(ctx.get("srd", "")):
        problems.append(f"{where}: {name} restricted needs an SRD citation naming {PDF_NAME}")
    if status == "gap" and ctx.get("resolver"):
        problems.append(f"{where}: {name} is a gap but lists a resolver")
    return problems


def validate_structure(facts: dict[str, Any], rows: dict[str, dict[str, Any]]) -> list[str]:
    """Row set equals the PDF set; every row obeys the schema and status rules."""
    problems = validate_facts(facts)
    spells = facts["spells"]
    for sid in sorted(set(spells) - set(rows)):
        problems.append(f"{sid}: missing matrix row (PDF level {spells[sid]['level']})")
    for sid in sorted(set(rows) - set(spells)):
        problems.append(f"{sid}: row has no PDF spell (unknown ID)")
    expected_grants = _expected_grants(facts)
    for sid in sorted(set(rows) & set(spells)):
        row, fact = rows[sid], spells[sid]
        if row.get("id") != sid:
            problems.append(f"{sid}: row id {row.get('id')!r} differs from key")
        if "level" in row and row["level"] != fact["level"]:
            problems.append(f"{sid}: row level {row['level']} but PDF level is {fact['level']}")
        status = row.get("status")
        if status not in ROW_STATUSES:
            problems.append(f"{sid}: status {status!r} not in {ROW_STATUSES}")
            continue
        owner = row.get("owner", "")
        if not re.fullmatch(r"TKT-\d+", owner):
            problems.append(f"{sid}: owner must be a TKT-n key, got {owner!r}")
        implementation = GAP_OWNERS.get(sid)
        if implementation and owner != implementation:
            problems.append(f"{sid}: owner {owner} but its implementation ticket is {implementation}")
        if not implementation and owner not in set(CLOSEOUT_OWNER.values()):
            problems.append(f"{sid}: baseline spell must be owned by a closeout ticket, got {owner}")
        if row.get("closeout") != CLOSEOUT_OWNER[fact["level"]]:
            problems.append(f"{sid}: closeout must be {CLOSEOUT_OWNER[fact['level']]}")
        contexts = row.get("contexts", {})
        if set(contexts) != set(CONTEXTS):
            problems.append(f"{sid}: contexts must be exactly {CONTEXTS}")
            continue
        for name in CONTEXTS:
            problems.extend(_validate_context(sid, name, contexts[name]))
        statuses = {contexts[n].get("status") for n in CONTEXTS}
        deviations = row.get("known_deviations", [])
        for dev in deviations:
            if not re.fullmatch(r"TKT-\d+", dev.get("owner", "")) or not dev.get("summary") or not dev.get("kind"):
                problems.append(f"{sid}: known deviation needs kind, summary and TKT owner: {dev}")
        evidence = row.get("evidence", {})
        if status == "gap":
            if statuses != {"gap"}:
                problems.append(f"{sid}: gap row must have every context 'gap'")
            if evidence.get("pytest"):
                problems.append(f"{sid}: gap row cannot cite passing tests; mark it implemented first")
            if row.get("access", {}).get("selectable"):
                problems.append(f"{sid}: gap row cannot be selectable")
            if sid not in GAP_OWNERS:
                problems.append(f"{sid}: only the 49 baseline omissions may be gap rows")
        elif status == "implemented":
            if "gap" in statuses:
                problems.append(f"{sid}: implemented row has a gap context")
            if deviations:
                problems.append(f"{sid}: implemented row cannot carry known deviations")
            if not evidence.get("pytest"):
                problems.append(f"{sid}: implemented row needs pytest evidence")
            if not row.get("access", {}).get("selectable"):
                problems.append(f"{sid}: implemented row must be selectable")
        elif "gap" not in statuses and not deviations:
            problems.append(f"{sid}: partial row needs a gap context or a known deviation")
        persistence = row.get("persistence", {}).get("kind")
        if persistence not in PERSISTENCE_KINDS:
            problems.append(f"{sid}: persistence kind {persistence!r} not in {PERSISTENCE_KINDS}")
        if status != "gap" and persistence == "gap":
            problems.append(f"{sid}: non-gap row has persistence gap")
        adaptation = row.get("adaptation", {})
        kind = adaptation.get("kind")
        if kind not in ADAPTATION_KINDS:
            problems.append(f"{sid}: adaptation kind {kind!r} not in {ADAPTATION_KINDS}")
        if kind != "none" and not adaptation.get("topics"):
            problems.append(f"{sid}: adaptation {kind} must list topics")
        for topic in adaptation.get("topics", []):
            if topic not in ADAPTATION_TOPICS:
                problems.append(f"{sid}: unknown adaptation topic {topic!r}")
        if kind in {"decided", "precedent"} and not adaptation.get("source"):
            problems.append(f"{sid}: adaptation {kind} must cite its source")
        for grant in row.get("grants", []):
            if not re.fullmatch(r"[a-z_]+/[a-z_:]+@\d+", grant):
                problems.append(f"{sid}: malformed grant {grant!r}")
        have = set(row.get("grants", []))
        want = expected_grants.get(sid, set())
        if have != want:
            problems.append(f"{sid}: grants {sorted(have)} differ from the PDF tables {sorted(want)}")
    return problems


# ---------------------------------------------------------------------------
# Engine comparison
# ---------------------------------------------------------------------------


@dataclass
class EngineView:
    """What the running engine currently exposes for spell access and casting."""

    spell_lists: dict[str, dict[str, Any]]
    abilities: dict[str, Any]
    duplicate_spell_list_keys: list[str] = field(default_factory=list)
    icon_exists: Callable[[str], bool] = lambda _icon: True
    ref_exists: Callable[[str], bool] = lambda _ref: True
    eligible: Callable[[str, int], list[str]] = lambda _kit, _level: []
    mystic_pool: tuple[str, ...] = ()
    #: {(class, subclass-or-feature, class level, spell id)} the engine always-prepares.
    engine_grants: set[tuple[str, str, int, str]] = field(default_factory=set)
    module_specs: dict[str, Any] = field(default_factory=dict)
    module_lists: dict[str, dict[str, Any]] = field(default_factory=dict)


def _expected_min_level(kit: str, spell_level: int) -> int | None:
    """Lowest class level the spell is selectable at through slots, or None."""
    if kit in FULL_CASTERS:
        return SLOT_UNLOCK_LEVEL[spell_level]
    if kit == "warlock":
        return SLOT_UNLOCK_LEVEL[spell_level] if spell_level <= 5 else None
    if kit in HALF_CASTERS:
        return HALF_CASTER_SLOT_UNLOCK_LEVEL.get(spell_level)
    return None


def _validate_catalog(facts: dict[str, Any], engine: EngineView) -> list[str]:
    problems: list[str] = []
    spells = facts["spells"]
    for dup in engine.duplicate_spell_list_keys:
        problems.append(f"spell_lists.json: duplicate key {dup}")
    for sid, entry in engine.spell_lists.items():
        fact = spells.get(sid)
        if fact is None:
            if entry["level"] in LEVELS:
                problems.append(f"spell_lists.json: {sid} is level {entry['level']} but is not in the PDF lists")
            continue
        if entry["level"] != fact["level"]:
            problems.append(f"spell_lists.json: {sid} level {entry['level']} but PDF level {fact['level']}")
        if sorted(entry["classes"]) != fact["classes"]:
            problems.append(f"spell_lists.json: {sid} classes {sorted(entry['classes'])} but PDF {fact['classes']}")
        if entry["school"] != fact["school"]:
            problems.append(f"spell_lists.json: {sid} school {entry['school']} but PDF {fact['school']}")
    for sid, entry in engine.module_lists.items():
        fact = spells.get(sid)
        if fact is None:
            problems.append(f"c5_l4_l6_spells.L4_L6_SPELL_LISTS: {sid} is not in the PDF")
        elif entry["level"] != fact["level"] or sorted(entry["classes"]) != fact["classes"]:
            problems.append(f"c5_l4_l6_spells.L4_L6_SPELL_LISTS: {sid} differs from the PDF")
    for sid, spec in engine.module_specs.items():
        fact = spells.get(sid)
        if fact is None:
            problems.append(f"c5_l4_l6_spells.L4_L6_SPELL_SPECS: {sid} is not in the PDF")
        elif spec.level != fact["level"] or spec.srd_page != fact["page"]:
            problems.append(
                f"c5_l4_l6_spells.L4_L6_SPELL_SPECS: {sid} level/page {spec.level}/{spec.srd_page} "
                f"but PDF {fact['level']}/{fact['page']}"
            )
    return problems


def _validate_row_against_engine(sid: str, row: dict[str, Any], fact: dict[str, Any], engine: EngineView) -> list[str]:
    problems: list[str] = []
    in_lists = sid in engine.spell_lists
    ability = engine.abilities.get(sid)
    if row["status"] == "gap":
        if in_lists:
            problems.append(f"{sid}: gap row but spell_lists.json already lists it (placeholder enabled)")
        if ability is not None:
            problems.append(f"{sid}: gap row but ABILITIES already registers it (placeholder enabled)")
        return problems
    if not in_lists:
        problems.append(f"{sid}: {row['status']} row but spell_lists.json lacks it")
    if ability is None:
        return [*problems, f"{sid}: {row['status']} row but ABILITIES lacks it"]
    if ability.slot_level != fact["level"]:
        problems.append(f"{sid}: ability slot_level {ability.slot_level} but PDF level {fact['level']}")
    icon = ability.icon or sid
    row_asset = row["presentation"].get("asset")
    if row_asset is not None:
        if not engine.icon_exists(icon):
            problems.append(f"{sid}: dedicated HUD icon {icon} is missing")
        elif row["presentation"].get("icon") != icon:
            problems.append(f"{sid}: row icon {row['presentation'].get('icon')!r} but ability icon {icon!r}")
    elif row["presentation"].get("icon") != icon:
        problems.append(f"{sid}: row icon {row['presentation'].get('icon')!r} but ability icon {icon!r}")
    combat = row["contexts"]["combat"]
    disabled = bool(getattr(ability, "disabled_reason", None))
    deviation_kinds = {d.get("kind", "") for d in row.get("known_deviations", [])}
    if combat["status"] == "supported":
        if disabled:
            problems.append(f"{sid}: combat supported but the ability is disabled ({ability.disabled_reason})")
        if fact["casting_time"] not in COMBAT_CASTING and "casting_time" not in deviation_kinds:
            problems.append(
                f"{sid}: PDF casting time is {fact['casting_time']} yet combat is 'supported' "
                "without a casting_time known deviation"
            )
    if combat["status"] == "restricted" and not disabled:
        problems.append(f"{sid}: combat restricted but the ability is not disabled with a reason")
    for name in CONTEXTS:
        ctx = row["contexts"][name]
        if ctx["status"] == "supported":
            missing = [ref for ref in ctx["resolver"] if not engine.ref_exists(ref)]
            if missing:
                problems.append(f"{sid}: {name} resolver not found (stub): {missing}")
    if not {row["contexts"][n]["status"] for n in CONTEXTS} & {"supported", "restricted"}:
        problems.append(f"{sid}: registered in ABILITIES but no supported or restricted context (stub)")
    restricted_kits = {kit for r in row["access"].get("restrictions", []) for kit in r["classes"]}
    for kit in fact["classes"]:
        expected = _expected_min_level(kit, fact["level"])
        minimum = next(
            (lvl for lvl in range(1, SUPPORTED_LEVEL_CAP + 1) if sid in engine.eligible(kit, lvl)), None
        )
        if expected is None:
            if kit not in restricted_kits:
                problems.append(f"{sid}: {kit} has no slot route but the row records no restriction")
            if minimum is not None:
                problems.append(f"{sid}: {kit} is selectable at {minimum} but the PDF tables give no slot route")
        elif minimum != expected:
            problems.append(f"{sid}: {kit} selectable from class level {minimum}, PDF slot tables say {expected}")
    if fact["level"] in MYSTIC_ARCANUM_LEVELS and "warlock" in fact["classes"] and sid not in engine.mystic_pool:
        problems.append(f"{sid}: Warlock level {fact['level']} spell missing from the Mystic Arcanum pool (pp. 74-76)")
    return problems


def validate_engine(facts: dict[str, Any], rows: dict[str, dict[str, Any]], engine: EngineView) -> list[str]:
    spells = facts["spells"]
    problems = _validate_catalog(facts, engine)
    for sid in sorted(set(rows) & set(spells)):
        problems.extend(_validate_row_against_engine(sid, rows[sid], spells[sid], engine))
    for sid in engine.mystic_pool:
        fact = spells.get(sid)
        if fact is None or fact["level"] not in MYSTIC_ARCANUM_LEVELS or "warlock" not in fact["classes"]:
            problems.append(f"Mystic Arcanum pool lists {sid}, which is not a Warlock level 6-9 spell in the PDF")
    pdf_pairs = {(kit, sub, lvl, sid) for (kit, sub, lvl), ids in PDF_GRANTS.items() for sid in ids}
    for kit, sub, lvl, sid in sorted(pdf_pairs - engine.engine_grants):
        covered = any(
            d.get("kind") == "grant" and d.get("grant") == f"{kit}/{sub}@{lvl}"
            for d in rows.get(sid, {}).get("known_deviations", [])
        )
        if not covered:
            problems.append(f"{sid}: PDF grants it to {kit}/{sub}@{lvl} but the engine does not (no known deviation)")
    for kit, sub, lvl, sid in sorted(engine.engine_grants - pdf_pairs):
        problems.append(f"{sid}: engine grants it to {kit}/{sub}@{lvl} but no PDF table does")
    return problems


def validate_test_refs(rows: dict[str, dict[str, Any]], tests_dir: Path | None = None) -> list[str]:
    """Every cited pytest reference must name a real function in a real file."""
    import ast

    tests_dir = tests_dir or (BACKEND_DIR / "tests")
    cache: dict[Path, set[str]] = {}
    problems = []
    for sid, row in rows.items():
        for ref in row.get("evidence", {}).get("pytest", []):
            match = re.fullmatch(r"tests/(test_\w+\.py)::(\w+)", ref)
            if not match:
                problems.append(f"{sid}: malformed pytest reference {ref!r} (use tests/<file>.py::<function>)")
                continue
            path = tests_dir / match.group(1)
            if not path.is_file():
                problems.append(f"{sid}: {ref}: test file not found")
                continue
            if path not in cache:
                tree = ast.parse(path.read_text(encoding="utf-8"))
                cache[path] = {
                    node.name for node in ast.walk(tree)
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                }
            if match.group(2) not in cache[path]:
                problems.append(f"{sid}: {ref}: no such test function")
    return problems


# ---------------------------------------------------------------------------
# Completion gate (TKT-114 / TKT-115 / TKT-116)
# ---------------------------------------------------------------------------


def requested_levels(extra: str | None = None) -> tuple[int, ...]:
    raw = extra if extra is not None else os.environ.get("SPELL_MATRIX_REQUIRE_ZERO_GAPS", "")
    levels = set(ZERO_GAP_ENFORCED_LEVELS)
    for part in (p.strip().lower() for p in raw.split(",") if p.strip()):
        levels.update(LEVELS if part == "all" else {int(part)})
    return tuple(sorted(levels))


def require_zero_gaps(facts: dict[str, Any], rows: dict[str, dict[str, Any]], levels: Iterable[int]) -> list[str]:
    """Completion gate: no gap, partial, deviation or missing evidence at these levels."""
    wanted = set(levels)
    problems: list[str] = []
    for sid, fact in facts["spells"].items():
        if fact["level"] not in wanted:
            continue
        row = rows.get(sid)
        if row is None:
            problems.append(f"{sid}: no row")
            continue
        if row["status"] != "implemented":
            problems.append(f"{sid}: status is {row['status']}")
        for name in CONTEXTS:
            if row["contexts"][name]["status"] == "gap":
                problems.append(f"{sid}: {name} context is still a gap")
        if row.get("known_deviations"):
            problems.append(f"{sid}: known deviations remain")
        if row.get("adaptation", {}).get("kind") == "needs_decision":
            problems.append(f"{sid}: adaptation still needs a decision")
        for key in ("pytest", "reload", "playwright"):
            if not row.get("evidence", {}).get(key):
                problems.append(f"{sid}: evidence.{key} is empty")
        if not row.get("presentation", {}).get("asset"):
            problems.append(f"{sid}: presentation.asset is missing")
        if row.get("persistence", {}).get("kind") == "gap":
            problems.append(f"{sid}: persistence is a gap")
    return problems


def summary(facts: dict[str, Any], rows: dict[str, dict[str, Any]]) -> dict[int, dict[str, int]]:
    out: dict[int, Counter[str]] = {lvl: Counter() for lvl in LEVELS}
    for sid, fact in facts["spells"].items():
        out[fact["level"]][rows[sid]["status"] if sid in rows else "missing"] += 1
    return {lvl: dict(counter) for lvl, counter in out.items()}


# ---------------------------------------------------------------------------
# Live engine view
# ---------------------------------------------------------------------------


def _resolve_ref(ref: str) -> bool:
    """`registry:<entry name>` or `attr:<module>:<Qualified.name>`."""
    kind, _, rest = ref.partition(":")
    if kind == "registry":
        import game_ability_dispatch as gd

        return any(
            reg.get(rest) is not None for reg in (gd.DEFAULT_ABILITY_REGISTRY, gd.DEFAULT_AREA_REGISTRY)
        )
    if kind == "attr":
        module_name, _, qual = rest.partition(":")
        target: Any = importlib.import_module(module_name)
        for part in qual.split("."):
            target = getattr(target, part, None)
            if target is None:
                return False
        return True
    return False


def _duplicate_keys(path: Path) -> list[str]:
    dupes: list[str] = []

    def hook(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        seen: dict[str, Any] = {}
        for key, value in pairs:
            if key in seen:
                dupes.append(key)
            seen[key] = value
        return seen

    json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=hook)
    return dupes


def live_engine() -> EngineView:
    from srd import spell_access
    from srd.abilities import ABILITIES
    from srd.c5_l4_l6_spells import L4_L6_SPELL_LISTS, L4_L6_SPELL_SPECS, L4_L6_SUBCLASS_GRANTS
    from srd.c5_warlock import FIEND_SPELLS_L7, FIEND_SPELLS_L9, MYSTIC_ARCANUM_POOLS
    from srd.spells_l7_l9.catalog import L7_L9_SPELL_LISTS, L7_L9_SPELL_SPECS

    scope = set(load_facts()["spells"])
    grants: set[tuple[str, str, int, str]] = set()
    kit_of = {"life_domain": "cleric", "draconic_sorcery": "sorcerer", "oath_of_devotion": "paladin"}
    for sub, table in L4_L6_SUBCLASS_GRANTS.items():
        for key, ids in table.items():
            for sid in ids:
                if isinstance(key, tuple):
                    grants.add(("druid", f"circle_of_the_land:{key[0]}", key[1], sid))
                else:
                    grants.add((kit_of[sub], sub, key, sid))
    for level, ids in ((7, FIEND_SPELLS_L7), (9, FIEND_SPELLS_L9)):
        grants.update(("warlock", "fiend_patron", level, sid) for sid in ids)
    # Contact Patron: always prepared at Warlock level 9 (srd.c5_warlock.warlock_always_prepared).
    grants.add(("warlock", "contact_patron", 9, "contact_other_plane"))
    # Bard Level 20 Words of Creation (p. 33): always prepares Power Word Heal and Power Word Kill.
    grants.add(("bard", "words_of_creation", 20, "power_word_heal"))
    grants.add(("bard", "words_of_creation", 20, "power_word_kill"))
    icons = REPO_DIR / "assets" / "sprites" / "abilities" / "icons"
    mystic_all = tuple(sid for rank in (6, 7, 8, 9) for sid in MYSTIC_ARCANUM_POOLS.get(rank, ()))
    return EngineView(
        spell_lists=spell_access.SPELLS,
        abilities=ABILITIES,
        duplicate_spell_list_keys=_duplicate_keys(Path(spell_access.__file__).with_name("spell_lists.json")),
        icon_exists=lambda icon: (icons / f"{icon}.png").is_file(),
        ref_exists=_resolve_ref,
        eligible=spell_access.eligible,
        mystic_pool=mystic_all,
        engine_grants={g for g in grants if g[3] in scope},
        module_specs={**L4_L6_SPELL_SPECS, **L7_L9_SPELL_SPECS},
        module_lists={**L4_L6_SPELL_LISTS, **L7_L9_SPELL_LISTS},
    )


def main(argv: list[str]) -> int:
    facts, rows = load_facts(), load_rows()
    problems = validate_structure(facts, rows) + validate_engine(facts, rows, live_engine())
    problems += validate_test_refs(rows)
    for lvl, counts in summary(facts, rows).items():
        print(f"level {lvl}: {counts}")
    if "--table" in argv:
        for rec in merged_view(facts, rows):
            print(
                f"{rec['level']} {rec['id']:28} p{rec['page']:<4} {rec.get('row_status', '?'):11} "
                f"{rec.get('row_owner', '?'):8} {','.join(rec['classes'])}"
            )
    levels = requested_levels("all" if "--require-zero-gaps" in argv else None)
    if levels:
        problems += require_zero_gaps(facts, rows, levels)
    for problem in problems:
        print("PROBLEM:", problem)
    return 1 if problems else 0
