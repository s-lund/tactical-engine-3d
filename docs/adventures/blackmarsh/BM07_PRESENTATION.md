# BM07 presentation delivery

Complete for the bounded BM07 presentation slice, 26 September 2026.
Baseline BM06 commit `652068a174862a22387817a6558e743e344dd349`
has a [passed Verify run](https://github.com/s-lund/tactical-engine/actions/runs/36246627389).

## Bounded delivery

Delivered a separate validated presentation package for the unchanged v2 run-01
candidate. Backend discovery derives from BM06's durable known/visited locations;
presentation adds no save fields or gameplay fingerprint changes. The reusable
map consumer accepts explicit asset URLs with its existing legacy fallback.
A development review consumer exercises actual backend projections, approved
prose and images. Picker registration and normal campaign REST/player journeys
remain BM08.

Primary owns source/art direction, frontend, integration and visual review.
The separate `bm07_map_audit` agent owns the presentation projector and tests,
using the inherited primary model. No lower-model/independent art reviewer is
claimed. Primary performs a distinct editorial/continuity pass on review UI copy
under the text-authoring skill; existing frozen story text is reused unchanged.

## Source geometry and disclosure brief

Reviewed the standalone region and town JPGs and the keyed PDFs rendered in
`tmp/pdfs/blackmarsh-{region,castle}.png`. The region is five-mile hexes; Castle
Blackmarsh is 0913, the lighthouse 0712. The abstract charter remains in the
southwestern bay/inlet and never approaches 0909. The town is forty-foot hexes:
castle at the north, docks east, walls and Greenfield Hamlet south. Map anchors
were checked against generated images and retained separately from them.
Town labels are the source establishments; no castle dungeon or extra travel
destination is introduced. Interiors are original bounded opening adaptations,
not purported source floor plans.

Public paintings contain no hidden interiors, secret markers, text or route
lines. Each of the four lighthouse rooms receives a separate structural image;
room art must omit portable supplies, caches, people and condition-dependent
obstacles. Revealed room images may also fulfill their scene-background request.
The dark store shows no room image without light. Dialogue portraits for the
two scavengers reuse the approved bandit art; Mara and Oren receive distinct
portraits. All 19 frozen asset requests receive explicit reviewed bindings,
including deliberate reuse, without changing their frozen pending statuses.

Only the standalone maps are generation geography inputs. Existing repository
paintings are style references. Do not use booklet illustrations or the separately
licensed Southland combined map. Record Conley's CC BY 4.0 attribution and the
painted modifications alongside delivered assets.

## Acceptance completed

- [x] Validate asset/request/subject/route/text identities, anchor bounds and public
  backgrounds. Reject hidden-node, edge, image and geometry disclosure.
- [x] Confirm discovery survives disk restart and rejected intents add no knowledge.
- [x] Review actual generated maps/portraits/scenes in the shared consumer, including
  partial lighthouse, darkness, expanded and narrow layouts; inspect screenshots.
- [x] Validate both asset indexes/public copies, legacy map regressions, frozen
  candidate/text/source checks and root Verify.
- [x] Update root PLAN.md and campaign PLAN.md with actual evidence and limitations.

## Consumer and verification evidence

- Implementation: `adventure/district_presentation.py` exposes
  `load_presentation(..., require_complete=True)`, `build_maps` and `build_scene`.
  The strict manifest is
  `engine-backend/adventure/fixtures/blackmarsh_opening.presentation.json`.
  Request/subject/visibility validation rejects shared concealed images from
  different rooms. The full manifest and hidden names/geometry never enter the
  client projection. Present actor portrait names resolve approved catalog text.
- **Final root Verify passed: 1,440 backend tests passed, 3 skipped**, including
  all **37 new presentation checks**, plus source/freeze/text/index/mirror/full
  image decoding, TypeScript, lint and frontend assertions. Final local log:
  `tmp/bm07-verify.log`. Earlier separate legacy-map regression run: 18 passed.
- Official Playwright MCP inspected 1440×1000 scenes for harbor/town, temple/Mara,
  inn/Oren, landing/Tavin, tower, beacon, lower, dark store and lit store; the
  region map was expanded and Escape restored focus to Expand. A 390×844 temple
  check showed intact portrait/name/prose, town map and no horizontal overflow.
  Primary opened/read the screenshots. Existing Drowned Mill map/image fallback
  was also inspected; this was a presentation regression check, not a new journey
  certification. Scratch images are `tmp/visual-checks/bm07-*.png` and are ignored.
- Browser resource inspection in the dark-store state returned no request for
  `/blackmarsh/store.png`; scene background was absent. The lit state displayed
  the empty room without revealing its supplies/cache. A tower-only visit showed
  only landing/tower; lower exploration omitted the unvisited store node/edge.
- Review corrections: invented western sea and beacon barrel removed; public
  route bends no longer paint legacy door markers; exterior thumbnails use
  authored anchors; visited upper/lower rooms have accurate levels; route lines
  are thinner on painted maps and compact markers retain a 28-pixel minimum.
- Twelve delivered images plus the existing bandit portrait produce thirteen
  unique files for nineteen requests. Index/mirror tests follow every binding.
  Attribution is in [the asset record](../../../assets/blackmarsh/ATTRIBUTION.md)
  and the preview. [Prompt/editorial record](../../../prompts/2026-09-26-blackmarsh-bm07.md).

## Reproduce the review

From the repository root:

```text
uv run --project engine-backend --locked python scripts/preview_blackmarsh.py
```

Run the normal Next development server, then open
`http://localhost:3000/dev/blackmarsh`. The script writes ten recorded snapshots
to ignored `tmp/blackmarsh-preview.json` through actual backend intents and saves
the executed intent list beside each. The server sends only the selected state;
snapshot links do not prefetch future states. This page is disabled outside
development. It is explicitly read-only, with map travel disabled.

The illustrated regional charter anchors are landing `(25.8,55.5)` and harbor
`(33.8,62.8)` percent, with intermediate points `(30,57)` and `(34.8,59)`.
They stay in the southwest bay/inlet, south of the source's 0909 sector. These
are reviewed painting coordinates, not a replacement hex survey or sailing
simulation. Town markers place the quay east, Thor's temple beside the western
gardens (source key 3), and Scholar's Inn south of the market (key 5). Lighthouse
interior cards are a schematic beside/on the exterior painting; no excavated
floor plan is implied.

## Remaining boundary and handoff

BM07 is locally complete. Publication was authorized after this local checkpoint;
the publication handoff records its exact commit and hosted Verify result.
The linked BM06 green run certifies only that earlier baseline.
BM08 supplies normal REST/picker integration, party selection, actual travel and
actions, save/recovery controls and full intended-party/legacy player journeys.
The preview uses a resource-bearing backend test party, not the proving quartet.
No new combatant/pose art or new mechanics were commissioned here. Tavin/Bera use
the already approved bandit appearance; the recorded dialogue shows only Tavin,
matching backend speaker eligibility. Wider import, strategic exploration and
later campaign progression remain on the root/campaign roadmaps.

The four other accepted imports retain backend discovery tests, but the reviewed
visual manifest targets run-01. Imports with grouped interior art requests cannot
reuse a whole secret-room sheet; they require explicit independent room bindings
before receiving equivalent visual acceptance.

SRD-derived mechanics remain governed by [NOTICE](../../../NOTICE).
