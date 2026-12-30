"""Separated immutable Program identity digesting with fail-closed storage guards.

Separates immutable ``Program`` definition validation/digesting from mutable
runtime work, factory-graph, and replay-state validation (R6 / H2a).

Design invariants:
- Never assume every ``_program_pin`` input is an immutable ``Program``.
  Mutable dictionary factory inputs (``_freeze_factory_graph`` /
  ``_factory_graph_unchanged``), ``Work``, ``State``, ``Unit``, ``GameSession``,
  ``random.Random``, and arbitrary tuples/collections always bypass the
  ``Program`` cache and compute a fresh ``_replay_fingerprint``.
- Never cache solely by ``id(program)`` or a revision counter. Every cached
  ``Program`` digest is paired with a compiled storage guard covering the
  entire reachable object graph (all classes, ``BaseModel`` storage dicts and
  Pydantic metadata, ``dataclass`` dicts/slots, ``dict`` keys/values, ``list``
  items, ``set`` items, ``Enum`` values, and ``PurePath`` values) verified by
  exact type and object identity (``is``) with strong references preventing
  ``id()`` recycling.
- Any in-place nested mutation, replaced child (even an equal clone), alias
  break, scalar type swap (``1`` vs ``True``, ``-0.0`` vs ``0.0``), Pydantic
  storage tampering, ``__class__`` swap, ``__getattribute__`` override, or
  callback/unsupported object causes immediate fail-closed invalidation or
  uncached fallback to a fresh ``_replay_fingerprint``.
"""
from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass, fields, is_dataclass
from enum import Enum
from inspect import getattr_static
import itertools
import math
from operator import attrgetter as _attrgetter, eq as _eq, is_ as _is
from pathlib import PurePath
import random
from threading import RLock
from types import (
    BuiltinFunctionType,
    FunctionType,
    GetSetDescriptorType,
    MemberDescriptorType,
    MethodType,
)
from typing import Any, Callable

from pydantic import BaseModel

from adventure.composition import Program

_EXACT_SCALARS = (type(None), bool, int, float, str, bytes)
_ORDINARY_DESCRIPTORS = (GetSetDescriptorType, MemberDescriptorType)
_DEFAULT_NODE_LIMIT = 100_000
_DEFAULT_CACHE_SIZE = 8
_get = object.__getattribute__
_chain_from_iterable = itertools.chain.from_iterable
_repeat = itertools.repeat
_dict_values = dict.values
_BASEMODEL_MODEL_FIELDS_DESC = BaseModel.__dict__.get("model_fields")
_ag_dict = _attrgetter("__dict__")
_ag_priv = _attrgetter("__pydantic_private__")
_ag_extra = _attrgetter("__pydantic_extra__")
_ag_fset = _attrgetter("__pydantic_fields_set__")
_ag_pfields = _attrgetter("__pydantic_fields__")


@dataclass(frozen=True, slots=True)
class ProgramIdentityStats:
    """Thread-safe observability counters for program identity digest calls."""

    program_hits: int
    program_misses: int
    program_invalidations: int
    program_uncacheable: int
    mutable_bypasses: int
    cache_entries: int


def _default_replay_fingerprint(value: Any) -> str:
    from game_c5_revivify_inventory_delta import _replay_fingerprint

    return _replay_fingerprint(value)


def _is_forbidden_runtime_object(value: Any) -> bool:
    """True for runtime/mutable-session or callable objects that must never enter a Program guard."""
    if callable(value) or isinstance(value, (random.Random, FunctionType, BuiltinFunctionType, MethodType, type)):
        return True
    from adventure.district import Work

    if isinstance(value, Work):
        return True
    return False


def is_program_definition(value: Any) -> bool:
    """True only for ``Program`` definition objects, never dicts or mutable runtime work."""
    return isinstance(value, Program)


def _has_ordinary_descriptors(cls: type, names: tuple[str, ...]) -> bool:
    if cls.__getattribute__ is not object.__getattribute__:
        return False
    for name in names:
        descriptor = getattr_static(cls, name, None)
        if hasattr(descriptor, "__get__") and type(descriptor) not in _ORDINARY_DESCRIPTORS:
            return False
    return True


def _slot_names_for_class(cls: type) -> tuple[str, ...]:
    names: list[str] = []
    seen: set[str] = set()
    for base in cls.__mro__:
        raw = base.__dict__.get("__slots__")
        if raw is None:
            continue
        if isinstance(raw, str):
            raw_slots = (raw,)
        else:
            raw_slots = tuple(raw)
        for slot in raw_slots:
            if slot in ("__dict__", "__weakref__") or slot in seen:
                continue
            seen.add(slot)
            names.append(slot)
    return tuple(names)


