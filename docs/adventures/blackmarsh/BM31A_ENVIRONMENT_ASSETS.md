# BM31a botanical environment source assets

4 October 2026. Six original scene backgrounds plus a separately authorized repaired-span variant prepared for the individually released G1 environment briefs. **Source preparation only; no playable binding or in-scene acceptance.**

Starting revision: `2c67d2e9fa3f04d915b57371c06893893e02e65f`, whole [Verify SUCCESS](https://github.com/s-lund/tactical-engine/actions/runs/37183272428). That run certifies the base only. Branch: `codex/blackmarsh-botanical-environment-assets`. The coordinator accepted the six versioned scene stems and consumer IDs, then explicitly commissioned a seventh repaired-span variant during pixel review. Fork reuse remains a separate later decision.

## Authority and authorship

Read-only authorities: [G1 environment briefs and exact geometry](BOTANICAL_CONTRACTS.md#individually-releasable-asset-briefs), [reviewed manuscript](BOTANICAL.md), [botanical design](BOTANICAL_DESIGN.md#scene-briefs-and-asset-reuse), [text scene briefs/review](../../writing/blackmarsh-botanical.md), [canonical catalog](../../../content/text/blackmarsh_botanical.yaml), [source ledger](intake/sources.json) and [0814 source entry](intake/extracted/Blackmarsh_Ver_11.rtf.txt#L214).

Source authority is supplied `story/Blackmarsh/Blackmarsh_Ver_11.rtf`, SHA-256 `852316ea8141f6f935ea3fba168fcffb3d544ee7b229874a3afb9c3e84274d5b`. Robert S. Conley / Bat in the Attic Games, 2011, CC BY 4.0; see [source rights and decisions](SOURCE_REVIEW.md). Source 0814 establishes scattered abandoned plant-research homes and worn dry stone connections in bogs. The four named dwellings, exact local geometry, machinery and optional reserve are reviewed authored additions, not purported source extraction. These paintings modify and expand that setting with original presentation. No old PDF illustration or combined Southland image was reused.

Prompt writer/art director and first pixel reviewer: Codex worker `/root/botanical_environment_assets`. Separate source/pixel reviewer: coordinator `/root` personally inspected the six initial proposed PNGs and metadata. Glasshouse, cistern, court and annex passed. Root requested a cabinet side-view correction and repaired-span variant, personally read both corrected PNGs and independently accepted the full seven-file set for source/pixel preparation only on 4 October 2026. No separate writing model or player-facing text pass is claimed. Built-in ImageGen generated each distinct scene independently and performed all corrections. [Exact prompts/output paths](../../../prompts/2026-10-04-blackmarsh-botanical-environment-assets.md) retain all twelve generation/edit calls and actual discarded defects.

## Selected files and proposed consumers

All seven selected files is an opaque RGB PNG, exactly 1536×1024, copied byte-for-byte from its recorded ImageGen output. [Proposed bindings](../../../assets/scenes/blackmarsh_botanical/proposed-bindings.json) is metadata only; it records full SHA-256 values and generated/source paths. It is not a runtime manifest.

| Brief | Source preview | Exact proposed location | Personally inspected contents / limitation |
| --- | --- | --- | --- |
| G1-ASSET-APRON | [apron_fork-v1.png](../../../assets/scenes/blackmarsh_botanical/apron_fork-v1.png) | `loc.bmb.apron` | Raised fitted stones/reeds, four distant roofs, worn west span and stable eastern circuit. Depicts the initial unrepaired gap; actual repaired phase must select the separate repaired variant. Fork reuse is not accepted by this metadata. |
| G1-ASSET-APRON repaired variant | [apron_fork-repaired-v1.png](../../../assets/scenes/blackmarsh_botanical/apron_fork-repaired-v1.png) | `loc.bmb.apron` | Continuous dry west span; only actual `span.bmb.west` phase `repaired`, never detour/shared reward inference. Original unrepaired image remains unchanged. |
| G1-ASSET-HERBARIUM | [herbarium-v1.png](../../../assets/scenes/blackmarsh_botanical/herbarium-v1.png) | `loc.bmb.herbarium` | Broad drawers/bare desk, plain cabinet side with no door front, peripheral shutter edge, solid northern gallery and two handhold strips. No usable room under gallery, roof route, ledger/key/cache contents or braced isolation state. |
| G1-ASSET-GLASS | [glasshouse-v1.png](../../../assets/scenes/blackmarsh_botanical/glasshouse-v1.png) | `loc.bmb.glasshouse` | Actual small ruined residence beside beds/broken glazing and broad level dry outdoor passage. No permanent guardians, castle sightline or water shortcut. |
| G1-ASSET-CISTERN | [cistern-v1.png](../../../assets/scenes/blackmarsh_botanical/cistern-v1.png) | `loc.bmb.cistern` | Mineral cistern, plain unmarked specimen holders/niches, empty writing shelf, manual infrastructure and ordinary ground passage. No record, medicine power, underwater route or label content. |
| G1-ASSET-COURT | [cottage_court-v1.png](../../../assets/scenes/blackmarsh_botanical/cottage_court-v1.png) | `loc.bmb.court` | Actual small cottage and spacious dry court, roots/test frame, fixed ordered housings/guides. Mutable vent/shutter/release surfaces are withheld; no isolation completion or annex entrance. |
| G1-ASSET-ANNEX | [reserve_annex-v1.png](../../../assets/scenes/blackmarsh_botanical/reserve_annex-v1.png) | `loc.bmb.annex` | Low retaining wall/outlet guide posts, roots and broad dry approach. Shutter state occluded, no reset/repair/flowing-success state. Annex-only, actual disclosure/admission required. |

No occupants, bodies, named creatures, loot/collectible close-ups, labels, numerals, UI, watermark or magical powers are baked into these paintings. Ordinary foliage/roots do not replace any of the six unique awakened-tree actors. Static art grants no terrain/blocking/route/operation state. Source perspective does not measure a Huge footprint or certify exact mechanical clearance.

The readable herbarium/cistern images require actual owned-light display and backend dark filtering; they grant no torch or daylight. G1 remains authoritative for 10-foot solid gallery support, 20-foot ceiling, two 10-foot handhold strips and all ground/gallery links. Later runtime/map geometry and actual light checks establish those distances, not visual approximation.

## Pixel review and verification

The worker inspected every initial output, every correction and all seven selected outputs using `view_image`, including original-detail final views. Actual pixel defects and corrections are recorded in [the learning](../../../learnings/2026-10-04-blackmarsh-botanical-environment-assets.md). Source review is distinct from later campaign/HUD inspection.

Targeted completed checks:

- `uv run --project mcp-skills --locked python -`: Pillow decoded all seven selected source files; exact PNG/RGB/1536×1024 dimensions, opaque alpha after RGBA conversion, recorded SHA-256 and selected-output byte equality all passed.
- The first sandboxed uv runs could not discover cache/managed Python. The coordinator authorized the existing uv/runtime/cache escalation; the escalated targeted command passed. No fallback image API or dependency policy change was used.

Coordinator independent source/pixel review: **PASS**, all seven selected PNGs and proposal metadata personally read. Targeted metadata/pixels and **30 local Markdown links**, repaired-span guard, unchanged initial-span bytes and LF/trailing-whitespace checks: **PASS**. Full root `uv run --project engine-backend --locked --group qa python scripts/verify.py`: **PASS**, exit 0. Backend **3,364 passed, 3 skipped**. All **936/936 indexed images** decoded; manifests/copies/directional presentation, reviewed text, strict schemas, source traceability/coverage, authoring/procedure freezes, capability/spell/import inventories and agent adapters passed. Fresh Next route types, strict TypeScript, zero-warning lint and all eight frontend assertion groups passed. The seven new unbound sources are covered by the targeted pixel/hash checks above. No local `--browser` run or live consumer acceptance is claimed. The exclusive heavy verifier slot was released to the next worker after whole local completion. Exact pushed commit/whole hosted Verify evidence will be provided in the publication handoff; no earlier green run certifies this source change.

## Remaining integration and acceptance

19 November 2026. Root prepared and inspected the separate
[Botanical Dwellings site map](../../../assets/scenes/blackmarsh_botanical/dwellings-map-v1.png)
under G1-ASSET-MAP. Its PNG decodes as opaque RGB at 1536×1024 and matches the
generated bytes, SHA-256 `674d44d16579826807a57a1a1777bbddaf0d8734396810b178f5b7be1623edc5`.
The painting shows the four dwellings, raised apron and dry marsh network.
The lower-right margin has no annex drawing. The backend will project the
approved routes, visited interiors and annex disclosure from live state.
In-game placement and disclosure checks remain pending. The generation prompt
is recorded in the [site map prompt log](../../../prompts/2026-11-19-blackmarsh-botanical-site-map.md).

Root owns both rich indexes, any public copies, actual scene bindings, actual span-variant selection, any control-state variants or safe crops, interior light/disclosure, fork reuse, live location/HUD inspection and final integration verification. This worker opened no browser or server and made no visualizer changes. Source pixel QA does not complete BM31b, G3–G5 or BM33; earned player, persistence, resources and optional-annex journey acceptance remain unfinished.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
