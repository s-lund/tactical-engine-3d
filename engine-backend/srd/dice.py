"""d20 tests and damage dice. SRD 5.2 Playing the Game → D20 Tests, Damage Rolls."""

from __future__ import annotations

from typing import Protocol


class Rng(Protocol):
    def randint(self, a: int, b: int) -> int: ...


def ability_modifier(score: int) -> int:
    """SRD 5.2 Ability Modifiers. Round down (Python // toward -inf)."""
    return (score - 10) // 2


class Dice:
    def __init__(self, rng: Rng) -> None:
        self._rng = rng

    def d20(self) -> int:
        return self._rng.randint(1, 20)

    def roll_faces(self, count: int, die: int) -> list[int]:
        if count <= 0 or die <= 0:
            return []
        return [self._rng.randint(1, die) for _ in range(count)]

    def roll(self, count: int, die: int) -> int:
        return sum(self.roll_faces(count, die))


class ScriptedRng:
    """Test helper: pop predetermined randint results in order."""

    def __init__(self, rolls: list[int]) -> None:
        self._rolls = list(rolls)

    def choice(self, population):
        """Stable placement without consuming the scripted combat rolls."""
        return population[0]

    def sample(self, population, count):
        if count > len(population):
            raise ValueError("Sample larger than population")
        return list(population[:count])

    def randint(self, a: int, b: int) -> int:
        if not self._rolls:
            raise LookupError("ScriptedRng is out of rolls")
        value = self._rolls.pop(0)
        if value < a or value > b:
            raise ValueError(f"scripted roll {value} outside [{a}, {b}]")
        return value
