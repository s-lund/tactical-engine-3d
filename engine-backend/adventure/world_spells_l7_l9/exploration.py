"""Exploration / WorldSession consumers for Level 7–9 SRD 5.2 spells.

Canonical rules (Spell Descriptions, rules/SRD_CC_v5.2.pdf; attribution in NOTICE):
- Regenerate (p. 158, 1 min, 1 hr): 4d8 + 15 HP + 1 HP/turn (10 HP/min) for 1 hour.
- Resurrection (p. 158, 1 hr, 1,000+ GP diamond consumed): revive dead non-Undead
  creature (<=100 yr) at full HP, -4 D20 penalty (-1/LR), >=365d caster tax.
- Antipathy/Sympathy (p. 109, 1 hr, 10 days): imbue ally/relic with Antipathy or
  Sympathy targeting a creature kind; carries into combat.
- Tsunami (p. 171, 1 min, Conc 6 rds): stage a tidal wave preparation in exploration
  (or cast in combat via Wish).
- Foresight (p. 134, 1 min, 8 hr): Advantage on all D20 Tests & incoming attack
  Disadvantage on one willing creature; carries into combat.
- True Resurrection (pp. 170–171, 1 hr, 25,000+ GP diamonds consumed): revive dead
  creature (<=200 yr, restores non-Undead form) at full HP with zero penalty.
- Mind Blank (p. 149, 24 hr), Glibness (p. 136, 1 hr), Mass Heal (p. 147, 700 HP),
  Power Word Heal (p. 154, full HP + cures), Wish (p. 175, duplicate L0–L8 spell).
"""
from __future__ import annotations

from typing import Any

from models import Unit, WorldActionView
from srd.abilities import unit_spell_save_dc
from srd.dice import Dice
from srd.status import remove_status, sync_status

ONE_MINUTE_ROUNDS = 10
ONE_HOUR_ROUNDS = 600
EIGHT_HOURS_ROUNDS = 4800
TWENTY_FOUR_HOURS_ROUNDS = 14400
TEN_DAYS_ROUNDS = 144000

EXPLORATION_L7_L9_SPELLS: frozenset[str] = frozenset({
    "regenerate",
    "resurrection",
    "antipathy_sympathy",
    "tsunami",
    "foresight",
    "true_resurrection",
    "mind_blank",
    "glibness",
    "mass_heal",
    "power_word_heal",
    "wish",
})

_PREFIX = "spell-l7:"


def _unit_knows_l7_l9(unit: Unit, spell_id: str) -> bool:
    if spell_id in (unit.granted_abilities or ()):
        return True
    sel = getattr(unit, "spell_selection", None)
    if sel is not None and spell_id in (sel.prepared or ()):
        return True
    return False


def _available_slot_rank(unit: Unit, min_rank: int) -> int | None:
    for r in range(min_rank, 10):
        if int(getattr(unit, f"spell_slots_{r}", 0) or 0) > 0:
            return r
    return None


def _spend_slot(unit: Unit, min_rank: int) -> int:
    rank = _available_slot_rank(unit, min_rank)
    if rank is None:
        raise ValueError(f"Need a level {min_rank}+ spell slot.")
    setattr(unit, f"spell_slots_{rank}", int(getattr(unit, f"spell_slots_{rank}")) - 1)
    return rank


def _advance_clock(session: Any, rounds: int) -> None:
    if rounds <= 0:
        return
    if hasattr(session, "_elapse"):
        session._elapse(rounds)
        return
    if hasattr(session, "elapse_rounds"):
        session.elapse_rounds(rounds)
    elif hasattr(session, "elapsed_rounds"):
        session.elapsed_rounds = int(getattr(session, "elapsed_rounds", 0)) + rounds
    tick_effects(session, rounds)


