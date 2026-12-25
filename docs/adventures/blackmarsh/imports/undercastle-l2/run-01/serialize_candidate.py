"""BM21 run-01 serialization helper.

Builds the blackmarsh_undercastle_l2 v5 candidate as plain Python data and
writes it as YAML (UTF-8, LF). Standard library only; imports nothing from the
repository. Every value is authored from the fifteen-file generator packet.
"""

from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "candidate.yaml"

M = "src.bmu2.manuscript"  # docs/adventures/blackmarsh/UNDERCASTLE_L2.md
C = "src.bmu2.contracts"  # docs/adventures/blackmarsh/UNDERCASTLE_L2_CONTRACTS.md
T = "src.bmu2.catalog"  # content/text/blackmarsh_undercastle_l2.yaml


def ev(source: str, anchor: str, derivation: str = "extracted") -> dict:
    return {"source": source, "anchor": anchor, "derivation": derivation}


def t(text_id: str) -> dict:
    return {"text_id": text_id}


# ---------------------------------------------------------------- conditions
ALWAYS = {"op": "always"}
LIGHT = {"op": "carried_light", "minimum_rounds": 0}


def all_(*conds: dict) -> dict:
    return {"op": "all", "conditions": list(conds)}


def any_(*conds: dict) -> dict:
    return {"op": "any", "conditions": list(conds)}


def quest(qid: str, *states: str) -> dict:
    return {"op": "quest_status", "quest": qid, "states": list(states)}


def enc(eid: str, state: str) -> dict:
    return {"op": "encounter_status", "encounter": eid, "state": state}


def facts(ids: list[str], lo: int, hi: int) -> dict:
    return {"op": "facts", "facts": list(ids), "minimum": lo, "maximum": hi}


def source_state(sid: str, state: str) -> dict:
    return {"op": "source_state", "source": sid, "state": state}


def opened(cid: str, value: bool) -> dict:
    return {"op": "container_open", "container": cid, "value": value}


def taken(cid: str, value: bool) -> dict:
    return {"op": "container_taken", "container": cid, "value": value}


def found(tier: str, value: bool) -> dict:
    return {"op": "trap_found", "trap": TRAP, "tier": tier, "value": value}


def armed(value: bool) -> dict:
    return {"op": "trap_armed", "trap": TRAP, "value": value}


def trap_status(state: str) -> dict:
    return {"op": "trap_status", "trap": TRAP, "state": state}


def msg(text_id: str, when: dict | None = None) -> dict:
    return {"when": when if when is not None else ALWAYS, "text": t(text_id)}


def fixed(effects: list | None = None, messages: list | None = None) -> dict:
    return {
        "kind": "fixed",
        "result": {"effects": effects or [], "messages": messages or []},
    }


def transition(qid: str, frm: list[str], to: str) -> dict:
    return {"op": "transition_quest", "quest": qid, "from_states": frm, "to_state": to}


def claim(event: str, variant: str) -> dict:
    return {"op": "claim_reward", "event": event, "variant": variant}


# ---------------------------------------------------------------- identities
GATE = "loc.bmu.gate"
CHAPEL = "loc.bmu.chapel"
ILVAREN = "actor.bmu.ilvaren"
ADMITTED = "fact.bmu2.admitted"
SITE = "site.bmu2.lower"

DESCENT = "loc.bmu2.descent"
HALL = "loc.bmu2.hall"
ARCHIVE = "loc.bmu2.archive"
RING = "loc.bmu2.ring"
CISTERN = "loc.bmu2.cistern"
CASTELLAN = "loc.bmu2.castellan"
WORKROOM = "loc.bmu2.workroom"

E_HALL = "encounter.bmu2.hall"
E_CISTERN = "encounter.bmu2.cistern"
E_RING = "encounter.bmu2.ring"
E_CASTELLAN = "encounter.bmu2.castellan"

Q_CHART = "quest.bmu2.chart"
Q_LEDGER = "quest.bmu2.ledger"
Q_NOTES = "quest.bmu2.notes"

TRAP = "trap.bmu2.darts"
COFFER = "container.bmu2.coffer"
CHEST = "container.bmu2.chest"

S_LEDGER = "source.bmu2.ledger"
S_NOTES = "source.bmu2.notes"

OBS = [
    "observation.bmu2.descent",
    "observation.bmu2.hall",
    "observation.bmu2.archive",
    "observation.bmu2.ring",
    "observation.bmu2.cistern",
    "observation.bmu2.castellan",
    "observation.bmu2.workroom",
]

ADMITTED_C = {"op": "campaign_fact", "fact": ADMITTED, "value": True}

MINUTE = 10  # rounds; the schema counts 600 rounds per hour
TEN_MINUTES = 100

# ---------------------------------------------------------------- document
doc: dict = {
    "format": "adventure-candidate",
    "schema_version": 5,
    "profile": "authored-district-v5",
    "id": "blackmarsh_undercastle_l2",
    "campaign": "blackmarsh",
    "package_version": 1,
    "title": t("bmu2.name.lower_site"),
    "text_catalog": "blackmarsh_undercastle_l2",
    "rules_pdf": "rules/SRD_CC_v5.2.pdf",
    "sources": [
        {
            "id": M,
            "path": "docs/adventures/blackmarsh/UNDERCASTLE_L2.md",
            "sha256_lf": "dcbe730f8db38fe702c2890939d470668416dc76fc0877062bddb07be3956640",
        },
        {
            "id": C,
            "path": "docs/adventures/blackmarsh/UNDERCASTLE_L2_CONTRACTS.md",
            "sha256_lf": "60a33563813fb1320105bae40efdd37d6819849a1b9ea201f7a73621e2400857",
        },
        {
            "id": T,
            "path": "content/text/blackmarsh_undercastle_l2.yaml",
            "sha256_lf": "f2292306c70bc3ba17670f89f86e6f42297bf8403963a53bab8e43c8a822cc8d",
        },
    ],
    "entry": GATE,
    "party_size": 4,
    "entry_level": 3,
    "reward_review": (
        "Contracts, Reward and progression review. Intended quartet enters at 1,025 XP "
        "each (or 1,000). Combat XP by SRD 5.2 Monsters -> Experience Points: hall 500 "
        "(6 Skeletons, 4 Zombies), cistern 700 (3 Ghouls, 2 Zombies), binding room 600 "
        "(3 Specters), castellan 1,300 (Wight, 2 Ghouls, 4 Zombies), one event each, "
        "claimed once on combat resolution; leaving the specters bound earns nothing. "
        "Authored chart rewards: full 120 gp and 2,700 party XP, partial 40 gp and 800 "
        "party XP, abandon nothing. Each writing: 40 gp and 600 party XP on delivery. "
        "Full route with both writings: 7,000 party XP (+1,750 each, 1,025 -> 2,775, "
        "level 4 by normal advancement) and +450 gp (120 + 80 + 90 + 160). Coffer: 90 gp "
        "and one Potion of Healing; chest: 160 gp and two Potions of Healing. Recoverable "
        "gear: skeleton shortbow and shortsword, wight studded leather (sale values come "
        "from the engine's SRD table, not this package). Poisoned Darts give no XP. "
        "Combat 3,100 (44%) / chart and writings 3,900 (56%). Encounter difficulty for a "
        "level-3 party of four: hall below Low, cistern Low, binding room Low with lasting "
        "Hit Point maximum loss, castellan between Moderate and High; a party with a "
        "hero below level 3 is warned at acceptance, not refused."
    ),
}

# ---------------------------------------------------------------- extends
doc["extends"] = [
    {
        "package": "blackmarsh_undercastle",
        "package_version": 3,
        "sites": ["site.bm.undercastle"],
        "locations": [
            {"id": GATE, "site": "site.bm.castle", "name": t("bmu.name.gate")},
            {"id": CHAPEL, "site": "site.bm.undercastle", "name": t("bmu.name.chapel")},
        ],
        "actors": [{"id": ILVAREN, "location": GATE}],
        "quests": [{"id": "quest.bmu.chart", "states": ["full", "partial"]}],
        "facts": ["observation.bmu.chapel"],
        "campaign_facts": [],
    }
]

doc["campaign_facts"] = [
    {
        "id": ADMITTED,
        "type": "boolean",
        "evidence": [
            ev(C, "Identity and ownership: Facts (campaign-owned, typed, never set by prose): fact.bmu2.admitted"),
            ev(M, "§1 The warden's second commission: accepting sets fact.bmu2.admitted"),
        ],
    }
]