def _build_vectorized_columns(
    models,
    dict_dataclasses,
    dicts,
    lists,
    sets,
    model_fields_checks=(),
):
    m_objs = tuple(row[0] for row in models)
    m_types = tuple(row[1] for row in models)
    m_dicts = tuple(row[2] for row in models)
    m_priv = tuple(row[3] for row in models)
    m_extra = tuple(row[4] for row in models)
    m_fset = tuple(row[5] for row in models)

    dc_objs = tuple(row[0] for row in dict_dataclasses)
    dc_types = tuple(row[1] for row in dict_dataclasses)
    dc_dicts = tuple(row[2] for row in dict_dataclasses)

    d_objs = tuple(row[0] for row in dicts)
    d_lens = [row[1] for row in dicts]
    d_keys = tuple(k for row in dicts for k in row[2])
    d_vals = tuple(v for row in dicts for v in row[3])

    l_objs = tuple(row[0] for row in lists)
    l_lens = [row[1] for row in lists]
    l_items = tuple(v for row in lists for v in row[2])

    s_objs = tuple(row[0] for row in sets)
    s_lens = [row[1] for row in sets]
    s_items = tuple(v for row in sets for v in row[2])

    mf_classes = tuple(row[0] for row in model_fields_checks)
    mf_dicts = tuple(row[1] for row in model_fields_checks)
    mf_lens = tuple(row[2] for row in model_fields_checks)
    mf_keys = tuple(k for row in model_fields_checks for k in row[3])
    mf_vals = tuple(v for row in model_fields_checks for v in row[4])
    mf_fast = bool(
        mf_classes
        and _BASEMODEL_MODEL_FIELDS_DESC is not None
        and all(
            getattr_static(cls, "model_fields", None) is _BASEMODEL_MODEL_FIELDS_DESC
            and getattr(cls, "__pydantic_fields__", None) is mf_dict
            for cls, mf_dict in zip(mf_classes, mf_dicts)
        )
    )

    return (
        m_objs, m_types, m_dicts, m_priv, m_extra, m_fset,
        dc_objs, dc_types, dc_dicts,
        d_objs, d_lens, d_keys, d_vals,
        l_objs, l_lens, l_items,
        s_objs, s_lens, s_items,
        mf_fast, mf_classes, mf_dicts, mf_lens, mf_keys, mf_vals,
    )


def _check_vectorized_columns(
    checked_classes,
    model_fields_checks,
    vec,
    slot_dataclasses,
    enums,
    paths,
) -> bool:
    _type = type
    _len = len
    _all = all
    _map = map
    _is_fn = _is
    _eq_fn = _eq
    _get_fn = _get
    _obj_getattribute = object.__getattribute__
    _chain = _chain_from_iterable
    _rep = _repeat
    _dvals = _dict_values

    for cls in checked_classes:
        if cls.__getattribute__ is not _obj_getattribute:
            return False

    (
        m_objs, m_types, m_dicts, m_priv, m_extra, m_fset,
        dc_objs, dc_types, dc_dicts,
        d_objs, d_lens, d_keys, d_vals,
        l_objs, l_lens, l_items,
        s_objs, s_lens, s_items,
        mf_fast, mf_classes, mf_dicts, mf_lens, mf_keys, mf_vals,
    ) = vec

    if mf_fast:
        if BaseModel.__dict__.get("model_fields") is not _BASEMODEL_MODEL_FIELDS_DESC:
            return False
        for cls in mf_classes:
            if "model_fields" in cls.__dict__:
                return False
        if not (
            _all(_map(_is_fn, _map(_ag_pfields, mf_classes), mf_dicts))
            and _all(_map(_is_fn, _map(_type, mf_dicts), _rep(dict)))
            and _all(_map(_eq_fn, _map(_len, mf_dicts), mf_lens))
            and _all(_map(_is_fn, _chain(mf_dicts), mf_keys))
            and _all(_map(_is_fn, _chain(_map(_dvals, mf_dicts)), mf_vals))
        ):
            return False
    elif model_fields_checks:
        for cls, mf_dict, mf_len, mf_keys_row, mf_vals_row in model_fields_checks:
            current_mf = cls.model_fields
            if (
                current_mf is not mf_dict
                or _type(current_mf) is not dict
                or _len(current_mf) != mf_len
                or not (_all(_map(_is_fn, current_mf, mf_keys_row)) and _all(_map(_is_fn, current_mf.values(), mf_vals_row)))
            ):
                return False

    if m_objs and not (
        _all(_map(_is_fn, _map(_type, m_objs), m_types))
        and _all(_map(_is_fn, _map(_ag_dict, m_objs), m_dicts))
        and _all(_map(_is_fn, _map(_ag_priv, m_objs), m_priv))
        and _all(_map(_is_fn, _map(_ag_extra, m_objs), m_extra))
        and _all(_map(_is_fn, _map(_ag_fset, m_objs), m_fset))
    ):
        return False

    if dc_objs and not (
        _all(_map(_is_fn, _map(_type, dc_objs), dc_types))
        and _all(_map(_is_fn, _map(_ag_dict, dc_objs), dc_dicts))
    ):
        return False

    for obj, o_type, slot_pairs in slot_dataclasses:
        if _type(obj) is not o_type:
            return False
        for attr_name, expected_val in slot_pairs:
            if _get_fn(obj, attr_name) is not expected_val:
                return False

    _list = list
    if d_objs and not (
        _list(_map(_len, d_objs)) == d_lens
        and _all(_map(_is_fn, _chain(d_objs), d_keys))
        and _all(_map(_is_fn, _chain(_map(_dvals, d_objs)), d_vals))
    ):
        return False

    if s_objs and not (
        _list(_map(_len, s_objs)) == s_lens
        and _all(_map(_is_fn, _chain(s_objs), s_items))
    ):
        return False

    if l_objs and not (
        _list(_map(_len, l_objs)) == l_lens
        and _all(_map(_is_fn, _chain(l_objs), l_items))
    ):
        return False

    for enum_val, e_type, expected_inner in enums:
        if _type(enum_val) is not e_type or enum_val.value is not expected_inner:
            return False

    for path_val, p_type, expected_str in paths:
        if _type(path_val) is not p_type or str(path_val) != expected_str:
            return False

    return True