def _has_gp(session: Any, amount_gp: int) -> bool:
    if amount_gp <= 0:
        return True
    cur = getattr(session, "currency", None)
    if isinstance(cur, dict):
        return int(cur.get("gp", 0)) >= amount_gp
    if isinstance(cur, (int, float)):
        return int(cur) >= amount_gp
    return True


def _charge_gp(session: Any, amount_gp: int) -> bool:
    """Spend GP from session currency (dict or int GP property) when present; return False if insufficient."""
    if amount_gp <= 0:
        return True
    cur = getattr(session, "currency", None)
    if isinstance(cur, dict):
        gp = int(cur.get("gp", 0))
        if gp < amount_gp:
            return False
        cur["gp"] = gp - amount_gp
        return True
    if isinstance(cur, (int, float)):
        gp = int(cur)
        if gp < amount_gp:
            return False
        session.currency = gp - amount_gp
        return True
    return True


def _log_note(session: Any, text: str) -> None:
    if hasattr(session, "_say"):
        session._say(text)
    elif hasattr(session, "_note_learned"):
        session._note_learned(text)


def collect_utility_actions(session: Any, units: dict[str, Unit]) -> list[WorldActionView]:
    rows: list[WorldActionView] = []
    living = [u for u in units.values() if not u.dead and u.hp > 0]
    dead_allies = [u for u in units.values() if u.dead or u.hp <= 0]
    for caster in living:
        if "befuddlement" in caster.conditions or "resurrection_taxed" in caster.conditions:
            continue
        # Regenerate (L7, 1 min)
        if _unit_knows_l7_l9(caster, "regenerate"):
            slot = _available_slot_rank(caster, 7)
            for tgt in living:
                rows.append(WorldActionView(
                    id=f"{_PREFIX}regenerate:{caster.id}:{tgt.id}",
                    label=f"Cast Regenerate on {tgt.name} ({caster.name}, 1 min)",
                    verb="utility_spell",
                    enabled=slot is not None,
                    reason=None if slot else "Need a 7th-level slot.",
                ))
        # Resurrection (L7, 1 hr, 1,000 gp)
        if _unit_knows_l7_l9(caster, "resurrection"):
            slot = _available_slot_rank(caster, 7)
            can_pay = _has_gp(session, 1000)
            res_reason = None if (slot and can_pay) else ("Need a 7th-level slot." if not slot else "Need 1,000 gp diamond.")
            for tgt in dead_allies:
                rows.append(WorldActionView(
                    id=f"{_PREFIX}resurrection:{caster.id}:{tgt.id}",
                    label=f"Cast Resurrection on {tgt.name} ({caster.name}, 1 hr · 1,000 gp)",
                    verb="utility_spell",
                    enabled=res_reason is None,
                    reason=res_reason,
                ))
        # Antipathy/Sympathy (L8, 1 hr)
        if _unit_knows_l7_l9(caster, "antipathy_sympathy"):
            slot = _available_slot_rank(caster, 8)
            for mode in ("antipathy", "sympathy"):
                rows.append(WorldActionView(
                    id=f"{_PREFIX}antipathy_sympathy:{caster.id}:{caster.id}:{mode}",
                    label=f"Cast {mode.title()} Ward on {caster.name} (1 hr · 10 days)",
                    verb="utility_spell",
                    enabled=slot is not None,
                    reason=None if slot else "Need an 8th-level slot.",
                ))
        # Tsunami (L8, 1 min — coastal/outdoor surge preparation)
        if _unit_knows_l7_l9(caster, "tsunami"):
            slot = _available_slot_rank(caster, 8)
            rows.append(WorldActionView(
                id=f"{_PREFIX}tsunami:{caster.id}:{caster.id}",
                label=f"Channel Tsunami Surge ({caster.name}, 1 min)",
                verb="utility_spell",
                enabled=slot is not None,
                reason=None if slot else "Need an 8th-level slot.",
            ))
        # Mind Blank (L8, 24 hr)
        if _unit_knows_l7_l9(caster, "mind_blank"):
            slot = _available_slot_rank(caster, 8)
            for tgt in living:
                rows.append(WorldActionView(
                    id=f"{_PREFIX}mind_blank:{caster.id}:{tgt.id}",
                    label=f"Cast Mind Blank on {tgt.name} ({caster.name}, 24 hr)",
                    verb="utility_spell",
                    enabled=slot is not None,
                    reason=None if slot else "Need an 8th-level slot.",
                ))
        # Glibness (L8, 1 hr)
        if _unit_knows_l7_l9(caster, "glibness"):
            slot = _available_slot_rank(caster, 8)
            rows.append(WorldActionView(
                id=f"{_PREFIX}glibness:{caster.id}:{caster.id}",
                label=f"Cast Glibness ({caster.name}, 1 hr)",
                verb="utility_spell",
                enabled=slot is not None,
                reason=None if slot else "Need an 8th-level slot.",
            ))
        # Foresight (L9, 1 min, 8 hr)
        if _unit_knows_l7_l9(caster, "foresight"):
            slot = _available_slot_rank(caster, 9)
            for tgt in living:
                rows.append(WorldActionView(
                    id=f"{_PREFIX}foresight:{caster.id}:{tgt.id}",
                    label=f"Cast Foresight on {tgt.name} ({caster.name}, 1 min · 8 hr)",
                    verb="utility_spell",
                    enabled=slot is not None,
                    reason=None if slot else "Need a 9th-level slot.",
                ))
        # True Resurrection (L9, 1 hr, 25,000 gp)
        if _unit_knows_l7_l9(caster, "true_resurrection"):
            slot = _available_slot_rank(caster, 9)
            can_pay = _has_gp(session, 25000)
            tres_reason = None if (slot and can_pay) else ("Need a 9th-level slot." if not slot else "Need 25,000 gp diamonds.")
            for tgt in dead_allies:
                rows.append(WorldActionView(
                    id=f"{_PREFIX}true_resurrection:{caster.id}:{tgt.id}",
                    label=f"Cast True Resurrection on {tgt.name} ({caster.name}, 1 hr · 25,000 gp)",
                    verb="utility_spell",
                    enabled=tres_reason is None,
                    reason=tres_reason,
                ))
        # Mass Heal (L9) & Power Word Heal (L9)
        if _unit_knows_l7_l9(caster, "mass_heal") and any(u.hp < u.hp_max for u in living):
            slot = _available_slot_rank(caster, 9)
            rows.append(WorldActionView(
                id=f"{_PREFIX}mass_heal:{caster.id}:{caster.id}",
                label=f"Cast Mass Heal (700 HP pool, {caster.name})",
                verb="utility_spell",
                enabled=slot is not None,
                reason=None if slot else "Need a 9th-level slot.",
            ))
        if _unit_knows_l7_l9(caster, "power_word_heal"):
            slot = _available_slot_rank(caster, 9)
            for tgt in living:
                if tgt.hp < tgt.hp_max or bool({"charmed", "frightened", "paralyzed", "poisoned", "stunned"} & set(tgt.conditions)):
                    rows.append(WorldActionView(
                        id=f"{_PREFIX}power_word_heal:{caster.id}:{tgt.id}",
                        label=f"Cast Power Word Heal on {tgt.name} ({caster.name})",
                        verb="utility_spell",
                        enabled=slot is not None,
                        reason=None if slot else "Need a 9th-level slot.",
                    ))
        # Wish (L9): primary SRD mode — duplicate an exploration restoration/buff L0–L8 spell without components or casting time.
        if _unit_knows_l7_l9(caster, "wish"):
            slot = _available_slot_rank(caster, 9)
            for dup_id, dup_lbl in (
                ("regenerate", "Regenerate (4d8+15 HP + 1 HP/rd)"),
                ("mind_blank", "Mind Blank (24 hr Psychic/Charmed immunity)"),
                ("glibness", "Glibness (1 hr CHA d20 floor 15)"),
            ):
                rows.append(WorldActionView(
                    id=f"{_PREFIX}wish:{caster.id}:{caster.id}:{dup_id}",
                    label=f"Cast Wish → Duplicate {dup_lbl} ({caster.name})",
                    verb="utility_spell",
                    enabled=slot is not None,
                    reason=None if slot else "Need a 9th-level slot.",
                ))
            for tgt in dead_allies:
                rows.append(WorldActionView(
                    id=f"{_PREFIX}wish:{caster.id}:{tgt.id}:resurrection",
                    label=f"Cast Wish → Duplicate Resurrection on {tgt.name} ({caster.name}, no diamond)",
                    verb="utility_spell",
                    enabled=slot is not None,
                    reason=None if slot else "Need a 9th-level slot.",
                ))
    return rows


