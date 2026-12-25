"""Validate an authored source coverage ledger against its extracted evidence.

This checks traceability and declared coverage counts, not semantic fidelity.
Interpretation, source precedence and playable scope remain reviewed decisions.
"""

from __future__ import annotations

from collections import Counter
from hashlib import sha256
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from adventure.source_intake import SourceInventory


class SourceRef(BaseModel):
    model_config = ConfigDict(extra="forbid")
    document: str
    source_sha256: str
    line_start: int = Field(ge=1)
    line_end: int = Field(ge=1)
    excerpt_sha256: str


class DocumentReview(BaseModel):
    model_config = ConfigDict(extra="forbid")
    document: str
    source_sha256: str
    role: Literal["primary_text", "comparison", "map_reference", "external_context"]
    review: str


class CoverageEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    kind: str
    title: str
    source: SourceRef
    stage: Literal["opening", "later", "context", "external_dependency"]
    needs: list[str] = Field(default_factory=list)
    notes: str = ""


class SourceReview(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal[1] = 1
    campaign_id: str
    reviewer: str
    expected_counts: dict[str, int]
    documents: list[DocumentReview]
    entries: list[CoverageEntry]


def validate_review(review: SourceReview, inventory: SourceInventory, output: Path) -> list[str]:
    errors: list[str] = []
    documents = {d.path: d for d in inventory.documents}
    reviewed = [d.document for d in review.documents]
    if len(reviewed) != len(set(reviewed)) or set(reviewed) != set(documents):
        errors.append("Document review must account for each source file exactly once")
    for row in review.documents:
        document = documents.get(row.document)
        if document and row.source_sha256 != document.sha256:
            errors.append(f"Stale document review: {row.document}")
    ids = [row.id for row in review.entries]
    if len(ids) != len(set(ids)):
        errors.append("Duplicate coverage IDs")
    if dict(Counter(row.kind for row in review.entries)) != review.expected_counts:
        errors.append("Coverage counts differ from the reviewed expected counts")
    for row in review.entries:
        ref = row.source
        document = documents.get(ref.document)
        if not document or not document.text_file:
            errors.append(f"{row.id}: reference has no extracted document")
            continue
        if ref.source_sha256 != document.sha256:
            errors.append(f"{row.id}: source digest changed; re-review required")
        text_path = output / document.text_file
        if not text_path.is_file():
            errors.append(f"{row.id}: extracted file missing")
            continue
        # Intake anchors count LF, not Unicode separators or RTF form feeds.
        body = text_path.read_bytes().decode("utf-8")
        lines = body.split("\n")
        if lines[-1] == "":
            lines.pop()
        if ref.line_end < ref.line_start or ref.line_end > len(lines):
            errors.append(f"{row.id}: invalid source line span")
            continue
        excerpt = "".join(line + "\n" for line in lines[ref.line_start - 1:ref.line_end])
        if sha256(excerpt.encode()).hexdigest() != ref.excerpt_sha256:
            errors.append(f"{row.id}: source excerpt changed; re-review required")
    return errors
