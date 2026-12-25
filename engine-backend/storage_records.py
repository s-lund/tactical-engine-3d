"""Versioned record reads and safe identifiers, shared by the JSON stores."""
import json
from copy import deepcopy
from pathlib import Path

from pydantic import ValidationError


class RecordUnavailable(ValueError):
    """A preserved record cannot be safely read by this engine version."""


def _complete_unit_shape(original, normalized):
    """Current durable bags cannot invent omitted HP, resources or nested keys."""
    if isinstance(normalized, dict):
        if not isinstance(original, dict) or original.keys() != normalized.keys():
            raise ValueError('incomplete_json_unit')
        for key in normalized:
            _complete_unit_shape(original[key], normalized[key])
    elif isinstance(normalized, list):
        if not isinstance(original, list) or len(original) != len(normalized):
            raise ValueError('incomplete_json_unit')
        for raw, parsed in zip(original, normalized):
            _complete_unit_shape(raw, parsed)


def migrate_json_unit_bags(value, *, kind):
    """BM26a JSON party/save schema 1→2; characters retain their schema 1.

    Schema one historically allowed sparse Unit rows; its explicit migration
    projects those old defaults plus the reviewed additions once. Schema-two
    durable bags require every serialized Unit key recursively. Damaged new
    records cannot be read as legacy data.
    This is copy-based and never rewrites the source file during a read.
    """
    from models import SCHEMA5_UNIT_DEFAULTS, Unit
    from game_c5_aid import validate_aid_units
    if not isinstance(value, dict):
        return value
    version = value.get('schema_version', 2)  # new model construction
    if type(version) is not int or version not in (1, 2):
        raise ValueError('unsupported_json_record_version')
    data = deepcopy(value)
    bags = []
    if kind == 'party':
        if version == 2 and 'schema_version' in value and 'combatants' not in data:
            raise ValueError('incomplete_json_unit_bag')
        bags.append(data.get('combatants'))
    elif kind == 'save':
        world = data.get('world')
        if isinstance(world, dict):
            if version == 2 and 'schema_version' in value and 'party_combatants' not in world:
                raise ValueError('incomplete_json_unit_bag')
            bags.append(world.get('party_combatants'))
        party = data.get('party_snapshot')
        if isinstance(party, dict):
            if version == 2 and party.get('schema_version', 1) != 2:
                raise ValueError('incompatible_json_party_snapshot')
            if version == 1:
                party = {**party, 'schema_version': party.get('schema_version', 1)}
            data['party_snapshot'] = migrate_json_unit_bags(party, kind='party')
    else:
        raise ValueError('unknown_json_record_kind')
    for bag in bags:
        if not isinstance(bag, dict):
            continue
        for uid, row in bag.items():
            if not isinstance(row, dict):  # already typed Unit during construction
                continue
            present = SCHEMA5_UNIT_DEFAULTS.keys() & row.keys()
            if version == 1:
                if present:
                    raise ValueError('invalid_v1_json_unit')
                bag[uid] = Unit.model_validate(
                    {**row, **deepcopy(SCHEMA5_UNIT_DEFAULTS)}).model_dump(mode='json')
            else:
                parsed = Unit.model_validate(row)
                validate_aid_units([parsed])
                normalized = parsed.model_dump(mode='json')
                _complete_unit_shape(row, normalized)
    for bag in bags:
        if isinstance(bag, dict):
            validate_aid_units(Unit.model_validate(row) if isinstance(row, dict) else row
                               for row in bag.values())
    data['schema_version'] = 2
    return data


def _payload_version(data, model):
    version = data.get('schema_version', 1)
    maximum = model.model_fields['schema_version'].default
    if type(version) is not int or not 1 <= version <= maximum:
        raise ValueError('Unsupported version')
    # Missing versions historically meant v1; make that interpretation explicit
    # before model validators whose omitted version means new construction.
    return {**data, 'schema_version': version}


def record_path(directory: Path, record_id: str) -> Path:
    if (not record_id or record_id in {'.', '..'} or
            any(char in record_id for char in '/\\:') or
            any(ord(char) < 32 for char in record_id)):
        raise KeyError(record_id)
    path = directory / f'{record_id}.json'
    if path.resolve().parent != directory.resolve():
        raise KeyError(record_id)
    return path


def read_record(path: Path, model):
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(data, dict):
            raise RecordUnavailable(f'{path.stem}: record is damaged; the file was preserved.')
        try:
            data = _payload_version(data, model)
        except ValueError as exc:
            raise RecordUnavailable(f'{path.stem}: unsupported record version {data.get("schema_version", 1)}; the file was preserved.') from exc
        record = model.model_validate(data)
        if record.id != path.stem:
            raise RecordUnavailable(f'{path.stem}: record identity does not match its file; the file was preserved.')
        return record
    except (json.JSONDecodeError, UnicodeError, ValidationError) as exc:
        raise RecordUnavailable(f'{path.stem}: record is damaged or incompatible; the file was preserved.') from exc


def writable_record(path: Path, model) -> Path:
    """Never replace a damaged/future record with a seemingly valid older copy."""
    if path.exists():
        read_record(path, model)
    return path


def read_transaction(path: Path, models: dict):
    """Validate every participant before materializing any part of a journal."""
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(data, dict):
            raise ValueError('Expected an object')
        records = {}
        for key, model in models.items():
            item = data[key]
            records[key] = model.model_validate(_payload_version(item, model))
        return records
    except (ValueError, KeyError, AttributeError, TypeError) as exc:
        raise RecordUnavailable(f'{path.name}: transaction is damaged or incompatible; all files were preserved.') from exc