# ---------------------------------------------------------------- assets / sites
doc["assets"] = [
    {
        "id": "asset.bmu2.lower_map",
        "evidence": [
            ev(C, "Location graph, Map disclosure: the public lower-works map shows the broken stair only; rooms appear only when entered", "adapted"),
        ],
        "role": "site_map",
        "status": "pending_visual_review",
        "subjects": [SITE],
        "visibility": "revealed_interior",
    }
]

doc["sites"] = [
    {
        "id": SITE,
        "evidence": [
            ev(C, "Identity and ownership: Site new site.bmu2.lower (\"The lower works\", establishment blackmarsh.town.01, within locale 0913), below site.bm.undercastle"),
            ev(T, "bmu2.name.lower_site"),
        ],
        "name": t("bmu2.name.lower_site"),
        "source_key": "blackmarsh.town.01",
        "map_asset": "asset.bmu2.lower_map",
    }
]

# ---------------------------------------------------------------- locations
DARK_RULE = "Location graph, Map disclosure: darkness hides room pictures without carried light"
GUARD_RULE = "Location graph, Map disclosure: encounter rooms show their guarded or cleared description whatever the light"


def loc(lid, name, lighting, description, evidence, rest=None, known=False):
    entry = {
        "id": lid,
        "evidence": evidence,
        "site": SITE,
        "name": t(name),
        "description": description,
        "lighting": lighting,
        "map_layer": "interior",
        "initially_known": known,
    }
    if rest is not None:
        entry["rest"] = rest
    return entry


doc["locations"] = [
    loc(
        DESCENT,
        "bmu2.name.descent",
        "dim",
        {"fallback": t("bmu2.descent.description")},
        [
            ev(C, "Location graph: loc.bmu.chapel -> loc.bmu2.descent, lower works, dim (sentries' hooded lamp)"),
            ev(M, "§2 The broken stair: dim, charted at once without the party's own light; no rest"),
            ev(C, "Location graph, Map disclosure: the public lower-works map shows the broken stair only", "adapted"),
        ],
        known=True,
    ),
    loc(
        HALL,
        "bmu2.name.hall",
        "dark",
        {
            "fallback": t("bmu2.hall.cleared"),
            "variants": [{"when": enc(E_HALL, "unresolved"), "text": t("bmu2.hall.guarded")}],
        },
        [
            ev(C, "Location graph: loc.bmu2.descent -> loc.bmu2.hall, lower works, dark"),
            ev(M, "§3 The hall of oaths"),
            ev(C, GUARD_RULE),
            ev(C, "Rest: loc.bmu2.hall Short Rest only, and only while encounter.bmu2.hall is resolved; no Long Rest"),
        ],
        rest={
            "profile": "existing_srd52_hub_rest",
            "short_rest": True,
            "long_rest_gp": None,
            "requires": enc(E_HALL, "combat"),
        },
    ),
    loc(
        ARCHIVE,
        "bmu2.name.archive",
        "dark",
        {
            "fallback": t("bmu2.archive.dark"),
            "variants": [{"when": LIGHT, "text": t("bmu2.archive.lit")}],
        },
        [
            ev(C, "Location graph: loc.bmu2.hall -> loc.bmu2.archive, lower works, dark"),
            ev(M, "§4 The archive and the dart passage: the archive is dark, a dead end"),
            ev(C, DARK_RULE),
        ],
    ),
    loc(
        RING,
        "bmu2.name.ring",
        "dark",
        {
            "fallback": t("bmu2.ring.dark"),
            "variants": [
                {"when": all_(LIGHT, enc(E_RING, "unresolved")), "text": t("bmu2.ring.bound")},
                {"when": LIGHT, "text": t("bmu2.ring.cleared")},
            ],
        },
        [
            ev(C, "Location graph: loc.bmu2.hall -> loc.bmu2.ring, lower works, dark"),
            ev(M, "§5 The binding room: a dead end off the hall, and dark"),
            ev(C, "Location graph, Map disclosure: the archive, binding room and workroom show their contents only with light"),
            ev(T, "bmu2.ring.dark context: binding room without active carried light, whatever the encounter state"),
        ],
    ),
    loc(
        CISTERN,
        "bmu2.name.cistern",
        "dark",
        {
            "fallback": t("bmu2.cistern.cleared"),
            "variants": [{"when": enc(E_CISTERN, "unresolved"), "text": t("bmu2.cistern.guarded")}],
        },
        [
            ev(C, "Location graph: loc.bmu2.hall -> loc.bmu2.cistern, lower works, dark"),
            ev(M, "§6 The cistern: dark; the water is scenery only"),
            ev(C, GUARD_RULE),
        ],
    ),
    loc(
        CASTELLAN,
        "bmu2.name.castellan",
        "dark",
        {
            "fallback": t("bmu2.castellan.cleared"),
            "variants": [{"when": enc(E_CASTELLAN, "unresolved"), "text": t("bmu2.castellan.guarded")}],
        },
        [
            ev(C, "Location graph: loc.bmu2.cistern -> loc.bmu2.castellan, lower works, dark"),
            ev(M, "§7 The castellan's hall: dark"),
            ev(C, GUARD_RULE),
        ],
    ),
    loc(
        WORKROOM,
        "bmu2.name.workroom",
        "dark",
        {
            "fallback": t("bmu2.workroom.dark"),
            "variants": [{"when": LIGHT, "text": t("bmu2.workroom.lit")}],
        },
        [
            ev(C, "Location graph: loc.bmu2.castellan -> loc.bmu2.workroom, lower works, dark; the workroom's blocked stair cannot be entered"),
            ev(M, "§8 The workroom: dark, behind the castellan's hall; the rubble cannot be cleared in this chapter"),
            ev(C, DARK_RULE),
        ],
    ),
]

doc["imported_descriptions"] = [
    {
        "id": "description.bmu2.chapel_unsealed",
        "evidence": [
            ev(C, "Cross-package extensions: imported description variant, loc.bmu.chapel, while fact.bmu2.admitted holds the description is bmu2.chapel.unsealed"),
            ev(M, "§1 After admission the chapel shows its broken seal and the elven sentries"),
            ev(T, "bmu2.chapel.unsealed context: chapel while fact.bmu2.admitted holds, on every visit"),
        ],
        "location": CHAPEL,
        "variants": [{"when": ADMITTED_C, "text": t("bmu2.chapel.unsealed")}],
    }
]

# ---------------------------------------------------------------- routes


def route(rid, start, end, kind, out_label, ret_label, requires, evidence):
    return {
        "id": rid,
        "evidence": evidence,
        "start": start,
        "end": end,
        "outbound_label": t(out_label),
        "return_label": t(ret_label),
        "kind": kind,
        "duration_rounds": MINUTE,
        "requires": requires,
        "bidirectional": True,
    }


EDGE = "Location graph: every edge is bidirectional and costs one minute in either direction"

doc["routes"] = [
    route(
        "route.bmu2.chapel_descent", CHAPEL, DESCENT, "passage",
        "bmu2.name.descent", "bmu.name.chapel", ADMITTED_C,
        [
            ev(C, "Cross-package extensions: Route endpoint loc.bmu.chapel, route route.bmu2.chapel_descent to loc.bmu2.descent, requirement fact.bmu2.admitted"),
            ev(C, EDGE),
            ev(T, "bmu2.name.descent context: also the chapel exit label"),
        ],
    ),
    route(
        "route.bmu2.descent_hall", DESCENT, HALL, "local",
        "bmu2.name.hall", "bmu2.name.descent", ALWAYS,
        [ev(C, "Location graph: loc.bmu2.descent -> loc.bmu2.hall, requirement none"), ev(C, EDGE)],
    ),
    route(
        "route.bmu2.hall_archive", HALL, ARCHIVE, "local",
        "bmu2.name.archive", "bmu2.name.hall", enc(E_HALL, "combat"),
        [
            ev(C, "Location graph: loc.bmu2.hall -> loc.bmu2.archive, hall encounter resolved; crossing fires the darts while armed"),
            ev(C, EDGE),
        ],
    ),
    route(
        "route.bmu2.hall_ring", HALL, RING, "local",
        "bmu2.name.ring", "bmu2.name.hall", enc(E_HALL, "combat"),
        [ev(C, "Location graph: loc.bmu2.hall -> loc.bmu2.ring, hall encounter resolved"), ev(C, EDGE)],
    ),
    route(
        "route.bmu2.hall_cistern", HALL, CISTERN, "local",
        "bmu2.name.cistern", "bmu2.name.hall", enc(E_HALL, "combat"),
        [ev(C, "Location graph: loc.bmu2.hall -> loc.bmu2.cistern, hall encounter resolved"), ev(C, EDGE)],
    ),
    route(
        "route.bmu2.cistern_castellan", CISTERN, CASTELLAN, "local",
        "bmu2.name.castellan", "bmu2.name.cistern", enc(E_CISTERN, "combat"),
        [ev(C, "Location graph: loc.bmu2.cistern -> loc.bmu2.castellan, cistern encounter resolved"), ev(C, EDGE)],
    ),
    route(
        "route.bmu2.castellan_workroom", CASTELLAN, WORKROOM, "local",
        "bmu2.name.workroom", "bmu2.name.castellan", enc(E_CASTELLAN, "combat"),
        [ev(C, "Location graph: loc.bmu2.castellan -> loc.bmu2.workroom, castellan encounter resolved"), ev(C, EDGE)],
    ),
]

