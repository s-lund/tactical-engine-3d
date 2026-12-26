"""Diamond-only Work reconciliation for reviewed Revivify integration.

Revivify p159 / Dead p180, rules/SRD_CC_v5.2.pdf; see NOTICE. This adapter
adds no eligibility, material source, clock, consent or body authority. Shared
production hooks are a separately reviewed proposal, owned by the integrator.
"""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from copy import deepcopy
from dataclasses import dataclass, fields, is_dataclass, replace
from enum import Enum
import hashlib
import json
import math
from pathlib import PurePath
import random
from types import BuiltinFunctionType, FunctionType, MethodType
from typing import Annotated, TYPE_CHECKING
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

if TYPE_CHECKING:
    import random
    from adventure.composition_current import Program
    from adventure.district import Work
    from adventure.district_state import State
    from game import GameSession
    from game_c5_revivify_quiet_scene import QuietSceneReplaySource


class RevivalDiamondDebit(BaseModel):
    """A value acknowledgement of one genuine successful consent attempt."""
    model_config = ConfigDict(extra='forbid', frozen=True)
    attempt_id: str
    death_event_id: str
    caster_id: str
    target_id: str
    before: Annotated[int, Field(strict=True, ge=1)]
    after: Annotated[int, Field(strict=True, ge=0)]

    @model_validator(mode='after')
    def one_actual_diamond(self):
        if self.after != self.before - 1:
            raise ValueError('one_actual_revival_diamond_required')
        if any(str(UUID(value)) != value for value in (self.attempt_id, self.death_event_id)):
            raise ValueError('actual_revival_identity_required')
        return self


@dataclass(frozen=True)
class _Binding:
    work: Work
    program: Program
    game: GameSession
    state: State
    rng: random.Random
    acknowledgements: dict[str, RevivalDiamondDebit]
    replay_proofs: set[str]
    replay_baselines: dict[str, RevivalReplayBaseline]
    quiet: bool
    instance: str
    revision: int
    carried: dict


@dataclass(frozen=True)
class RevivalReplayBaseline:
    """Actual server capture, never a client-provided serialized baseline."""
    state: State
    acknowledgements: dict[str, RevivalDiamondDebit]
    rng_state: tuple
    value_pin: str
    quiet_scene_source: QuietSceneReplaySource | None = None


_active = ContextVar('actual_revival_dispatch', default=None)


def _diamond_count(record):
    from models import CharacterRecord
    if not isinstance(record, CharacterRecord):
        raise ValueError('actual_revival_record_required')
    total = 0
    for item in record.carried:
        if item.id == 'diamond_300gp':
            if type(item.qty) is not int or item.qty < 0:
                raise ValueError('actual_nonnegative_diamond_stack_required')
            total += item.qty
    return total


def _carried(records):
    return {key: [item.model_dump(mode='json') for item in record.carried]
            for key, record in records.items()}


def _checked_debit(value):
    if (type(value) is not RevivalDiamondDebit
            or set(value.__dict__) != set(RevivalDiamondDebit.model_fields)
            or value.__pydantic_extra__
            or RevivalDiamondDebit.model_validate(value.model_dump()) != value):
        raise ValueError('actual_checked_revival_debit_required')
    return value


def _binding(game):
    binding = _active.get()
    if binding is None:
        return None
    work = binding.work
    if (binding.game is not game or work.state is not binding.state
            or work.rng is not binding.rng or game.rng is not binding.rng
            or work.revival_debit_acknowledgements is not binding.acknowledgements
            or work.revival_replay_proofs is not binding.replay_proofs
            or work.revival_replay_baselines is not binding.replay_baselines
            or work.state.instance_id != binding.instance
            or work.state.revision != binding.revision
            or game._native_corpse_stamps is not work.state.native_corpse_stamps
            or (work.revival_game if binding.quiet else work.game) is not game):
        raise ValueError('actual_revival_work_program_rng_binding_required')
    return binding


