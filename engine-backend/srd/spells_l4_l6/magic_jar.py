"""Spell Descriptions → Magic Jar, rules/SRD_CC_v5.2.pdf p. 146.

The caster's one ``Unit`` is always the soul. ``spell_modifiers["magic_jar"]``
records which body it shows and stores the other one, so no hero is duplicated:

* phase ``vessel``: the soul is in the container and the Unit is the caster's body.
* phase ``host``: the Unit wears the host's body. ``body`` holds the caster's own
  body and ``host`` holds the creature whose soul is in the container.

``body_at`` and ``jar_at`` are None while the party carries them, else a location.
Decisions: docs/c5-l4-l6-spell-adaptations.md A3.
"""
from __future__ import annotations

from copy import deepcopy

from models import Unit, Vec3
from srd.c5_l4_l6_spells import SpellSpec
from srd.status import remove_status, sync_status

ID = "magic_jar"
LABEL = "Magic Jar"
POSSESS = "magic_jar_possess"
RETURN = "magic_jar_return"
BODY = "magic_jar_body"
ICON = "dominate_person"  # Existing mind-control art. No Magic Jar thumbnail has been painted.

GEM = "magic_jar_gem"
RESISTED = "magic_jar_resisted"
FATES = "magic_jar_fates"
EMPTY = "magic_jar_empty"  # Marks the soulless body lying on a battle grid.
SOUL = "magic_jar_soul"
HOSTED = "magic_jar_host"
HOME = "magic_jar_home"  # On a freed host: the encounter and creature it really is.
PAST = "past:"  # Prefixes a host taken in an adventure that is over.

GEM_GP = 500
CAST_ROUNDS = 10
RANGE_FEET = 100
RESIST_ROUNDS = 24 * 600

COMBAT_REASON = "Magic Jar takes 1 minute to cast and can only be cast during exploration."
SOUL_REASON = "Your soul is in the container. You can only possess a Humanoid or return to your body."
EMPTY_REASON = "This body is empty."

SPELL_SPEC = SpellSpec(
    ID, LABEL, 6, "necromancy", 146, "1 minute", 0, "V, S, M", GEM_GP, False,
    False, 0, "CHA", "", "", "", True, "exploration_only",
)
CLASS_LIST_ENTRIES = {
    ID: {"name": LABEL, "level": 6, "school": "necromancy", "classes": ["wizard"]},
}
EXPLORATION_IDS = (ID,)
FOLLOWUP_IDS = (POSSESS, RETURN, BODY)
ICON_IDS = (ICON,)

# What belongs to a body. Everything else travels with the soul (p. 146).
BODY_FIELDS = (
    "kind", "size", "creature_type", "strength", "dexterity", "constitution", "speed_feet",
    "movement_max", "darkvision_feet", "senses", "sleeps", "footprint_w", "footprint_h",
    "hp", "hp_max", "hp_max_reduction", "temp_hp", "death_successes", "death_failures", "stable",
    "armor_class", "armor_category", "melee_defense", "melee_attack", "melee_damage",
    "attack_name", "attack_kind", "attack_bonus", "damage_dice", "damage_die", "damage_modifier",
    "damage_type", "range_feet", "projectile_asset", "projectile_style", "weapon_properties",
    "equipped_weapon_id", "carried_weapon_ids", "equipment_managed", "offhand_profile",
    "free_hands", "carried_light", "dropped_weapon", "dropped_weapon_at", "dropped_held_items",
    "conditions", "managed_conditions", "timed_conditions", "timed_condition_sources",
    "status_sources", "frightened_of", "mastery_marks", "flight_altitude_feet", "movement_mode",
    "hover_z",
)
# Equipment → Weapons: Martial weapons, for casters trained with Simple ones only.
MARTIAL = frozenset({
    "battleaxe", "flail", "glaive", "greataxe", "greatsword", "halberd", "lance", "longsword",
    "maul", "morningstar", "pike", "rapier", "scimitar", "shortsword", "trident", "war pick",
    "warhammer", "whip", "blowgun", "hand crossbow", "heavy crossbow", "longbow", "musket", "pistol",
})
MARTIAL_CLASSES = frozenset({"barbarian", "fighter", "paladin", "ranger"})


def state(unit) -> dict | None:
    row = unit.spell_modifiers.get(ID)
    return row if isinstance(row, dict) and row.get("phase") else None


def phase(unit) -> str | None:
    return (state(unit) or {}).get("phase")


def possessing(unit) -> bool:
    return phase(unit) == "host"


def in_vessel(unit) -> bool:
    return phase(unit) == "vessel"