# ---------------------------------------------------------------- actors
ACTOR_ASSIGN = "Encounters and exact rules: Actor assignment"
actors = [
    {
        "id": "actor.bmu2.thale",
        "evidence": [
            ev(C, "Identity and ownership: actor.bmu2.thale (Castellan Voryn Thale, Wight, speaking)"),
            ev(M, "§7 The castellan's hall"),
            ev(T, "bmu2.name.thale; speaker profile actor.bmu2.thale"),
        ],
        "location": CASTELLAN,
        "name": t("bmu2.name.thale"),
    }
]
for i in range(1, 7):
    actors.append({
        "id": f"actor.bmu2.skeleton_{i}",
        "evidence": [ev(C, f"Identity and ownership: actor.bmu2.skeleton_1-_6; {ACTOR_ASSIGN}: hall skeletons _1-_6")],
        "location": HALL,
    })
for i in range(1, 11):
    where = HALL if i <= 4 else CISTERN if i <= 6 else CASTELLAN
    group = "hall zombies _1-_4" if i <= 4 else "cistern zombies _5-_6" if i <= 6 else "castellan zombies _7-_10"
    actors.append({
        "id": f"actor.bmu2.zombie_{i}",
        "evidence": [ev(C, f"Identity and ownership: actor.bmu2.zombie_1-_10; {ACTOR_ASSIGN}: {group}")],
        "location": where,
    })
for i in range(1, 6):
    where = CISTERN if i <= 3 else CASTELLAN
    group = "cistern ghouls _1-_3" if i <= 3 else "castellan ghouls _4-_5"
    actors.append({
        "id": f"actor.bmu2.ghoul_{i}",
        "evidence": [ev(C, f"Identity and ownership: actor.bmu2.ghoul_1-_5; {ACTOR_ASSIGN}: {group}")],
        "location": where,
    })
for i in range(1, 4):
    actors.append({
        "id": f"actor.bmu2.specter_{i}",
        "evidence": [ev(C, f"Identity and ownership: actor.bmu2.specter_1-_3; {ACTOR_ASSIGN}: ring specters _1-_3")],
        "location": RING,
    })
doc["actors"] = actors

# ---------------------------------------------------------------- facts / flags
OBS_ROOM = {
    "observation.bmu2.descent": "descent",
    "observation.bmu2.hall": "hall",
    "observation.bmu2.archive": "archive",
    "observation.bmu2.ring": "ring",
    "observation.bmu2.cistern": "cistern",
    "observation.bmu2.castellan": "castellan",
    "observation.bmu2.workroom": "workroom",
}
doc["facts"] = [
    {
        "id": oid,
        "evidence": [
            ev(C, f"Quest and fact transitions: Observations: {oid}"),
            ev(T, f"bmu2.observation.{room}"),
        ],
        "text": t(f"bmu2.observation.{room}"),
    }
    for oid, room in OBS_ROOM.items()
]

doc["flags"] = [
    {
        "id": "flag.bmu2.thale_challenged",
        "evidence": [
            ev(C, "Scene and text selection: Castellan's hall, bmu2.castellan.guarded + bmu2.thale.challenge on the first arrival only (greeting)", "adapted"),
            ev(M, "§7 On the party's first arrival, and only then, the castellan speaks"),
        ],
        "initial": False,
    }
]

# ---------------------------------------------------------------- items / sources
doc["items"] = [
    {
        "id": "item.bmu2.ledger",
        "evidence": [
            ev(C, "Documents for the warden: item.bmu2.ledger \"Ciphered ledger\", archive reading stand, 2 lb; quest-only, unreadable, not for sale"),
            ev(M, "§4 Ledger: item.bmu2.ledger (2 lb, quest-only, no sale)"),
        ],
        "name": t("bmu2.name.ledger"),
        "weight_lb": 2,
        "kind": "quest_bundle",
        "sale_value_gp": 0,
    },
    {
        "id": "item.bmu2.notes",
        "evidence": [
            ev(C, "Documents for the warden: item.bmu2.notes \"Binding notes\", inside the ring, binding room, 1 lb; quest-only, unreadable, not for sale"),
            ev(M, "§5 Binding notes: item.bmu2.notes (1 lb, quest-only, no sale)"),
        ],
        "name": t("bmu2.name.notes"),
        "weight_lb": 1,
        "kind": "quest_bundle",
        "sale_value_gp": 0,
    },
]

doc["item_sources"] = [
    {
        "id": S_LEDGER,
        "evidence": [
            ev(C, "Documents for the warden: ledger visible from the first lit visit; darkness hides the source listing"),
            ev(M, "§4 Ledger can be picked up once visible"),
        ],
        "location": ARCHIVE,
        "item": "item.bmu2.ledger",
        "visible_when": LIGHT,
        "initially_revealed": True,
        "quantity": 1,
        "transferable": True,
        "leave_policy": "return_to_source",
    },
    {
        "id": S_NOTES,
        "evidence": [
            ev(C, "Documents for the warden: notes visible from the first lit visit; darkness hides the source listing"),
            ev(T, "bmu2.notes.found context: binding room with light while the notes are in the ring, before or after the fight"),
        ],
        "location": RING,
        "item": "item.bmu2.notes",
        "visible_when": LIGHT,
        "initially_revealed": True,
        "quantity": 1,
        "transferable": True,
        "leave_policy": "return_to_source",
    },
]

# ---------------------------------------------------------------- quests
doc["quests"] = [
    {
        "id": Q_CHART,
        "evidence": [
            ev(C, "Quest and fact transitions: chart status is one of unavailable, offered, active, full, partial, abandoned; terminal chart states never re-open"),
            ev(M, "§1 The warden's second commission; §9 Report, rest and return"),
        ],
        "title": t("bmu2.quest.chart"),
        "objective": t("bmu2.objective.chart"),
        "giver": ILVAREN,
        "states": ["unavailable", "offered", "active", "full", "partial", "abandoned"],
        "initial": "unavailable",
        "terminal": ["full", "partial", "abandoned"],
        "required_success": ["full", "partial"],
    },
    {
        "id": Q_LEDGER,
        "evidence": [
            ev(C, "Quest and fact transitions: ledger status is one of unavailable, active, delivered; active on the first pickup of its item"),
            ev(M, "§4 Picking it up starts the ledger request; delivering it to the warden settles it"),
        ],
        "title": t("bmu2.quest.ledger"),
        "objective": t("bmu2.objective.ledger"),
        "giver": ILVAREN,
        "states": ["unavailable", "active", "delivered"],
        "initial": "unavailable",
        "terminal": ["delivered"],
        "required_success": ["delivered"],
    },
    {
        "id": Q_NOTES,
        "evidence": [
            ev(C, "Quest and fact transitions: notes status is one of unavailable, active, delivered; active on the first pickup of its item"),
            ev(M, "§5 Picking them up starts the notes request"),
        ],
        "title": t("bmu2.quest.notes"),
        "objective": t("bmu2.objective.notes"),
        "giver": ILVAREN,
        "states": ["unavailable", "active", "delivered"],
        "initial": "unavailable",
        "terminal": ["delivered"],
        "required_success": ["delivered"],
    },
]