@contextmanager
def revival_dispatch(work, program, game, *, quiet=False):
    """Bind only the genuine caller-owned speculative Work around dispatch."""
    from adventure.composition_current import Program
    from adventure.district import Work
    from game import GameSession
    if (_active.get() is not None or not isinstance(work, Work)
            or not isinstance(program, Program) or not isinstance(game, GameSession)
            or program.id != work.state.package_id
            or type(quiet) is not bool or game.rng is not work.rng
            or (work.revival_game if quiet else work.game) is not game
            or type(work.revival_debit_acknowledgements) is not dict
            or type(work.revival_replay_proofs) is not set
            or type(work.revival_replay_baselines) is not dict):
        raise ValueError('actual_revival_dispatch_required')
    for key, record in work.state.party.records.items():
        if key != record.id:
            raise ValueError('actual_revival_record_owner_required')
        _diamond_count(record)
    for key, debit in work.revival_debit_acknowledgements.items():
        if key != _checked_debit(debit).attempt_id:
            raise ValueError('actual_revival_acknowledgement_owner_required')
    if any(type(proof) is not str or len(proof) != 64 for proof in work.revival_replay_proofs):
        raise ValueError('actual_revival_replay_proofs_required')
    binding = _Binding(work, program, game, work.state, work.rng,
        work.revival_debit_acknowledgements, work.revival_replay_proofs,
        work.revival_replay_baselines, quiet,
        work.state.instance_id, work.state.revision, _carried(work.state.party.records))
    token = _active.set(binding)
    try:
        _binding(game)
        yield
        reconcile_revival_debits(game)
        _retire_replay_captures(game, binding)
    finally:
        _active.reset(token)


def prepare_revival_debit(game, attempt):
    """Read-only preflight after the original spell/body/consent guards."""
    binding = _binding(game)
    if binding is None:
        return None  # Preserve the original standalone Game consumer.
    from game_c5_revivify import RevivalAttempt
    if not isinstance(attempt, RevivalAttempt):
        raise ValueError('actual_revival_attempt_required')
    if attempt.attempt_id in binding.acknowledgements:
        raise ValueError('revival_attempt_already_paid')
    ledger = getattr(game, '_revival_material_debits', ())
    if type(ledger) is not tuple:
        raise ValueError('actual_revival_debit_ledger_required')
    seen = set()
    for row in ledger:
        _checked_debit(row)
        if row.attempt_id in seen or binding.acknowledgements.get(row.attempt_id) != row:
            raise ValueError('actual_acknowledged_revival_history_required')
        seen.add(row.attempt_id)
    record = binding.work.state.party.records.get(attempt.caster_id)
    arena_record = game._revival_records.get(attempt.caster_id)
    target = game.units.get(attempt.target_id)
    witness = game._body_witness(target) if target is not None else None
    if (record is None or arena_record is None or game.consumable_stock is None
            or game.consumable_stock.characters.get(attempt.caster_id) is not arena_record
            or witness is None or witness.stamp.death_event_id != attempt.death_event_id
            or _diamond_count(record) != _diamond_count(arena_record)):
        raise ValueError('actual_current_revival_material_owner_required')
    before = _diamond_count(record)
    return RevivalDiamondDebit(attempt_id=attempt.attempt_id,
        death_event_id=attempt.death_event_id, caster_id=attempt.caster_id,
        target_id=attempt.target_id, before=before, after=before-1)


def record_revival_debit(game, debit):
    """Record values only after the genuine deterministic revival succeeds."""
    if debit is None:
        return
    _binding(game)
    _checked_debit(debit)
    ledger = getattr(game, '_revival_material_debits', ())
    if type(ledger) is not tuple or any(row.attempt_id == debit.attempt_id for row in ledger):
        raise ValueError('actual_unique_revival_debit_required')
    game._revival_material_debits = (*ledger, debit)


