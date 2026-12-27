"""Reviewed presentation beside frozen candidate gameplay and campaign saves.

Public views are filtered before serialization. Illustration coordinates describe
art only; direct travel permission remains the district interpreter's decision.
"""
from __future__ import annotations

from collections import OrderedDict
from collections.abc import Collection, Mapping
from pathlib import Path
from threading import RLock
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from adventure.botanical_state import AuthoredSpanState
from adventure.district import condition
from adventure.district_services import has_light
from adventure.district_state import State
from models import SiteMapEdgeView, SiteMapNodeView, SiteMapView

Percent = Annotated[float, Field(strict=True, ge=0, le=100, allow_inf_nan=False)]


class Strict(BaseModel):
    model_config = ConfigDict(extra='forbid')


class LocalImage(Strict):
    url: str

    @field_validator('url')
    @classmethod
    def local_asset(cls, value):
        import re
        if not re.fullmatch(r'/assets/[A-Za-z0-9_/-]+\.(?:png|webp|jpg)', value):
            raise ValueError('presentation_asset_url')
        return value


class DescriptionArt(LocalImage):
    """Select art from an already resolved backend description; no new guards."""
    description_text_id: str


class RepairedSpanArt(LocalImage):
    """Exterior art for a repaired span within the same owned site."""
    span: str = Field(min_length=1, strict=True)


class AssetBinding(LocalImage):
    request: str
    variants: list[DescriptionArt] = Field(default_factory=list)
    repaired_span: RepairedSpanArt | None = None


def binding_urls(binding: AssetBinding) -> set[str]:
    urls = {binding.url, *(variant.url for variant in binding.variants)}
    if binding.repaired_span is not None:
        urls.add(binding.repaired_span.url)
    return urls


def selected_url(binding: AssetBinding, description_text_id: str, state: State) -> str:
    repaired = binding.repaired_span
    if repaired is not None:
        span = state.authored_spans.get(repaired.span)
        if isinstance(span, AuthoredSpanState) and span.phase == 'repaired':
            return repaired.url
    return next((variant.url for variant in binding.variants
                 if variant.description_text_id == description_text_id), binding.url)


class Anchor(Strict):
    location: str
    x: Percent
    y: Percent
    image: str | None = None
    level: Literal['Ground', 'Upper floor', 'Lower floor'] = 'Ground'


class SupplementalAsset(Strict):
    """Art-only requests beside immutable gameplay candidates; never overrides."""
    id: str
    role: Literal['region_map', 'town_map', 'site_map', 'portrait', 'background']
    subjects: list[str] = Field(min_length=1)
    visibility: Literal['exterior', 'revealed_interior', 'dialogue']


class Edge(Strict):
    route: str
    via: list[tuple[Percent, Percent]] = Field(default_factory=list)


class Map(Strict):
    id: str
    title_text_id: str
    site: str | None = None
    background: str
    nodes: list[Anchor] = Field(min_length=1)
    edges: list[Edge] = Field(default_factory=list)
    aspect_ratio: Annotated[float, Field(strict=True, ge=0.25, le=4, allow_inf_nan=False)] = 1.5
    marker_size: Annotated[float, Field(strict=True, ge=2, le=14, allow_inf_nan=False)] = 10
    # An explicitly reviewed entrance-only painting, not a complete floor plan.
    # The map itself is withheld until this entrance has actually been visited.
    entrance: str | None = None


class Presentation(Strict):
    format: Literal['district-presentation'] = 'district-presentation'
    version: Literal[1] = 1
    package_id: str
    assets: list[AssetBinding]
    maps: list[Map] = Field(min_length=1)
    supplemental_assets: list[SupplementalAsset] = Field(default_factory=list)
    arrival_greetings: list[str] = Field(default_factory=list)
    coalesce_dismiss: bool = False

    @field_validator('version', mode='before')
    @classmethod
    def integer_version(cls, value):
        if type(value) is not int:
            raise ValueError('presentation_version')
        return value