@dataclass(frozen=True, slots=True)
class ProgramStorageGuard:
    """Compiled full-graph storage verifier for a ``Program`` object.

    Holds strong references to every guarded container and leaf value so that
    no object ``id()`` in the guarded graph can be recycled while this guard
    remains cached. ``unchanged()`` runs in tight C-accelerated identity loops
    and fails closed (returns ``False``) on any structural, type, alias, or
    value modification anywhere in the graph.
    """

    root: Program
    root_type: type
    node_count: int
    checked_classes: tuple[type, ...]
    model_fields_checks: tuple[tuple[type, dict[str, Any], int, tuple[Any, ...], tuple[Any, ...]], ...]
    models: tuple[tuple[BaseModel, type, dict[str, Any], Any, Any, set[str]], ...]
    dict_dataclasses: tuple[tuple[Any, type, dict[str, Any]], ...]
    slot_dataclasses: tuple[tuple[Any, type, tuple[tuple[str, Any], ...]], ...]
    dicts: tuple[tuple[dict[Any, Any], int, tuple[Any, ...], tuple[Any, ...]], ...]
    lists: tuple[tuple[list[Any], int, tuple[Any, ...]], ...]
    sets: tuple[tuple[set[Any], int, tuple[Any, ...]], ...]
    enums: tuple[tuple[Enum, type, Any], ...]
    paths: tuple[tuple[PurePath, type, str], ...]
    _vec: tuple[Any, ...] = ()

    def unchanged(self) -> bool:
        """Return True iff every reachable object, type, alias, and value is untouched."""
        if type(self.root) is not self.root_type:
            return False
        return _check_vectorized_columns(
            self.checked_classes,
            self.model_fields_checks,
            self._vec,
            self.slot_dataclasses,
            self.enums,
            self.paths,
        )


