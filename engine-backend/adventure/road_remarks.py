"""Reviewed road text lookup and Castle Blackmarsh remark projection (DESIGN.md §§3, 7, 8).

Reads exclusively from the approved `content/text/blackmarsh_road.yaml` catalog;
never edits frozen Blackmarsh district packages or adds rewards/facts.
"""
from __future__ import annotations

from functools import lru_cache

from adventure.road_memory import RoadMemory
from adventure.road_story_cards import BARGE_MARSH_URL
from adventure.text_assets import load_catalog

ROAD_CATALOG_ID = "blackmarsh_road"
WREN_PORTRAIT_URL = "/assets/sprites/portraits/wren/wren_portrait.png"
SOUTHLANDER_PORTRAIT_URL = "/assets/sprites/portraits/npc/hessian_portrait.png"
MARA_PORTRAIT_URL = "/assets/blackmarsh/mara.png"
THANES_PORTRAIT_URL = "/assets/sprites/portraits/matthew_thanes/matthew_thanes_portrait.png"
KESTREL_PORTRAIT_URL = "/assets/sprites/portraits/high_archivist_kestrel/high_archivist_kestrel_portrait.png"


@lru_cache(maxsize=1)
def _road_texts() -> dict[str, str]:
    catalog = load_catalog(ROAD_CATALOG_ID)
    return {asset.id: asset.text for asset in catalog.assets}


def road_text(text_id: str) -> str:
    return _road_texts()[text_id]


def build_road_arrival(memory: RoadMemory | None):
    """Return the barge arrival card for campaigns that came down the Ash valley."""
    if memory is None or not memory.arrived_by_barge:
        return None
    import campaign_api_models as m

    hollowbeck_silent = memory.hollowbeck_outcome in {"too_late", "bargain", "left_alone", "abandoned"}
    if not memory.mill_played and not memory.hollowbeck_played:
        text_id = "road.barge.direct_road"
    elif hollowbeck_silent:
        text_id = "road.barge.flour_ashgate" if memory.mill_running else "road.barge.other_ashgate"
    else:
        text_id = "road.barge.flour_hollowbeck" if memory.mill_running else "road.barge.other_hollowbeck"

    return m.RoadArrivalView(
        title=road_text("road.barge.title"),
        text=road_text(text_id),
        art_url=BARGE_MARSH_URL,
    )


def select_mara_remark_id(memory: RoadMemory) -> str | None:
    """Single first-conversation remark for Mara Venn (Hollowbeck > Mill priority)."""
    if memory.hollowbeck_outcome == "too_late":
        return "road.mara.hollowbeck_too_late"
    if memory.hollowbeck_outcome in {"bargain", "left_alone", "abandoned"}:
        return "road.mara.hollowbeck_silent"
    if memory.hollowbeck_outcome == "saved":
        return "road.mara.hollowbeck_saved"
    if memory.mill_running:
        return "road.mara.mill_running"
    return None


