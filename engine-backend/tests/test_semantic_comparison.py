"""Import regression: matching IDs must not hide changed mechanics."""
from copy import deepcopy
import importlib.util
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("semantic_comparison", ROOT / ".agents/skills/story-to-game/scripts/structural_diff.py")
diff = importlib.util.module_from_spec(spec)
spec.loader.exec_module(diff)


@pytest.mark.parametrize("field,value", [
    ("to", "loc.wrong"), ("requires", ["flag.wrong"]),
    ("threshold", 99), ("count", 9), ("srd_ref", "Wrong creature"),
    ("cost", 999), ("set_flag", "flag.wrong"), ("xp", 999),
    ("victory", "wrong"), ("outcome", "wrong"),
])
def test_same_ids_different_mechanics_fail(field, value):
    golden = {"locations": [{"id": "loc.a", "exits": [{"to": "loc.b"}]}],
              "encounters": [{"id": "enc.a", "requires": ["flag.a"], "threshold": 2,
                              "count": 2, "srd_ref": "Skeleton", "cost": 1,
                              "set_flag": "flag.a", "xp": 50, "victory": "defeat",
                              "outcome": "return"}]}
    candidate = deepcopy(golden)
    node = candidate["locations"][0]["exits"][0] if field == "to" else candidate["encounters"][0]
    node[field] = value
    if field != "srd_ref":
        assert diff.structural_ids(candidate) == diff.structural_ids(golden)
    assert any(field in message for message in diff.semantic_diff(candidate, golden))


@pytest.mark.parametrize("fixture", ["drowned_mill", "hollowbeck"])
def test_real_fixture_reward_mutation_is_detected(fixture):
    golden = yaml.safe_load((ROOT / f"engine-backend/adventure/fixtures/{fixture}.yaml").read_text(encoding="utf-8"))
    candidate = deepcopy(golden)
    def mutate(node):
        if isinstance(node, dict):
            for key, value in node.items():
                if key in {"grant_currency", "xp", "xp_base"} and type(value) is int:
                    node[key] += 1
                    return True
                if mutate(value):
                    return True
        elif isinstance(node, list):
            return any(mutate(value) for value in node)
        return False
    assert mutate(candidate)
    assert diff.structural_ids(candidate) == diff.structural_ids(golden)
    assert diff.semantic_diff(candidate, golden)
    assert not diff.semantic_diff(golden, golden)


def test_declarations_reorder_but_effects_and_duplicates_are_preserved():
    a, b = {"id": "a"}, {"id": "b"}
    assert not diff.semantic_diff({"actors": [a, b]}, {"actors": [b, a]})
    assert diff.semantic_diff({"effects": ["give", "take"]}, {"effects": ["take", "give"]})
    assert diff.semantic_diff({"effects": [a, b]}, {"effects": [b, a]})
    assert diff.semantic_diff({"actors": [a, a]}, {"actors": [a]})
    assert diff.semantic_diff({"count": True}, {"count": 1})


def test_only_narrative_scalars_are_ignored():
    assert not diff.semantic_diff({"description": "expanded prose"}, {"description_seed": "seed"})
    assert diff.semantic_diff({"description": {"set_flag": "a"}}, {"description": {"set_flag": "b"}})
    assert diff.semantic_diff({"unknown_operation": 1}, {})
