"""Additional semantic checks for opt-in v3 presentation and campaign policies."""
from adventure import candidate_v2 as v2
from adventure import candidate_v3 as c
from adventure.candidate_validation import CandidateError, walk
from adventure.candidate_v2_validation import validate_candidate_v2


def validate_candidate_v3(ir: c.Candidate, catalog) -> None:
    # v3 subclasses retain every v2 ownership, source, text and rule check.
    # TrapStatus is deliberately limited to result messages, outside the
    # conservative prerequisite solver's input language.
    validate_candidate_v2(ir, catalog)
    issues = []
    documents = {row.id: row for row in ir.documents}
    traps = {row.id for row in ir.traps}
    flags = {row.id: row for row in ir.flags}
    assets = {row.id: row for row in catalog.assets}
    greeting_flags = []
    for path, node in walk(ir):
        if isinstance(node, c.TrapStatus) and node.trap not in traps:
            issues.append(f"{path}.trap: unknown trap {node.trap}")
    for i, action in enumerate(ir.actions):
        nav = action.navigation
        if nav is None:
            continue
        if (action.trigger != "player" or action.duration_rounds or action.once
                or action.confirmation or not isinstance(action.resolution, c.Fixed)
                or action.resolution.result.effects or action.resolution.result.messages):
            issues.append(f"$.actions[{i}].navigation: requires a free repeatable presentation action")
        if isinstance(nav, c.OpenDocument):
            doc = documents.get(nav.document)
            if doc is None or (not doc.portable and doc.location != action.location):
                issues.append(f"$.actions[{i}].navigation: unknown or inaccessible document")
    for i, scene in enumerate(ir.scenes):
        greeting = scene.greeting
        if greeting is None:
            continue
        greeting_flags.append(greeting.seen_flag)
        flag = flags.get(greeting.seen_flag)
        if flag is None or flag.initial:
            issues.append(f"$.scenes[{i}].greeting: requires an own initially false flag")
        asset = assets.get(greeting.text.text_id)
        if (scene.speaker is None or asset is None or asset.kind != "dialogue"
                or asset.speaker != scene.speaker):
            issues.append(f"$.scenes[{i}].greeting: requires reviewed dialogue for this speaker")
    if len(greeting_flags) != len(set(greeting_flags)):
        issues.append("$.scenes: greeting flags must be unique")
    # These flags belong solely to the once-only presentation consumer. This
    # prevents undeclared gameplay producers and keeps v2 reachability sound.
    for path, node in walk(ir):
        if isinstance(node, v2.Flag | v2.SetFlag) and node.flag in greeting_flags:
            issues.append(f"{path}: greeting flags cannot be read or written by authored logic")
    if issues:
        raise CandidateError(issues)