def reconcile_revival_debits(game):
    """Preflight all values, then debit only current owner diamonds once."""
    binding = _binding(game)
    if binding is None:
        raise ValueError('actual_revival_dispatch_required')
    ledger = getattr(game, '_revival_material_debits', ())
    if type(ledger) is not tuple:
        raise ValueError('actual_revival_debit_ledger_required')
    records = binding.work.state.party.records
    expected = json.loads(json.dumps(binding.carried))
    planned, seen = [], set()
    for debit in ledger:
        _checked_debit(debit)
        if debit.attempt_id in seen:
            raise ValueError('actual_unique_revival_debit_required')
        seen.add(debit.attempt_id)
        acknowledged = binding.acknowledgements.get(debit.attempt_id)
        if acknowledged is not None:
            if _checked_debit(acknowledged) != debit:
                raise ValueError('revival_debit_acknowledgement_changed')
            continue
        record, arena_record = records.get(debit.caster_id), game._revival_records.get(debit.caster_id)
        target = game.units.get(debit.target_id)
        if (record is None or arena_record is None or target is None
                or target.dead or target.hp != 1 or _diamond_count(arena_record) != debit.after
                or debit.target_id in game._native_corpse_stamps):
            raise ValueError('genuine_successful_revival_debit_required')
        rows = expected[debit.caster_id]
        count = sum(row['qty'] for row in rows if row['id'] == 'diamond_300gp')
        if count != debit.before:
            raise ValueError('current_revival_diamond_baseline_changed')
        consumed = None
        for row in rows:
            if row['id'] == 'diamond_300gp' and row['qty'] > 0:
                row['qty'] -= 1
                consumed = row
                break
        expected[debit.caster_id] = [row for row in rows if row is not consumed or row['qty']]
        current = _diamond_count(record)
        if current not in (debit.before, debit.after):
            raise ValueError('current_revival_diamond_delta_changed')
        planned.append((debit, record, current == debit.before))
    actual = _carried(records)
    # Combat still holds the pre-debit current Record; quiet may have paid it
    # directly. Both value forms are checked without relying on Record identity.
    for key in actual:
        admitted = expected[key] if binding.quiet else binding.carried[key]
        if actual[key] != admitted and not (binding.quiet and actual[key] == binding.carried[key]):
            raise ValueError('current_revival_carried_values_changed')
    for debit, record, subtract in planned:
        if subtract:
            diamond = next(item for item in record.carried if item.id == 'diamond_300gp' and item.qty > 0)
            diamond.qty -= 1
            record.carried = [item for item in record.carried if item is not diamond or item.qty > 0]
        binding.acknowledgements[debit.attempt_id] = debit


_FP_INT_TOKENS = {i: f'I{i};'.encode('ascii') for i in range(-64, 1024)}
_FP_S_LEN = tuple(f'S{i}:'.encode('ascii') for i in range(256))
_FP_O_TOK = tuple(f'O{i}:'.encode('ascii') for i in range(4096))
_FP_R_TOK = tuple(f'R{i};'.encode('ascii') for i in range(4096))
_FP_D_LEN = tuple(f'D{i}:'.encode('ascii') for i in range(256))
_FP_L_LEN = tuple(f'L{i}:'.encode('ascii') for i in range(256))
_FP_T_LEN = tuple(f'T{i}:'.encode('ascii') for i in range(256))
_FP_U_LEN = tuple(f'{i}:'.encode('ascii') for i in range(256))
_FP_LABELS: dict[type, bytes] = {}
_FP_KIND_CACHE: dict[type, int] = {}
_FP_STR_CACHE: dict[str, bytes] = {}
_FP_MODEL_META_CACHE: dict[tuple[type, tuple[str, ...]], tuple] = {}


