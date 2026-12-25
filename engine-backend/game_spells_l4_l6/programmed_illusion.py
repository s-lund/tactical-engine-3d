"""Spell Descriptions -> Programmed Illusion and Dispel Magic, rules/SRD_CC_v5.2.pdf p. 156."""
from math import dist

from feature_choices import choose
from game_ability_dispatch import ResolverEntry
from los import has_los, occluder_cells
from models import DecisionOption, ImpactSpec, Vec2
from srd.abilities import ABILITIES, granted_ability_ids_for, spellcasting_modifier, unit_spell_save_dc
from srd.c5_l4_l6_spells import available_l4_l6_ranks
from srd.c5_slots import available_ranks, paid_definition
from srd.checks import resolve_skill_check
from srd.dice import Dice
from srd.spells_l4_l6.programmed_illusion import (
    DISPEL, SPELL_ID, SCRIPTS, STUDY, activate, dispel_succeeds, phase, program,
)

DISPEL_SQUARES = 24


def clock(session):
    return getattr(session, "campaign_round_origin", 0) + max(0, session.round_number - 1)


def images(session):
    """Every (owner, image) programmed at this location."""
    here = getattr(session, "illusion_location", "arena")
    for owner in session.units.values():
        if image := owner.spell_modifiers.get(SPELL_ID, {}).get(here):
            yield owner, image


def sees(session, unit, image):
    if "blinded" in unit.conditions:
        return False
    here, there = (unit.position.x, unit.position.y), (image["x"], image["y"])
    if here == there:
        return True
    blocked = occluder_cells(session.units.values(), unit.id, "")
    if session.botanical_context is not None:
        blocked = blocked | {(p.x, p.y) for p in session.botanical_context.geometry.blocked_cells}
    return has_los(here, there, blocked - {there})


def in_dispel_range(unit, image):
    return dist((unit.position.x, unit.position.y), (image["x"], image["y"])) <= DISPEL_SQUARES


def studiable(session, unit):
    now = clock(session)
    return [(o, i) for o, i in images(session)
            if phase(i, now) == "playing" and unit.id not in i["seen"] and sees(session, unit, i)]


def dispellable(session, unit):
    return [(o, i) for o, i in images(session) if in_dispel_range(unit, i)]


def followups(session, unit):
    """Combat controls that depend on the scene instead of on the acting unit's record."""
    if unit.controller != "player" or unit.dead or unit.hp <= 0:
        return ()
    found = (STUDY,) if studiable(session, unit) else ()
    if "dispel_magic" in granted_ability_ids_for(unit) and dispellable(session, unit):
        found += (DISPEL,)
    return found


def dispel_block(session, unit):
    """Dispel Magic's own components, slot and one-slot-per-turn rules apply."""
    enabled, reason, _ = session._ability_enablement(
        unit, ABILITIES["dispel_magic"], session.units.values())
    return None if enabled else reason


def _pick(session, actor, ability, rows):
    if len(rows) == 1:
        return rows[0]
    answer, _ = choose(actor, ability.id, ability.label, "Choose an image. Skip to cancel.", [
        DecisionOption(id=owner.id, label=f"{owner.name}’s image") for owner, _ in rows])
    return next((row for row in rows if row[0].id == answer), None)


def study(session, caster, ability, targets, *, aim=None):
    row = _pick(session, caster, ability, studiable(session, caster))
    session._disarm()
    if row is None:
        return session.to_state()
    _, image = row
    session._consume_action(caster)
    check = resolve_skill_check(Dice(session.rng), caster, "investigation", dc=image["dc"],
                                roster=list(session.units.values()))
    if check.success:
        image["seen"].append(caster.id)
    session._push_log("spell", actor=caster.name, attack_name="Programmed Illusion", text=(
        f"{caster.name} sees through the image. Its sound rings hollow." if check.success
        else f"{caster.name} finds nothing unusual."))
    return session.to_state()