class NodeView(SiteMapNodeView):
    image_url: str | None = None


class MapView(SiteMapView):
    id: str
    site: str | None = None
    art_url: str | None = None
    nodes: list[NodeView]
    aspect_ratio: float = 1.5
    marker_size: float = 10


class SceneView(Strict):
    location: str
    background_url: str | None = None
    portraits: dict[str, str] = Field(default_factory=dict)
    portrait_names: dict[str, str] = Field(default_factory=dict)
    speaker_names: dict[str, str] = Field(default_factory=dict)
    arrival_actor: str | None = None


def coalesce_dismiss_choices(session, view, presentation: Presentation) -> None:
    """Collapse identical, no-effect dismiss buttons only in opted-in companions.

    The offered first action retains its id. No guards or interpreter actions
    change; differently worded or consequential actions remain available.
    """
    if not presentation.coalesce_dismiss:
        return
    from adventure import candidate as c, district_state as d
    rb_nav = session.runtime_bindings.navigation
    seen, rows = set(), []
    for row in view.actions:
        action = session.actions[row.id]
        dismiss = (isinstance(rb_nav.get(row.id), d.Dismiss)
                   and isinstance(action.resolution, c.Fixed)
                   and action.duration_rounds == 0 and not action.once
                   and not action.resolution.result.effects and not action.resolution.result.messages
                   and row.confirmation is None
                   and not row.hero_required)
        key = row.label.text if dismiss else None
        if key is None or key not in seen:
            rows.append(row)
        if key is not None:
            seen.add(key)
    view.actions = rows