def _replay_fingerprint(snapshot):
    """Pin the complete actual arena graph, including aliases/excluded fields.

    Only replay-proof bookkeeping on Work is excluded to avoid recursively
    pinning receipts inside receipts. State, acknowledgement values, owners,
    geometry, effects, pending resume and all source facts remain included.
    Callables retain actual identity; deepcopy does not mint a new callback.
    """
    from adventure.district import Work
    memo = {}
    labels = _FP_LABELS
    kind_cache = _FP_KIND_CACHE
    str_cache = _FP_STR_CACHE
    model_meta_cache = _FP_MODEL_META_CACHE
    chunks: list[bytes] = []
    append = chunks.append
    int_tokens = _FP_INT_TOKENS
    s_len = _FP_S_LEN
    o_tok = _FP_O_TOK
    r_tok = _FP_R_TOK
    d_len = _FP_D_LEN
    l_len = _FP_L_LEN
    t_len = _FP_T_LEN
    u_len = _FP_U_LEN
    _type = type
    _len = len
    _id = id

    def encode_str_token(text: str) -> bytes:
        cached = str_cache.get(text)
        if cached is not None:
            return cached
        raw = text.encode('utf-8', 'surrogatepass')
        n = _len(raw)
        tok = (s_len[n] if n < 256 else f'S{n}:'.encode('ascii')) + raw
        if n <= 128 and _len(str_cache) < 32768:
            str_cache[text] = tok
        return tok

    def put_label(cls):
        encoded = labels.get(cls)
        if encoded is None:
            raw = (cls.__module__ + '.' + cls.__qualname__).encode('utf-8')
            encoded = f'{_len(raw)}:'.encode('ascii') + raw
            if _len(labels) < 4096:
                labels[cls] = encoded
        append(encoded)

    def put_str(text: str):
        append(encode_str_token(text))

    def get_model_meta(cls):
        mf = cls.__pydantic_fields__ if ('model_fields' not in cls.__dict__ and hasattr(cls, '__pydantic_fields__')) else cls.model_fields
        meta_key = (cls, tuple(mf))
        meta = model_meta_cache.get(meta_key)
        if meta is not None:
            return meta[0], mf, meta[1], meta[2], meta[3], meta[4], meta[5]
        encoded_label = labels.get(cls)
        if encoded_label is None:
            raw = (cls.__module__ + '.' + cls.__qualname__).encode('utf-8')
            encoded_label = f'{_len(raw)}:'.encode('ascii') + raw
            if _len(labels) < 4096:
                labels[cls] = encoded_label
        pm_header = b'PM' + encoded_label
        n_mf = _len(mf)
        d_hdr = d_len[n_mf] if n_mf < 256 else f'D{n_mf}:'.encode('ascii')
        sorted_keys = sorted(mf)
        key_pairs = tuple((k, encode_str_token(k)) for k in sorted_keys)
        mf_frozenset = frozenset(sorted_keys)
        if n_mf == 0:
            full_fset_blob = b'U0:;'
        else:
            u_hdr = u_len[n_mf] if n_mf < 256 else f'{n_mf}:'.encode('ascii')
            full_fset_blob = b'U' + u_hdr + b''.join(kb for _, kb in key_pairs) + b';'
        if _len(model_meta_cache) < 2048:
            model_meta_cache[meta_key] = (pm_header, n_mf, d_hdr, key_pairs, mf_frozenset, full_fset_blob)
        return pm_header, mf, n_mf, d_hdr, key_pairs, mf_frozenset, full_fset_blob

    def _classify(t):
        if issubclass(t, Enum):
            k = 1
        elif issubclass(t, PurePath):
            k = 2
        elif issubclass(t, bytes):
            k = 3
        elif issubclass(t, (FunctionType, BuiltinFunctionType, type)):
            k = 4
        elif issubclass(t, BaseModel):
            k = 5
        elif issubclass(t, MethodType):
            k = 6
        elif issubclass(t, random.Random):
            k = 7
        elif issubclass(t, dict):
            k = 8
        elif issubclass(t, (list, tuple)):
            k = 9
        elif issubclass(t, (set, frozenset)):
            k = 10
        else:
            k = 0
        kind_cache[t] = k
        return k

    def walk(value):
        if value is None:
            append(b'N;')
            return
        t = _type(value)
        if t is str:
            cached = str_cache.get(value)
            if cached is not None:
                append(cached)
                return
            raw = value.encode('utf-8', 'surrogatepass')
            n = _len(raw)
            tok = (s_len[n] if n < 256 else f'S{n}:'.encode('ascii')) + raw
            if n <= 128:
                str_cache[value] = tok
            append(tok)
            return
        if t is int:
            tok = int_tokens.get(value)
            append(tok if tok is not None else f'I{value};'.encode('ascii'))
            return
        if t is bool:
            append(b'B1;' if value else b'B0;')
            return
        if t is float:
            if not math.isfinite(value):
                raise ValueError('finite_revival_replay_value_required')
            append(f'F{value!r};'.encode('ascii'))
            return
        if t is dict:
            identity = _id(value)
            existing = memo.get(identity)
            if existing is not None:
                idx = existing[0]
                append(r_tok[idx] if idx < 4096 else f'R{idx};'.encode('ascii'))
                return
            number = _len(memo)
            memo[identity] = (number, value)
            append(o_tok[number] if number < 4096 else f'O{number}:'.encode('ascii'))
            n = _len(value)
            if n == 0:
                append(b'D0:;')
                return
            if n == 1:
                k, v = next(iter(value.items()))
                append(b'D1:')
                walk(k)
                walk(v)
                append(b';')
                return
            all_str = True
            for k in value:
                if _type(k) is not str:
                    all_str = False
                    break
            if all_str:
                keys = sorted(value)
                append(d_len[n] if n < 256 else f'D{n}:'.encode('ascii'))
                for key in keys:
                    append(encode_str_token(key))
                    walk(value[key])
            else:
                keys = sorted(value, key=lambda key: (_type(key).__name__, repr(key)))
                append(d_len[n] if n < 256 else f'D{n}:'.encode('ascii'))
                for key in keys:
                    walk(key)
                    walk(value[key])
            append(b';')
            return
        if t is list:
            identity = _id(value)
            existing = memo.get(identity)
            if existing is not None:
                idx = existing[0]
                append(r_tok[idx] if idx < 4096 else f'R{idx};'.encode('ascii'))
                return
            number = _len(memo)
            memo[identity] = (number, value)
            append(o_tok[number] if number < 4096 else f'O{number}:'.encode('ascii'))
            n = _len(value)
            append(l_len[n] if n < 256 else f'L{n}:'.encode('ascii'))
            for item in value:
                walk(item)
            append(b';')
            return
        if t is tuple:
            identity = _id(value)
            existing = memo.get(identity)
            if existing is not None:
                idx = existing[0]
                append(r_tok[idx] if idx < 4096 else f'R{idx};'.encode('ascii'))
                return
            number = _len(memo)
            memo[identity] = (number, value)
            append(o_tok[number] if number < 4096 else f'O{number}:'.encode('ascii'))
            n = _len(value)
            append(t_len[n] if n < 256 else f'T{n}:'.encode('ascii'))
            for item in value:
                walk(item)
            append(b';')
            return
        if t is set or t is frozenset:
            identity = _id(value)
            existing = memo.get(identity)
            if existing is not None:
                idx = existing[0]
                append(r_tok[idx] if idx < 4096 else f'R{idx};'.encode('ascii'))
                return
            number = _len(memo)
            memo[identity] = (number, value)
            append(o_tok[number] if number < 4096 else f'O{number}:'.encode('ascii'))
            append(b'U' if t is set else b'V')
            n = _len(value)
            if n == 0:
                append(b'0:;')
                return
            all_str = True
            for item in value:
                if _type(item) is not str:
                    all_str = False
                    break
            if all_str:
                items = sorted(value)
                append(u_len[n] if n < 256 else f'{n}:'.encode('ascii'))
                for item in items:
                    append(encode_str_token(item))
            else:
                items = sorted(value, key=lambda item: (_type(item).__name__, repr(item)))
                append(u_len[n] if n < 256 else f'{n}:'.encode('ascii'))
                for item in items:
                    walk(item)
            append(b';')
            return
        kind = kind_cache.get(t)
        if kind is None:
            kind = _classify(t)
        if kind == 1:
            append(b'E')
            put_label(t)
            walk(value.value)
            append(b';')
            return
        if kind == 2:
            append(b'P')
            put_label(t)
            put_str(str(value))
            return
        if kind == 3:
            append(f'Y{_len(value)}:'.encode('ascii'))
            append(value)
            return
        if kind == 4:
            append(b'C')
            put_label(t)
            append(f'{_id(value)};'.encode('ascii'))
            return
        identity = _id(value)
        existing = memo.get(identity)
        if existing is not None:
            idx = existing[0]
            append(r_tok[idx] if idx < 4096 else f'R{idx};'.encode('ascii'))
            return
        number = _len(memo)
        memo[identity] = (number, value)  # Keep transient dict/state values alive.
        append(o_tok[number] if number < 4096 else f'O{number}:'.encode('ascii'))
        if kind == 5:
            raw_dict = value.__dict__
            pm_header, model_fields, n_mf, d_hdr, key_pairs, mf_frozenset, full_fset_blob = get_model_meta(t)
            if (value.__pydantic_extra__ or _len(raw_dict) != n_mf
                    or not (model_fields.keys() >= raw_dict.keys())):
                raise ValueError('checked_revival_replay_model_storage_required')
            append(pm_header)
            # Inline raw_dict traversal using pre-sorted, pre-encoded model field keys
            # when raw_dict is an exact dict not yet in memo.
            if _type(raw_dict) is dict:
                rd_id = _id(raw_dict)
                rd_existing = memo.get(rd_id)
                if rd_existing is not None:
                    ridx = rd_existing[0]
                    append(r_tok[ridx] if ridx < 4096 else f'R{ridx};'.encode('ascii'))
                else:
                    rd_num = _len(memo)
                    memo[rd_id] = (rd_num, raw_dict)
                    append(o_tok[rd_num] if rd_num < 4096 else f'O{rd_num}:'.encode('ascii'))
                    if n_mf == 0:
                        append(b'D0:;')
                    else:
                        append(d_hdr)
                        for fk, fkb in key_pairs:
                            append(fkb)
                            walk(raw_dict[fk])
                        append(b';')
            else:
                walk(raw_dict)
            priv = value.__pydantic_private__
            if priv is None:
                append(b'N;')
            else:
                walk(priv)
            fset = value.__pydantic_fields_set__
            if _type(fset) is set and fset == mf_frozenset:
                fs_id = _id(fset)
                fs_existing = memo.get(fs_id)
                if fs_existing is not None:
                    fidx = fs_existing[0]
                    append(r_tok[fidx] if fidx < 4096 else f'R{fidx};'.encode('ascii'))
                else:
                    fs_num = _len(memo)
                    memo[fs_id] = (fs_num, fset)
                    append(o_tok[fs_num] if fs_num < 4096 else f'O{fs_num}:'.encode('ascii'))
                    append(full_fset_blob)
            else:
                walk(fset)
            append(b';')
            return
        if kind == 6:
            append(b'M')
            walk(value.__func__)
            walk(value.__self__)
            append(b';')
            return
        if kind == 7:
            append(b'G')
            put_label(t)
            walk(value.getstate())
            append(b';')
            return
        if kind == 8:
            keys = (sorted(value) if all(_type(k) is str for k in value)
                    else sorted(value, key=lambda key: (_type(key).__name__, repr(key))))
            append(b'DS')
            put_label(t)
            n = _len(keys)
            append(u_len[n] if n < 256 else f'{n}:'.encode('ascii'))
            for key in keys:
                walk(key)
                walk(value[key])
            append(b';')
            return
        if kind == 9:
            append(b'Q')
            put_label(t)
            n = _len(value)
            append(u_len[n] if n < 256 else f'{n}:'.encode('ascii'))
            for item in value:
                walk(item)
            append(b';')
            return
        if kind == 10:
            append(b'US')
            put_label(t)
            items = (sorted(value) if all(_type(item) is str for item in value)
                     else sorted(value, key=lambda item: (_type(item).__name__, repr(item))))
            n = _len(items)
            append(u_len[n] if n < 256 else f'{n}:'.encode('ascii'))
            for item in items:
                walk(item)
            append(b';')
            return
        if hasattr(value, '__dict__'):
            values = dict(value.__dict__)
            if isinstance(value, Work):
                values.pop('revival_replay_proofs', None)
                values.pop('revival_replay_baselines', None)
            append(b'A')
            put_label(t)
            walk(values)
            append(b';')
            return
        if is_dataclass(value):
            append(b'K')
            put_label(t)
            walk({field.name: getattr(value, field.name) for field in fields(value)})
            append(b';')
            return
        raise ValueError('supported_actual_revival_replay_value_required')

    walk(snapshot)
    return hashlib.sha256(b''.join(chunks)).hexdigest()


