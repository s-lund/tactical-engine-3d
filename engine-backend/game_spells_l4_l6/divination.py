"""Divination (Level 4 Divination Ritual) — 1-Action combat resolver (TKT-147).

Canonical source: Spell Descriptions -> Divination (p. 125) and
Spellcasting -> Casting a Spell -> Rituals (p. 105), rules/SRD_CC_v5.2.pdf (SRD 5.2);
adaptation contracts A2 + A4 in docs/c5-l4-l6-spell-adaptations.md;
attribution in repo-root NOTICE.

Casting Time is Action or Ritual (10 minutes). In tactical combat the caster
uses the 1-Action form (spending Action + Level 4+ spell slot) to consult a
truthful 7-day combat omen grounded in live arena state, sharing the cumulative
25% per-repeat no-answer counter across combat and exploration until Long Rest.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from feature_choices import choose
from game_ability_dispatch import ResolverEntry
from models import DecisionOption, GameState, ImpactSpec, Unit, Vec2
from srd.spells_l4_l6.divination import (
    divination_no_answer_chance_pct,
    record_unit_divination_cast,
    unit_divination_casts,
)


@dataclass(frozen=True)
class CombatDivinationTopic:
    id: str
    label: str
    answer: str


def _living_hostiles(session: Any, caster: Unit) -> list[Unit]:
    return [
        u
        for u in sorted(session.units.values(), key=lambda item: item.id)
        if u.controller != caster.controller
        and u.controller != "scenery"
        and not u.dead
        and u.hp > 0
        and not getattr(u, "surrendered", False)
    ]


def _living_allies(session: Any, caster: Unit) -> list[Unit]:
    return [
        u
        for u in sorted(session.units.values(), key=lambda item: item.id)
        if u.controller == caster.controller
        and u.controller != "scenery"
        and not u.dead
    ]


def _defense_summary(foe: Unit) -> str:
    bits: list[str] = []
    vulns = sorted(set(getattr(foe, "damage_vulnerabilities", ()) or ()))
    res = sorted(set(getattr(foe, "damage_resistances", ()) or ()))
    imm = sorted(set(getattr(foe, "damage_immunities", ()) or ()))
    c_imm = sorted(set(getattr(foe, "condition_immunities", ()) or ()))
    if vulns:
        bits.append(f"vulnerable to {', '.join(vulns)}")
    if res:
        bits.append(f"resistant to {', '.join(res)}")
    if imm:
        bits.append(f"immune to {', '.join(imm)}")
    if c_imm:
        bits.append(f"immune to conditions {', '.join(c_imm)}")
    if not bits:
        return "no special damage or condition resistances"
    return "; ".join(bits)


def combat_divination_topics(session: Any, caster: Unit) -> list[CombatDivinationTopic]:
    """Build truthful, backend-authoritative 7-day combat omen topics (A2)."""
    foes = _living_hostiles(session, caster)
    allies = _living_allies(session, caster)
    topics: list[CombatDivinationTopic] = []

    if foes:
        foe_hp = sum(max(0, u.hp) for u in foes)
        ally_hp = sum(max(0, u.hp) for u in allies if u.hp > 0)
        outlook = (
            "victory tilts in the party's favor"
            if ally_hp >= foe_hp
            else "fierce peril presses against the party"
        )
        names = ", ".join(u.name for u in foes[:3])
        more = f" and {len(foes) - 3} more" if len(foes) > 3 else ""
        battle_answer = (
            f"Within this clash ({len(foes)} active foe(s): {names}{more}; "
            f"{foe_hp} combined HP against {ally_hp} party HP), {outlook}."
        )
    else:
        battle_answer = "No active hostile combatants remain to bar the party's path here."
    topics.append(
        CombatDivinationTopic(
            id="battle_outlook",
            label="Omen of this battle's outcome (within 7 days)",
            answer=battle_answer,
        )
    )

    if foes:
        gravest = max(foes, key=lambda u: (u.hp, u.hp_max, u.id))
        threat_answer = (
            f"{gravest.name} ({gravest.hp}/{gravest.hp_max} HP, AC {gravest.armor_class}) "
            f"is the gravest threat here and holds {_defense_summary(gravest)}."
        )
        topics.append(
            CombatDivinationTopic(
                id="strongest_threat",
                label=f"Omen of {gravest.name}'s defenses (within 7 days)",
                answer=threat_answer,
            )
        )

    downed = [u for u in allies if u.hp <= 0]
    wounded = sorted((u for u in allies if u.hp > 0), key=lambda u: (u.hp / max(1, u.hp_max), u.id))
    if downed:
        peril_answer = (
            f"Immediate mortal peril grips {', '.join(u.name for u in downed)} at 0 Hit Points; "
            "swift healing or aid is needed."
        )
    elif wounded and wounded[0].hp < wounded[0].hp_max:
        low = wounded[0]
        peril_answer = (
            f"{low.name} stands most exposed at {low.hp}/{low.hp_max} HP; "
            "shield them to keep the line unbroken."
        )
    else:
        peril_answer = "Every living ally stands at full vitality for the trial ahead."
    topics.append(
        CombatDivinationTopic(
            id="party_peril",
            label="Omen of the party's peril (within 7 days)",
            answer=peril_answer,
        )
    )
    return topics


def resolve_divination(
    session: Any,
    caster: Unit,
    ability: Any,
    targets: list[Unit],
    *,
    aim: Vec2 | None = None,
) -> GameState:
    """Cast Divination in tactical combat (Action, L4+ slot, SRD 5.2 p. 125)."""
    del targets, aim
    if not caster.action_available:
        raise ValueError("You have already used your Action this turn.")

    topics = combat_divination_topics(session, caster)
    prior_casts = unit_divination_casts(caster)
    chance_pct = divination_no_answer_chance_pct(prior_casts)
    risk_note = f" ({chance_pct}% cumulative no-answer risk before Long Rest)" if chance_pct > 0 else ""
    options = [DecisionOption(id=t.id, label=t.label) for t in topics]
    choice, _ = choose(
        caster,
        "divination",
        "Divination",
        f"Ask one question about an event within 7 days{risk_note}. Skip to cancel before spending.",
        options,
    )
    if choice in {None, "", "skip", "cancel"}:
        session._disarm()
        return session.to_state()
    topic = next((t for t in topics if t.id == str(choice)), None)
    if topic is None:
        raise ValueError(f"Unsupported Divination topic: {choice!r}.")

    # Spend Action + Level 4+ slot only after a valid topic is confirmed.
    session._spend_l4_l6_cast(caster, ability)
    session._disarm()
    session.show_deployment_zone = False

    roll_pct: int | None = None
    answered = True
    if chance_pct > 0:
        roll_pct = int(session.rng.randint(1, 100))
        answered = roll_pct > chance_pct
    new_count = record_unit_divination_cast(caster, prior_casts + 1)

    finding = {
        "caster_id": caster.id,
        "context": "combat",
        "slot_level": max(4, int(getattr(ability, "paid_slot_level", None) or ability.slot_level or 4)),
        "topic_id": topic.id,
        "answered": answered,
        "answer": topic.answer if answered else None,
        "no_answer_chance_pct": chance_pct,
        "roll_pct": roll_pct,
        "cast_number": new_count,
    }
    caster.spell_modifiers["divination_last_finding"] = finding

    if answered:
        log_text = f"{caster.name} casts Divination: {topic.answer}"
    else:
        log_text = (
            f"{caster.name} casts Divination, but the omen falls silent "
            f"({chance_pct}% cumulative no-answer chance; rolled {roll_pct})."
        )
    origin = Vec2(x=caster.position.x, y=caster.position.y)
    session._push_log(
        "spell",
        actor=caster.name,
        attack_name="Divination",
        text=log_text,
    )
    session._queue_ability_playback(
        caster,
        caster,
        ability=ability,
        outcome="hit",
        target_ids=[caster.id],
        impact=ImpactSpec(style="buff", asset="divination", origin=origin, target=origin),
    )
    return session.to_state()


RESOLVERS: tuple[ResolverEntry, ...] = (
    ResolverEntry(
        name="c5_l4_l6:divination",
        phase="mixin",
        order=220,
        group="c5_l4_l6",
        catalog_ids=("divination",),
        match=lambda ability: ability.id == "divination",
        resolve=resolve_divination,
    ),
)