def validate_presentation(presentation: Presentation, ir, catalog, *, require_complete: bool = False,
                          description_variants: Mapping[str, Collection[str]] | None = None) -> None:
    """Reject authored references instead of silently guessing art or geography."""
    def require(test, code):
        if not test:
            raise ValueError(code)

    require(presentation.package_id == ir.id, 'presentation_package')
    locations = {row.id: row for row in ir.locations}
    sites = {row.id: row for row in ir.sites}
    routes = {row.id: row for row in ir.routes}
    spans = {row.id: row for row in getattr(ir, 'authored_spans', ())}
    owners = getattr(ir, 'owner', None)
    requests = {row.id: row for row in ir.assets}
    for row in presentation.supplemental_assets:
        require(row.id not in requests, 'presentation_request_override')
        requests[row.id] = row
    actors = {row.id for row in ir.actors}
    scenes = {row.id: row for row in ir.scenes}
    require(len(set(presentation.arrival_greetings)) == len(presentation.arrival_greetings),
            'presentation_duplicate_greeting')
    require(all(key in scenes and scenes[key].speaker in actors
                and getattr(scenes[key], 'greeting', None) is not None
                for key in presentation.arrival_greetings), 'presentation_greeting_reference')
    texts = {row.id: row for row in catalog.assets}
    for row in presentation.supplemental_assets:
        allowed = actors if row.role == 'portrait' else locations.keys() | sites.keys()
        require(set(row.subjects) <= allowed, 'presentation_subject_reference')
    assets = {row.request: row for row in presentation.assets}
    require(len(assets) == len(presentation.assets), 'presentation_duplicate_asset')
    require(len({row.id for row in presentation.maps}) == len(presentation.maps),
            'presentation_duplicate_map')
    scene_subjects: set[tuple[str, str]] = set()
    concealed_urls: dict[str, set[str]] = {}
    for binding in presentation.assets:
        require(binding.request in requests, 'presentation_asset_reference')
        request = requests[binding.request]
        require(not (binding.variants or binding.repaired_span) or request.role == 'background',
                'presentation_variant_role')
        require(len({v.description_text_id for v in binding.variants}) == len(binding.variants),
                'presentation_duplicate_variant')
        if request.role == 'background':
            subjects = set(request.subjects) & locations.keys()
            require(len(subjects) == 1, 'presentation_background_room')
            loc = locations[next(iter(subjects))]
            require(request.visibility == ('revealed_interior' if loc.map_layer == 'interior' else 'exterior'),
                    'presentation_background_visibility')
            descriptions = {loc.description.fallback.text_id, *(v.text.text_id for v in loc.description.variants)}
            # Composition keeps imported descriptions beside the frozen v1
            # program. The session has already validated and indexed them.
            descriptions.update((description_variants or {}).get(loc.id, ()))
            require(all(v.description_text_id in descriptions and v.description_text_id in texts
                        for v in binding.variants), 'presentation_variant_description')
            repaired = binding.repaired_span
            if repaired is not None:
                span = spans.get(repaired.span)
                require(request.subjects == [loc.id] and loc.map_layer == 'exterior'
                        and span is not None and loc.site in sites
                        and all(endpoint in locations and locations[endpoint].site == loc.site
                                for endpoint in span.endpoints), 'presentation_span_variant_scope')
                if owners is not None:
                    owner = owners.get(loc.id)
                    owned_ids = (span.id, loc.site, *span.endpoints)
                    require(owner is not None and all(owners.get(key) == owner for key in owned_ids),
                            'presentation_span_variant_scope')
                require(repaired.url != binding.url
                        and all(repaired.url != variant.url for variant in binding.variants)
                        and not any(repaired.url in binding_urls(other) for other in presentation.assets
                                    if other is not binding), 'presentation_shared_span_variant')
        if request.role == 'portrait':
            require(request.visibility == 'dialogue', 'presentation_portrait_visibility')
            require(bool(request.subjects) and set(request.subjects) <= actors,
                    'presentation_portrait_subject')
        if request.role in {'background', 'portrait'}:
            for subject in request.subjects:
                key = (request.role, subject)
                require(key not in scene_subjects, 'presentation_ambiguous_scene_asset')
                scene_subjects.add(key)
        if request.visibility == 'revealed_interior':
            rooms = set(request.subjects) & locations.keys()
            for url in binding_urls(binding):
                require(url not in concealed_urls or concealed_urls[url] == rooms,
                        'presentation_shared_room_image')
                concealed_urls[url] = rooms
    if require_complete:
        require(assets.keys() == requests.keys(), 'presentation_missing_assets')
    # A public image must never also be a concealed-room image.
    exterior_urls = {url for b in presentation.assets if requests[b.request].visibility == 'exterior'
                    for url in binding_urls(b)}
    require(not any(binding_urls(b) & exterior_urls for b in presentation.assets
                    if requests[b.request].visibility == 'revealed_interior'), 'presentation_shared_hidden_asset')
    interior_images: dict[str, set[str]] = {}
    for view in presentation.maps:
        require(view.site is None or view.site in sites, 'presentation_site_reference')
        expected_title = sites[view.site].name.text_id if view.site else ir.title.text_id
        require(view.title_text_id == expected_title and view.title_text_id in texts,
                'presentation_title_reference')
        require(view.background in assets, 'presentation_background_reference')
        background = requests[view.background]
        if view.entrance is not None:
            require(view.entrance in locations and locations[view.entrance].site == view.site
                    and locations[view.entrance].map_layer == 'interior'
                    and view.entrance in {node.location for node in view.nodes},
                    'presentation_entrance_reference')
            require(background.role == 'site_map' and background.subjects == [view.site],
                    'presentation_entrance_background')
            # This image cannot also be used as any room's scene or thumbnail.
            require(not any(b.request != view.background and assets[view.background].url in binding_urls(b)
                            for b in presentation.assets), 'presentation_shared_hidden_asset')
        require((background.visibility == 'exterior' or view.entrance is not None) and background.role in
                {'region_map', 'town_map', 'site_map'}, 'presentation_public_background')
        require((view.site in background.subjects if view.site else background.role == 'region_map'),
                'presentation_background_subject')
        node_ids = {row.location for row in view.nodes}
        require(len(node_ids) == len(view.nodes), 'presentation_duplicate_node')
        require(len({(row.x, row.y) for row in view.nodes}) == len(view.nodes),
                'presentation_duplicate_anchor')
        for anchor in view.nodes:
            require(anchor.location in locations, 'presentation_location_reference')
            location = locations[anchor.location]
            require(location.name.text_id in texts, 'presentation_name_reference')
            require(location.site == view.site if view.site else location.map_layer == 'exterior',
                    'presentation_node_scope')
            if anchor.image is None:
                continue
            require(anchor.image in assets, 'presentation_image_reference')
            image = requests[anchor.image]
            require(image.role in {'region_map', 'town_map', 'site_map', 'background'}, 'presentation_image_role')
            require(anchor.location in image.subjects or location.site in image.subjects,
                    'presentation_image_subject')
            expected = 'revealed_interior' if location.map_layer == 'interior' else 'exterior'
            require(image.visibility == expected, 'presentation_image_visibility')
            if expected == 'revealed_interior':
                require(set(image.subjects) & locations.keys() == {anchor.location},
                        'presentation_shared_room_image')
                for url in binding_urls(assets[anchor.image]):
                    rooms = interior_images.setdefault(url, set())
                    rooms.add(anchor.location)
                    require(len(rooms) == 1, 'presentation_shared_room_image')
        require(len({row.route for row in view.edges}) == len(view.edges), 'presentation_duplicate_edge')
        for edge in view.edges:
            require(edge.route in routes, 'presentation_route_reference')
            route = routes[edge.route]
            require({route.start, route.end} <= node_ids, 'presentation_edge_endpoints')


