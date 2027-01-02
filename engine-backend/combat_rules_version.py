"""Hand-bumped combat replay rules version and mechanical-only replay digest (B6).

Replaces byte-for-byte source-file hashing (`*.py`) with an explicit version
constant compiled into the server so non-rules updates (UI, 3D models, sprites,
copy/icons, unrelated adventures, packaging without raw `.py` files) preserve
mid-fight manual saves and live combat checkpoints.

Bump `COMBAT_RULES_VERSION` ONLY when deterministic combat/decision replay
semantics change (AI policy, RNG call order, spell/status/movement/decision
mechanics, or replay event schemas). Never bump for presentation, UI, or
non-rules edits.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import asdict, is_dataclass
import hashlib
import json
from typing import Any, Literal

# 1 — B6, 26 December 2026.
# 2 — regional combat fixes, 28 December 2026: monster sheets, Bloodied swarm dice, prep
#     damage, causeway snares, Hold Person saves and aimed Lightning Bolts
#     (learnings/2026-12-28-regional-server-fixes.md).
# 3 — Castle Intrigue, 29 December 2026: the Vault-Anchor Charm also stops the Life Drain of
#     Specters and Wraiths, and a fight begun with the Solar-Prism Lantern counts as sunlit.
# 4 — C5 Tier 4 (Levels 13–20, Schema 14 L7–L9 spell slots, all 12 classes & subclasses
#     L13–L20 features, 7 Epic Boon feats) and 36 Level 7–9 SRD 5.2 spells, 1 January 2027.
# 5 — SRD 5.2.1 cutover (rules/SRD_CC_v5.2.1.pdf), Schema 15 magic-item registry, attunement,
#     charges & dawn recharge, elemental weapon bonuses, 42 item abilities, and barter/merchant ledger, 2 January 2027.
COMBAT_RULES_VERSION: int = 5
MECHANICAL_DIGEST_VERSION: int = 1

DISTRICT_LEGACY_DIGEST_KIND: Literal['district-manual-v1'] = 'district-manual-v1'
REGIONAL_LEGACY_DIGEST_KIND: Literal['regional-arena-v1'] = 'regional-arena-v1'
DISTRICT_MECHANICAL_DIGEST_KIND: Literal['district-mechanical-v1'] = 'district-mechanical-v1'
REGIONAL_MECHANICAL_DIGEST_KIND: Literal['regional-mechanical-v1'] = 'regional-mechanical-v1'

# Purely presentational Unit fields excluded so visual/tooltip edits never
# invalidate replay of mechanically identical combat state.
_UNIT_PRESENTATIONAL_FIELDS: frozenset[str] = frozenset({
    'effects',
    'projectile_asset',
    'projectile_style',
    'hover_z',
})


def combat_rules_fingerprint(version: int | None = None) -> str:
    """Deterministic 64-hex token for `COMBAT_RULES_VERSION` (works without `.py` files)."""
    ver = COMBAT_RULES_VERSION if version is None else version
    if type(ver) is not int or ver < 1:
        raise ValueError('invalid_combat_rules_version')
    return hashlib.sha256(f'combat-rules-v{ver}'.encode('utf-8')).hexdigest()


def canonical_json_value(value: Any) -> Any:
    """Hash-seed-independent canonical JSON structure (sets sorted, tuples as lists)."""
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, dict):
        return {
            str(k): canonical_json_value(v)
            for k, v in sorted(value.items(), key=lambda item: str(item[0]))
        }
    if isinstance(value, (set, frozenset)):
        normalized = [canonical_json_value(v) for v in value]
        return sorted(
            normalized,
            key=lambda item: json.dumps(item, sort_keys=True, separators=(',', ':'), ensure_ascii=False),
        )
    if isinstance(value, (list, tuple)):
        return [canonical_json_value(v) for v in value]
    if hasattr(value, 'model_dump'):
        return canonical_json_value(value.model_dump(mode='python'))
    if is_dataclass(value) and not isinstance(value, type):
        return canonical_json_value(asdict(value))
    if type(value).__repr__ is object.__repr__:
        # The default repr is a memory address, so a replay could never match it. An open
        # Uncanny Dodge holds such an object, the `Dice`; the RNG behind it is checked by itself.
        return type(value).__name__
    return repr(value)


def canonical_sha256_data(data: Any) -> str:
    payload = json.dumps(
        canonical_json_value(data),
        sort_keys=True,
        separators=(',', ':'),
        ensure_ascii=False,
        allow_nan=False,
    )
    return hashlib.sha256(payload.encode('utf-8')).hexdigest()


def _coord_list(coords: Any) -> list[list[int]]:
    if not coords:
        return []
    return sorted([int(x), int(y)] for x, y in coords)


def _playback_mechanical(item: Any) -> dict[str, Any] | None:
    if item is None:
        return None
    kind = getattr(item, 'kind', None)
    if kind == 'move':
        flight = getattr(item, 'flight_route', None)
        flight_path = (
            [[int(p.x), int(p.y), int(p.height_feet)] for p in flight.path]
            if flight is not None and getattr(flight, 'path', None)
            else None
        )
        award = getattr(item, 'award', None)
        award_data = (
            {
                'actor_id': getattr(award, 'actor_id', None),
                'feature': getattr(award, 'feature', None),
                'allowance': getattr(award, 'allowance', None),
                'spent': getattr(award, 'spent', None),
            }
            if award is not None
            else None
        )
        return {
            'kind': 'move',
            'id': int(getattr(item, 'id', 0)),
            'unit_id': str(getattr(item, 'unit_id', '')),
            'path': [[int(x), int(y)] for x, y in (getattr(item, 'path', None) or ())],
            'facings': list(getattr(item, 'facings', None) or ()),
            'free': bool(getattr(item, 'free', False)),
            'movement_kind': str(getattr(item, 'movement_kind', 'ordinary')),
            'cancellable': bool(getattr(item, 'cancellable', False)),
            'award': award_data,
            'flight_path': flight_path,
        }
    target_results = []
    for tr in getattr(item, 'target_results', None) or ():
        target_results.append({
            'unit_id': tr.unit_id,
            'outcome': tr.outcome,
            'damage': tr.damage,
            'damage_type': tr.damage_type,
            'heal': tr.heal,
            'critical': tr.critical,
            'downed': tr.downed,
            'save_success': tr.save_success,
        })
    origin = getattr(item, 'defender_origin', None)
    return {
        'kind': 'combat',
        'id': int(getattr(item, 'id', 0)),
        'attacker_id': str(getattr(item, 'attacker_id', '')),
        'defender_id': str(getattr(item, 'defender_id', '')),
        'attacker_facing': str(getattr(item, 'attacker_facing', '')),
        'defender_facing': str(getattr(item, 'defender_facing', '')),
        'outcome': str(getattr(item, 'outcome', '')),
        'damage': int(getattr(item, 'damage', 0)),
        'damage_type': str(getattr(item, 'damage_type', '')),
        'resolved': bool(getattr(item, 'resolved', False)),
        'delivery': str(getattr(item, 'delivery', '')),
        'd20': getattr(item, 'd20', None),
        'd20_total': getattr(item, 'd20_total', None),
        'target_ac': getattr(item, 'target_ac', None),
        'disadvantage': bool(getattr(item, 'disadvantage', False)),
        'advantage': bool(getattr(item, 'advantage', False)),
        'critical': bool(getattr(item, 'critical', False)),
        'ability_id': str(getattr(item, 'ability_id', '')),
        'heal': int(getattr(item, 'heal', 0)),
        'save_ability': getattr(item, 'save_ability', None),
        'save_dc': getattr(item, 'save_dc', None),
        'save_success': getattr(item, 'save_success', None),
        'target_ids': list(getattr(item, 'target_ids', None) or ()),
        'target_results': target_results,
        'opportunity': bool(getattr(item, 'opportunity', False)),
        'defender_origin': [origin.x, origin.y] if origin is not None else None,
        'defender_origin_height_feet': getattr(item, 'defender_origin_height_feet', None),
        'multiattack': bool(getattr(item, 'multiattack', False)),
        'block_attack': str(getattr(item, 'block_attack', '')),
    }


def _decision_view_mechanical(view: Any) -> dict[str, Any] | None:
    """Mechanical fields of PendingDecisionView (omits prose label/detail/icon/option labels)."""
    if view is None:
        return None
    return {
        'id': view.id,
        'unit_id': view.unit_id,
        'trigger_unit_id': view.trigger_unit_id,
        'pool': view.pool,
        'options': [
            {
                'id': opt.id,
                'target_id': opt.target_id,
                'target': [opt.target.x, opt.target.y] if opt.target is not None else None,
            }
            for opt in (view.options or ())
        ],
        'allocations': [
            {
                'unit_id': alloc.unit_id,
                'maximum': alloc.maximum,
                'recommended': alloc.recommended,
            }
            for alloc in (view.allocations or ())
        ],
    }


def _decision_value_mechanical(value: Any, *, depth: int = 0) -> Any:
    """Summarize mechanical values inside `_decision_data` without live Python object identity."""
    if depth > 4:
        return '<max_depth>'
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, (list, tuple)):
        return [_decision_value_mechanical(v, depth=depth + 1) for v in value]
    if isinstance(value, (set, frozenset)):
        items = [_decision_value_mechanical(v, depth=depth + 1) for v in value]
        return sorted(
            items,
            key=lambda item: json.dumps(item, sort_keys=True, separators=(',', ':'), ensure_ascii=False),
        )
    if isinstance(value, dict):
        out = {}
        for k, v in sorted(value.items(), key=lambda item: str(item[0])):
            sk = str(k)
            # Skip live RNG wrappers or UI-only prose labels/details.
            if sk in ('dice', 'label', 'detail', 'icon'):
                continue
            out[sk] = _decision_value_mechanical(v, depth=depth + 1)
        return out
    # Unit reference: identify stably by id + position + hp.
    if hasattr(value, 'id') and hasattr(value, 'controller') and hasattr(value, 'hp') and hasattr(value, 'position'):
        return {
            'unit_ref': value.id,
            'hp': value.hp,
            'pos': [value.position.x, value.position.y, value.position.z],
        }
    # AbilitySpec or similar catalog object: identify by id + slot_level.
    if hasattr(value, 'id') and hasattr(value, 'cost') and hasattr(value, 'slot_level'):
        return {'ability_ref': value.id, 'slot_level': value.slot_level}
    # PendingMove / PendingCombat inside decision payload.
    if getattr(value, 'kind', None) in ('move', 'combat') and hasattr(value, 'id'):
        return _playback_mechanical(value)
    if hasattr(value, 'model_dump'):
        return canonical_json_value(value.model_dump(mode='python'))
    if is_dataclass(value) and not isinstance(value, type):
        # Avoid recursing into deeply nested live Unit objects via asdict().
        fields = getattr(value, '__dataclass_fields__', {})
        return {
            name: _decision_value_mechanical(getattr(value, name), depth=depth + 1)
            for name in sorted(fields)
            if name not in ('dice', 'label', 'detail', 'icon')
        }
    return type(value).__name__


def _decision_data_mechanical(data: Any) -> dict[str, Any]:
    if not isinstance(data, dict) or not data:
        return {}
    return _decision_value_mechanical(data, depth=0)


def _tactical_resume_mechanical(resume: Any) -> dict[str, Any] | None:
    if not isinstance(resume, dict):
        return None
    action = resume.get('action')
    moved = resume.get('moved') or {}
    moved_norm = {}
    for uid, placement in sorted(moved.items()):
        if isinstance(placement, tuple) and placement:
            pos = placement[0]
            pos_val = [pos.x, pos.y, pos.z] if hasattr(pos, 'x') else canonical_json_value(pos)
            moved_norm[str(uid)] = [pos_val, *[canonical_json_value(p) for p in placement[1:]]]
    answers = []
    for entry in resume.get('answers') or ():
        if isinstance(entry, tuple) and len(entry) == 2:
            sig, choice = entry
            answers.append([_decision_value_mechanical(sig, depth=1), canonical_json_value(choice)])
    return {
        'kind': resume.get('kind'),
        'custom': bool(resume.get('custom', False)),
        'action': action.model_dump(mode='python') if hasattr(action, 'model_dump') else canonical_json_value(action),
        'answers': answers,
        'signature': _decision_value_mechanical(resume.get('signature'), depth=1),
        'moved': moved_norm,
    }


def _unit_mechanical(unit: Any) -> dict[str, Any]:
    return unit.model_dump(mode='python', exclude=_UNIT_PRESENTATIONAL_FIELDS)


def mechanical_combat_snapshot(game: Any, *, actual_areas: list[Any] | None = None) -> dict[str, Any]:
    """Extract canonical mechanical combat state from a `GameSession`.

    Covers ALL units (including unseen enemies and summons), full initiative,
    terrain, turn latches, active and queued playback, active and queued
    decisions, `_decision_data`, and `_tactical_resume`, while omitting
    presentational copy (`combat_log`, action labels/descriptions/reasons,
    decision prose/icons, `playback_epoch`).
    """
    attack_actions = {
        str(uid): int(getattr(budget, 'remaining', 0))
        for uid, budget in sorted((getattr(game, '_attack_actions', None) or {}).items())
    }
    spell_slot_turn = getattr(game, '_spell_slot_turn', None)
    paid_casts = sorted(str(uid) for uid in (getattr(spell_slot_turn, 'paid_casts', None) or ()))
    mech_cover = {
        f'{k[0]},{k[1]}' if isinstance(k, tuple) else str(k): canonical_json_value(v)
        for k, v in sorted(
            (getattr(game, 'mechanical_cover', None) or {}).items(),
            key=lambda item: str(item[0]),
        )
    }
    move_earth_heights = {
        f'{k[0]},{k[1]}' if isinstance(k, tuple) else str(k): v
        for k, v in sorted(
            (getattr(game, 'move_earth_heights', None) or {}).items(),
            key=lambda item: str(item[0]),
        )
    }
    decision_queue = [
        {
            'view': _decision_view_mechanical(view),
            'data': _decision_data_mechanical(payload),
        }
        for view, payload in (getattr(game, '_decision_queue', None) or ())
    ]
    areas = (
        [canonical_json_value(a) for a in actual_areas]
        if actual_areas is not None
        else [
            canonical_json_value(area)
            for uid in sorted(game.units)
            for area in (getattr(game.units[uid], 'area_effects', None) or ())
        ]
    )
    return {
        'digest_version': MECHANICAL_DIGEST_VERSION,
        'grid': {
            'width': int(game.grid.width),
            'height': int(game.grid.height),
            'difficult_terrain': _coord_list(getattr(game, 'difficult_terrain', None)),
            'water_tiles': _coord_list(getattr(game, 'water_tiles', None)),
            'void_tiles': _coord_list(getattr(game, 'void_tiles', None)),
            'elevation_tiles': _coord_list(getattr(game, 'elevation_tiles', None)),
            'cover_tiles': _coord_list(getattr(game, 'cover_tiles', None)),
            'mechanical_cover': mech_cover,
            'underwater': bool(getattr(game, 'underwater', False)),
            'underwater_depth_feet': int(getattr(game, 'underwater_depth_feet', 0)),
            'rough_water': bool(getattr(game, 'rough_water', False)),
            'arena_dark': bool(getattr(game, 'arena_dark', False)),
            'lantern_ids': sorted(str(x) for x in (getattr(game, 'lantern_ids', None) or ())),
        },
        'units': {uid: _unit_mechanical(game.units[uid]) for uid in sorted(game.units)},
        'areas': areas,
        'visibility': {
            'discovered_cells': _coord_list(getattr(game, 'discovered_cells', None)),
            'visible_cells': (
                None
                if getattr(game, 'visible_cells', None) is None
                else _coord_list(game.visible_cells)
            ),
            'visible_unit_ids': sorted(str(x) for x in (getattr(game, 'visible_unit_ids', None) or ())),
        },
        'turn': {
            'round_number': int(getattr(game, 'round_number', 0)),
            'active_side': str(getattr(game, 'active_side', 'player')),
            'active_unit_id': getattr(game, 'active_unit_id', None),
            'selected_unit_id': getattr(game, 'selected_unit_id', None),
            'initiative_order': list(getattr(game, 'initiative_order', None) or ()),
            'initiative_counts': {
                str(k): v for k, v in sorted((getattr(game, 'initiative_counts', None) or {}).items())
            },
            'initiative_rolls': {
                str(k): canonical_json_value(v)
                for k, v in sorted((getattr(game, 'initiative_rolls', None) or {}).items())
            },
            'initiative_index': int(getattr(game, 'initiative_index', 0)),
            'initiative_ties': canonical_json_value(getattr(game, 'initiative_ties', None) or []),
            'surprised_unit_ids': sorted(str(x) for x in (getattr(game, 'surprised_unit_ids', None) or ())),
            'deployment_pending': bool(getattr(game, 'deployment_pending', False)),
            'deployment_zone': _coord_list(getattr(game, 'deployment_zone', None)),
            'combat_over': bool(getattr(game, 'combat_over', False)),
            'combat_surrendered': bool(getattr(game, 'combat_surrendered', False)),
            'combat_wiped': bool(getattr(game, 'combat_wiped', False)),
            'ai_policy': str(getattr(game, 'ai_policy', '')),
            'arena_encounter_id': getattr(game, 'arena_encounter_id', None),
            'armed_action_id': getattr(game, 'armed_action_id', None),
            'selected_target_ids': list(getattr(game, 'selected_target_ids', None) or ()),
            'cast_slot_level': getattr(game, 'cast_slot_level', None),
            'status_aim': canonical_json_value(getattr(game, 'status_aim', None)),
        },
        'latches': {
            'sneak_used': sorted(str(x) for x in (getattr(game, '_sneak_used_this_turn', None) or ())),
            'savage_used': sorted(str(x) for x in (getattr(game, '_savage_used_this_turn', None) or ())),
            'resistance_used': sorted(str(x) for x in (getattr(game, '_resistance_used_this_turn', None) or ())),
            'pending_ai_bonus_hide': sorted(str(x) for x in (getattr(game, '_pending_ai_bonus_hide', None) or ())),
            'attack_actions': attack_actions,
            'paid_casts': paid_casts,
            'fear_turn': canonical_json_value(getattr(game, '_fear_turn', None)),
            'fear_ended': sorted(str(x) for x in (getattr(game, '_fear_ended', None) or ())),
            'fear_walk_ids': sorted(int(x) for x in (getattr(game, '_fear_walk_ids', None) or ())),
            'web_turn_serial': int(getattr(game, 'web_turn_serial', 0)),
            'undertow_remaining': int(getattr(game, 'undertow_remaining', 0)),
            'undertow_unit_id': getattr(game, 'undertow_unit_id', None),
            'move_earth_heights': move_earth_heights,
            'move_earth_unstable': _coord_list(getattr(game, 'move_earth_unstable', None)),
            'move_earth_changes': canonical_json_value(getattr(game, 'move_earth_changes', None) or []),
            'cultist_fled': bool(getattr(game, 'cultist_fled', False)),
            'pillar_blessing_active': bool(getattr(game, '_pillar_blessing_active', False)),
            'plant_departure': canonical_json_value(getattr(game, 'plant_departure', None)),
            'recall_departure': getattr(game, 'recall_departure', None),
            'w4_beast_parley_attempted': bool(getattr(game, 'w4_beast_parley_attempted', False)),
            'w4_beast_parley_won': bool(getattr(game, 'w4_beast_parley_won', False)),
            'w4_food_offered': bool(getattr(game, 'w4_food_offered', False)),
            'w4_continual_flame_casts': int(getattr(game, 'w4_continual_flame_casts', 0)),
            'interaction_loot': canonical_json_value(getattr(game, 'interaction_loot', None) or {}),
            'environment_events': list(getattr(game, 'environment_events', None) or ()),
        },
        'playback': {
            'seq': int(getattr(game, '_playback_seq', 0)),
            'pending': _playback_mechanical(getattr(game, '_pending', None)),
            'queue': [_playback_mechanical(item) for item in (getattr(game, '_playback_queue', None) or ())],
        },
        'decisions': {
            'seq': int(getattr(game, '_decision_seq', 0)),
            'pending': _decision_view_mechanical(getattr(game, 'pending_decision', None)),
            'data': _decision_data_mechanical(getattr(game, '_decision_data', None)),
            'queue': decision_queue,
            'tactical_resume': _tactical_resume_mechanical(getattr(game, '_tactical_resume', None)),
        },
    }


def mechanical_combat_snapshot_for_work(session: Any, work: Any) -> dict[str, Any] | None:
    """Capture mechanical combat state on a deep copy without mutating live session/work.

    Runs the same visibility/discovery refresh as `_combat_state_for_work` on the
    copy so live captures and isolated replays observe identical visibility sets.
    """
    if work.game is None:
        return None
    if not any(row.location == work.state.location for row in session.program.measured_scenes):
        probe = deepcopy(work.game)
        probe.to_state()
        return mechanical_combat_snapshot(probe)
    cloned = deepcopy(work)
    state, game = cloned.state, cloned.game
    from game_botanical_scene_elapsed import (
        actual_current_source_areas,
        bind_native_combat_resources,
        native_elapsed_projection,
    )
    with native_elapsed_projection(session, work, cloned):
        if getattr(game, '_authored_object_owner', None) is not None:
            from dataclasses import replace
            game._authored_object_owner = replace(
                game._authored_object_owner,
                program=session.program,
                state=state,
            )
            from adventure.botanical_object_burning import bind_authored_object_burning
            bind_authored_object_burning(game, session.program, cloned)
        if game.botanical_context is not None:
            game.bind_monster_web_state(session.program, state)
        from game_botanical_scene_runtime import bind_scene_runtime
        bind_scene_runtime(game, session.program, cloned)
        bind_native_combat_resources(session.program, cloned, game)
        game.to_state()
        areas = [area for _, area in actual_current_source_areas(game)]
        return mechanical_combat_snapshot(game, actual_areas=areas)


def mechanical_pending_revival_snapshot(revival: Any) -> dict[str, Any]:
    """Mechanical fields for an open quiet Revivify spirit consent decision."""
    pending: dict[str, Any] = {
        'revivify': revival._decision_data['attempt'].model_dump(),
        'decision': _decision_view_mechanical(revival.pending_decision),
    }
    frame = getattr(revival, '_quiet_revival_frame', None)
    if frame is not None:
        from game_c5_revivify_quiet_scene import QuietSceneRevivalFrame
        if type(frame) is not QuietSceneRevivalFrame:
            raise ValueError('quiet_revival_typed_server_offer_required')
        pending['quiet_scene'] = frame.model_dump()
    return pending


def mechanical_regional_snapshot(ctx: Any) -> dict[str, Any]:
    """Extract canonical mechanical regional combat context + arena snapshot on a copy."""
    if ctx is None or getattr(ctx, 'game', None) is None:
        raise ValueError('live_checkpoint_requires_active_regional_combat')
    from adventure.campaign_state import RandomState
    probe = deepcopy(ctx.game)
    probe.to_state()
    return {
        'arc': ctx.arc,
        'encounter_id': ctx.encounter_id,
        'can_retreat_bluff': bool(ctx.can_retreat_bluff),
        'can_withdraw': bool(ctx.can_withdraw),
        'sunlight_active': bool(ctx.sunlight_active),
        'coven_ward_active': bool(ctx.coven_ward_active),
        'mode': ctx.mode,
        'holmgang_leader_id': ctx.holmgang_leader_id,
        'arena': mechanical_combat_snapshot(probe),
        'arena_rng': RandomState.capture(ctx.game.rng.getstate()).model_dump(mode='python'),
    }
