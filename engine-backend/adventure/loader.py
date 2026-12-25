from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from adventure.candidate import Candidate
    from adventure.ir_contract import ExecutableContractReport

from adventure.ir import AdventureIR
from adventure.text_assets import TEXT_ROOT, read_yaml, resolve_text_assets

FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"
DROWNED_MILL_PATH = FIXTURES_DIR / "drowned_mill.yaml"
HOLLOWBECK_PATH = FIXTURES_DIR / "hollowbeck.yaml"

REPO_ROOT = Path(__file__).resolve().parents[2]
PINNED_RULESET = "srd_5_2"
PINNED_RULES_PDF = "rules/SRD_CC_v5.2.pdf"
SUPPORTED_IR_VERSIONS: frozenset[int] = frozenset({1})


class AdventureLoadError(ValueError):
    """Raised when an AdventureIR fails W2 semantic, ruleset, reward, or capability admission."""


def load_ir(path: Path, *, text_root: Path | None = None) -> AdventureIR:
    payload = read_yaml(path)
    if not isinstance(payload, dict):
        raise ValueError(f"Adventure IR must be a mapping: {path}")
    if "format" in payload or "schema_version" in payload:
        raise ValueError("Versioned candidate packages are authoring-only; use load_candidate. "
                         "No candidate runtime consumer is enabled.")
    root = text_root if text_root is not None else TEXT_ROOT
    return AdventureIR.model_validate(resolve_text_assets(payload, root))


def collect_srd_refs_from_ir(ir: AdventureIR) -> list[str]:
    names: list[str] = []
    for encounter in ir.encounters:
        for combatant in encounter.combatants:
            if combatant.srd_ref:
                names.append(combatant.srd_ref)
    for actor in ir.actors:
        if actor.srd_ref:
            names.append(actor.srd_ref)
    for item in ir.items:
        if item.srd_ref:
            names.append(item.srd_ref)
    return names


def verify_pinned_rules(ir: AdventureIR) -> None:
    """Enforce the pinned SRD 5.2 ruleset and canonical PDF pin."""
    if ir.adventure.ruleset is not None and ir.adventure.ruleset != PINNED_RULESET:
        raise AdventureLoadError(
            f"{ir.adventure.id}: unsupported ruleset {ir.adventure.ruleset!r}; "
            f"engine pins {PINNED_RULESET!r} ({PINNED_RULES_PDF})"
        )
    readme = REPO_ROOT / "rules" / "README.md"
    if readme.is_file():
        text = readme.read_text(encoding="utf-8")
        if "SRD_CC_v5.2.pdf" not in text:
            raise AdventureLoadError(
                f"Canonical rules pin mismatch in rules/README.md (expected {PINNED_RULES_PDF})"
            )
    srd_refs = collect_srd_refs_from_ir(ir)
    if srd_refs:
        from adventure.srd_ref import UnresolvedSrdRef, resolve_creature, resolve_item
        for name in srd_refs:
            try:
                resolve_creature(name)
            except UnresolvedSrdRef:
                try:
                    resolve_item(name)
                except UnresolvedSrdRef:
                    raise UnresolvedSrdRef(name) from None


def verify_reaction_text_refs(ir: AdventureIR, *, text_root: Path | None = None) -> None:
    """Ensure every reaction consequence message_ref resolves to an approved TextAsset."""
    from adventure.text_assets import load_catalog

    root = text_root if text_root is not None else TEXT_ROOT
    default_catalog = ir.adventure.id.removeprefix("adv.")
    catalogs: dict[str, dict] = {}
    for rule in ir.reactions:
        for branch_name, cons in (("on_detected", rule.on_detected), ("on_undetected", rule.on_undetected)):
            if cons is None or not cons.message_ref:
                continue
            cat_name = cons.message_catalog or default_catalog
            if cat_name not in catalogs:
                try:
                    cat = load_catalog(cat_name, root, approved=True)
                except (ValueError, OSError) as exc:
                    raise AdventureLoadError(
                        f"{ir.adventure.id}: reaction {rule.id}.{branch_name} failed to load "
                        f"text catalog {cat_name!r}: {exc}"
                    ) from exc
                catalogs[cat_name] = {a.id: a for a in cat.assets}
            asset = catalogs[cat_name].get(cons.message_ref)
            if asset is None:
                raise AdventureLoadError(
                    f"{ir.adventure.id}: reaction {rule.id}.{branch_name} unknown message_ref "
                    f"{cons.message_ref!r} in catalog {cat_name!r}"
                )
            if asset.kind not in {"message", "dialogue", "narration"}:
                raise AdventureLoadError(
                    f"{ir.adventure.id}: reaction {rule.id}.{branch_name} message_ref "
                    f"{cons.message_ref!r} has invalid kind {asset.kind!r}"
                )


def validate_playable_ir(
    ir: AdventureIR,
    *,
    require_supported: bool = True,
    text_root: Path | None = None,
) -> ExecutableContractReport:
    """Enforce W2 admission: version, pinned rules, semantic/lock/key checks, rewards, capabilities."""
    from adventure.ir_contract import audit_executable_contract
    from adventure.rewards import validate_rewards
    from adventure.validate import assert_valid

    if ir.adventure.ir_version not in SUPPORTED_IR_VERSIONS:
        raise AdventureLoadError(
            f"{ir.adventure.id}: unsupported ir_version {ir.adventure.ir_version}; "
            f"supported versions are {sorted(SUPPORTED_IR_VERSIONS)}"
        )
    verify_pinned_rules(ir)
    assert_valid(ir)
    verify_reaction_text_refs(ir, text_root=text_root)
    validate_rewards(ir)
    report = audit_executable_contract(ir)
    if require_supported and report.has_unsupported:
        details = "; ".join(f"{r.path} ({r.operation}): {r.reason}" for r in report.unsupported)
        raise AdventureLoadError(
            f"{ir.adventure.id}: unsupported executable requirements: {details}"
        )
    return report


def load_validated_ir(
    path: Path,
    *,
    text_root: Path | None = None,
    require_supported: bool = True,
) -> AdventureIR:
    """Load an AdventureIR and enforce the full W2 semantic, rule, reward, and capability gate."""
    ir = load_ir(path, text_root=text_root)
    validate_playable_ir(ir, require_supported=require_supported, text_root=text_root)
    return ir


def load_candidate(path: Path, *, text_root: Path | None = None) -> Candidate:
    """Load strict authoring IR and validate references; never start gameplay."""
    from adventure.candidate import Candidate
    from adventure.candidate_validation import validate_candidate
    from adventure.text_assets import load_catalog

    payload = read_yaml(path)
    if isinstance(payload, dict) and payload.get('schema_version') == 8:
        from adventure.candidate_v8 import load_candidate_v8_static
        return load_candidate_v8_static(path, text_root=text_root)
    ir = Candidate.model_validate(payload)
    catalog = load_catalog(ir.text_catalog, text_root if text_root is not None else TEXT_ROOT)
    validate_candidate(ir, catalog)
    return ir


def load_drowned_mill() -> AdventureIR:
    return load_ir(DROWNED_MILL_PATH)


def load_hollowbeck() -> AdventureIR:
    return load_ir(HOLLOWBECK_PATH)
