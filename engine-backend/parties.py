"""Saved parties and adventure continuity. Coin Values, rules/SRD_CC_v5.2.pdf; see NOTICE."""
from uuid import uuid4

from adventure.catalog import load_adventure
from adventure.progression import MAX_ADVANCEMENT_LEVEL, XP_TO_LEVEL, level_for_xp
from adventure.resources import durable_copy
from adventure.world import WorldSession
from models import CharacterRecord, SavedParty, SaveRecord
from persist import JsonStore, now_iso
from srd.spells_l4_l6.magic_jar import new_adventure, own, possessing


def money_label(copper: int) -> str:
    gold, rest = divmod(copper, 100)
    silver, copper = divmod(rest, 10)
    return f'{gold} gp · {silver} sp · {copper} cp'


def world_money(world: WorldSession) -> int:
    return world.currency * (10 if world._is_mill() else 100) + world.currency_remainder_cp


def new_party(name: str, members: list[CharacterRecord]) -> SavedParty:
    name = name.strip()
    if not name:
        raise ValueError('Give your party a name.')
    if not 1 <= len(members) <= 4 or len({m.id for m in members}) != len(members):
        raise ValueError('Choose one to four distinct heroes.')
    copies = [member.model_copy(deep=True) for member in members]
    money = sum(member.gold_gp for member in copies) * 100
    for member in copies:
        member.gold_gp = 0  # Pool starting coins exactly once; library is unchanged.
        member.xp = max(member.xp, XP_TO_LEVEL.get(member.class_level, 0))
    return SavedParty(id=str(uuid4()), name=name, members=copies, money_cp=money, updated_at=now_iso())


def capture(world: WorldSession, party: SavedParty, save_id: str) -> SavedParty:
    """Copy every durable owner; quantities and spent resources are not reconstructed."""
    result = party.model_copy(deep=True)
    units = world._resource_units()
    result.members = []
    for slot in world.party_slots:
        if slot.record is None:
            raise ValueError('Save this party with created heroes first.')
        member = slot.record.model_copy(deep=True)
        unit = units[slot.id]
        member.hp, member.hp_max = world.party_hp[slot.id]
        if possessing(unit):  # Magic Jar p. 146: the host's body is not the hero's.
            member.hp, member.hp_max = own(unit, 'hp'), own(unit, 'hp_max')
        member.class_level = unit.class_level
        member.xp = world.hero_xp.get(slot.id, 0) if world.hero_xp is not None else world.party_xp // len(world.party_slots)
        for field in ('skills', 'tools', 'expertise_skills', 'languages', 'granted_abilities', 'mastery_weapons', 'lore_skills', 'metamagic_choices', 'magical_discoveries'):
            setattr(member, field, list(getattr(unit, field)))
        for field in ('subclass', 'fighting_style', 'spell_selection_level', 'draconic_hp_levels', 'rogue_language', 'hunters_prey', 'hunter_rest_pending', 'style_choice_level', 'level_four_feat', 'hp_max_reduction', 'strength', 'dexterity', 'constitution', 'intelligence', 'wisdom', 'charisma'):
            setattr(member, field, own(unit, field))
        member.advancement_feats = dict(unit.advancement_feats)
        member.level_choices = dict(unit.level_choices)
        member.familiar_state = dict(unit.familiar_state)
        member.wild_shape_forms = None if unit.wild_shape_forms is None else list(unit.wild_shape_forms)
        from srd.magic_initiate import grants_of
        member.magic_initiate = grants_of(unit)
        member.spell_selection = unit.spell_selection.model_copy(deep=True) if unit.spell_selection else None
        result.members.append(member)
    result.combatants = {key: durable_copy(unit) for key, unit in units.items()}
    result.money_cp = world_money(world)
    result.inventory = dict(world.inventory)
    result.item_names, result.item_types = dict(world.item_names), dict(world.item_types)
    result.wand_charges = world.wand_charges
    result.wand_bearer_id = world.wand_bearer_id
    result.xp_remainder = world.xp_remainder
    result.elapsed_rounds, result.last_rest_round = world.elapsed_rounds, world.last_rest_round
    result.active_save_id = save_id
    result.revision += 1
    result.updated_at = now_iso()
    return result


def checkpoint(world: WorldSession, party: SavedParty, save_id: str, scenario_id: str) -> tuple[SavedParty, SaveRecord]:
    updated = capture(world, party, save_id)
    save = SaveRecord(id=save_id, title=f'{updated.name} — {world.ir.adventure.title}',
        scenario_id=scenario_id, party_ids=[m.id for m in updated.members],
        party_names=[m.name for m in updated.members], updated_at=updated.updated_at,
        world=world.snapshot(), party_id=updated.id, party_snapshot=updated)
    return updated, save


def begin_adventure(party: SavedParty, scenario_id: str) -> WorldSession:
    world = WorldSession(ir=load_adventure(scenario_id), party=[m.model_copy(deep=True) for m in party.members])
    world.saved_party = party.model_copy(deep=True)
    world.hero_xp = {member.id: member.xp for member in party.members}
    world.xp_remainder = party.xp_remainder
    world.party_xp = sum(world.hero_xp.values()) + party.xp_remainder
    world.entry_earned_levels = {key: min(MAX_ADVANCEMENT_LEVEL, level_for_xp(xp, 1)) for key, xp in world.hero_xp.items()}
    world.party_level = max([1, *world.entry_earned_levels.values()])
    world.currency, world.currency_remainder_cp = divmod(party.money_cp, 10 if world._is_mill() else 100)
    # Adventure starting supplies appear only on the first expedition. Never
    # duplicate a ration or a purse by leaving and starting another adventure.
    if party.adventure_history:
        world.inventory = {}
    for key, qty in party.inventory.items():
        world.inventory[key] = world.inventory.get(key, 0) + qty
    world.item_names.update({key: value for key, value in party.item_names.items() if key in party.inventory})
    world.item_types.update({key: value for key, value in party.item_types.items() if key in party.inventory})
    world.wand_charges = party.wand_charges
    world.wand_bearer_id = party.wand_bearer_id
    world.party_combatants = {key: durable_copy(unit) for key, unit in party.combatants.items()}
    for key, unit in world.party_combatants.items():
        new_adventure(unit)
        if possessing(unit):
            world.party_hp[key] = (unit.hp, unit.hp_max)
    # Preserve clocks and spent resources; transition is not a Long Rest.
    world.elapsed_rounds, world.last_rest_round = party.elapsed_rounds, party.last_rest_round
    world.saved_party.adventure_history.append(scenario_id)
    return world


def save_world(store: JsonStore, world: WorldSession, save_id: str, scenario_id: str) -> SaveRecord:
    if world.mode != 'explore':
        raise ValueError('Finish combat before saving or changing adventures.')
    party = world.saved_party
    if party is None:
        raise ValueError('No saved party is active.')
    current = store.get_party(party.id)
    if current.revision != party.revision:
        raise ValueError('This party has newer progress. Reload its current adventure.')
    updated, save = checkpoint(world, party, save_id, scenario_id)
    store.commit_party(updated, save)
    world.saved_party = updated
    return save
