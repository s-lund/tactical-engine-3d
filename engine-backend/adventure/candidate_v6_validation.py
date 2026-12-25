"""Bounded v6 semantic checks; old projection checks never certify new support.

SRD_CC_v5.2.pdf: Creature Size/Space p16, Awakened Tree p257, Giant Spider
pp350–351; reviewed botanical G1 geometry and authored world adaptations.
No runtime registration, State migration, resource mutation or disk writes.
See NOTICE.
"""
from __future__ import annotations

from collections import Counter
from collections.abc import Mapping
from inspect import signature
from typing import TYPE_CHECKING, Protocol

from adventure import candidate as v1
from adventure import candidate_v2 as v2
from adventure import candidate_v5 as v5
from adventure import candidate_v6 as c
from adventure.candidate_validation import CandidateError, walk
from adventure.candidate_v2_validation import TABLES
from adventure.candidate_v5_validation import validate_candidate_v5
from deployment import deployment_origin, deployment_tiles

if TYPE_CHECKING:
    from adventure.district import Work


class OperationHandler(Protocol):
    def __call__(self, work: Work, definition: c.HeroOperation,
                 intent: c.HeroOperationIntent) -> c.OperationSettlement: ...


def _botanical_registry():
    # The actual separately reviewed module must exist in the integration base.
    # A missing dependency is a loud release failure, never a fake resolver.
    from srd.monsters_v6 import V6_BLOCKS, resolve
    return V6_BLOCKS, resolve


def resolve_creature_v6(reference):
    """Resolve the exact reference from real source registries; no similar-name fallback."""
    from adventure.candidate_validation import CREATURE_VARIANTS
    from srd.monsters import BLOCKS
    from srd.monsters_v5 import V5_BLOCKS
    botanical, resolve = _botanical_registry()
    if isinstance(reference, v1.ExactCreature):
        if reference.srd_ref in botanical:
            return resolve(reference.srd_ref)
        block = V5_BLOCKS.get(reference.srd_ref) or BLOCKS.get(reference.srd_ref)
        if block is None:
            raise ValueError(f'Unresolved exact SRD 5.2 creature: {reference.srd_ref}')
        return block
    if reference.variant not in CREATURE_VARIANTS:
        raise ValueError(f'Unsupported reviewed creature variant: {reference.variant}')
    return None  # The unchanged v5 validator proves this exact variant.


def _footprint(reference):
    block = resolve_creature_v6(reference)
    if block is None:
        return 1
    return getattr(block, 'footprint_squares', {'large': 2, 'huge': 3, 'gargantuan': 4}.get(block.size, 1))


def _cells(x, y, size):
    return {(x + dx, y + dy) for dx in range(size) for dy in range(size)}


