"""`copy.deepcopy` for the engine's own state, with the same result in less time.

Every campaign action works on a private copy of the fight, so a refused action
cannot leak into the live one. Those copies hold tens of thousands of small
values, and most of the time of `copy.deepcopy` is the function call for each of
them. This module walks exact dicts, lists, tuples, sets, ordinary Pydantic models
and plain objects itself. Everything else (random generators, enums, methods,
slots, classes with their own copy or pickle rules, locks) goes to `copy.deepcopy`
with the same memo, so aliases stay aliases and refusals stay refusals.

Unlike `copy.deepcopy`, the walk does not list each original in the memo to keep
it alive: the caller holds the root, and the root holds the rest.
"""
from __future__ import annotations

import copy
import copyreg
from types import BuiltinFunctionType, CodeType, FunctionType
from typing import Any

from pydantic import BaseModel
from pydantic_core import PydanticUndefined

_ATOMIC = frozenset({
    type(None), type(Ellipsis), type(NotImplemented), int, float, bool, complex, bytes, str,
    CodeType, type, range, BuiltinFunctionType, FunctionType, property,
})
_MISSING = object()
_HEAP_TYPE = 1 << 9
_set = object.__setattr__

_MODEL, _PLAIN, _OTHER = 1, 2, 3
_KINDS: dict[type, int] = {}


def _kind(cls: type) -> int:
    if issubclass(cls, BaseModel):
        ordinary = cls.__deepcopy__ in (BaseModel.__deepcopy__, FastCopyModel.__deepcopy__)
        return _MODEL if ordinary else _OTHER
    if (
        cls.__new__ is object.__new__
        and cls.__reduce_ex__ is object.__reduce_ex__
        and cls.__reduce__ is object.__reduce__
        and cls.__getstate__ is object.__getstate__
        and cls.__getattribute__ is object.__getattribute__
        and not any(
            hasattr(cls, name)
            for name in ('__deepcopy__', '__setstate__', '__getattr__', '__getnewargs__', '__getnewargs_ex__')
        )
        and cls not in copyreg.dispatch_table
        and all(base is object or base.__flags__ & _HEAP_TYPE for base in cls.__mro__)
        and cls.__dictoffset__
        and not copyreg._slotnames(cls)
    ):
        return _PLAIN
    return _OTHER


def _walk(value: Any, memo: dict[int, Any]) -> Any:
    """Copy one value whose exact type is not atomic."""
    key = id(value)
    known = memo.get(key, _MISSING)
    if known is not _MISSING:
        return known
    atomic = _ATOMIC
    cls = type(value)
    if cls is dict:
        memo[key] = result = {}
        for name, item in value.items():
            result[name if type(name) in atomic else _walk(name, memo)] = (
                item if type(item) in atomic else _walk(item, memo)
            )
        return result
    if cls is list:
        memo[key] = result = []
        add = result.append
        for item in value:
            add(item if type(item) in atomic else _walk(item, memo))
        return result
    if cls is tuple:
        items = [item if type(item) in atomic else _walk(item, memo) for item in value]
        known = memo.get(key, _MISSING)  # A tuple that contains itself through a list.
        if known is not _MISSING:
            return known
        for old, new in zip(value, items):
            if old is not new:
                memo[key] = result = tuple(items)
                return result
        return value
    if cls is set or cls is frozenset:
        result = cls([item if type(item) in atomic else _walk(item, memo) for item in value])
        memo[key] = result
        return result
    kind = _KINDS.get(cls)
    if kind is None:
        kind = _KINDS[cls] = _kind(cls)
    if kind == _MODEL:
        memo[key] = result = cls.__new__(cls)
        _set(result, '__dict__', _walk(value.__dict__, memo))
        extra = value.__pydantic_extra__
        _set(result, '__pydantic_extra__', None if extra is None else _walk(extra, memo))
        _set(result, '__pydantic_fields_set__', copy.copy(value.__pydantic_fields_set__))
        private = getattr(value, '__pydantic_private__', None)
        if private is not None:
            private = {
                name: item if type(item) in atomic else _walk(item, memo)
                for name, item in private.items() if item is not PydanticUndefined
            }
        _set(result, '__pydantic_private__', private)
        return result
    if kind == _PLAIN:
        memo[key] = result = cls.__new__(cls)
        result.__dict__.update(_walk(value.__dict__, memo))
        return result
    return copy.deepcopy(value, memo)


def deepcopy(value: Any, memo: dict[int, Any] | None = None) -> Any:
    """Drop-in for `copy.deepcopy`."""
    if type(value) in _ATOMIC:
        return value
    return _walk(value, {} if memo is None else memo)


class FastCopyModel(BaseModel):
    """A model whose deep copies, also through `model_copy(deep=True)`, take the fast walk."""

    def __deepcopy__(self, memo: dict[int, Any] | None = None):
        return _walk(self, {} if memo is None else memo)
