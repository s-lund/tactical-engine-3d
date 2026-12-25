# BM26a — level caps and complete durable shapes

Character Advancement and the Cleric/Sorcerer Features tables in
`rules/SRD_CC_v5.2.pdf` add level five, PB +3 and rank-three slots. The existing
legacy World deliberately limits advancement to four. Raising the shared build
cap exposed a fifth-level XP threshold on that still-capped review even though
its runtime remained capped. An explicit `preview(..., level_cap=4)` at its one
caller preserves that policy; the helper intersects this override with actual
class/subclass eligibility. The unchanged affected test now passes.

Campaign Snapshot recursively compares every serialized key with normalized
Pydantic state. Adding a Unit field silently changes historical complete shapes.
The explicit campaign 4→5 migration therefore introduces the complete reviewed
eight-key closure in current and precombat snapshots. A schema-five snapshot
missing any one of them fails rather than defaulting spent slots or death data.
The campaign store's separate readable/current guards must advance coherently.

SavedParty and SaveRecord JSON also contain Unit bags. They now write schema two
and explicitly upgrade schema-one bags; CharacterRecord keeps its unchanged
schema one. The separate reviewer reproduced a missing old `hp` key silently
defaulting a current JSON2 hero from one HP to ten. Current bags therefore
require every serialized Unit key recursively, including old fields and nested
position/drop shapes. Explicit legacy JSON1 migration retains its historical
sparse compatibility by normalizing those rows once into a complete new shape.
Current missing fields or an entire bag refuse. Reads use
copies and preserve bytes. Legacy unknown deaths receive no timestamp; an empty
new held-item list never clears the old dropped-weapon obligation.

Manual digests retain historical shapes for versions 1–4 by stripping only the
exact explicit-migration defaults. Version five hashes the complete new state.
Genuine old quiet saves remain readable; old combat/pending histories retain
the original engine-fingerprint refusal. Synthetic resource probes in tests are
labelled, and do not certify earned player acceptance.

Two additional separate-review probes caught fresh Fighter projections retaining
two Second Wind uses at L4/L5, and a valid dead-positive-HP Unit gaining HP during
advancement. The printed Fighter Features table has three uses at both levels;
fresh projection now sets that capacity while the durable advancement wrapper
retains prior spending. Ordinary HP gain and the Draconic passive HP increment
both require a living Unit. Dead records retain exact current HP, death metadata
and maximum reduction while their maximum increases. Sources: Fighter Features,
Character Advancement, Dead and Draconic Resilience, `rules/SRD_CC_v5.2.pdf`.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
