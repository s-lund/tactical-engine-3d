# BM31a Tree source transport revision 2

Source-only correction, 3 October 2026. Author `/root/bm25b`; the original Tree
pixel/source reviewer is `/root`. Separate transport integrity reviewer `/root` accepted the bounded correction.
Branch `codex/blackmarsh-bm31a-tree-transport` starts from exact green Tree
`9cee1be92cbc1f8aa9719ffcd84181d8a6bdbc54`, whose
[Verify](https://github.com/s-lund/tactical-engine/actions/runs/37110319447) passed.
This correction requires its own commit/push and exact Verify before integration.

The historical 9cee publication and its raster/source review remain retained.
Original published manifest SHA256 `d8d6ee0866a819237a981bd381acfdbbb28e0f19ac8cad64ec4d77bfa3358a4d` and its prior
reviewed package `cb82725570ca19f53264cbf360c026293760326127e8eaa93fb14dee7338965d`
remain identifiable in Git and source review history. The existing historical
BM31a record is unchanged; this is an explicit versioned provenance correction.

Read-only byte audit found six metadata JSON files whose 9cee committed LF bytes
differ from exact reviewed working CRLF bytes. Each difference is solely CRLF to
LF; original PNG renders, selected/rejected images, all four sheets, raw cells
and portrait match committed/reviewed bytes. The six files are:

- natural/source_renders/generation_manifest.json
- natural/source_renders/rejected/generation_manifest.json
- natural/source_renders/void_seed_review.json
- natural/source_renders/void_seeds.json
- portraits/awakened_tree_natural/portrait_preparation.json
- portraits/awakened_tree_natural/source_renders/generation_manifest.json

The coordinator released two narrowly scoped `.gitattributes` files under the
Tree species and portrait directories. `*.json -text` preserves exact metadata
bytes on stage and checkout. `.gitattributes -text` preserves policy-file bytes;
scoped `cr-at-eol` recognizes CRLF terminators while retaining blank-at-eol,
blank-at-eof and space-before-tab checks. No root attribute or Git configuration
changes. This revision commits the exact already-reviewed six metadata originals,
not a new generation or silent rewrite of their source facts/pins.

[Revision 2 source manifest](../../../assets/sprites/enemies/awakened_tree/natural/source_package_manifest.json)
pins all 82 unchanged original package files plus the two scoped policy files,
84 total. Its final pin with actual separate transport review/history is `46c3b8befd1468b907eb627430811691acd51139025c89dceb8e4a24d87d3e63`.
All original file pins and the actual original pixel-review history remain intact.
The publication check must compare every final file's hash/length to its actual
staged and committed blob, not only to local working bytes. Local links, UTF-8,
exact NOTICE, whitespace and the exclusive staged allowlist passed. `/root`
independently checked all84 working/staged blobs, hash/length/PNG headers/modes,
exactly six newline-only JSON differences and retained82 original rows/pins.
The exact reviewed pre-signoff manifest `5dd07870b3dcf318d563e85ae2155b6458553b72fd926531411b87997bc2e637` is
preserved in review history. Recording actual review changes only manifest
metadata; all84 file pins remain unchanged.

No new painting, sheet building, pixel policy, runtime or public/index/frontend
change occurs. Huge 3×3 placement, all four yaws/poses, HUD and the disclosed
missing-downed idle fallback remain the sole visualizer owner's later gate.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
