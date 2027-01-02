"""Shared condition semantics. Rules Glossary, rules/SRD_CC_v5.2.pdf; see NOTICE."""
from __future__ import annotations

from models import Unit


def active_sources(unit: Unit) -> list[dict]:
    """Combining Spell Effects: strongest instance, most recent on a tie."""
    active = {}
    for effect in unit.status_sources:
        key = (effect['spell'], effect['source']) if effect['spell'] in {'grapple', 'monster_web'} else effect['spell']
        prior = active.get(key)
        if effect["spell"] == "fear" or prior is None or effect.get("slot", 1) >= prior.get("slot", 1):
            active[key] = effect
    return list(active.values())


def sync_status(unit: Unit) -> None:
    base = set(unit.conditions) - set(unit.managed_conditions)
    managed = {c for e in active_sources(unit) for c in e.get("conditions", [])}
    from srd.spell_benefits import sync_spell_traits
    sync_spell_traits(unit, base | managed)
    base -= set(unit.condition_immunities)
    managed -= set(unit.condition_immunities)
    # Heroism p140, rules/SRD_CC_v5.2.pdf: immune to the Frightened condition.
    if "heroism" in (base | managed):
        base.discard("frightened")
        managed.discard("frightened")
    # Calm Emotions p114, rules/SRD_CC_v5.2.pdf: suppresses Charmed & Frightened + Immunity.
    if any(e.get("spell") == "calm_emotions" and e.get("mode") == "suppress" for e in active_sources(unit)):
        base.discard("charmed")
        managed.discard("charmed")
        base.discard("frightened")
        managed.discard("frightened")
    # Wind Walk p. 174, rules/SRD_CC_v5.2.pdf: clouds are immune to Prone.
    if "wind_walk" in managed:
        base.discard("prone")
        managed.discard("prone")
    # Mind Blank p. 149, rules/SRD_CC_v5.2.pdf: Immunity to the Charmed condition.
    if "mind_blank" in (base | managed):
        base.discard("charmed")
        managed.discard("charmed")
    if (base | managed) & {'paralyzed', 'unconscious', 'stunned', 'petrified'}:
        managed.add("incapacitated")
    unit.managed_conditions = sorted(managed)
    unit.conditions = sorted(base | managed)
    if 'rage' in unit.conditions:
        from srd.barbarian import raging, end_rage
        if not raging(unit):
            end_rage(unit)


def remove_status(unit: Unit, *, spell: str | None = None, source: str | None = None,
                  condition: str | None = None) -> None:
    unit.status_sources = [e for e in unit.status_sources if not (
        (spell is None or e["spell"] == spell)
        and (source is None or e["source"] == source)
        and (condition is None or condition in e.get("conditions", [])))]
    if condition:
        unit.conditions = [c for c in unit.conditions if c != condition]
        unit.timed_conditions.pop(condition, None)
    sync_status(unit)


def charmed_by(unit: Unit, other: Unit) -> bool:
    if any(
        e["spell"] in {'charm_person', 'animal_friendship', 'geas', 'dominate_monster'}
        and e["source"] == other.id
        for e in active_sources(unit)
    ):
        return True
    if any(
        e["spell"] == "antipathy_sympathy"
        and "antipathy_sympathy_sympathy" in e.get("conditions", ())
        and e["source"] == other.id
        for e in active_sources(unit)
    ):
        return True
    mass_meta = unit.spell_modifiers.get("mass_suggestion")
    return bool(
        isinstance(mass_meta, dict)
        and mass_meta.get("status") == "active"
        and "charmed" in unit.conditions
        and mass_meta.get("caster_id") == other.id
    )


def protected_from(unit, source) -> bool:
    if 'protection_from_evil_and_good' not in unit.conditions or source is None:
        return False
    from srd.w4_wards import effective_creature_type
    return effective_creature_type(source) in {'aberration', 'celestial', 'elemental', 'fey', 'fiend', 'undead'}


def protected_condition(unit, source, condition) -> bool:
    if condition == 'frightened' and 'heroism' in unit.conditions:
        return True
    if condition == 'charmed' and 'mind_blank' in unit.conditions:
        return True
    if condition in {'charmed', 'frightened'} and any(
        e.get('spell') == 'calm_emotions' and e.get('mode') == 'suppress'
        for e in active_sources(unit)
    ):
        return True
    return condition in {'charmed','frightened','possessed'} and protected_from(unit, source)


