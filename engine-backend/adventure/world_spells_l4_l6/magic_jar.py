"""Exploration consumer for Magic Jar. Spell Descriptions, rules/SRD_CC_v5.2.pdf p. 146.

Adaptation A3 (docs/c5-l4-l6-spell-adaptations.md): the same location is within
100 feet and any other is beyond it. The party carries the body and the
container unless it sets one down.
"""
from __future__ import annotations

from models import WorldActionView
from srd.abilities import spellcasting_modifier, unit_spell_save_dc
from srd.c5_l4_l6_spells import available_l4_l6_ranks, has_l4_l6_slot, spend_l4_l6_slot
from srd.dice import Dice
from srd.feature_rules import incapacitated
from srd.saves import resolve_save
from srd.spells_l4_l6.magic_jar import (
    CAST_ROUNDS, EMPTY, FATES, GEM, GEM_GP, ID, LABEL, PAST, SOUL_REASON, begin, body_dies, dispelled,
    empty_body, end_spell, forget_resisted, home, host_dies, in_vessel, keep_soul, owner_id, possess, possess_block, possessing, present, resist,
    return_to_vessel, set_fate, show, soul_only, state, store_body,
)
from srd.spells_l4_l6.programmed_illusion import dispel_succeeds

PENDING = "magic_jar_pending"
FORM = "spell-magic-jar"
STRANDED = "Someone needs a body that can act first."
NO_BODY = "Only a soul in a container is there."


def _living(units):
    return [u for u in units.values() if u.hp > 0 and not u.dead]


def _able(units):
    return [u for u in _living(units) if not in_vessel(u) and not incapacitated(u)]


def _save_hp(session, unit) -> None:
    session.party_hp[unit.id] = (unit.hp, unit.hp_max)


def _casters(units):
    return [u for u in units.values() if state(u) and not u.dead]


def absent_hosts(units) -> dict[str, dict]:
    """Encounter creatures that are possessed, dead or hurt because of this spell."""
    found: dict[str, dict] = {}
    for unit in units.values():
        found.update(unit.spell_modifiers.get(FATES, {}))
    for unit in _casters(units):
        if possessing(unit):
            host = state(unit)["host"]
            found[host["key"]] = {"name": host["name"], "hp": 0, "dead": False, "possessed": unit.name}
    return {key: fate for key, fate in found.items() if not key.startswith(PAST)}


def apply_fates(units, creatures: dict, key_of) -> None:
    """Remove possessed and dead hosts from an encounter, and restore wounds on freed ones."""
    fates = absent_hosts(units)
    for uid, creature in list(creatures.items()):
        fate = fates.get(key_of(uid))
        if fate is None or creature.controller != "ai":
            continue
        if fate["dead"] or "possessed" in fate:
            del creatures[uid]
        else:
            creature.hp = min(creature.hp_max, fate["hp"])


def _speaks_for(session, actor, key: str) -> bool:
    """Whether this encounter creature is the person: same name, or the leader their dialogue settles."""
    encounter_id, _, uid = key.partition(":")
    encounter = next((e for e in session.ir.encounters if e.id == encounter_id), None)
    if encounter is None or actor.dialogue is None or uid != "hb-1":  # The first listed foe leads.
        return False
    lines = {node.id for node in actor.dialogue.nodes}
    return any(res.node in lines for res in encounter.resolutions if res.node)


def refused_reason(session, actor_id: str) -> str | None:
    """A person whose body is dead or controlled can't hold a conversation."""
    fates = absent_hosts(session._resource_units())
    if not fates or not actor_id.startswith("actor."):
        return None
    actor = session.ir.actor(actor_id)
    for key, fate in fates.items():
        if not (fate["dead"] or "possessed" in fate):
            continue
        if fate["name"] == actor.name or _speaks_for(session, actor, key):
            return (f"{actor.name} is dead." if fate["dead"]
                    else f"{fate['possessed']} is controlling {actor.name}’s body.")
    return None


def leader_refused_reason(session, encounter_id: str) -> str | None:
    """An encounter leader whose body is dead or controlled can't take a bribe."""
    fate = absent_hosts(session._resource_units()).get(f"{encounter_id}:hb-1")
    if fate is None or not (fate["dead"] or "possessed" in fate):
        return None
    return f"{fate['name']} is dead." if fate["dead"] else f"{fate['possessed']} is controlling this guard’s body."


def hosts(session) -> dict:
    from adventure.world_spells_l4_l6.geas import _waiting_creatures
    return _waiting_creatures(session)