# ---------------------------------------------------------------- rewards
XP_RULE = "Encounters and exact rules: each encounter has one reward event claimed once on resolution; no peaceful or departed resolution"
doc["rewards"] = [
    {
        "id": "reward.bmu2.hall",
        "evidence": [ev(C, "Encounters and exact rules: encounter.bmu2.hall SRD XP 6x50 + 4x50 = 500"), ev(C, XP_RULE)],
        "variants": [{"id": "combat", "gp": 0, "party_xp": 500}],
    },
    {
        "id": "reward.bmu2.cistern",
        "evidence": [ev(C, "Encounters and exact rules: encounter.bmu2.cistern SRD XP 3x200 + 2x50 = 700"), ev(C, XP_RULE)],
        "variants": [{"id": "combat", "gp": 0, "party_xp": 700}],
    },
    {
        "id": "reward.bmu2.ring",
        "evidence": [ev(C, "Encounters and exact rules: encounter.bmu2.ring SRD XP 3x200 = 600"), ev(C, XP_RULE)],
        "variants": [{"id": "combat", "gp": 0, "party_xp": 600}],
    },
    {
        "id": "reward.bmu2.castellan",
        "evidence": [ev(C, "Encounters and exact rules: encounter.bmu2.castellan SRD XP 700 + 2x200 + 4x50 = 1,300"), ev(C, XP_RULE)],
        "variants": [{"id": "combat", "gp": 0, "party_xp": 1300}],
    },
    {
        "id": "reward.bmu2.chart",
        "evidence": [
            ev(C, "Quest and fact transitions: full report 120 gp, claim reward.bmu2.chart with 2,700 party XP; partial report 40 gp, same event with 800 party XP"),
            ev(M, "§9 With all seven, the full report: 120 gp. With one to six, a partial report: 40 gp"),
        ],
        "quest": Q_CHART,
        "variants": [
            {"id": "full", "gp": 120, "party_xp": 2700, "quest_status": "full"},
            {"id": "partial", "gp": 40, "party_xp": 800, "quest_status": "partial"},
        ],
    },
    {
        "id": "reward.bmu2.ledger",
        "evidence": [ev(C, "Quest and fact transitions: deliver ledger, remove that item; delivered; 40 gp; claim reward.bmu2.ledger with 600 party XP")],
        "quest": Q_LEDGER,
        "consumes_source": S_LEDGER,
        "variants": [{"id": "delivered", "gp": 40, "party_xp": 600, "quest_status": "delivered"}],
    },
    {
        "id": "reward.bmu2.notes",
        "evidence": [ev(C, "Quest and fact transitions: deliver notes, remove that item; delivered; 40 gp; claim reward.bmu2.notes with 600 party XP")],
        "quest": Q_NOTES,
        "consumes_source": S_NOTES,
        "variants": [{"id": "delivered", "gp": 40, "party_xp": 600, "quest_status": "delivered"}],
    },
]

# ---------------------------------------------------------------- encounters
SKELETON_GEAR = ["shortbow", "shortsword"]


def combatant(actor, ref, x, y, gear=None):
    return {
        "actor": actor,
        "creature": {"kind": "srd", "srd_ref": ref},
        "x": x,
        "y": y,
        "facing": "S",
        "recoverable_gear": list(gear or []),
    }


def encounter(eid, where, combatants, reward, evidence, noise=None):
    e = {
        "id": eid,
        "evidence": evidence,
        "location": where,
        "width": 15,
        "height": 15,
        "deployment": "attacking",
        "approach": "S",
        "combatants": combatants,
        "trigger": "explicit_confirmed_action",
        "salvage": "dead_actors_declared_gear_only",
        "reward_event": reward,
        "reward_variant": "combat",
        "recovery": "explicit_precombat_campaign_and_party_checkpoint",
    }
    if noise:
        e["noise_locations"] = noise
    return e


ENC_COMMON = "Encounters and exact rules: normal four-hero deployment on a 15x15 walkable grid, encounter=attacking, approach=S; no encounter starts on arrival; each needs a confirmed attack"
GEAR_RULE = "Encounters and exact rules, Recoverable gear (dead actors only): skeleton [shortbow, shortsword]; wight [studded_leather]; zombies, ghouls and specters carry nothing"

doc["encounters"] = [
    encounter(
        E_HALL, HALL,
        [
            combatant("actor.bmu2.skeleton_1", "Skeleton", 3, 3, SKELETON_GEAR),
            combatant("actor.bmu2.skeleton_2", "Skeleton", 5, 3, SKELETON_GEAR),
            combatant("actor.bmu2.skeleton_3", "Skeleton", 7, 3, SKELETON_GEAR),
            combatant("actor.bmu2.skeleton_4", "Skeleton", 9, 3, SKELETON_GEAR),
            combatant("actor.bmu2.skeleton_5", "Skeleton", 11, 3, SKELETON_GEAR),
            combatant("actor.bmu2.skeleton_6", "Skeleton", 7, 1, SKELETON_GEAR),
            combatant("actor.bmu2.zombie_1", "Zombie", 4, 6),
            combatant("actor.bmu2.zombie_2", "Zombie", 6, 6),
            combatant("actor.bmu2.zombie_3", "Zombie", 8, 6),
            combatant("actor.bmu2.zombie_4", "Zombie", 10, 6),
        ],
        "reward.bmu2.hall",
        [
            ev(C, "Encounters and exact rules: encounter.bmu2.hall, Skeletons at (3,3), (5,3), (7,3), (9,3), (11,3), (7,1); Zombies at (4,6), (6,6), (8,6), (10,6), all facing south"),
            ev(C, ENC_COMMON),
            ev(C, GEAR_RULE),
            ev(M, "§3 This fight is the only way deeper into the level"),
        ],
    ),
    encounter(
        E_CISTERN, CISTERN,
        [
            combatant("actor.bmu2.ghoul_1", "Ghoul", 4, 4),
            combatant("actor.bmu2.ghoul_2", "Ghoul", 7, 3),
            combatant("actor.bmu2.ghoul_3", "Ghoul", 10, 4),
            combatant("actor.bmu2.zombie_5", "Zombie", 5, 6),
            combatant("actor.bmu2.zombie_6", "Zombie", 9, 6),
        ],
        "reward.bmu2.cistern",
        [
            ev(C, "Encounters and exact rules: encounter.bmu2.cistern, Ghouls at (4,4), (7,3), (10,4); Zombies at (5,6), (9,6), all facing south"),
            ev(C, ENC_COMMON),
            ev(C, GEAR_RULE),
            ev(C, "Containers: forcing the coffer starts encounter.bmu2.cistern in the archive (noise_locations includes loc.bmu2.archive) with the same actors and deployment"),
        ],
        noise=[ARCHIVE],
    ),
    encounter(
        E_RING, RING,
        [
            combatant("actor.bmu2.specter_1", "Specter", 6, 5),
            combatant("actor.bmu2.specter_2", "Specter", 8, 5),
            combatant("actor.bmu2.specter_3", "Specter", 7, 3),
        ],
        "reward.bmu2.ring",
        [
            ev(C, "Encounters and exact rules: encounter.bmu2.ring, Specters at (6,5), (8,5), (7,3), all facing south"),
            ev(C, ENC_COMMON),
            ev(C, GEAR_RULE),
            ev(C, "Encounters and exact rules, Stat fidelity: Specter (CR 1, 200 XP), exact SRD 5.2 stat block"),
        ],
    ),
    encounter(
        E_CASTELLAN, CASTELLAN,
        [
            combatant("actor.bmu2.thale", "Wight", 7, 2, ["studded_leather"]),
            combatant("actor.bmu2.ghoul_4", "Ghoul", 5, 4),
            combatant("actor.bmu2.ghoul_5", "Ghoul", 9, 4),
            combatant("actor.bmu2.zombie_7", "Zombie", 4, 6),
            combatant("actor.bmu2.zombie_8", "Zombie", 6, 6),
            combatant("actor.bmu2.zombie_9", "Zombie", 8, 6),
            combatant("actor.bmu2.zombie_10", "Zombie", 10, 6),
        ],
        "reward.bmu2.castellan",
        [
            ev(C, "Encounters and exact rules: encounter.bmu2.castellan, Castellan Voryn Thale (Wight) at (7,2); Ghouls at (5,4), (9,4); Zombies at (4,6), (6,6), (8,6), (10,6), all facing south"),
            ev(C, ENC_COMMON),
            ev(C, GEAR_RULE),
            ev(C, "Encounters and exact rules, Stat fidelity: Wight (CR 3, 700 XP), exact SRD 5.2 stat block, Gear Studded Leather Armor"),
        ],
    ),
]