def geometry_issues(encounter: c.Encounter, path='$.encounter') -> list[str]:
    """Validate real stand surfaces and whole footprints, separately from projection."""
    issues = []
    geometry = encounter.geometry
    all_cells = {(x, y) for x in range(encounter.width) for y in range(encounter.height)}
    surface_keys = [(row.x, row.y) for row in geometry.surfaces]
    blocked_keys = [(row.x, row.y) for row in geometry.blocked_cells]
    surfaces = {(row.x, row.y): row.height_feet for row in geometry.surfaces}
    blocked = set(blocked_keys)
    if len(surface_keys) != len(surfaces) or len(blocked_keys) != len(blocked):
        issues.append(f'{path}.geometry: duplicate surface or blocked cell')
    if set(surfaces) & blocked or set(surfaces) | blocked != all_cells:
        issues.append(f'{path}.geometry: surfaces and blocked cells must partition the actual arena')
    if geometry.ceiling_feet is not None and any(height >= geometry.ceiling_feet for height in surfaces.values()):
        issues.append(f'{path}.geometry: every stand surface requires clearance below the ceiling')
    zone = deployment_tiles(deployment_origin(encounter.width, encounter.height,
                                              encounter.deployment, encounter.approach))
    if not zone <= set(surfaces) or len({surfaces[cell] for cell in zone if cell in surfaces}) != 1:
        issues.append(f'{path}.geometry: the whole backend 3×3 deployment zone must have one unblocked support height')
    occupied = set()
    for index, combatant in enumerate(encounter.combatants):
        where = f'{path}.combatants[{index}]'
        try:
            size = _footprint(combatant.creature)
            block = resolve_creature_v6(combatant.creature)
        except ValueError as exc:
            issues.append(f'{where}.creature: {exc}')
            continue
        footprint = _cells(combatant.x, combatant.y, size)
        if not footprint <= set(surfaces):
            issues.append(f'{where}: full {size}×{size} footprint must fit unblocked stand surfaces')
        elif len({surfaces[cell] for cell in footprint}) != 1:
            issues.append(f'{where}: full footprint cannot straddle support heights')
        if footprint & occupied:
            issues.append(f'{where}: full creature footprints overlap')
        if footprint & zone:
            issues.append(f'{where}: full footprint intersects reserved deployment zone')
        occupied |= footprint
        if getattr(block, 'common_and_another_language', False):
            from srd.character import STANDARD_LANGUAGES
            from srd.c1_support import RARE_LANGUAGES
            if combatant.second_language not in set((*STANDARD_LANGUAGES, *RARE_LANGUAGES)) - {'common'}:
                issues.append(f'{where}.second_language: Awakened Tree requires a supported distinct language')
        elif combatant.second_language is not None:
            issues.append(f'{where}.second_language: this source creature has no authored extra language')
        if block is not None and Counter(combatant.recoverable_gear) - Counter(block.gear):
            issues.append(f'{where}.recoverable_gear: gear absent from the actual source block')
    link_ids = [link.id for link in geometry.climb_links]
    if len(link_ids) != len(set(link_ids)):
        issues.append(f'{path}.geometry.climb_links: duplicate link ID')
    for index, link in enumerate(geometry.climb_links):
        where = f'{path}.geometry.climb_links[{index}]'
        a, b = (link.start.x, link.start.y), (link.end.x, link.end.y)
        start, end = _cells(*a, link.footprint), _cells(*b, link.footprint)
        if not start <= set(surfaces) or not end <= set(surfaces):
            issues.append(f'{where}: both full endpoint footprints require unblocked surfaces')
            continue
        start_heights, end_heights = {surfaces[p] for p in start}, {surfaces[p] for p in end}
        if len(start_heights) != 1 or len(end_heights) != 1:
            issues.append(f'{where}: an endpoint footprint straddles heights')
            continue
        vertical = abs(next(iter(start_heights)) - next(iter(end_heights)))
        horizontal = 5 * max(abs(a[0] - b[0]), abs(a[1] - b[1]))
        if (vertical != link.vertical_feet or horizontal != link.horizontal_feet
                or link.normal_cost_feet != horizontal + 2 * vertical
                or link.climb_cost_feet != horizontal + vertical
                or (link.footprint, horizontal) not in {(1, 5), (2, 10)}):
            issues.append(f'{where}: link geometry and normal/Climb-Speed costs disagree')
        columns = set(link.swept_columns)
        if (len(columns) != len(link.swept_columns) or columns != {x for x, _ in start | end}
                or a[0] != b[0]):
            issues.append(f'{where}.swept_columns: must match the actual vertical full-footprint handhold columns')
        swept = {(x, y) for x in columns for y in range(min(a[1], b[1]), max(a[1], b[1]) + link.footprint)}
        if not swept <= set(surfaces):
            issues.append(f'{where}: swept full-footprint columns are blocked or out of bounds')
    return issues


def _rewrite(value):
    if isinstance(value, list):
        return [_rewrite(row) for row in value]
    if not isinstance(value, dict):
        return value
    if value.get('op') in {'confirmed_party_level', 'span_phase'}:
        return {'op': 'always'}  # Conservative old reachability only.
    return {key: _rewrite(row) for key, row in value.items()}


def v5_projection(ir: c.Candidate) -> v5.Candidate:
    """Old compatibility checks with new constructs explicitly neutralized."""
    botanical, _ = _botanical_registry()
    data = ir.model_dump(mode='python')
    data.update(schema_version=5, profile='authored-district-v5', entry_level=min(ir.entry_level, 4))
    for key in ('personal_supplies', 'authored_spans', 'authored_objects'):
        data.pop(key)
    object_containers = {row.container for row in ir.authored_objects}
    for container in data['containers']:
        if container['id'] in object_containers:
            # v2 noise_locations deliberately excludes the encounter's own
            # location. The v6 object checks prove same-location noise before
            # this legacy-only projection; no old force consumer is admitted.
            container['force']['noise'] = None
    for encounter in data['encounters']:
        encounter.pop('geometry')
        for combatant in encounter['combatants']:
            combatant.pop('second_language')
            if combatant['creature'].get('srd_ref') in botanical:
                combatant['creature'] = {'kind': 'srd', 'srd_ref': 'Zombie'}
                combatant['recoverable_gear'] = []
    for action in data['actions']:
        resolution = action['resolution']
        if resolution['kind'] == 'hero_operation':
            # Preserve both declared outcome branches for legacy producer checks.
            action['resolution'] = dict(kind='skill_check', attempt=f"{action['id']}.v6_projection",
                ability='dexterity', skill='sleight_of_hand', dc=10,
                policy='selected_living_hero_once_per_party',
                success=resolution['success'], failure=resolution['failure'])
    return v5.Candidate.model_validate(_rewrite(data))


