"""Contextual botanical save checks against the actual composed program.

G1 State6 and Giant Spider pp350–351, rules/SRD_CC_v5.2.pdf; see NOTICE.
No identity, position, clock or condition is reconstructed from a damaged save.
"""
from __future__ import annotations


def validate_botanical_state(state, session):
    from adventure.botanical_object_burning import validate_authored_object_burning
    validate_authored_object_burning(session.program, state)
    def require(value, code):
        if not value:
            raise ValueError(code)

    spans = getattr(session, 'authored_spans', {})
    objects = getattr(session, 'authored_objects', {})
    require(set(state.authored_spans) == set(spans), 'campaign_authored_spans')
    require(set(state.authored_objects) == set(objects), 'campaign_authored_objects')
    for key, span in state.authored_spans.items():
        definition = spans[key]
        previous = None
        for attempt in span.attempts:
            require(attempt.roll.hero in state.party.units, 'campaign_repair_owner')
            minimum = (definition.repair_rounds if previous is None else
                       previous + definition.preparation_rounds + definition.repair_rounds)
            require(minimum <= attempt.ended_round <= state.elapsed_rounds, 'campaign_repair_clock')
            require(attempt.roll.success == (attempt.roll.total >= definition.repair_dc),
                    'campaign_repair_outcome')
            previous = attempt.ended_round
        if span.phase == 'prepared' and previous is not None:
            require(state.elapsed_rounds >= previous + definition.preparation_rounds,
                    'campaign_repair_preparation_clock')
    for key, obj in state.authored_objects.items():
        definition = objects[key]
        box = state.containers[definition.container]
        require(obj.hp <= definition.hp_max, 'campaign_object_hp')
        require((obj.hp == 0) == (box.opened_by == 'damage'), 'campaign_object_damage_open')
        require(box.opened_by not in {'key', 'damage'} or box.status == 'open',
                'campaign_object_open')

    ids = set(state.party.units)
    live = {key: web for key, web in state.monster_webs.items() if web.hp > 0}
    require(bool(live) == bool(state.web_aftermath_positions), 'campaign_web_aftermath')
    require(not live or set(state.web_aftermath_positions) == ids, 'campaign_web_position_owners')
    encounters = session.encounters
    for key, web in state.monster_webs.items():
        import re
        require(re.fullmatch(r'web\.bmb\.[a-z0-9_-]+\.[1-9][0-9]*', key) is not None,
                'campaign_web_identity')
        encounter = encounters.get(web.encounter)
        require(encounter is not None and hasattr(encounter, 'geometry'), 'campaign_web_encounter')
        require(web.location in {encounter.location, *encounter.noise_locations} and web.target_hero in ids,
                'campaign_web_owner')
        owner = next((row for row in encounter.combatants if row.actor == web.owner_actor), None)
        require(owner is not None and getattr(owner.creature, 'srd_ref', None) == 'Giant Spider',
                'campaign_web_spider')
        require(0 <= web.created_round <= state.elapsed_rounds
                and (web.destroyed_round is None or web.destroyed_round <= state.elapsed_rounds),
                'campaign_web_clock')
        supports = {(row.x, row.y): row.height_feet for row in encounter.geometry.surfaces}
        require(all(supports.get((cell.x, cell.y)) == cell.height_feet for cell in web.contact_cells),
                'campaign_web_contact_support')
        target = state.party.units[web.target_hero]
        statuses = [effect for effect in target.status_sources
                    if effect.get('spell') == 'monster_web' and effect.get('source') == key]
        expected = {'spell': 'monster_web', 'source': key, 'side': 'ai',
                    'conditions': ['restrained'], 'rounds': 0, 'dc': 13}
        require(statuses == [expected] if web.hp > 0 else not statuses, 'campaign_web_status')
        if web.hp > 0:
            require('restrained' in target.conditions and 'restrained' in target.managed_conditions,
                    'campaign_web_condition_projection')
            require(state.location == web.location, 'campaign_web_departure')
            origin = state.web_aftermath_positions[web.target_hero]
            cells = {(origin.x + dx, origin.y + dy)
                     for dx in range(target.footprint_w) for dy in range(target.footprint_h)}
            require({(cell.x, cell.y) for cell in web.contact_cells} == cells
                    and all(cell.height_feet == origin.height_feet for cell in web.contact_cells),
                    'campaign_web_full_footprint')
    if live:
        require(len({web.encounter for web in live.values()}) == 1, 'campaign_web_multiple_arenas')
        encounter = encounters[next(iter(live.values())).encounter]
        supports = {(row.x, row.y): row.height_feet for row in encounter.geometry.surfaces}
        occupied = set()
        for hero, origin in state.web_aftermath_positions.items():
            unit = state.party.units[hero]
            cells = {(origin.x + dx, origin.y + dy)
                     for dx in range(unit.footprint_w) for dy in range(unit.footprint_h)}
            require(not occupied & cells and all(supports.get(cell) == origin.height_feet for cell in cells),
                    'campaign_web_aftermath_support')
            occupied |= cells
    for hero, unit in state.party.units.items():
        for effect in unit.status_sources:
            if effect.get('spell') == 'monster_web':
                web = live.get(effect.get('source'))
                require(web is not None and web.target_hero == hero, 'campaign_web_dangling_status')