def load_presentation(path: Path, ir, catalog, *, require_complete: bool = False,
                      description_variants: Mapping[str, Collection[str]] | None = None) -> Presentation:
    result = Presentation.model_validate_json(path.read_text(encoding='utf-8'))
    validate_presentation(result, ir, catalog, require_complete=require_complete,
                          description_variants=description_variants)
    return result


def imported_description_ids(session) -> dict[str, set[str]]:
    return {location: {v.text.text_id for v in variants}
            for location, variants in session.description_overrides.items()}


_PRES_VAL_LOCK = RLock()
_PRES_VAL_CACHE: OrderedDict[tuple[int, int, int], tuple] = OrderedDict()
_PRES_VAL_MAX = 32


def _validate_presentation_for_session(session, presentation: Presentation) -> None:
    """Validate ``presentation`` directly against ``session.program`` and ``session.texts``.

    Direct validation (~1 ms) is ~22x faster than walking a 23k-node storage guard
    (~24 ms) and guarantees fresh validation on every projection.
    """
    catalog = session.catalog.model_copy(update={'assets': list(session.texts.values())})
    variants = imported_description_ids(session)
    validate_presentation(presentation, session.program, catalog, description_variants=variants)


def build_maps(session, presentation: Presentation, *, _state=None, _district=None, _validated: bool = False) -> list[MapView]:
    """Pure projection of a coherent committed state; no discovery or RNG writes.

    A dark room may be remembered as visited without publishing its illustration.
    Light controls affect its current picture, never inspection/cache attempts.
    """
    with session._lock:
        if not _validated:
            _validate_presentation_for_session(session, presentation)
        state = session.state if _state is None else _state
        district = session.view(_state=state) if _district is None else _district
        available = {row.destination: row.id for row in district.exits}
        if state.mode != 'explore' or district.pending_check is not None:
            available = {}
        assets = {row.request: row for row in presentation.assets}
        texts = {key: row.text for key, row in session.texts.items()}
        maps = []
        for spec in presentation.maps:
            if spec.entrance is not None and spec.entrance not in state.visited_locations:
                continue
            nodes = []
            for anchor in spec.nodes:
                loc = session.locations[anchor.location]
                visited = loc.id in state.visited_locations
                public = loc.map_layer == 'exterior' and loc.id in state.known_locations
                if not (visited or public):
                    continue
                lit = loc.lighting != 'dark' or (state.location == loc.id and has_light(state, 0))
                binding = assets.get(anchor.image) if lit else None
                image = (selected_url(binding, session.description(
                    state.model_copy(update={'location': loc.id})).text_id, state) if binding else None)
                encounters = [row for row in session.program.encounters if row.location == loc.id]
                nodes.append(NodeView(id=loc.id, name=texts[loc.name.text_id], col=len(nodes), row=0,
                    water='none', x=anchor.x, y=anchor.y, art_x=anchor.x, art_y=anchor.y,
                    level=anchor.level, current=loc.id == state.location,
                    visited=visited, mapped=visited, cleared=visited and all(
                        state.encounters[row.id] != 'unresolved' for row in encounters),
                    travel_action=available.get(loc.id), image_url=image,
                    art_source=('unknown' if loc.map_layer == 'interior' and not image else loc.map_layer)))
            if not nodes:
                continue
            visible = {row.id for row in nodes}
            edges = []
            for edge in spec.edges:
                route = session.routes[edge.route]
                if {route.start, route.end} <= visible:
                    edges.append(SiteMapEdgeView(a=route.start, b=route.end,
                        blocked=not condition(route.requires, state, session.program), via=edge.via))
            maps.append(MapView(id=spec.id, site=spec.site, title=texts[spec.title_text_id],
                art_url=assets[spec.background].url, nodes=nodes, edges=edges,
                cols=len(nodes), rows=1, perspective='Known places',
                aspect_ratio=spec.aspect_ratio, marker_size=spec.marker_size))
        return maps


