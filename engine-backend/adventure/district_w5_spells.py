"""Blackmarsh district bridge for Level 4–6 exploration spells (TKT-145).

Adapts `DistrictSession` / `PlayerCampaignSession` owned state (`adventure.district_state.State`)
to the existing Level 4–6 exploration spell consumers (`adventure.w5_l4_l6_world` +
`adventure.world_spells_l4_l6/*`) with zero save-schema changes (`CURRENT_SCHEMA == 13`).

Canonical rules authority: Spell Descriptions, `rules/SRD_CC_v5.2.pdf` (SRD 5.2),
adaptations A1–A4 in `docs/c5-l4-l6-spell-adaptations.md`; verbatim attribution in NOTICE.

All shared exploration spell state (`equipment_state`, spell-owned `inventory`,
`item_names`, `revealed_containers`, `open_obstacles`, `creature_spell_effects`)
is persisted as JSON-clean dicts inside `Unit.spell_modifiers["_district_w5_state"]`
on the canonically first hero (`sorted(state.party.units)[0]`). Parties that never
use bridged Level 4–6 spells leave snapshots byte-unchanged.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
import math
import random
from types import SimpleNamespace
from typing import Any

import gear
from adventure import candidate as c
from adventure import district_devices as devices
from adventure import district_services as services
from adventure.district_state import State
from adventure.w5_l4_l6_world import (
    ONE_HOUR_ROUNDS,
    ONE_MINUTE_ROUNDS,
    TEN_MINUTES_ROUNDS,
    W5L4L6SpellsWorld,
    _unit_has_spell,
    recover_raise_dead_penalty_on_long_rest,
)
from adventure.world_spells_l4_l6 import (
    collect_utility_actions,
    discover_modules,
    dispatch_custom_world_action,
    dispatch_spell_w5_action,
)
from adventure.world_spells_l7_l9 import (
    EXPLORATION_L7_L9_SPELLS,
    collect_utility_actions as collect_l7_l9_utility_actions,
    dispatch_l7_l9_world_action,
    tick_effects as tick_l7_l9_effects,
)
from models import Unit, Vec3, WorldActionView
from srd.abilities import get_ability
from srd.c5_l4_l6_spells import available_l4_l6_ranks, spend_l4_l6_slot
from srd.dice import Dice
from srd.monsters import BLOCKS, apply_block
from srd.monsters_v5 import V5_BLOCKS, V5_KINDS, apply_v5_block
from srd.sheets import SHEETS, apply_sheet
from srd.spells_l4_l6.passwall import PasswallSurface
from srd.spells_l4_l6.stone_shape import StoneShapeTarget

STATE_MODIFIER_KEY = "_district_w5_state"

#: The 8 Level 4–6 exploration spells already implemented natively in `district_w4.py`.
NATIVE_DISTRICT_L4_L6: frozenset[str] = frozenset({
    "death_ward",
    "freedom_of_movement",
    "greater_restoration",
    "heal",
    "heroes_feast",
    "mass_cure_wounds",
    "raise_dead",
    "true_seeing",
})

#: The 4 core `W5L4L6SpellsWorld` exploration spells bridged directly here.
CORE_W5_BRIDGE_SPELLS: frozenset[str] = frozenset({
    "arcane_eye",
    "aura_of_life",
    "legend_lore",
    "tree_stride",
})

#: All 40 per-spell modules in `adventure/world_spells_l4_l6/`.
WORLD_MODULE_L4_L6_SPELLS: frozenset[str] = frozenset({
    "awaken",
    "commune",
    "commune_with_nature",
    "contact_other_plane",
    "contingency",
    "control_water",
    "create_undead",
    "creation",
    "divination",
    "dream",
    "fabricate",
    "faithful_hound",
    "find_the_path",
    "forbiddance",
    "geas",
    "guards_and_wards",
    "hallow",
    "hallucinatory_terrain",
    "instant_summons",
    "locate_creature",
    "magic_jar",
    "mass_suggestion",
    "mislead",
    "modify_memory",
    "move_earth",
    "passwall",
    "planar_ally",
    "planar_binding",
    "private_sanctum",
    "programmed_illusion",
    "reincarnate",
    "scrying",
    "secret_chest",
    "seeming",
    "stone_shape",
    "telepathic_bond",
    "teleportation_circle",
    "transport_via_plants",
    "wind_walk",
    "word_of_recall",
})

#: Exact 44 Level 4–6 exploration spells added to Blackmarsh districts by TKT-145.
BRIDGED_L4_L6_SPELLS: frozenset[str] = CORE_W5_BRIDGE_SPELLS | WORLD_MODULE_L4_L6_SPELLS

#: Complete set of all 52 Level 4–6 exploration spells supported in Blackmarsh districts.
ALL_DISTRICT_L4_L6_EXPLORATION_SPELLS: frozenset[str] = NATIVE_DISTRICT_L4_L6 | BRIDGED_L4_L6_SPELLS

#: All 11 Level 7–9 exploration spells bridged into Blackmarsh districts (TKT-207..TKT-209).
BRIDGED_L7_L9_SPELLS: frozenset[str] = frozenset(EXPLORATION_L7_L9_SPELLS)

#: Combined bridged L4–L9 exploration spells accepted by `district_w5_spells.cast`.
BRIDGED_ALL_HIGH_SPELLS: frozenset[str] = BRIDGED_L4_L6_SPELLS | BRIDGED_L7_L9_SPELLS

#: Modules whose `tick_effects(session, rounds)` reads post-increment `session.elapsed_rounds`.
_POST_INCREMENT_TICK_MODULES: frozenset[str] = frozenset({
    "awaken",
    "faithful_hound",
    "planar_binding",
    "secret_chest",
})

#: Blackmarsh water locations (harbor, lighthouse landing, cisterns, reserve outlet).
_WATER_LOCATIONS: dict[str, str] = {
    "loc.bm.harbor": "deep",
    "loc.bm.landing": "deep",
    "loc.bmu2.cistern": "deep",
    "loc.bmb.cistern": "deep",
    "loc.bmb.annex": "shallow",
}

#: Blackmarsh earthen outdoor/botanical encounters eligible for Move Earth (A1).
_EARTHEN_ENCOUNTERS: frozenset[str] = frozenset({
    "encounter.bm.scavengers",
    "encounter.bmb.glasshouse",
    "encounter.bmb.court",
    "encounter.bmb.annex",
})

#: Blackmarsh built/masonry locations eligible for Passwall & Stone Shape (A1).
_BUILT_STONE_LOCATIONS: frozenset[str] = frozenset({
    "loc.bm.harbor",
    "loc.bm.temple",
    "loc.bm.inn",
    "loc.bm.tower",
    "loc.bm.beacon",
    "loc.bm.lower",
    "loc.bm.store",
    "loc.bmu.gate",
    "loc.bmu.dax",
    "loc.bmu.stair",
    "loc.bmu.ossuary",
    "loc.bmu.gallery",
    "loc.bmu.study",
    "loc.bmu.pens",
    "loc.bmu.chapel",
    "loc.bmu2.descent",
    "loc.bmu2.hall",
    "loc.bmu2.archive",
    "loc.bmu2.ring",
    "loc.bmu2.cistern",
    "loc.bmu2.castellan",
    "loc.bmu2.workroom",
    "loc.bmb.apron",
    "loc.bmb.fork",
    "loc.bmb.herbarium",
    "loc.bmb.cistern",
    "loc.bmb.court",
})

_SITE_NAMES: dict[str, str] = {
    "site.bm.castle": "Castle Blackmarsh",
    "site.bm.lighthouse": "Blackmarsh Lighthouse",
    "site.bm.undercastle": "Undercastle Vaults",
    "site.bmu2.lower": "Lower Undercastle",
    "site.bmb.dwellings": "Botanical Terraces",
}

#: Category mapping for CampaignHUD Utility Spells drawer sections.
_SPELL_CATEGORY: dict[str, str] = {
    "arcane_eye": "utility:divination",
    "commune": "utility:divination",
    "commune_with_nature": "utility:divination",
    "contact_other_plane": "utility:divination",
    "divination": "utility:divination",
    "find_the_path": "utility:divination",
    "legend_lore": "utility:divination",
    "locate_creature": "utility:divination",
    "scrying": "utility:divination",
    "fabricate": "utility:locks",
    "creation": "utility:locks",
    "instant_summons": "utility:locks",
    "move_earth": "utility:locks",
    "passwall": "utility:locks",
    "stone_shape": "utility:locks",
    "control_water": "utility:survival",
    "faithful_hound": "utility:survival",
    "forbiddance": "utility:survival",
    "guards_and_wards": "utility:survival",
    "hallow": "utility:survival",
    "hallucinatory_terrain": "utility:survival",
    "private_sanctum": "utility:survival",
    "secret_chest": "utility:survival",
    "teleportation_circle": "utility:survival",
    "transport_via_plants": "utility:survival",
    "tree_stride": "utility:survival",
    "wind_walk": "utility:survival",
    "word_of_recall": "utility:survival",
    "reincarnate": "utility:restoration",
    "aura_of_life": "utility:buffs",
    "awaken": "utility:buffs",
    "contingency": "utility:buffs",
    "create_undead": "utility:buffs",
    "dream": "utility:buffs",
    "geas": "utility:buffs",
    "magic_jar": "utility:buffs",
    "mass_suggestion": "utility:buffs",
    "mislead": "utility:buffs",
    "modify_memory": "utility:buffs",
    "planar_ally": "utility:buffs",
    "planar_binding": "utility:buffs",
    "programmed_illusion": "utility:buffs",
    "seeming": "utility:buffs",
    "telepathic_bond": "utility:buffs",
    # Level 7–9 exploration spells (TKT-207..TKT-209)
    "regenerate": "utility:restoration",
    "resurrection": "utility:restoration",
    "true_resurrection": "utility:restoration",
    "mass_heal": "utility:restoration",
    "power_word_heal": "utility:restoration",
    "antipathy_sympathy": "utility:buffs",
    "mind_blank": "utility:buffs",
    "glibness": "utility:buffs",
    "foresight": "utility:buffs",
    "wish": "utility:buffs",
    "tsunami": "utility:survival",
}

_PENDING_KEYS_BY_SPELL: dict[str, tuple[str, ...]] = {
    "commune": ("commune_pending",),
    "commune_with_nature": ("commune_with_nature_pending",),
    "contact_other_plane": ("contact_other_plane_pending",),
    "contingency": ("contingency_pending", "w5_contingency_prompt"),
    "divination": ("divination_pending",),
    "dream": ("dream_pending",),
    "find_the_path": ("find_the_path_pending",),
    "geas": ("geas_pending",),
    "hallucinatory_terrain": ("hallucinatory_terrain_pending",),
    "locate_creature": ("locate_creature_pending",),
    "magic_jar": ("magic_jar_pending",),
    "modify_memory": ("modify_memory_pending",),
    "private_sanctum": ("private_sanctum_pending",),
    "reincarnate": ("w5_reincarnate_prompt",),
    "scrying": ("scrying_pending",),
}

_ACTIVE_FOLLOWUP_SUBVERBS: frozenset[str] = frozenset({
    "cancel",
    "choose",
    "commit",
    "confirm",
    "topic",
    "ask",
    "question",
    "category",
    "toggle",
    "dest",
    "target",
    "preset",
    "trigger",
    "payload",
    "enter",
    "traverse",
    "recall",
    "dismiss",
    "deposit",
    "withdraw",
    "destroy_replica",
    "end",
    "wait",
    "switch",
    "next",
    "accept",
    "counter",
    "decline",
    "dispel",
    "crush",
    "stash",
    "reassert",
    "scout",
    "shift",
    "set_down",
    "pick_up",
    "possess",
    "drop",
    "sense",
    "resume",
    "option",
    "step",
    "link",
})


# ------------------------------------------------------------------
# JSON-clean durable storage inside Unit.spell_modifiers (Schema 13)
# ------------------------------------------------------------------


def _json_clean(value: Any) -> Any:
    """Ensure every persisted value is strictly JSON-serializable for complete snapshots."""
    if value is None or isinstance(value, (bool, int, str)):
        return value
    if isinstance(value, float):
        return 0.0 if (math.isnan(value) or math.isinf(value)) else value
    if isinstance(value, dict):
        return {str(k): _json_clean(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_clean(item) for item in value]
    if isinstance(value, set):
        return [_json_clean(item) for item in sorted(value, key=lambda x: str(x))]
    if hasattr(value, "model_dump"):
        return _json_clean(value.model_dump(mode="json"))
    return str(value)


def _anchor_unit_id(state: State) -> str | None:
    if not state.party.units:
        return None
    return sorted(state.party.units)[0]


def _load_w5_bag(state: State) -> dict[str, Any]:
    """Read durable shared W5 exploration state from `Unit.spell_modifiers`."""
    raw: dict[str, Any] | None = None
    anchor_id = _anchor_unit_id(state)
    if anchor_id and isinstance(state.party.units[anchor_id].spell_modifiers.get(STATE_MODIFIER_KEY), dict):
        raw = state.party.units[anchor_id].spell_modifiers[STATE_MODIFIER_KEY]
    else:
        for uid in sorted(state.party.units):
            candidate = state.party.units[uid].spell_modifiers.get(STATE_MODIFIER_KEY)
            if isinstance(candidate, dict):
                raw = candidate
                break
    data = deepcopy(raw) if isinstance(raw, dict) else {}
    return {
        "equipment_state": data.get("equipment_state") if isinstance(data.get("equipment_state"), dict) else {},
        "inventory": data.get("inventory") if isinstance(data.get("inventory"), dict) else {},
        "item_names": data.get("item_names") if isinstance(data.get("item_names"), dict) else {},
        "revealed_containers": list(data.get("revealed_containers") or ()),
        "open_obstacles": list(data.get("open_obstacles") or ()),
        "creature_spell_effects": (
            data.get("creature_spell_effects") if isinstance(data.get("creature_spell_effects"), dict) else {}
        ),
    }


def _save_w5_bag(state: State, bag: dict[str, Any]) -> None:
    """Persist shared W5 exploration state on the canonical anchor hero (zero schema bump)."""
    anchor_id = _anchor_unit_id(state)
    if anchor_id is None:
        return
    cleaned = {
        "equipment_state": _json_clean(bag.get("equipment_state") or {}),
        "inventory": {
            str(k): int(v)
            for k, v in (bag.get("inventory") or {}).items()
            if int(v or 0) > 0
        },
        "item_names": {str(k): str(v) for k, v in (bag.get("item_names") or {}).items()},
        "revealed_containers": sorted({str(x) for x in (bag.get("revealed_containers") or ()) if x}),
        "open_obstacles": sorted({str(x) for x in (bag.get("open_obstacles") or ()) if x}),
        "creature_spell_effects": _json_clean(bag.get("creature_spell_effects") or {}),
    }
    is_empty = not any(cleaned.values())
    for uid, unit in state.party.units.items():
        if uid == anchor_id:
            if is_empty:
                unit.spell_modifiers.pop(STATE_MODIFIER_KEY, None)
            else:
                unit.spell_modifiers[STATE_MODIFIER_KEY] = cleaned
        else:
            unit.spell_modifiers.pop(STATE_MODIFIER_KEY, None)


def _sync_records_and_stamps(state: State) -> None:
    """Keep party records, HP/Max HP, and corpse stamps strictly aligned with snapshot invariants."""
    for uid, record in state.party.records.items():
        unit = state.party.units.get(uid)
        if unit is None:
            continue
        record.hp = unit.hp
        record.hp_max = unit.hp_max
        record.hp_max_reduction = unit.hp_max_reduction
        if not unit.dead:
            state.native_corpse_stamps.pop(uid, None)
    # Clean any non-JSON sets/tuples inside per-unit spell_modifiers written by W5 spells.
    for unit in state.party.units.values():
        for key in list(unit.spell_modifiers):
            if key == STATE_MODIFIER_KEY:
                continue
            val = unit.spell_modifiers[key]
            if isinstance(val, dict):
                unit.spell_modifiers[key] = _json_clean(val)


def _sync_corpse_death_rounds(state: State) -> None:
    """Populate `unit.death_round` from `state.native_corpse_stamps` when missing."""
    for uid, unit in state.party.units.items():
        if unit.dead and unit.death_round is None and uid in state.native_corpse_stamps:
            stamp = state.native_corpse_stamps[uid]
            death_round = getattr(stamp, "death_round", None)
            if isinstance(death_round, int):
                unit.death_round = death_round


# ------------------------------------------------------------------
# Blackmarsh IR adapters (plain-string TextRef resolution)
# ------------------------------------------------------------------


@dataclass
class _DistrictExitAdapter:
    to: str
    via: str = "route"
    blocked_by: str | None = None
    label: str = ""
    route_id: str = ""
    duration_rounds: int = 10


@dataclass
class _DistrictLocationAdapter:
    id: str
    name: str
    site: str
    lighting: str
    summary: str
    description_seed: str
    exits: list[_DistrictExitAdapter] = field(default_factory=list)
    contains: list[str] = field(default_factory=list)
    water_depth: str = "none"
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class _DistrictActorAdapter:
    id: str
    name: str
    location: str
    creature_type: str = "humanoid"
    species_id: str = ""
    wisdom: int = 10
    hp: int = 30
    languages: list[str] = field(default_factory=lambda: ["common"])
    plane: str = "material"
    conditions: list[str] = field(default_factory=list)
    condition_immunities: list[str] = field(default_factory=list)
    save_advantages: list[str] = field(default_factory=list)
    dialogue: Any = None


@dataclass
class _DistrictEncounterAdapter:
    id: str
    location: str
    width: int
    height: int
    terrain: Any
    combatants: tuple[Any, ...] = ()
    resolutions: tuple[Any, ...] = ()


@dataclass
class _DistrictContainerAdapter:
    id: str
    name: str
    location: str
    hidden_under: str | None = None
    perception_dc: int | None = None


def _resolve_text(session: Any, ref: Any, fallback: str = "") -> str:
    if ref is None:
        return fallback
    if isinstance(ref, str):
        return ref
    text_id = getattr(ref, "text_id", None)
    if text_id and session is not None and hasattr(session, "_text"):
        try:
            return str(session._text(ref).text)
        except Exception:
            return str(text_id)
    if text_id and session is not None and hasattr(session, "texts"):
        row = session.texts.get(text_id)
        if row is not None:
            return str(row.text)
    return str(getattr(ref, "text", fallback) or fallback)


def _combatant_type_from_spec(spec: Any) -> str:
    from adventure.district_w4 import _combatant_creature_type
    return _combatant_creature_type(spec)


class _DistrictIRAdapter:
    """Adapter exposing a `WorldSession.ir`-compatible view over a composed Blackmarsh program."""

    def __init__(self, session: Any, state: State):
        self._session = session
        self._state = state
        program = session.program
        self.id = str(getattr(program, "id", "blackmarsh_opening") or "blackmarsh_opening")
        self.title = "Castle Blackmarsh"
        self.adventure = SimpleNamespace(id="blackmarsh_opening", title=self.title)
        self.obstacles: tuple[Any, ...] = ()
        self.travel = SimpleNamespace(edges=())

        # Resolve living actor locations from scenes + encounters.
        actor_loc: dict[str, str] = {}
        actor_ctype: dict[str, str] = {}
        for scene in getattr(program, "scenes", ()):
            speaker = getattr(scene, "speaker", None)
            if speaker and speaker not in actor_loc:
                if state.actor_outcomes.get(speaker, "alive") == "alive":
                    if not hasattr(session, "_condition") or session._condition(scene.requires, state):
                        actor_loc[speaker] = scene.location
        # Fallback: include alive scene speakers even if requires isn't currently met, at their scene location.
        for scene in getattr(program, "scenes", ()):
            speaker = getattr(scene, "speaker", None)
            if speaker and speaker not in actor_loc and state.actor_outcomes.get(speaker, "alive") == "alive":
                actor_loc[speaker] = scene.location
        for enc in getattr(program, "encounters", ()):
            if state.encounters.get(enc.id) != "unresolved":
                continue
            for spec in enc.combatants:
                if state.actor_outcomes.get(spec.actor, "alive") == "alive":
                    actor_loc.setdefault(spec.actor, enc.location)
                    actor_ctype[spec.actor] = _combatant_type_from_spec(spec)

        self._actors_map: dict[str, _DistrictActorAdapter] = {}
        for actor in getattr(program, "actors", ()):
            if state.actor_outcomes.get(actor.id, "alive") != "alive":
                continue
            raw_name = _resolve_text(session, getattr(actor, "name", None), "")
            if not raw_name:
                raw_name = actor.id.split(".")[-1].replace("_", " ").title()
            self._actors_map[actor.id] = _DistrictActorAdapter(
                id=actor.id,
                name=raw_name,
                location=actor_loc.get(actor.id, state.location),
                creature_type=actor_ctype.get(actor.id, "humanoid"),
            )
        self.actors: list[_DistrictActorAdapter] = list(self._actors_map.values())

        # Containers
        self._containers_map: dict[str, _DistrictContainerAdapter] = {}
        for box in getattr(program, "containers", ()):
            cname = _resolve_text(session, getattr(box, "name", None), box.id)
            locked = getattr(box, "lock", None) is not None
            self._containers_map[box.id] = _DistrictContainerAdapter(
                id=box.id,
                name=cname,
                location=box.location,
                hidden_under=None,
                perception_dc=15 if locked else None,
            )

        # Encounters
        self._encounters_map: dict[str, _DistrictEncounterAdapter] = {}
        for enc in getattr(program, "encounters", ()):
            surface = "dirt" if enc.id in _EARTHEN_ENCOUNTERS else "stone"
            water = _WATER_LOCATIONS.get(enc.location, "none")
            terrain = SimpleNamespace(surface=surface, water_depth=water, void_tiles=frozenset())
            self._encounters_map[enc.id] = _DistrictEncounterAdapter(
                id=enc.id,
                location=enc.location,
                width=int(getattr(enc, "width", 15) or 15),
                height=int(getattr(enc, "height", 15) or 15),
                terrain=terrain,
                combatants=tuple(getattr(enc, "combatants", ()) or ()),
            )
        self.encounters: list[_DistrictEncounterAdapter] = list(self._encounters_map.values())

        # Sites
        site_ids: list[str] = []
        for loc in getattr(program, "locations", ()):
            if loc.site not in site_ids:
                site_ids.append(loc.site)
        self.sites = [
            SimpleNamespace(id=sid, name=_SITE_NAMES.get(sid, sid.split(".")[-1].replace("_", " ").title()))
            for sid in site_ids
        ]

        # Locations & exits
        self._locations_map: dict[str, _DistrictLocationAdapter] = {}
        for loc in getattr(program, "locations", ()):
            loc_name = _resolve_text(session, loc.name, loc.id)
            if loc.id == state.location and hasattr(session, "description"):
                desc_text = _resolve_text(session, session.description(state), "")
            else:
                desc_text = _resolve_text(session, loc.description.fallback, "")
            exits: list[_DistrictExitAdapter] = []
            for route in getattr(program, "routes", ()):
                if loc.id not in {route.start, route.end}:
                    continue
                outgoing = loc.id == route.start
                dest = route.end if outgoing else route.start
                allowed = True
                if hasattr(session, "_condition"):
                    try:
                        allowed = bool(session._condition(route.requires, state))
                    except Exception:
                        allowed = False
                exits.append(
                    _DistrictExitAdapter(
                        to=dest,
                        via="route",
                        blocked_by=None if allowed else route.id,
                        label=_resolve_text(
                            session,
                            route.outbound_label if outgoing else route.return_label,
                            dest,
                        ),
                        route_id=route.id,
                        duration_rounds=int(route.duration_rounds),
                    )
                )
            contains: list[str] = []
            for enc in getattr(program, "encounters", ()):
                if enc.location == loc.id and state.encounters.get(enc.id) == "unresolved":
                    contains.append(enc.id)
            for aid, a_obj in self._actors_map.items():
                if a_obj.location == loc.id:
                    contains.append(aid)
            for cid, c_obj in self._containers_map.items():
                if c_obj.location == loc.id:
                    contains.append(cid)
            self._locations_map[loc.id] = _DistrictLocationAdapter(
                id=loc.id,
                name=loc_name,
                site=loc.site,
                lighting=loc.lighting,
                summary=desc_text,
                description_seed=desc_text,
                exits=exits,
                contains=contains,
                water_depth=_WATER_LOCATIONS.get(loc.id, "none"),
            )
        self.locations: list[_DistrictLocationAdapter] = list(self._locations_map.values())

    def location(self, loc_id: str) -> _DistrictLocationAdapter:
        if loc_id not in self._locations_map:
            raise KeyError(f"Unknown district location: {loc_id}")
        return self._locations_map[loc_id]

    def actor(self, actor_id: str) -> _DistrictActorAdapter:
        if actor_id not in self._actors_map:
            raise KeyError(f"Unknown district actor: {actor_id}")
        return self._actors_map[actor_id]

    def encounter(self, enc_id: str) -> _DistrictEncounterAdapter:
        if enc_id not in self._encounters_map:
            raise KeyError(f"Unknown district encounter: {enc_id}")
        return self._encounters_map[enc_id]

    def encounter_at(self, loc_id: str) -> _DistrictEncounterAdapter | None:
        # Prefer unresolved encounter; fall back to any encounter at loc_id (e.g. Move Earth / Word of Recall).
        for enc in self.encounters:
            if enc.location == loc_id and self._state.encounters.get(enc.id) == "unresolved":
                return enc
        for enc in self.encounters:
            if enc.location == loc_id:
                return enc
        return None

    def container(self, cid: str) -> _DistrictContainerAdapter:
        if cid not in self._containers_map:
            raise KeyError(f"Unknown district container: {cid}")
        return self._containers_map[cid]


class _NoteCaptureLog(list):
    """List subclass whose `.append()` / `.extend()` entries are captured as player notes."""

    def __init__(self, sink: list[str]):
        super().__init__()
        self._sink = sink

    def append(self, item: Any) -> None:
        super().append(item)
        text = str(item).strip()
        if text and (not self._sink or self._sink[-1] != text):
            self._sink.append(text)

    def extend(self, items: Any) -> None:
        for item in items:
            self.append(item)


class _VisitedLocationsProxy(set):
    """Set proxy that mirrors `.add()` into both `state.visited_locations` and `state.known_locations`."""

    def __init__(self, state: State, valid_locations: set[str]):
        super().__init__(state.visited_locations)
        self._state = state
        self._valid = valid_locations

    def add(self, elem: str) -> None:
        if elem in self._valid:
            super().add(elem)
            self._state.known_locations.add(elem)
            self._state.visited_locations.add(elem)

    def update(self, *others: Any) -> None:
        for other in others:
            for elem in other:
                self.add(elem)


def _passwall_surfaces_for(state: State) -> dict[str, list[PasswallSurface]]:
    out: dict[str, list[PasswallSurface]] = {}
    for loc_id in _BUILT_STONE_LOCATIONS:
        out[loc_id] = [
            PasswallSurface(
                target_id=f"wall:{loc_id}",
                material="stone",
                x=4,
                y=3,
                width_feet=5,
                height_feet=8,
                depth_feet=20,
            )
        ]
    return out


def _stone_shape_targets_for(state: State) -> dict[str, list[StoneShapeTarget]]:
    out: dict[str, list[StoneShapeTarget]] = {}
    for loc_id in _BUILT_STONE_LOCATIONS:
        slug = loc_id.replace("loc.", "").replace(".", "_")
        out[loc_id] = [
            StoneShapeTarget(
                target_id=f"{slug}_masonry",
                material="stone",
                kind="wall_section",
                max_dimension_feet=5,
                x=4,
                y=3,
            ),
            StoneShapeTarget(
                target_id=f"{slug}_slab",
                material="stone",
                kind="object",
                size="medium",
                max_dimension_feet=5,
                x=2,
                y=3,
            ),
        ]
    return out


def _build_encounter_unit(program: Any, session: Any, enc: Any, spec: Any) -> Unit:
    """Build a read-only waiting combatant Unit matching `district_combat.build_arena`."""
    from adventure.candidate import ExactCreature
    from adventure.candidate_validation import CREATURE_VARIANTS
    from adventure.district_combat import exact_blocks
    from adventure.srd_ref import resolve_creature
    from srd.creatures_borders import BORDERS_BLOCKS, BORDERS_STANDIN_KINDS, apply_borders_block
    from srd.creatures_legacy import LEGACY_BLOCKS, LEGACY_STANDIN_KINDS, apply_legacy_block

    exact = exact_blocks(program, enc)
    v5 = exact and isinstance(spec.creature, ExactCreature) and spec.creature.srd_ref in V5_BLOCKS
    is_borders = (
        exact
        and isinstance(spec.creature, ExactCreature)
        and spec.creature.srd_ref in BORDERS_BLOCKS
        and spec.creature.srd_ref not in BLOCKS
        and not v5
    )
    is_legacy = (
        exact
        and isinstance(spec.creature, ExactCreature)
        and spec.creature.srd_ref in LEGACY_BLOCKS
        and spec.creature.srd_ref not in BLOCKS
        and not v5
        and not is_borders
    )
    kind = (
        V5_KINDS[spec.creature.srd_ref] if v5 else
        BORDERS_STANDIN_KINDS[spec.creature.srd_ref] if is_borders else
        LEGACY_STANDIN_KINDS[spec.creature.srd_ref] if is_legacy else
        resolve_creature(spec.creature.srd_ref) if isinstance(spec.creature, ExactCreature)
        else CREATURE_VARIANTS[spec.creature.variant]["kind"]
    )
    actors = {a.id: a for a in program.actors}
    actor_obj = actors.get(spec.actor)
    named = getattr(actor_obj, "name", None) if actor_obj is not None else None
    display_name = (
        _resolve_text(session, named, "")
        or (spec.creature.srd_ref if isinstance(spec.creature, ExactCreature) else spec.actor.split(".")[-1].replace("_", " ").title())
    )
    base = "zombie" if (v5 or is_borders or is_legacy) and kind not in SHEETS else kind
    unit = apply_sheet(
        Unit(
            id=spec.actor,
            name=display_name,
            kind=base,
            controller="ai",
            position=Vec3(x=spec.x, y=spec.y, z=0),
            facing=spec.facing,
        )
    )
    if v5:
        apply_v5_block(unit, V5_BLOCKS[spec.creature.srd_ref])
        unit.kind = kind
    elif is_borders:
        apply_borders_block(unit, BORDERS_BLOCKS[spec.creature.srd_ref])
        unit.kind = kind
    elif is_legacy:
        apply_legacy_block(unit, LEGACY_BLOCKS[spec.creature.srd_ref])
        unit.kind = kind
    elif exact and isinstance(spec.creature, ExactCreature):
        apply_block(unit, BLOCKS[spec.creature.srd_ref])
    return unit


# ------------------------------------------------------------------
# DistrictW5Bridge (adapts DistrictSession + State to WorldSession)
# ------------------------------------------------------------------


class DistrictW5Bridge(W5L4L6SpellsWorld):
    """Transient adapter bound to a single Blackmarsh transaction or projection."""

    is_district_bridge: bool = True

    def __init__(
        self,
        session: Any,
        state: State,
        *,
        rng: random.Random | None = None,
        work: Any = None,
        game: Any = None,
        clock_override: int | None = None,
    ):
        self.session = session
        self.state = state
        self.rng = rng if rng is not None else random.Random(0)
        self.work = work
        self.game = game if game is not None else (work.game if work is not None else None)
        self._clock_override = clock_override
        self._captured_notes: list[str] = []
        self.log = _NoteCaptureLog(self._captured_notes)
        self._utility_prompt: Any = None
        self.persist_stash = None
        self.escort: set[str] = set()
        self.dice = Dice(self.rng)
        self.party_slots = [
            SimpleNamespace(
                id=uid,
                name=rec.name,
                record=rec,
                kind=state.party.units[uid].kind,
            )
            for uid, rec in state.party.records.items()
        ]
        self.party_hp: dict[str, tuple[int, int]] = {
            uid: (u.hp, u.hp_max) for uid, u in state.party.units.items()
        }
        self.party_combatants = state.party.units
        self.party_level = max((r.class_level for r in state.party.records.values()), default=1)
        self.ir = _DistrictIRAdapter(session, state) if session is not None else SimpleNamespace(
            id="blackmarsh_opening",
            title="Castle Blackmarsh",
            adventure=SimpleNamespace(id="blackmarsh_opening", title="Castle Blackmarsh"),
            locations=[],
            actors=[],
            encounters=[],
            obstacles=(),
            sites=[],
            travel=SimpleNamespace(edges=()),
            location=lambda lid: SimpleNamespace(
                id=lid, name=lid, site="site.bm.castle", lighting="bright",
                summary="", description_seed="", exits=[], contains=[], water_depth="none",
            ),
            actor=lambda aid: SimpleNamespace(id=aid, name=aid, location=state.location),
            encounter=lambda eid: SimpleNamespace(id=eid, location=state.location, terrain=SimpleNamespace(surface="stone", void_tiles=frozenset())),
            encounter_at=lambda _lid: None,
            container=lambda cid: SimpleNamespace(id=cid, name=cid, hidden_under=None, perception_dc=None),
        )
        valid_locs = set(session.locations) if session is not None and hasattr(session, "locations") else {state.location}
        self.visited_locations = _VisitedLocationsProxy(state, valid_locs)
        self.passwall_surfaces = _passwall_surfaces_for(state)
        self.stone_shape_targets = _stone_shape_targets_for(state)
        self._reload_bag()

    def _reload_bag(self) -> None:
        bag = _load_w5_bag(self.state)
        self.equipment_state: dict[str, Any] = bag["equipment_state"]
        self.inventory: dict[str, int] = bag["inventory"]
        self.item_names: dict[str, str] = bag["item_names"]
        self.revealed_containers: set[str] = set(bag["revealed_containers"])
        self.open_obstacles: set[str] = set(bag["open_obstacles"])
        self.creature_spell_effects: dict[str, list[dict[str, Any]]] = bag["creature_spell_effects"]

    def flush(self) -> None:
        """Persist bridge state back into `Unit.spell_modifiers["_district_w5_state"]`."""
        _save_w5_bag(
            self.state,
            {
                "equipment_state": self.equipment_state,
                "inventory": self.inventory,
                "item_names": self.item_names,
                "revealed_containers": list(self.revealed_containers),
                "open_obstacles": list(self.open_obstacles),
                "creature_spell_effects": self.creature_spell_effects,
            },
        )
        _sync_records_and_stamps(self.state)

    # -- Properties bridging State <-> WorldSession --

    @property
    def mode(self) -> str:
        return self.state.mode

    @property
    def dialogue_node(self) -> str | None:
        return self.state.dialogue_actor

    @dialogue_node.setter
    def dialogue_node(self, value: str | None) -> None:
        self.state.dialogue_actor = value

    @property
    def dialogue_actor(self) -> str | None:
        return self.state.dialogue_actor

    @dialogue_actor.setter
    def dialogue_actor(self, value: str | None) -> None:
        self.state.dialogue_actor = value

    @property
    def elapsed_rounds(self) -> int:
        if self._clock_override is not None:
            return self._clock_override
        return self.state.elapsed_rounds

    @elapsed_rounds.setter
    def elapsed_rounds(self, value: int) -> None:
        delta = int(value) - self.state.elapsed_rounds
        if delta > 0:
            self._elapse(delta)

    @property
    def location_id(self) -> str:
        return self.state.location

    @property
    def location(self) -> str:
        return self.state.location

    @location_id.setter
    def location_id(self, dest: str) -> None:
        if dest == self.state.location:
            return
        if self.session is None or dest not in self.session.locations:
            raise ValueError(f"Unknown destination location: {dest}")
        from game_botanical_quiet import current_quiet_geometry_owner, refuse_airborne_departure
        refuse_airborne_departure(self.state)
        if self.work is not None:
            spatial = current_quiet_geometry_owner(self.work, self.session.program)
            if spatial is not None:
                spatial.close(success=True)
        self.state.location = dest
        from adventure.district_w4 import clear_location_shelters
        clear_location_shelters(self.state)
        self.state.known_locations.add(dest)
        from adventure.botanical_scene_positions import first_native_scene_receipt, first_scene_receipt
        spatial_receipt = first_scene_receipt(self.session.program, self.state)
        native_receipt = first_native_scene_receipt(self.session.program, self.state)
        if spatial_receipt is not None and dest not in self.state.scene_positions:
            self.state.scene_positions[dest] = spatial_receipt
        if native_receipt is not None and dest not in self.state.native_scene_receipts:
            self.state.native_scene_receipts[dest] = native_receipt
        self.state.visited_locations.add(dest)
        self.visited_locations.add(dest)
        self.state.dialogue_actor = None
        self.state.open_document = None
        # Refresh location adapter so follow-up reads see the new location description.
        self.ir = _DistrictIRAdapter(self.session, self.state)

    @property
    def currency(self) -> int:
        return int(self.state.party.currency_gp)

    @currency.setter
    def currency(self, value: int) -> None:
        new_gp = max(0, int(value))
        cur_gp = int(self.state.party.currency_gp)
        if new_gp < cur_gp:
            devices.pay(self.state, cur_gp - new_gp)
        elif new_gp > cur_gp:
            gain = new_gp - cur_gp
            self.state.party.currency_gp += gain
            anchor = sorted(self.state.party.records)[0]
            self.state.party.records[anchor].gold_gp += gain

    @property
    def is_night(self) -> bool:
        return bool(self.equipment_state.get("is_night", True))

    @property
    def environment_kind(self) -> str:
        loc_id = self.state.location
        if loc_id in {
            "loc.bm.landing",
            "loc.bmb.apron",
            "loc.bmb.fork",
            "loc.bmb.glasshouse",
            "loc.bmb.court",
            "loc.bmb.east_walk",
            "loc.bmb.annex",
        }:
            return "outdoor"
        if loc_id.startswith("loc.bmu2.") or (
            loc_id.startswith("loc.bmu.") and loc_id not in {"loc.bmu.gate", "loc.bmu.dax"}
        ):
            return "natural_underground"
        return "built"

    @property
    def cleared_encounters(self) -> set[str]:
        return {eid for eid, st in self.state.encounters.items() if st != "unresolved"}

    # -- WorldSession helper surface --

    def _resource_units(self) -> dict[str, Unit]:
        return self.state.party.units

    def _location(self) -> Any:
        return self.ir.location(self.state.location)

    def _blocked(self, blocked_by: str | None) -> bool:
        return bool(blocked_by)

    def _note_learned(self, text: str) -> None:
        cleaned = str(text).strip()
        if cleaned and (not self._captured_notes or self._captured_notes[-1] != cleaned):
            self._captured_notes.append(cleaned)

    def _elapse(self, rounds: int) -> None:
        delta = int(rounds)
        if delta <= 0:
            return
        # Flush bridge state BEFORE elapsing so `tick_o1_effects` -> `tick_effects`
        # ticks the up-to-date state, then reload after ticking.
        self.flush()
        program = self.session.program if self.session is not None else None
        services.elapse(self.state, delta, self.rng, program=program, work=self.work)
        self._reload_bag()

    def _w4_caster_eligible(self, caster: Unit) -> bool:
        from adventure.district_w4 import _caster_reason
        return _caster_reason(self.state, caster.id) is None

    def _w4_end_concentration(self, caster: Unit) -> None:
        from adventure.district_w4 import _end_concentration
        _end_concentration(self.state, caster)

    def _w4_clear_rope_trick(self) -> None:
        from adventure.district_w4 import clear_location_shelters
        clear_location_shelters(self.state)

    def _w4_slot_status(self, caster: Unit, spell_id: str, min_level: int) -> tuple[bool, str | None, str]:
        from adventure.district_w4 import _slot_status
        return _slot_status(caster, spell_id, min_level)

    def _w4_spend_slot_or_free(self, caster: Unit, spell_id: str, min_level: int) -> tuple[int, str]:
        from adventure.district_w4 import _spend_slot
        return _spend_slot(caster, spell_id, min_level)

    def _w4_gp_cost_info(self, gp: int) -> tuple[int, str]:
        amount = int(gp)
        return amount, f"{amount:,} gp"

    def _w4_gp_afford(self, gp: int, item_label: str) -> tuple[bool, str | None, str]:
        amount, label = self._w4_gp_cost_info(gp)
        if self.state.party.currency_gp >= amount:
            return True, None, label
        return False, f"Requires {item_label} worth {label} (consumed by the spell).", label

    def _w4_gp_spend(self, gp: int, item_label: str) -> str:
        ok, reason, label = self._w4_gp_afford(gp, item_label)
        if not ok:
            raise ValueError(reason or f"Not enough gold for {item_label}.")
        devices.pay(self.state, int(gp))
        return label

    def _w5_gp_afford(self, gp: int, item_label: str) -> tuple[bool, str | None, str]:
        return self._w4_gp_afford(gp, item_label)

    def _w5_gp_spend(self, gp: int, item_label: str) -> str:
        return self._w4_gp_spend(gp, item_label)

    def _w5_sync_hp(self, unit: Unit) -> None:
        self.party_hp[unit.id] = (unit.hp, unit.hp_max)
        rec = self.state.party.records.get(unit.id)
        if rec is not None:
            rec.hp = unit.hp
            rec.hp_max = unit.hp_max
            rec.hp_max_reduction = unit.hp_max_reduction

    def _sync_party_unit(self, uid: str, unit: Unit) -> None:
        self.state.party.units[uid] = unit
        self._w5_sync_hp(unit)
        if not unit.dead:
            self.state.native_corpse_stamps.pop(uid, None)

    def _party_has_light(self) -> bool:
        if self.session is not None and self.session.locations[self.state.location].lighting == "bright":
            return True
        return services.has_light(self.state, 1)

    def _overloaded(self) -> bool:
        if self.session is None:
            return False
        from adventure.district_w4 import excess_carry_lb, floating_disk_bonus_lb
        return excess_carry_lb(self.state, self.session.program) > floating_disk_bonus_lb(self.state)

    def _has_trapped_hero(self) -> bool:
        return False

    def _item_weight(self, item_id: str) -> float:
        return float(gear.WEIGHTS.get(item_id, 1.0))

    def _water_depth(self, site: Any = None) -> str:
        loc_id = getattr(site, "id", None) if site is not None else self.state.location
        return _WATER_LOCATIONS.get(str(loc_id or self.state.location), "none")

    def _encounter_is_manual(self, _encounter: Any) -> bool:
        return True

    def _waiting_creatures(self) -> dict[str, Unit]:
        if self.state.mode != "explore" or self.session is None:
            return {}
        found: dict[str, Unit] = {}
        program = self.session.program
        for enc in getattr(program, "encounters", ()):
            if enc.location != self.state.location or self.state.encounters.get(enc.id) != "unresolved":
                continue
            for spec in enc.combatants:
                if self.state.actor_outcomes.get(spec.actor, "alive") != "alive":
                    continue
                unit = _build_encounter_unit(program, self.session, enc, spec)
                if not unit.dead and unit.hp > 0:
                    found[f"{enc.id}:{unit.id}"] = unit
        from adventure.world_spells_l4_l6.magic_jar import apply_fates
        apply_fates(self.state.party.units, found, lambda key: key)
        return found

    def _w5_on_location_change(self, dest_location: str) -> None:
        prev = self.state.location
        self._run_location_change_hooks(prev, dest_location)

    def _run_location_change_hooks(self, prev_location: str, dest_location: str) -> None:
        units = self.state.party.units
        import game_ability_dispatch  # noqa: F401 - avoid world/game circular import
        from adventure.world_spells_l4_l6 import (
            hallow,
            magic_jar,
            programmed_illusion,
            transport_via_plants,
            wind_walk,
        )
        # Only record seen living-tree landmarks on parties that actually know Transport via Plants,
        # preserving byte-identical party state for non-W5 parties during ordinary travel.
        plant_casters = {
            uid: u for uid, u in units.items() if _unit_has_spell(u, "transport_via_plants")
        }
        if plant_casters:
            transport_via_plants.observe(self, plant_casters)
        if self.equipment_state.get("programmed_illusions"):
            programmed_illusion.footsteps(self)
        if any("wind_walk" in u.spell_modifiers or "wind_walk" in u.conditions for u in units.values()):
            wind_walk.on_arrival(self)
        if self.equipment_state.get("hallow_wards") or any(
            any(e.get("spell") == "hallow" for e in u.status_sources) for u in units.values()
        ):
            hallow.sync_hallow_on_location_change(
                self, prev_location=prev_location, dest_location=dest_location, units=units
            )
        if any("magic_jar" in u.spell_modifiers for u in units.values()):
            magic_jar.settle(self)

    # Compatibility hooks called by teleportation_circle / word_of_recall / stone_shape
    def _perceive_caches(self) -> None:
        pass

    def _maybe_start_encounter(self) -> None:
        pass

    def _note_entered(self, _name: str) -> None:
        pass

    def _w4_trigger_magic_mouths_on_entry(self, _dest: str) -> None:
        pass

    def _reaction_on_enter_location(self, _prev: str, _dest: str) -> None:
        pass

    def _apply_effects(self, _effects: Any) -> None:
        pass

    def _finish_combat(self) -> None:
        pass


# ------------------------------------------------------------------
# Core 4 W5 exploration actions (arcane_eye, aura_of_life, legend_lore, tree_stride)
# ------------------------------------------------------------------


def _core_w5_actions(bridge: DistrictW5Bridge) -> list[WorldActionView]:
    rows: list[WorldActionView] = []
    units = bridge._resource_units()
    for slot in bridge.party_slots:
        caster = units.get(slot.id)
        if caster is None or caster.dead:
            continue
        eligible = bridge._w4_caster_eligible(caster)
        base_reason = None if eligible else f"{caster.name} cannot cast spells now."

        if _unit_has_spell(caster, "arcane_eye"):
            _, r_slot, _ = bridge._w5_slot_status(caster, 4)
            reason = base_reason or r_slot
            rows.append(WorldActionView(
                id=f"spell-w5:arcane_eye:{caster.id}",
                label=f"Cast Arcane Eye ({caster.name}, scout adjacent passages, Conc 1 hr)",
                verb="utility_spell",
                enabled=reason is None,
                reason=reason,
            ))

        if _unit_has_spell(caster, "aura_of_life"):
            _, r_slot, _ = bridge._w5_slot_status(caster, 4)
            reason = base_reason or r_slot
            rows.append(WorldActionView(
                id=f"spell-w5:aura_of_life:{caster.id}",
                label=f"Cast Aura of Life ({caster.name}, 30-ft Necrotic Res & HP-max ward, Conc 10 min)",
                verb="utility_spell",
                enabled=reason is None,
                reason=reason,
            ))

        if _unit_has_spell(caster, "legend_lore"):
            _, r_slot, _ = bridge._w5_slot_status(caster, 5)
            _, r_gp, gp_lbl = bridge._w5_gp_afford(250, "incense")
            reason = base_reason or r_slot or r_gp
            rows.append(WorldActionView(
                id=f"spell-w5:legend_lore:{caster.id}",
                label=f"Cast Legend Lore ({caster.name}, 10 min, {gp_lbl})",
                verb="utility_spell",
                enabled=reason is None,
                reason=reason,
            ))

        if _unit_has_spell(caster, "tree_stride"):
            _, r_slot, _ = bridge._w5_slot_status(caster, 5)
            reason = base_reason or r_slot
            rows.append(WorldActionView(
                id=f"spell-w5:tree_stride:{caster.id}",
                label=f"Cast Tree Stride ({caster.name}, step through living trees, Conc 1 min)",
                verb="utility_spell",
                enabled=reason is None,
                reason=reason,
            ))
    return rows


# ------------------------------------------------------------------
# Action ID -> CampaignHUD Service row metadata
# ------------------------------------------------------------------


def _infer_spell_and_hero(action_id: str, state: State) -> tuple[str, str]:
    default_hero = next(
        (uid for uid in state.party.units if services.eligible(state, uid)),
        sorted(state.party.units)[0],
    )
    if action_id.startswith(("spell-w5:", "spell-l7:")):
        parts = action_id.split(":")
        spell_id = parts[1] if len(parts) > 1 else "divination"
        candidate_hero = parts[2] if len(parts) > 2 else ""
        hero_id = candidate_hero if candidate_hero in state.party.units else default_hero
        return spell_id, hero_id
    if action_id.startswith("spell-magic-jar:"):
        parts = action_id.split(":")
        hero_id = next((p for p in parts[1:] if p in state.party.units), default_hero)
        return "magic_jar", hero_id
    if action_id.startswith("spell-plant-cross:"):
        parts = action_id.split(":")
        hero_id = parts[1] if len(parts) > 1 and parts[1] in state.party.units else default_hero
        return "transport_via_plants", hero_id
    if action_id.startswith("spell-wind-walk:"):
        parts = action_id.split(":")
        hero_id = next((p for p in parts[1:] if p in state.party.units), default_hero)
        return "wind_walk", hero_id
    return "divination", default_hero


def _is_active_choice(action_id: str, spell_id: str, equipment_state: dict[str, Any]) -> bool:
    if action_id.startswith(("spell-magic-jar:", "spell-plant-cross:", "spell-wind-walk:")):
        return True
    pending_keys = _PENDING_KEYS_BY_SPELL.get(spell_id, ())
    if any(equipment_state.get(k) for k in pending_keys):
        return True
    if not action_id.startswith("spell-w5:"):
        return False
    parts = action_id.split(":")
    if len(parts) < 4:
        return False
    sub = parts[3]
    if spell_id == "word_of_recall" and sub in {"designate", "return"}:
        return False
    if spell_id == "secret_chest" and sub in {"acquire", "cast"}:
        return False
    if spell_id == "planar_ally" and sub == "call":
        return False
    if spell_id == "control_water" and sub == "cast":
        return False
    if spell_id == "move_earth" and sub == "cast":
        return False
    if spell_id == "hallucinatory_terrain" and sub == "open":
        return False
    if spell_id == "create_undead" and sub == "animate":
        return False
    if spell_id == "teleportation_circle" and sub in {"cast", "study", "inscribe", "open"}:
        return False
    return sub in _ACTIVE_FOLLOWUP_SUBVERBS or (len(parts) >= 5 and parts[2] in {"choose", "cancel"})


def _icon_for_spell(spell_id: str) -> str:
    try:
        ability = get_ability(spell_id)
        if ability and ability.icon:
            return ability.icon
    except Exception:
        pass
    return spell_id


# ------------------------------------------------------------------
# Public DistrictSession / district_w4 integration API
# ------------------------------------------------------------------


def options(
    session: Any,
    state: State,
    *,
    only_spells: frozenset[str] | None = None,
) -> list[dict[str, Any]]:
    """Build backend-authoritative service rows for bridged L4–L6 exploration spells."""
    if state.mode != "explore" or not state.party.units:
        return []
    if only_spells is not None and not only_spells:
        return []
    if not any(
        any(k != "magic_initiate" for k in u.spell_modifiers)
        or any(sp in BRIDGED_ALL_HIGH_SPELLS for sp in (u.granted_abilities or ()))
        or (u.spell_selection is not None and any(sp in BRIDGED_ALL_HIGH_SPELLS for sp in (u.spell_selection.prepared or ())))
        or any(s.get("spell") in BRIDGED_ALL_HIGH_SPELLS for s in (u.status_sources or ()))
        for u in state.party.units.values()
    ):
        return []
    # Do not mutate the caller's state during read-only projection.
    work_state = state.model_copy(deep=True)
    _sync_corpse_death_rounds(work_state)
    bridge = DistrictW5Bridge(session, work_state, rng=random.Random(0))
    need_world_modules = only_spells is None or not (only_spells <= CORE_W5_BRIDGE_SPELLS)
    if need_world_modules:
        # Ensure living-tree landmarks at the current location are observed for Transport via Plants.
        import game_ability_dispatch  # noqa: F401 - avoid world/game circular import
        from adventure.world_spells_l4_l6 import transport_via_plants
        transport_via_plants.observe(bridge, work_state.party.units)

    raw_rows: list[WorldActionView] = []
    raw_rows.extend(_core_w5_actions(bridge))
    if need_world_modules:
        raw_rows.extend(collect_utility_actions(bridge, work_state.party.units))
        raw_rows.extend(collect_l7_l9_utility_actions(bridge, work_state.party.units))

    seen: set[str] = set()
    rows: list[dict[str, Any]] = []
    for row in raw_rows:
        action_id = str(row.id)
        if action_id in seen:
            continue
        seen.add(action_id)
        spell_id, hero_id = _infer_spell_and_hero(action_id, work_state)
        if spell_id in NATIVE_DISTRICT_L4_L6:
            continue
        if only_spells is not None and spell_id not in only_spells:
            continue
        category = (
            "utility:active"
            if _is_active_choice(action_id, spell_id, bridge.equipment_state)
            else _SPELL_CATEGORY.get(spell_id, "utility:buffs")
        )
        rows.append({
            "id": f"w5:{action_id}",
            "label": str(row.label),
            "hero": hero_id,
            "spell": spell_id,
            "mode": "w5",
            "target": action_id,
            "enabled": bool(row.enabled),
            "reason": row.reason if not row.enabled else None,
            "icon": _icon_for_spell(spell_id),
            "category": category,
            "confirmation": None,
        })
    return rows


def _resolve_direct_action_id(
    bridge: DistrictW5Bridge,
    hero_id: str,
    spell: str,
    mode: str,
    target: str | None,
) -> str:
    """Resolve a direct `(hero_id, spell, mode, target)` call to its exact `WorldActionView.id`."""
    if mode == "w5" and target:
        return target
    if target and target.startswith(("spell-w5:", "spell-l7:", "spell-magic-jar:", "spell-plant-cross:", "spell-wind-walk:")):
        return target
    # Direct convenience form for tests/API callers using mode="slot" / "paid" / "ritual".
    if spell in CORE_W5_BRIDGE_SPELLS:
        return f"spell-w5:{spell}:{hero_id}"
    candidates = list(collect_utility_actions(bridge, bridge._resource_units()))
    candidates.extend(collect_l7_l9_utility_actions(bridge, bridge._resource_units()))
    matching: list[WorldActionView] = []
    for row in candidates:
        sp, hid = _infer_spell_and_hero(str(row.id), bridge.state)
        if sp != spell:
            continue
        if hid == hero_id or str(row.id).startswith((f"spell-w5:{spell}:{hero_id}", f"spell-l7:{spell}:{hero_id}")):
            matching.append(row)
    if mode == "ritual":
        ritual_match = next((r for r in matching if ":ritual" in r.id), None)
        if ritual_match is not None:
            return str(ritual_match.id)
    if target:
        by_target = next((r for r in matching if r.id.endswith(f":{target}") or f":{target}:" in r.id), None)
        if by_target is not None:
            return str(by_target.id)
    enabled_match = next((r for r in matching if r.enabled), None)
    if enabled_match is not None:
        return str(enabled_match.id)
    if matching:
        return str(matching[0].id)
    suffix = f":{target}" if target else ""
    return f"spell-w5:{spell}:{hero_id}{suffix}"


def cast(
    session: Any,
    work: Any,
    hero_id: str,
    spell: str,
    *,
    mode: str = "w5",
    target: str | None = None,
    confirmed: bool = False,
) -> str:
    """Execute one bridged Level 4–6 exploration spell action atomically on `work`."""
    del confirmed
    from adventure.district import IntentError

    state: State = work.state
    if state.mode != "explore":
        raise IntentError("utility_spell_requires_exploration")
    if hero_id not in state.party.units or hero_id not in state.party.records:
        raise IntentError("Choose a hero in this party.")

    _sync_corpse_death_rounds(state)
    bridge = DistrictW5Bridge(session, state, rng=work.rng, work=work)
    # Observe living-tree landmarks at current location before executing any plant/travel action.
    import game_ability_dispatch  # noqa: F401 - avoid world/game circular import
    from adventure.world_spells_l4_l6 import transport_via_plants
    transport_via_plants.observe(bridge, state.party.units)

    action_id = _resolve_direct_action_id(bridge, hero_id, spell, mode, target)
    inferred_spell, inferred_hero = _infer_spell_and_hero(action_id, state)
    if inferred_spell not in BRIDGED_ALL_HIGH_SPELLS:
        raise IntentError(f"Unsupported exploration utility spell: {inferred_spell}")

    units = state.party.units
    try:
        if action_id.startswith("spell-l7:"):
            handled = dispatch_l7_l9_world_action(bridge, action_id)
            if not handled:
                raise ValueError(f"Unsupported Level 7–9 exploration spell action: {action_id}")
        elif action_id.startswith("spell-w5:"):
            parts = action_id.split(":")
            spell_id = parts[1]
            caster_id = parts[2] if len(parts) > 2 else inferred_hero
            target_id = parts[3] if len(parts) > 3 else None
            caster = units.get(caster_id) or units.get(inferred_hero)
            target_unit = units.get(target_id) if target_id else None

            if spell_id == "arcane_eye":
                if caster is None or not bridge._w4_caster_eligible(caster):
                    raise ValueError(f"{caster.name if caster else hero_id} cannot cast spells now.")
                bridge._w5_resolve_arcane_eye(caster)
            elif spell_id == "aura_of_life":
                if caster is None or not bridge._w4_caster_eligible(caster):
                    raise ValueError(f"{caster.name if caster else hero_id} cannot cast spells now.")
                bridge._w5_resolve_aura_of_life(caster, units)
            elif spell_id == "legend_lore":
                if caster is None or not bridge._w4_caster_eligible(caster):
                    raise ValueError(f"{caster.name if caster else hero_id} cannot cast spells now.")
                bridge._w5_resolve_legend_lore(caster)
            elif spell_id == "tree_stride":
                if caster is None or not bridge._w4_caster_eligible(caster):
                    raise ValueError(f"{caster.name if caster else hero_id} cannot cast spells now.")
                bridge._w5_resolve_tree_stride(caster)
            else:
                handled = dispatch_spell_w5_action(
                    bridge,
                    action_id,
                    spell_id=spell_id,
                    caster=caster,
                    target=target_unit,
                    units=units,
                )
                if not handled:
                    handled = dispatch_custom_world_action(bridge, action_id)
                if not handled:
                    raise ValueError(f"Unsupported exploration spell action: {action_id}")
        else:
            handled = dispatch_custom_world_action(bridge, action_id)
            if not handled:
                raise ValueError(f"Unsupported exploration spell action: {action_id}")
    except IntentError:
        raise
    except ValueError as exc:
        raise IntentError(str(exc)) from exc

    bridge.flush()
    if bridge._captured_notes:
        return " ".join(bridge._captured_notes)
    try:
        label = get_ability(inferred_spell).label
    except Exception:
        label = inferred_spell.replace("_", " ").title()
    pending_keys = _PENDING_KEYS_BY_SPELL.get(inferred_spell, ())
    has_pending = any(bridge.equipment_state.get(k) for k in pending_keys) or (
        inferred_spell == "teleportation_circle"
        and isinstance(bridge.equipment_state.get("teleportation_circles"), dict)
        and bool(bridge.equipment_state["teleportation_circles"].get("pending_cast"))
    )
    if has_pending:
        return f"Choose an option for {label} below (Cancel spends nothing)."
    if ":cancel" in action_id:
        return f"Canceled {label}; nothing was spent."
    return f"{label} updated."


def tick_effects(state: State, rounds: int) -> None:
    """Advance all timed Level 4–6 exploration effects after `state.elapsed_rounds += rounds`."""
    if rounds <= 0 or not state.party.units:
        return
    # Fast path: skip if no hero has W5 bag, Secret Chest, Word of Recall, Magic Jar, etc.
    bag = _load_w5_bag(state)
    has_unit_l4_l6 = any(
        any(
            k in u.spell_modifiers
            for k in (
                "faithful_hound",
                "secret_chest",
                "magic_jar",
                "wind_walk",
                "contingency",
                "instant_summons",
                "teleportation_circle_sigils",
                "move_earth",
            )
        )
        for u in state.party.units.values()
    )
    has_unit_l7_l9 = any(
        any(c in u.timed_conditions for c in ("regenerate", "foresight", "mind_blank", "glibness", "antipathy_sympathy"))
        or "antipathy_sympathy" in u.spell_modifiers
        or "tsunami_prepared" in u.spell_modifiers
        for u in state.party.units.values()
    )
    if not any(bag.values()) and not has_unit_l4_l6 and not has_unit_l7_l9:
        return

    post_round = state.elapsed_rounds
    pre_round = max(0, post_round - rounds)
    bridge = DistrictW5Bridge(None, state, rng=random.Random(0), clock_override=pre_round)

    # Core W5 timers (arcane_eye, tree_stride).
    for key in ("arcane_eye", "tree_stride"):
        row = bridge.equipment_state.get(key)
        if isinstance(row, dict) and int(row.get("expires_round", 0)) <= post_round:
            bridge.equipment_state.pop(key, None)

    # Split per-module tick_effects cleanly by each module's clock expectation:
    # - 17 pre-increment modules compute `now = session.elapsed_rounds + rounds`
    # - 4 post-increment modules read `now = session.elapsed_rounds` directly
    # - 4 delta modules subtract `rounds` from `rounds_left`
    for mod in discover_modules():
        fn = getattr(mod, "tick_effects", None)
        if not callable(fn):
            continue
        mod_name = mod.__name__.rsplit(".", 1)[-1]
        bridge._clock_override = post_round if mod_name in _POST_INCREMENT_TICK_MODULES else pre_round
        fn(bridge, rounds)
    if has_unit_l7_l9:
        tick_l7_l9_effects(bridge, rounds)

    bridge._clock_override = None
    bridge.flush()


def on_long_rest(state: State) -> None:
    """Reset per-Long-Rest Level 4–9 exploration spell trackers in Blackmarsh."""
    from srd.spells_l4_l6.divination import reset_unit_divination_casts
    from srd.status import remove_status, sync_status

    for unit in state.party.units.values():
        reset_unit_divination_casts(unit)
        recover_raise_dead_penalty_on_long_rest(unit)
        if "resurrection_taxed" in unit.conditions:
            remove_status(unit, spell="resurrection_taxed")
            unit.conditions = [c for c in unit.conditions if c != "resurrection_taxed"]
            sync_status(unit)

    bag = _load_w5_bag(state)
    eq = bag["equipment_state"]
    changed = False
    if eq.pop("divination_state", None) is not None:
        changed = True
    if eq.pop("commune_state", None) is not None:
        changed = True
    if changed:
        _save_w5_bag(state, bag)


def on_location_change(session: Any, state: State, prev_location: str, dest_location: str) -> None:
    """Run Level 4–6 exploration arrival hooks after Blackmarsh route travel."""
    if not state.party.units:
        return
    bag = _load_w5_bag(state)
    has_relevant_unit = any(
        _unit_has_spell(u, "transport_via_plants")
        or "wind_walk" in u.spell_modifiers
        or "wind_walk" in u.conditions
        or "magic_jar" in u.spell_modifiers
        or any(e.get("spell") == "hallow" for e in u.status_sources)
        for u in state.party.units.values()
    )
    if not any(bag.values()) and not has_relevant_unit:
        return
    bridge = DistrictW5Bridge(session, state, rng=random.Random(0))
    bridge._run_location_change_hooks(prev_location, dest_location)
    bridge.flush()


def planar_ally_travel_rounds(
    session: Any,
    state: State,
    origin: str,
    destination: str,
    base_rounds: int,
) -> int:
    """Halve travel time if a paid Planar Ally escort is active for this exact route."""
    bag = _load_w5_bag(state)
    pact = bag["equipment_state"].get("planar_ally")
    if not isinstance(pact, dict) or pact.get("phase") != "paid":
        return base_rounds
    if pact.get("origin") == origin and pact.get("destination") == destination:
        bridge = DistrictW5Bridge(session, state, rng=random.Random(0))
        from adventure.world_spells_l4_l6.planar_ally import local_travel_rounds
        override = local_travel_rounds(bridge, origin, destination)
        bridge.flush()
        if isinstance(override, int) and override >= 0:
            return override
        return max(1, base_rounds // 2)
    return base_rounds


# ------------------------------------------------------------------
# Combat arena carryover (build_arena / collect_aftermath)
# ------------------------------------------------------------------


def prepare_combat_arena(ir: Any, state: State, game: Any, encounter: Any) -> None:
    """Project active Blackmarsh Level 4–6 exploration effects into a newly built arena."""
    if not state.party.units:
        return
    import game_ability_dispatch  # noqa: F401 - avoid world/game circular import
    session_stub = SimpleNamespace(
        program=ir,
        locations={loc.id: loc for loc in getattr(ir, "locations", ())},
        texts={},
    )
    bridge = DistrictW5Bridge(session_stub, state, rng=game.rng, game=game)

    from adventure.world_spells_l4_l6 import (
        control_water,
        create_undead,
        hallow,
        magic_jar,
        move_earth,
        stone_shape,
        transport_via_plants,
        word_of_recall,
    )

    game.illusion_location = state.location
    word_of_recall.prepare_combat(bridge)
    transport_via_plants.prepare_plants(bridge)
    control_water.carry_control_water_to_combat(bridge, game, location_id=state.location)
    stone_shape.restore_stone_shape_to_combat(bridge, game, location_id=state.location)
    hallow.apply_hallow_to_combat(bridge, game, location_id=state.location)
    enc_adapter = bridge.ir.encounter(encounter.id) if encounter.id in {e.id for e in bridge.ir.encounters} else None
    if enc_adapter is not None:
        move_earth.restore_terrain(bridge, enc_adapter)
    create_undead.carry_create_undead_to_combat(bridge, game)
    # Apply Magic Jar host fates without deleting declared encounter actors from `game.units`.
    fates = magic_jar.absent_hosts(state.party.units)
    for uid, creature in game.units.items():
        if creature.controller != "ai":
            continue
        fate = fates.get(f"{encounter.id}:{uid}")
        if fate is None:
            continue
        if fate.get("dead") or "possessed" in fate:
            creature.hp = 0
            creature.dead = True
            creature.surrendered = True
        else:
            creature.hp = min(creature.hp_max, int(fate.get("hp", creature.hp)))


def collect_combat_aftermath(ir: Any, state: State, game: Any, encounter: Any) -> None:
    """Carry combat updates from Level 4–6 exploration spells back out before aftermath capture."""
    del encounter
    if not state.party.units:
        return
    import game_ability_dispatch  # noqa: F401 - avoid world/game circular import
    session_stub = SimpleNamespace(
        program=ir,
        locations={loc.id: loc for loc in getattr(ir, "locations", ())},
        texts={},
    )
    bridge = DistrictW5Bridge(session_stub, state, rng=game.rng, game=game)

    from adventure.world_spells_l4_l6 import (
        control_water,
        move_earth,
        transport_via_plants,
    )

    transport_via_plants.save_links(bridge)
    control_water.return_control_water_to_world(bridge, set(state.party.units))
    move_earth.save_terrain(bridge)
    # Sync surviving Create Undead ghouls and retire arena-only minion units before aftermath checks.
    minions = bridge.equipment_state.get("create_undead_minions")
    if isinstance(minions, list):
        kept = []
        for row in minions:
            if not isinstance(row, dict):
                continue
            mid = str(row.get("id", ""))
            unit = game.units.get(mid)
            if unit is not None and (unit.dead or unit.hp <= 0):
                continue
            kept.append(row)
        if kept:
            bridge.equipment_state["create_undead_minions"] = kept
        else:
            bridge.equipment_state.pop("create_undead_minions", None)
    for uid in list(game.units):
        if uid.startswith("ghoul:"):
            game.units.pop(uid, None)
    bridge.flush()