def dispatch_l7_l9_world_action(session: Any, action_id: str) -> bool:
    if not action_id.startswith(_PREFIX):
        return False
    parts = action_id[len(_PREFIX):].split(":")
    if len(parts) < 3:
        return False
    spell_id, caster_id, target_id = parts[0], parts[1], parts[2]
    extra = parts[3] if len(parts) > 3 else ""
    if spell_id not in EXPLORATION_L7_L9_SPELLS:
        return False
    units = session._resource_units() if hasattr(session, "_resource_units") else session.units
    caster = units.get(caster_id)
    target = units.get(target_id)
    if caster is None or target is None or caster.dead or caster.hp <= 0:
        raise ValueError("Caster or target is unavailable.")
    dice = Dice(getattr(session, "rng", None))

    if spell_id == "regenerate":
        _spend_slot(caster, 7)
        rolled = dice.roll(4, 8) + 15
        healed = min(rolled, target.hp_max - max(0, target.hp))
        target.hp = max(0, target.hp) + healed
        target.status_sources.append({"spell": "regenerate", "source": caster.id, "side": caster.controller, "slot": 7, "rounds": ONE_HOUR_ROUNDS, "conditions": ["regenerate"]})
        target.timed_conditions["regenerate"] = ONE_HOUR_ROUNDS
        sync_status(target)
        _advance_clock(session, ONE_MINUTE_ROUNDS)
        _log_note(session, f"{caster.name} casts Regenerate on {target.name} (+{healed} HP, +1 HP/round for 1 hour).")
        return True

    if spell_id == "resurrection":
        if not target.dead and target.hp > 0:
            raise ValueError("Resurrection targets a dead creature.")
        if (target.creature_type or "").lower() == "undead":
            raise ValueError("Resurrection cannot revive an Undead creature.")
        if not _charge_gp(session, 1000):
            raise ValueError("Resurrection consumes a diamond worth at least 1,000 GP.")
        _spend_slot(caster, 7)
        from game_spells_l7_l9.l7_spells import revive_unit_resurrection
        revive_unit_resurrection(target, true_resurrection=False)
        dead_days = int((target.spell_modifiers.get("death_meta") or {}).get("days_dead", 0))
        if dead_days >= 365:
            caster.status_sources.append({"spell": "resurrection_taxed", "source": caster.id, "side": caster.controller, "slot": 7, "rounds": 9999, "permanent": True, "conditions": ["resurrection_taxed"]})
            sync_status(caster)
        _advance_clock(session, ONE_HOUR_ROUNDS)
        _log_note(session, f"{caster.name} revives {target.name} with Resurrection at full {target.hp_max} HP (-4 D20 Test penalty, -1 per Long Rest).")
        return True

    if spell_id == "true_resurrection":
        if not target.dead and target.hp > 0:
            raise ValueError("True Resurrection targets a dead creature.")
        if not _charge_gp(session, 25000):
            raise ValueError("True Resurrection consumes diamonds worth at least 25,000 GP.")
        _spend_slot(caster, 9)
        from game_spells_l7_l9.l7_spells import revive_unit_resurrection
        revive_unit_resurrection(target, true_resurrection=True)
        _advance_clock(session, ONE_HOUR_ROUNDS)
        _log_note(session, f"{caster.name} restores {target.name} with True Resurrection at full {target.hp_max} HP with no penalty!")
        return True

    if spell_id == "foresight":
        _spend_slot(caster, 9)
        from game_spells_l7_l9.l9_spells import apply_foresight_buff
        apply_foresight_buff(units.values(), caster, target)
        _advance_clock(session, ONE_MINUTE_ROUNDS)
        _log_note(session, f"{caster.name} casts Foresight on {target.name} (8 hours: Advantage on all D20 Tests, attackers have Disadvantage).")
        return True

    if spell_id == "antipathy_sympathy":
        mode = extra if extra in {"antipathy", "sympathy"} else "antipathy"
        ctype = "undead"
        _spend_slot(caster, 8)
        dc = unit_spell_save_dc(caster, "antipathy_sympathy")
        target.spell_modifiers["antipathy_sympathy"] = {
            "caster_id": caster.id, "mode": mode, "creature_type": ctype, "dc": dc, "rounds_left": TEN_DAYS_ROUNDS,
        }
        target.timed_conditions["antipathy_sympathy"] = TEN_DAYS_ROUNDS
        target.status_sources.append({"spell": "antipathy_sympathy_host", "source": caster.id, "side": caster.controller, "slot": 8, "rounds": TEN_DAYS_ROUNDS, "permanent": True, "conditions": ["antipathy_sympathy"]})
        sync_status(target)
        _advance_clock(session, ONE_HOUR_ROUNDS)
        _log_note(session, f"{caster.name} casts Antipathy/Sympathy ({mode.title()} vs {ctype.title()}s) on {target.name} for 10 days.")
        return True

    if spell_id == "tsunami":
        _spend_slot(caster, 8)
        caster.spell_modifiers["tsunami_prepared"] = {"rounds_left": 6, "dc": unit_spell_save_dc(caster, "tsunami")}
        _advance_clock(session, ONE_MINUTE_ROUNDS)
        _log_note(session, f"{caster.name} channels a 300-foot Tsunami surge across the approaches (6 rounds).")
        return True

    if spell_id == "mind_blank":
        _spend_slot(caster, 8)
        target.status_sources.append({"spell": "mind_blank", "source": caster.id, "side": caster.controller, "slot": 8, "rounds": TWENTY_FOUR_HOURS_ROUNDS, "conditions": ["mind_blank"]})
        target.timed_conditions["mind_blank"] = TWENTY_FOUR_HOURS_ROUNDS
        remove_status(target, condition="charmed")
        sync_status(target)
        _log_note(session, f"{caster.name} casts Mind Blank on {target.name} (24 hours: Psychic & Charmed immunity).")
        return True

    if spell_id == "glibness":
        _spend_slot(caster, 8)
        caster.status_sources.append({"spell": "glibness", "source": caster.id, "side": caster.controller, "slot": 8, "rounds": ONE_HOUR_ROUNDS, "conditions": ["glibness"]})
        caster.timed_conditions["glibness"] = ONE_HOUR_ROUNDS
        sync_status(caster)
        _log_note(session, f"{caster.name} casts Glibness (1 hour: Charisma checks floor d20 at 15).")
        return True

    if spell_id == "mass_heal":
        _spend_slot(caster, 9)
        pool = 700
        for u in units.values():
            if u.dead or u.hp <= 0 or pool <= 0:
                continue
            give = min(pool, max(0, u.hp_max - u.hp))
            if give > 0:
                pool -= give
                u.hp += give
                for cond in ("blinded", "deafened", "poisoned"):
                    remove_status(u, condition=cond)
                sync_status(u)
        _log_note(session, f"{caster.name} casts Mass Heal, flooding the party with up to 700 HP of healing!")
        return True

    if spell_id == "power_word_heal":
        _spend_slot(caster, 9)
        target.hp = target.hp_max
        for cond in ("charmed", "frightened", "paralyzed", "poisoned", "stunned", "prone"):
            remove_status(target, condition=cond)
        sync_status(target)
        _log_note(session, f"{caster.name} speaks Power Word Heal on {target.name}, restoring full HP and ending ailments!")
        return True

    if spell_id == "wish":
        _spend_slot(caster, 9)
        dup_id = extra or "regenerate"
        if dup_id == "resurrection":
            from game_spells_l7_l9.l7_spells import revive_unit_resurrection
            revive_unit_resurrection(target, true_resurrection=False)
            _log_note(session, f"{caster.name}'s Wish duplicates Resurrection on {target.name} without components or casting time!")
        elif dup_id == "mind_blank":
            target.status_sources.append({"spell": "mind_blank", "source": caster.id, "side": caster.controller, "slot": 8, "rounds": TWENTY_FOUR_HOURS_ROUNDS, "conditions": ["mind_blank"]})
            target.timed_conditions["mind_blank"] = TWENTY_FOUR_HOURS_ROUNDS
            remove_status(target, condition="charmed")
            sync_status(target)
            _log_note(session, f"{caster.name}'s Wish duplicates Mind Blank on {target.name} (24 hr).")
        elif dup_id == "glibness":
            caster.status_sources.append({"spell": "glibness", "source": caster.id, "side": caster.controller, "slot": 8, "rounds": ONE_HOUR_ROUNDS, "conditions": ["glibness"]})
            caster.timed_conditions["glibness"] = ONE_HOUR_ROUNDS
            sync_status(caster)
            _log_note(session, f"{caster.name}'s Wish duplicates Glibness (1 hr).")
        else:
            rolled = dice.roll(4, 8) + 15
            healed = min(rolled, target.hp_max - max(0, target.hp))
            target.hp = max(0, target.hp) + healed
            target.status_sources.append({"spell": "regenerate", "source": caster.id, "side": caster.controller, "slot": 7, "rounds": ONE_HOUR_ROUNDS, "conditions": ["regenerate"]})
            target.timed_conditions["regenerate"] = ONE_HOUR_ROUNDS
            sync_status(target)
            _log_note(session, f"{caster.name}'s Wish duplicates Regenerate on {target.name} (+{healed} HP, 1 hr).")
        return True

    return False


