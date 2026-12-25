"""Typed optional roll choices; Classes, rules/SRD_CC_v5.2.pdf; see NOTICE."""
from models import DecisionOption
from tactical_checks import AwaitCheck, _checks


def choose(actor, key, label, detail, options, *, allocations=(), pool=0):
    context = _checks.get()
    if context is None or actor.controller != 'player':
        return 'skip', {}
    signature = (actor.id, key, detail, tuple((o.id, o.target_id) for o in options),
                 tuple((a.unit_id, a.maximum) for a in allocations), pool)
    index = context['index']
    if index == len(context['answers']):
        error = AwaitCheck(actor, signature, label=label, detail=detail, kind=key)
        error.options, error.allocations, error.pool = options, allocations, pool
        raise error
    previous, answer = context['answers'][index]
    if previous != signature:
        raise ValueError('That feature choice has changed.')
    context['index'] += 1
    return answer


def use(actor, key, label, detail):
    return choose(actor, key, label, detail, [DecisionOption(id='use', label='Use')])[0] == 'use'


def eligible(actor):
    return actor.controller == 'player' and (
        actor.class_kit == 'sorcerer' and actor.class_level >= 2
        or actor.class_kit in {'paladin', 'ranger'} and actor.class_level >= 3)
