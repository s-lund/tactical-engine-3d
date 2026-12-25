"""JSON character and save stores. Backend owns the files; visualizer is a form."""

from __future__ import annotations

import os
import json
from datetime import datetime, timezone
from functools import wraps
from pathlib import Path
from threading import RLock
from uuid import uuid4

from models import CharacterRecord, SaveRecord, SaveSummary, WorldSnapshot, SavedParty
from storage_records import RecordUnavailable, read_record, record_path, read_transaction, writable_record

_inventory_lock = RLock()


def _serialized(method):
    @wraps(method)
    def call(*args, **kwargs):
        with _inventory_lock:
            return method(*args, **kwargs)
    return call


def default_root() -> Path:
    env = os.environ.get("ENGINE_DATA_DIR")
    if env:
        return Path(env)
    return Path(__file__).resolve().parent / "data"


class JsonStore:
    def __init__(self, root: Path | None = None) -> None:
        self.root = root if root is not None else default_root()
        self.characters_dir = self.root / "characters"
        self.saves_dir = self.root / "saves"
        self.parties_dir = self.root / "parties"
        self.characters_dir.mkdir(parents=True, exist_ok=True)
        self.saves_dir.mkdir(parents=True, exist_ok=True)
        self.parties_dir.mkdir(parents=True, exist_ok=True)
        self._recover_inventory()
        self._recover_party()

    @_serialized
    def _recover_party(self) -> None:
        journal = self.root / 'party-transaction.json'
        if not journal.exists():
            return
        data = read_transaction(journal, {'party': SavedParty, 'save': SaveRecord})
        party, save = data['party'], data['save']
        party_path = writable_record(record_path(self.parties_dir, party.id), SavedParty)
        save_path = writable_record(record_path(self.saves_dir, save.id), SaveRecord)
        self._replace_json(party_path, party.model_dump_json(indent=2))
        self._replace_json(save_path, save.model_dump_json(indent=2))
        journal.unlink()

    @_serialized
    def commit_party(self, party: SavedParty, save: SaveRecord) -> None:
        """Journal commits the party and its checkpoint together; recover after interruption."""
        self._recover_party()
        writable_record(record_path(self.parties_dir, party.id), SavedParty)
        writable_record(record_path(self.saves_dir, save.id), SaveRecord)
        self._replace_json(self.root / 'party-transaction.json', json.dumps({
            'party': party.model_dump(), 'save': save.model_dump()}))
        try:
            self._recover_party()
        except OSError:
            pass  # Durable journal is the commit point; next read rolls forward.

    @_serialized
    def list_parties(self) -> list[SavedParty]:
        self._recover_party()
        return sorted((read_record(p, SavedParty)
            for p in self.parties_dir.glob('*.json')), key=lambda p: p.updated_at, reverse=True)

    @_serialized
    def get_party(self, party_id: str) -> SavedParty:
        self._recover_party()
        if not party_id or any(c in party_id for c in '/\\:') or party_id in {'.', '..'}:
            raise KeyError(party_id)
        path = record_path(self.parties_dir, party_id)
        if not path.is_file():
            raise KeyError(party_id)
        return read_record(path, SavedParty)

    @_serialized
    def put_party(self, party: SavedParty) -> SavedParty:
        self._recover_party()
        self._replace_json(writable_record(record_path(self.parties_dir, party.id), SavedParty), party.model_dump_json(indent=2))
        return party

    @staticmethod
    def _replace_json(path: Path, text: str) -> None:
        temporary = path.with_suffix(".json.tmp")
        with temporary.open('w', encoding='utf-8') as stream:
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        temporary.replace(path)

    @_serialized
    def _recover_inventory(self) -> None:
        journal = self.root / "inventory-transaction.json"
        if not journal.exists():
            return
        data = read_transaction(journal, {'character': CharacterRecord, 'save': SaveRecord})
        character, save = data['character'], data['save']
        character_path = writable_record(record_path(self.characters_dir, character.id), CharacterRecord)
        save_path = writable_record(record_path(self.saves_dir, save.id), SaveRecord)
        self._replace_json(character_path, character.model_dump_json(indent=2))
        self._replace_json(save_path, save.model_dump_json(indent=2))
        journal.unlink()

    @_serialized
    def commit_stash_transfer(self, character: CharacterRecord, save: SaveRecord) -> None:
        """One durable commit point for moving an item between two owners."""
        self._recover_inventory()
        journal = self.root / "inventory-transaction.json"
        writable_record(record_path(self.characters_dir, character.id), CharacterRecord)
        writable_record(record_path(self.saves_dir, save.id), SaveRecord)
        self._replace_json(journal, json.dumps({
            "character": character.model_dump(), "save": save.model_dump(),
        }))
        # Once journal replacement succeeds, the transfer is committed. A failed
        # materialization is rolled forward on the next read or process start.
        try:
            self._recover_inventory()
        except OSError:
            pass

    @_serialized
    def list_characters(self) -> list[CharacterRecord]:
        self._recover_inventory()
        records = [self._read_character(path) for path in self.characters_dir.glob("*.json")]
        records.sort(key=lambda item: item.name.lower())
        return records

    @_serialized
    def get_character(self, character_id: str) -> CharacterRecord:
        self._recover_inventory()
        path = record_path(self.characters_dir, character_id)
        if not path.is_file():
            raise KeyError(character_id)
        return self._read_character(path)

    @_serialized
    def put_character(self, record: CharacterRecord) -> CharacterRecord:
        self._recover_inventory()
        path = record_path(self.characters_dir, record.id)
        self._replace_json(writable_record(path, CharacterRecord), record.model_dump_json(indent=2))
        return record

    @_serialized
    def delete_character(self, character_id: str) -> None:
        self._recover_inventory()
        path = record_path(self.characters_dir, character_id)
        if not path.is_file():
            raise KeyError(character_id)
        path.unlink()

    @_serialized
    def list_saves(self) -> list[SaveSummary]:
        self._recover_inventory()
        self._recover_party()
        summaries: list[SaveSummary] = []
        for path in self.saves_dir.glob("*.json"):
            try:
                record = self._read_save(path)
            except RecordUnavailable as exc:
                # Do not trust metadata from records that failed validation.
                # A damaged checkpoint must not hide other, healthy saves.
                summaries.append(SaveSummary(
                    id=path.stem, title=path.stem, scenario_id="",
                    scenario_title="", updated_at="", unavailable_reason=str(exc),
                ))
                continue
            summaries.append(
                SaveSummary(
                    id=record.id,
                    title=record.title,
                    scenario_id=record.scenario_id,
                    scenario_title=_scenario_title(record.scenario_id),
                    party_names=record.party_names,
                    updated_at=record.updated_at,
                    party_id=record.party_id,
                    party_name=record.party_snapshot.name if record.party_snapshot else None,
                )
            )
        summaries.sort(key=lambda item: (item.unavailable_reason is None, item.updated_at, item.id), reverse=True)
        return summaries

    @_serialized
    def get_save(self, save_id: str) -> SaveRecord:
        self._recover_inventory()
        self._recover_party()
        path = record_path(self.saves_dir, save_id)
        if not path.is_file():
            raise KeyError(save_id)
        return self._read_save(path)

    @_serialized
    def put_save(self, record: SaveRecord) -> SaveRecord:
        self._recover_inventory()
        self._recover_party()
        path = record_path(self.saves_dir, record.id)
        self._replace_json(writable_record(path, SaveRecord), record.model_dump_json(indent=2))
        return record

    @_serialized
    def delete_save(self, save_id: str) -> None:
        self._recover_inventory()
        self._recover_party()
        path = record_path(self.saves_dir, save_id)
        if not path.is_file():
            raise KeyError(save_id)
        path.unlink()

    def _read_character(self, path: Path) -> CharacterRecord:
        return read_record(path, CharacterRecord)

    def _read_save(self, path: Path) -> SaveRecord:
        return read_record(path, SaveRecord)


def _scenario_title(scenario_id: str) -> str:
    from srd.character import SCENARIOS

    for item in SCENARIOS:
        if item["id"] == scenario_id:
            return str(item["title"])
    return scenario_id


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def new_save_id() -> str:
    return str(uuid4())


_store: JsonStore | None = None


def get_store() -> JsonStore:
    global _store
    if _store is None:
        _store = JsonStore()
    return _store


def set_store(store: JsonStore | None) -> None:
    global _store
    _store = store


def snapshot_ok(world: WorldSnapshot | None) -> None:
    if world is None:
        raise ValueError("This save has no world checkpoint.")
    if world.mode == "combat":
        raise ValueError("Cannot load a mid-combat snapshot.")
