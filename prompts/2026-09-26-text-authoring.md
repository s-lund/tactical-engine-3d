# Text authoring foundation

User request: make writing consistent through dedicated strong-model writing,
prepare speaker/emotion/accent metadata for eventual voice and leave room for
additional languages. Implement the proposed foundation and pilot; voice is not
coming soon. Make the workflow mandatory in AGENTS.md and relevant skills. Test,
commit, push and inspect CI for the pushed revision.

Accepted scope and implementation: `docs/text-authoring.md`. Editorial brief,
writer assignment and review decisions: `docs/writing/mill-pilot.md`. The current
agent executed distinct writing/continuity passes; no different model was launched.

Core writing prompt: revise Wren's complete three-node scene, the Mill Floor
description and both existing Kessel completion vignettes using the source and
current authored lore. Keep choices, knowledge timing, effects, rescue state and
optional ledger possession unchanged. Preserve good lines. Add restrained delivery
notes and stable character/narrator profiles. Descriptions must survive revisits.

Core engineering prompt: resolve approved text references only in declared
presentation fields before IR validation. Retain existing API/save behavior;
reject missing references and stale reviews; freeze remaining supported inline
prose so edited/new fields must migrate. No audio synthesis, runtime LLM, locale
selector or provider dependency. Record gaps rather than claiming full extraction.
