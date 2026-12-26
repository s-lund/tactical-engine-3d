"""Temple of Thor clerical spell-component supply for Blackmarsh campaigns.

Spells → Revivify p159 (a diamond worth 300+ GP, consumed on cast),
rules/SRD_CC_v5.2.pdf; see NOTICE. Keeps frozen opening@1/undercastle@3/
botanical@1 packages and pins byte-identical while giving players an atomic,
CAS-persisted in-campaign source for personal carried `diamond_300gp` stacks.
"""
from __future__ import annotations

from adventure import district_devices as devices
from adventure import district_services as services
from adventure.district_state import State
from game_c5_revivify import DIAMOND

TEMPLE_LOCATION = 'loc.bm.temple'

SUPPLIES: dict[str, dict] = {
    DIAMOND.item_id: {
        'label': f'Acquire diamond for Revivify — {DIAMOND.value_gp} gp',
        'price_gp': DIAMOND.value_gp,
        'weight_lb': 0,
        'icon': 'revivify',
    },
}


def has_temple(program) -> bool:
    return any(loc.id == TEMPLE_LOCATION for loc in program.locations)


def reason(state: State, program, item: str, hero_id: str | None) -> str | None:
    """English refusal, or None when this clerical supply purchase is legal now."""
    if state.mode != 'explore':
        return 'Temple supplies are only available while exploring.'
    if state.location != TEMPLE_LOCATION or not has_temple(program):
        return 'This clerical supply is only offered at the Temple of Thor.'
    spec = SUPPLIES.get(item)
    if spec is None:
        return 'That clerical supply is not offered here.'
    if hero_id is None or hero_id not in state.party.records or not services.eligible(state, hero_id):
        return 'Choose a conscious hero to receive this diamond.'
    if state.party.currency_gp != sum(r.gold_gp for r in state.party.records.values()):
        return 'Party currency is inconsistent.'
    price = spec['price_gp']
    if state.party.currency_gp < price:
        return f'Requires {price} gp (party has {state.party.currency_gp} gp).'
    # Fast path: if the hero already fits the item before coin-weight relief, paying can only lighten load.
    if devices._fits(state, program, hero_id, spec['weight_lb']):
        return None
    # Preview with actual currency payment first: spending 300 gp frees coin weight.
    preview = state.model_copy(deep=True)
    devices.pay(preview, price)
    if not devices._fits(preview, program, hero_id, spec['weight_lb']):
        hero_name = state.party.records[hero_id].name
        return f'{hero_name} cannot carry any more weight.'
    return None


def buy_supply(state: State, program, item: str, hero_id: str) -> str:
    """Validate completely, then atomically deduct gold and grant personal carried item."""
    failure = reason(state, program, item, hero_id)
    if failure is not None:
        raise ValueError(failure)
    spec = SUPPLIES[item]
    devices.pay(state, spec['price_gp'])
    record = state.party.records[hero_id]
    devices.add_stack(record, item, 1)
    return f'{record.name} acquires a {spec["price_gp"]} gp diamond for Revivify ({spec["price_gp"]} gp paid).'


def options(state: State, program) -> list[dict]:
    """Backend-owned Temple supply rows for the active location (empty elsewhere)."""
    if state.mode != 'explore' or state.location != TEMPLE_LOCATION or not has_temple(program):
        return []
    eligible = [key for key in state.party.records if services.eligible(state, key)]
    rows = []
    for item_id, spec in SUPPLIES.items():
        if not eligible:
            fallback_hero = next(iter(state.party.records), '')
            rows.append({
                'id': f'temple-supply:{item_id}:{fallback_hero}',
                'label': spec['label'],
                'item': item_id,
                'hero': fallback_hero,
                'reason': 'A conscious hero is required.',
                'icon': spec['icon'],
            })
            continue
        for hero_id in eligible:
            rows.append({
                'id': f'temple-supply:{item_id}:{hero_id}',
                'label': spec['label'],
                'item': item_id,
                'hero': hero_id,
                'reason': reason(state, program, item_id, hero_id),
                'icon': spec['icon'],
            })
    return rows