def end_image(session, caster, owner, image, paid):
    """Spend a Dispel Magic casting on the image and remove it if the magic yields."""
    session._spend_cast(caster, paid)
    session._disarm()
    ended = dispel_succeeds(session.rng, spellcasting_modifier(caster, "dispel_magic"), paid.slot_level)
    if ended:
        del owner.spell_modifiers[SPELL_ID][getattr(session, "illusion_location", "arena")]
    session._push_log("spell", actor=caster.name, attack_name="Dispel Magic", text=(
        "Dispel Magic ends the performance for good." if ended else "The image resists Dispel Magic."))
    session._queue_ability_playback(caster, caster, ability=paid, outcome="hit", impact=ImpactSpec(
        style="buff", asset="dispel_magic",
        origin=Vec2(x=caster.position.x, y=caster.position.y),
        target=Vec2(x=image["x"], y=image["y"])))
    return session.to_state()


def dispel(session, caster, ability, targets, *, aim=None):
    if reason := dispel_block(session, caster):
        raise ValueError(reason)
    row = _pick(session, caster, ability, dispellable(session, caster))
    if row is None:
        session._disarm()
        return session.to_state()
    base = ABILITIES["dispel_magic"]
    answer, _ = choose(caster, DISPEL, ability.label, "Choose a spell slot. Skip to cancel.", [
        DecisionOption(id=str(rank), label=f"Level {rank}" + (" · ends it" if rank >= 6 else " · DC 16 check"))
        for rank in available_ranks(caster, base.slot_level, ability_id=base.id)])
    if answer == "skip":
        session._disarm()
        return session.to_state()
    return end_image(session, caster, *row, paid_definition(base, int(answer)))


def redirect_dispel(session, caster, ability, target):
    """Aiming Dispel Magic at an image's owner asks which magic is meant, before any cost."""
    row = next(((o, i) for o, i in dispellable(session, caster) if o.id == target.id), None)
    if row is None or caster.controller != "player":
        return None
    answer, _ = choose(caster, DISPEL, "Dispel Magic", "Choose what to dispel. Skip to cancel.", [
        DecisionOption(id="image", label=f"{target.name}’s programmed image"),
        DecisionOption(id="creature", label=f"Spells on {target.name}")])
    if answer == "creature":
        return None
    if answer == "skip":
        session._disarm()
        return session.to_state()
    return end_image(session, caster, *row, ability)


def resolve(session, caster, ability, targets, *, aim=None):
    if "jade_dust" not in caster.spell_modifiers or not available_l4_l6_ranks(caster, 6):
        raise ValueError("Prepare jade dust and a level 6 slot before casting.")
    here = getattr(session, "illusion_location", "arena")
    if here in caster.spell_modifiers.get(SPELL_ID, {}):
        raise ValueError("An image is already programmed here.")
    session._spend_l4_l6_cast(caster, ability)
    program(caster, here, "sentinel", "steps", dc=unit_spell_save_dc(caster, SPELL_ID))
    session._disarm()
    session._push_log("spell", actor=caster.name, attack_name=ability.label,
                      text="A hidden sentinel awaits footsteps within 30 feet.")
    origin = Vec2(x=caster.position.x, y=caster.position.y)
    session._queue_ability_playback(caster, caster, ability=ability, outcome="hit",
                                    impact=ImpactSpec(style="buff", asset=SPELL_ID,
                                                      origin=origin, target=origin))
    return session.to_state()


def on_unit_moved(session, unit):
    now = clock(session)
    for owner, image in images(session):
        distance = max(abs(unit.position.x - image["x"]), abs(unit.position.y - image["y"]))
        if distance <= 6 and image["trigger"] == "steps" and activate(image, now):
            session._push_log("spell", actor=owner.name, attack_name="Programmed Illusion",
                              text=SCRIPTS[image["script"]])
        if not distance and phase(image, now) == "playing" and unit.id not in image["seen"]:
            image["seen"].append(unit.id)
            session._push_log("spell", actor=unit.name, attack_name="Programmed Illusion",
                              text=f"{unit.name} passes through the image. Its sound rings hollow.")


RESOLVERS = tuple(ResolverEntry(
    name=f"c5_l4_l6:{key}", phase="mixin", order=220,
    match=lambda ability, key=key: ability.id == key, resolve=handler,
    group="c5_l4_l6", catalog_ids=(key,),
) for key, handler in ((SPELL_ID, resolve), (STUDY, study), (DISPEL, dispel)))
