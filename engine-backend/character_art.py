"""Indexed appearances never author character mechanics."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def appearance_options():
    manifest = json.loads((ROOT / 'assets_index.json').read_text(encoding='utf-8'))
    bindings = {}
    for path, meta in manifest.items():
        for binding in meta.get('frontend_bindings', []):
            key = (binding['group'], binding['id'], binding.get('pose'))
            bindings[key] = path
    result = []
    for (group, kind, pose), path in bindings.items():
        if group != 'IDLE' or not path.startswith('sprites/characters/player/'):
            continue
        required = [bindings.get(('POSES', kind, p)) for p in ('attack', 'defend', 'hit')]
        portrait = bindings.get(('PORTRAITS', kind, None))
        if all(p and (ROOT / 'assets' / p).is_file() for p in [path, portrait, *required]):
            result.append(dict(kind=kind, label=kind.replace('_', ' ').title(),
                               idle_url='/assets/' + path, portrait_url='/assets/' + portrait))
    return result


def portrait_options():
    manifest = json.loads((ROOT / 'assets_index.json').read_text(encoding='utf-8'))
    result = []
    seen = set()
    for row in appearance_options():
        kind = row['kind']
        seen.add(kind)
        result.append(dict(
            id=kind,
            kind=kind,
            label=row['label'],
            portrait_url=row['portrait_url'],
        ))
    for path, meta in manifest.items():
        if not isinstance(meta, dict):
            continue
        if meta.get('role') != 'portrait' or meta.get('category') != 'player_portrait':
            continue
        pid = meta.get('portrait_id')
        if not isinstance(pid, str) or not pid or pid in seen:
            continue
        if not (ROOT / 'assets' / path).is_file():
            continue
        seen.add(pid)
        label = meta.get('label') or pid.replace('_', ' ').title()
        result.append(dict(
            id=pid,
            kind=None,
            label=label,
            portrait_url='/assets/' + path,
        ))
    return result


def resolve_appearance(draft, suggested):
    if draft.appearance_kind is None:
        return suggested
    if draft.appearance_kind not in {row['kind'] for row in appearance_options()}:
        raise ValueError('Choose a complete indexed player appearance.')
    return draft.appearance_kind


def resolve_portrait(portrait):
    if portrait is None:
        return None
    if portrait not in {row['id'] for row in portrait_options()}:
        raise ValueError('Choose an indexed player portrait.')
    return portrait


def effective_unit_portrait(unit) -> str | None:
    """Return standalone portrait id only while the unit is in its normal form."""
    portrait = getattr(unit, 'portrait', None)
    if not portrait:
        return None
    if getattr(unit, 'wild_shape_backup', None):
        return None
    if str(getattr(unit, 'kind', '')).startswith('wild_shape_'):
        return None
    modifiers = getattr(unit, 'spell_modifiers', None)
    if isinstance(modifiers, dict):
        poly = modifiers.get('polymorph_backup')
        if isinstance(poly, dict) and poly.get('kind') and poly.get('kind') != getattr(unit, 'kind', None):
            return None
    return portrait
