# Wild Shape damage and sprite alignment

Rat's Bite has a flat 1 Piercing damage. The attack affordance previously recognized zero-dice damage only for Unarmed Strike and Torch, so Rat's valid melee action failed during target validation. The shared predicate now recognizes an active Rat form's Bite, and a combat regression verifies that a hit deals exactly 1 damage.

Several broadside Black Bear combat frames were too wide to center the lowest eight pixels of paw contact without moving part of the silhouette out of the cell. Mirroring the approved attack profile, regenerating a compact brace, and stitching that defend pose at 132 px fit the existing alignment check without changing the renderer.

Existing campaign and named-party saves compare the entire serialized unit shape, and campaign replay checks the serialized records in its digest. A new field serialized as `null` changed the shape of untouched saves. Omit the known-form field until a selection exists so old saves keep their original shape and new selections persist.

Rules references are Druid → Level 2: Wild Shape and Animals → Rat and Black Bear in `rules/SRD_CC_v5.2.pdf`. See [NOTICE](../NOTICE).