def compile_program_storage_guard(
    program: Program,
    *,
    node_limit: int = _DEFAULT_NODE_LIMIT,
) -> ProgramStorageGuard | None:
    """Compile a full-graph storage guard for ``program``, or return ``None`` to fail closed.

    Returns ``None`` whenever ``program`` is not a ``Program`` instance, exceeds
    ``node_limit``, contains non-finite floats, contains forbidden runtime or
    callable objects (``Work``, ``random.Random``, functions, methods, types),
    contains container subclasses, uses custom ``__getattribute__`` or custom
    descriptors, or has invalid Pydantic storage.
    """
    if not is_program_definition(program):
        return None
    if type(node_limit) is not int or not 1 <= node_limit <= 250_000:
        return None

    seen: set[int] = set()
    checked_classes_seen: set[type] = set()
    checked_classes: list[type] = []
    model_fields_seen: set[type] = set()
    model_fields_checks: list[tuple[type, dict[str, Any], int, tuple[Any, ...], tuple[Any, ...]]] = []
    models: list[tuple[BaseModel, type, dict[str, Any], Any, Any, set[str]]] = []
    dict_dataclasses: list[tuple[Any, type, dict[str, Any]]] = []
    slot_dataclasses: list[tuple[Any, type, tuple[tuple[str, Any], ...]]] = []
    dicts: list[tuple[dict[Any, Any], int, tuple[Any, ...], tuple[Any, ...]]] = []
    lists: list[tuple[list[Any], int, tuple[Any, ...]]] = []
    sets: list[tuple[set[Any], int, tuple[Any, ...]]] = []
    enums: list[tuple[Enum, type, Any]] = []
    paths: list[tuple[PurePath, type, str]] = []

    mf_by_type: dict[type, dict[str, Any]] = {}
    pydantic_attrs = (
        "__dict__",
        "__pydantic_private__",
        "__pydantic_extra__",
        "__pydantic_fields_set__",
    )
    _type = type
    _len = len
    _id = id
    _exact_scalars = _EXACT_SCALARS
    seen_add = seen.add
    pending: list[Any] = [program]
    pending_pop = pending.pop
    pending_extend = pending.extend
    pending_append = pending.append
    while pending:
        value = pending_pop()
        v_type = _type(value)
        if v_type in _exact_scalars:
            if v_type is float and not math.isfinite(value):
                return None
            continue

        vid = _id(value)
        if vid in seen:
            continue
        seen_add(vid)
        if _len(seen) > node_limit:
            return None

        if v_type is dict:
            keys = tuple(value.keys())
            vals = tuple(value.values())
            dicts.append((value, _len(value), keys, vals))
            pending_extend(keys)
            pending_extend(vals)
            continue

        if v_type is list:
            items = tuple(value)
            lists.append((value, _len(value), items))
            pending_extend(items)
            continue

        if v_type is tuple:
            pending_extend(value)
            continue

        if v_type is set:
            items = tuple(value)
            sets.append((value, _len(value), items))
            pending_extend(items)
            continue

        if v_type is frozenset:
            pending_extend(value)
            continue

        if _is_forbidden_runtime_object(value):
            return None

        if isinstance(value, Enum):
            inner = value.value
            enums.append((value, v_type, inner))
            pending_append(inner)
            continue

        if isinstance(value, PurePath):
            paths.append((value, v_type, str(value)))
            if hasattr(value, "__dict__"):
                if v_type not in checked_classes_seen:
                    if not _has_ordinary_descriptors(v_type, ("__dict__",)):
                        return None
                    checked_classes_seen.add(v_type)
                    checked_classes.append(v_type)
                raw_dict = _get(value, "__dict__")
                if _type(raw_dict) is not dict:
                    return None
                dict_dataclasses.append((value, v_type, raw_dict))
                pending_append(raw_dict)
            continue

        if isinstance(value, BaseModel):
            if v_type not in checked_classes_seen:
                if not _has_ordinary_descriptors(v_type, pydantic_attrs):
                    return None
                checked_classes_seen.add(v_type)
                checked_classes.append(v_type)
            raw_dict = _get(value, "__dict__")
            private = _get(value, "__pydantic_private__")
            extra = _get(value, "__pydantic_extra__")
            fields_set = _get(value, "__pydantic_fields_set__")
            model_fields = mf_by_type.get(v_type)
            if model_fields is None:
                model_fields = v_type.model_fields
                if _type(model_fields) is not dict:
                    return None
                mf_by_type[v_type] = model_fields
            if (
                _type(raw_dict) is not dict
                or _type(fields_set) is not set
                or extra
                or _len(raw_dict) != _len(model_fields)
                or not (model_fields.keys() >= raw_dict.keys())
            ):
                return None
            if v_type not in model_fields_seen:
                model_fields_seen.add(v_type)
                model_fields_checks.append(
                    (v_type, model_fields, _len(model_fields), tuple(model_fields.keys()), tuple(model_fields.values()))
                )
            models.append((value, v_type, raw_dict, private, extra, fields_set))
            pending_extend((raw_dict, private, extra, fields_set))
            continue

        if is_dataclass(value) and not isinstance(value, type):
            has_dict = hasattr(value, "__dict__")
            slot_names = _slot_names_for_class(v_type)
            if v_type not in checked_classes_seen:
                attr_names = (("__dict__",) if has_dict else ()) + slot_names
                if not attr_names:
                    attr_names = tuple(f.name for f in fields(value))
                if not _has_ordinary_descriptors(v_type, attr_names):
                    return None
                checked_classes_seen.add(v_type)
                checked_classes.append(v_type)
            if has_dict:
                raw_dict = _get(value, "__dict__")
                if _type(raw_dict) is not dict:
                    return None
                dict_dataclasses.append((value, v_type, raw_dict))
                pending_append(raw_dict)
            if slot_names:
                try:
                    slot_pairs = tuple((name, _get(value, name)) for name in slot_names)
                except AttributeError:
                    return None
                slot_dataclasses.append((value, v_type, slot_pairs))
                for _, slot_val in slot_pairs:
                    pending_append(slot_val)
            continue

        # Any unfamiliar object type (including container subclasses, callable
        # objects, custom descriptors, or runtime handles) fails closed.
        return None

    return ProgramStorageGuard(
        root=program,
        root_type=_type(program),
        node_count=_len(seen),
        checked_classes=tuple(checked_classes),
        model_fields_checks=tuple(model_fields_checks),
        models=tuple(models),
        dict_dataclasses=tuple(dict_dataclasses),
        slot_dataclasses=tuple(slot_dataclasses),
        dicts=tuple(dicts),
        lists=tuple(lists),
        sets=tuple(sets),
        enums=tuple(enums),
        paths=tuple(paths),
        _vec=_build_vectorized_columns(models, dict_dataclasses, dicts, lists, sets, model_fields_checks),
    )