def validate_operation_bindings(ir: c.Candidate, handlers: Mapping[str, OperationHandler] | None):
    """Actual load/admit requires callable handlers; the author cannot declare support."""
    handlers = handlers or {}
    issues = []
    for action in ir.actions:
        if not isinstance(action.resolution, c.HeroOperation):
            continue
        key = action.resolution.operation.op
        handler = handlers.get(key)
        if not callable(handler):
            issues.append(f'$.actions[{action.id}]: operation {key!r} has no actual callable consumer')
            continue
        try:
            signature(handler).bind(None, action.resolution, c.HeroOperationIntent())
        except (TypeError, ValueError):
            issues.append(f'$.actions[{action.id}]: operation {key!r} has an incompatible consumer signature')
    if issues:
        raise CandidateError(issues)


def admit_candidate_v6(ir: c.Candidate, *, operation_handlers=None, runtime_admission=None) -> None:
    """The integrator's concrete composition/condition/geometry admission is required.

    A supplied function must actually check installed consumers. Its callable
    type is necessary transport validation, not proof that an empty body works;
    separate reviewed integration and runtime tests establish that evidence.
    This API deliberately has no author-controlled capability registry.
    """
    validate_operation_bindings(ir, operation_handlers)
    if not callable(runtime_admission):
        raise CandidateError(['$.profile: concrete v6 runtime admission is not installed'])
    try:
        signature(runtime_admission).bind(ir, operation_handlers or {})
    except (TypeError, ValueError) as exc:
        raise CandidateError(['$.profile: incompatible concrete v6 runtime admission signature']) from exc
    if runtime_admission(ir, operation_handlers or {}) is not None:
        raise CandidateError(['$.profile: concrete admission must validate or refuse, not advertise a support flag'])


def validate_operation_intent(definition: c.HeroOperation, intent: c.HeroOperationIntent) -> None:
    """Reject malformed transport before the real handler checks state/resources/range."""
    operation = definition.operation
    expected = {'transaction_id'}
    if isinstance(operation, c.SelectedHero):
        expected.add('hero_id')
        if intent.hero_id is None:
            raise ValueError('Choose an actual party hero for this operation.')
    if isinstance(operation, c.DamageAuthoredObject | c.FreeRetainedWeb):
        expected.add('attack')
        if intent.attack is None:
            raise ValueError('Choose an actual source attack or supported object spell.')
        if isinstance(operation, c.DamageAuthoredObject) and not isinstance(intent.attack, c.HeldWeapon):
            raise ValueError('The authored cabinet requires a suitable held melee weapon.')
    if isinstance(operation, c.FreeRetainedWeb | c.ApproachRetainedWeb):
        expected.add('object_id')
        if intent.object_id is None or not intent.object_id.startswith('web.bmb.'):
            raise ValueError('Choose an actual retained monster Web object.')
    if isinstance(operation, c.ApproachRetainedWeb):
        expected.add('path')
        if intent.path is None or len(intent.path) < 2:
            raise ValueError('Choose the exact offered full-footprint approach path.')
    for field in ('hero_id', 'object_id', 'attack', 'path', 'transaction_id'):
        if field not in expected and getattr(intent, field) is not None:
            raise ValueError(f'{field} is not an argument of {operation.op}.')