# ---------------------------------------------------------------- trap
doc["traps"] = [
    {
        "id": TRAP,
        "evidence": [
            ev(C, "The dart passage: trap.bmu2.darts, SRD 5.2 Gameplay Toolbox -> Traps -> Poisoned Darts (deadly trap, levels 1-4), on the hall <-> archive route, triggers on each crossing in either direction while armed; access route_ends"),
            ev(M, "§4 The archive and the dart passage"),
            ev(T, "bmu2.name.darts; bmu2.darts.fire; bmu2.darts.empty; bmu2.warning.darts_cross"),
        ],
        "name": t("bmu2.name.darts"),
        "srd_trap": "Poisoned Darts",
        "location": HALL,
        "access": "route_ends",
        "trigger": {"kind": "route", "route": "route.bmu2.hall_archive"},
        "targets": "all_living_heroes",
        "save": {"ability": "dexterity", "dc": 13},
        "damage": {
            "count": {"dice": 1, "die": 3},
            "dice": 1,
            "die": 6,
            "damage_type": "poison",
        },
        "on_success": "no_damage",
        "condition": None,
        "reset": "rearm_until",
        "max_triggers": 3,
        "exhausted_message": t("bmu2.darts.empty"),
        "discovery": {
            "skill": "perception",
            "policy": "each_eligible_living_hero_best_total_repeatable",
            "requires_light": True,
            "tiers": [
                {"id": "holes", "minimum_total": 15},
                {"id": "plate", "minimum_total": 15},
            ],
        },
        "disarm": [
            {
                "id": "wedge",
                "method": "consume_item",
                "requires_tier": "plate",
                "item": "iron_spikes",
                "quantity": 1,
            },
            {
                "id": "plug",
                "method": "no_item",
                "requires_tier": "holes",
            },
        ],
        "trigger_message": t("bmu2.darts.fire"),
        "warning": {"tier": "plate", "text": t("bmu2.warning.darts_cross")},
        "adaptation": (
            "Exploration adaptation of SRD 5.2 Poisoned Darts (contracts, The dart passage). "
            "The pressure plate sits on the hall-archive route: the whole party crosses together, "
            "in the darts' path, as one activation in either direction, and every living hero "
            "crossing makes the DC 13 Dexterity save. The dart count (1d3) and each dart's 1d6 "
            "Poison damage are rolled once per firing and applied to every hero who fails; a "
            "success takes no damage and no condition applies. The trap resets after each firing "
            "until it has fired three times (persistent firing count), then it is inert. The SRD's "
            "two separate DC 15 Search actions (walls, then floor) are merged into one repeatable "
            "1-minute Wisdom (Perception) search by every eligible living hero with light, best "
            "total kept, that finds the holes and the plate together because the DCs are equal. "
            "Wedging the plate takes 1 minute and one carried iron spike; plugging the holes takes "
            "an authored 10 minutes with no roll and no item. Search and both disarms are offered "
            "at both route ends (route_ends) because the archive is a dead end. The crossing warning "
            "and confirmation apply only while the plate is found and the trap is armed."
        ),
    }
]

# ---------------------------------------------------------------- containers
FORCE_ADAPT = (
    "Forcing is an exploration abstraction of SRD 5.2 Rules Glossary -> Breaking Objects, as on "
    "level one: 10 minutes, no roll, any living party."
)
doc["containers"] = [
    {
        "id": COFFER,
        "evidence": [
            ev(C, "Containers: container.bmu2.coffer, archive; iron; SRD Lock (Thieves' Tools, DC 15 Dexterity (Sleight of Hand)); no trap; needs light; contents 90 gp and one potion_of_healing taken by the ordinary collect intent"),
            ev(M, "§4 Coffer: iron, ordinary lock, no trap; force noise brings the cistern's occupants"),
            ev(T, "bmu2.name.coffer; bmu2.warning.force_coffer"),
        ],
        "location": ARCHIVE,
        "name": t("bmu2.name.coffer"),
        "lock": {"tool": "thieves_tools", "ability": "dexterity", "skill": "sleight_of_hand", "dc": 15},
        "requires_light": True,
        "trap": None,
        "force": {
            "method": "no_roll",
            "adaptation": FORCE_ADAPT,
            "noise": {"encounter": E_CISTERN, "warning": t("bmu2.warning.force_coffer")},
        },
        "contents": {"gp": 90, "items": ["potion_of_healing"]},
        "contents_policy": "take_action",
    },
    {
        "id": CHEST,
        "evidence": [
            ev(C, "Containers: container.bmu2.chest, workroom; iron-bound; SRD Lock as above; no trap; needs light; force 10 minutes, no roll, no noise consequence; contents 160 gp and two potion_of_healing"),
            ev(M, "§8 Chest"),
            ev(T, "bmu2.name.chest"),
        ],
        "location": WORKROOM,
        "name": t("bmu2.name.chest"),
        "lock": {"tool": "thieves_tools", "ability": "dexterity", "skill": "sleight_of_hand", "dc": 15},
        "requires_light": True,
        "trap": None,
        "force": {"method": "no_roll", "adaptation": FORCE_ADAPT, "noise": None},
        "contents": {"gp": 160, "items": ["potion_of_healing", "potion_of_healing"]},
        "contents_policy": "take_action",
    },
]

# ---------------------------------------------------------------- actions
actions: list[dict] = []


def action(aid, where, label, requires, duration, resolution, evidence, **extra):
    a = {
        "id": aid,
        "evidence": evidence,
        "location": where,
        "label": t(label),
        "requires": requires,
        "duration_rounds": duration,
        "resolution": resolution,
    }
    a.update(extra)
    actions.append(a)
    return aid


def nav_dismiss(aid, where, label, requires, evidence):
    return action(aid, where, label, requires, 0, fixed(), evidence, navigation={"kind": "dismiss"})


# --- gate (imported location; speaker the imported warden)
OFFER_COND = all_(
    quest("quest.bmu.chart", "full", "partial"),
    facts(["observation.bmu.chapel"], 1, 1),
    quest(Q_CHART, "unavailable"),
)