def tick_effects(session: Any, rounds: int) -> None:
    """Tick Regenerate (+1 HP/round), Foresight, Mind Blank, Glibness, Antipathy/Sympathy in exploration."""
    if rounds <= 0:
        return
    units = session._resource_units() if hasattr(session, "_resource_units") else getattr(session, "units", {})
    for u in units.values():
        if u.dead:
            continue
        if "regenerate" in u.conditions:
            rem = int(u.timed_conditions.get("regenerate", 0))
            active_rounds = min(rounds, max(0, rem))
            if active_rounds > 0 and u.hp < u.hp_max:
                u.hp = min(u.hp_max, max(0, u.hp) + active_rounds)
        for cond in ("regenerate", "foresight", "mind_blank", "glibness", "antipathy_sympathy"):
            if cond in u.timed_conditions:
                rem = int(u.timed_conditions[cond]) - rounds
                if rem <= 0:
                    u.timed_conditions.pop(cond, None)
                    remove_status(u, spell=cond)
                    if cond == "antipathy_sympathy":
                        remove_status(u, spell="antipathy_sympathy_host")
                        u.spell_modifiers.pop("antipathy_sympathy", None)
                    u.conditions = [c for c in u.conditions if c != cond]
                    sync_status(u)
                else:
                    u.timed_conditions[cond] = rem
