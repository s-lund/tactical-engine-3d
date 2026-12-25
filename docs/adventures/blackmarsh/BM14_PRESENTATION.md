# BM14 undercastle presentation

Complete, 28 September 2026. The accepted BM10 contracts and unchanged BM13
revision-3 run-01 candidate supply identities and disclosure. This companion
presentation selects run-01 for art review only; BM15 owns player registration.

Primary (A) owns integration, backend disclosure tests, frontend and visual review.
Built-in ImageGen (C) supplies paintings. No separate agent/reviewer is claimed.
Existing reviewed prose is reused verbatim. No new mechanics are commissioned.

## Art and integration contract

- Gate and Dax town anchors extend the existing Castle Blackmarsh painting.
- The public undercastle schematic shows the entrance stair only on an otherwise
  empty field. Backend visits reveal independent room markers and edges. No
  hidden room layout, name, thumbnail or URL is sent before its visit.
- Six separate structural room scenes: stair, ossuary, gallery, study, pens and
  chapel. No people, monsters, loot, papers, strongbox, trap glyph/plate, cache,
  state-dependent crawlway or debris. Darkness suppresses room art.
- Two exterior/town scenes: open castle gate and Dax shop. Two dialogue-only
  portraits: Ilvaren Sael (female Greywood elf warden) and Wenna Dax (shopkeeper).
  Sefton uses existing cultist art; combatants keep existing indexed sheets.
- Supplemental presentation declarations supply missing art requests beside the
  immutable candidate. They cannot override gameplay or broaden its disclosure.
- Original room architecture is illustrative, not a source floor plan. Retain
  Conley's attribution and repository NOTICE. Never use booklet illustrations.

## Delivered and verified

The companion binds all 20 imported requests (19 opening, one undercastle) plus
11 supplemental declarations. It does not edit either frozen candidate or change
save pins. Projection uses the composed program and text catalog. The entrance
background requires an explicit matching interior entrance; it cannot share its
URL with another binding. Room markers and edges remain visit-filtered. Darkness
withholds room URLs, including previously visited rooms after departure.

The 16 new backend tests cover refused entry, progressive discovery, light,
encounter clearance, actor departure, invalid bindings, immutable state/pins,
mirrored assets and actual combatant mappings. All pass. The 37 original opening
presentation tests also pass. Initial test-only assumptions about creature and
asset-index metadata were corrected before final verification.

Run `uv run --project engine-backend python scripts/preview_undercastle.py` to
produce 16 development snapshots, then open
`/dev/blackmarsh?chapter=undercastle&scene=admitted` on the development server.
The preview does not register the district or write saves. Later room setup uses
explicitly seeded encounter outcomes; arena snapshots use actual candidate
combat construction. Neither constitutes normal-player journey acceptance.

Official Playwright screenshots were read and inspected:

- Every room and new portrait at 1280×720; gate, shop and chapel also at
  1920×1080 and 3440×1440. Images fit the shared desktop scene/map consumer.
- Ossuary, pens and chapel combat arenas at 0°, 90°, 180° and 270°. Existing
  skeleton/zombie, ghoul and cultist/fanatic art renders with logical deployment.
- Expanded map shows only the visited entrance; Escape returns focus to Expand.
  Fresh opening requests no undercastle images. Dark study requests no study,
  gallery, ossuary or pens image. The original BM07 opening preview still renders.

Local screenshots are in gitignored `tmp/visual-checks/bm14-*.png`; snapshots in
`tmp/undercastle-preview.json`. All 11 final image files are indexed and mirrored
under `assets/blackmarsh/undercastle/` and the public asset directory. Built-in
ImageGen prompts and the two corrected source-inconsistent paintings are retained
in the [prompt log](../../../prompts/2026-09-28-blackmarsh-bm14.md); projector and
test fixes are in the [learning](../../../learnings/2026-09-28-composed-presentation-disclosure.md).

Final root verification reports **1,640 backend tests passed, three skipped**,
864 successful image decodes, and passing source/freeze, schema, text, asset,
inventory, TypeScript, lint and frontend assertions. All eight isolated browser
regressions passed. Command: `uv run --project engine-backend --locked --group qa
python scripts/verify.py --browser`; local log: `tmp/bm14-verify-final.log`.
The publication handoff reports hosted Verify against the exact
pushed commit; historical BM13 green runs do not certify this change.

BM15 remains responsible for shop/rest/document/loot controls, physical withdrawal,
continuing/fresh-party journeys, cross-district saves and real restart acceptance.
