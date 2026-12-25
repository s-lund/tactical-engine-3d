"""Combat consumer for Magic Jar. Spell Descriptions, rules/SRD_CC_v5.2.pdf p. 146.

The 1-minute casting is exploration only. A soul that enters a fight in the
container or in a host projects itself with Magic actions. The body and the
container share one tile, and distances of 100 feet are measured from it.
"""
import math

from combat import chebyshev_distance
from game_ability_dispatch import ResolverEntry
from srd.abilities import spellcasting_modifier, unit_spell_save_dc
from srd.dice import Dice
from srd.mastery import effective_speed
from srd.saves import resolve_save
from srd.spells_l4_l6.magic_jar import (
    BODY, COMBAT_REASON, EMPTY, ID, LABEL, POSSESS, RANGE_FEET, RETURN, body_dies, body_id, dispelled,
    empty_body, end_spell, forget_resisted, granted_followups, host_dies, host_key, in_vessel, keep_soul, owner_id, possess, possess_block, present,
    resist, return_to_vessel, set_fate, soul_only, state, store_body,
)


def _log(session, unit, text, kind="spell"):
    session._push_log(kind, actor=unit.name, attack_name=LABEL, text=text)


def clock(session, unit) -> int:
    """The campaign round. Traps and falls resolve in a bare session, so use the last known one."""
    origin = getattr(session, "campaign_round_origin", None)
    if origin is None and not _on_grid(session):
        return state(unit)["now"]
    return int(origin or 0) + max(0, session.round_number - 1)


def _on_grid(session) -> bool:
    """Exploration effects reuse this session with no tiles."""
    return session.grid.width > 0


def _feet(unit, tile) -> float:
    return 5 * min(math.hypot(x - tile[0], y - tile[1]) for x, y in unit.occupied_cells())


def _body_unit(session, unit):
    return session.units.get(body_id(unit))


def jar_near(session, unit) -> bool:
    row = state(unit)
    if not present(row, "jar"):
        return False
    return row["tile"] is None or not _on_grid(session) or _feet(unit, row["tile"]) <= RANGE_FEET


def body_near(session, unit) -> bool:
    row = state(unit)
    if row["body_dead"] or not present(row, "body"):
        return False
    body = _body_unit(session, unit)
    return body is None or _feet(unit, (body.position.x, body.position.y)) <= RANGE_FEET


def action_reason(session, unit, ability_id: str) -> str | None:
    row = state(unit)
    if row is None:
        return "No Magic Jar is active."
    if "polymorph_backup" in unit.spell_modifiers:
        return "Return to your true form first."
    if ability_id == POSSESS:
        blocks = [possess_block(unit, u, clock(session, unit), units=session.units.values())
                  for u in session.units.values() if u.controller == "ai" and u.hp > 0]
        if not any(b is None for b in blocks):
            return "No Humanoid here can be possessed."
    elif ability_id == RETURN and not jar_near(session, unit):
        return "The container is more than 100 feet away."
    elif ability_id == BODY:
        if row["body_dead"]:
            return "Your body is dead."
        if not body_near(session, unit):
            return "Your body is more than 100 feet away."
    return None


# --- Tiles and turn order ---------------------------------------------------

def _free_tile(session, near, skip=()):
    taken = {c for u in session.units.values()
             if u.id not in skip and u.hp > 0 and not u.dead for c in u.occupied_cells()}
    taken |= set(getattr(session, "void_tiles", ()))
    tiles = [(x, y) for x in range(session.grid.width) for y in range(session.grid.height)
             if session.grid.is_walkable(x, y, taken)]
    return min(tiles, key=lambda t: (chebyshev_distance(t, near), t), default=near)


def _place(unit, tile):
    unit.position = unit.position.model_copy(update={"x": tile[0], "y": tile[1]})


def _drop_from_order(session, uid):
    active = session.active_unit_id
    session.units.pop(uid, None)
    if uid not in session.initiative_order:
        return
    session.initiative_order = [i for i in session.initiative_order if i != uid]
    if active in session.initiative_order:
        session.initiative_index = session.initiative_order.index(active)


