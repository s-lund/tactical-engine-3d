"""Compose pinned campaign packages into one runtime program (BM11, K2 slice).

Each package keeps its own IR, reviewed catalog and bindings, and therefore its
own fingerprint. Composition proves every v2 import against the actual earlier
pinned package, rejects shared identities and divergent copied speaker profiles,
and records which package owns every entity. Packages never write each other's
state: that is enforced by standalone v2 validation and rechecked here.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from adventure import candidate as c1
from adventure import candidate_v2 as c2
from adventure import district_state as d
from adventure.candidate_validation import CandidateError, validate_candidate, walk
from adventure.candidate_v2_validation import validate_candidate_v2
from adventure.text_assets import TextCatalog, load_catalog

TABLES = ("sites", "locations", "routes", "actors", "quests", "flags", "facts", "items",
          "item_sources", "caches", "rewards", "encounters", "actions", "scenes", "obstacles",
          "documents", "assets", "campaign_facts", "traps", "containers", "shops", "services")


class CompositionError(ValueError):
    def __init__(self, issues: list[str]):
        self.issues = issues
        super().__init__("Package composition failed:\n" + "\n".join(issues))


def is_v2(ir) -> bool:
    return isinstance(ir, c2.Candidate)


def copy_ir(ir):
    """Defensive revalidated copy with the package's own schema version."""
    model = c2.Candidate if getattr(ir, "schema_version", 1) == 2 else c1.Candidate
    return model.model_validate(ir.model_dump())


@dataclass(frozen=True)
class Package:
    """One pinned package: authoring IR, its reviewed catalog and its bindings."""
    ir: c1.Candidate | c2.Candidate
    catalog: TextCatalog
    bindings: d.Bindings

    @classmethod
    def of(cls, ir, catalog: TextCatalog | None = None, bindings: d.Bindings | None = None):
        ir = copy_ir(ir)
        catalog = (catalog or load_catalog(ir.text_catalog)).model_copy(deep=True)
        catalog.require_approved()
        (validate_candidate_v2 if is_v2(ir) else validate_candidate)(ir, catalog)
        return cls(ir, catalog, (bindings or d.Bindings()).model_copy(deep=True))

    @property
    def id(self) -> str:
        return self.ir.id

    def fingerprint(self) -> str:
        from adventure.campaign_state import fingerprint
        return fingerprint(self.ir, self.catalog, self.bindings)


@dataclass
class Program:
    """Merged runtime tables. The primary (first) package supplies the envelope."""
    packages: list[Package]
    id: str
    campaign: str
    package_version: int
    title: c1.TextRef
    text_catalog: str
    entry: str
    party_size: int
    entry_level: int
    owner: dict[str, str] = field(default_factory=dict)
    sites: list = field(default_factory=list)
    locations: list = field(default_factory=list)
    routes: list = field(default_factory=list)
    actors: list = field(default_factory=list)
    quests: list = field(default_factory=list)
    flags: list = field(default_factory=list)
    facts: list = field(default_factory=list)
    items: list = field(default_factory=list)
    item_sources: list = field(default_factory=list)
    caches: list = field(default_factory=list)
    rewards: list = field(default_factory=list)
    encounters: list = field(default_factory=list)
    actions: list = field(default_factory=list)
    scenes: list = field(default_factory=list)
    obstacles: list = field(default_factory=list)
    documents: list = field(default_factory=list)
    assets: list = field(default_factory=list)
    campaign_facts: list = field(default_factory=list)
    traps: list = field(default_factory=list)
    containers: list = field(default_factory=list)
    shops: list = field(default_factory=list)
    services: list = field(default_factory=list)


def _rows(ir, name):
    return list(getattr(ir, name, []))