def _row(action_id, label, reason=None):
    return WorldActionView(id=action_id, label=label, verb="utility_spell",
                           enabled=reason is None, reason=reason)


def _cast_reason(session, unit):
    if state(unit):
        return "Your soul already has a container."
    if "polymorph_backup" in unit.spell_modifiers or "wind_walk" in unit.spell_modifiers:
        return "Return to your normal form first."
    return None if has_l4_l6_slot(unit, 6) else "No level 6 spell slot remaining."


def _casting_rows(session, units):
    pending = session.equipment_state.get(PENDING)
    for unit in units.values():
        if ID not in unit.granted_abilities or state(unit) or not session._w4_caster_eligible(unit):
            continue
        prefix = f"spell-w5:{ID}:{unit.id}"
        if GEM not in unit.spell_modifiers:
            cost, price = session._w4_gp_cost_info(GEM_GP)
            yield _row(f"{prefix}:buy", f"{LABEL} — buy a gem for {unit.name}’s soul ({price})",
                       None if session.currency >= cost else f"Requires {price}.")
        elif pending == unit.id:
            yield _row(f"{prefix}:cast", f"{LABEL} — enter the gem (1 minute, level 6 slot). "
                       "Your body falls catatonic", _cast_reason(session, unit))
            yield _row(f"{prefix}:cancel", f"{LABEL} — cancel")
        else:
            yield _row(f"{prefix}:open", f"{LABEL} ({unit.name}, 1 minute, until dispelled)",
                       _cast_reason(session, unit))


def _end_warning(unit) -> str:
    """What ending the spell here would do, stated before the choice."""
    row = state(unit)
    parts = []
    if row["body_dead"] or not present(row, "body"):
        parts.append(f"{unit.name} dies")
    if row["phase"] == "host":
        parts.append(f"{row['host']['name']} is freed" if present(row, "jar") else f"{row['host']['name']} dies")
    return f" ({', '.join(parts)})" if parts else ""


def utility_actions(session, units):
    rows = list(_casting_rows(session, units))
    able = _able(units)
    for unit in _casters(units):
        row, name = state(unit), unit.name
        polymorphed = "Return to your true form first." if "polymorph_backup" in unit.spell_modifiers else None
        if row["phase"] == "vessel":
            for key, target in hosts(session).items():
                if target.creature_type != "humanoid" or target.bystander:
                    continue
                rows.append(_row(f"{FORM}:possess:{unit.id}:{key}", f"{LABEL} — {name} possesses {target.name}",
                                 possess_block(unit, target, session.elapsed_rounds, key)))
            reason = ("Your body is dead." if row["body_dead"] else
                      None if present(row, "body") else "Your body is more than 100 feet away.")
            rows.append(_row(f"{FORM}:body:{unit.id}",
                             f"{LABEL} — {name} returns to their body (ends the spell)", reason))
            if reason and not able:  # Nobody is left to help, so the player may end the wait.
                rows.append(_row(f"{FORM}:let-go:{unit.id}", f"{LABEL} — {name} lets go ({name} dies)"))
        else:
            rows.append(_row(f"{FORM}:return:{unit.id}",
                             f"{LABEL} — {name} returns to the container and frees {row['host']['name']}",
                             polymorphed or (None if present(row, "jar") else "The container is more than 100 feet away.")))
        for what, thing in (("body", f"{name}’s body"), ("jar", "the container")):
            if not able or (what == "body" and row["body_dead"]) or (what == "jar" and row["phase"] == "vessel"):
                continue
            if row[f"{what}_at"] is None:
                rows.append(_row(f"{FORM}:leave-{what}:{unit.id}", f"{LABEL} — leave {thing} here"))
            elif present(row, what):
                rows.append(_row(f"{FORM}:take-{what}:{unit.id}", f"{LABEL} — carry {thing}"))
        if present(row, "jar"):
            if able:
                rows.append(_row(f"{FORM}:break:{unit.id}",
                                 f"{LABEL} — break {name}’s container{_end_warning(unit)}"))
        # The spell can be dispelled on whatever holds the soul, and that always travels with the party.
        for observer in able:
            if "dispel_magic" not in observer.granted_abilities or not session._w4_caster_eligible(observer):
                continue
            for rank in available_l4_l6_ranks(observer, 3):
                rows.append(_row(f"{FORM}:dispel:{unit.id}:{observer.id}:{rank}",
                                 f"{LABEL} — {observer.name} casts Dispel Magic, level {rank}{_end_warning(unit)}"))
    return rows