def _castle_intrigue_remarks(memory: RoadMemory, regional_location: str | None) -> list:
    """Step 10 later-chapter payoffs in Castle Intrigue (DESIGN.md §§3, 4, 8)."""
    import campaign_api_models as m

    remarks: list[m.RoadRemarkView] = []
    keepsake_ids = {k.id for k in memory.keepsakes}

    if regional_location == "loc.bmci.abrams_caravan_quarter":
        if memory.mill_played or memory.hollowbeck_played:
            wheel_id = (
                "road.thanes.wheel_stamp_ledger"
                if "item.ledger" in keepsake_ids
                else "road.thanes.wheel_stamp"
            )
            remarks.append(
                m.RoadRemarkView(
                    id=wheel_id,
                    location="loc.bmci.abrams_caravan_quarter",
                    speaker="actor.bmci.thanes",
                    speaker_name="Captain General Matthew Thanes",
                    portrait_url=THANES_PORTRAIT_URL,
                    portrait_key="matthew_thanes",
                    title="Matthew Thanes — The Wheel Stamp",
                    text=road_text(wheel_id),
                )
            )
        if memory.hollowbeck_played:
            if memory.southlander_state in {"returned", "freed"}:
                scout_id = "road.thanes.southlander_returned"
                scout_title = "Matthew Thanes — The Southland Scout"
            else:
                scout_id = "road.thanes.southlander_missing"
                scout_title = "Matthew Thanes — Missing Scout"
            remarks.append(
                m.RoadRemarkView(
                    id=scout_id,
                    location="loc.bmci.abrams_caravan_quarter",
                    speaker="actor.bmci.thanes",
                    speaker_name="Captain General Matthew Thanes",
                    portrait_url=THANES_PORTRAIT_URL,
                    portrait_key="matthew_thanes",
                    title=scout_title,
                    text=road_text(scout_id),
                )
            )
    elif regional_location == "loc.bmci.temple_of_thoth":
        if "item.sphere" in keepsake_ids:
            remarks.append(
                m.RoadRemarkView(
                    id="road.kestrel.grey_sphere",
                    location="loc.bmci.temple_of_thoth",
                    speaker="actor.bmci.kestrel",
                    speaker_name="High Archivist Kestrel",
                    portrait_url=KESTREL_PORTRAIT_URL,
                    portrait_key="high_archivist_kestrel",
                    title="High Archivist Kestrel — The Grey Sphere",
                    text=road_text("road.kestrel.grey_sphere"),
                )
            )

    return remarks


def build_road_remarks(
    memory: RoadMemory | None,
    *,
    location: str,
    dialogue_actor: str | None,
    in_regional_arc: bool = False,
    active_arc: str = "none",
    regional_location: str | None = None,
    quests: dict[str, str] | None = None,
) -> list:
    """Project read-only remarks for Castle Blackmarsh and later regional chapters."""
    if memory is None:
        return []
    if in_regional_arc:
        if active_arc == "castle_intrigue":
            return _castle_intrigue_remarks(memory, regional_location)
        return []
    import campaign_api_models as m

    remarks: list[m.RoadRemarkView] = []
    if location == "loc.bm.harbor":
        if memory.mill_played or memory.hollowbeck_played:
            remarks.append(
                m.RoadRemarkView(
                    id="road.quay.stamped_sack",
                    location="loc.bm.harbor",
                    title="On the Quay",
                    text=road_text("road.quay.stamped_sack"),
                )
            )
        if memory.mill_played and memory.wren_state != "unseen":
            wren_id = {
                "promised": "road.quay.wren.promised",
                "fed": "road.quay.wren.fed",
                "left_hungry": "road.quay.wren.left_hungry",
            }[memory.wren_state]
            remarks.append(
                m.RoadRemarkView(
                    id=wren_id,
                    location="loc.bm.harbor",
                    speaker="actor.wren",
                    speaker_name="Wren Halloway",
                    portrait_url=WREN_PORTRAIT_URL,
                    portrait_key="wren",
                    title="Wren Halloway",
                    text=road_text(wren_id),
                )
            )
        if memory.hollowbeck_played and memory.southlander_state in {"returned", "freed"}:
            remarks.append(
                m.RoadRemarkView(
                    id="road.quay.southlander.freed",
                    location="loc.bm.harbor",
                    speaker="actor.hessian",
                    speaker_name="The Southlander",
                    portrait_url=SOUTHLANDER_PORTRAIT_URL,
                    portrait_key="npc_hessian",
                    title="The Southlander",
                    text=road_text("road.quay.southlander.freed"),
                )
            )

    if location == "loc.bm.temple" and dialogue_actor == "actor.bm.mara":
        survey_state = (quests or {}).get("quest.bm.survey")
        if survey_state in (None, "unavailable", "offered"):
            mara_id = select_mara_remark_id(memory)
            if mara_id is not None:
                remarks.append(
                    m.RoadRemarkView(
                        id=mara_id,
                        location="loc.bm.temple",
                        speaker="actor.bm.mara",
                        speaker_name="Mara Venn",
                        portrait_url=MARA_PORTRAIT_URL,
                        portrait_key="mara",
                        title="Word From the Ash",
                        text=road_text(mara_id),
                    )
                )

    return remarks