def attack_flags(attacker: Unit, defender: Unit, units=(), *, botanical_context=None) -> tuple[bool, bool]:
    near = max(abs(attacker.position.x - defender.position.x),
               abs(attacker.position.y - defender.position.y)) <= 1
    if botanical_context is not None:
        from adventure.botanical_flight_reach import footprint_distance_feet
        near = footprint_distance_feet(botanical_context.geometry, attacker, defender) <= 5
    ac, dc = set(attacker.conditions), set(defender.conditions)
    adv = bool(dc & {"blinded", "restrained", "paralyzed", "unconscious", "stunned", "petrified"})
    dis = bool(ac & {"blinded", "poisoned", "restrained", "prone"})
    # Irresistible Dance p. 143, rules/SRD_CC_v5.2.pdf.
    adv |= "irresistible_dance" in dc
    dis |= "irresistible_dance" in ac
    # Resurrection p. 158 (dead >= 1 year): Disadvantage on all D20 Tests until Long Rest.
    dis |= "resurrection_taxed" in ac
    # Holy Aura p. 141: attackers have Disadvantage against protected creatures inside the aura.
    if units:
        from srd.spells_l7_l9 import is_protected_by_holy_aura
        dis |= is_protected_by_holy_aura(defender, units)[0]
    dis |= protected_from(defender, attacker)
    if 'faerie_fire' in dc:
        from srd.hide import observer_can_see, would_have_los
        adv |= observer_can_see(attacker, defender, units, botanical_context=botanical_context) and would_have_los(attacker, defender, units, botanical_context=botanical_context)
    from srd.mastery import attack_marks
    mastery_adv, mastery_dis = attack_marks(attacker, defender)
    adv |= mastery_adv
    from srd.feature_rules import has_feat
    adv |= has_feat(attacker, 'grappler') and any(
        e['spell'] == 'grapple' and e['source'] == attacker.id for e in defender.status_sources)
    from srd.wave_d2 import has_familiar_help_advantage
    adv |= has_familiar_help_advantage(attacker, defender)
    dis |= mastery_dis
    if 'grappled' in ac:
        dis |= any(e['spell'] == 'grapple' and e['source'] != defender.id for e in attacker.status_sources)
    if "prone" in dc:
        adv |= near
        dis |= not near
    if "frightened" in ac:
        from srd.hide import observer_can_see, would_have_los
        sources = {e["source"] for e in active_sources(attacker) if e["spell"] == "fear"}
        if attacker.frightened_of:
            sources.add(attacker.frightened_of)
        dis |= any(u.id in sources and observer_can_see(attacker, u, units, botanical_context=botanical_context) and would_have_los(attacker, u, units, botanical_context=botanical_context) for u in units)
    return adv, dis


def damage_after_traits(
    unit: Unit,
    amount: int,
    damage_type: str,
    *,
    source: Unit | None = None,
    extra_resistant: bool = False,
) -> int:
    from srd.barbarian import raging
    from srd.epic_boons import irresistible_offense_ignores_resistance
    kind = damage_type.lower()
    amount = max(0, amount)
    if kind == "thunder" and any(e.get("spell") == "silence" for e in unit.status_sources):
        return 0
    # Mind Blank p. 149, rules/SRD_CC_v5.2.pdf: Immunity to Psychic damage.
    if kind == "psychic" and "mind_blank" in unit.conditions:
        return 0
    if kind and (kind in unit.damage_immunities or 'all' in unit.damage_immunities):
        return 0
    pfe_type = (
        str((unit.spell_modifiers.get("protection_from_energy") or {}).get("damage_type", "")).lower()
        if "protection_from_energy" in unit.conditions
        else ""
    )
    if kind and not irresistible_offense_ignores_resistance(source, kind) and (
        extra_resistant
        or kind in unit.damage_resistances
        or 'all' in unit.damage_resistances
        or 'petrified' in unit.conditions
        or 'warding_bond' in unit.conditions
        or (kind == "poison" and "protection_from_poison" in unit.conditions)
        or (pfe_type and kind == pfe_type)
        or (
            kind in {'bludgeoning', 'piercing', 'slashing'}
            and (raging(unit) or 'wind_walk' in unit.conditions)
        )
    ):
        amount //= 2
    # Resistance precedes Vulnerability; neither stacks. Playing the Game,
    # Resistance and Vulnerability, rules/SRD_CC_v5.2.pdf.
    if kind and (kind in unit.damage_vulnerabilities or 'all' in unit.damage_vulnerabilities):
        amount *= 2
    return amount