def handle_action(session, action_id, *, spell_id, caster, target, units):
    if spell_id != ID:
        return False
    if not any(row.enabled and row.id == action_id for row in _casting_rows(session, units)):
        raise ValueError("That Magic Jar choice is unavailable.")
    op = action_id.split(":")[3]
    if op == "buy":
        session._w5_gp_spend(GEM_GP, "a gem")
        caster.spell_modifiers[GEM] = {"gp": GEM_GP}
        session._note_learned(f"{caster.name} buys a gem fit to hold a soul.")
    elif op == "open":
        session.equipment_state[PENDING] = caster.id
    elif op == "cancel":
        session.equipment_state.pop(PENDING)
    else:
        session.equipment_state.pop(PENDING)
        session._w4_end_concentration(caster)  # A 1-minute casting needs Concentration (p. 105).
        spend_l4_l6_slot(caster, 6)
        session._elapse(CAST_ROUNDS)
        if caster.dead or caster.hp <= 0:
            return True
        begin(caster, session.location_id, session.elapsed_rounds)
        session._note_learned(f"{caster.name}’s soul enters the gem. Their body falls catatonic.")
    return True


def handle_world_action(session, action_id):
    if not action_id.startswith(f"{FORM}:"):
        return False
    units = session._resource_units()
    if not any(row.enabled and row.id == action_id for row in utility_actions(session, units)):
        raise ValueError("That Magic Jar choice is unavailable.")
    _, op, uid, *rest = action_id.split(":")
    unit, now = units[uid], session.elapsed_rounds
    row = state(unit)
    if op == "possess":
        key = ":".join(rest)
        target = hosts(session)[key]
        save = resolve_save(Dice(session.rng), target=target, score=target.charisma, ability="CHA",
                            dc=unit_spell_save_dc(unit, ID), source=unit, condition="possessed")
        if save.success:
            resist(unit, key, now)
            session._note_learned(f"{target.name} resists possession ({save.total} against DC {save.dc}). "
                                  "You can't try again for 24 hours.")
        else:
            possess(unit, target, now, key, units.values())
            session._note_learned(f"{unit.name} possesses {target.name} ({save.total} against DC {save.dc}). "
                                  f"{target.name}’s soul is trapped in the container.")
    elif op == "return":
        key = row["host"]["key"]
        host = return_to_vessel(unit, now, units.values())
        set_fate(unit, key, host)
        _release(session, unit, host.id)
        session._note_learned(f"{unit.name}’s soul returns to the container. {host.name} is free.")
    elif op == "body":
        _finish(session, unit, f"{unit.name} returns to their body. The container is destroyed.")
    elif op == "let-go":
        _finish(session, unit, f"{unit.name} lets go. The container shatters.")
    elif op == "break":
        _finish(session, unit, f"{unit.name}’s container shatters.")
    elif op == "dispel":
        observer, rank = units[rest[0]], int(rest[1])
        rank = spend_l4_l6_slot(observer, 3, requested_rank=rank)
        if dispel_succeeds(session.rng, spellcasting_modifier(observer, "dispel_magic"), rank):
            _finish(session, unit, f"{observer.name} dispels Magic Jar. The container shatters.")
        else:
            session._note_learned("Magic Jar resists Dispel Magic.")
    else:
        verb, what = op.split("-")
        row[f"{what}_at"] = session.location_id if verb == "leave" else None
        thing = f"{unit.name}’s body" if what == "body" else "the container"
        session._note_learned(f"The party {'leaves' if verb == 'leave' else 'takes up'} {thing}.")
    _save_hp(session, unit)
    session._elapse(1)
    return True


def _finish(session, unit, text: str, now: int | None = None) -> None:
    row = state(unit)
    now = session.elapsed_rounds if now is None else now
    host, alive = end_spell(unit, now, near_body=present(row, "body"), near_jar=present(row, "jar"),
                            units=session._resource_units().values())
    _save_hp(session, unit)
    session._note_learned(text)
    if host is not None:
        _release(session, unit, host.id)
        session._note_learned(f"{host.name}’s soul is too far from its body, and it dies." if host.dead
                              else f"{host.name} regains control of its body.")
    session._note_learned(f"{unit.name} wakes in their own body." if alive
                          else f"{unit.name} has no living body within 100 feet and dies.")


def _release(session, caster, host_id: str) -> None:
    """A freed host leaves the party, so Concentration on it ends. Encounters keep only its Hit Points."""
    _save_hp(session, caster)  # Reading the party below restores Hit Points from this record.
    for unit in session._resource_units().values():
        if host_id in unit.concentration_target_ids:
            unit.concentration_target_ids = [i for i in unit.concentration_target_ids if i != host_id]
            if not unit.concentration_target_ids:
                session._w4_end_concentration(unit)