action(
    "action.bmu2.ask_seal", GATE, "bmu2.choice.ask_seal", OFFER_COND, 0,
    fixed([transition(Q_CHART, ["unavailable"], "offered")], [msg("bmu2.ilvaren.offer")]),
    [
        ev(C, "Quest and fact transitions: ask about the seal, at gate; quest.bmu.chart full or partial; observation.bmu.chapel charted; chart unavailable -> chart offered; dialogue bmu2.ilvaren.offer; time 0"),
        ev(C, "Cross-package extensions: quest status read quest.bmu.chart; observation read observation.bmu.chapel"),
    ],
    speaker=ILVAREN,
)
action(
    "action.bmu2.accept", GATE, "bmu2.choice.accept_commission", quest(Q_CHART, "offered"), 0,
    fixed(
        [transition(Q_CHART, ["offered"], "active"), {"op": "set_campaign_fact", "fact": ADMITTED}],
        [
            msg("bmu2.ilvaren.warning_novice", {"op": "party_level_below", "level": 3}),
            msg("bmu2.ilvaren.accepted"),
        ],
    ),
    [
        ev(C, "Quest and fact transitions: accept commission, at gate; chart offered -> chart active; set fact.bmu2.admitted; time 0"),
        ev(C, "Scene and text selection: accept shows bmu2.ilvaren.warning_novice first when any living hero is below level 3, then bmu2.ilvaren.accepted"),
    ],
    speaker=ILVAREN,
)
nav_dismiss(
    "action.bmu2.leave_offered", GATE, "bmu2.choice.leave", quest(Q_CHART, "offered"),
    [
        ev(C, "Scene and text selection: Gate, chart offered: bmu2.choice.accept_commission / leave; \"Leave\" never refuses"),
        ev(M, "§1 The party may leave undecided and return later; there is no permanent refusal here"),
    ],
)
action(
    "action.bmu2.report_full", GATE, "bmu2.choice.report_full",
    all_(quest(Q_CHART, "active"), facts(OBS, 7, 7)), 0,
    fixed(
        [transition(Q_CHART, ["active"], "full"), claim("reward.bmu2.chart", "full")],
        [
            msg("bmu2.ilvaren.full"),
            msg("bmu2.ilvaren.rubble", facts(["observation.bmu2.workroom"], 1, 1)),
            msg("bmu2.ending.full"),
        ],
    ),
    [
        ev(C, "Quest and fact transitions: full report, at gate; chart active; seven observations -> full; 120 gp; claim reward.bmu2.chart with 2,700 party XP; time 0"),
        ev(C, "Scene and text selection: Settlement: bmu2.ilvaren.full, then bmu2.ilvaren.rubble if the workroom was charted, then bmu2.ending.*"),
    ],
    speaker=ILVAREN,
)
action(
    "action.bmu2.report_partial", GATE, "bmu2.choice.report_partial",
    all_(quest(Q_CHART, "active"), facts(OBS, 1, 6)), 0,
    fixed(
        [transition(Q_CHART, ["active"], "partial"), claim("reward.bmu2.chart", "partial")],
        [
            msg("bmu2.ilvaren.partial"),
            msg("bmu2.ilvaren.rubble", facts(["observation.bmu2.workroom"], 1, 1)),
            msg("bmu2.ending.partial"),
        ],
    ),
    [
        ev(C, "Quest and fact transitions: partial report, at gate; chart active; one to six observations; confirm -> partial; 40 gp; same event with 800 party XP; time 0"),
        ev(C, "Scene and text selection: Settlement: bmu2.ilvaren.partial, then bmu2.ilvaren.rubble if the workroom was charted, then bmu2.ending.*"),
        ev(T, "bmu2.warning.partial context: confirmation for the partial report"),
    ],
    speaker=ILVAREN,
    confirmation=t("bmu2.warning.partial"),
)
action(
    "action.bmu2.abandon", GATE, "bmu2.choice.abandon",
    all_(quest(Q_CHART, "active"), facts(OBS, 0, 0)), 0,
    fixed(
        [transition(Q_CHART, ["active"], "abandoned")],
        [msg("bmu2.ilvaren.abandoned"), msg("bmu2.ending.abandoned")],
    ),
    [
        ev(C, "Quest and fact transitions: abandon, at gate; chart active; zero observations; confirm -> abandoned; nothing paid; time 0"),
        ev(T, "bmu2.warning.abandon context: confirmation for abandoning with zero observations"),
    ],
    speaker=ILVAREN,
    confirmation=t("bmu2.warning.abandon"),
)
nav_dismiss(
    "action.bmu2.leave_active", GATE, "bmu2.choice.leave", quest(Q_CHART, "active"),
    [ev(C, "Scene and text selection: Gate, chart active: report options, deliver ledger/notes when carried, leave")],
)
action(
    "action.bmu2.ask_lower", GATE, "bmu2.choice.ask_lower",
    quest(Q_CHART, "full", "partial", "abandoned"), 0,
    fixed([], [msg("bmu2.ilvaren.repeat")]),
    [
        ev(C, "Scene and text selection: Gate, chart settled: bmu2.ilvaren.repeat via bmu2.choice.ask_lower"),
        ev(T, "bmu2.ilvaren.repeat context: gate conversations after the lower works chart is full, partial or abandoned"),
    ],
    speaker=ILVAREN,
)
action(
    "action.bmu2.deliver_ledger", GATE, "bmu2.choice.deliver_ledger",
    all_(quest(Q_LEDGER, "active"), source_state(S_LEDGER, "carried")), 0,
    fixed(
        [
            {"op": "consume_source", "source": S_LEDGER},
            transition(Q_LEDGER, ["active"], "delivered"),
            claim("reward.bmu2.ledger", "delivered"),
        ],
        [msg("bmu2.ilvaren.ledger")],
    ),
    [
        ev(C, "Quest and fact transitions: deliver ledger, at gate; ledger active; ledger actually carried -> remove that item; delivered; 40 gp; claim reward.bmu2.ledger with 600 party XP; time 0"),
        ev(C, "Quest and fact transitions: each delivery is independent of the chart and of the other delivery, and may follow any chart state"),
    ],
    speaker=ILVAREN,
)
action(
    "action.bmu2.deliver_notes", GATE, "bmu2.choice.deliver_notes",
    all_(quest(Q_NOTES, "active"), source_state(S_NOTES, "carried")), 0,
    fixed(
        [
            {"op": "consume_source", "source": S_NOTES},
            transition(Q_NOTES, ["active"], "delivered"),
            claim("reward.bmu2.notes", "delivered"),
        ],
        [msg("bmu2.ilvaren.notes")],
    ),
    [
        ev(C, "Quest and fact transitions: deliver notes, at gate; notes active; notes actually carried -> remove that item; delivered; 40 gp; claim reward.bmu2.notes with 600 party XP; time 0"),
        ev(C, "Quest and fact transitions: each delivery is independent of the chart and of the other delivery, and may follow any chart state"),
    ],
    speaker=ILVAREN,
)

# --- chart actions


def chart(aid, where, room, requires, extra_ev):
    oid = f"observation.bmu2.{room}"
    return action(
        aid, where, "bmu2.choice.chart", requires, MINUTE,
        fixed([{"op": "learn", "fact": oid}], [msg(f"bmu2.observation.{room}")]),
        [
            ev(C, "Quest and fact transitions: chart room, at room; living party; room requirement met; light rule -> add that room's observation; 1 minute first time"),
            ev(C, extra_ev),
        ],
        once=True,
    )


chart("action.bmu2.chart_descent", DESCENT, "descent", ALWAYS,
      "Room chart rules: the descent needs no light")
chart("action.bmu2.chart_hall", HALL, "hall", all_(enc(E_HALL, "combat"), LIGHT),
      "Room chart rules: the hall requires its encounter resolved and active carried light")
chart("action.bmu2.chart_archive", ARCHIVE, "archive", LIGHT,
      "Room chart rules: active carried light; charting the archive does not require disarming the darts")
chart("action.bmu2.chart_ring", RING, "ring", LIGHT,
      "Room chart rules: the binding room does not require its encounter to be resolved; active carried light")
chart("action.bmu2.chart_cistern", CISTERN, "cistern", all_(enc(E_CISTERN, "combat"), LIGHT),
      "Room chart rules: the cistern requires its encounter resolved and active carried light")
chart("action.bmu2.chart_castellan", CASTELLAN, "castellan", all_(enc(E_CASTELLAN, "combat"), LIGHT),
      "Room chart rules: the castellan's hall requires its encounter resolved and active carried light")
chart("action.bmu2.chart_workroom", WORKROOM, "workroom", all_(enc(E_CASTELLAN, "combat"), LIGHT),
      "Room chart rules: the workroom requires the castellan encounter resolved (implied by reaching it) and active carried light")

# --- encounter starts, callbacks and withdrawals


def fight(key, where, eid, attack_label, warning, requires, attack_ev):
    action(
        f"action.bmu2.attack_{key}", where, attack_label, requires, 0,
        fixed([{"op": "start_encounter", "encounter": eid}], []),
        [
            ev(C, "Encounters and exact rules: no encounter starts on arrival; each needs a confirmed attack, and pre-combat withdrawal is always available"),
            ev(C, attack_ev),
        ],
        confirmation=t(warning),
    )
    action(
        f"action.bmu2.{key}_resolved", where, attack_label, ALWAYS, 0,
        fixed([{"op": "resolve_encounter", "encounter": eid, "method": "combat"}], []),
        [
            ev(C, "Encounters and exact rules: each encounter has one reward event claimed once on resolution; no peaceful or departed resolution"),
        ],
        trigger="combat_resolved",
        encounter=eid,
    )
    nav_dismiss(
        f"action.bmu2.withdraw_{key}", where, "bmu2.choice.withdraw", requires,
        [
            ev(C, "Encounters and exact rules: pre-combat withdrawal is always available; undead do not pursue"),
            ev(T, "bmu2.choice.withdraw context: pre-combat withdrawal from any level-two encounter room"),
        ],
    )


fight("hall", HALL, E_HALL, "bmu2.choice.attack_hall", "bmu2.warning.attack_hall",
      enc(E_HALL, "unresolved"),
      "Scene and text selection: Hall, bmu2.hall.guarded (attack/withdraw); bmu2.warning.attack_hall")
