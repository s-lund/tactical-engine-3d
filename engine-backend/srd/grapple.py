"""Grappling / Grappled, rules/SRD_CC_v5.2.pdf; attribution: NOTICE.

Source-owned holds are independent of spell effects and duration clocks.
Attack resolvers provide their actual free-hand/body-part capacity and escape DC.
"""
from srd.status import sync_status

SIZES = ('tiny', 'small', 'medium', 'large', 'huge', 'gargantuan')


def distance(a, b):
    return min(max(abs(ax-bx), abs(ay-by)) for ax, ay in a.occupied_cells() for bx, by in b.occupied_cells())


def held_by(source, roster):
    return [u for u in roster if any(e['spell'] == 'grapple' and e['source'] == source.id for e in u.status_sources)]


def can_grapple(source, target, roster):
    return (source.id != target.id and not target.dead and target.controller != 'scenery'
        and distance(source, target) <= 1 and 'grappled' not in target.condition_immunities
        and SIZES.index(target.size) <= SIZES.index(source.size) + 1
        and len(held_by(source, roster)) < source.free_hands
        and target not in held_by(source, roster))


def drag_surcharge(source, roster):
    from srd.feature_rules import has_feat
    return int(source.dragging and any(u.size != 'tiny' and SIZES.index(source.size)-SIZES.index(u.size)<2
        and not (has_feat(source, 'grappler') and SIZES.index(u.size) <= SIZES.index(source.size))
        for u in held_by(source, roster)))


def apply_grapple(source, target, roster, *, dc, free_hands, reach=1):
    if source.hp <= 0 or 'incapacitated' in source.conditions:
        raise ValueError('An incapacitated creature cannot grapple.')
    if target.dead or 'grappled' in target.condition_immunities:
        raise ValueError('This target cannot be Grappled.')
    if target.id == source.id or distance(source, target) > reach:
        raise ValueError('The target must be within grapple reach.')
    if SIZES.index(target.size) > SIZES.index(source.size) + 1:
        raise ValueError('The target is too large to grapple.')
    held = sum(e['spell'] == 'grapple' and e['source'] == source.id
               for unit in roster for e in unit.status_sources)
    if held >= free_hands:
        raise ValueError('A free hand is required for each grapple.')
    target.status_sources.append(dict(spell='grapple', source=source.id,
        conditions=['grappled'], dc=dc, reach=reach, side=source.controller, rounds=0))
    sync_status(target)


def refresh_grapples(roster):
    units = {u.id: u for u in roster}
    for target in units.values():
        kept = []
        for effect in target.status_sources:
            source = units.get(effect['source'])
            if effect['spell'] == 'grapple' and (target.dead or source is None
                    or source.hp <= 0 or 'incapacitated' in source.conditions
                    or distance(source, target) > effect['reach']):
                continue
            kept.append(effect)
        target.status_sources = kept
        sync_status(target)