@dataclass(frozen=True, slots=True)
class _CachedProgramEntry:
    root: Program
    guard: ProgramStorageGuard
    digest: str


class ProgramIdentityCache:
    """Bounded, thread-safe verified digest cache for immutable ``Program`` graphs.

    Never returns a cached digest without first confirming ``entry.root is program``
    and ``entry.guard.unchanged()``. Non-``Program`` values are rejected from the
    cache and always routed to ``mutable_graph_digest``.
    """

    def __init__(self, *, max_entries: int = _DEFAULT_CACHE_SIZE, node_limit: int = _DEFAULT_NODE_LIMIT):
        if type(max_entries) is not int or max_entries < 1:
            raise ValueError("program_identity_cache_size_required")
        self._max_entries = max_entries
        self._node_limit = node_limit
        self._lock = RLock()
        self._entries: OrderedDict[int, _CachedProgramEntry] = OrderedDict()
        self._program_hits = 0
        self._program_misses = 0
        self._program_invalidations = 0
        self._program_uncacheable = 0
        self._mutable_bypasses = 0

    def stats(self) -> ProgramIdentityStats:
        with self._lock:
            return ProgramIdentityStats(
                program_hits=self._program_hits,
                program_misses=self._program_misses,
                program_invalidations=self._program_invalidations,
                program_uncacheable=self._program_uncacheable,
                mutable_bypasses=self._mutable_bypasses,
                cache_entries=len(self._entries),
            )

    def reset_stats(self) -> None:
        with self._lock:
            self._program_hits = 0
            self._program_misses = 0
            self._program_invalidations = 0
            self._program_uncacheable = 0
            self._mutable_bypasses = 0

    def clear(self) -> None:
        with self._lock:
            self._entries.clear()

    def mutable_digest(self, value: Any, *, digest_fn: Callable[[Any], str] | None = None) -> str:
        """Always compute an uncached fresh digest for mutable runtime/work graphs."""
        compute = _default_replay_fingerprint if digest_fn is None else digest_fn
        with self._lock:
            self._mutable_bypasses += 1
        return compute(value)

    def program_digest(self, program: Program, *, digest_fn: Callable[[Any], str] | None = None) -> str:
        """Return the exact ``_replay_fingerprint`` digest for a ``Program``.

        Reuses a cached digest only after proving the entire reachable object
        graph is unchanged via ``ProgramStorageGuard.unchanged()``. Any mutation
        evicts the stale entry and recomputes a fresh digest.
        """
        if not is_program_definition(program):
            return self.mutable_digest(program, digest_fn=digest_fn)

        compute = _default_replay_fingerprint if digest_fn is None else digest_fn
        key = id(program)
        invalidated = False

        with self._lock:
            entry = self._entries.get(key)
            if entry is not None and entry.root is program:
                try:
                    still_unchanged = entry.guard.unchanged()
                except (AttributeError, RuntimeError, TypeError):
                    still_unchanged = False
                if still_unchanged:
                    self._entries.move_to_end(key)
                    self._program_hits += 1
                    return entry.digest
                # Fail closed: evict stale guard immediately on detected mutation.
                self._entries.pop(key, None)
                self._program_invalidations += 1
                invalidated = True

        if invalidated:
            # Do not spend compilation cost on an object that just mutated;
            # compute fresh authoritative digest and return immediately.
            return compute(program)

        # Compile guard BEFORE hashing, then re-verify AFTER hashing so a
        # concurrent mutation during hashing cannot pair a new guard with an
        # old digest (eliminates TOCTOU).
        guard = compile_program_storage_guard(program, node_limit=self._node_limit)
        digest = compute(program)
        with self._lock:
            self._program_misses += 1
            if guard is None:
                self._program_uncacheable += 1
                return digest
            try:
                clean = guard.unchanged()
            except (AttributeError, RuntimeError, TypeError):
                clean = False
            if not clean:
                self._program_invalidations += 1
                return compute(program)
            self._entries[key] = _CachedProgramEntry(root=program, guard=guard, digest=digest)
            self._entries.move_to_end(key)
            while len(self._entries) > self._max_entries:
                self._entries.popitem(last=False)
            return digest

    def pin(self, value: Any, *, digest_fn: Callable[[Any], str] | None = None) -> str:
        """Unified drop-in pin helper separating ``Program`` definitions from mutable inputs."""
        if is_program_definition(value):
            return self.program_digest(value, digest_fn=digest_fn)
        return self.mutable_digest(value, digest_fn=digest_fn)