def _rejoin(session, unit, host):
    """The host acts again on its own Initiative count, or on the caster's if it never rolled."""
    session.units[host.id] = host
    if host.dead or not session.initiative_order or host.id in session.initiative_order:
        return
    active = session.active_unit_id
    counts = session.initiative_counts
    count = counts.setdefault(host.id, counts.get(unit.id, 10))
    session.initiative_rolls.setdefault(host.id, list(session.initiative_rolls.get(unit.id, [10])))
    order = session.initiative_order
    index = next((i for i, uid in enumerate(order) if counts.get(uid, 0) < count), len(order))
    session.initiative_order = [*order[:index], host.id, *order[index:]]
    if active in session.initiative_order:
        session.initiative_index = session.initiative_order.index(active)


def _come_home(session, unit, host):
    """Show the caster's own body where it lies, and leave the host where it stood."""
    if not _on_grid(session):
        return
    here = (unit.position.x, unit.position.y)
    body = session.units.pop(body_id(unit), None)
    row = state(unit)
    if host is not None:
        _rejoin(session, unit, host)
    if body is not None:
        _place(unit, (body.position.x, body.position.y))
    else:
        tile = tuple(row["tile"]) if row and row["tile"] else here
        _place(unit, _free_tile(session, tile, skip={unit.id}))
    if row:
        row["tile"] = None


def _refresh(session, unit):
    if in_vessel(unit):
        unit.reaction_available = False  # The soul can't take Reactions (p. 146).
        unit.movement_remaining = 0
    if session.selected_unit_id == unit.id:
        session._recompute_reachable(unit)


def _sync_body(session, unit):
    row, body = state(unit), _body_unit(session, unit)
    if row and row["phase"] == "host" and body is not None:
        store_body(unit, body, clock(session, unit))


# --- Outcomes ---------------------------------------------------------------

def finish(session, unit, text: str) -> bool:
    """End the spell and settle both bodies. Returns whether the caster lives."""
    _sync_body(session, unit)
    row = state(unit)
    hosted = row["host"]["name"] if row["host"] else None
    near_jar, near_body = jar_near(session, unit), body_near(session, unit)
    host, alive = end_spell(unit, clock(session, unit), near_body=near_body, near_jar=near_jar,
                            units=session.units.values())
    _come_home(session, unit, host)
    _log(session, unit, text)
    if hosted:
        _log(session, unit, f"{hosted} regains control of its body." if not host.dead
             else f"{hosted}’s soul is too far from its body, and it dies.")
    _log(session, unit, f"{unit.name} wakes in their own body." if alive
         else f"{unit.name} has no living body within 100 feet and dies.", "spell" if alive else "downed")
    _refresh(session, unit)
    if _on_grid(session):
        session._check_combat_over()
    return alive


def _host_death(session, unit):
    _sync_body(session, unit)
    name = state(unit)["host"]["name"]
    near = jar_near(session, unit)
    save = resolve_save(Dice(session.rng), target=unit, score=unit.charisma, ability="CHA",
                        dc=unit_spell_save_dc(unit, ID), units=session.units.values())
    host, alive = host_dies(unit, clock(session, unit), saved=save.success, near_jar=near,
                            units=session.units.values())
    _come_home(session, unit, host)
    _log(session, unit, f"{name}’s body dies with {unit.name} inside it. "
         f"Charisma save {save.total} against DC {save.dc}.", "save")
    if alive:
        text = f"{unit.name}’s soul returns to the container."
    elif save.success:
        text = f"The container is more than 100 feet away. {unit.name} dies."
    else:
        text = f"{unit.name} dies with the host."
    _log(session, unit, text, "spell" if alive else "downed")
    _refresh(session, unit)


def try_dispel(session, caster, unit, rank: int) -> bool:
    """Dispel Magic, p. 125: a spell of level 4+ needs an ability check, DC 10 plus its level."""
    from srd.spells_l4_l6.programmed_illusion import dispel_succeeds
    if not dispel_succeeds(session.rng, spellcasting_modifier(caster, "dispel_magic"), rank):
        _log(session, caster, "Magic Jar resists Dispel Magic.", "check")
        return False
    finish(session, unit, f"{caster.name} dispels Magic Jar. The container shatters.")
    return True


def dispel_owner(session, target):
    """Whose Magic Jar a dispelled creature carries: the soul's body, its host or the empty body."""
    owner = session.units.get(owner_id(target) or target.id)
    return owner if owner is not None and state(owner) else None