fight("cistern", CISTERN, E_CISTERN, "bmu2.choice.attack_cistern", "bmu2.warning.attack_cistern",
      enc(E_CISTERN, "unresolved"),
      "Scene and text selection: Cistern, bmu2.cistern.guarded; bmu2.warning.attack_cistern; the occupants do not follow the party out")
fight("ring", RING, E_RING, "bmu2.choice.attack_ring", "bmu2.warning.attack_ring",
      all_(LIGHT, enc(E_RING, "unresolved")),
      "Encounters and exact rules: the binding room's attack is offered only with active carried light; stepping into the ring breaks it (confirmed)")
fight("castellan", CASTELLAN, E_CASTELLAN, "bmu2.choice.attack_castellan", "bmu2.warning.attack_castellan",
      enc(E_CASTELLAN, "unresolved"),
      "Scene and text selection: Castellan's hall, attack/withdraw; bmu2.warning.attack_castellan; he does not pursue")

# --- dart passage (v5 trap actions at both route ends)
SEARCH_MSGS = [
    msg("bmu2.search.nothing", found("plate", False)),
    msg("bmu2.search.found", found("plate", True)),
]
TRAP_EV = "The dart passage: access route_ends, search and both disarms are offered at the hall and at the archive"
HALL_SIDE = all_(enc(E_HALL, "combat"), LIGHT)


def dart_actions(side, where, base):
    action(
        f"action.bmu2.search_darts_{side}", where, f"bmu2.choice.search_passage_{side}",
        base, MINUTE,
        fixed([{"op": "search_trap", "trap": TRAP}], SEARCH_MSGS),
        [
            ev(C, "The dart passage, Search: 1 minute; needs light; repeatable; one Wisdom (Perception) roll per eligible living hero; highest total >= 15 finds both the holes and the plate"),
            ev(C, TRAP_EV),
        ],
    )
    action(
        f"action.bmu2.wedge_darts_{side}", where, f"bmu2.choice.wedge_darts_{side}",
        all_(base, found("plate", True), armed(True)), MINUTE,
        fixed(
            [{"op": "disarm_trap", "trap": TRAP, "method": "wedge"}],
            [msg("bmu2.darts.wedged", trap_status("disarmed"))],
        ),
        [
            ev(C, "The dart passage, Wedge the plate: 1 minute; needs the plate found, light and a carried Iron Spikes bundle with at least one spike; uses one spike; disarms permanently"),
            ev(C, TRAP_EV),
        ],
    )
    action(
        f"action.bmu2.plug_darts_{side}", where, f"bmu2.choice.plug_darts_{side}",
        all_(base, found("holes", True), armed(True)), TEN_MINUTES,
        fixed(
            [{"op": "disarm_trap", "trap": TRAP, "method": "plug"}],
            [msg("bmu2.darts.plugged", trap_status("disarmed"))],
        ),
        [
            ev(C, "The dart passage, Plug the holes: 10 minutes (authored time); needs the holes found and light; no roll and no item; disarms permanently"),
            ev(C, TRAP_EV),
        ],
    )


dart_actions("hall", HALL, HALL_SIDE)
dart_actions("archive", ARCHIVE, LIGHT)

# --- containers


def container_actions(key, cid, where, contents_text, noisy):
    action(
        f"action.bmu2.pick_{key}", where, f"bmu2.choice.pick_{key}",
        all_(LIGHT, opened(cid, False)), MINUTE,
        fixed(
            [{"op": "pick_lock", "container": cid}],
            [
                msg(f"bmu2.{key}.picked", opened(cid, True)),
                msg(contents_text, all_(opened(cid, True), taken(cid, False))),
                msg(f"bmu2.{key}.pick_failed", opened(cid, False)),
            ],
        ),
        [
            ev(C, f"Containers: container.bmu2.{key}, pick lock: 1 minute; repeatable; one selected hero carrying Thieves' Tools; DC 15 Dexterity (Sleight of Hand)"),
        ],
    )
    force_ev = (
        "Containers: coffer force open: 10 minutes; no roll; any living party; noise previewed with bmu2.warning.force_coffer only while encounter.bmu2.cistern is unresolved"
        if noisy
        else "Containers: chest force open: 10 minutes, no roll, no noise consequence"
    )
    action(
        f"action.bmu2.force_{key}", where, f"bmu2.choice.force_{key}",
        all_(LIGHT, opened(cid, False)), TEN_MINUTES,
        fixed(
            [{"op": "force_container", "container": cid}],
            [
                msg(f"bmu2.{key}.forced", opened(cid, True)),
                msg(contents_text, all_(opened(cid, True), taken(cid, False))),
            ],
        ),
        [ev(C, force_ev)],
    )


container_actions("coffer", COFFER, ARCHIVE, "bmu2.coffer.contents", True)
container_actions("chest", CHEST, WORKROOM, "bmu2.chest.contents", False)

# --- documents for the warden (activate request on first pickup)


def pickup(key, where, src, qid, extra_req, label, evidence):
    base = [ADMITTED_C, LIGHT, *extra_req, source_state(src, "available")]
    action(
        f"action.bmu2.take_{key}_first", where, label,
        all_(*base, quest(qid, "unavailable")), 0,
        fixed([{"op": "take_source", "source": src}, transition(qid, ["unavailable"], "active")], []),
        evidence + [ev(C, "Quest and fact transitions: each becomes active on the first pickup of its item, never earlier")],
    )
    action(
        f"action.bmu2.take_{key}_again", where, label,
        all_(*base, quest(qid, "active")), 0,
        fixed([{"op": "take_source", "source": src}], []),
        evidence + [ev(C, "Documents for the warden: source ownership, overflow and transfer follow level one's papers (left items return to their source)", "adapted")],
    )


pickup(
    "ledger", ARCHIVE, S_LEDGER, Q_LEDGER, [], "bmu2.choice.take_ledger",
    [ev(C, "Quest and fact transitions: take ledger, at archive; fact.bmu2.admitted; light; ledger on the stand; selected hero's capacity -> item to that hero; ledger active if unavailable; time 0")],
)
pickup(
    "notes", RING, S_NOTES, Q_NOTES, [enc(E_RING, "combat")], "bmu2.choice.take_notes",
    [ev(C, "Quest and fact transitions: take notes, at binding room; fact.bmu2.admitted; light; encounter.bmu2.ring resolved; notes in the ring; capacity -> item to that hero; notes active if unavailable; time 0")],
)

doc["actions"] = actions

# ---------------------------------------------------------------- scenes


def scene(sid, where, requires, evidence, actions_=None, paragraphs=None, speaker=None, greeting=None):
    s = {"id": sid, "evidence": evidence, "location": where, "requires": requires}
    if speaker:
        s["speaker"] = speaker
    if greeting:
        s["greeting"] = greeting
    s["paragraphs"] = [t(p) for p in (paragraphs or [])]
    s["actions"] = list(actions_ or [])
    return s


