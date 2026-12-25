"""Optional exploration checks through the existing replay-based resolver.

Rules remain in tactical_checks/bard_checks (SRD_CC_v5.2.pdf; see NOTICE).
The caller owns the unchanged baseline, transaction copies and publication.
"""
from __future__ import annotations

from typing import Literal
from types import SimpleNamespace
from runtime_ids import new_id

from pydantic import BaseModel, ConfigDict, Field
from tactical_checks import AwaitCheck, _checks


class Pending(BaseModel):
    model_config = ConfigDict(extra='forbid')

    id: str = Field(default_factory=lambda: new_id())
    hero: str
    kind: str
    d20: int | None = None
    total: int | None = None
    dc: int | None = None
    options: tuple[Literal['use'], Literal['skip']] = ('use', 'skip')


def signature(awaiting: AwaitCheck):
    """Match tactical_checks.optional_checks' recorded-answer convention."""
    return awaiting.result if awaiting.kind else (awaiting.actor.id, awaiting.result)


def decision(awaiting: AwaitCheck, *, decision_id: str | None = None) -> Pending:
    result = awaiting.result
    # bard_checks.ask includes actor/kind around the original CheckResult.
    while isinstance(result, tuple) and result:
        result = result[-1]
    values = dict(hero=awaiting.actor.id, kind=awaiting.kind or 'tactical_mind',
                  d20=getattr(result, 'd20', None), total=getattr(result, 'total', None),
                  dc=getattr(result, 'dc', None))
    if decision_id is not None:
        values['id'] = decision_id
    return Pending(**values)


def run_optional(work, mutate, answers):
    """Run on the caller's disposable copy, raising AwaitCheck without commit.

    Answers are (signature, 'use'|'skip') pairs. Replaying starts from the same
    authoritative RNG/state; the existing resolver checks each signature before
    spending an optional resource. No independent rolls or result adjustment.
    """
    if any(choice not in {'use', 'skip'} for _, choice in answers):
        raise ValueError('unsupported_check_answer')
    if _checks.get() is not None:
        raise ValueError('nested_optional_check_context')
    host = SimpleNamespace(units=work.state.party.units, _push_log=lambda *args, **kwargs: None)
    context = dict(host=host, answers=list(answers), index=0)
    token = _checks.set(context)
    try:
        result = mutate(work)
        if context['index'] != len(answers):
            raise ValueError('unused_check_answers')
        return result
    finally:
        _checks.reset(token)