def other_body(unit) -> bool:
    """Wild Shape or a host: gear, Hit Point Dice and levels wait for the real body."""
    return bool(unit.wild_shape_backup) or state(unit) is not None


def present(row: dict, what: str) -> bool:
    """Whether the body or jar is with the soul (same place, or carried by the party)."""
    return row[f"{what}_at"] in (None, row["here"])


def soul_only(unit) -> bool:
    """A soul in the container with no body beside it. Nothing there can be harmed."""
    row = state(unit)
    return bool(row and row["phase"] == "vessel" and (row["body_dead"] or not present(row, "body")))


def own(unit, field: str):
    """A build field of the character's own body, whatever body is shown now."""
    row = state(unit)
    if row and row["body"] and field in row["body"]["fields"]:
        return row["body"]["fields"][field]
    return unit.wild_shape_backup.get(field, getattr(unit, field))


def body_id(unit) -> str:
    return f"{unit.id}-body"


def owner_id(body) -> str | None:
    """Whose empty body this is."""
    return body.spell_modifiers.get(EMPTY, {}).get("owner")


def home(host) -> str | None:
    return host.spell_modifiers.get(HOME, {}).get("key")


def granted_followups(unit):
    return {"vessel": (POSSESS, BODY), "host": (RETURN,)}.get(phase(unit), ())


def install_abilities(abilities, definition):
    for key, label, cost, slot, reach, target, reason, description in (
        (ID, LABEL, "action", 6, 0, "self", COMBAT_REASON,
         "1 minute to cast, until dispelled. Your soul enters a gem worth 500+ GP and your body "
         "falls catatonic. From the gem you can possess a Humanoid within 100 feet that fails a "
         "Charisma save."),
        (POSSESS, "Possess", "action", 0, RANGE_FEET, "hostile", None,
         "Magic action. A Humanoid you can see within 100 feet makes a Charisma save. On a failure "
         "you control its body and its soul is trapped in the container. On a success it can't be "
         "possessed again for 24 hours."),
        (RETURN, "Return to the container", "action", 0, 0, "self", None,
         "Magic action within 100 feet of the container. Your host's soul returns to its body."),
        (BODY, "Return to your body", "action", 0, 0, "self", None,
         "Magic action within 100 feet of your living body. The spell ends and the container is destroyed."),
    ):
        abilities[key] = definition(
            id=key, label=label, kind="spell" if slot else "class_feature", cost=cost,
            slot_level=slot, concentration=False, duration_rounds=0, touch=False,
            range_feet=reach, target_filter=target, max_targets=1 if key == POSSESS else 0,
            multi_confirm=False, icon=ICON, delivery="buff", requires_los=key == POSSESS, requires_seen=key == POSSESS,
            disabled_reason=reason, description=description,
        )


# --- Bodies -----------------------------------------------------------------

def _bound(unit) -> dict:
    """Details of effects on this body, kept beside its conditions. Aid also records its bonus."""
    effects = {e.get("spell") for e in unit.status_sources} | set(unit.conditions) | {"aid_sources"}
    return {
        "modifiers": {k: v for k, v in unit.spell_modifiers.items() if k in effects and k != ID},
        "uses": {k: v for k, v in unit.feature_uses.items() if k == "aid_bonus"},
    }


def body_of(unit) -> dict:
    return deepcopy({**unit.model_dump(mode="json", include=set(BODY_FIELDS)), "bound": _bound(unit)})


def wear(unit, body: dict) -> None:
    """Show ``body`` on ``unit``. Parsed first, so a bad record changes nothing."""
    old, new = _bound(unit), deepcopy(body.get("bound", {"modifiers": {}, "uses": {}}))
    unit.spell_modifiers = {
        **{k: v for k, v in unit.spell_modifiers.items() if k not in old["modifiers"]}, **new["modifiers"]}
    unit.feature_uses = {**{k: v for k, v in unit.feature_uses.items() if k not in old["uses"]}, **new["uses"]}
    parsed = Unit.model_validate({
        "id": unit.id, "name": unit.name, "controller": unit.controller,
        "position": unit.position.model_dump(), **{k: body[k] for k in BODY_FIELDS if k in body}})
    for key in BODY_FIELDS:
        if key in body:
            setattr(unit, key, getattr(parsed, key))


def pack(host) -> dict:
    """The full creature, including identities that normal saves leave out."""
    return {**host.model_dump(mode="json"), "stat_block": host.stat_block, "species_id": host.species_id}


def _held(caster, entry) -> bool:
    return caster is not None and caster.concentrating_ability == entry.get("spell")


