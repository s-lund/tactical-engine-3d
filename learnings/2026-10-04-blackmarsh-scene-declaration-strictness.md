# Frozen authoring models need boundary validation

The measured scene helper uses pure authoring declarations and the unchanged
ArenaGeometry; it has no runtime owner. Root reviewed the contract before code.
Source-v5 declares cabinet `(5,10)`,1×1,ground/body5 and existing southern
arrival. Fixed voxel bounds and supported bodies are reviewed engine scope.

`frozen=True` prevents ordinary assignments to new declaration fields, but does
not protect mutable lists in legacy geometry or intentional Pydantic
`model_copy(update=...)` bypasses. An existing instance can also bypass normal
validation when a model does not revalidate instances. The checker reparses field
contents, checks unexpected model storage, and validates actual raw geometry
ceiling type before parsing. The latter matters because legacy union
`Literal[20] | None` can accept equality-compatible20.0. New direct Literal5
inherits the actual-type before validator and rejects5.0/True. No legacy model
or validator changed.

An early negative treated ground cell `(14,10)` as outside a15×15 room. The
actual geometry correctly accepted it. The corrected outside origin is `(15,10)`;
a second negative checks a two-cell footprint originating at `(14,10)` so the
full footprint, rather than its origin, controls admission. Source placement and
guards remained unchanged. Two earlier collection failures were decorator
syntax errors; later focused checks pass. Retained attempts remain separate
from successful evidence.

The authoring declaration is not the runtime MeasuredObjectPlacement or a
Unit/HP owner. Root must prove per-Candidate ownership before composition, then
translate validated data into the actual runtime owner. Five-foot object target
sampling can sit exactly on the excluded top of its half-open body interval;
sampling and collision are separate conventions. Cover requires actual body
intersection, never a blanket cabinet flag.

Canonical source reading: Creature Size and Space, Awakened Tree, Giant Spider,
`rules/SRD_CC_v5.2.pdf`; NOTICE. Full footprints derive from unchanged source
blocks. Accepted body5/10/15 geometry is authored adaptation, not printed Size
height. An initial Windows console PDF read failed on encoding and was repeated
with UTF-8; only raw PDF SHA/Git blob are binary provenance, never an LF hash.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