def _mutable_replay_pin(value):
    from adventure.program_identity import mutable_graph_digest
    return mutable_graph_digest(value)


def _baseline_value_pin(state, acknowledgements, rng_state, quiet_scene_source=None):
    # Revision/instance are current caller CAS/fork metadata. A real pending
    # replay restores physical values while retaining that caller's owner/epoch.
    normalized = state.model_copy(deep=True)
    normalized.instance_id, normalized.revision = 'actual_replay_owner_metadata', 0
    values=(normalized,acknowledgements,rng_state)
    if quiet_scene_source is not None:
        values=(*values,quiet_scene_source)
    return _mutable_replay_pin(values)


def _retire_replay_captures(game, binding):
    """Keep only the genuine outstanding optional-action baseline.

    Called after successful dispatch/reconciliation. Failure leaves its
    speculative retry receipts intact; the enclosing transaction decides
    publication. Consent and playback queues retain their original consumers.
    """
    resume = getattr(game, '_tactical_resume', None)
    if resume is None:
        binding.replay_baselines.clear()
        binding.replay_proofs.clear()
        return
    if type(resume) is not dict or type(resume.get('baseline')) is not dict:
        raise ValueError('genuine_revival_replay_baseline_required')
    key = _mutable_replay_pin(resume['baseline'])
    receipt = binding.replay_baselines.get(key)
    if key not in binding.replay_proofs or type(receipt) is not RevivalReplayBaseline:
        raise ValueError('genuine_revival_replay_baseline_required')
    binding.replay_baselines.clear()
    binding.replay_baselines[key] = receipt
    binding.replay_proofs.intersection_update({key})