def compose(packages: list[Package]) -> Program:
    if not packages:
        raise CompositionError(["$: a campaign needs at least one package"])
    issues: list[str] = []
    primary = packages[0].ir
    seen_packages: dict[str, Package] = {}
    owner: dict[str, str] = {}
    for index, package in enumerate(packages):
        ir = package.ir
        path = f"packages[{index}]<{ir.id}>"
        if ir.id in seen_packages:
            issues.append(f"{path}: duplicate package")
            continue
        if ir.campaign != primary.campaign:
            issues.append(f"{path}: campaign {ir.campaign!r} differs from {primary.campaign!r}")
        if index and not is_v2(ir):
            issues.append(f"{path}: a joining district needs the v2 extension contract")
        for name in TABLES:
            for row in _rows(ir, name):
                if row.id in owner:
                    issues.append(f"{path}.{name}: {row.id} already owned by {owner[row.id]}")
                owner.setdefault(row.id, ir.id)
        for _, node in walk(ir):
            if isinstance(node, c1.SkillCheck):
                if node.attempt in owner:
                    issues.append(f"{path}: attempt {node.attempt} collides with {owner[node.attempt]}")
                owner.setdefault(node.attempt, ir.id)
        if is_v2(ir):
            for extension in ir.extends:
                _check_extension(path, extension, seen_packages, issues)
        seen_packages[ir.id] = package
    texts: dict[str, str] = {}
    for package in packages:
        for asset in package.catalog.assets:
            if asset.id in texts and texts[asset.id] != package.id:
                issues.append(f"catalog {package.catalog.id}: text {asset.id} already in {texts[asset.id]}")
            texts.setdefault(asset.id, package.id)
    issues.extend(speaker_profile_issues([p.catalog for p in packages]))
    if issues:
        raise CompositionError(issues)
    program = Program(packages=list(packages), id=primary.id, campaign=primary.campaign,
                      package_version=primary.package_version, title=primary.title,
                      text_catalog=primary.text_catalog, entry=primary.entry,
                      party_size=min(p.ir.party_size for p in packages),
                      entry_level=primary.entry_level, owner=owner)
    for name in TABLES:
        setattr(program, name, [row for p in packages for row in _rows(p.ir, name)])
    return program


def _check_extension(path, extension: c2.Extension, earlier: dict[str, Package], issues: list[str]):
    dep = earlier.get(extension.package)
    epath = f"{path}.extends<{extension.package}>"
    if dep is None:
        issues.append(f"{epath}: dependency is not an earlier pinned package")
        return
    ir = dep.ir
    if ir.package_version != extension.package_version:
        issues.append(f"{epath}: expects version {extension.package_version}, pinned {ir.package_version}")
    sites = {row.id for row in ir.sites}
    locations = {row.id: row for row in ir.locations}
    actors = {row.id: row for row in ir.actors}
    quests = {row.id: row for row in ir.quests}
    facts = {row.id for row in _rows(ir, "campaign_facts")}
    for key in extension.sites:
        if key not in sites:
            issues.append(f"{epath}.sites: unknown extension target {key}")
    for row in extension.locations:
        if row.id not in locations:
            issues.append(f"{epath}.locations: unknown extension target {row.id}")
        elif locations[row.id].site != row.site:
            issues.append(f"{epath}.locations: {row.id} is in {locations[row.id].site}, not {row.site}")
        elif locations[row.id].name.text_id != row.name.text_id:
            issues.append(f"{epath}.locations: {row.id} is named {locations[row.id].name.text_id}")
    for row in extension.actors:
        if row.id not in actors:
            issues.append(f"{epath}.actors: unknown extension target {row.id}")
        elif actors[row.id].location != row.location:
            issues.append(f"{epath}.actors: {row.id} is at {actors[row.id].location}, not {row.location}")
    for row in extension.quests:
        if row.id not in quests:
            issues.append(f"{epath}.quests: unknown extension target {row.id}")
        elif not set(row.states) <= set(quests[row.id].states):
            issues.append(f"{epath}.quests: {row.id} has no status "
                          f"{sorted(set(row.states) - set(quests[row.id].states))}")
    for key in extension.campaign_facts:
        if key not in facts:
            issues.append(f"{epath}.campaign_facts: unknown extension target {key}")


def speaker_profile_issues(catalogs: list[TextCatalog]) -> list[str]:
    """A character profile copied into several catalogs must stay identical.

    Narrator profiles are per-work voice direction and may differ by design."""
    issues, first = [], {}
    for catalog in catalogs:
        for profile in catalog.speakers:
            if profile.role != "character":
                continue
            data = profile.model_dump(mode="json")
            if profile.id in first and first[profile.id][1] != data:
                issues.append(f"catalog {catalog.id}: speaker profile {profile.id} differs from "
                              f"catalog {first[profile.id][0]}")
            first.setdefault(profile.id, (catalog.id, data))
    return issues


def initial_entries(ir) -> dict:
    """Fresh package-owned state entries, used for new campaigns and district joins."""
    return dict(
        quests={q.id: q.initial for q in ir.quests},
        flags={f.id: f.initial for f in ir.flags},
        sources={s.id: d.Source(status="available" if s.initially_revealed else "hidden")
                 for s in ir.item_sources},
        caches={x.id: d.Cache() for x in ir.caches},
        traps={t.id: d.TrapState() for t in getattr(ir, "traps", [])},
        containers={b.id: d.ContainerState() for b in getattr(ir, "containers", [])},
        encounters={e.id: "unresolved" for e in ir.encounters},
        actor_outcomes={a.id: "alive" for a in ir.actors},
        known_locations={loc.id for loc in ir.locations if loc.initially_known},
    )


__all__ = ["CandidateError", "CompositionError", "Package", "Program", "compose", "initial_entries",
           "is_v2", "speaker_profile_issues"]
