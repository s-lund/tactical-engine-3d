"""Spell Descriptions -> Planar Ally, rules/SRD_CC_v5.2.pdf pp. 152–153. See NOTICE."""
from models import WorldActionView
from srd.c5_l4_l6_spells import spend_l4_l6_slot
from srd.spells_l4_l6.planar_ally import SPELL_ID


def _route_name(session, destination):
    if getattr(session, "is_district_bridge", False):
        return session.ir.location(destination).name
    from adventure.world_projection import project_site_map_view
    return next((node.name for node in project_site_map_view(session).nodes if node.id == destination),
                session.ir.location(destination).name)


def utility_actions(session, units):
    rows = []
    pact = session.equipment_state.get(SPELL_ID, {})
    for caster in units.values():
        if SPELL_ID not in caster.granted_abilities or not session._w4_caster_eligible(caster):
            continue

        def offer(key, label, reason=None):
            rows.append(WorldActionView(id=f"spell-w5:{SPELL_ID}:{caster.id}:{key}",
                                        label=f"Planar Ally · {label}", verb="utility_spell",
                                        enabled=not reason, reason=reason))

        if pact.get("phase") in ("terms", "paid"):
            if pact["caster"] != caster.id or pact["origin"] != session.location_id:
                continue
            if pact["phase"] == "paid":
                offer("dismiss", "Release the escort early (no refund)")
                continue
            cost, label = session._w4_gp_cost_info(50)
            offer("accept", f"Give {label} for swift passage to {pact['name']}",
                  None if session.currency >= cost else f"The temple requires {label}.")
            offer("counter", "Offer just 10 gp instead")
            offer("decline", "Decline the escort")
            continue
        for route in session._location().exits:
            if route.via != "travel" and not session._blocked(route.blocked_by):
                name = _route_name(session, route.to)
                offer(f"call:{route.to}", f"{caster.name} petitions the Keeper of Roads for passage to {name} "
                      "(10 minutes, level 6 slot)", session._w5_slot_status(caster, 6)[1])
    return rows


def handle_action(session, action_id, *, spell_id, caster, units, **kwargs):
    if spell_id != SPELL_ID:
        return False
    if not any(row.enabled and row.id == action_id for row in utility_actions(session, units)):
        raise ValueError("Choose an available Planar Ally service.")
    verb, *dest = action_id.split(":")[3:]
    if verb == "call":
        spend_l4_l6_slot(caster, 6)
        session._elapse(100)
        name = _route_name(session, dest[0])
        session.equipment_state[SPELL_ID] = dict(
            phase="terms", caster=caster.id, origin=session.location_id, destination=dest[0],
            name=name, deadline=session.elapsed_rounds + 10, paid_gp=0)
        session._note_learned(f"The Keeper sends a Celestial. For 50 gp it will halve the journey to {name}.")
        if "common" not in caster.languages:
            _depart(session, "You share no language.")
    elif verb == "accept":
        session._w5_gp_spend(50, "temple gift")
        pact = session.equipment_state[SPELL_ID]
        session.equipment_state[SPELL_ID] = {**pact, "phase": "paid", "paid_gp": 50,
                                            "deadline": session.elapsed_rounds + 10}
        session._note_learned(f"The Celestial accepts 50 gp. Travel to {pact['name']} within one minute.")
    else:
        _depart(session, "The Celestial refuses 10 gp." if verb == "counter" else "You decline further aid.")
    return True


def _depart(session, message):
    session.equipment_state[SPELL_ID] = {**session.equipment_state[SPELL_ID], "phase": "departed"}
    session._note_learned(f"{message} The Celestial returns home.")


def local_travel_rounds(session, origin, destination):
    pact = session.equipment_state.get(SPELL_ID, {})
    if pact.get("phase") == "paid" and pact["origin"] == origin and pact["destination"] == destination:
        _depart(session, "The escort leads you along a shortcut.")
        return 5
    return 10


def tick_effects(session, rounds):
    pact = session.equipment_state.get(SPELL_ID, {})
    if pact.get("phase") in ("paid", "terms") and (
        pact["origin"] != session.location_id or session.elapsed_rounds + rounds >= pact["deadline"]
    ):
        _depart(session, "The escort can wait no longer.")