def capture_revival_replay_snapshot(game, snapshot):
    binding = _binding(game)
    if binding is not None:
        key = _mutable_replay_pin(snapshot)
        state, acknowledgements, rng_state = deepcopy((binding.state,
            binding.acknowledgements, binding.rng.getstate()))
        from game_c5_revivify_quiet_scene import capture_quiet_scene_replay_source
        source=capture_quiet_scene_replay_source(game)
        receipt = RevivalReplayBaseline(state,acknowledgements,rng_state,
            _baseline_value_pin(state,acknowledgements,rng_state,source),source)
        old = binding.replay_baselines.get(key)
        if old is not None and old.value_pin != receipt.value_pin:
            raise ValueError('actual_revival_replay_capture_conflict')
        binding.replay_baselines[key] = receipt
        binding.replay_proofs.add(key)


def preflight_revival_restore(game, snapshot):
    binding = _binding(game)
    if binding is not None:
        key = _mutable_replay_pin(snapshot)
        receipt = binding.replay_baselines.get(key)
        if (key not in binding.replay_proofs or type(receipt) is not RevivalReplayBaseline
                or type(receipt.state.revision) is not int or receipt.state.revision < 0
                or receipt.state.package_id != binding.state.package_id
                or receipt.value_pin != _baseline_value_pin(receipt.state,
                    receipt.acknowledgements,receipt.rng_state,receipt.quiet_scene_source)):
            raise ValueError('genuine_revival_replay_baseline_required')
        from game_c5_revivify_quiet_scene import preflight_quiet_scene_replay_source
        preflight_quiet_scene_replay_source(game,receipt.quiet_scene_source,receipt.state)
        # Retain the admitted receipt outside the dictionary being replaced.
        binding.work._revival_restore_receipt = receipt


