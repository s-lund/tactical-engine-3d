"""Fear p130; Dash180/Incapacitated184, rules/SRD_CC_v5.2.pdf; NOTICE.

Concrete G0-D-FEAR v2 pure predicates. Actual source-owned effect, safest route
and caster LOS are checked by shared consumers. These helpers never cast, move,
spend, roll/save, drop gear or fabricate source/turn state. Fly remains held.
"""
from models import Unit
from srd.feature_rules import incapacitated


def _checked(*values: bool) -> None:
    if any(type(value) is not bool for value in values):
        raise ValueError("Fear requires checked effect, route and sight facts.")


def fear_requires_dash(unit: Unit, *, affected: bool,
                       has_safest_route: bool) -> bool:
    """Whether the actual affected creature must take a legal Dash this turn.

    Fear130: no Dash or compelled move when nowhere to move. The route owner
    proves current Speed, full footprint, actual costs and safe movement away.
    An existing additional Action can take Dash; no bonus-only substitute.
    Incapacitated184 forbids Actions. Actual current resources are not changed.
    """
    _checked(affected, has_safest_route)
    return (affected and has_safest_route and not incapacitated(unit)
            and (unit.action_available or unit.extra_action))


def fear_retry_due(unit: Unit, *, affected: bool,
                   source_visible: bool) -> bool:
    """Actual target end-turn WIS retry when caster LOS is absent; Fear130.

    Source visibility here means actual line of sight, not hidden detection.
    A saving throw is not an Action: do not forbid it merely for 0 HP,
    Incapacitated or spent Action/Bonus/Reaction. Dead creatures cannot retry.
    Caller owns once-per-real-end-turn admission and exact-source cleanup.
    """
    _checked(affected, source_visible)
    return affected and not source_visible and not unit.dead
