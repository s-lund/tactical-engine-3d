"""Offline source extraction, left of the adventure IR. Never imported by gameplay.

Extraction preserves evidence; it does not infer a license, correct a source,
interpret a map, convert rules, or certify that a document is playable.
"""

from __future__ import annotations

from collections.abc import Collection
from hashlib import sha256
from importlib.metadata import version
import logging
from pathlib import Path
import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class SourceIssue(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str
    detail: str
    page: int | None = None


class SourceUnit(BaseModel):
    model_config = ConfigDict(extra="forbid")
    anchor: str
    page: int | None = None
    line_start: int
    line_end: int
    text_sha256: str
    characters: int


class SourceDocument(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    path: str
    sha256: str
    bytes: int
    format: str
    status: Literal["text_extracted", "review_required", "unsupported", "error"]
    text_file: str | None = None
    units: list[SourceUnit] = Field(default_factory=list)
    issues: list[SourceIssue] = Field(default_factory=list)


class SourceInventory(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal[1] = 1
    extractor_version: Literal[1] = 1
    tools: dict[str, str]
    documents: list[SourceDocument]


def _digest(data: bytes) -> str:
    return sha256(data).hexdigest()


def _text(data: bytes, kind: str) -> list[tuple[int | None, str]]:
    if kind in {"md", "txt"}:
        return [(None, data.decode("utf-8-sig"))]
    if kind == "rtf":
        from striprtf.striprtf import rtf_to_text

        # Literal high bytes need the declared codepage too, not just \\'hh escapes.
        codepage = re.search(rb"\\ansicpg(\d+)", data[:4096])
        encoding = "cp" + codepage.group(1).decode("ascii") if codepage else "cp1252"
        raw = data.decode(encoding)
        if not raw.lstrip().startswith("{\\rtf") or not raw.rstrip().endswith("}"):
            raise ValueError("RTF document envelope is missing or truncated")
        return [(None, rtf_to_text(raw, encoding=encoding, errors="strict"))]
    if kind == "pdf":
        from io import BytesIO
        from pypdf import PdfReader

        reader = PdfReader(BytesIO(data), strict=True)
        if reader.is_encrypted:
            raise ValueError("Encrypted PDF needs a separately authorized readable source")
        return [(i, page.extract_text() or "") for i, page in enumerate(reader.pages, 1)]
    raise ValueError(f"No text extractor for {kind}")


def inventory_sources(source: Path, skip: Collection[str] = ()) -> tuple[SourceInventory, dict[str, bytes]]:
    """Return deterministic, root-relative inventory and generated text payloads.

    `skip` names root-relative files that do not belong to the source (local-only material).

    No filesystem writes, OCR, network access or source-specific parsing occurs.
    Text readers are development dependencies; runtime never needs them.
    """
    source = source.resolve(strict=True)
    if not source.is_dir():
        raise ValueError("Source must be a directory")
    files = sorted((p for p in source.rglob("*") if p.is_file() and p.relative_to(source).as_posix() not in skip),
                   key=lambda p: p.relative_to(source).as_posix())
    if not files:
        raise ValueError("Source directory contains no files")
    documents: list[SourceDocument] = []
    payloads: dict[str, bytes] = {}
    for path in files:
        # Never follow a linked file out of the explicitly selected source root.
        if not path.resolve().is_relative_to(source):
            raise ValueError(f"Source file leaves source directory: {path.name}")
        relative = path.relative_to(source).as_posix()
        data = path.read_bytes()
        kind = path.suffix.lower().lstrip(".") or "unknown"
        document = SourceDocument(
            id="source." + _digest(relative.encode("utf-8"))[:16], path=relative,
            sha256=_digest(data), bytes=len(data), format=kind, status="text_extracted",
        )
        documents.append(document)
        if kind not in {"md", "txt", "rtf", "pdf"}:
            visual = kind in {"png", "jpg", "jpeg", "webp", "tif", "tiff", "svg"}
            document.status = "review_required" if visual else "unsupported"
            document.issues.append(SourceIssue(
                code="visual_source" if visual else "unsupported_format",
                detail="Inspect the original image; no geography or text was extracted."
                if visual else "No reader is implemented; preserve and review this source.",
            ))
            continue
        class ReaderWarnings(logging.Handler):
            def emit(self, record: logging.LogRecord) -> None:
                document.issues.append(SourceIssue(code="reader_warning", detail=record.getMessage()))

        warnings = ReaderWarnings(level=logging.WARNING)
        pdf_logger = logging.getLogger("pypdf")
        try:
            pdf_logger.addHandler(warnings)
            pages = _text(data, kind)
        except ImportError:
            # Missing tool dependencies are an environment failure, not bad source.
            raise RuntimeError("Install locked development dependencies with uv sync --project engine-backend --locked") from None
        except Exception as exc:
            document.status = "error"
            document.issues.append(SourceIssue(code="extraction_failed", detail=f"{type(exc).__name__}: {exc}"))
            continue
        finally:
            pdf_logger.removeHandler(warnings)
        if kind in {"pdf", "rtf"}:
            document.status = "review_required"
            document.issues.append(SourceIssue(
                code="layout_review",
                detail="Inspect source layout, tables and graphics; plain text extraction does not certify their coverage.",
            ))
        output: list[str] = []
        line = 1
        for page, body in pages:
            body = body.replace("\r\n", "\n").replace("\r", "\n")
            if not body.endswith("\n"):
                body += "\n"
            if page is not None:
                output.append(f"[Source page {page}]\n")
                line += 1
            count = body.count("\n")
            document.units.append(SourceUnit(
                anchor=f"{document.id}:page:{page}" if page else f"{document.id}:text",
                page=page, line_start=line, line_end=line + count - 1,
                text_sha256=_digest(body.encode("utf-8")), characters=len(body),
            ))
            output.append(body)
            line += count
            if not body.strip():
                document.status = "review_required"
                document.issues.append(SourceIssue(code="no_text", page=page,
                    detail="No text extracted; may be blank or image-only. Visual inspection required; no automatic OCR performed."))
            elif page is not None and len(body.strip()) < 20:
                document.issues.append(SourceIssue(code="sparse_text", page=page,
                    detail="Only a small amount of text was extracted; a page number does not account for map or image content."))
            if "\ufffd" in body:
                document.status = "review_required"
                document.issues.append(SourceIssue(code="replacement_character", page=page,
                    detail="Replacement characters occur in extracted text; compare affected words with the source."))
        document.text_file = f"extracted/{relative}.txt"
        payloads[document.text_file] = "".join(output).encode("utf-8")
    used = {doc.format for doc in documents}
    dependencies = {name: version(name) for kind, name in (("pdf", "pypdf"), ("rtf", "striprtf")) if kind in used}
    inventory = SourceInventory(tools=dependencies, documents=documents)
    payloads["sources.json"] = (inventory.model_dump_json(indent=2) + "\n").encode("utf-8")
    return inventory, payloads


def check_output(output: Path, payloads: dict[str, bytes]) -> list[str]:
    mismatches = [name for name, data in payloads.items()
                  if not (output / name).is_file() or (output / name).read_bytes() != data]
    extracted = output / "extracted"
    if extracted.is_dir():
        mismatches.extend(p.relative_to(output).as_posix() for p in extracted.rglob("*")
                          if p.is_file() and p.relative_to(output).as_posix() not in payloads)
    return sorted(set(mismatches))


def write_output(source: Path, output: Path, payloads: dict[str, bytes]) -> None:
    if output.resolve().is_relative_to(source.resolve()):
        raise ValueError("Output must be outside the source directory to avoid importing generated text")
    for name, data in payloads.items():
        target = output / name
        if not target.resolve().is_relative_to(output.resolve()):
            raise ValueError(f"Generated path leaves output directory: {name}")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
