"""Owned equipment. Equipment and Carrying Capacity, rules/SRD_CC_v5.2.pdf.

Body-slot layout and two presets are the accepted engine adaptation. See NOTICE.
"""
from collections import Counter

from models import CharacterRecord, WeaponSet
from srd.equipment import ARMOR, WEAPONS, ITEM_NAMES

BODY_SLOTS = ('head', 'neck', 'cloak', 'armor', 'hands', 'belt', 'boots', 'ring_left', 'ring_right')
APPAREL = {'helmet':'head', 'amulet':'neck', 'cloak':'cloak', 'gloves':'hands',
           'belt':'belt', 'boots':'boots', 'ring':'ring'}
# Equipment tables, rules/SRD_CC_v5.2.pdf; pounds. Pack totals include contents.
WEIGHTS = dict(leather=10, studded_leather=13, chain_shirt=20, chain_mail=55,
    shield=6, greataxe=7, handaxe=2, dagger=1, mace=4, quarterstaff=4, sickle=2,
    spear=3, greatsword=6, longsword=3, longbow=2, shortbow=2, shortsword=2,
    scimitar=3, flail=2, javelin=2, club=2, light_crossbow=5,
    robe=4, travelers_clothes=4, thieves_tools=1, crowbar=5, holy_symbol=1,
    spellbook=3, arcane_focus=1, druidic_focus=1, herbalism_kit=3,
    musical_instrument=2, healers_kit=3, pouch=1, book_history=5, parchment=0,
    gaming_set=0, ink=0, ink_pen=0, lamp=1, oil=1, candle=0,
    explorers_pack=55, dungeoneers_pack=55, burglars_pack=42,
    priests_pack=29, scholars_pack=22, entertainers_pack=58.5, arrows=0.05, quiver=1,
    boat_hook=4,
    head=1, neck=0, cloak=3, hands=1, belt=1, boots=2, ring=0)
WEIGHTS.update(helmet=3, amulet=1, gloves=1)  # Authored ordinary apparel, no invented AC effects.
WEIGHTS.update(torch=1, hooded_lantern=2, tinderbox=1)
# Adventuring Gear table p95 / Rope p99, rules/SRD_CC_v5.2.pdf.
# A pack label does not create a separately owned rope stack.
WEIGHTS.update(rope=5)
# Revivify p159, rules/SRD_CC_v5.2.pdf (gems carry negligible weight).
WEIGHTS.update(diamond_300gp=0)
# Magic Items -> Wand of Magic Missiles, rules/SRD_CC_v5.2.pdf, p. 248 (1 lb).
WEIGHTS.update(wand_magic_missiles=1)
from srd.carried_light import PACK_LIGHTS
for _pack, _contents in PACK_LIGHTS.items():
    WEIGHTS[_pack + '_remainder'] = WEIGHTS[_pack] - sum(WEIGHTS[i] * n for i, n in _contents.items())


def normalize(record: CharacterRecord) -> None:
    gear = record.equipped
    if not gear.weapon_sets:
        gear.weapon_sets = [WeaponSet(main_hand=gear.weapon, off_hand='shield' if gear.shield else None), WeaponSet()]
    while len(gear.weapon_sets) < 2:
        gear.weapon_sets.append(WeaponSet())


def weight(record: CharacterRecord) -> float:
    from srd.c5_scrolls import is_spell_scroll
    stash_weight = sum(0 if item.type == 'scroll' else .5 if item.id == 'item.potion_healing' else 1 for item in record.stash)
    return sum((0 if is_spell_scroll(item.id) else WEIGHTS.get(item.id, 1)) * item.qty for item in record.carried) + stash_weight + record.gold_gp / 50


def capacity(record: CharacterRecord) -> float:
    # Current playable species are Small/Medium. Goliath Powerful Build counts as one size larger (SRD p. 86).
    base = record.strength * {'tiny': 7.5, 'small': 15, 'medium': 15, 'large': 30, 'huge': 60, 'gargantuan': 120}[record.size]
    from srd.c5_species import goliath_powerful_build
    return base * 2 if goliath_powerful_build(record) else base


def options(record: CharacterRecord, slot: str) -> list[str]:
    ids = {i.id for i in record.carried if i.qty > 0}
    if slot == 'armor':
        from srd.classes import PACKAGES
        training = PACKAGES[record.class_id].armor_training
        if record.class_id == 'cleric' and record.divine_order == 'protector':
            training = 'all'
        if record.class_id == 'druid' and record.primal_order == 'warden':
            training = 'medium'
        allowed = {'none': set(), 'light': {'light'}, 'medium': {'light','medium'}, 'all': {'light','medium','heavy'}}[training]
        return sorted(i for i in ids & ARMOR.keys() if ARMOR[i].category in allowed)
    if slot in {'main_hand', 'off_hand'}:
        shield = slot == 'off_hand' and record.class_id in {'fighter','paladin','barbarian','cleric','druid','ranger'}
        return sorted(ids & (WEAPONS.keys() | {'torch', 'hooded_lantern', 'lamp'} | ({'shield'} if shield else set())))
    return sorted(i for i in ids if APPAREL.get(i) == slot or (slot.startswith('ring_') and APPAREL.get(i) == 'ring'))


