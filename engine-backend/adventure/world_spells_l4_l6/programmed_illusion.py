"""Spell Descriptions -> Programmed Illusion and Dispel Magic, rules/SRD_CC_v5.2.pdf."""
from models import WorldActionView
from srd.abilities import spellcasting_modifier, unit_spell_save_dc
from srd.c5_l4_l6_spells import available_l4_l6_ranks, spend_l4_l6_slot
from srd.checks import resolve_skill_check
from srd.dice import Dice
from srd.spells_l4_l6.programmed_illusion import SPELL_ID, SCRIPTS, activate, dispel_succeeds, phase, program


def footsteps(session):
    for owner in session._resource_units().values():
        image = owner.spell_modifiers.get(SPELL_ID, {}).get(session.location_id)
        if image and image["trigger"] == "steps" and activate(image, session.elapsed_rounds):
            session._note_learned(SCRIPTS[image["script"]])


def utility_actions(session, units):
    rows = []

    def offer(actor, verb, label, reason=None):
        rows.append(WorldActionView(id=f"spell-w5:{SPELL_ID}:{actor.id}:{verb}", verb="utility_spell",
                                    label=f"Programmed Illusion · {label}", enabled=not reason, reason=reason))

    for owner in units.values():
        image = owner.spell_modifiers.get(SPELL_ID, {}).get(session.location_id)
        if SPELL_ID in owner.granted_abilities and session._w4_caster_eligible(owner):
            if "jade_dust" not in owner.spell_modifiers:
                cost, price = session._w4_gp_cost_info(25)
                offer(owner, "buy", f"Buy reusable jade dust for {owner.name} ({price})",
                      None if session.currency >= cost else f"Requires {price}.")
            elif not image:
                for script in SCRIPTS:
                    for trigger, cue in (("steps", "footsteps"), ("clap", "a handclap")):
                        offer(owner, f"cast:{script}:{trigger}", f"{owner.name} sets a {script} here on {cue}",
                              session._w5_slot_status(owner, 6)[1])
        if not image:
            continue
        state = phase(image, session.elapsed_rounds)
        for observer in units.values():
            if observer.dead or observer.hp <= 0:
                continue
            if state == "ready" and observer.id == owner.id:
                cue = "Clap" if image["trigger"] == "clap" else "Stamp your feet"
                offer(observer, f"cue:{owner.id}", f"{cue} beside the hidden image")
            if state == "playing":
                if observer.id in image["seen"]:
                    offer(observer, f"seen:{owner.id}", f"{observer.name} sees through the {image['script']}",
                          "The sound rings hollow.")
                else:
                    for action in ("touch", "study"):
                        offer(observer, f"{action}:{owner.id}", f"{observer.name} can {action} the {image['script']}")
            if "dispel_magic" in observer.granted_abilities and session._w4_caster_eligible(observer):
                ranks = available_l4_l6_ranks(observer, 3)
                for rank in ranks:
                    offer(observer, f"dispel:{owner.id}:{rank}",
                          f"{observer.name} casts Dispel Magic on {owner.name}’s image (level {rank})")
    return rows


def handle_action(session, action_id, *, spell_id, caster, units, **kwargs):
    if spell_id != SPELL_ID:
        return False
    if not any(row.enabled and row.id == action_id for row in utility_actions(session, units)):
        raise ValueError("This illusion choice is unavailable.")
    action, *args = action_id.split(":")[3:]
    here = session.location_id
    if action == "buy":
        session._w5_gp_spend(25, "jade dust")
        caster.spell_modifiers["jade_dust"] = {"gp": 25}
        return True
    if action == "cast":
        spend_l4_l6_slot(caster, 6)
        program(caster, here, *args, dc=unit_spell_save_dc(caster, SPELL_ID))
        session._note_learned("The image remains hidden until its cue.")
    else:
        images = units[args[0]].spell_modifiers[SPELL_ID]
        image = images[here]
        if action == "cue":
            activate(image, session.elapsed_rounds)
            session._note_learned(SCRIPTS[image["script"]])
        elif action == "dispel":
            rank = spend_l4_l6_slot(caster, 3, requested_rank=int(args[1]))
            if dispel_succeeds(session.rng, spellcasting_modifier(caster, "dispel_magic"), rank):
                del images[here]
                session._note_learned("Dispel Magic ends the performance for good.")
            else:
                session._note_learned("The image resists Dispel Magic.")
        elif action == "touch" or resolve_skill_check(
            Dice(session.rng), caster, "investigation", dc=image["dc"], roster=list(units.values())
        ).success:
            image["seen"].append(caster.id)
            session._note_learned(f"{caster.name} sees through the image. Its sound rings hollow.")
        else:
            session._note_learned(f"{caster.name} finds nothing unusual.")
    session._elapse(1)
    return True