_DEFAULT_CACHE = ProgramIdentityCache()
_GUARD_CACHE_LOCK = RLock()
_PROGRAM_GUARD_CACHE: OrderedDict[int, tuple[Program, ProgramStorageGuard]] = OrderedDict()
_GUARD_CACHE_MAX = 16


@dataclass(frozen=True, slots=True)
class GraphStorageGuard:
    """Compiled columnar storage verifier for arbitrary closed object graphs.

    Shares the same C-accelerated identity verification model as
    ``ProgramStorageGuard`` without requiring the root to be a ``Program``.
    Fails closed (returns ``False``) on any structural, type, alias, scalar-type,
    signed-zero, extra/private Pydantic storage, or nested container mutation.
    """

    node_count: int
    checked_classes: tuple[type, ...]
    model_fields_checks: tuple[tuple[type, dict[str, Any], int, tuple[Any, ...], tuple[Any, ...]], ...]
    models: tuple[tuple[BaseModel, type, dict[str, Any], Any, Any, set[str]], ...]
    dict_dataclasses: tuple[tuple[Any, type, dict[str, Any]], ...]
    slot_dataclasses: tuple[tuple[Any, type, tuple[tuple[str, Any], ...]], ...]
    dicts: tuple[tuple[dict[Any, Any], int, tuple[Any, ...], tuple[Any, ...]], ...]
    lists: tuple[tuple[list[Any], int, tuple[Any, ...]], ...]
    sets: tuple[tuple[set[Any], int, tuple[Any, ...]], ...]
    enums: tuple[tuple[Enum, type, Any], ...]
    paths: tuple[tuple[PurePath, type, str], ...]
    sub_guards: tuple[Any, ...] = ()
    _vec: tuple[Any, ...] = ()

    def unchanged(self) -> bool:
        for sub in self.sub_guards:
            if not sub.unchanged():
                return False
        return _check_vectorized_columns(
            self.checked_classes,
            self.model_fields_checks,
            self._vec,
            self.slot_dataclasses,
            self.enums,
            self.paths,
        )


def get_or_compile_program_storage_guard(
    program: Program,
    *,
    node_limit: int = _DEFAULT_NODE_LIMIT,
) -> ProgramStorageGuard | None:
    """Return a verified compiled ``ProgramStorageGuard`` without altering cache stats."""
    if not is_program_definition(program):
        return None
    key = id(program)
    with _GUARD_CACHE_LOCK:
        cached = _PROGRAM_GUARD_CACHE.get(key)
        if cached is not None and cached[0] is program:
            guard = cached[1]
            try:
                ok = guard.unchanged()
            except (AttributeError, RuntimeError, TypeError):
                ok = False
            if ok:
                _PROGRAM_GUARD_CACHE.move_to_end(key)
                # Too large for this caller, but still right for the others: keep it.
                return guard if guard.node_count <= node_limit else None
            _PROGRAM_GUARD_CACHE.pop(key, None)
    guard = compile_program_storage_guard(program, node_limit=node_limit)
    if guard is None:
        return None
    try:
        if not guard.unchanged():
            return None
    except (AttributeError, RuntimeError, TypeError):
        return None
    with _GUARD_CACHE_LOCK:
        _PROGRAM_GUARD_CACHE[key] = (program, guard)
        _PROGRAM_GUARD_CACHE.move_to_end(key)
        while len(_PROGRAM_GUARD_CACHE) > _GUARD_CACHE_MAX:
            _PROGRAM_GUARD_CACHE.popitem(last=False)
    return guard