def build_scene(session, presentation: Presentation, *, _state=None, _district=None, _validated: bool = False) -> SceneView:
    """Publish current-room art and visible actors only; no asset registry leaks."""
    with session._lock:
        if not _validated:
            _validate_presentation_for_session(session, presentation)
        state = session.state if _state is None else _state
        district = session.view(_state=state) if _district is None else _district
        loc = session.locations[state.location]
        lit = loc.lighting != 'dark' or has_light(state, 0)
        requests = {row.id: row for row in [*session.program.assets, *presentation.supplemental_assets]}
        texts = {key: row.text for key, row in session.texts.items()}
        result = SceneView(location=state.location)
        # Request the existing talk intent. The interpreter owns the greeting's
        # once-only flag and all consequences; this projection writes nothing.
        if state.mode == 'explore' and district.pending_check is None and state.dialogue_actor is None:
            arrivals = {scene.speaker for scene in session.program.scenes
                        if scene.id in presentation.arrival_greetings
                        and scene.location == state.location and condition(scene.requires, state, session.program)
                        and state.actor_outcomes[scene.speaker] == 'alive'
                        and not state.flags[scene.greeting.seen_flag]}
            if len(arrivals) > 1:
                raise ValueError('presentation_ambiguous_arrival')
            result.arrival_actor = next(iter(arrivals), None)
        for binding in presentation.assets:
            request = requests[binding.request]
            if request.role == 'background' and state.location in request.subjects and lit:
                if result.background_url is not None:
                    raise ValueError('presentation_ambiguous_background')
                result.background_url = selected_url(binding, district.description.id, state)
            if request.role == 'portrait' and lit:
                for actor_id in district.speakers:
                    actor = session.actors[actor_id]
                    if (actor_id in request.subjects and actor.location == state.location
                            and state.actor_outcomes[actor_id] == 'alive'):
                        if actor_id in result.portraits:
                            raise ValueError('presentation_ambiguous_portrait')
                        result.portraits[actor_id] = binding.url
                        result.portrait_names[actor_id] = texts[actor.name.text_id]
        # Provide display names for every offered speaker even when the room is dark
        # or the actor has no portrait asset (e.g. Castellan Voryn Thale), while keeping
        # portrait_names strictly scoped to visible portraits.
        for actor_id in district.speakers:
            if actor_id in session.actors:
                result.speaker_names[actor_id] = texts[session.actors[actor_id].name.text_id]
        return result
