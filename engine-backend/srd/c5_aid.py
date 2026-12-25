"""Immutable Aid source plans; shared consumers own applying them.

Aid (p107), Combining Spell Effects (p106), and Hit Point Maximum of 0
(p17), rules/SRD_CC_v5.2.pdf; see NOTICE. The reviewed engine adaptation
uses an aggregate active-bonus delta for current and maximum HP. This module
never mutates a Unit, spends a slot, advances time, or resolves zero HP/death.
"""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from models import Unit


class AidSource(BaseModel):
    """One unexpired casting, with explicit provenance for historical imports."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    serial: int = Field(gt=0)
    caster_id: str | None
    provenance: Literal["cast", "legacy_import"]
    effective_rank: int = Field(ge=2, le=9)
    bonus: int = Field(ge=5, le=40)
    remaining_rounds: int = Field(gt=0)

    @model_validator(mode="after")
    def validate_source(self) -> "AidSource":
        if self.bonus != 5 * (self.effective_rank - 1):
            raise ValueError("Aid bonus does not match its effective rank.")
        if self.provenance == "legacy_import":
            if self.caster_id is not None:
                raise ValueError("A legacy Aid import has no known caster.")
        elif self.caster_id is None or not self.caster_id.strip():
            raise ValueError("An Aid casting needs an actual caster ID.")
        return self


class AidLedger(BaseModel):
    """Closed, deeply immutable carrier stored in spell_modifiers['aid_sources']."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    next_serial: int = Field(gt=0)
    sources: tuple[AidSource, ...]

    @field_validator("sources", mode="before")
    @classmethod
    def immutable_sources(cls, value: object) -> tuple:
        # JSON arrays become tuples without permitting scalar/string coercion.
        if type(value) not in (list, tuple):
            raise ValueError("Aid sources must be an array.")
        return tuple(value)

    @model_validator(mode="after")
    def validate_serials(self) -> "AidLedger":
        serials = [source.serial for source in self.sources]
        if len(serials) != len(set(serials)):
            raise ValueError("Aid source serials must be unique.")
        if any(serial >= self.next_serial for serial in serials):
            raise ValueError("Aid next_serial must follow all retained sources.")
        return self

    @property
    def winner(self) -> AidSource | None:
        # Combining Spell Effects p106: strongest; most recent if equally potent.
        return max(self.sources, key=lambda source: (source.bonus, source.serial),
                   default=None)

    @property
    def active_bonus(self) -> int:
        winner = self.winner
        return winner.bonus if winner is not None else 0

    @property
    def active_remaining_rounds(self) -> int:
        winner = self.winner
        return winner.remaining_rounds if winner is not None else 0