SCN = "Scene and text selection"
doc["scenes"] = [
    scene(
        "scene.bmu2.gate_offer", GATE, OFFER_COND,
        [ev(C, f"{SCN}: Gate, offer condition met, chart unavailable: bmu2.choice.ask_seal appended to the gate's choices -> bmu2.ilvaren.offer")],
        ["action.bmu2.ask_seal"], speaker=ILVAREN,
    ),
    scene(
        "scene.bmu2.gate_offered", GATE, quest(Q_CHART, "offered"),
        [ev(C, f"{SCN}: Gate, chart offered: bmu2.choice.accept_commission / leave")],
        ["action.bmu2.accept", "action.bmu2.leave_offered"], speaker=ILVAREN,
    ),
    scene(
        "scene.bmu2.gate_active", GATE, quest(Q_CHART, "active"),
        [ev(C, f"{SCN}: Gate, chart active: report options (full/partial/abandon, mutually exclusive by observation count), leave")],
        ["action.bmu2.report_full", "action.bmu2.report_partial", "action.bmu2.abandon", "action.bmu2.leave_active"],
        speaker=ILVAREN,
    ),
    scene(
        "scene.bmu2.gate_settled", GATE, quest(Q_CHART, "full", "partial", "abandoned"),
        [ev(C, f"{SCN}: Gate, chart settled: bmu2.ilvaren.repeat via bmu2.choice.ask_lower")],
        ["action.bmu2.ask_lower"], speaker=ILVAREN,
    ),
    scene(
        "scene.bmu2.gate_deliveries", GATE, any_(quest(Q_LEDGER, "active"), quest(Q_NOTES, "active")),
        [
            ev(C, f"{SCN}: Gate, chart active: deliver ledger/notes when carried; Gate, chart settled: deliveries while still active"),
            ev(C, "Quest and fact transitions: each delivery is independent of the chart and of the other delivery", "adapted"),
        ],
        ["action.bmu2.deliver_ledger", "action.bmu2.deliver_notes"], speaker=ILVAREN,
    ),
    scene(
        "scene.bmu2.descent", DESCENT, ALWAYS,
        [ev(C, f"{SCN}: Descent: bmu2.descent.description; chart")],
        ["action.bmu2.chart_descent"],
    ),
    scene(
        "scene.bmu2.hall_guarded", HALL, enc(E_HALL, "unresolved"),
        [ev(C, f"{SCN}: Hall: bmu2.hall.guarded (attack/withdraw)")],
        ["action.bmu2.attack_hall", "action.bmu2.withdraw_hall"],
    ),
    scene(
        "scene.bmu2.hall_cleared", HALL, enc(E_HALL, "combat"),
        [
            ev(C, f"{SCN}: Hall: bmu2.hall.cleared; Short Rest and chart after resolution"),
            ev(C, f"{SCN}: Hall, dart actions: search/wedge/plug with the hall-side labels, per trap state"),
        ],
        [
            "action.bmu2.chart_hall",
            "action.bmu2.search_darts_hall",
            "action.bmu2.wedge_darts_hall",
            "action.bmu2.plug_darts_hall",
        ],
    ),
    scene(
        "scene.bmu2.archive", ARCHIVE, LIGHT,
        [ev(C, f"{SCN}: Archive: coffer, dart and chart actions per state")],
        [
            "action.bmu2.chart_archive",
            "action.bmu2.search_darts_archive",
            "action.bmu2.wedge_darts_archive",
            "action.bmu2.plug_darts_archive",
            "action.bmu2.pick_coffer",
            "action.bmu2.force_coffer",
        ],
    ),
    scene(
        "scene.bmu2.archive_ledger", ARCHIVE, all_(LIGHT, source_state(S_LEDGER, "available")),
        [
            ev(C, f"{SCN}: Archive: bmu2.ledger.found while uncollected"),
            ev(T, "bmu2.ledger.found context: archive with light while the ledger is on the stand"),
        ],
        ["action.bmu2.take_ledger_first", "action.bmu2.take_ledger_again"],
        paragraphs=["bmu2.ledger.found"],
    ),
    scene(
        "scene.bmu2.coffer_contents", ARCHIVE, all_(LIGHT, opened(COFFER, True), taken(COFFER, False)),
        [ev(T, "bmu2.coffer.contents context: coffer open with light, contents not yet collected")],
        paragraphs=["bmu2.coffer.contents"],
    ),
    scene(
        "scene.bmu2.ring", RING, LIGHT,
        [ev(C, f"{SCN}: Binding room: attack (lit only), chart"), ev(T, "bmu2.ring.bound context: offers chart (from the threshold), attack (confirmed) and leave")],
        ["action.bmu2.chart_ring", "action.bmu2.attack_ring", "action.bmu2.withdraw_ring"],
    ),
    scene(
        "scene.bmu2.ring_notes", RING, all_(LIGHT, source_state(S_NOTES, "available")),
        [
            ev(C, f"{SCN}: Binding room: bmu2.notes.found while uncollected (lit); take notes"),
            ev(T, "bmu2.notes.found context: binding room with light while the notes are in the ring, before or after the fight"),
        ],
        ["action.bmu2.take_notes_first", "action.bmu2.take_notes_again"],
        paragraphs=["bmu2.notes.found"],
    ),
    scene(
        "scene.bmu2.cistern_guarded", CISTERN, enc(E_CISTERN, "unresolved"),
        [ev(C, f"{SCN}: Cistern: bmu2.cistern.guarded"), ev(M, "§6 The fight starts only when the party attacks (confirmed)")],
        ["action.bmu2.attack_cistern", "action.bmu2.withdraw_cistern"],
    ),
    scene(
        "scene.bmu2.cistern_cleared", CISTERN, enc(E_CISTERN, "combat"),
        [ev(C, f"{SCN}: Cistern: bmu2.cistern.cleared"), ev(C, "Room chart rules: the cistern requires its encounter resolved")],
        ["action.bmu2.chart_cistern"],
    ),
    scene(
        "scene.bmu2.castellan_guarded", CASTELLAN, enc(E_CASTELLAN, "unresolved"),
        [
            ev(C, f"{SCN}: Castellan's hall: bmu2.castellan.guarded + bmu2.thale.challenge on the first arrival only (greeting); attack/withdraw"),
            ev(M, "§7 On the party's first arrival, and only then, the castellan speaks"),
        ],
        ["action.bmu2.attack_castellan", "action.bmu2.withdraw_castellan"],
        speaker="actor.bmu2.thale",
        greeting={"seen_flag": "flag.bmu2.thale_challenged", "text": t("bmu2.thale.challenge")},
    ),
    scene(
        "scene.bmu2.castellan_cleared", CASTELLAN, enc(E_CASTELLAN, "combat"),
        [ev(C, f"{SCN}: Castellan's hall: then bmu2.castellan.cleared"), ev(C, "Room chart rules: the castellan's hall requires its encounter resolved")],
        ["action.bmu2.chart_castellan"],
    ),
    scene(
        "scene.bmu2.workroom", WORKROOM, LIGHT,
        [ev(C, f"{SCN}: Workroom: bmu2.workroom.dark or bmu2.workroom.lit; chest and chart actions")],
        ["action.bmu2.chart_workroom", "action.bmu2.pick_chest", "action.bmu2.force_chest"],
    ),
    scene(
        "scene.bmu2.chest_contents", WORKROOM, all_(LIGHT, opened(CHEST, True), taken(CHEST, False)),
        [ev(T, "bmu2.chest.contents context: chest open with light, contents not yet collected")],
        paragraphs=["bmu2.chest.contents"],
    ),
]

# ---------------------------------------------------------------- order and emit
ORDER = [
    "format", "schema_version", "profile", "id", "campaign", "package_version", "title",
    "text_catalog", "rules_pdf", "sources", "entry", "party_size", "entry_level",
    "reward_review", "extends", "campaign_facts", "assets", "sites", "locations",
    "imported_descriptions", "routes", "actors", "facts", "flags", "items", "item_sources",
    "quests", "rewards", "encounters", "traps", "containers", "actions", "scenes",
]
assert set(ORDER) == set(doc), set(doc) ^ set(ORDER)
ordered = {k: doc[k] for k in ORDER}


def scalar(v) -> str:
    if v is None:
        return "null"
    if v is True:
        return "true"
    if v is False:
        return "false"
    if isinstance(v, (int, float)):
        return repr(v)
    if isinstance(v, str):
        return json.dumps(v, ensure_ascii=False)
    raise TypeError(type(v))


def emit(v, indent: int, lines: list[str]) -> None:
    pad = "  " * indent
    if isinstance(v, dict):
        for k, val in v.items():
            if isinstance(val, dict) and val:
                lines.append(f"{pad}{k}:")
                emit(val, indent + 1, lines)
            elif isinstance(val, list) and val:
                lines.append(f"{pad}{k}:")
                emit(val, indent + 1, lines)
            elif isinstance(val, dict):
                lines.append(f"{pad}{k}: {{}}")
            elif isinstance(val, list):
                lines.append(f"{pad}{k}: []")
            else:
                lines.append(f"{pad}{k}: {scalar(val)}")
    elif isinstance(v, list):
        for item in v:
            if isinstance(item, dict) and item:
                sub: list[str] = []
                emit(item, indent + 1, sub)
                first = sub[0][len("  " * (indent + 1)):]
                lines.append(f"{pad}- {first}")
                lines.extend(sub[1:])
            elif isinstance(item, list) and item:
                raise TypeError("nested list")
            else:
                lines.append(f"{pad}- {scalar(item) if not isinstance(item, (dict, list)) else ('{}' if isinstance(item, dict) else '[]')}")
    else:
        raise TypeError(type(v))


out: list[str] = []
emit(ordered, 0, out)
OUT.write_bytes(("\n".join(out) + "\n").encode("utf-8"))
print(f"wrote {OUT} ({len(out)} lines)")
