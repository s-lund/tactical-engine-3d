# BM22 presentation and Wight art

Requested 1 October 2026: “BM22 should be next.” Delivery work continued into
2 October. Primary Codex performed implementation, asset direction, a dedicated
interface-writing pass and a separate same-agent continuity/editorial review.
Built-in ImageGen generated the bitmap art. No subagent or independent reviewer
was dispatched.

## Implementation input

Read root and campaign PLAN.md, BM19 asset brief, BM20 consumers and the accepted
BM21 revision-2 raw candidate plus evaluator erratum. Read story-to-game,
asset-creation, ImageGen, visualizer-playwright and text-authoring workflows.
Implement BM22's presentation consumer against that exact raw candidate. Preserve
frozen manuscripts, catalogs, contracts, imports, procedure/evaluation evidence
and normal player package registration. BM23 owns earned level-four journeys and
balance acceptance. Reuse BM19a's nine environmental images.

Project seven discovered rooms on an entrance-only map. Filter discovery and
lighting before publishing image URLs. Select the chapel's unsealed illustration
from its already resolved imported description. Use the same Wight portrait for
Thale's dialogue and combat inspection. Deliver the authored once-only arrival
challenge through the existing talk intent. Collapse equivalent zero-time,
repeatable, message-free Leave dismissals in the opted-in projection only.
Display existing backend hp_max_reduction; hp_max is already reduced.

## Image direction and corrections

The locked brief defines the original Wight officer: gaunt intact grey-brown
skin, long lank grey hair, pale sunken eyes without glow, worn dark studded
leather, faded dark-red sash, compact boots, plain steel longsword, one slung
longbow and one quiver. No shield, helmet, cape, blood, wounds or exposed bone.
South is the identity master. Each other direction orbits that whole figure;
head, torso, hips and boots agree. A 40-degree downward isometric camera, black
void, muted realistic painted materials and generous margins govern all frames.
The South portrait is a 3:4 painted head-and-shoulders bust of the same officer.

[Recovered exact final directional prompts](2026-10-02-bm22-wight-prompts.json)
record 39 retained prompts. The source renders preserve all 40 final frames.
The South idle master and portrait's verbatim generation prompts were not
recovered in this subset; the brief and resulting source images retain their
identity contract. The service accepted generation in this task; no alternate
image service or moderation workaround was used.

Repair passes lowered the idle sword tip and bow extent; replaced an upright
downed crouch with a curled side collapse and empty hands; removed extra rear
arrows; lowered a guard blade that shrank body scale; repaired hit NW facing;
and compacted attack NW/N stance and blade extent after center/feet checks failed.
One reviewed enclosed void between the West sword and thigh uses void-seeds.json.
Renderer placement, foot pivot, nudge, alpha pipeline and filters stay intact.

## Reproduction

Publication follow-up, 2 October 2026: “please commit, push and let the ci do
it's thing”. Publish the locally verified BM22 changes and inspect the hosted
Verify run for the exact pushed commit; report its result in the handoff.

Initial CI exposed a missing ignored scratch parent in the imported preview
helper. Reproduce it with a fresh-directory regression, create that parent in
`generate()`, run the focused checks and root Verify, and publish the isolated
correction without incorporating concurrent BM23 work.

Run with the repo's uv environment:

```powershell
uv run --project engine-backend --locked python scripts/preview_undercastle_l2.py
uv run --project engine-backend --locked python scripts/sync_assets.py --write
uv run --project engine-backend --locked --group qa python scripts/qa.py --serve --serve-seconds 3600
uv run --project engine-backend --locked --group qa python scripts/verify.py
```

In the isolated frontend, open /dev/blackmarsh?chapter=undercastle_l2 for the 23
recorded art snapshots. Later wins, entry XP and trap bypass are labelled
synthetic setup. The disposable /_qa/bm22 fixtures supply gate, arrival,
dark-ring and drained-combat states to the shared live HUD. The latter seeds a
seven-point reduction through the existing drain primitive, synchronizes the
party record and starts the real castellan encounter. It proves display only.

For each held pose, build_sheet.py consumes source_renders, writes raw_frames
and a 2048×256 sheet, using the reviewed void seed where applicable; then
check_sheet.py with --pose idle/attack/defend/hit/downed must pass. Copy sheets,
portrait and raw frames into the public tree; sync_assets.py keeps rich indexes
and generated frontend bindings aligned. Official Playwright is the browser
operator; read each screenshot before recording acceptance.

Rules provenance: Wight and Hit Point maximum reduction/Long Rest in
rules/SRD_CC_v5.2.pdf; repository NOTICE supplies the required attribution.
