"""Story Card registry and Ash Valley road geography (DESIGN.md §§2, 6, 7).

Each road story is declared as data so future stories before Castle Blackmarsh
plug into the road screen and memory contract without another redesign.
Rules baseline: rules/SRD_CC_v5.2.pdf; see repository NOTICE.
"""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

ROAD_SCENARIO_ID = "road_to_the_castle"
CASTLE_SCENARIO_ID = "blackmarsh_opening"
ROAD_XP_BUDGET_CAP_PER_HERO = 2700

ASH_VALLEY_MAP_URL = "/assets/scenes/blackmarsh_road/ash_valley_map-v1.png"
TRACK_NORTH_URL = "/assets/scenes/blackmarsh_road/track_north-v1.png"
BARGE_MARSH_URL = "/assets/scenes/blackmarsh_road/barge_marsh-v1.png"

# Waypoints along the Ash from Southland track -> Mill -> Ashgate -> Hollowbeck -> Marsh -> Castle harbor.
ASH_RIVER_ROUTE: tuple[tuple[float, float], ...] = (
    (34.0, 92.0),
    (43.5, 81.0),
    (38.5, 67.5),
    (49.0, 52.0),
    (47.5, 37.0),
    (46.5, 22.0),
    (43.0, 12.0),
)


class RoadMapPin(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    x: float = Field(ge=0.0, le=100.0)
    y: float = Field(ge=0.0, le=100.0)


class StoryCard(BaseModel):
    """Seven-answer story card (DESIGN.md §6) for road and regional chapters."""
    model_config = ConfigDict(extra="forbid", frozen=True)
    id: str
    stage: Literal["road", "campaign_destination"]
    title: str
    place_label: str
    hex_id: str
    ruler: str
    level_band: tuple[int, int]
    max_xp_per_hero: int
    map_pin: RoadMapPin
    outcomes: tuple[str, ...]
    keepsake_item_ids: tuple[str, ...] = ()
    target_chapters: tuple[str, ...] = ()
    summary_text_id: str


ROAD_STORY_CARDS: tuple[StoryCard, ...] = (
    StoryCard(
        id="drowned_mill",
        stage="road",
        title="The Drowned Mill of Ashgate",
        place_label="Ashgate & the Drowned Mill (hex 1118–1117)",
        hex_id="1118",
        ruler="Reeve of Ashgate (no overlord)",
        level_band=(1, 3),
        max_xp_per_hero=0,
        map_pin=RoadMapPin(x=43.5, y=80.5),
        outcomes=("mill_running", "kessel_resolved", "abandoned", "failed"),
        keepsake_item_ids=("item.ledger", "item.foremans_seal"),
        target_chapters=("blackmarsh_opening", "castle_intrigue"),
        summary_text_id="road.stop.mill.summary",
    ),
    StoryCard(
        id="hollowbeck",
        stage="road",
        title="The Hollowbeck Digging",
        place_label="Hollowbeck & Ridgewater Mine (hex 1116–1216)",
        hex_id="1116",
        ruler="Speaker Bettan Rus (no overlord)",
        level_band=(1, 3),
        max_xp_per_hero=1200,
        map_pin=RoadMapPin(x=49.0, y=52.0),
        outcomes=("saved", "vale_stopped", "bargain", "left_alone", "too_late", "abandoned", "failed"),
        keepsake_item_ids=("item.sphere",),
        target_chapters=("blackmarsh_opening", "castle_intrigue", "northeast_wilds", "dragon_mountain"),
        summary_text_id="road.stop.hollowbeck.summary",
    ),
    StoryCard(
        id=CASTLE_SCENARIO_ID,
        stage="campaign_destination",
        title="Castle Blackmarsh",
        place_label="Castle Blackmarsh Harbor (hex 0913)",
        hex_id="0913",
        ruler="Governor Tyrilas & Castle Council",
        level_band=(1, 12),
        max_xp_per_hero=0,
        map_pin=RoadMapPin(x=43.0, y=15.5),
        outcomes=("arrived",),
        keepsake_item_ids=(),
        target_chapters=("blackmarsh_opening",),
        summary_text_id="road.stop.castle.summary",
    ),
)

ROAD_CARDS_BY_ID: dict[str, StoryCard] = {card.id: card for card in ROAD_STORY_CARDS}
ROAD_ADVENTURE_IDS: tuple[str, ...] = tuple(
    card.id for card in ROAD_STORY_CARDS if card.stage == "road"
)


def total_road_xp_budget() -> int:
    return sum(card.max_xp_per_hero for card in ROAD_STORY_CARDS if card.stage == "road")