def _catch_up(unit, body: dict, elapsed: int, units) -> dict:
    """Run down timers on a body nobody was using, and drop effects that ended meanwhile."""
    from srd.abilities import BUFF_CONDITION
    from srd.c5_aid import plan_aid_elapsed
    holders = {u.id: u for u in units}
    shell = Unit(id=body_id(unit), name=unit.name, kind=body["kind"], controller=unit.controller, position=Vec3(x=0, y=0))
    wear(shell, body)
    if shell.feature_uses.get("aid_bonus"):
        plan = plan_aid_elapsed(shell, elapsed_rounds=elapsed)
        shell.hp, shell.hp_max = max(1, plan.hp) if shell.hp > 0 else 0, plan.hp_max
        shell.spell_modifiers["aid_sources"] = plan.ledger.model_dump(mode="json")
        shell.feature_uses["aid_bonus"] = plan.new_bonus
        shell.timed_conditions["aid"] = plan.active_remaining_rounds + elapsed  # The timers below subtract it.
        if not plan.new_bonus:
            del shell.feature_uses["aid_bonus"]
    sources, ended = [], []
    for entry in shell.status_sources:
        entry = dict(entry)
        timed = not entry.get("permanent") and isinstance(entry.get("rounds"), int)
        if timed:
            entry["rounds"] -= elapsed
        turn_bound = elapsed > 0 and ("target_turn_starts" in entry or "target_turn_ends" in entry)
        lapsed = entry.get("concentration") and not _held(holders.get(entry.get("source")), entry)
        (ended if lapsed or turn_bound or timed and elapsed > 0 and entry["rounds"] <= 0 else sources).append(entry)
    for entry in ended:
        if entry.get("spell") == "enlarge_reduce" and entry.get("orig_size"):
            shell.size = entry["orig_size"]
            shell.footprint_w, shell.footprint_h = entry.get("orig_w") or 1, entry.get("orig_h") or 1
        elif entry.get("spell") in {"levitate", "fly"}:
            shell.flight_altitude_feet = shell.hover_z = 0
    timers = {k: v - elapsed for k, v in shell.timed_conditions.items() if v > elapsed}
    kept = {c for e in sources for c in e.get("conditions", [])}
    gone = (set(shell.managed_conditions) - kept) | (set(shell.timed_conditions) - set(timers))
    # Some Concentration spells, such as Bless, mark the creature with a condition and nothing else.
    for spell, condition in BUFF_CONDITION.items():
        if _concentration(spell) and condition not in kept and condition not in timers and not any(
                u.concentrating_ability == spell and shell.id in u.concentration_target_ids for u in units):
            gone.add(condition)
    shell.status_sources, shell.timed_conditions = sources, timers
    shell.conditions = [c for c in shell.conditions if c not in gone]
    shell.managed_conditions = [c for c in shell.managed_conditions if c in kept]
    return body_of(shell)


def _concentration(spell: str) -> bool:
    from srd.abilities import ABILITIES
    return spell in ABILITIES and ABILITIES[spell].concentration


def _retarget(units, soul: str, body, old: str, new: str) -> None:
    """Keep Concentration pointed at the body it affects.

    Another creature's spell affects a body. The caster's own can also be a spell
    without a target, so it follows ``body`` only if it left its mark there.
    """
    from srd.abilities import BUFF_CONDITION
    held = {(e.get("source"), e.get("spell")) for e in body.status_sources if e.get("concentration")}
    for caster in units:
        spell = caster.concentrating_ability
        if old in caster.concentration_target_ids and (
                caster.id != soul or (caster.id, spell) in held or {spell, BUFF_CONDITION.get(spell)} & set(body.conditions)):
            caster.concentration_target_ids = [new if i == old else i for i in caster.concentration_target_ids]


def show(unit) -> None:
    """Project the phase as one dispellable source on the occupied body."""
    row = state(unit)
    unit.status_sources = [e for e in unit.status_sources if e.get("spell") != ID]
    unit.status_sources.append({
        "spell": ID, "source": unit.id, "side": unit.controller, "rounds": 0,
        "conditions": [HOSTED] if row["phase"] == "host" else [SOUL, "prone"],
        "concentration": False, "slot": row["slot"],
        "permanent": True,  # Until dispelled.
    })
    sync_status(unit)


def status_detail(unit) -> str:
    row = state(unit)
    if row is None:
        return ""
    if row["phase"] == "host":
        return f"Controlling {row['host']['name']}’s body. Its soul is trapped in the container."
    if row["body_dead"]:
        return "Soul in the container. Your body is dead."
    return "Soul in the container. Your body is catatonic."


# --- Transitions ------------------------------------------------------------

