"""Deterministic 28-Day Lunar Calendar & Tidal Trigger System for Blackmarsh.

Design locks (``docs/adventures/blackmarsh/SOURCE_REVIEW.md`` L75, L98–99):
- Driven strictly by committed campaign ``elapsed_rounds`` (``ROUNDS_PER_DAY = 14,400``,
  exact SRD 5.2 6-second rounds) — NEVER wall-clock time.
- Preserves relative chronology without inventing an ungrounded historical calendar date.
- Reusable across Smoking Bay (``2114`` Mermaids' full-moon seashell-to-4d6-Viz ritual
  and pilgrimage to ``2416``; ``2714`` Crystalline Skeleton lunar surge; ``2410`` high-tide
  resonance) and future lunar locales (``1709`` Weretiger monolith, ``2201`` Black Castle).

Blackmarsh setting credit: Robert S. Conley / Bat in the Attic Games (2011), CC BY 4.0.
Rules attribution: ``rules/SRD_CC_v5.2.pdf`` (see repo-root ``NOTICE``).
"""
from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

ROUNDS_PER_HOUR = 600
ROUNDS_PER_DAY = 14_400  # 24 hours * 600 rounds/hour (SRD 5.2 6-second rounds)
LUNAR_CYCLE_DAYS = 28

# Full Moon window spans days 14 and 15 (0-indexed within the 28-day lunation: 0..27).
FULL_MOON_CYCLE_DAYS: frozenset[int] = frozenset({14, 15})
NEW_MOON_CYCLE_DAYS: frozenset[int] = frozenset({0, 1})

LunarPhase = Literal[
    "new_moon",
    "waxing_crescent",
    "first_quarter",
    "waxing_gibbous",
    "full_moon",
    "waning_gibbous",
    "last_quarter",
    "waning_crescent",
]

Nat = Annotated[int, Field(strict=True, ge=0)]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class LunarSnapshot(_Strict):
    """Pure deterministic lunar phase & tidal snapshot for a given campaign round."""

    elapsed_rounds: Nat
    campaign_day: Annotated[int, Field(strict=True, ge=1)]
    cycle_index: Nat
    cycle_day: Annotated[int, Field(strict=True, ge=0, le=LUNAR_CYCLE_DAYS - 1)]
    phase: LunarPhase
    phase_label: str
    illumination_pct: Annotated[int, Field(strict=True, ge=0, le=100)]
    is_full_moon: bool
    is_new_moon: bool
    spring_tide: bool
    days_until_full_moon: Nat
    rounds_until_full_moon: Nat


_PHASE_LABELS: dict[LunarPhase, str] = {
    "new_moon": "New Moon",
    "waxing_crescent": "Waxing Crescent",
    "first_quarter": "First Quarter",
    "waxing_gibbous": "Waxing Gibbous",
    "full_moon": "Full Moon",
    "waning_gibbous": "Waning Gibbous",
    "last_quarter": "Last Quarter",
    "waning_crescent": "Waning Crescent",
}


def phase_for_cycle_day(cycle_day: int) -> tuple[LunarPhase, int]:
    """Map a 0..27 lunar cycle day to ``(phase, illumination_pct)``."""
    d = cycle_day % LUNAR_CYCLE_DAYS
    if d in NEW_MOON_CYCLE_DAYS:
        return "new_moon", 0 if d == 0 else 4
    if 2 <= d <= 5:
        return "waxing_crescent", 15 + (d - 2) * 10
    if 6 <= d <= 8:
        return "first_quarter", 50
    if 9 <= d <= 13:
        return "waxing_gibbous", 62 + (d - 9) * 8
    if d in FULL_MOON_CYCLE_DAYS:
        return "full_moon", 100
    if 16 <= d <= 20:
        return "waning_gibbous", 92 - (d - 16) * 8
    if 21 <= d <= 23:
        return "last_quarter", 50
    return "waning_crescent", max(8, 40 - (d - 24) * 10)


def lunar_snapshot(elapsed_rounds: int, *, offset_days: int = 11) -> LunarSnapshot:
    """Compute exact lunar phase & next Full Moon countdown from committed rounds.

    Default ``offset_days=11`` places a fresh Smoking Bay departure in Waxing
    Gibbous (3 days before the Full Moon on cycle day 14), so players naturally
    observe the approaching lunar window without trivializing or dragging out
    waiting for ``2114``'s full-moon ritual.
    """
    safe_rounds = max(0, int(elapsed_rounds))
    raw_day = safe_rounds // ROUNDS_PER_DAY
    shifted_day = raw_day + int(offset_days)
    cycle_index = shifted_day // LUNAR_CYCLE_DAYS
    cycle_day = shifted_day % LUNAR_CYCLE_DAYS
    phase, illum = phase_for_cycle_day(cycle_day)
    is_full = cycle_day in FULL_MOON_CYCLE_DAYS
    is_new = cycle_day in NEW_MOON_CYCLE_DAYS

    if is_full:
        days_until = 0
        rounds_until = 0
    else:
        if cycle_day < 14:
            days_until = 14 - cycle_day
        else:
            days_until = (LUNAR_CYCLE_DAYS - cycle_day) + 14
        target_raw_day = raw_day + days_until
        target_round = target_raw_day * ROUNDS_PER_DAY
        rounds_until = max(0, target_round - safe_rounds)

    return LunarSnapshot(
        elapsed_rounds=safe_rounds,
        campaign_day=raw_day + 1,
        cycle_index=max(0, cycle_index),
        cycle_day=cycle_day,
        phase=phase,
        phase_label=_PHASE_LABELS[phase],
        illumination_pct=illum,
        is_full_moon=is_full,
        is_new_moon=is_new,
        spring_tide=is_full or is_new,
        days_until_full_moon=days_until,
        rounds_until_full_moon=rounds_until,
    )


def rounds_to_advance_to_full_moon(elapsed_rounds: int, *, offset_days: int = 11) -> int:
    """Exact committed rounds to advance to reach the next Full Moon (0 if active now)."""
    return lunar_snapshot(elapsed_rounds, offset_days=offset_days).rounds_until_full_moon


def full_moon_cycle_key(site_id: str, elapsed_rounds: int, *, offset_days: int = 11) -> str | None:
    """Return a unique per-lunation event key when currently in Full Moon, else None."""
    snap = lunar_snapshot(elapsed_rounds, offset_days=offset_days)
    if not snap.is_full_moon:
        return None
    return f"{site_id}.full_moon.cycle_{snap.cycle_index}"


def count_full_moons_crossed(
    start_round: int,
    end_round: int,
    *,
    offset_days: int = 11,
) -> int:
    """Count distinct Full Moon onset peaks (cycle day 14) crossed in ``(start_round, end_round]``."""
    if end_round <= start_round:
        return 0
    start_day = max(0, int(start_round)) // ROUNDS_PER_DAY
    end_day = max(0, int(end_round)) // ROUNDS_PER_DAY
    if end_day <= start_day:
        return 0
    crossed = 0
    for day in range(start_day + 1, end_day + 1):
        if (day + int(offset_days)) % LUNAR_CYCLE_DAYS == 14:
            crossed += 1
    return crossed
