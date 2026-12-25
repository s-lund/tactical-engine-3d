"""Deterministic one-way FastAPI/Pydantic-to-TypeScript wire type generator.

Reads the backend FastAPI OpenAPI 3.1 schema (plus supplemental contract models
not directly attached to route decorators) and emits pure, byte-stable
TypeScript definitions with LF line endings to ``map-visualizer/lib/generated-api.ts``.

Usage:
    uv run --project engine-backend --locked python scripts/export_api_types.py --write
    uv run --project engine-backend --locked python scripts/export_api_types.py --check

The backend never imports from ``map-visualizer/``; this script only reads/writes
the target ``.ts`` file as generated output.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
import difflib
from pathlib import Path
import re
import sys
from typing import Any, Mapping, Sequence, get_args

ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "engine-backend"
DEFAULT_OUTPUT = ROOT / "map-visualizer" / "lib" / "generated-api.ts"
SCHEMA_REF_PREFIX = "#/components/schemas/"
HTTP_METHODS: tuple[str, ...] = ("delete", "get", "head", "options", "patch", "post", "put")
_IDENT_RE = re.compile(r"^[A-Za-z_$][A-Za-z0-9_$]*$")

# Supplemental canonical wire/contract models exported alongside route schemas.
_EXTRA_MODEL_SPECS: tuple[tuple[str, str], ...] = (
    ("models", "ErrorResponse"),
    ("campaign_api_models", "ArcAdapterErrorDetail"),
    ("campaign_api_models", "ArcEntryCommand"),
    ("campaign_api_models", "ArcLaunchIntent"),
    ("campaign_api_models", "ArcStartCombatParams"),
    ("campaign_api_models", "LiveCombatAutosaveRequest"),
)

# Named Literal aliases exported directly from backend schema modules.
_LITERAL_ALIAS_SPECS: tuple[tuple[str, str], ...] = (
    ("models", "AbilityName"),
    ("campaign_api_models", "ActiveArc"),
    ("campaign_api_models", "ArcCombatMode"),
    ("campaign_api_models", "ArcName"),
    ("campaign_api_models", "ArcSlice"),
    ("campaign_api_models", "ArcTarget"),
    ("models", "AttackKind"),
    ("models", "BackgroundAsiMode"),
    ("models", "Cardinal"),
    ("models", "CombatDelivery"),
    ("models", "CombatLogKind"),
    ("models", "CombatOutcome"),
    ("models", "Controller"),
    ("models", "CreatureSize"),
    ("models", "EncounterKind"),
    ("models", "EquipmentPackageId"),
    ("models", "Facing"),
    ("models", "ImpactStyle"),
    ("campaign_api_models", "LiveCheckpointStatus"),
    ("models", "MagicInitiateAbility"),
    ("models", "MagicInitiateList"),
    ("models", "ProjectileStyle"),
    ("campaign_api_models", "ResumePath"),
    ("models", "ScoreMethod"),
    ("models", "SessionMode"),
    ("models", "Side"),
    ("models", "SpellcastingAbility"),
    ("models", "UnitKind"),
)

# Convenience aliases for disambiguated duplicate component names and
# discriminated unions referenced by frontend modules.
_CONVENIENCE_ALIASES: tuple[tuple[str, str, str], ...] = (
    ("CampaignChoice", "campaign_api_models__Choice", "Campaign API Choice view."),
    ("CampaignManualSave", "Summary", "Manual campaign save summary."),
    ("DistrictChoice", "adventure__district_state__Choice", "District exploration Choice view."),
    ("DistrictQuestView", "adventure__district_state__QuestView", "District exploration Quest view."),
    ("WorldQuestView", "models__QuestView", "Standalone adventure Quest view."),
)


def _ensure_backend_on_path() -> None:
    backend_str = str(BACKEND_DIR)
    if backend_str not in sys.path:
        sys.path.insert(0, backend_str)


def _import_backend_attr(module_name: str, attr_name: str) -> Any:
    _ensure_backend_on_path()
    module = __import__(module_name, fromlist=[attr_name])
    return getattr(module, attr_name)


def _load_default_app() -> Any:
    _ensure_backend_on_path()
    import main

    return main.app


def _load_default_extra_models() -> list[type[Any]]:
    return [_import_backend_attr(mod, name) for mod, name in _EXTRA_MODEL_SPECS]


def _load_default_literal_aliases() -> dict[str, tuple[str, ...]]:
    aliases: dict[str, tuple[str, ...]] = {}
    for mod, name in _LITERAL_ALIAS_SPECS:
        alias = _import_backend_attr(mod, name)
        values = tuple(str(v) for v in get_args(alias))
        aliases[name] = values
    return aliases


def _canonicalize_json(value: Any) -> Any:
    """Recursively sort dict keys so OpenAPI snapshots are deterministic."""
    if isinstance(value, Mapping):
        return {str(k): _canonicalize_json(value[k]) for k in sorted(value.keys(), key=str)}
    if isinstance(value, list):
        return [_canonicalize_json(item) for item in value]
    return value


def _insert_extra_model_schema(schemas: dict[str, Any], model_cls: type[Any]) -> None:
    name = model_cls.__name__
    generated = model_cls.model_json_schema(ref_template=f"{SCHEMA_REF_PREFIX}{{model}}")
    defs = generated.pop("$defs", None)
    if isinstance(defs, Mapping):
        for def_name, def_schema in defs.items():
            schemas.setdefault(str(def_name), _canonicalize_json(def_schema))
    schemas.setdefault(name, _canonicalize_json(generated))


def build_openapi_document(
    app: Any | None = None,
    *,
    extra_models: Sequence[type[Any]] | None = None,
) -> dict[str, Any]:
    """Return a canonicalized OpenAPI 3.1 document without mutating ``app``."""
    target_app = _load_default_app() if app is None else app
    raw_spec = deepcopy(target_app.openapi())
    components = raw_spec.setdefault("components", {})
    schemas = components.setdefault("schemas", {})
    models_to_add = _load_default_extra_models() if extra_models is None else list(extra_models)
    for model_cls in sorted(models_to_add, key=lambda cls: cls.__name__):
        _insert_extra_model_schema(schemas, model_cls)
    return _canonicalize_json(raw_spec)


def _ts_string(value: str) -> str:
    escaped = (
        value.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\r", "\\r")
        .replace("\n", "\\n")
        .replace("\t", "\\t")
    )
    return f'"{escaped}"'


def _ts_literal(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return repr(value)
    return _ts_string(str(value))


def _ts_prop_key(name: str) -> str:
    return name if _IDENT_RE.match(name) else _ts_string(name)


def _ts_type_ref(ref: str) -> str:
    if ref.startswith(SCHEMA_REF_PREFIX):
        return ref[len(SCHEMA_REF_PREFIX) :]
    raise ValueError(f"Unsupported OpenAPI $ref: {ref}")


def _union_sort_key(member: str) -> tuple[int, str]:
    # Always place null at the end for readable nullable unions.
    if member == "null":
        return (1, member)
    return (0, member)


def _join_union(members: Sequence[str]) -> str:
    unique = sorted(dict.fromkeys(members), key=_union_sort_key)
    if not unique:
        return "never"
    if len(unique) == 1:
        return unique[0]
    return " | ".join(unique)


def _parenthesize_for_array(ts_type: str) -> str:
    if " | " in ts_type or " & " in ts_type or ts_type.startswith("{"):
        return f"({ts_type})"
    return ts_type


def _schema_to_ts(schema: Any, *, indent: int = 0) -> str:
    """Convert one OpenAPI 3.1 / JSON Schema node to a strict TypeScript type."""
    if schema is True:
        return "unknown"
    if schema is False:
        return "never"
    if not isinstance(schema, Mapping):
        return "unknown"

    if "$ref" in schema:
        return _ts_type_ref(str(schema["$ref"]))

    if "const" in schema:
        return _ts_literal(schema["const"])

    if "enum" in schema and isinstance(schema["enum"], list):
        return _join_union([_ts_literal(item) for item in schema["enum"]])

    if "oneOf" in schema and isinstance(schema["oneOf"], list):
        return _join_union([_schema_to_ts(item, indent=indent) for item in schema["oneOf"]])

    if "anyOf" in schema and isinstance(schema["anyOf"], list):
        return _join_union([_schema_to_ts(item, indent=indent) for item in schema["anyOf"]])

    if "allOf" in schema and isinstance(schema["allOf"], list):
        parts = sorted(dict.fromkeys(_schema_to_ts(item, indent=indent) for item in schema["allOf"]))
        return " & ".join(parts) if parts else "unknown"

    raw_type = schema.get("type")
    if isinstance(raw_type, list):
        return _join_union([_schema_to_ts({**schema, "type": item}, indent=indent) for item in raw_type])

    if raw_type == "string":
        return "string"
    if raw_type in ("integer", "number"):
        return "number"
    if raw_type == "boolean":
        return "boolean"
    if raw_type == "null":
        return "null"

    if raw_type == "array" or "items" in schema or "prefixItems" in schema:
        prefix_items = schema.get("prefixItems")
        if isinstance(prefix_items, list):
            tuple_parts = [_schema_to_ts(item, indent=indent) for item in prefix_items]
            return f"[{', '.join(tuple_parts)}]"
        items = schema.get("items")
        if items is None:
            return "unknown[]"
        item_ts = _schema_to_ts(items, indent=indent)
        return f"{_parenthesize_for_array(item_ts)}[]"

    if raw_type == "object" or "properties" in schema or "additionalProperties" in schema:
        props = schema.get("properties")
        additional = schema.get("additionalProperties")
        if isinstance(props, Mapping) and props:
            required = set(schema.get("required") or ())
            pad = "  " * (indent + 1)
            close_pad = "  " * indent
            lines: list[str] = ["{"]
            for prop_name in sorted(props.keys(), key=str):
                optional = "" if prop_name in required else "?"
                prop_ts = _schema_to_ts(props[prop_name], indent=indent + 1)
                lines.append(f"{pad}{_ts_prop_key(prop_name)}{optional}: {prop_ts};")
            lines.append(f"{close_pad}}}")
            obj_ts = "\n".join(lines)
            if isinstance(additional, Mapping):
                extra_ts = _schema_to_ts(additional, indent=indent)
                return f"{obj_ts} & Record<string, {extra_ts}>"
            return obj_ts
        if additional is False:
            return "Record<string, never>"
        if isinstance(additional, Mapping):
            val_ts = _schema_to_ts(additional, indent=indent)
            return f"Record<string, {val_ts}>"
        return "Record<string, unknown>"

    return "unknown"


def _extract_union_alias(
    schemas: Mapping[str, Any],
    owner_name: str,
    prop_name: str,
    *,
    unwrap_nullable: bool = False,
) -> tuple[str | None, str | None]:
    owner = schemas.get(owner_name)
    if not isinstance(owner, Mapping):
        return None, None
    prop = (owner.get("properties") or {}).get(prop_name)
    if not isinstance(prop, Mapping):
        return None, None
    node: Mapping[str, Any] = prop
    if unwrap_nullable and isinstance(node.get("anyOf"), list):
        non_null = [
            item
            for item in node["anyOf"]
            if isinstance(item, Mapping) and item.get("type") != "null"
        ]
        if len(non_null) == 1:
            node = non_null[0]
    discriminator = node.get("discriminator")
    disc_prop = str(discriminator["propertyName"]) if isinstance(discriminator, Mapping) and "propertyName" in discriminator else None
    ts_type = _schema_to_ts(node)
    return ts_type, disc_prop


# Standalone launch-intent schemas whose single-value Literal tag must match
# RegionalArcIntent.type even though they are not directly nested in a oneOf.
_ALWAYS_REQUIRED_TAG_FIELDS: tuple[tuple[str, str], ...] = (
    ("ArcLaunchIntent", "type"),
    ("ArcLaunchIntentSpec", "type"),
)


def _collect_required_discriminator_fields(spec: Mapping[str, Any]) -> dict[str, set[str]]:
    """Collect discriminator properties that Pydantic v2 requires at runtime.

    Pydantic v2 omits fields with default Literal values (e.g. ``type: Literal["move"] = "move"``)
    from OpenAPI ``required``, even though tagged-union validation rejects payloads missing the
    tag (``union_tag_not_found``) and strict TypeScript requires non-optional discriminants to
    narrow unions exhaustively.
    """
    required_by_schema: dict[str, set[str]] = {}

    def _visit(node: Any) -> None:
        if isinstance(node, Mapping):
            discriminator = node.get("discriminator")
            if isinstance(discriminator, Mapping) and isinstance(discriminator.get("propertyName"), str):
                prop_name = str(discriminator["propertyName"])
                member_names: set[str] = set()
                for union_key in ("oneOf", "anyOf"):
                    members = node.get(union_key)
                    if isinstance(members, list):
                        for item in members:
                            if isinstance(item, Mapping) and isinstance(item.get("$ref"), str):
                                ref = item["$ref"]
                                if ref.startswith(SCHEMA_REF_PREFIX):
                                    member_names.add(_ts_type_ref(ref))
                mapping = discriminator.get("mapping")
                if isinstance(mapping, Mapping):
                    for ref in mapping.values():
                        if isinstance(ref, str) and ref.startswith(SCHEMA_REF_PREFIX):
                            member_names.add(_ts_type_ref(ref))
                for member_name in member_names:
                    required_by_schema.setdefault(member_name, set()).add(prop_name)
            for value in node.values():
                _visit(value)
        elif isinstance(node, list):
            for item in node:
                _visit(item)

    _visit(spec)
    schemas = (spec.get("components") or {}).get("schemas") or {}
    for schema_name, prop_name in _ALWAYS_REQUIRED_TAG_FIELDS:
        schema = schemas.get(schema_name)
        if isinstance(schema, Mapping) and prop_name in (schema.get("properties") or {}):
            required_by_schema.setdefault(schema_name, set()).add(prop_name)
    return required_by_schema


def _render_schema_declaration(
    name: str,
    schema: Mapping[str, Any],
    *,
    extra_required: set[str] | frozenset[str] = frozenset(),
) -> str:
    raw_type = schema.get("type")
    props = schema.get("properties")
    additional = schema.get("additionalProperties")
    is_plain_object = (
        raw_type == "object"
        and isinstance(props, Mapping)
        and bool(props)
        and not isinstance(additional, Mapping)
        and "oneOf" not in schema
        and "anyOf" not in schema
        and "allOf" not in schema
        and "enum" not in schema
        and "const" not in schema
    )
    if is_plain_object:
        required = set(schema.get("required") or ()) | (set(extra_required) & set(props.keys()))
        lines = [f"export interface {name} {{"]
        for prop_name in sorted(props.keys(), key=str):
            optional = "" if prop_name in required else "?"
            prop_ts = _schema_to_ts(props[prop_name], indent=1)
            lines.append(f"  {_ts_prop_key(prop_name)}{optional}: {prop_ts};")
        lines.append("}")
        return "\n".join(lines)
    return f"export type {name} = {_schema_to_ts(schema)};"


def _render_route_entry(method: str, operation: Mapping[str, Any]) -> str:
    params = operation.get("parameters") or []
    path_params = sorted(
        (p for p in params if isinstance(p, Mapping) and p.get("in") == "path"),
        key=lambda p: str(p.get("name", "")),
    )
    query_params = sorted(
        (p for p in params if isinstance(p, Mapping) and p.get("in") == "query"),
        key=lambda p: str(p.get("name", "")),
    )
    lines = [f"    {method.upper()}: {{"]
    if path_params:
        lines.append("      pathParams: {")
        for param in path_params:
            p_name = str(param["name"])
            p_opt = "" if param.get("required", False) else "?"
            p_ts = _schema_to_ts(param.get("schema", {}), indent=4)
            lines.append(f"        {_ts_prop_key(p_name)}{p_opt}: {p_ts};")
        lines.append("      };")
    if query_params:
        lines.append("      queryParams: {")
        for param in query_params:
            q_name = str(param["name"])
            q_opt = "" if param.get("required", False) else "?"
            q_ts = _schema_to_ts(param.get("schema", {}), indent=4)
            lines.append(f"        {_ts_prop_key(q_name)}{q_opt}: {q_ts};")
        lines.append("      };")
    request_body = operation.get("requestBody")
    if isinstance(request_body, Mapping):
        json_schema = ((request_body.get("content") or {}).get("application/json") or {}).get("schema")
        if json_schema is not None:
            req_opt = "" if request_body.get("required", False) else "?"
            req_ts = _schema_to_ts(json_schema, indent=3)
            lines.append(f"      request{req_opt}: {req_ts};")
    responses = operation.get("responses") or {}
    lines.append("      responses: {")
    for status in sorted(responses.keys(), key=str):
        resp_obj = responses[status]
        resp_schema = (((resp_obj or {}).get("content") or {}).get("application/json") or {}).get("schema")
        resp_ts = _schema_to_ts(resp_schema, indent=4) if resp_schema is not None else "unknown"
        lines.append(f"        {status}: {resp_ts};")
    lines.append("      };")
    lines.append("    };")
    return "\n".join(lines)


def _validate_component_name(name: str) -> str:
    if not _IDENT_RE.match(name):
        raise ValueError(f"OpenAPI schema name is not a valid TypeScript identifier: {name!r}")
    return name


def render_typescript(
    spec: Mapping[str, Any],
    *,
    literal_aliases: Mapping[str, Sequence[str]] | None = None,
) -> str:
    """Render deterministic, strict TypeScript declarations from an OpenAPI dict."""
    info = spec.get("info") or {}
    title = str(info.get("title", "Tactical Engine Backend"))
    version = str(info.get("version", "0.0.0"))
    openapi_version = str(spec.get("openapi", "3.1.0"))
    schemas = (spec.get("components") or {}).get("schemas") or {}
    paths = spec.get("paths") or {}

    blocks: list[str] = [
        "\n".join(
            [
                "// AUTO-GENERATED FILE — DO NOT EDIT MANUALLY.",
                "// Generated by: uv run --project engine-backend --locked python scripts/export_api_types.py --write",
                f"// Source: {title} (API {version}, OpenAPI {openapi_version})",
                "// Line endings: LF",
            ]
        )
    ]

    # 1. Named backend Literal unions.
    aliases = _load_default_literal_aliases() if literal_aliases is None else literal_aliases
    if aliases:
        alias_lines = ["// --- Named Literal Unions ---"]
        for alias_name in sorted(aliases.keys()):
            values = aliases[alias_name]
            alias_lines.append(
                f"export type {_validate_component_name(alias_name)} = {_join_union([_ts_string(v) for v in values])};"
            )
        blocks.append("\n".join(alias_lines))

    # 2. All OpenAPI component schemas (including supplemental contract models).
    required_discriminators = _collect_required_discriminator_fields(spec)
    schema_lines = ["// --- OpenAPI Component Schemas ---"]
    for schema_name in sorted(schemas.keys(), key=str):
        _validate_component_name(schema_name)
        schema_lines.append(
            _render_schema_declaration(
                schema_name,
                schemas[schema_name],
                extra_required=required_discriminators.get(schema_name, frozenset()),
            )
        )
    blocks.append("\n\n".join([schema_lines[0], *schema_lines[1:]]))

    # 3. Discriminated union aliases derived directly from the OpenAPI schema.
    union_specs: tuple[tuple[str, str, str, bool], ...] = (
        ("CampaignIntent", "IntentRequest", "intent", False),
        ("GameAction", "ActionRequest", "action", False),
        ("ObjectAttackIntent", "HeroOperationIntent", "attack", True),
        ("Playback", "GameState", "playback", True),
        ("QuietMoveAction", "QuietMoveContinue", "action", False),
        ("QuietMoveTarget", "QuietDestination", "target", False),
    )
    union_lines: list[str] = ["// --- Discriminated Wire Unions ---"]
    for alias_name, owner_name, prop_name, unwrap_nullable in union_specs:
        ts_type, disc_prop = _extract_union_alias(
            schemas,
            owner_name,
            prop_name,
            unwrap_nullable=unwrap_nullable,
        )
        if ts_type is None:
            continue
        if disc_prop:
            union_lines.append(f"/** Discriminated union on `{disc_prop}`. */")
        union_lines.append(f"export type {alias_name} = {ts_type};")
    if len(union_lines) > 1:
        blocks.append("\n".join(union_lines))

    # 4. Convenience aliases for disambiguated duplicate schemas.
    conv_lines = ["// --- Compatibility & Disambiguated Aliases ---"]
    for alias_name, target_name, comment in _CONVENIENCE_ALIASES:
        if target_name in schemas:
            conv_lines.append(f"/** {comment} */")
            conv_lines.append(f"export type {alias_name} = {target_name};")
    if len(conv_lines) > 1:
        blocks.append("\n".join(conv_lines))

    # 5. Typed FastAPI route contract map.
    route_lines = ["// --- FastAPI Route Contract Map ---", "export interface ApiRoutes {"]
    for path_key in sorted(paths.keys(), key=str):
        path_item = paths[path_key]
        if not isinstance(path_item, Mapping):
            continue
        route_lines.append(f"  {_ts_string(path_key)}: {{")
        for method in HTTP_METHODS:
            operation = path_item.get(method)
            if isinstance(operation, Mapping):
                route_lines.append(_render_route_entry(method, operation))
        route_lines.append("  };")
    route_lines.append("}")
    blocks.append("\n".join(route_lines))

    return "\n\n".join(blocks) + "\n"


def generate_typescript(
    app: Any | None = None,
    *,
    extra_models: Sequence[type[Any]] | None = None,
    literal_aliases: Mapping[str, Sequence[str]] | None = None,
) -> str:
    """Generate the full deterministic TypeScript output string."""
    spec = build_openapi_document(app=app, extra_models=extra_models)
    return render_typescript(spec, literal_aliases=literal_aliases)


def check_generated_file(output_path: Path, expected_content: str) -> tuple[bool, str]:
    """Compare ``output_path`` byte-for-byte against ``expected_content`` (UTF-8 LF)."""
    expected_bytes = expected_content.encode("utf-8")
    if not output_path.is_file():
        return False, f"Missing generated file: {output_path}. Run scripts/export_api_types.py --write."
    actual_bytes = output_path.read_bytes()
    if actual_bytes == expected_bytes:
        return True, f"PASS: {output_path} matches backend OpenAPI/Pydantic schema ({len(expected_bytes)} bytes, LF)."
    if b"\r\n" in actual_bytes and actual_bytes.replace(b"\r\n", b"\n") == expected_bytes:
        return (
            False,
            f"FAIL: {output_path} contains CRLF line endings; expected LF. "
            "Run scripts/export_api_types.py --write.",
        )
    actual_text = actual_bytes.decode("utf-8", errors="replace")
    diff_lines = list(
        difflib.unified_diff(
            actual_text.splitlines(),
            expected_content.splitlines(),
            fromfile=f"{output_path.name} (actual)",
            tofile=f"{output_path.name} (expected)",
            lineterm="",
            n=2,
        )
    )
    preview = "\n".join(diff_lines[:80])
    if len(diff_lines) > 80:
        preview += f"\n... ({len(diff_lines) - 80} more diff line(s))"
    return (
        False,
        f"FAIL: generated API types drifted from backend schema ({output_path}). "
        "Run scripts/export_api_types.py --write and commit the updated file.\n" + preview,
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--write",
        action="store_true",
        help="Regenerate the TypeScript output file with deterministic LF line endings.",
    )
    mode.add_argument(
        "--check",
        action="store_true",
        help="Verify the existing TypeScript output file matches the backend schema byte-for-byte (default).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f"Target TypeScript file path (default: {DEFAULT_OUTPUT.relative_to(ROOT).as_posix()}).",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    output_path = args.output if args.output.is_absolute() else (Path.cwd() / args.output)
    content = generate_typescript()
    if args.write:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(content.encode("utf-8"))
        print(f"Wrote {output_path} ({len(content.encode('utf-8'))} bytes, LF).")
        return 0
    ok, message = check_generated_file(output_path, content)
    print(message)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