def begin(unit, here: str, now: int) -> None:
    """The casting ends: soul in the container, body catatonic. The gem is now the container."""
    unit.spell_modifiers.pop(GEM, None)
    unit.spell_modifiers[ID] = {
        "phase": "vessel", "slot": 6, "here": here, "fight": "", "body_at": None, "jar_at": None,
        "body_dead": False, "body": None, "host": None, "tile": None, "now": now,
    }
    show(unit)


def host_key(row: dict, target) -> str:
    return home(target) or f"{row['fight']}:{target.id}"


def possess_block(unit, target, now: int, key: str | None = None, units=()) -> str | None:
    """Reason this creature can't be possessed (p. 146)."""
    from srd.w4_wards import effective_creature_type
    row = state(unit)
    if row is None or row["phase"] != "vessel":
        return "Your soul must be in the container."
    if target.id == unit.id or target.dead or target.hp <= 0:
        return "Choose a living creature."
    if effective_creature_type(target) != "humanoid":
        return "Only a Humanoid can be possessed."
    if target.controller != "ai" or target.bystander or target.summon_kind or not target.attack_name:
        return "That creature can't serve as a host here."
    if "polymorph_backup" in target.spell_modifiers or "banished" in target.conditions:
        return "That creature's body is out of reach."
    if "protection_from_evil_and_good" in target.conditions:
        return "Protection from Evil and Good wards that creature."
    cells = set(target.occupied_cells())
    if any(area.ability_id == "magic_circle" and cells & {(t.x, t.y) for t in area.tiles}
           for other in units for area in other.area_effects):
        return "Magic Circle wards that creature."
    until = unit.spell_modifiers.get(RESISTED, {}).get(key or host_key(row, target))
    if until is not None and until > now:
        return "It resisted you. You can't try again for 24 hours."
    return None


def forget_resisted(unit, now: int) -> None:
    """Drop resistances older than 24 hours. Target lists have no clock and rely on this."""
    if RESISTED in unit.spell_modifiers:
        unit.spell_modifiers[RESISTED] = {
            k: v for k, v in unit.spell_modifiers[RESISTED].items() if v > now}


def resist(unit, key: str, now: int) -> None:
    unit.spell_modifiers[RESISTED] = {**unit.spell_modifiers.get(RESISTED, {}), key: now + RESIST_ROUNDS}


def possess(unit, host, now: int, key: str, units=()) -> None:
    """The soul takes the host's body. The host's soul is trapped in the container."""
    row = state(unit)
    remove_status(unit, spell=ID)
    row.update(phase="host", body={"fields": body_of(unit), "round": now},
               host={"key": key, "name": host.name, "unit": pack(host)})
    _retarget(units, unit.id, unit, unit.id, body_id(unit))
    _retarget(units, unit.id, host, host.id, unit.id)
    body = body_of(host)
    trained = unit.class_kit in MARTIAL_CLASSES or host.attack_name.lower() not in MARTIAL
    body["attack_bonus"] = host.attack_bonus - host.proficiency_bonus + (unit.proficiency_bonus if trained else 0)
    body["melee_attack"] = body["attack_bonus"]
    wear(unit, body)
    show(unit)


def _leave_host(unit, now: int, units=()) -> Unit:
    """Give the host its body back as it is now, and show the caster's own body again."""
    row = state(unit)
    remove_status(unit, spell=ID)
    saved = row["host"]["unit"]
    host = Unit.model_validate(saved)
    held = {k: getattr(host, k) for k in ("attack_bonus", "melee_attack")}
    wear(host, body_of(unit))
    for key, value in held.items():
        setattr(host, key, value)
    host.spell_modifiers[HOME] = {"key": row["host"]["key"]}
    while any(u.id == host.id for u in units):  # Freed in another fight that has its own "hb-1".
        host.id += "-freed"
    host.position = unit.position.model_copy(deep=True)
    host.facing = unit.facing
    _retarget(units, unit.id, host, unit.id, host.id)
    wear(unit, _catch_up(unit, row["body"]["fields"], max(0, now - row["body"]["round"]), units))
    _retarget(units, unit.id, unit, body_id(unit), unit.id)
    if row["body_dead"]:
        unit.hp = 1  # The soul has no Hit Points. This keeps its turn while the body is dead.
    row.update(phase="vessel", body=None, host=None, jar_at=None)  # The party carries a soul's container.
    return host


def return_to_vessel(unit, now: int, units=()) -> Unit:
    host = _leave_host(unit, now, units)
    show(unit)
    return host


def set_fate(unit, key: str, host) -> None:
    unit.spell_modifiers[FATES] = {
        **unit.spell_modifiers.get(FATES, {}), key: {"name": host.name, "hp": host.hp, "dead": host.dead}}


