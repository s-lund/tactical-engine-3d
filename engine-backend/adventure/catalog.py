"""Registered playable scenarios and W2 metadata-based package diagnostics.

Backend owns titles, summaries, validation, and version/capability diagnostics.
Every playable standalone load runs through `load_validated_ir` (W1 strict schema,
W2 semantic/reference/lock/consumed-key/solvability checks, reward review, pinned
SRD 5.2 rules, and capability audit).
"""

from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from adventure.ir import AdventureIR
from adventure.loader import (
    PINNED_RULES_PDF,
    PINNED_RULESET,
    SUPPORTED_IR_VERSIONS,
    collect_srd_refs_from_ir,
    load_ir,
    load_validated_ir,
    validate_playable_ir,
)
from models import ScenarioView

FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"


@dataclass(frozen=True)
class AdventurePackageSpec:
    scenario_id: str
    path: Path
    fallback_summary: str = ""
    aliases: tuple[str, ...] = ()


STANDALONE_PACKAGES: dict[str, AdventurePackageSpec] = {
    "drowned_mill": AdventurePackageSpec(
        scenario_id="drowned_mill",
        path=FIXTURES_DIR / "drowned_mill.yaml",
        fallback_summary="A flooded mill, a trapped scavenger, and something in the wheel pit.",
        aliases=("drowned_mill",),
    ),
    "hollowbeck": AdventurePackageSpec(
        scenario_id="hollowbeck",
        path=FIXTURES_DIR / "hollowbeck.yaml",
        fallback_summary="A village hub, missing people, and a mine that is not on the map until you earn it.",
        aliases=("hollowbeck", "hollowbeck_digging"),
    ),
}

ADVENTURE_FILES: dict[str, Path] = {
    key: spec.path for key, spec in STANDALONE_PACKAGES.items()
}

SANDBOX_SCENARIO_ROW: dict[str, object] = {
    "id": "sandbox",
    "title": "Combat sandbox",
    "kind": "sandbox",
    "summary": "Goblin warband on a 15×15 grid. Training, not a campaign.",
    "playable": True,
}

# Retained for backward compatibility; standalone titles/summaries derive from metadata.
SCENARIO_ROWS: tuple[dict[str, object], ...] = (
    SANDBOX_SCENARIO_ROW,
    {
        "id": "drowned_mill",
        "title": "The Drowned Mill of Ashgate",
        "kind": "adventure",
        "summary": STANDALONE_PACKAGES["drowned_mill"].fallback_summary,
        "playable": True,
    },
    {
        "id": "hollowbeck",
        "title": "The Hollowbeck Digging",
        "kind": "adventure",
        "summary": STANDALONE_PACKAGES["hollowbeck"].fallback_summary,
        "playable": True,
    },
)


class AdventurePackageDiagnostic(BaseModel):
    scenario_id: str
    adventure_id: str | None = None
    title: str
    summary: str = ""
    path: str
    sha256: str | None = None
    ir_version: int | None = None
    supported_ir_versions: list[int] = Field(default_factory=lambda: sorted(SUPPORTED_IR_VERSIONS))
    ruleset: str = PINNED_RULESET
    pinned_rules_pdf: str = PINNED_RULES_PDF
    level_band: list[int] = Field(default_factory=list)
    playable: bool = False
    errors: list[str] = Field(default_factory=list)
    supported_ops: int = 0
    stored_only_ops: int = 0
    unsupported_ops: int = 0
    stored_only: list[dict[str, Any]] = Field(default_factory=list)
    unsupported: list[dict[str, Any]] = Field(default_factory=list)


def _file_sha256(path: Path) -> str | None:
    if not path.is_file():
        return None
    normalized = path.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(normalized).hexdigest()


