"""Reviewed text supplements: later assets for an unchanged, frozen catalog.

A supplement file `content/text/supplements/<name>.yaml` is an ordinary text
catalog whose `id` is the catalog it extends, so each new asset is reviewed and
fingerprinted as a member of that catalog. The base file stays byte-identical
and earlier package fingerprints stay valid. A supplement may only add assets
(and identical or new speaker profiles); it can never replace a base asset.
"""
from __future__ import annotations

import re
from pathlib import Path

from adventure.text_assets import TEXT_ROOT, TextCatalog, load_catalog, read_yaml

SUPPLEMENTS = "supplements"


def load_supplement(name: str, root: Path = TEXT_ROOT, *, approved: bool = True) -> TextCatalog:
    if not isinstance(name, str) or not re.fullmatch(r"[a-z][a-z0-9_-]*", name):
        raise ValueError(f"Invalid text supplement name: {name!r}")
    layer = TextCatalog.model_validate(read_yaml(root / SUPPLEMENTS / f"{name}.yaml"))
    if approved:
        layer.require_approved()
    return layer


def load_supplemented(name: str, supplements: list[str], root: Path = TEXT_ROOT) -> TextCatalog:
    base = load_catalog(name, root)
    if not supplements:
        return base
    if len(set(supplements)) != len(supplements):
        raise ValueError(f"{name}: duplicate text supplement")
    assets, speakers = list(base.assets), {p.id: p for p in base.speakers}
    for supplement in supplements:
        layer = load_supplement(supplement, root)
        if layer.id != base.id or layer.source_locale != base.source_locale:
            raise ValueError(f"{supplement}: a supplement must extend catalog {base.id}")
        for profile in layer.speakers:
            if profile.id in speakers and speakers[profile.id] != profile:
                raise ValueError(f"{supplement}: speaker profile {profile.id} differs from {base.id}")
            speakers.setdefault(profile.id, profile)
        clash = {a.id for a in assets} & {a.id for a in layer.assets}
        if clash:
            raise ValueError(f"{supplement}: supplements cannot replace text {sorted(clash)}")
        assets.extend(layer.assets)
    merged = TextCatalog(schema_version=base.schema_version, id=base.id, source_locale=base.source_locale,
                         speakers=list(speakers.values()), assets=assets)
    merged.require_approved()
    return merged