def resolve(session, caster, ability, targets=(), *, aim=None):
    if ability.id == ID:
        raise ValueError(COMBAT_REASON)
    if ability.id not in granted_followups(caster):
        raise ValueError("That Magic Jar action is unavailable.")
    if reason := action_reason(session, caster, ability.id):
        raise ValueError(reason)
    now = clock(session, caster)
    if ability.id == POSSESS:
        target = targets[0] if targets else None
        if target is None:
            raise ValueError("Choose a Humanoid to possess.")
        if reason := possess_block(caster, target, now, units=session.units.values()):
            raise ValueError(reason)
        session._consume_action(caster, magic=True)
        session._disarm()
        save = resolve_save(Dice(session.rng), target=target, score=target.charisma, ability="CHA",
                            dc=unit_spell_save_dc(caster, ID), source=caster, condition="possessed",
                            units=session.units.values())
        key = host_key(state(caster), target)
        if save.success:
            resist(caster, key, now)
            _log(session, caster, f"{target.name} resists possession ({save.total} against DC {save.dc}). "
                 "You can't try again for 24 hours.", "save")
        else:
            row = state(caster)
            tile, spot = (caster.position.x, caster.position.y), (target.position.x, target.position.y)
            facing = target.facing
            possess(caster, target, now, key, units=session.units.values())
            _drop_from_order(session, target.id)
            row["tile"] = list(tile)
            _place(caster, spot)
            caster.facing = facing
            if present(row, "body") and not row["body_dead"]:
                body = empty_body(caster, tile)
                session.units[body.id] = body
            caster.reaction_available = True
            caster.movement_remaining = effective_speed(caster)
            _log(session, caster, f"{caster.name} possesses {target.name} ({save.total} against DC {save.dc}). "
                 f"{target.name}’s soul is trapped in the container.", "save")
            session._check_combat_over()
    elif ability.id == RETURN:
        session._consume_action(caster, magic=True)
        session._disarm()
        _sync_body(session, caster)
        key = state(caster)["host"]["key"]
        host = return_to_vessel(caster, now, session.units.values())
        set_fate(caster, key, host)
        _come_home(session, caster, host)
        _log(session, caster, f"{caster.name}’s soul returns to the container. {host.name} is free.")
    else:
        session._consume_action(caster, magic=True)
        session._disarm()
        finish(session, caster, f"{caster.name} returns to their body. The container is destroyed.")
        caster.movement_remaining = effective_speed(caster)
    _refresh(session, caster)
    return session.to_state()


# --- Fight boundaries and hooks ---------------------------------------------

def settle(session, unit) -> None:
    if dispelled(unit):
        finish(session, unit, "Magic Jar ends. The container shatters.")


def on_turn_start(session, unit) -> None:
    if state(unit) is None:
        return
    forget_resisted(unit, clock(session, unit))
    keep_soul(unit)
    settle(session, unit)
    _refresh(session, unit)


def on_damage(session, unit, amount, *, source=None, melee=False) -> None:
    if unit.hp > 0:
        return
    if EMPTY in unit.spell_modifiers:
        unit.dead = True
        owner = session.units.get(owner_id(unit))
        if owner is not None and state(owner):
            store_body(owner, unit, clock(session, owner))
            _log(session, owner, f"{unit.name} dies. {owner.name}’s soul has nowhere to return.", "downed")
        return
    row = state(unit)
    if row is None:
        return
    if row["phase"] == "host":
        _host_death(session, unit)
    elif not row["body_dead"]:
        body_dies(unit)
        _log(session, unit, f"{unit.name}’s body dies. The soul remains in the container.", "downed")


def body_falls(session, unit_id: str) -> bool:
    """A body can reach 0 Hit Points without damage, as when Aid ends. True if its owner lives on."""
    unit = session.units.get(unit_id)
    if unit is None or unit.hp > 0 or unit.dead or not (state(unit) or EMPTY in unit.spell_modifiers):
        return False
    on_damage(session, unit, 0)
    keep_soul(unit)
    return unit.hp > 0


def gate(attacker, defender, units, **_kwargs):
    if soul_only(defender):
        return "Only a soul in a container is there."
    return None


ATTACK_GATE_HOOKS = (gate,)

RESOLVERS = tuple(ResolverEntry(
    name=f"c5_l4_l6:{key}", phase="mixin", order=220,
    match=lambda ability, key=key: ability.id == key, resolve=resolve,
    group="c5_l4_l6", catalog_ids=(key,),
) for key in (ID, POSSESS, RETURN, BODY))