def inspect_package(
    spec: AdventurePackageSpec,
    *,
    text_root: Path | None = None,
) -> AdventurePackageDiagnostic:
    """Inspect a standalone package and report version, ruleset, validation, and capability status."""
    digest = _file_sha256(spec.path)
    title = spec.scenario_id.replace("_", " ").title()
    if digest is None:
        return AdventurePackageDiagnostic(
            scenario_id=spec.scenario_id,
            title=title,
            summary=spec.fallback_summary,
            path=str(spec.path),
            playable=False,
            errors=[f"Package file not found: {spec.path}"],
        )
    try:
        ir = load_ir(spec.path, text_root=text_root)
    except Exception as exc:  # noqa: BLE001
        return AdventurePackageDiagnostic(
            scenario_id=spec.scenario_id,
            title=title,
            summary=spec.fallback_summary,
            path=str(spec.path),
            sha256=digest,
            playable=False,
            errors=[f"Schema/text load failed: {exc}"],
        )

    summary = (
        ir.adventure.summary.strip()
        or spec.fallback_summary
        or (ir.quests[0].hook.strip() if ir.quests else "")
    )
    errors: list[str] = []
    supported_ops = 0
    stored_only_ops = 0
    unsupported_ops = 0
    stored_only: list[dict[str, Any]] = []
    unsupported: list[dict[str, Any]] = []

    from adventure.ir_contract import audit_executable_contract

    try:
        report = validate_playable_ir(ir, require_supported=True)
    except Exception as exc:  # noqa: BLE001
        errors.append(str(exc))
        try:
            report = audit_executable_contract(ir)
        except Exception:  # noqa: BLE001
            report = None

    if report is not None:
        counts = report.summary()
        supported_ops = counts["supported"]
        stored_only_ops = counts["stored_only"]
        unsupported_ops = counts["unsupported"]
        stored_only = [row.model_dump() for row in report.stored_only]
        unsupported = [row.model_dump() for row in report.unsupported]

    return AdventurePackageDiagnostic(
        scenario_id=spec.scenario_id,
        adventure_id=ir.adventure.id,
        title=ir.adventure.title,
        summary=summary,
        path=str(spec.path),
        sha256=digest,
        ir_version=ir.adventure.ir_version,
        ruleset=ir.adventure.ruleset or PINNED_RULESET,
        level_band=list(ir.adventure.level_band),
        playable=not errors,
        errors=errors,
        supported_ops=supported_ops,
        stored_only_ops=stored_only_ops,
        unsupported_ops=unsupported_ops,
        stored_only=stored_only,
        unsupported=unsupported,
    )


def inspect_registered_adventures(
    *,
    text_root: Path | None = None,
) -> list[AdventurePackageDiagnostic]:
    """Return metadata, version, ruleset, and W1/W2 validation diagnostics for all standalone packages."""
    return [inspect_package(spec, text_root=text_root) for spec in STANDALONE_PACKAGES.values()]


def register_adventure(
    scenario_id: str,
    path: Path,
    *,
    fallback_summary: str = "",
    aliases: tuple[str, ...] = (),
    text_root: Path | None = None,
) -> AdventurePackageDiagnostic:
    """Validate and register a standalone adventure package from its metadata."""
    spec = AdventurePackageSpec(
        scenario_id=scenario_id,
        path=path,
        fallback_summary=fallback_summary,
        aliases=aliases or (scenario_id,),
    )
    diag = inspect_package(spec, text_root=text_root)
    if not diag.playable:
        raise ValueError(f"Cannot register {scenario_id}: {'; '.join(diag.errors)}")
    STANDALONE_PACKAGES[scenario_id] = spec
    ADVENTURE_FILES[scenario_id] = path
    return diag


def unregister_adventure(scenario_id: str) -> None:
    """Remove a dynamically registered standalone adventure package."""
    STANDALONE_PACKAGES.pop(scenario_id, None)
    ADVENTURE_FILES.pop(scenario_id, None)


def list_adventures() -> list[ScenarioView]:
    from campaign_packages import SCENARIO_ID, package

    scenarios: list[ScenarioView] = [ScenarioView.model_validate(SANDBOX_SCENARIO_ROW)]
    for diag in inspect_registered_adventures():
        scenarios.append(
            ScenarioView(
                id=diag.scenario_id,
                title=diag.title,
                kind="adventure",
                summary=diag.summary,
                playable=diag.playable,
            )
        )
    ir, catalog, _, _ = package()
    texts = {row.id: row.text for row in catalog.assets}
    scenarios.append(
        ScenarioView(
            id=SCENARIO_ID,
            title=texts[ir.title.text_id],
            kind="adventure",
            summary="A separate Blackmarsh expedition: survey the Lanis lighthouse, report to the temple, then explore beneath Castle Blackmarsh if recommended.",
            playable=True,
        )
    )
    return scenarios


def normalize_adventure(adventure: str | None) -> str | None:
    """Accept registered standalone IDs plus doubled-equals / case / hyphen aliases."""
    if adventure is None:
        return None
    cleaned = adventure.strip().lstrip("=").lower().replace("-", "_")
    if not cleaned:
        return None
    if cleaned in STANDALONE_PACKAGES:
        return cleaned
    for key, spec in STANDALONE_PACKAGES.items():
        if cleaned in spec.aliases or any(alias in cleaned for alias in spec.aliases):
            return key
    return cleaned


def collect_srd_refs(ir: AdventureIR) -> list[str]:
    return collect_srd_refs_from_ir(ir)


def load_adventure(adventure_id: str) -> AdventureIR:
    """Load and strictly validate a registered playable standalone adventure."""
    path = ADVENTURE_FILES.get(adventure_id)
    if path is None:
        raise KeyError(adventure_id)
    return load_validated_ir(path)
