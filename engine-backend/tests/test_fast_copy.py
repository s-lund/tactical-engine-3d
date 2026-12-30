"""`fast_copy.deepcopy` gives what `copy.deepcopy` gives: values, types, aliases and refusals."""
from __future__ import annotations

from collections import OrderedDict, defaultdict
import copy
from dataclasses import dataclass, field
from enum import Enum
import random
from threading import RLock
from typing import Any

from pydantic import BaseModel, ConfigDict, PrivateAttr
import pytest

from fast_copy import FastCopyModel, deepcopy
from game import GameSession
from game_c5_revivify_inventory_delta import _replay_fingerprint
from models import Unit


class Colour(Enum):
    RED = 'red'


class Leaf(BaseModel):
    values: list[int] = []


class Tree(FastCopyModel):
    model_config = ConfigDict(extra='allow')
    leaves: dict[str, Leaf] = {}
    colour: Colour = Colour.RED
    _note: list = PrivateAttr(default_factory=list)


class Own(BaseModel):
    value: int = 0

    def __deepcopy__(self, memo=None):
        return self


@dataclass
class Plain:
    name: str
    rows: list = field(default_factory=list)

    def shout(self):
        return self.name.upper()


@dataclass(frozen=True)
class Frozen:
    rows: list


@dataclass(slots=True)
class Slotted:
    rows: list


class ListChild(list):
    pass


def shape(value: Any, seen: dict[int, int] | None = None) -> Any:
    """Values, exact types and which objects are the same object, as one comparable tree."""
    seen = {} if seen is None else seen
    kind = type(value).__qualname__
    if value is None or isinstance(value, (bool, int, float, str, bytes, Enum)):
        return kind, repr(value)
    if id(value) in seen:
        return 'again', seen[id(value)]
    seen[id(value)] = len(seen)
    if isinstance(value, dict):
        return kind, [(shape(k, seen), shape(v, seen)) for k, v in value.items()]
    if isinstance(value, (list, tuple)):
        return kind, [shape(item, seen) for item in value]
    if isinstance(value, (set, frozenset)):
        return kind, sorted(repr(item) for item in value)
    if isinstance(value, random.Random):
        return kind, value.getstate()
    if isinstance(value, BaseModel):
        return (kind, shape(value.__dict__, seen), shape(value.__pydantic_extra__, seen),
                sorted(value.__pydantic_fields_set__), shape(value.__pydantic_private__, seen))
    if isinstance(value, Slotted):
        return kind, shape(value.rows, seen)
    if hasattr(value, '__func__'):
        return kind, value.__func__.__qualname__, shape(value.__self__, seen)
    return kind, shape(getattr(value, '__dict__', repr(value)), seen)


def samples():
    shared = [1, 2]
    tree = Tree(leaves={'a': Leaf(values=[1]), 'b': Leaf()}, extra_field={'k': [3]})
    tree._note.append(shared)
    loop: list = [shared]
    loop.append((loop, 'x'))
    plain = Plain('bram', [shared, tree, tree.leaves['a']])
    return {
        'aliases': {'one': shared, 'two': shared, 'three': (shared, (1, 2))},
        'loop': loop,
        'sets': [{1, 'a', (2, 3)}, frozenset({4, 5}), set()],
        'models': [tree, tree, tree.leaves['a'], Own(value=3)],
        'plain': [plain, plain, Frozen(shared), Slotted(shared)],
        'method': [plain, plain.shout],
        'special': [Colour.RED, random.Random(4), OrderedDict(a=shared), defaultdict(list, a=shared), ListChild(shared)],
        'numbers': [True, 1, -0.0, 0.0, 1.5, None, b'x', ..., int, len],
    }


@pytest.mark.parametrize('name', list(samples()))
def test_same_as_the_standard_copy(name):
    value = samples()[name]
    before = shape(value)
    mine, standard = deepcopy(value), copy.deepcopy(value)
    assert shape(mine) == shape(standard)
    assert shape(value) == before


def test_nothing_mutable_is_shared_and_unchanged_tuples_are_kept():
    value = samples()
    result = deepcopy(value)
    result['aliases']['one'].append(9)
    result['models'][0].leaves['a'].values.append(9)
    result['models'][0]._note[0].append(9)
    result['plain'][0].rows.append(9)
    assert shape(value) == shape(samples())
    plain_tuple = (1, ('a', 2.0))
    assert deepcopy(plain_tuple) is plain_tuple
    assert deepcopy(value['models'][3]) is value['models'][3]


def test_model_copy_and_a_given_memo():
    tree = samples()['models'][0]
    assert shape(tree.model_copy(deep=True)) == shape(BaseModel.__deepcopy__(tree))
    stand_in = Leaf(values=[7])
    assert copy.deepcopy([tree.leaves['a']], {id(tree.leaves['a']): stand_in})[0] is stand_in
    assert deepcopy(tree, {id(tree.leaves['a']): stand_in}).leaves['a'] is stand_in


def test_what_cannot_be_copied_is_still_refused():
    for value in (RLock(), {'lock': RLock()}, Plain('x', [RLock()])):
        with pytest.raises(TypeError):
            copy.deepcopy(value)
        with pytest.raises(TypeError):
            deepcopy(value)


def test_a_whole_fight_is_copied_the_same():
    game = GameSession()
    assert any(isinstance(unit, Unit) for unit in game.units.values())
    mine, standard = deepcopy(game), copy.deepcopy(game)
    assert shape(mine) == shape(standard)
    assert _replay_fingerprint(tuple(mine.units.values())) == _replay_fingerprint(tuple(game.units.values()))
    assert mine.rng.getstate() == game.rng.getstate() and mine.rng is not game.rng
