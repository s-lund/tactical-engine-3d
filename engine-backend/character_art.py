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


def resolve_appearance(draft, suggested):
    if draft.appearance_kind is None:
        return suggested
    if draft.appearance_kind not in {row['kind'] for row in appearance_options()}:
        raise ValueError('Choose a complete indexed player appearance.')
    return draft.appearance_kind
