"""Exploration runtime consumer for Level 5 Reincarnate (`reincarnate`).

Canonical rules sources (`rules/SRD_CC_v5.2.pdf`; attribution in repo-root NOTICE):
- Spell Descriptions -> Reincarnate, `rules/SRD_CC_v5.2.pdf`, p. 158
- Spellcasting -> Casting a Spell -> Longer Casting Times, `rules/SRD_CC_v5.2.pdf`, p. 105
- Character Origins -> Character Species, `rules/SRD_CC_v5.2.pdf`, pp. 83-86
- User-approved adaptation contracts A3 + A4 (`docs/c5-l4-l6-spell-adaptations.md`)
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any

from models import CharacterRecord, Unit, WorldActionView, WorldPromptView
from srd.c5_l4_l6_spells import available_l4_l6_ranks, spend_l4_l6_slot
from srd.species import SPECIES
from srd.spells_l4_l6.reincarnate import (
    ABILITY_DEF,
    REINCARNATE_CAST_ROUNDS,
    REINCARNATE_COST_GP,
    REINCARNATE_OILS_ITEM_IDS,
    SPELL_ID,
    SPELL_LIST_ENTRY,
    SPELL_SPEC,
    ReincarnateOutcome,
    apply_reincarnate_species,
    install_abilities,
    next_required_reincarnate_choice,
    roll_reincarnate_species,
    validate_reincarnate_target,
)

if TYPE_CHECKING:
    from adventure.world import WorldSession

PROMPT_STATE_KEY = "w5_reincarnate_prompt"
ACTION_PREFIX = "spell-w5:reincarnate"


def _unit_has_reincarnate(unit: Unit) -> bool:
    if SPELL_ID in (unit.granted_abilities or ()):
        return True
    sel = unit.spell_selection
    if sel is not None and SPELL_ID in (sel.prepared or ()):
        return True
    if SPELL_ID in (unit.magical_discoveries or ()):
        return True
    return False


def _caster_eligible(world: WorldSession, caster: Unit) -> tuple[bool, str | None]:
    if hasattr(world, "_w4_caster_eligible"):
        ok = bool(world._w4_caster_eligible(caster))
    else:
        ok = caster.hp > 0 and not caster.dead
    return (True, None) if ok else (False, f"{caster.name} cannot cast spells now.")


def _slot_status(caster: Unit) -> tuple[bool, str | None, str]:
    ranks = available_l4_l6_ranks(caster, 5)
    if ranks:
        return True, None, f"L{ranks[0]} slot"
    return False, "No level 5+ spell slots remaining.", "L5+ slot"


def _find_carried_oils(world: WorldSession) -> tuple[str, Any] | None:
    """Locate a physical rare-oils component in party inventory or carried gear."""
    for item_id in REINCARNATE_OILS_ITEM_IDS:
        if int(world.inventory.get(item_id, 0)) > 0:
            return ("inventory", item_id)
    for slot in world.party_slots:
        rec = slot.record
        if rec is None:
            continue
        for stack in rec.carried:
            if stack.id in REINCARNATE_OILS_ITEM_IDS and stack.qty > 0:
                return ("carried", (rec, stack.id))
        for s_idx, stash_item in enumerate(rec.stash):
            if stash_item.id in REINCARNATE_OILS_ITEM_IDS:
                return ("stash", (rec, s_idx))
    return None


def _oils_afford(world: WorldSession) -> tuple[bool, str | None, str]:
    found = _find_carried_oils(world)
    if found is not None:
        return True, None, "rare oils"
    if hasattr(world, "_w5_gp_afford"):
        return world._w5_gp_afford(REINCARNATE_COST_GP, "rare oils")
    if world.currency >= REINCARNATE_COST_GP:
        return True, None, f"{REINCARNATE_COST_GP} gp"
    return (
        False,
        f"Requires rare oils worth {REINCARNATE_COST_GP} gp (consumed by the spell).",
        f"{REINCARNATE_COST_GP} gp",
    )


def _oils_spend(world: WorldSession) -> str:
    found = _find_carried_oils(world)
    if found is not None:
        source, detail = found
        if source == "inventory":
            item_id = str(detail)
            rem = int(world.inventory.get(item_id, 0)) - 1
            if rem > 0:
                world.inventory[item_id] = rem
            else:
                world.inventory.pop(item_id, None)
            return "rare oils (1,000 gp component consumed)"
        if source == "carried":
            rec, item_id = detail
            for stack in rec.carried:
                if stack.id == item_id and stack.qty > 0:
                    stack.qty -= 1
                    break
            rec.carried = [s for s in rec.carried if s.qty > 0]
            if world.persist_stash is not None:
                world.persist_stash(rec)
            return "rare oils (1,000 gp component consumed)"
        if source == "stash":
            rec, idx = detail
            rec.stash.pop(int(idx))
            if world.persist_stash is not None:
                world.persist_stash(rec)
            return "rare oils (1,000 gp component consumed)"
    if hasattr(world, "_w5_gp_spend"):
        label = world._w5_gp_spend(REINCARNATE_COST_GP, "rare oils")
        return f"{label} rare oils"
    ok, reason, label = _oils_afford(world)
    if not ok:
        raise ValueError(reason or "Requires rare oils worth 1,000 gp (consumed by the spell).")
    world.currency -= REINCARNATE_COST_GP
    return f"{label} rare oils"


def _slot_for(world: WorldSession, hero_id: str):
    return next((s for s in world.party_slots if s.id == hero_id), None)


def _sync_reincarnated_member(world: WorldSession, unit: Unit, record: CharacterRecord | None) -> None:
    world.party_hp[unit.id] = (unit.hp, unit.hp_max)
    for slot in world.party_slots:
        if slot.id == unit.id:
            slot.kind = unit.kind
            if record is not None:
                slot.record = record
    if hasattr(world, "_sync_party_unit"):
        world._sync_party_unit(unit.id, unit)
    elif hasattr(world, "party_combatants") and isinstance(world.party_combatants, dict):
        from adventure.resources import durable_copy
        world.party_combatants[unit.id] = durable_copy(unit)


def _format_roll_chain(rolls: list[int] | tuple[int, ...], species_id: str) -> str:
    spec_name = SPECIES[species_id].name
    if len(rolls) > 1:
        chain = " -> ".join(str(r) for r in rolls)
        return f"1d10 [{chain}, rerolling 1]: {spec_name}"
    return f"1d10 [{rolls[0]}]: {spec_name}"


def _finalize_world_reincarnate(
    world: WorldSession,
    *,
    caster: Unit,
    target: Unit,
    record: CharacterRecord | None,
    species_id: str,
    rolls: list[int] | tuple[int, ...],
    rank: int,
    oils_note: str,
    choices: Mapping[str, Any],
) -> ReincarnateOutcome:
    outcome = apply_reincarnate_species(
        target,
        record,
        new_species_id=species_id,
        choices=choices,
    )
    _sync_reincarnated_member(world, target, record)
    world.equipment_state.pop(PROMPT_STATE_KEY, None)
    roll_desc = _format_roll_chain(rolls, species_id)
    lin_desc = f" ({outcome.new_lineage.replace('_', ' ').title()})" if outcome.new_lineage else ""
    old_name = SPECIES[outcome.old_species_id].name if outcome.old_species_id in SPECIES else outcome.old_species_id
    world._note_learned(
        f"{caster.name} completes Reincarnate (L{rank}, 1 hour, {oils_note}) on {target.name} — "
        f"{roll_desc}{lin_desc}. {target.name} returns to life in a new {SPECIES[species_id].name} body "
        f"(replacing {old_name} traits; {target.hp}/{target.hp_max} HP)."
    )
    return outcome


def prompt_view(world: WorldSession) -> WorldPromptView | None:
    """Build sticky backend `WorldPromptView` for confirmation or required species choices."""
    if world.mode != "explore" or world.dialogue_node:
        return None
    pending = world.equipment_state.get(PROMPT_STATE_KEY)
    if not isinstance(pending, dict):
        return None
    stage = str(pending.get("stage") or "")
    caster_id = str(pending.get("caster_id") or "")
    target_id = str(pending.get("target_id") or "")
    units = world._resource_units()
    caster = units.get(caster_id)
    target = units.get(target_id)
    slot = _slot_for(world, target_id)
    record = slot.record if slot is not None else None
    if caster is None or target is None:
        world.equipment_state.pop(PROMPT_STATE_KEY, None)
        return None

    if stage == "confirm":
        ok_c, r_c = _caster_eligible(world, caster)
        ok_s, r_s, slot_lbl = _slot_status(caster)
        ok_o, r_o, oils_lbl = _oils_afford(world)
        r_t = validate_reincarnate_target(target, elapsed_rounds=world.elapsed_rounds, record=record)
        reason = (None if ok_c else r_c) or r_t or (None if ok_s else r_s) or (None if ok_o else r_o)
        return WorldPromptView(
            id=f"w5_reincarnate_confirm:{caster_id}:{target_id}",
            title=f"Reincarnate — {target.name}",
            description=(
                f"Spend 1 hour, 1 {slot_lbl}, and {oils_lbl} (consumed) to form a new adult body "
                f"for {target.name} (1d10 species table). Cancel spends nothing."
            ),
            options=[
                WorldActionView(
                    id=f"spell-w5:reincarnate:{caster_id}:confirm:{target_id}",
                    label=f"Begin Reincarnate on {target.name} ({slot_lbl}, {oils_lbl}, 1 hr)",
                    verb="utility_spell",
                    enabled=reason is None,
                    reason=reason,
                )
            ],
            cancel_action_id=f"spell-w5:reincarnate:{caster_id}:cancel",
        )

    if stage == "choose":
        species_id = str(pending.get("species_id") or "")
        choices = dict(pending.get("choices") or {})
        rolls = list(pending.get("rolls") or [])
        next_prompt = next_required_reincarnate_choice(species_id, target, record, choices)
        if next_prompt is None:
            return None
        spec_name = SPECIES[species_id].name
        roll_desc = _format_roll_chain(rolls, species_id) if rolls else spec_name
        options = [
            WorldActionView(
                id=f"spell-w5:reincarnate:{caster_id}:pick:{next_prompt.key}:{opt.id}",
                label=f"{next_prompt.label}: {opt.label}",
                verb="utility_spell",
                enabled=True,
            )
            for opt in next_prompt.options
        ]
        return WorldPromptView(
            id=f"w5_reincarnate_choose:{target_id}:{next_prompt.key}",
            title=f"Reincarnate ({roll_desc}) — {next_prompt.label}",
            description=f"{target.name}'s new {spec_name} body requires: {next_prompt.label}.",
            options=options,
            cancel_action_id="",
        )
    return None


def build_world_actions(
    world: WorldSession,
    units: dict[str, Unit] | None = None,
) -> list[WorldActionView]:
    """Return explore-mode `WorldActionView` entries for `Reincarnate` and any open prompt."""
    if world.mode != "explore" or world.dialogue_node:
        return []
    rows: list[WorldActionView] = []
    if units is None:
        units = world._resource_units()
    pending = world.equipment_state.get(PROMPT_STATE_KEY)
    choosing_active = isinstance(pending, dict) and pending.get("stage") == "choose"

    if not choosing_active:
        for slot in world.party_slots:
            caster = units.get(slot.id)
            if caster is None or not _unit_has_reincarnate(caster):
                continue
            ok_c, r_c = _caster_eligible(world, caster)
            ok_s, r_s, slot_lbl = _slot_status(caster)
            ok_o, r_o, oils_lbl = _oils_afford(world)
            base_reason = (None if ok_c else r_c) or (None if ok_s else r_s) or (None if ok_o else r_o)
            for target_slot in world.party_slots:
                target = units.get(target_slot.id)
                if target is None or not target.dead:
                    continue
                t_reason = validate_reincarnate_target(
                    target,
                    elapsed_rounds=world.elapsed_rounds,
                    record=target_slot.record,
                )
                reason = t_reason or base_reason
                rows.append(
                    WorldActionView(
                        id=f"spell-w5:reincarnate:{caster.id}:{target.id}",
                        label=f"Cast Reincarnate on {target.name} ({caster.name}, 1 hr, {slot_lbl}, {oils_lbl})",
                        verb="utility_spell",
                        enabled=reason is None,
                        reason=reason,
                    )
                )

    pview = prompt_view(world)
    if pview is not None:
        rows.extend(pview.options)
        if pview.cancel_action_id:
            rows.append(
                WorldActionView(
                    id=pview.cancel_action_id,
                    label="Cancel Reincarnate",
                    verb="utility_spell",
                    enabled=True,
                )
            )
    return rows


def handle_world_action(world: WorldSession, action_id: str) -> bool:
    """Resolve `spell-w5:reincarnate:<caster>:...` actions on `WorldSession`. Returns True if handled."""
    if not action_id.startswith("spell-w5:reincarnate:"):
        return False
    if world.mode != "explore" or world.dialogue_node:
        raise ValueError("Reincarnate can only be cast during quiet exploration.")

    parts = action_id.split(":")
    if len(parts) < 4:
        raise ValueError("Malformed Reincarnate action.")
    caster_id = parts[2]
    op_or_target = parts[3]

    # 1. Zero-spend cancellation before ritual commitment: `spell-w5:reincarnate:<caster>:cancel`
    if op_or_target == "cancel":
        if len(parts) != 4:
            raise ValueError("Malformed Reincarnate cancel action.")
        pending = world.equipment_state.get(PROMPT_STATE_KEY)
        if not isinstance(pending, dict) or pending.get("stage") != "confirm":
            raise ValueError("There is no unconfirmed Reincarnate cast to cancel.")
        world.equipment_state.pop(PROMPT_STATE_KEY, None)
        world._note_learned("Canceled Reincarnate without spending a spell slot or rare oils.")
        return True

    units = world._resource_units()

    # 2. Step-by-step choice selection after 1d10 species roll: `spell-w5:reincarnate:<caster>:pick:<key>:<value>`
    if op_or_target == "pick":
        pick_parts = action_id.split(":", 5)
        if len(pick_parts) != 6:
            raise ValueError("Malformed Reincarnate choice action.")
        _, _, _, _, key, value = pick_parts
        pending = world.equipment_state.get(PROMPT_STATE_KEY)
        if not isinstance(pending, dict) or pending.get("stage") != "choose":
            raise ValueError("No pending Reincarnate species choice is active.")
        caster = units.get(str(pending.get("caster_id") or ""))
        target_id = str(pending.get("target_id") or "")
        target = units.get(target_id)
        slot = _slot_for(world, target_id)
        record = slot.record if slot is not None else None
        if caster is None or target is None:
            world.equipment_state.pop(PROMPT_STATE_KEY, None)
            raise ValueError("Reincarnate target is no longer available.")
        species_id = str(pending["species_id"])
        choices = dict(pending.get("choices") or {})
        expected = next_required_reincarnate_choice(species_id, target, record, choices)
        if expected is None or expected.key != key:
            raise ValueError(f"Unexpected Reincarnate choice key: {key!r}.")
        allowed_ids = {opt.id for opt in expected.options}
        if value not in allowed_ids:
            raise ValueError(f"Invalid option {value!r} for {expected.label}.")
        choices[key] = value
        pending["choices"] = choices
        still_needed = next_required_reincarnate_choice(species_id, target, record, choices)
        if still_needed is None:
            _finalize_world_reincarnate(
                world,
                caster=caster,
                target=target,
                record=record,
                species_id=species_id,
                rolls=list(pending.get("rolls") or []),
                rank=int(pending.get("rank", 5)),
                oils_note=str(pending.get("oils_note") or "1,000 gp rare oils"),
                choices=choices,
            )
        return True

    # 3. Commit ritual, spend oils + L5+ slot + 1 hour, roll 1d10 species table:
    #    `spell-w5:reincarnate:<caster>:confirm:<target>`
    if op_or_target == "confirm":
        if len(parts) != 5:
            raise ValueError("Malformed Reincarnate confirm action.")
        target_id = parts[4]
        pending = world.equipment_state.get(PROMPT_STATE_KEY)
        if isinstance(pending, dict) and pending.get("stage") == "choose":
            raise ValueError("Finish the active Reincarnate species choices first.")
        caster = units.get(caster_id)
        target = units.get(target_id)
        slot = _slot_for(world, target_id)
        record = slot.record if slot is not None else None
        if caster is None or not _unit_has_reincarnate(caster):
            raise ValueError("Caster does not have Reincarnate prepared.")
        ok_c, r_c = _caster_eligible(world, caster)
        if not ok_c:
            raise ValueError(r_c or f"{caster.name} cannot cast spells now.")
        t_reason = validate_reincarnate_target(target, elapsed_rounds=world.elapsed_rounds, record=record)
        if t_reason is not None:
            raise ValueError(t_reason)
        assert target is not None
        ok_s, r_s, _ = _slot_status(caster)
        if not ok_s:
            raise ValueError(r_s or "No level 5+ spell slots remaining.")
        ok_o, r_o, _ = _oils_afford(world)
        if not ok_o:
            raise ValueError(r_o or "Requires rare oils worth 1,000 gp (consumed by the spell).")

        oils_note = _oils_spend(world)
        rank = spend_l4_l6_slot(caster, 5)
        if hasattr(world, "_elapse"):
            world._elapse(REINCARNATE_CAST_ROUNDS)
        else:
            world.elapsed_rounds += REINCARNATE_CAST_ROUNDS
        species_id, rolls = roll_reincarnate_species(world.rng)
        needed = next_required_reincarnate_choice(species_id, target, record, {})
        if needed is None:
            _finalize_world_reincarnate(
                world,
                caster=caster,
                target=target,
                record=record,
                species_id=species_id,
                rolls=rolls,
                rank=rank,
                oils_note=oils_note,
                choices={},
            )
        else:
            spec_name = SPECIES[species_id].name
            world.equipment_state[PROMPT_STATE_KEY] = {
                "stage": "choose",
                "caster_id": caster_id,
                "target_id": target_id,
                "species_id": species_id,
                "rolls": list(rolls),
                "rank": rank,
                "oils_note": oils_note,
                "choices": {},
            }
            world._note_learned(
                f"{caster.name} completes the 1-hour Reincarnate ritual (L{rank}, {oils_note}) on "
                f"{target.name} — {_format_roll_chain(rolls, species_id)}. Choose {spec_name} traits to complete revival."
            )
        return True

    # 4. Open zero-spend confirmation prompt: `spell-w5:reincarnate:<caster>:<target>`
    if len(parts) != 4:
        raise ValueError("Malformed Reincarnate target action.")
    target_id = op_or_target
    pending = world.equipment_state.get(PROMPT_STATE_KEY)
    if isinstance(pending, dict) and pending.get("stage") == "choose":
        raise ValueError("Finish the active Reincarnate species choices first.")
    caster = units.get(caster_id)
    target = units.get(target_id)
    slot = _slot_for(world, target_id)
    record = slot.record if slot is not None else None
    if caster is None or not _unit_has_reincarnate(caster):
        raise ValueError("Caster does not have Reincarnate prepared.")
    ok_c, r_c = _caster_eligible(world, caster)
    if not ok_c:
        raise ValueError(r_c or f"{caster.name} cannot cast spells now.")
    t_reason = validate_reincarnate_target(target, elapsed_rounds=world.elapsed_rounds, record=record)
    if t_reason is not None:
        raise ValueError(t_reason)
    ok_s, r_s, _ = _slot_status(caster)
    if not ok_s:
        raise ValueError(r_s or "No level 5+ spell slots remaining.")
    ok_o, r_o, _ = _oils_afford(world)
    if not ok_o:
        raise ValueError(r_o or "Requires rare oils worth 1,000 gp (consumed by the spell).")
    world.equipment_state[PROMPT_STATE_KEY] = {
        "stage": "confirm",
        "caster_id": caster_id,
        "target_id": target_id,
    }
    return True


def tick_world_effects(world: WorldSession, rounds: int) -> None:
    """Reincarnate is Instantaneous/permanent (`permanent_record`); no timed expiry."""
    return None


def resolve_district_reincarnate(
    state: Any,
    program: Any,
    rng: Any,
    *,
    caster_id: str,
    target_id: str,
    choices: Mapping[str, Any] | None = None,
    forced_species_id: str | None = None,
    work: Any = None,
) -> tuple[str, ReincarnateOutcome | None, tuple[int, ...]]:
    """District-campaign exploration consumer for Reincarnate (1h, L5+ slot, 1,000 gp rare oils).

    Validates remains, Humanoid eligibility, <= 10-day death window (cross-checking
    `state.native_corpse_stamps` when present), L5+ slot, and carried rare oils or
    1,000 gp party funds BEFORE any spend or RNG roll.
    """
    from adventure import district_devices as devices
    from adventure import district_services as services
    from adventure.district import IntentError

    if caster_id not in state.party.units or caster_id not in state.party.records:
        raise IntentError("Caster not found in expedition party.")
    if target_id not in state.party.units or target_id not in state.party.records:
        raise IntentError("Choose a fallen party member for Reincarnate.")
    caster = state.party.units[caster_id]
    target = state.party.units[target_id]
    target_rec = state.party.records[target_id]
    if caster.dead or caster.hp <= 0:
        raise IntentError(f"{caster.name} cannot cast Reincarnate while incapacitated.")
    if not _unit_has_reincarnate(caster):
        raise IntentError(f"{caster.name} does not have Reincarnate prepared.")

    stamp = (getattr(state, "native_corpse_stamps", None) or {}).get(target_id)
    if stamp is not None and target.death_round is None:
        target.death_round = stamp.death_round
    t_reason = validate_reincarnate_target(target, elapsed_rounds=state.elapsed_rounds, record=target_rec)
    if t_reason is not None:
        raise IntentError(t_reason)

    ranks = available_l4_l6_ranks(caster, 5)
    if not ranks:
        raise IntentError("No level 5+ spell slots remaining for Reincarnate.")

    oils_holder = None
    for rec in state.party.records.values():
        for stack in rec.carried:
            if stack.id in REINCARNATE_OILS_ITEM_IDS and stack.qty > 0:
                oils_holder = (rec, stack.id)
                break
        if oils_holder is not None:
            break
    if oils_holder is None and state.party.currency_gp < REINCARNATE_COST_GP:
        raise IntentError(f"Reincarnate requires rare oils worth {REINCARNATE_COST_GP} gp (consumed).")

    # If a specific species is already rolled/known, pre-validate choices before spending!
    if forced_species_id is not None:
        from srd.spells_l4_l6.reincarnate import validate_reincarnate_choices
        validate_reincarnate_choices(forced_species_id, target, target_rec, choices)
        species_id, rolls = forced_species_id, ()
    else:
        saved_rng = rng.getstate() if hasattr(rng, "getstate") else None
        try:
            species_id, rolls = roll_reincarnate_species(rng)
            from srd.spells_l4_l6.reincarnate import validate_reincarnate_choices
            validate_reincarnate_choices(species_id, target, target_rec, choices)
        except Exception:
            if saved_rng is not None:
                rng.setstate(saved_rng)
            raise

    rank = spend_l4_l6_slot(caster, 5)
    if oils_holder is not None:
        rec, item_id = oils_holder
        for stack in rec.carried:
            if stack.id == item_id and stack.qty > 0:
                stack.qty -= 1
                break
        rec.carried = [s for s in rec.carried if s.qty > 0]
        oils_note = "rare oils (1,000 gp component consumed)"
    else:
        devices.pay(state, REINCARNATE_COST_GP)
        oils_note = f"{REINCARNATE_COST_GP} gp rare oils"

    services.elapse(state, REINCARNATE_CAST_ROUNDS, rng, program=program, work=work)
    if state.mode == "defeated":
        return f"{caster.name}'s Reincarnate ritual was interrupted.", None, rolls

    outcome = apply_reincarnate_species(target, target_rec, new_species_id=species_id, choices=choices)
    if hasattr(state, "native_corpse_stamps"):
        state.native_corpse_stamps.pop(target_id, None)
    services._sync_hp(state)
    roll_desc = _format_roll_chain(rolls, species_id) if rolls else SPECIES[species_id].name
    msg = (
        f"{caster.name} completes Reincarnate (L{rank}, 1 hour, {oils_note}): "
        f"{target.name} returns to life as a {SPECIES[species_id].name} ({roll_desc}, {target.hp}/{target.hp_max} HP)."
    )
    return msg, outcome, rolls


# Loader hooks for TKT-65 auto-discovery (`adventure/world_spells_l4_l6/__init__.py`)
WORLD_ACTIONS = build_world_actions
WORLD_HANDLER = handle_world_action
WORLD_TICK = tick_world_effects
utility_actions = build_world_actions
tick_effects = tick_world_effects


def handle_action(
    session: WorldSession,
    action_id: str,
    *,
    spell_id: str = SPELL_ID,
    caster: Unit | None = None,
    target: Unit | None = None,
    units: dict[str, Unit] | None = None,
) -> bool:
    if spell_id != SPELL_ID:
        return False
    return handle_world_action(session, action_id)


_INSTALLED = False


def install_reincarnate_runtime() -> None:
    """Idempotently register Reincarnate into live catalogs (and pre-TKT-65 WorldSession if needed)."""
    global _INSTALLED
    from adventure import w5_l4_l6_world
    import adventure.world_spells_l4_l6 as world_pkg
    from srd import abilities as srd_abilities
    from srd import c5_l4_l6_spells as c5_spells
    from srd import spell_access

    spell_access.SPELLS.setdefault(SPELL_ID, dict(SPELL_LIST_ENTRY))
    c5_spells.L4_L6_SPELL_LISTS.setdefault(SPELL_ID, dict(SPELL_LIST_ENTRY))
    c5_spells.L4_L6_SPELL_SPECS.setdefault(SPELL_ID, SPELL_SPEC)
    if SPELL_ID not in c5_spells.L4_L6_EXPLORATION_SPELLS:
        if isinstance(c5_spells.L4_L6_EXPLORATION_SPELLS, frozenset):
            c5_spells.L4_L6_EXPLORATION_SPELLS = c5_spells.L4_L6_EXPLORATION_SPELLS | {SPELL_ID}
        else:
            c5_spells.L4_L6_EXPLORATION_SPELLS = (*c5_spells.L4_L6_EXPLORATION_SPELLS, SPELL_ID)
        w5_l4_l6_world.L4_L6_EXPLORATION_SPELLS = c5_spells.L4_L6_EXPLORATION_SPELLS
    if SPELL_ID not in srd_abilities.ABILITIES:
        install_abilities(srd_abilities.ABILITIES, srd_abilities.AbilityDef)

    # When TKT-65 auto-discovery loader is active, w5_l4_l6_world already calls
    # `utility_actions` and `handle_action` automatically.
    if not _INSTALLED and not hasattr(world_pkg, "collect_utility_actions"):
        orig_actions = w5_l4_l6_world.W5L4L6SpellsWorld._w5_l4_l6_utility_actions
        orig_handler = w5_l4_l6_world.W5L4L6SpellsWorld._w5_l4_l6_action

        def _wrapped_actions(self):
            rows = list(orig_actions(self))
            if not any(r.id.startswith(ACTION_PREFIX) for r in rows):
                rows.extend(build_world_actions(self))
            return rows

        def _wrapped_handler(self, action_id: str) -> bool:
            if action_id.startswith(ACTION_PREFIX):
                return handle_world_action(self, action_id)
            return orig_handler(self, action_id)

        w5_l4_l6_world.W5L4L6SpellsWorld._w5_l4_l6_utility_actions = _wrapped_actions  # type: ignore[method-assign]
        w5_l4_l6_world.W5L4L6SpellsWorld._w5_l4_l6_action = _wrapped_handler  # type: ignore[method-assign]
        _INSTALLED = True
