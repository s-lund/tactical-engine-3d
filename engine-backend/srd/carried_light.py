"""Equipment → Torch, Lamp, Hooded Lantern, Oil, Tinderbox; SRD_CC_v5.2.pdf.

Owned-item lighting, not a spell or the weapon Light property. See NOTICE.
"""
from models import ItemStack

# Bright and total light, in squares.
LIGHTS = {'torch': (4, 8), 'hooded_lantern': (6, 12), 'lamp': (3, 9)}
# Rounds that one torch (1 hour) or one flask of Oil (6 hours) burns.
FUEL_ROUNDS = {'torch': 600, 'hooded_lantern': 3600, 'lamp': 3600}
PACK_LIGHTS = {
    'explorers_pack': {'torch': 10, 'oil': 2, 'tinderbox': 1},
    'dungeoneers_pack': {'torch': 10, 'oil': 2, 'tinderbox': 1},
    'burglars_pack': {'hooded_lantern': 1, 'oil': 7, 'tinderbox': 1},
    'priests_pack': {'lamp': 1, 'tinderbox': 1},
}


def quantity(record, item):
    return sum(i.qty for i in record.carried if i.id == item)


def held(record):
    from gear import normalize
    normalize(record)
    preset = record.equipped.weapon_sets[record.equipped.active_set]
    return {preset.main_hand, preset.off_hand}


def consume(record, item):
    stack = next(i for i in record.carried if i.id == item and i.qty > 0)
    stack.qty -= 1
    record.carried = [i for i in record.carried if i.qty > 0]


def unpack(record, pack):
    import gear
    consume(record, pack)
    for item, qty in PACK_LIGHTS[pack].items():
        record.carried.append(ItemStack(id=item, name=gear.name(item), qty=qty))
    record.carried.append(ItemStack(id=pack + '_remainder', name=gear.name(pack) + ' (remaining contents)'))


def projection(record):
    item = record.light_state.get('lit')
    if item not in LIGHTS or item not in held(record) or quantity(record, item) <= 0:
        return {}
    if record.light_state.get('fuel', {}).get(item, 0) <= 0:
        return {}
    bright, total = LIGHTS[item]
    if item == 'hooded_lantern' and record.light_state.get('hooded'):
        bright, total = 0, 1
    return dict(item=item, bright=bright, total=total)


def torch_profile(unit):
    from srd.dice import ability_modifier
    return dict(attack_name='Torch', attack_kind='melee', equipped_weapon_id='torch',
                attack_bonus=unit.proficiency_bonus + ability_modifier(unit.strength),
                damage_dice=0, damage_die=1, damage_modifier=1, damage_type='fire',
                range_feet=5, weapon_properties=[])