def rebind_revival_after_restore(game):
    """Reconnect an admitted speculative replay RNG and native stamp owner."""
    binding = _active.get()
    if binding is None:
        return
    if binding.game is not game or binding.work.state is not binding.state or binding.work.rng is not binding.rng:
        raise ValueError('actual_revival_work_program_rng_binding_required')
    receipt = getattr(binding.work,'_revival_restore_receipt',None)
    if (type(receipt) is not RevivalReplayBaseline
            or receipt.value_pin != _baseline_value_pin(receipt.state,
                receipt.acknowledgements,receipt.rng_state,receipt.quiet_scene_source)
            or game.rng.getstate() != receipt.rng_state):
        raise ValueError('genuine_revival_replay_restore_required')
    restored_state, restored_ack = deepcopy((receipt.state,receipt.acknowledgements))
    restored_state.instance_id, restored_state.revision = binding.instance, binding.revision
    # Keep the exact State object retained by District.combat's local variable.
    binding.state.__dict__.clear()
    binding.state.__dict__.update(restored_state.__dict__)
    binding.state.__pydantic_fields_set__ = restored_state.__pydantic_fields_set__
    binding.state.__pydantic_private__ = restored_state.__pydantic_private__
    binding.acknowledgements.clear()
    binding.acknowledgements.update(restored_ack)
    binding.rng.setstate(receipt.rng_state)
    game.rng = binding.rng
    game._native_corpse_stamps = binding.state.native_corpse_stamps
    if binding.quiet:
        caster = game._decision_data.get('attempt')
        caster_id = caster.caster_id if caster is not None else game.selected_unit_id
        for key, unit in binding.state.party.units.items():
            if key != caster_id:
                game.units[key] = unit
        game.consumable_stock.characters = dict(binding.state.party.records)
        game._bind_revival_authority(binding.state.party.records,
            elapsed_rounds=game._revival_clock_origin,
            corpse_stamps=binding.state.native_corpse_stamps,quiet=True)
    for name in ('_authored_object_owner','_monster_web_context'):
        owner = getattr(game,name,None)
        if owner is not None:
            setattr(game,name,replace(owner,program=binding.program,state=binding.state))
    from game_c5_revivify_quiet_scene import rebind_quiet_scene_after_canonical_restore
    rebind_quiet_scene_after_canonical_restore(game,receipt)
    from game_botanical_scene_elapsed import rebind_native_combat_after_revival_restore
    rebind_native_combat_after_revival_restore(game,receipt)
    del binding.work._revival_restore_receipt
    _binding(game)