def confirmed_party_level(party, level=5) -> bool:
    """Read the real portable bag; no construction, XP grants or resource mutation."""
    from adventure.progression import advancement_cap
    from models import CharacterRecord, Unit
    from srd.spell_access import validate
    if type(level) is not int or level != 5:
        raise ValueError('Only the reviewed confirmed level-five predicate is available.')
    units, records = party.units, party.records
    if not 1 <= len(units) <= 4 or set(units) != set(records):
        return False
    for key, unit in units.items():
        record = records[key]
        if (not isinstance(unit, Unit) or not isinstance(record, CharacterRecord)
                or key != unit.id or key != record.id or advancement_cap(unit) != 5
                or unit.class_level != 5 or record.class_level != 5 or unit.proficiency_bonus != 3
                or record.class_id != unit.class_kit or record.subclass != unit.subclass
                or not unit.level_four_feat or unit.level_four_feat != record.level_four_feat):
            return False
        fields = ('strength', 'dexterity', 'constitution', 'intelligence', 'wisdom', 'charisma',
            'skills', 'tools', 'expertise_skills', 'languages', 'rogue_language', 'mastery_weapons',
            'metamagic_choices', 'style_choice_level', 'fighting_style', 'divine_order', 'primal_order')
        if any(getattr(unit, field) != getattr(record, field) for field in fields):
            return False
        if unit.class_kit == 'sorcerer':
            from srd.c1_choices import METAMAGIC
            if len(unit.metamagic_choices) != 2 or len(set(unit.metamagic_choices)) != 2 or not set(unit.metamagic_choices) <= set(METAMAGIC):
                return False
        if unit.class_kit == 'rogue' and not unit.rogue_language:
            return False
        if unit.class_kit in {'cleric', 'sorcerer'}:
            if (unit.spell_selection is None or unit.spell_selection_level != 5
                    or record.spell_selection_level != 5 or unit.spell_selection != record.spell_selection):
                return False
            try:
                validate(unit.class_kit, 5, unit.spell_selection, divine_order=unit.divine_order,
                    primal_order=unit.primal_order, fighting_style=unit.fighting_style)
            except ValueError:
                return False
    return True


def new_own_state_issues(value, own_spans: set[str], path: str) -> list[str]:
    """Preserve v5 own-state-only contexts before neutralizing new predicates."""
    issues = []
    for where, node in walk(value, path):
        if isinstance(node, c.ConfirmedPartyLevel):
            issues.append(f'{where}: may read only this package\'s own declared state; party level is not owned state')
        elif isinstance(node, c.SpanPhase) and node.span not in own_spans:
            issues.append(f'{where}.span: must read a declared own span')
    return issues


