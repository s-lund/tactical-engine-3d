from __future__ import annotations

from collections import OrderedDict
from pathlib import Path
from threading import RLock
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from adventure.candidate import Candidate
    from adventure.ir_contract import ExecutableContractReport

from adventure.ir import AdventureIR
from adventure.text_assets import TEXT_ROOT, TEXT_SLOTS, read_yaml, resolve_text_assets

FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"
DROWNED_MILL_PATH = FIXTURES_DIR / "drowned_mill.yaml"
HOLLOWBECK_PATH = FIXTURES_DIR / "hollowbeck.yaml"

REPO_ROOT = Path(__file__).resolve().parents[2]
PINNED_RULESET = "srd_5_2"
PINNED_RULES_PDF = "rules/SRD_CC_v5.2.1.pdf"
SUPPORTED_IR_VERSIONS: frozenset[int] = frozenset({1})


class AdventureLoadError(ValueError):
    """Raised when an AdventureIR fails W2 semantic, ruleset, reward, or capability admission."""


def _resolve_text_assets_fast(payload: dict, root: Path = TEXT_ROOT) -> dict:
    """Equivalent to `text_assets.resolve_text_assets` using C-accelerated `load_catalog_fast`."""
    name = payload.get("text_catalog")
    catalog = load_catalog_fast(name, root) if name is not None else None
    assets = {a.id: a for a in catalog.assets} if catalog else {}
    profiles = {p.id: p for p in catalog.speakers} if catalog else {}
    actor_ids = {a.get("id") for a in payload.get("actors", [])}

    def resolve(value, path: str = "", parent: dict | None = None):
        if isinstance(value, dict):
            if "text_id" in value:
                if set(value) != {"text_id"} or path not in TEXT_SLOTS:
                    raise ValueError(f"{path}: text reference outside a supported presentation field")
                text_id = value["text_id"]
                if not isinstance(text_id, str) or text_id not in assets:
                    raise ValueError(f"{path}: unknown text ID {text_id!r}")
                asset = assets[text_id]
                if asset.kind not in TEXT_SLOTS[path]:
                    raise ValueError(f"{path}: wrong text kind {asset.kind}")
                if asset.speaker and profiles[asset.speaker].role == "character" and asset.speaker not in actor_ids:
                    raise ValueError(f"{text_id}: speaker is not an adventure actor")
                if asset.kind == "dialogue" and asset.speaker != (parent or {}).get("speaker"):
                    raise ValueError(f"{text_id}: dialogue speaker mismatch")
                return asset.text
            return {key: resolve(item, f"{path}.{key}" if path else key, value)
                    for key, item in value.items()}
        if isinstance(value, list):
            return [resolve(item, f"{path}.*") for item in value]
        return value

    return resolve({key: value for key, value in payload.items() if key != "text_catalog"})


def load_ir(path: Path, *, text_root: Path | None = None) -> AdventureIR:
    payload = read_yaml_fast(path)
    if not isinstance(payload, dict):
        raise ValueError(f"Adventure IR must be a mapping: {path}")
    if "format" in payload or "schema_version" in payload:
        raise ValueError("Versioned candidate packages are authoring-only; use load_candidate. "
                         "No candidate runtime consumer is enabled.")
    root = text_root if text_root is not None else TEXT_ROOT
    return AdventureIR.model_validate(_resolve_text_assets_fast(payload, root))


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
        if "SRD_CC_v5.2.1.pdf" not in text:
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
                    cat = load_catalog_fast(cat_name, root, approved=True)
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


def _make_fast_unique_loader():
    import yaml
    base = getattr(yaml, "CSafeLoader", yaml.SafeLoader)

    class _FastUniqueLoader(base):
        """C-accelerated duplicate-key-rejecting YAML SafeLoader."""

    def _unique_mapping(loader, node, deep: bool = False) -> dict:
        result = {}
        for key_node, value_node in node.value:
            key = loader.construct_object(key_node, deep=deep)
            if key in result:
                raise ValueError(f"Duplicate YAML key: {key}")
            result[key] = loader.construct_object(value_node, deep=deep)
        return result

    _FastUniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _unique_mapping)
    return _FastUniqueLoader


_FAST_UNIQUE_LOADER = _make_fast_unique_loader()


def read_yaml_fast(path: Path):
    import yaml
    return yaml.load(path.read_text(encoding="utf-8"), Loader=_FAST_UNIQUE_LOADER)


_CATALOG_CACHE_LOCK = RLock()
_CATALOG_CACHE: OrderedDict[tuple[str, int, int, bool], object] = OrderedDict()
_CATALOG_CACHE_MAX = 64