def compile_graph_storage_guard(
    roots: tuple[Any, ...] | list[Any],
    *,
    node_limit: int = _DEFAULT_NODE_LIMIT,
    max_node_limit: int = 100_000,
    reuse_program_guard: bool = True,
    strict_models: bool = False,
    allow_enums_and_paths: bool = False,
) -> GraphStorageGuard | None:
    """Compile a columnar storage guard for arbitrary closed roots, or return ``None``."""
    if type(node_limit) is not int or not 1 <= node_limit <= max_node_limit:
        return None

    seen: set[int] = set()
    checked_classes_seen: set[type] = set()
    checked_classes: list[type] = []
    model_fields_seen: set[type] = set()
    model_fields_checks: list[tuple[type, dict[str, Any], int, tuple[Any, ...], tuple[Any, ...]]] = []
    models: list[tuple[BaseModel, type, dict[str, Any], Any, Any, set[str]]] = []
    dict_dataclasses: list[tuple[Any, type, dict[str, Any]]] = []
    slot_dataclasses: list[tuple[Any, type, tuple[tuple[str, Any], ...]]] = []
    dicts: list[tuple[dict[Any, Any], int, tuple[Any, ...], tuple[Any, ...]]] = []
    lists: list[tuple[list[Any], int, tuple[Any, ...]]] = []
    sets: list[tuple[set[Any], int, tuple[Any, ...]]] = []
    enums: list[tuple[Enum, type, Any]] = []
    paths: list[tuple[PurePath, type, str]] = []
    sub_guards: list[Any] = []
    extra_nodes = 0

    mf_by_type: dict[type, dict[str, Any]] = {}
    pydantic_attrs = (
        "__dict__",
        "__pydantic_private__",
        "__pydantic_extra__",
        "__pydantic_fields_set__",
    )
    _type = type
    _len = len
    _id = id
    _exact_scalars = _EXACT_SCALARS
    seen_add = seen.add
    arena_geom_type = None
    get_geom_guard = None
    if reuse_program_guard:
        from adventure.botanical_navigation import ArenaGeometry as _ArenaGeometry, _get_cached_arena_geometry_guard as _get_geom_guard
        arena_geom_type = _ArenaGeometry
        get_geom_guard = _get_geom_guard

    pending: list[Any] = list(roots)
    pending_pop = pending.pop
    pending_extend = pending.extend
    pending_append = pending.append
    while pending:
        value = pending_pop()
        v_type = _type(value)
        if v_type in _exact_scalars:
            continue

        vid = _id(value)
        if vid in seen:
            continue
        seen_add(vid)
        if _len(seen) + extra_nodes > node_limit:
            return None

        if v_type is dict:
            keys = tuple(value.keys())
            vals = tuple(value.values())
            dicts.append((value, _len(value), keys, vals))
            pending_extend(keys)
            pending_extend(vals)
            continue

        if v_type is list:
            items = tuple(value)
            lists.append((value, _len(value), items))
            pending_extend(items)
            continue

        if v_type is tuple:
            pending_extend(value)
            continue

        if v_type is set:
            items = tuple(value)
            sets.append((value, _len(value), items))
            pending_extend(items)
            continue

        if v_type is frozenset:
            pending_extend(value)
            continue

        if reuse_program_guard:
            if v_type is arena_geom_type:
                geom_guard = get_geom_guard(value)
                if geom_guard is not None and _len(seen) - 1 + extra_nodes + geom_guard.node_count <= node_limit:
                    sub_guards.append(geom_guard)
                    extra_nodes += geom_guard.node_count - 1
                    continue
            if is_program_definition(value):
                program_guard = get_or_compile_program_storage_guard(value, node_limit=node_limit)
                if program_guard is not None and _len(seen) - 1 + extra_nodes + program_guard.node_count <= node_limit:
                    sub_guards.append(program_guard)
                    extra_nodes += program_guard.node_count - 1
                    continue

        if allow_enums_and_paths and isinstance(value, Enum):
            inner = value.value
            enums.append((value, v_type, inner))
            pending_append(inner)
            continue

        if allow_enums_and_paths and isinstance(value, PurePath):
            paths.append((value, v_type, str(value)))
            if hasattr(value, "__dict__"):
                if v_type not in checked_classes_seen:
                    if not _has_ordinary_descriptors(v_type, ("__dict__",)):
                        return None
                    checked_classes_seen.add(v_type)
                    checked_classes.append(v_type)
                raw_dict = _get(value, "__dict__")
                if _type(raw_dict) is not dict:
                    return None
                dict_dataclasses.append((value, v_type, raw_dict))
                pending_append(raw_dict)
            continue

        if isinstance(value, BaseModel):
            if v_type not in checked_classes_seen:
                if not _has_ordinary_descriptors(v_type, pydantic_attrs):
                    return None
                checked_classes_seen.add(v_type)
                checked_classes.append(v_type)
            raw_dict = _get(value, "__dict__")
            private = _get(value, "__pydantic_private__")
            extra = _get(value, "__pydantic_extra__")
            fields_set = _get(value, "__pydantic_fields_set__")
            model_fields = mf_by_type.get(v_type)
            if model_fields is None:
                model_fields = v_type.model_fields
                if _type(model_fields) is not dict:
                    return None
                mf_by_type[v_type] = model_fields
            if _type(raw_dict) is not dict or _type(fields_set) is not set:
                return None
            if strict_models and (
                extra
                or _len(raw_dict) != _len(model_fields)
                or not (model_fields.keys() >= raw_dict.keys())
            ):
                return None
            if v_type not in model_fields_seen:
                model_fields_seen.add(v_type)
                model_fields_checks.append(
                    (v_type, model_fields, _len(model_fields), tuple(model_fields.keys()), tuple(model_fields.values()))
                )
            models.append((value, v_type, raw_dict, private, extra, fields_set))
            pending_extend((raw_dict, private, extra, fields_set))
            continue

        if is_dataclass(value) and not isinstance(value, type):
            has_dict = hasattr(value, "__dict__")
            slot_names = _slot_names_for_class(v_type)
            if v_type not in checked_classes_seen:
                attr_names = (("__dict__",) if has_dict else ()) + slot_names
                if not attr_names:
                    attr_names = tuple(f.name for f in fields(value))
                if not _has_ordinary_descriptors(v_type, attr_names):
                    return None
                checked_classes_seen.add(v_type)
                checked_classes.append(v_type)
            if has_dict:
                raw_dict = _get(value, "__dict__")
                if _type(raw_dict) is not dict:
                    return None
                dict_dataclasses.append((value, v_type, raw_dict))
                pending_append(raw_dict)
            if slot_names:
                try:
                    slot_pairs = tuple((name, _get(value, name)) for name in slot_names)
                except AttributeError:
                    return None
                slot_dataclasses.append((value, v_type, slot_pairs))
                for _, slot_val in slot_pairs:
                    pending_append(slot_val)
            continue

        return None

    return GraphStorageGuard(
        node_count=_len(seen) + extra_nodes,
        checked_classes=tuple(checked_classes),
        model_fields_checks=tuple(model_fields_checks),
        models=tuple(models),
        dict_dataclasses=tuple(dict_dataclasses),
        slot_dataclasses=tuple(slot_dataclasses),
        dicts=tuple(dicts),
        lists=tuple(lists),
        sets=tuple(sets),
        enums=tuple(enums),
        paths=tuple(paths),
        sub_guards=tuple(sub_guards),
        _vec=_build_vectorized_columns(models, dict_dataclasses, dicts, lists, sets, model_fields_checks),
    )