def validate_candidate_v6(ir: c.Candidate, catalog) -> None:
    """Static contract checks only; load/admit separately proves consumer bindings."""
    issues = []
    tables = ('personal_supplies', 'authored_spans', 'authored_objects')
    old_ids = {row.id for table in (*TABLES, 'imported_descriptions') for row in getattr(ir, table)}
    imported_locations = {row.id for extension in ir.extends for row in extension.locations}
    locations = {row.id for row in ir.locations} | imported_locations
    own_locations = {row.id for row in ir.locations}
    sources = {row.id for row in ir.sources}
    supplies = {row.id: row for row in ir.personal_supplies}
    spans = {row.id: row for row in ir.authored_spans}
    objects = {row.id: row for row in ir.authored_objects}
    containers = {row.id: row for row in ir.containers}
    encounters = {row.id: row for row in ir.encounters}
    items = {row.id: row for row in ir.items}
    item_sources = {row.id: row for row in ir.item_sources}
    new_ids = [row.id for table in tables for row in getattr(ir, table)]
    if len(new_ids) != len(set(new_ids)) or set(new_ids) & old_ids:
        issues.append('$.v6_tables: IDs must be unique across all declared tables')
    object_containers = [row.container for row in ir.authored_objects]
    if len(object_containers) != len(set(object_containers)):
        issues.append('$.authored_objects: one actual container may have only one HP-owned object definition')
    for table in tables:
        for index, row in enumerate(getattr(ir, table)):
            for evidence in row.evidence:
                if evidence.source not in sources:
                    issues.append(f'$.{table}[{index}].evidence: unknown input source')
    for index, supply in enumerate(ir.personal_supplies):
        if supply.location not in locations:
            issues.append(f'$.personal_supplies[{index}].location: unknown own/imported location')
    for index, span in enumerate(ir.authored_spans):
        if (len(set(span.endpoints)) != 2 or not set(span.endpoints) <= own_locations
                or len(set(span.detour_locations)) != 2 or not set(span.detour_locations) <= own_locations):
            issues.append(f'$.authored_spans[{index}]: distinct endpoints/detour locations must be owned')
        route_edges = [{route.start, route.end} for route in ir.routes]
        if set(span.endpoints) not in route_edges:
            issues.append(f'$.authored_spans[{index}]: no declared route crosses these endpoints')
    for index, obj in enumerate(ir.authored_objects):
        container, noise = containers.get(obj.container), encounters.get(obj.noise_encounter)
        if (obj.location not in own_locations or container is None or container.location != obj.location
                or noise is None or obj.location not in {noise.location, *noise.noise_locations}):
            issues.append(f'$.authored_objects[{index}]: object/container/noise must resolve at the actual location')
        key = item_sources.get(obj.key_source)
        if obj.key_item not in items or key is None or key.item != obj.key_item:
            issues.append(f'$.authored_objects[{index}].key_source: must contain the actual required declared key item')
        if container is not None:
            if container.contents_policy != 'take_action':
                issues.append(f'$.authored_objects[{index}].container: opening must leave contents for separate optional collection')
            if container.force.noise is None or container.force.noise.encounter != obj.noise_encounter:
                issues.append(f'$.authored_objects[{index}].noise_encounter: actual previewed container noise must match')
        if Counter(obj.immunities) != Counter(('poison', 'psychic')):
            issues.append(f'$.authored_objects[{index}].immunities: exact object immunities required')
    for index, encounter in enumerate(ir.encounters):
        issues.extend(geometry_issues(encounter, f'$.encounters[{index}]'))
    for index, row in enumerate(ir.imported_descriptions):
        for variant_index, variant in enumerate(row.variants):
            issues.extend(new_own_state_issues(variant.when, set(spans),
                f'$.imported_descriptions[{index}].variants[{variant_index}].when'))
    for index, location in enumerate(ir.locations):
        if location.rest is not None and location.rest.requires is not None:
            issues.extend(new_own_state_issues(location.rest.requires, set(spans),
                f'$.locations[{index}].rest.requires'))
    for path, node in walk(ir):
        if isinstance(node, c.SpanPhase) and node.span not in spans:
            issues.append(f'{path}.span: unknown declared span')
        if isinstance(node, v2.ForceContainer) and node.container in object_containers:
            issues.append(f'{path}: an HP-owned object cannot use the legacy no-roll force operation')
    for index, action in enumerate(ir.actions):
        if not isinstance(action.resolution, c.HeroOperation):
            continue
        where, operation = f'$.actions[{index}]', action.resolution.operation
        if action.duration_rounds or action.trigger != 'player' or action.mirror_of is not None or action.navigation is not None:
            issues.append(f'{where}: a real HeroOperation owns settlement/time and cannot be mirrored, navigated or triggered by combat completion')
        if action.once and not isinstance(operation, c.UnlockContainer | c.SurveyDetour):
            issues.append(f'{where}.once: real purchases, prepared retries and actual attack/approach rounds cannot be globally once-only')
        if isinstance(operation, c.PurchasePersonalSupply):
            row = supplies.get(operation.supply)
            if row is None or row.location != action.location:
                issues.append(f'{where}: unknown supply or wrong purchase location')
        elif isinstance(operation, c.ScoutSpan | c.AttemptRepair | c.PrepareRepairRetry | c.SurveyDetour):
            row = spans.get(operation.span)
            allowed = row.detour_locations if row and isinstance(operation, c.SurveyDetour) else row.endpoints if row else []
            if row is None or action.location not in allowed:
                issues.append(f'{where}: unknown span or operation at the wrong endpoint/detour')
        elif isinstance(operation, c.UnlockContainer):
            row = containers.get(operation.container)
            key = item_sources.get(operation.key_source)
            bound_objects = [obj for obj in ir.authored_objects if obj.container == operation.container]
            if (row is None or row.location != action.location or key is None or len(bound_objects) != 1
                    or bound_objects[0].key_source != operation.key_source):
                issues.append(f'{where}: unknown container/key source or wrong unlock location')
        elif isinstance(operation, c.DamageAuthoredObject):
            row = objects.get(operation.object)
            if row is None or row.location != action.location:
                issues.append(f'{where}: unknown authored object or wrong damage location')
        elif isinstance(operation, c.FreeRetainedWeb | c.ApproachRetainedWeb):
            row = encounters.get(operation.encounter)
            if (row is None or row.location != action.location
                    or not any(getattr(resolve_creature_v6(unit.creature), 'web', None) is not None for unit in row.combatants)):
                issues.append(f'{where}: retained Web operation requires its actual Web-producing encounter location')
    if issues:
        raise CandidateError(issues)
    validate_candidate_v5(v5_projection(ir), catalog)