def load_catalog_fast(name: str, root: Path = TEXT_ROOT, *, approved: bool = True):
    import re
    from adventure.text_assets import TextCatalog
    if not isinstance(name, str) or not re.fullmatch(r"[a-z][a-z0-9_-]*", name):
        raise ValueError(f"Invalid text catalog name: {name!r}")
    path = (Path(root) / f"{name}.yaml").resolve()
    st = path.stat()
    key = (str(path), st.st_mtime_ns, st.st_size, bool(approved))
    with _CATALOG_CACHE_LOCK:
        cached = _CATALOG_CACHE.get(key)
        if cached is not None:
            _CATALOG_CACHE.move_to_end(key)
            return cached
    catalog = TextCatalog.model_validate(read_yaml_fast(path))
    if catalog.id != name:
        raise ValueError(f"Text catalog identity mismatch: {name}")
    if approved:
        catalog.require_approved()
    with _CATALOG_CACHE_LOCK:
        _CATALOG_CACHE[key] = catalog
        _CATALOG_CACHE.move_to_end(key)
        while len(_CATALOG_CACHE) > _CATALOG_CACHE_MAX:
            _CATALOG_CACHE.popitem(last=False)
    return catalog


def load_supplement_fast(name: str, root: Path = TEXT_ROOT, *, approved: bool = True):
    import re
    from adventure.text_assets import TextCatalog
    from adventure.text_supplements import SUPPLEMENTS
    if not isinstance(name, str) or not re.fullmatch(r"[a-z][a-z0-9_-]*", name):
        raise ValueError(f"Invalid text supplement name: {name!r}")
    path = (Path(root) / SUPPLEMENTS / f"{name}.yaml").resolve()
    st = path.stat()
    key = (str(path), st.st_mtime_ns, st.st_size, bool(approved))
    with _CATALOG_CACHE_LOCK:
        cached = _CATALOG_CACHE.get(key)
        if cached is not None:
            _CATALOG_CACHE.move_to_end(key)
            return cached
    layer = TextCatalog.model_validate(read_yaml_fast(path))
    if approved:
        layer.require_approved()
    with _CATALOG_CACHE_LOCK:
        _CATALOG_CACHE[key] = layer
        _CATALOG_CACHE.move_to_end(key)
        while len(_CATALOG_CACHE) > _CATALOG_CACHE_MAX:
            _CATALOG_CACHE.popitem(last=False)
    return layer


def load_supplemented_fast(name: str, supplements: list[str], root: Path = TEXT_ROOT):
    from adventure.text_assets import TextCatalog
    base = load_catalog_fast(name, root)
    if not supplements:
        return base
    if len(set(supplements)) != len(supplements):
        raise ValueError(f"{name}: duplicate text supplement")
    assets, speakers = list(base.assets), {p.id: p for p in base.speakers}
    for supplement in supplements:
        layer = load_supplement_fast(supplement, root)
        if layer.id != base.id or layer.source_locale != base.source_locale:
            raise ValueError(f"{supplement}: a supplement must extend catalog {base.id}")
        for profile in layer.speakers:
            if profile.id in speakers and speakers[profile.id] != profile:
                raise ValueError(f"{supplement}: speaker profile {profile.id} differs from {base.id}")
            speakers.setdefault(profile.id, profile)
        clash = {a.id for a in assets} & {a.id for a in layer.assets}
        if clash:
            raise ValueError(f"{supplement}: supplements cannot replace text {sorted(clash)}")
        assets.extend(layer.assets)
    merged = TextCatalog(schema_version=base.schema_version, id=base.id, source_locale=base.source_locale,
                         speakers=list(speakers.values()), assets=assets)
    merged.require_approved()
    return merged


def load_candidate(path: Path, *, text_root: Path | None = None) -> Candidate:
    """Load strict authoring IR and validate references; never start gameplay."""
    from adventure.candidate import Candidate
    from adventure.candidate_validation import validate_candidate

    payload = read_yaml_fast(path)
    if isinstance(payload, dict) and payload.get('schema_version') == 8:
        from adventure.candidate_v8 import load_candidate_v8_static
        return load_candidate_v8_static(path, text_root=text_root)
    ir = Candidate.model_validate(payload)
    catalog = load_catalog_fast(ir.text_catalog, text_root if text_root is not None else TEXT_ROOT)
    validate_candidate(ir, catalog)
    return ir


def load_drowned_mill() -> AdventureIR:
    return load_ir(DROWNED_MILL_PATH)


def load_hollowbeck() -> AdventureIR:
    return load_ir(HOLLOWBECK_PATH)