def settle(session, now: int | None = None) -> None:
    """Follow the party and resolve deaths and endings that happened outside this module."""
    units = session._resource_units()
    now = session.elapsed_rounds if now is None else now
    for unit in _casters(units):
        row = state(unit)
        row.update(here=session.location_id, now=now)
        forget_resisted(unit, now)
        keep_soul(unit)
        if dispelled(unit):
            _finish(session, unit, "Magic Jar ends. The container shatters.", now)
        elif unit.hp <= 0 and row["phase"] == "host":
            name = row["host"]["name"]
            save = resolve_save(Dice(session.rng), target=unit, score=unit.charisma, ability="CHA",
                                dc=unit_spell_save_dc(unit, ID))
            corpse, alive = host_dies(unit, now, saved=save.success, near_jar=present(row, "jar"),
                                      units=units.values())
            _release(session, unit, corpse.id)
            session._note_learned(f"{name}’s body dies with {unit.name} inside it. " + (
                f"{unit.name}’s soul returns to the container." if alive else f"{unit.name} dies."))
        elif unit.hp <= 0 and not row["body_dead"]:
            body_dies(unit)
            session._note_learned(f"{unit.name}’s body dies. The soul remains in the container.")
        _save_hp(session, unit)


def tick_effects(session, rounds):
    settle(session, session.elapsed_rounds + rounds)


def restrict(session, actions):
    """A soul in the container can't act, so other tasks and travel need someone with a body.

    With no body beside it, the soul can't be healed or enchanted either.
    """
    units = session._resource_units()
    souls = {u.id for u in _living(units) if in_vessel(u)}
    bare = {u.id for u in units.values() if soul_only(u)}
    if not souls:
        return actions
    able = any(u.id not in souls for u in _living(units))
    for row in actions:
        if not row.enabled or row.id.startswith((f"{FORM}:", "rest:", "short-rest:")):
            continue
        actor = next((p for p in row.id.split(":")[1:] if p in units), None)
        if actor in souls or (actor is None and not able):
            row.enabled, row.reason = False, SOUL_REASON if actor in souls else STRANDED
        elif bare.intersection(row.id.split(":")):
            row.enabled, row.reason = False, NO_BODY
    return actions


# --- Fight boundaries -------------------------------------------------------

def prepare_combat(session, encounter) -> None:
    """Take possessed and dead hosts out of their own encounter before anyone deploys."""
    units = session._resource_units()
    apply_fates(units, session.game.units, lambda uid: f"{encounter.id}:{uid}")
    for unit in session.game.units.values():
        if row := state(unit):
            forget_resisted(unit, session.elapsed_rounds)
            row.update(here=session.location_id, now=session.elapsed_rounds, fight=encounter.id, tile=None)
            show(unit)
            if row["phase"] == "vessel":
                unit.reaction_available = False
                unit.movement_remaining = 0


def place_bodies(session) -> None:
    """Lay a carried or nearby empty body and container beside the caster once the party has deployed."""
    from game_spells_l4_l6.magic_jar import _free_tile
    for unit in list(session.game.units.values()):
        row = state(unit)
        if not row or row["phase"] != "host":
            continue
        tile = (unit.position.x, unit.position.y)
        if present(row, "body") and not row["body_dead"]:
            tile = _free_tile(session.game, tile)
            body = empty_body(unit, tile)
            session.game.units[body.id] = body
        if present(row, "jar"):
            row["tile"] = list(tile)  # Both stay here, and 100 feet is measured from this tile.


def finish_if_empty(session) -> None:
    """Every foe here is already possessed or dead, so there is nobody left to fight."""
    game = session.game
    prefix = f"{game.arena_encounter_id}:"
    if any(key.startswith(prefix) for key in absent_hosts(game.units)) and not game._living("ai"):
        game.deployment_pending = game.show_deployment_zone = False
        session._finish_combat()


def return_from_combat(session) -> None:
    """Fold empty bodies back into their records so each is saved once."""
    from game_spells_l4_l6.magic_jar import clock
    game = session.game
    for uid, body in list(game.units.items()):
        if EMPTY not in body.spell_modifiers:
            continue
        owner = game.units.get(owner_id(body))
        if owner is not None and possessing(owner):
            store_body(owner, body, clock(game, owner))
        del game.units[uid]
    for unit in game.units.values():
        if row := state(unit):
            row.update(fight="", tile=None)
        for host in game.units.values():  # A freed host may have been hurt or killed since.
            key = home(host)
            if key in unit.spell_modifiers.get(FATES, {}):
                set_fate(unit, key, host)
