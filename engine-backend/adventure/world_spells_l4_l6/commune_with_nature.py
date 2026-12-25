"""Exploration consumer for Commune with Nature (TKT-83).

Grounded in:
  - Spell Descriptions -> Commune with Nature, rules/SRD_CC_v5.2.pdf, pp. 116-117
  - Longer Casting Times & Rituals, rules/SRD_CC_v5.2.pdf, p. 105
  - Adaptation contract A2 in docs/c5-l4-l6-spell-adaptations.md (backend-supported
    category menu grounded in authored location/route state; no free-form text).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from models import Unit, WorldActionView
from srd.c5_l4_l6_spells import available_l4_l6_ranks, spend_l4_l6_slot
from srd.spells_l4_l6.commune_with_nature import (
    COMMUNE_WITH_NATURE_FACT_CATEGORIES,
    COMMUNE_WITH_NATURE_ID,
    COMMUNE_WITH_NATURE_MAX_CHOICES,
    COMMUNE_WITH_NATURE_PAID_ROUNDS,
    COMMUNE_WITH_NATURE_RITUAL_ROUNDS,
    TerritoryFact,
    filter_territory_facts,
    radius_for_environment,
    validate_fact_choices,
)

_PENDING_KEY = "commune_with_nature_pending"

#: Built-in authored territory facts for playable adventure regions (A2).
DEFAULT_REGION_FACTS: dict[str, tuple[str, list[TerritoryFact]]] = {
    "drowned_mill": (
        "outdoor",
        [
            TerritoryFact("settlements", "Hollowbeck hamlet lies downstream along the mill road.", 4200, "drowned_mill"),
            TerritoryFact("bodies_of_water", "The flooded millrace and millpond cut across the valley floor.", 60, "drowned_mill"),
            TerritoryFact("prevalent_plant", "Waterlogged alder and river reeds dominate the banks.", 30, "drowned_mill"),
            TerritoryFact("prevalent_beast", "Marsh frogs and scavenging river rats are most numerous.", 120, "drowned_mill"),
            TerritoryFact("prevalent_mineral", "Siltstone and mossy river cobble line the weir.", 50, "drowned_mill"),
            TerritoryFact("portals", "No planar portals lie within the valley radius.", 150, "drowned_mill"),
            TerritoryFact("powerful_creature", "No CR 10+ extraplanar or undead power stirs within range.", 150, "drowned_mill"),
        ],
    ),
    "hollowbeck": (
        "built",
        [
            TerritoryFact("settlements", "Hollowbeck village clusters around the bridge and commons.", 150, "hollowbeck"),
            TerritoryFact("bodies_of_water", "The Beck river winds past the southern embankment.", 200, "hollowbeck"),
            TerritoryFact("prevalent_plant", "Oak and birch groves ring the outer fields.", 400, "hollowbeck"),
            TerritoryFact("prevalent_beast", "Herd sheep and stray hounds roam the outskirts.", 300, "hollowbeck"),
            TerritoryFact("prevalent_mineral", "Limestone outcrops and iron-veined shale ridge the northern mine.", 120, "hollowbeck"),
            TerritoryFact("portals", "No open planar portals resonate in the surrounding hills.", 250, "hollowbeck"),
            TerritoryFact("powerful_creature", "No CR 10+ extraplanar or undead creature is detected within range.", 250, "hollowbeck"),
        ],
    ),
    "blackmarsh_opening": (
        "outdoor",
        [
            TerritoryFact("settlements", "Castle Blackmarsh overlooks the harbor, lighthouse causeway, and botanical terraces.", 300, "blackmarsh_opening"),
            TerritoryFact("bodies_of_water", "Tidal marsh channels, Castle Blackmarsh harbor, and the lower cisterns cut through the headland.", 120, "blackmarsh_opening"),
            TerritoryFact("prevalent_plant", "Salt-hardy willow, marsh sedge, and overgrown botanical rootstock thrive across the slopes.", 90, "blackmarsh_opening"),
            TerritoryFact("prevalent_beast", "Harbor gulls, marsh rats, and giant web-spinning spiders stalk the headland and outbuildings.", 180, "blackmarsh_opening"),
            TerritoryFact("prevalent_mineral", "Weathered coastal basalt, damp slate, and mortared limestone anchor the keep and vaults.", 60, "blackmarsh_opening"),
            TerritoryFact("portals", "No open planar portals stir within range of Castle Blackmarsh.", 200, "blackmarsh_opening"),
            TerritoryFact("powerful_creature", "Restless undead ward the undercastle vaults, though no CR 10+ planar power manifests nearby.", 240, "blackmarsh_opening"),
        ],
    ),
}

_UNDERGROUND_KEYWORDS: tuple[str, ...] = (
    "undercroft",
    "adit",
    "drift",
    "shaft",
    "cave",
    "cavern",
    "grotto",
    "tunnel",
    "mine",
    "sorting_floor",
    "dig_floor",
    "winch_head",
    "loc.m1",
    "loc.m2",
    "loc.m3",
    "loc.m4",
    "loc.m5",
    "loc.m6",
    "loc.m7",
)

_BUILT_KEYWORDS: tuple[str, ...] = (
    "tavern",
    "inn",
    "chapel",
    "temple",
    "smithy",
    "street",
    "village",
    "town",
    "castle",
    "market",
    "hall",
    "shed",
    "crypt",
    "dungeon",
    "millers_room",
    "grain_store",
    "loft",
    "room",
    "cellar",
    "keep",
)


@dataclass(frozen=True)
class CommuneWithNatureReport:
    caster_id: str
    region_id: str
    environment: str
    radius_feet: int
    ritual: bool
    elapsed_rounds: int
    facts: dict[str, list[str]]


def _caster_knows_spell(caster: Unit) -> bool:
    if COMMUNE_WITH_NATURE_ID in caster.granted_abilities:
        return True
    sel = caster.spell_selection
    return sel is not None and COMMUNE_WITH_NATURE_ID in (sel.prepared or [])


def can_cast_commune_with_nature_ritual(caster: Unit) -> bool:
    """Druid (Spellcasting Ritual Caster) and Ranger can cast prepared Ritual spells."""
    if not _caster_knows_spell(caster):
        return False
    return (caster.class_kit or "").strip().lower() in {"druid", "ranger"}


def _region_id_for(session: Any) -> str:
    ir = getattr(session, "ir", None)
    raw = str(
        getattr(getattr(ir, "adventure", None), "id", "")
        or getattr(ir, "id", "")
        or "drowned_mill"
    )
    if raw.startswith("adv."):
        raw = raw[4:]
    return raw or "drowned_mill"


def derive_environment_kind(session: Any) -> str:
    """Derive 'outdoor', 'natural_underground', or 'built' from real location/adventure IR data (SRD p. 117)."""
    explicit = getattr(session, "environment_kind", None)
    if isinstance(explicit, str) and explicit.strip():
        return explicit.strip().lower()

    loc_id = str(getattr(session, "location_id", "") or "")
    ir = getattr(session, "ir", None)
    loc = None
    if ir is not None and loc_id and hasattr(ir, "location"):
        try:
            loc = ir.location(loc_id)
        except Exception:
            loc = None

    if loc is not None:
        meta = getattr(loc, "metadata", None) or {}
        if isinstance(meta, dict):
            meta_env = str(meta.get("environment_kind") or meta.get("terrain_environment") or "").strip().lower()
            if meta_env in {"outdoor", "natural_underground", "built"}:
                return meta_env
        haystack = " ".join(
            [
                loc_id.lower(),
                str(getattr(loc, "name", "") or "").lower(),
            ]
        )
        if any(tok in haystack for tok in _UNDERGROUND_KEYWORDS):
            return "natural_underground"
        if any(tok in haystack for tok in _BUILT_KEYWORDS):
            return "built"
        return "outdoor"

    region_id = _region_id_for(session)
    return DEFAULT_REGION_FACTS.get(region_id, ("outdoor", []))[0]


def cast_commune_with_nature_in_world(
    caster: Unit,
    *,
    region_id: str,
    environment: str,
    choices: list[str] | tuple[str, ...],
    facts: list[TerritoryFact] | None = None,
    ritual: bool = False,
    slot_level: int | None = None,
    clock_advance_cb: Any = None,
) -> CommuneWithNatureReport:
    """Cast Commune with Nature (paid 1 min or Ritual 11 min), validating atomically before spend."""
    if caster.hp <= 0 or caster.dead:
        raise ValueError("A downed or dead character cannot cast Commune with Nature.")
    if not _caster_knows_spell(caster):
        raise ValueError(f"{caster.name} does not have Commune with Nature prepared.")
    radius = radius_for_environment(environment)
    validated_choices = validate_fact_choices(choices)

    if ritual:
        if not can_cast_commune_with_nature_ritual(caster):
            raise ValueError(f"{caster.name} cannot cast Commune with Nature as a Ritual.")
        elapsed = COMMUNE_WITH_NATURE_RITUAL_ROUNDS
    else:
        ranks = available_l4_l6_ranks(caster, 5)
        if not ranks:
            raise ValueError(f"{caster.name} has no level 5+ spell slot available.")
        chosen_rank = int(slot_level) if slot_level is not None else ranks[0]
        if chosen_rank < 5 or chosen_rank not in ranks:
            raise ValueError(f"Spell slot level {chosen_rank} is not available.")
        spend_l4_l6_slot(caster, chosen_rank)
        elapsed = COMMUNE_WITH_NATURE_PAID_ROUNDS

    if callable(clock_advance_cb):
        clock_advance_cb(elapsed)

    territory = facts if facts is not None else DEFAULT_REGION_FACTS.get(region_id, ("outdoor", []))[1]
    reported = filter_territory_facts(
        territory,
        choices=validated_choices,
        environment=environment,
        region_id=region_id,
    )
    return CommuneWithNatureReport(
        caster_id=caster.id,
        region_id=region_id,
        environment=environment.strip().lower(),
        radius_feet=radius,
        ritual=ritual,
        elapsed_rounds=elapsed,
        facts=reported,
    )


def utility_actions(session: Any, units: dict[str, Unit] | list[Unit]) -> list[WorldActionView]:
    """Auto-discovery exploration actions for WorldSession (open -> toggle up to 3 facts -> paid/ritual/cancel)."""
    actions: list[WorldActionView] = []
    iterable = units.values() if isinstance(units, dict) else units
    env = derive_environment_kind(session)
    eq = getattr(session, "equipment_state", None)
    pending = eq.get(_PENDING_KEY) if isinstance(eq, dict) else None

    for unit in iterable:
        if unit.hp <= 0 or unit.dead or not _caster_knows_spell(unit):
            continue
        has_paid = bool(available_l4_l6_ranks(unit, 5))
        has_ritual = can_cast_commune_with_nature_ritual(unit)
        if not has_paid and not has_ritual:
            continue

        is_open = isinstance(pending, dict) and pending.get("caster_id") == unit.id
        if is_open:
            selected = [str(c) for c in (pending.get("selected") or []) if c in COMMUNE_WITH_NATURE_FACT_CATEGORIES]
            actions.append(
                WorldActionView(
                    id=f"spell-w5:{COMMUNE_WITH_NATURE_ID}:{unit.id}:cancel",
                    label=f"{unit.name}: Cancel Commune with Nature",
                    verb="utility_spell",
                    enabled=True,
                )
            )
            for cat, cat_label in COMMUNE_WITH_NATURE_FACT_CATEGORIES.items():
                is_selected = cat in selected
                can_toggle = is_selected or len(selected) < COMMUNE_WITH_NATURE_MAX_CHOICES
                prefix = "Remove" if is_selected else "Choose"
                actions.append(
                    WorldActionView(
                        id=f"spell-w5:{COMMUNE_WITH_NATURE_ID}:{unit.id}:toggle:{cat}",
                        label=f"{unit.name}: {prefix} {cat_label} ({len(selected)}/{COMMUNE_WITH_NATURE_MAX_CHOICES})",
                        verb="utility_spell",
                        enabled=can_toggle,
                        reason=None if can_toggle else f"At most {COMMUNE_WITH_NATURE_MAX_CHOICES} facts may be chosen.",
                    )
                )
            ready = 1 <= len(selected) <= COMMUNE_WITH_NATURE_MAX_CHOICES and env != "built"
            cast_reason = None
            if env == "built":
                cast_reason = "Commune with Nature doesn't function where nature has been replaced by construction."
            elif not selected:
                cast_reason = "Select 1 to 3 territory facts first."
            if has_paid:
                actions.append(
                    WorldActionView(
                        id=f"spell-w5:{COMMUNE_WITH_NATURE_ID}:{unit.id}:cast:paid",
                        label=f"{unit.name}: Cast Commune with Nature (L5+ slot, 1 min, {len(selected)} facts)",
                        verb="utility_spell",
                        enabled=ready,
                        reason=cast_reason,
                    )
                )
            if has_ritual:
                actions.append(
                    WorldActionView(
                        id=f"spell-w5:{COMMUNE_WITH_NATURE_ID}:{unit.id}:cast:ritual",
                        label=f"{unit.name}: Cast Commune with Nature (Ritual, 11 min, {len(selected)} facts)",
                        verb="utility_spell",
                        enabled=ready,
                        reason=cast_reason,
                    )
                )
            continue

        env_ok = env != "built"
        env_reason = (
            None
            if env_ok
            else "Commune with Nature doesn't function where nature has been replaced by construction."
        )
        actions.append(
            WorldActionView(
                id=f"spell-w5:{COMMUNE_WITH_NATURE_ID}:{unit.id}:open",
                label=f"{unit.name}: Commune with Nature ({env.replace('_', ' ')})",
                verb="utility_spell",
                enabled=env_ok,
                reason=env_reason,
            )
        )
    return actions


def handle_action(
    session: Any,
    action_id: str,
    *,
    spell_id: str,
    caster: Unit | None,
    target: Unit | None = None,
    units: list[Unit] | None = None,
) -> bool:
    """Handle `spell-w5:commune_with_nature:<caster>:<open|toggle|cast|paid|ritual|cancel>[:<arg>]`."""
    del target, units
    if spell_id != COMMUNE_WITH_NATURE_ID or caster is None:
        return False
    parts = action_id.split(":")
    mode = parts[3] if len(parts) > 3 else "cancel"
    eq = getattr(session, "equipment_state", None)

    if mode == "open":
        if derive_environment_kind(session) == "built":
            radius_for_environment("built")  # raises SRD p. 117 error cleanly
        if isinstance(eq, dict):
            eq[_PENDING_KEY] = {"caster_id": caster.id, "selected": []}
        return True

    if mode == "cancel":
        if isinstance(eq, dict):
            eq.pop(_PENDING_KEY, None)
        return True

    if mode == "toggle" and len(parts) >= 5:
        cat = parts[4].strip().lower()
        if cat not in COMMUNE_WITH_NATURE_FACT_CATEGORIES:
            raise ValueError(f"Unknown Commune with Nature fact category: {cat}")
        if not isinstance(eq, dict):
            raise ValueError("World session does not support equipment_state.")
        pending = eq.setdefault(_PENDING_KEY, {"caster_id": caster.id, "selected": []})
        selected = list(pending.get("selected") or [])
        if cat in selected:
            selected.remove(cat)
        else:
            if len(selected) >= COMMUNE_WITH_NATURE_MAX_CHOICES:
                raise ValueError(f"Commune with Nature allows at most {COMMUNE_WITH_NATURE_MAX_CHOICES} fact choices.")
            selected.append(cat)
        pending["caster_id"] = caster.id
        pending["selected"] = selected
        return True

    if mode == "cast" and len(parts) >= 5:
        cast_mode = parts[4]
        pending = eq.get(_PENDING_KEY) if isinstance(eq, dict) else None
        raw_choices = list(pending.get("selected") or []) if isinstance(pending, dict) else []
        ritual = cast_mode == "ritual"
    elif mode in {"paid", "ritual"}:
        raw_choices = parts[4].split(",") if len(parts) > 4 and parts[4] else [
            "settlements",
            "bodies_of_water",
            "prevalent_plant",
        ]
        ritual = mode == "ritual"
    else:
        return False

    region_id = _region_id_for(session)
    env = derive_environment_kind(session)

    def _advance(rounds: int) -> None:
        if hasattr(session, "_elapse"):
            session._elapse(rounds)
        elif hasattr(session, "elapsed_rounds"):
            session.elapsed_rounds += rounds

    report = cast_commune_with_nature_in_world(
        caster,
        region_id=region_id,
        environment=env,
        choices=raw_choices,
        ritual=ritual,
        clock_advance_cb=_advance,
    )
    if isinstance(eq, dict):
        eq.pop(_PENDING_KEY, None)
    setattr(session, "last_commune_with_nature", report)
    if hasattr(session, "_note_learned"):
        lines = "; ".join(
            f"{COMMUNE_WITH_NATURE_FACT_CATEGORIES[k]}: {' '.join(v)}"
            for k, v in report.facts.items()
        )
        session._note_learned(f"{caster.name} communes with nature ({report.radius_feet} ft): {lines}")
    elif hasattr(session, "log") and isinstance(session.log, list):
        lines = "; ".join(
            f"{COMMUNE_WITH_NATURE_FACT_CATEGORIES[k]}: {' '.join(v)}"
            for k, v in report.facts.items()
        )
        session.log.append(f"{caster.name} communes with nature ({report.radius_feet} ft): {lines}")
    return True
