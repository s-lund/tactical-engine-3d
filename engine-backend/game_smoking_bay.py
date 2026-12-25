"""Live tactical combat mixin for Smoking Bay underwater rules & aquatic traits.

Grounded exclusively in ``rules/SRD_CC_v5.2.pdf`` (see repo-root ``NOTICE``):
- Playing the Game -> Underwater Combat (p. 16): Impeded Weapons & Fire Resistance.
- Rules Glossary -> Swimming (p. 189) & Suffocation (p. 189).
- Monsters -> Water Elemental (p. 334): Freeze, Water Form, Whelm (Recharge 4–6).
- Monsters -> Dragon Turtle (p. 278): Steam Breath (Recharge 5–6), Tail Prone,
  Bite & Steam Breath bypassing underwater Fire Resistance.
- Monsters -> Merfolk Skirmisher (p. 305), Merrow (p. 305), Sharks (pp. 350, 353, 356),
  Giant Octopus (p. 349), Chuul (p. 270), Harpy (p. 294).

Specialized underwater turn and damage effects are routed through explicit
`UnderwaterEncounterContext` helpers in `game_turn_effects.py` (R6 C4b).
"""
from __future__ import annotations

from game_turn_effects import (
    UnderwaterEncounterContext,
    apply_underwater_context_damage,
    apply_underwater_context_end_turn,
    apply_underwater_context_start_turn,
    build_underwater_encounter_context,
)
from srd.dice import Dice
from srd.underwater import (
    apply_underwater_arena_state,
    effective_underwater_speed_feet,
)


class SmokingBayCombatMixin:
    """Mixin on GameSession handling underwater arenas, Suffocation, Whelm & Freeze."""

    def _underwater_context(self) -> UnderwaterEncounterContext:
        return build_underwater_encounter_context(self)

    def configure_underwater_arena(
        self,
        *,
        depth_feet: int = 40,
        rough_water: bool = False,
        pillar_blessing_active: bool = False,
    ) -> UnderwaterEncounterContext:
        """Enable SRD 5.2 underwater combat rules across the active tactical arena."""
        self.underwater = True
        self.underwater_depth_feet = max(0, int(depth_feet))
        self.rough_water = bool(rough_water)
        self._pillar_blessing_active = bool(pillar_blessing_active)
        ctx = self._underwater_context()
        apply_underwater_arena_state(
            self.units.values(),
            underwater=ctx.underwater,
            pillar_blessing_active=ctx.pillar_blessing_active,
        )
        # Apply swimming movement budget immediately to units with Swim Speed.
        for unit in self.units.values():
            if unit.controller == "scenery":
                continue
            swim_ft = effective_underwater_speed_feet(unit, underwater=ctx.underwater)
            if swim_ft > unit.speed_feet:
                unit.movement_max = swim_ft / 5.0
                unit.movement_remaining = max(unit.movement_remaining, unit.movement_max)
        return ctx

    def _smoking_bay_start_turn(
        self,
        unit,
        *,
        context: UnderwaterEncounterContext | None = None,
    ) -> None:
        """Start-of-turn aquatic & Water Elemental Whelm / Swim Speed hooks."""
        ctx = context if context is not None else self._underwater_context()
        apply_underwater_context_start_turn(
            self.units,
            unit,
            Dice(self.rng),
            ctx,
            hurt=self._hurt,
            push_log=self._push_log,
        )

    def _smoking_bay_end_turn(
        self,
        unit,
        *,
        context: UnderwaterEncounterContext | None = None,
    ) -> None:
        """End-of-turn Freeze expiry & SRD 5.2 Suffocation [Hazard] breath tick (p. 189)."""
        ctx = context if context is not None else self._underwater_context()
        apply_underwater_context_end_turn(
            unit,
            ctx,
            push_log=self._push_log,
        )

    def _smoking_bay_on_damage(
        self,
        unit,
        components: list[tuple[int, str]],
        *,
        context: UnderwaterEncounterContext | None = None,
    ) -> None:
        """Trigger Water Elemental Freeze (-20 ft Speed) when taking Cold damage (p. 334)."""
        ctx = context if context is not None else self._underwater_context()
        apply_underwater_context_damage(
            unit,
            components,
            ctx,
            push_log=self._push_log,
        )
