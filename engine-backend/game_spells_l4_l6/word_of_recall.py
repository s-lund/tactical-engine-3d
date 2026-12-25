"""Spell Descriptions → Word of Recall, rules/SRD_CC_v5.2.pdf p. 175."""
from combat import chebyshev_distance
from feature_choices import choose
from game_ability_dispatch import ResolverEntry
from models import DecisionOption, ImpactSpec, Vec2, Vec3
from srd.c5_l4_l6_spells import has_l4_l6_slot
from srd.spells_l4_l6.word_of_recall import ID, LABEL, nearest_spaces


def companions(game, caster):
    return {u.id: u for u in game.units.values()
            if u.id != caster.id and u.controller == "player" and u.hp > 0 and not u.dead
            and any(chebyshev_distance(a, b) <= 1
                    for a in caster.occupied_cells() for b in u.occupied_cells())}


def place(game, anchor, travelers):
    occupied = game._occupied() | game.void_tiles
    for unit in travelers.values():
        occupied.difference_update(unit.occupied_cells())
    cells = ((x, y) for y in range(game.grid.height) for x in range(game.grid.width)
             if game.grid.is_walkable(x, y, occupied))
    sizes = {uid: (u.footprint_w, u.footprint_h) for uid, u in travelers.items()}
    return nearest_spaces(anchor, sizes, cells)


def resolve(session, caster, ability, _targets=(), *, aim=None):
    if not has_l4_l6_slot(caster, 6):
        raise ValueError("No level 6 spell slot remaining.")
    here = session.recall_location
    anchor = caster.spell_modifiers.get(ID)
    remote = anchor and anchor["location"] != here
    candidates = companions(session, caster)
    required = session.recall_party - {caster.id}
    reason = session.recall_blocks.get(caster.id)
    if remote and (len(required) > 5 or not required <= candidates.keys()):
        reason = "Gather the whole party within 5 feet to return together."
    options = [DecisionOption(id="designate", label="Replace sanctuary here" if anchor
                              else "Designate this spot")]
    if not reason:
        options.append(DecisionOption(id="return", label=(
            f"Return to {anchor['name']}" if anchor else "Return without a sanctuary (no effect)")))
    mode, _ = choose(caster, ID, LABEL, reason or "Choose a destination. Skip to cancel.", options)
    travelers = {caster.id: caster}
    if mode == "return" and anchor and not reason:
        for uid, unit in candidates.items():
            if len(travelers) == 6:
                break
            if remote and uid not in required:
                continue
            answer, _ = choose(caster, f"recall_{uid}", LABEL, f"Take {unit.name}? Skip to cancel.",
                               [DecisionOption(id="take", label="Take along")] + (
                                   [] if remote else [DecisionOption(id="stay", label="Leave here")]))
            if answer == "skip":
                mode = "skip"
                break
            if answer == "take":
                travelers[uid] = unit
            elif remote or answer != "stay":
                raise ValueError("Choose who travels with you.")
    if mode == "skip":
        session._disarm()
        return session.to_state()
    if mode not in {option.id for option in options}:
        raise ValueError("That destination is unavailable.")
    origin = Vec2(x=caster.position.x, y=caster.position.y)
    positions = {}
    if mode == "return" and anchor and not remote:
        positions = place(session, tuple(anchor["spot"]), travelers)
    session._spend_l4_l6_cast(caster, ability)
    if mode == "designate":
        session.recall_blocks.pop(caster.id, None)
        caster.spell_modifiers[ID] = dict(location=here, name=f"({origin.x}, {origin.y})",
                                          spot=[origin.x, origin.y])
        text = f"{caster.name} designates a sanctuary at ({origin.x}, {origin.y})."
    elif not anchor:
        text = "No sanctuary was designated. The spell has no effect."
    elif remote:
        session.recall_departure = caster.id
        return session.to_state()
    else:
        for uid, (x, y) in positions.items():
            travelers[uid].position = Vec3(x=x, y=y)
        session._refresh_area_projection()
        session._refresh_visibility()
        session._recompute_reachable(caster)
        names = ", ".join(u.name for uid, u in travelers.items() if uid != caster.id)
        company = f" with {names}" if names else ""
        text = f"{caster.name} returns to the sanctuary{company}."
    session._disarm()
    session._push_log("spell", actor=caster.name, attack_name=LABEL, text=text)
    session._queue_ability_playback(
        caster, caster, ability=ability, outcome="hit", target_ids=list(travelers),
        impact=ImpactSpec(style="buff", asset=ID, origin=origin,
                          target=Vec2(x=caster.position.x, y=caster.position.y)),
    )
    return session.to_state()


RESOLVERS = (ResolverEntry(
    name=f"c5_l4_l6:{ID}", phase="mixin", order=220, match=lambda ability: ability.id == ID,
    resolve=resolve, group="c5_l4_l6", catalog_ids=(ID,),
),)