def program_definition_digest(program: Program, *, digest_fn: Callable[[Any], str] | None = None) -> str:
    """Compute or verify-and-reuse the exact ``_replay_fingerprint`` digest of a ``Program``."""
    return _DEFAULT_CACHE.program_digest(program, digest_fn=digest_fn)


def mutable_graph_digest(value: Any, *, digest_fn: Callable[[Any], str] | None = None) -> str:
    """Compute a fresh, never-cached ``_replay_fingerprint`` digest for mutable runtime graphs."""
    return _DEFAULT_CACHE.mutable_digest(value, digest_fn=digest_fn)


def program_or_work_pin(value: Any, *, digest_fn: Callable[[Any], str] | None = None) -> str:
    """Route ``Program`` definitions to guarded digesting and all other inputs to fresh hashing."""
    return _DEFAULT_CACHE.pin(value, digest_fn=digest_fn)


def program_identity_stats() -> ProgramIdentityStats:
    """Return current observability counters for the default ``ProgramIdentityCache``."""
    return _DEFAULT_CACHE.stats()


def reset_program_identity_stats() -> None:
    """Reset observability counters without clearing cached guards."""
    _DEFAULT_CACHE.reset_stats()


def clear_program_identity_cache() -> None:
    """Clear all cached guards from the default ``ProgramIdentityCache``."""
    _DEFAULT_CACHE.clear()
    with _GUARD_CACHE_LOCK:
        _PROGRAM_GUARD_CACHE.clear()