def body_dies(unit) -> None:
    """A soulless body at 0 Hit Points dies. The soul stays in the container."""
    row = state(unit)
    row["body_dead"] = True
    if row["phase"] == "host":
        row["body"]["fields"]["hp"] = 0
    else:
        unit.hp = 1
        unit.temp_hp = 0
        unit.conditions = [c for c in unit.conditions if c != "downed"]


def _finish(unit) -> None:
    unit.spell_modifiers.pop(ID, None)
    remove_status(unit, spell=ID)
    sync_status(unit)


def keep_soul(unit) -> None:
    """Nothing heals a dead body, so the soul's placeholder Hit Point never grows."""
    row = state(unit)
    if row and row["phase"] == "vessel" and row["body_dead"]:
        unit.hp, unit.temp_hp = 1, 0


def _perish(unit) -> None:
    unit.hp, unit.temp_hp, unit.dead = 0, 0, True


def host_dies(unit, now: int, *, saved: bool, near_jar: bool, units=()) -> tuple[Unit, bool]:
    """The host body dies with the caster in it. Returns the corpse and whether the caster lives."""
    key = state(unit)["host"]["key"]
    host = _leave_host(unit, now, units)
    host.hp, host.dead = 0, True
    set_fate(unit, key, host)
    if saved and near_jar:
        show(unit)
        return host, True
    _finish(unit)
    _perish(unit)
    return host, False


def end_spell(unit, now: int, *, near_body: bool, near_jar: bool, units=()) -> tuple[Unit | None, bool]:
    """Container destroyed, spell dispelled or caster home. Returns the freed host and survival.

    ``near_jar`` is the freed soul's reach to its body. ``near_body`` is the caster's.
    """
    row = state(unit)
    alive = near_body and not row["body_dead"]
    host = None
    if row["phase"] == "host":
        key = row["host"]["key"]
        host = _leave_host(unit, now, units)
        if not near_jar:
            host.hp, host.dead = 0, True
        set_fate(unit, key, host)
    _finish(unit)
    if not alive:
        _perish(unit)
    return host, alive


def dispelled(unit) -> bool:
    return state(unit) is not None and not any(e.get("spell") == ID for e in unit.status_sources)


def empty_body(unit, tile: tuple[int, int]) -> Unit:
    """The caster's catatonic body on the grid while the soul is in a host. Not a hero."""
    row = state(unit)
    body = Unit(id=body_id(unit), name=f"{unit.name}’s body", kind=row["body"]["fields"]["kind"],
                controller=unit.controller, position=Vec3(x=tile[0], y=tile[1]))
    wear(body, row["body"]["fields"])
    body.class_kit, body.bystander = unit.class_kit, True
    body.wisdom, body.intelligence, body.charisma = unit.wisdom, unit.intelligence, unit.charisma
    body.spell_modifiers[EMPTY] = {"owner": unit.id}
    body.action_available = body.bonus_available = body.reaction_available = False
    body.movement_remaining = 0
    body.conditions = [*dict.fromkeys([*body.conditions, "prone"])]
    return body


def new_adventure(unit) -> None:
    """Earlier hosts and anything set down stay behind when the party starts another adventure."""
    unit.spell_modifiers.pop(FATES, None)
    unit.spell_modifiers.pop(RESISTED, None)
    if row := state(unit):
        row.update({f"{what}_at": "left behind" for what in ("body", "jar") if row[f"{what}_at"] is not None},
                   here="", fight="", tile=None)
        if row["host"] and not row["host"]["key"].startswith(PAST):
            row["host"]["key"] = PAST + row["host"]["key"]


def store_body(unit, body, now: int) -> None:
    """Fold the body on the grid back into the record."""
    row = state(unit)
    fields = body_of(body)
    fields["conditions"] = [c for c in fields["conditions"] if c != "prone"]
    row["body"] = {"fields": fields, "round": now}
    row["body_dead"] = row["body_dead"] or body.dead or body.hp <= 0


# --- Action limits ----------------------------------------------------------

_ALWAYS = {"select", "deselect", "end_turn", "decide", "deploy", "confirm_deployment",
           "initiative_order", "cancel_move", "settle_move", "settle_combat"}


def action_block(unit, action_type: str, ability_id: str | None = None) -> str | None:
    """The soul in the container can only project (p. 146). An empty body does nothing."""
    if EMPTY in unit.spell_modifiers:
        return None if action_type in _ALWAYS - {"deploy"} else EMPTY_REASON
    if not in_vessel(unit) or action_type in _ALWAYS or ability_id in FOLLOWUP_IDS:
        return None
    return SOUL_REASON
