"""Candidate v5 (BM20): the undercastle's second level.

The frozen v1–v4 contracts remain byte-identical. v5 adds exactly:

- `extends[].facts`: read-only imports of another package's facts (for example
  a level-one room observation), proved against the pinned dependency;
- a quest giver may be an imported actor;
- `imported_descriptions`: description variants an extending package attaches to
  an imported location, selected only by the extender's own state and taking
  precedence over the owner's variants;
- `rest.requires`: a rest profile available only while its own-state condition holds;
- the reviewed SRD trap Poisoned Darts, with a rolled number of darts
  (`damage.count`), no damage on a successful save (`on_success: no_damage`),
  a persistent firing limit (`reset: rearm_until`, `max_triggers`,
  `exhausted_message`) and a no-item,
  no-roll disarm (`method: no_item`);
- the exact SRD 5.2 Specter and Wight stat blocks as `srd_ref` names.

Everything else is v4. Semantics: docs/adventure-candidates-v5.md; rules:
rules/SRD_CC_v5.2.pdf (Gameplay Toolbox → Traps → Poisoned Darts; Monsters →
Specter, Wight); see NOTICE.
"""
from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field

from adventure import candidate as v1
from adventure import candidate_v2 as v2
from adventure import candidate_v4 as v4


class Extension(v2.Extension):
    """v5 adds `facts`: read-only imported facts of the dependency package."""
    facts: list[v2.Id] = Field(default_factory=list)


class Rest(v2.Rest):
    """`requires`: the rest is offered only while this own-state condition holds."""
    requires: v2.Condition | None = None


class Location(v2.Location):
    rest: Rest | None = None


class ImportedDescription(v1.Entity):
    """Description variants for an imported location. The first matching variant
    replaces whatever the owner's description would show; with none matching,
    the owner's description applies unchanged."""
    location: v2.Id
    variants: Annotated[list[v2.DisplayVariant], Field(min_length=1)]


class AttackCount(v2.Strict):
    """A number of separate attacks rolled once per firing (for example 1d3 darts)."""
    dice: v2.Positive
    die: Literal[3, 4, 6]


class DamageRoll(v2.DamageRoll):
    """With `count`, each counted attack deals `dice`d`die`; both rolls are made
    once per firing and apply to every target that fails its save."""
    count: AttackCount | None = None


class NoItemDisarm(v2.Strict):
    """No roll and no item (for example plugging the holes with wax or cloth)."""
    id: v2.Id
    method: Literal["no_item"]
    requires_tier: v2.Id


Disarm = Annotated[v2.ItemClassDisarm | v2.ConsumeItemDisarm | v2.ToolCheckDisarm | NoItemDisarm,
                   Field(discriminator="method")]


class Trap(v4.Trap):
    """`rearm_until`: the trap rearms after each firing until it has fired
    `max_triggers` times, then it is inert (persistent firing count).
    `exhausted_message` follows `trigger_message` on that last firing only."""
    srd_trap: Literal["Fire-Casting Statue", "Poisoned Needle", "Poisoned Darts"]
    damage: DamageRoll
    on_success: Literal["half_damage", "no_damage"]
    reset: Literal["rearm", "inert_after_trigger", "rearm_until"]
    max_triggers: v2.Positive | None = None
    exhausted_message: v2.TextRef | None = None
    disarm: Annotated[list[Disarm], Field(min_length=1)]


class Candidate(v4.Candidate):
    schema_version: Literal[5]
    profile: Literal["authored-district-v5"]
    extends: list[Extension] = Field(default_factory=list)
    locations: Annotated[list[Location], Field(min_length=1)]
    traps: list[Trap] = Field(default_factory=list)
    imported_descriptions: list[ImportedDescription] = Field(default_factory=list)


def load_candidate_v5(path, *, text_root=None) -> Candidate:
    from pathlib import Path
    from adventure.candidate_v5_validation import validate_candidate_v5
    from adventure.text_assets import TEXT_ROOT, read_yaml
    from adventure.text_supplements import load_supplemented
    ir = Candidate.model_validate(read_yaml(Path(path)))
    catalog = load_supplemented(ir.text_catalog, ir.text_supplements,
                                text_root if text_root is not None else TEXT_ROOT)
    validate_candidate_v5(ir, catalog)
    return ir
