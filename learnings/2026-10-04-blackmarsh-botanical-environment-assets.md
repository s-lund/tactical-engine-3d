# Botanical environment continuity defects

4 October 2026; source art preparation BM31a. Codex worker `/root/botanical_environment_assets` personally reviewed generated pixels; this is source QA, not live scene/HUD acceptance.

The first herbarium generation interpreted the north gallery as a tall mezzanine with usable workroom space below. That contradicts G1's solid supported surface, no playable cell underneath, 10-foot support and 20-foot ceiling. A first built-in ImageGen edit replaced the rear openings with continuous masonry; a second edit lowered the gallery edge to give visually comparable support/upper-clearance heights. The coordinator's subsequent review found visible cabinet door fronts in the geometry-corrected image, which would contradict an opened cache. A third targeted edit rotates its front out of sight and leaves an unmistakable plain side panel. The selected image retains two handhold strips, bare ground-floor desk access and no stair/roof route. Mechanical dimensions still come from [G1](../docs/adventures/blackmarsh/BOTANICAL_CONTRACTS.md#declared-herbarium-gallery-and-legal-paths), not perspective measurement.

The initial glasshouse image added a distant castle and a broad reflective water band. Neither is authored local geography or an approved shortcut. A targeted ImageGen edit removed both, preserving the actual small home, beds/glazing and broad dry passage. The court draft similarly produced a broad water band and exposed movable control surfaces. Its edit replaces the horizon with reed marsh and limits controls to fixed housings/guide supports, avoiding a stale open/closed/released state. The reserve image separately keeps its movable shutter surface out of view.

Root cause: a plausible genre backdrop or machinery detail can still disclose geography or encode a state the backend does not own. Use explicit state/disclosure constraints, inspect all pixels and correct actual inventions. Don't repair generated raster pixels with code. Do not turn a source image into a gameplay acceptance claim.

The original apron image intentionally depicts the initial unrepaired span. Coordinator review commissioned a separate repaired variant that restores only the missing stone path interval. The original remains unchanged. Metadata selects the repaired variant only from actual `span.bmb.west` phase `repaired`, never the shared safe-access/detour reward. Interior readability remains conditional on actual owned light; no painted lighting grants fuel or sight.

[Exact prompts and discarded output paths](../prompts/2026-10-04-blackmarsh-botanical-environment-assets.md) and [delivery/limitations](../docs/adventures/blackmarsh/BM31A_ENVIRONMENT_ASSETS.md) retain the actual workflow.

Blackmarsh source text/cartography: Robert S. Conley / Bat in the Attic Games, 2011, CC BY 4.0; see [source review](../docs/adventures/blackmarsh/SOURCE_REVIEW.md). These are original visual adaptations of reviewed authored additions.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
