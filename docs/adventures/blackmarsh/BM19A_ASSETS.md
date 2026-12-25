# BM19a lower-works assets

30 September 2026 initial delivery; completion update 2 October 2026.
**Assets complete:** nine environment images were delivered here; BM22 added
the five Wight sheets and portrait and completed their asset-creation checks.
The [asset brief](BM19_ASSET_BRIEF.md) remains the acceptance contract.
The original partial state and rejection history are retained below. Current
presentation and acceptance evidence is in [BM22](BM22_PRESENTATION.md).

## Delivered environment images

Every file below is an original 1536×1024 PNG in
`assets/blackmarsh/undercastle_l2/`, with a byte-identical copy in
`map-visualizer/public/assets/blackmarsh/undercastle_l2/`.
Both rich indexes contain all nine entries. The existing manifest generator
copies indexed files; there are no premature gameplay bindings or save changes.

| File | Inspected contents |
| --- | --- |
| `descent.png` | Worn spiral descent, broken landing edges, hooded lamp on an iron hook |
| `hall.png` | Tablets with rows of worn names, benches, double doors with empty bar brackets |
| `archive.png` | Rotted books on three walls, empty reading stand, bolted chain; no papers/coffer/trap detail |
| `ring.png` | Bare stone chamber, continuous silver floor inlay with small marks; no break or glow |
| `cistern.png` | Low vault, squat pillars, still black water, side ledge and a raised far doorway |
| `castellan.png` | Empty high-backed chair and a featureless shadowed doorway with no visible door state |
| `workroom.png` | Grooved stone table, side rings, floor drain and rubble-packed stair opening |
| `chapel_unsealed.png` | Original chapel architecture, three broken slab pieces and lamp beside the opening; descending treads occluded by the altar |
| `lower_works.png` | One small broken stair entrance on otherwise blank parchment; no rooms, routes or labels |

Built-in ImageGen supplied the paintings, with BM14 originals as references.
Primary performed direction, content review and corrections; no separate agent
or independent reviewer is claimed. No player-facing text was authored.
The room paintings contain no occupants, bodies, loot or containers.
The archive's rotted books and hall's name inscriptions are permanent details
explicitly required by the brief, not collectible documents or new clues.

[Exact prompts and corrections](../../../prompts/2026-09-30-blackmarsh-bm19a.md)
and [continuity findings](../../../learnings/2026-09-30-bm19a-environment-continuity.md)
record the generation process. [Illustration provenance](../../../assets/blackmarsh/ATTRIBUTION.md)
retains the setting attribution and distinguishes original adaptation from source maps.

## Verification

- Python/Pillow decoded all nine final images and checked exact dimensions and
  source/public byte equality.
- `scripts/sync_assets.py --write` merged the public index and copied the assets;
  the frontend tables remain unchanged because BM22 owns runtime bindings.
- Both development-server HTTP probes returned 200. Official Playwright loaded
  all nine public image URLs at 1280×720, decoded 1536×1024 pixels and captured
  screenshots. Primary opened and inspected every screenshot; corrected cistern
  and castellan replacements were captured and inspected again.
- Screenshots: gitignored `tmp/visual-checks/bm19a-*.png`. These are direct public
  image previews, **not** evidence of the campaign scene/map consumer or disclosure.
- `uv run --project engine-backend --locked --group qa python scripts/verify.py --browser`:
  **PASS**. Backend: **1,717 passed, 3 skipped**. All **882** indexed images decoded;
  source/freeze, schema, text, asset, inventory, TypeScript, lint and frontend
  assertions passed. All **eight isolated browser regressions** passed.
  Log: gitignored `tmp/bm19a-verify.log`.
- Hosted Verify must be associated with the exact pushed commit in the publication
  handoff; no earlier run certifies this work.

## Historical blocker and BM22 completion

The Wight South master failed built-in ImageGen output moderation twice, including
a non-graphic revision. The service returned category `other` without a more
specific explanation. No usable image was returned in that run; generation stopped rather
than substituting another undead identity. Request IDs and both prompts are in
the prompt log. The remaining five directional sheets, portrait, unit-kind and
debug wiring, indexes, pixel checks, four camera yaws, pose checks and HUD inspection
were outstanding at the 30 September checkpoint.

The imagegen skill describes an explicit CLI/API fallback requiring a local
`OPENAI_API_KEY`; it was not used to work around this safety-system rejection.

BM22's new built-in generation was accepted. All 40 frames, five sheets and
portrait now pass pixel/gray/checker review, map placement beside the mage,
four idle yaws, four held combat poses and matching live inspect portrait.
Both rich indexes and source/public copies are synchronized. BM22 also completed
the level-two companion, Thale portrait binding, discovery/light checks,
desktop consumer checks and castellan combat at four yaws. Exact Wight mechanics
remain BM20's implementation. Frozen manuscripts, contracts, catalogs and
candidates remain unchanged; normal-player save/integration journeys are BM23.
See [BM22 delivery](BM22_PRESENTATION.md), its prompts and learning record for
the final files, corrections and reproducible checks.

Source credit: Blackmarsh text and cartography by Robert S. Conley (CC BY 4.0);
see [SOURCE_REVIEW.md](SOURCE_REVIEW.md). Rules attribution remains in
[NOTICE](../../../NOTICE).

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
