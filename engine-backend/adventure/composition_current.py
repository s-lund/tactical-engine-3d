"""Version dispatch around the immutable v1/v2 composition contract."""
from dataclasses import dataclass
from adventure import candidate_v3 as c3
from adventure import candidate_v4 as c4
from adventure import candidate_v5 as c5
from adventure import candidate_v6 as c6
from adventure import candidate_v7 as c7
from adventure import candidate_v8 as c8
from adventure import composition as legacy
from adventure.candidate_v3_validation import validate_candidate_v3
from adventure.candidate_v4_validation import validate_candidate_v4
from adventure.candidate_v5_validation import validate_candidate_v5
from adventure.candidate_v6_validation import validate_candidate_v6
from adventure.candidate_v7_validation import validate_candidate_v7
from adventure.candidate_v8_validation import validate_candidate_v8, check_measured_declarations_v8
from adventure.district_state import Bindings
from adventure.loader import load_catalog_fast as load_catalog
from adventure.loader import load_supplemented_fast as load_supplemented
from adventure.composition_v6 import extend_program as extend_program_v6, initial_entries
from adventure.composition_v8 import Program, extend_program

CompositionError = legacy.CompositionError


@dataclass(frozen=True)
class Package(legacy.Package):
    @classmethod
    def of(cls, ir, catalog=None, bindings=None):
        version = getattr(ir, "schema_version", 1)
        if version not in (3, 4, 5, 6, 7, 8):
            old = legacy.Package.of(ir, catalog, bindings)
            return cls(old.ir, old.catalog, old.bindings)
        if version == 8:
            check_measured_declarations_v8(ir)
            ir = c8.Candidate.model_validate(ir.model_dump())
            catalog = (catalog or load_supplemented(ir.text_catalog, ir.text_supplements)).model_copy(deep=True)
            catalog.require_approved()
            validate_candidate_v8(ir, catalog)
        elif version == 7:
            ir = c7.Candidate.model_validate(ir.model_dump())
            catalog = (catalog or load_supplemented(ir.text_catalog, ir.text_supplements)).model_copy(deep=True)
            catalog.require_approved()
            validate_candidate_v7(ir, catalog)
        elif version == 6:
            # Static authoring admission; actual DistrictSession consumers are
            # checked separately, never inferred from these merged tables.
            ir = c6.Candidate.model_validate(ir.model_dump())
            catalog = (catalog or load_supplemented(ir.text_catalog, ir.text_supplements)).model_copy(deep=True)
            catalog.require_approved()
            validate_candidate_v6(ir, catalog)
        elif version == 5:
            # v5 (BM20): the undercastle's second level; v4 supplements still apply.
            ir = c5.Candidate.model_validate(ir.model_dump())
            catalog = (catalog or load_supplemented(ir.text_catalog, ir.text_supplements)).model_copy(deep=True)
            catalog.require_approved()
            validate_candidate_v5(ir, catalog)
        elif version == 4:
            # v4 (BM17): reviewed text supplements extend the frozen base catalog.
            ir = c4.Candidate.model_validate(ir.model_dump())
            catalog = (catalog or load_supplemented(ir.text_catalog, ir.text_supplements)).model_copy(deep=True)
            catalog.require_approved()
            validate_candidate_v4(ir, catalog)
        else:
            ir = c3.Candidate.model_validate(ir.model_dump())
            catalog = (catalog or load_catalog(ir.text_catalog)).model_copy(deep=True)
            catalog.require_approved()
            validate_candidate_v3(ir, catalog)
        bindings = (bindings or Bindings()).model_copy(deep=True)
        if any(a.navigation is not None and a.id in bindings.navigation for a in ir.actions):
            raise CompositionError(["navigation cannot override a typed package declaration"])
        return cls(ir, catalog, bindings)


def compose(packages):
    offers = [p for p in packages if getattr(getattr(p.ir, "accept_defeat", None), "scope", None) == "campaign"]
    if len(offers) > 1:
        raise CompositionError(["only one package may declare a campaign defeat concession"])
    program = legacy.compose(packages)
    issues = v5_import_issues(packages)
    if issues:
        raise CompositionError(issues)
    return extend_program(extend_program_v6(program))


def v5_import_issues(packages) -> list[str]:
    """Prove v5 read-only fact imports and imported descriptions against the
    actual earlier pinned package (the frozen composition proves the rest)."""
    issues, earlier, owners = [], {}, {}
    for index, package in enumerate(packages):
        ir = package.ir
        path = f"packages[{index}]<{ir.id}>"
        if getattr(ir, "schema_version", 1) in (5, 6, 7, 8):
            for extension in ir.extends:
                dep = earlier.get(extension.package)
                if dep is None:
                    continue  # Reported by the frozen composition.
                facts = {row.id for row in dep.ir.facts}
                for key in extension.facts:
                    if key not in facts:
                        issues.append(f"{path}.extends<{extension.package}>.facts: unknown extension target {key}")
                # A location's site outside this extension's sites must be one the
                # dependency imports itself (for example the castle gate's site).
                transitive = {key for e in getattr(dep.ir, "extends", []) for key in e.sites}
                for row in extension.locations:
                    if row.site not in extension.sites and row.site not in transitive:
                        issues.append(f"{path}.extends<{extension.package}>.locations: {row.id} names site "
                                      f"{row.site}, neither imported here nor by the dependency")
            for row in ir.imported_descriptions:
                if row.id in owners or any(row.id in {r.id for r in getattr(p.ir, t, [])}
                                           for p in packages for t in legacy.TABLES):
                    issues.append(f"{path}.imported_descriptions: {row.id} is not a unique identity")
                owners[row.id] = ir.id
        earlier[ir.id] = package
    return issues