def validate(record: CharacterRecord) -> None:
    normalize(record)
    owned = Counter()
    for item in record.carried:
        owned[item.id] += item.qty
    body = Counter(getattr(record.equipped, s) for s in BODY_SLOTS if getattr(record.equipped, s))
    for preset in record.equipped.weapon_sets:
        required = body + Counter(i for i in (preset.main_hand, preset.off_hand) if i)
        if any(n > owned[i] for i, n in required.items()):
            raise ValueError('That equipment is not carried, or another slot uses the same copy.')
        weapon = WEAPONS.get(preset.main_hand)
        if weapon and weapon.two_handed and preset.off_hand:
            raise ValueError('A two-handed weapon needs both hands.')
        if preset.off_hand in WEAPONS and WEAPONS[preset.off_hand].two_handed:
            raise ValueError('Put a two-handed weapon in the main hand.')
    active = record.equipped.weapon_sets[record.equipped.active_set]
    record.equipped.weapon = active.main_hand
    record.equipped.shield = active.off_hand == 'shield'


def apply_stats(record, unit, previous=None):
    """Replace gear-derived fields only; never replenish HP, slots or other resources."""
    from srd.character import unit_from_character
    fresh = unit_from_character(record, (int(unit.position.x), int(unit.position.y)), unit.facing, unit.id)
    if previous is not None:
        from srd.character import armor_class
        delta = (armor_class(record) or 10) - (armor_class(previous) or 10)
        fresh.armor_class = unit.armor_class + delta
        fresh.melee_defense = fresh.armor_class
    for field in ('armor_class', 'melee_defense', 'armor_category', 'attack_name', 'attack_kind',
                  'attack_bonus', 'damage_dice', 'damage_die', 'damage_modifier', 'damage_type',
                  'range_feet', 'projectile_asset', 'projectile_style', 'weapon_properties',
                  'melee_attack', 'melee_damage', 'equipment_managed', 'offhand_profile', 'free_hands', 'equipped_weapon_id', 'carried_weapon_ids',
                  'strength', 'dexterity', 'constitution', 'intelligence', 'wisdom', 'charisma', 'darkvision_feet'):
        setattr(unit, field, getattr(fresh, field))
    from srd.magic_items import UNIT_MAGIC_KEY
    if UNIT_MAGIC_KEY in (fresh.spell_modifiers or {}):
        unit.spell_modifiers = {**(unit.spell_modifiers or {}), UNIT_MAGIC_KEY: fresh.spell_modifiers[UNIT_MAGIC_KEY]}
    elif isinstance(unit.spell_modifiers, dict) and UNIT_MAGIC_KEY in unit.spell_modifiers:
        mods_copy = dict(unit.spell_modifiers)
        mods_copy.pop(UNIT_MAGIC_KEY, None)
        unit.spell_modifiers = mods_copy
    for r in fresh.damage_resistances:
        if r not in unit.damage_resistances:
            unit.damage_resistances.append(r)
    for im in fresh.damage_immunities:
        if im not in unit.damage_immunities:
            unit.damage_immunities.append(im)
    for cim in fresh.condition_immunities:
        if cim not in unit.condition_immunities:
            unit.condition_immunities.append(cim)
    for ab in fresh.granted_abilities:
        if ab not in unit.granted_abilities:
            unit.granted_abilities = [*unit.granted_abilities, ab]
    for fk, fv in fresh.feature_uses.items():
        if fk.startswith(('item_charges:', 'item_qty:')) or fk == 'potion_healing':
            unit.feature_uses[fk] = fv
    if unit.sacred_weapon and unit.sacred_weapon.get('weapon_id') not in unit.carried_weapon_ids:
        unit.sacred_weapon = {}
        unit.timed_conditions.pop('sacred_weapon', None)
    from srd.wave_c import shillelagh_active
    if any(e.get('spell') == 'shillelagh' for e in unit.status_sources) and shillelagh_active(unit) is None:
        from srd.status import remove_status
        remove_status(unit, spell='shillelagh')


def name(item):
    if item == 'diamond_300gp':
        return 'Diamond (300 gp)'
    if item == 'wand_magic_missiles':
        return 'Wand of Magic Missiles'
    from srd.c5_scrolls import is_spell_scroll, scroll_display_name
    if is_spell_scroll(item):
        return scroll_display_name(item)
    return ITEM_NAMES.get(item, item.replace('_', ' ').title())