class AidPlan(BaseModel):
    """Validated output; the shared application hook commits all fields atomically."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    ledger: AidLedger
    old_bonus: int = Field(ge=0)
    new_bonus: int = Field(ge=0)
    hp: int = Field(ge=0)
    hp_max: int = Field(ge=0)
    beneficial: bool

    @model_validator(mode="after")
    def validate_projection(self) -> "AidPlan":
        if self.new_bonus != self.ledger.active_bonus:
            raise ValueError("Projected Aid bonus must match the new ledger.")
        if self.old_bonus > 40 or self.old_bonus % 5:
            raise ValueError("Previous Aid bonus must match a supported rank.")
        if self.hp > self.hp_max:
            raise ValueError("Projected HP cannot exceed its projected maximum.")
        return self

    @property
    def active_remaining_rounds(self) -> int:
        return self.ledger.active_remaining_rounds


def _integer(value: object, *, name: str, minimum: int = 0) -> int:
    if type(value) is not int or value < minimum:
        raise ValueError(f"{name} must be an integer at least {minimum}.")
    return value


def _mirrors(unit: Unit) -> tuple[int, int]:
    if type(unit.feature_uses) is not dict or type(unit.timed_conditions) is not dict:
        raise ValueError("Aid mirrors need the actual resource and timer bags.")
    bonus = _integer(unit.feature_uses.get("aid_bonus", 0), name="Aid bonus")
    rounds = _integer(unit.timed_conditions.get("aid", 0), name="Aid timer")
    if bool(bonus) != bool(rounds):
        raise ValueError("Aid bonus and timer must be active together.")
    return bonus, rounds


def read_aid(unit: Unit) -> AidLedger:
    """Read validated sources or logically import one owner-unknown legacy source.

    A present carrier must match the current winning bonus and its remaining
    timer. Inactive mirrors may be absent or integer zero. A consumer must write
    the returned carrier when it first applies a plan; no read changes old bytes.
    """
    bonus, rounds = _mirrors(unit)
    if type(unit.spell_modifiers) is not dict:
        raise ValueError("Aid needs the actual spell modifier bag.")
    if "aid_sources" in unit.spell_modifiers:
        carrier = unit.spell_modifiers["aid_sources"]
        if type(carrier) is not dict:
            raise ValueError("The Aid carrier must be an object.")
        rows = carrier.get("sources")
        if type(rows) is not list or any(type(row) is not dict for row in rows):
            raise ValueError("The stored Aid sources must be an array of JSON objects.")
        ledger = AidLedger.model_validate(carrier)
        if (bonus, rounds) != (ledger.active_bonus, ledger.active_remaining_rounds):
            raise ValueError("Aid carrier and current mirrors disagree.")
        return ledger
    if bonus == 0:
        return AidLedger(next_serial=1, sources=())
    if bonus % 5:
        raise ValueError("A historical Aid bonus must be a supported multiple of five.")
    source = AidSource(serial=1, caster_id=None, provenance="legacy_import",
                       effective_rank=bonus // 5 + 1, bonus=bonus,
                       remaining_rounds=rounds)
    return AidLedger(next_serial=2, sources=(source,))


def _projection(unit: Unit, old: AidLedger, new: AidLedger, *, beneficial: bool) -> AidPlan:
    hp = _integer(unit.hp, name="Current HP")
    hp_max = _integer(unit.hp_max, name="Current HP maximum")
    if hp > hp_max:
        raise ValueError("Current HP cannot exceed its current maximum.")
    delta = new.active_bonus - old.active_bonus
    # Aid107/Combining106, reviewed adaptation: add/remove only the aggregate
    # active bonus. Weaker resumption/equal renewal never supplies fresh healing.
    # HP maximum 0 is allowed in the plan: actual death is a shared consumer.
    return AidPlan(ledger=new, old_bonus=old.active_bonus, new_bonus=new.active_bonus,
                   hp=max(0, hp + delta), hp_max=max(0, hp_max + delta),
                   beneficial=beneficial)


def plan_aid_cast(unit: Unit, *, caster_id: str, effective_rank: int,
                  duration_rounds: int) -> AidPlan:
    """Plan one actual cast; expose future benefit without deciding batch spending."""
    old = read_aid(unit)
    if type(unit.dead) is not bool or unit.dead:
        raise ValueError("Aid cannot revive a dead recipient.")
    # Hit Point Maximum of 0 p17: do not let stale death metadata certify a
    # living recipient; the actual death/provenance consumer remains shared.
    if _integer(unit.hp_max, name="Current HP maximum") == 0:
        raise ValueError("Aid cannot revive a recipient with maximum HP zero.")
    rank = _integer(effective_rank, name="Aid effective rank", minimum=2)
    rounds = _integer(duration_rounds, name="Aid duration", minimum=1)
    source = AidSource(serial=old.next_serial, caster_id=caster_id, provenance="cast",
                       effective_rank=rank, bonus=5 * (rank - 1), remaining_rounds=rounds)
    # All retained intervals begin now. Sources at least as strong cover the
    # candidate until their longest remaining duration; after that it can help.
    # This includes weaker-but-longer casts and equal-rank future renewal.
    covered_until = max((prior.remaining_rounds for prior in old.sources
                         if prior.bonus >= source.bonus), default=0)
    beneficial = rounds > covered_until
    new = AidLedger(next_serial=old.next_serial + 1, sources=(*old.sources, source))
    return _projection(unit, old, new, beneficial=beneficial)


def plan_aid_elapsed(unit: Unit, *, elapsed_rounds: int) -> AidPlan:
    """Plan elapsed actual time for every source, without incrementing a clock."""
    elapsed = _integer(elapsed_rounds, name="Elapsed Aid rounds")
    old = read_aid(unit)
    sources = tuple(AidSource(serial=source.serial, caster_id=source.caster_id,
                              provenance=source.provenance,
                              effective_rank=source.effective_rank, bonus=source.bonus,
                              remaining_rounds=source.remaining_rounds - elapsed)
                    for source in old.sources if source.remaining_rounds > elapsed)
    new = AidLedger(next_serial=old.next_serial, sources=sources)
    return _projection(unit, old, new, beneficial=False)
