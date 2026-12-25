"""Reviewed authoring assets; resolve presentation only, before executable IR.

Voice direction is inert metadata. No synthesis, locale selection or model calls.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterator
from pathlib import Path
from typing import Annotated, Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

TEXT_ROOT = Path(__file__).resolve().parents[2] / "content" / "text"
Identifier = Annotated[str, Field(pattern=r"^[a-z][a-z0-9_.-]*$")]
NonEmpty = Annotated[str, Field(min_length=1, pattern=r"\S")]
Kind = Literal["dialogue", "narration", "document", "ending", "label", "message"]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, populate_by_name=True)


class VoiceDirection(StrictModel):
    speech_register: NonEmpty = Field(alias="register")
    cadence: NonEmpty
    # Locale-specific creative direction, not a provider/voice selection.
    accents: dict[str, NonEmpty] = Field(default_factory=dict)
    pronunciation: dict[str, NonEmpty] = Field(default_factory=dict)


class SpeakerProfile(StrictModel):
    id: Identifier
    role: Literal["character", "narrator"]
    characterization: NonEmpty
    voice: VoiceDirection


class Delivery(StrictModel):
    intention: NonEmpty
    emotion: NonEmpty = "neutral"
    intensity: Literal["restrained", "moderate", "strong"] = "restrained"
    direction: NonEmpty
    addressee: str | None = None


class Review(StrictModel):
    status: Literal["draft", "approved"] = "draft"
    digest: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")
    record: NonEmpty


class TextAsset(StrictModel):
    id: Identifier
    kind: Kind
    text: NonEmpty
    speaker: Identifier | None = None
    delivery: Delivery | None = None
    context: NonEmpty
    source: NonEmpty
    review: Review

    @model_validator(mode="after")
    def speech_identity(self) -> TextAsset:
        if self.kind == "dialogue" and (not self.speaker or not self.delivery):
            raise ValueError(f"{self.id}: dialogue needs speaker and delivery")
        if self.delivery and not self.speaker:
            raise ValueError(f"{self.id}: delivery needs a speaker")
        return self


class TextCatalog(StrictModel):
    schema_version: Literal[1]
    id: Identifier
    source_locale: Literal["en"]  # English-only runtime in this increment.
    speakers: list[SpeakerProfile] = Field(default_factory=list)
    assets: list[TextAsset]

    @model_validator(mode="after")
    def identities(self) -> TextCatalog:
        for label, rows in (("speaker", self.speakers), ("text", self.assets)):
            ids = [row.id for row in rows]
            if len(ids) != len(set(ids)):
                raise ValueError(f"{self.id}: duplicate {label} ID")
        speakers = {row.id: row for row in self.speakers}
        for asset in self.assets:
            if asset.speaker and asset.speaker not in speakers:
                raise ValueError(f"{asset.id}: unknown speaker {asset.speaker}")
            if asset.kind == "dialogue" and speakers[asset.speaker].role != "character":
                raise ValueError(f"{asset.id}: dialogue needs a character profile")
        return self

    def digest(self, asset: TextAsset) -> str:
        """Review/derivative input identity, independent of YAML formatting.

        Includes speaker and delivery direction so future translations/recordings
        can detect stale inputs without changing the stable text ID.
        """
        speaker = next((p.model_dump(by_alias=True) for p in self.speakers if p.id == asset.speaker), None)
        payload = {"schema_version": self.schema_version, "catalog": self.id,
                   "source_locale": self.source_locale, "speaker": speaker,
                   "asset": asset.model_dump(exclude={"review"})}
        encoded = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        return hashlib.sha256(encoded.encode("utf-8")).hexdigest()

    def require_approved(self) -> None:
        for asset in self.assets:
            if asset.review.status != "approved":
                raise ValueError(f"{asset.id}: text is not approved")
            if asset.review.digest != self.digest(asset):
                raise ValueError(f"{asset.id}: stale text review; review changed text/context/voice")


class UniqueLoader(yaml.SafeLoader):
    """YAML duplicate keys must not silently overwrite authored content."""


def _unique_mapping(loader: UniqueLoader, node: yaml.MappingNode, deep: bool = False) -> dict:
    result = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if key in result:
            raise ValueError(f"Duplicate YAML key: {key}")
        result[key] = loader.construct_object(value_node, deep=deep)
    return result


UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _unique_mapping)


def read_yaml(path: Path) -> Any:
    return yaml.load(path.read_text(encoding="utf-8"), Loader=UniqueLoader)


def load_catalog(name: str, root: Path = TEXT_ROOT, *, approved: bool = True) -> TextCatalog:
    # No path traversal or arbitrary file reads through adventure metadata.
    import re
    if not isinstance(name, str) or not re.fullmatch(r"[a-z][a-z0-9_-]*", name):
        raise ValueError(f"Invalid text catalog name: {name!r}")
    catalog = TextCatalog.model_validate(read_yaml(root / f"{name}.yaml"))
    if catalog.id != name:
        raise ValueError(f"Text catalog identity mismatch: {name}")
    if approved:
        catalog.require_approved()
    return catalog


# Explicit presentation slots. '*' means a list element; never match an arbitrary
# nested key called 'text' inside executable effects. Extend with a consumer/test.
TEXT_SLOTS: dict[str, set[str]] = {
    "adventure.title": {"label"},
    "quests.*.title": {"label"},
    "quests.*.hook": {"narration"},
    "quests.*.objectives.*.summary": {"label", "message"},
    "locations.*.name": {"label"},
    "locations.*.description_seed": {"narration"},
    "actors.*.name": {"label"},
    "actors.*.knowledge.*.text": {"message"},
    "actors.*.dialogue.nodes.*.line": {"dialogue"},
    "actors.*.dialogue.nodes.*.options.*.label": {"label"},
    "items.*.name": {"label"},
    "items.*.document_text": {"document"},
    "sites.*.name": {"label"},
    "clues.*.text": {"message"},
    "outcomes.*.epilogue": {"ending"},
    "completion_vignettes.*.text": {"ending"},
}


def walk_slots(payload: Any, pattern: str = "", address: str = "$") -> Iterator[tuple[str, str, Any]]:
    """Yield supported fields with stable owner IDs for migration diagnostics."""
    if isinstance(payload, dict):
        for key, value in payload.items():
            child = f"{pattern}.{key}" if pattern else key
            location = f"{address}.{key}"
            if child in TEXT_SLOTS:
                yield location, child, value
            else:
                yield from walk_slots(value, child, location)
    elif isinstance(payload, list):
        for index, value in enumerate(payload):
            identity = value.get("id", index) if isinstance(value, dict) else index
            yield from walk_slots(value, f"{pattern}.*", f"{address}[{identity}]")


def resolve_text_assets(payload: dict, root: Path = TEXT_ROOT) -> dict:
    """Compile references to existing string fields, leaving game authority intact."""
    name = payload.get("text_catalog")
    catalog = load_catalog(name, root) if name is not None else None
    assets = {a.id: a for a in catalog.assets} if catalog else {}
    profiles = {p.id: p for p in catalog.speakers} if catalog else {}
    actor_ids = {a.get("id") for a in payload.get("actors", [])}

    def resolve(value: Any, path: str = "", parent: dict | None = None) -> Any:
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
