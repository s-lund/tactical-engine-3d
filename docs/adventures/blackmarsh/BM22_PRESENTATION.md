# BM22 — lower-works presentation

Status: complete for BM22 development presentation, 2 October 2026. Primary: Codex (GPT-6), integration,
asset direction, writing and a separate same-agent review. Built-in ImageGen
supplies new bitmap art. No independent reviewer is claimed.

## Integration and acceptance plan

The accepted [BM21 revision-2 import](imports/undercastle-l2-v2/run-01/candidate.yaml)
remains the gameplay source. Its raw output, manuscripts, catalogs and frozen
evaluation evidence remain immutable. Presentation companions reuse approved
text and the nine [BM19a environment images](BM19A_ASSETS.md).

| Work | Owner | Dependencies | Required evidence |
| --- | --- | --- | --- |
| Wight art | C, directed/reviewed by primary A | [locked asset brief](BM19_ASSET_BRIEF.md), asset-creation workflow | Five directional sheets, portrait, synchronized indexes and public copies; pixel checks, contact sheets, four idle yaws, held combat poses and HUD inspect |
| Composed presentation and objectives | A | BM21 accepted import, opening + undercastle@3 | Validated companion, seven visited-room markers, entrance-only map, light-filtered scenes/thumbnails, Ilvaren and Thale portraits, independent quest visibility |
| Chapel art variant | A | Backend admission fact and imported description | Sealed before admission, unsealed after admission; darkness still withholds scene art |
| Drain display | A | Existing backend hp_max_reduction | Current maximum and explicit reduction visible in campaign and combat; ordinary heroes have no reduction marker |
| Development consumer | A | Accepted import and bindings | Real district projections, arrival challenge, gate choices, dark binding room and repeat visits inspected through shared components |
| Verification and closeout | A, same-agent review | All above | Targeted disclosure/regression checks; 1366×768, 1920×1080, 3440×1440 layouts; castellan arena at four yaws; root Verify; prompt/learning records and both plans updated |

Player registration, earned level-four routes and balance acceptance belong to
BM23. Existing player package pins and save compatibility remain the BM17/BM18
baseline while BM22 uses an explicitly labelled development consumer.

## Delivered behavior

The new level-two companion has 40 asset bindings and five composed maps. Its
lower-works map starts as BM19a's entrance-only schematic, adds only visited
rooms and routes with both endpoints disclosed, and retains seven visited-room
markers by the workroom. Dark rooms keep their remembered marker but withhold
scene and thumbnail image URLs unless current light permits them. The chapel
uses sealed art before admission and its unsealed art after the backend resolves
the imported description. Intrinsic dim light is preserved; snuffing a torch
does not make the chapel dark.

Thale uses the Wight portrait. His first arrival requests the existing talk
intent once; the interpreter commits its greeting flag. Re-entering the room
does not repeat the automatic challenge, and defeating him removes the portrait.
At Ilvaren's gate, two equivalent Leave actions paint one button while both
frozen interpreter actions remain available. Coalescing excludes actions with
time, effects, messages, confirmation, hero selection or once-only behavior.

The three lower-level objectives retain separate backend visibility and progress:
charting, the ledger and Atacyl's notes. The party rail, combat portraits and
inspect HUD display existing Hit Point maximum reduction. A seven-point fixture
shows Ember at 19/19 plus the reduction and Long Rest explanation; ordinary
heroes remain unmarked. No HP arithmetic was added to the frontend.

Wight art is now complete: 40 retained source renders, 40 processed raw frames,
five 2048×256 directional sheets (idle, attack, defend, hit, downed) and a 384×512
portrait. The rich indexes, public files, generated frontend tables, undead
catalog and isolated `?check=wight` diagnostic agree. That diagnostic adds the
exact existing BM20 Wight beside the mage without replacing the party. All five
sheet checks and gray/checker contact reviews pass. The built-in image service
accepted the new generation in this task; BM19a's rejected attempts remain in
their historical record.

## Acceptance evidence

Official Playwright operated one isolated frontend/backend with disposable data.
Primary opened and inspected every listed screenshot. Art snapshots use the
accepted raw candidate and real projections, with synthetic entry XP, prior
wins and trap bypass labelled in the developer UI. Live fixtures use the shared
ordinary HUD and real talk, travel, dismissal and combat/deployment intents.

| Check | Result and scratch evidence under `tmp/visual-checks/` |
| --- | --- |
| Wight identity, scale, feet and opaque torso | `bm22-wight-idle-yaw0.png` through `yaw3.png`; all four inspected beside the mage |
| Combat pose identity | `bm22-wight-attack.png`, `-defend.png`, `-hit.png`, `-downed.png`; coherent strike, brace, recoil and fallen side collapse |
| Live enemy bust | `bm22-wight-inspect.png`; matching face/gear and exact existing 82/82 maximum |
| Room art and disclosure | `bm22-scene-{chapel-unsealed,descent,hall,archive,ring,cistern,workroom}.png`, plus the live castellan shots; no future room URLs on descent; dark-ring art absent |
| Complete remembered map | `bm22-seven-room-map.png`; seven visited markers, only the current dark room lit; map expansion and closing work through the shared component |
| Once-only challenge | `bm22-arrival-1366.png`, `-1920.png`, `-3440.png`; one observed talk at revision 59, ordinary Cistern out/back travel at revisions 60/61, no second automatic talk |
| Dark binding-room withdrawal | `bm22-dark-ring-1366.png`; Withdraw actually returns to Hall of oaths |
| Gate choice | `bm22-gate-1366.png`; projection has exactly one Leave; live dismissal returns to the normal Ilvaren talk control |
| Objective panel | `bm22-commissions-1366.png`; chart and ledger progress separate; notes follow their own authored visibility |
| Rest/light controls | Live Supplies & rest panel inspected after withdrawal; available Short Rest, Light and unpack controls paint backend options |
| HP reduction | `bm22-drained-1366.png` and `bm22-combat-drain-1366.png`; 19/19 plus seven-point marker; formation confirmed and Ember selected on her actual turn |
| Map layout repair | `bm22-map-fix-1366.png`; readable map after the fifth tab wraps, with scrollable controls; live 1920×1080 and 3440×1440 compositions also inspected |
| Four arena consumers | `bm22-combat-{hall,ring,cistern}-yaw0.png` and `bm22-combat-castellan-yaw0.png` through `yaw3.png`; original gray tactical grid, correct creatures and deployment overlays |

Eleven new presentation tests cover disclosure, darkness, description variants,
arrival/revisit/defeat, pure projection, package pins, independent objectives,
duplicate dismissal and the drain display fixture. The Wight diagnostic check
and deterministic settlement transport fixture also pass. The first full Verify
exposed stale fixture documentation, incorrect historical release hashes and an
unseeded transport fixture; all were fixed. A subsequent full root Verify passed:
**1,820 backend tests, 3 skipped; 894/894 indexed image decodes**, all schema,
text, manifest, freeze, inventory, TypeScript, lint and frontend assertions.
The separate isolated baseline browser smoke also passed. Final root Verify
passed again after the dismissal safeguard, with the same counts. Its log is
`bm22-verify.log`; browser smoke is `bm22-browser-smoke.log`. Owned QA services
were stopped after inspection.

The [BM22 v3 release](candidate-contract-v3-bm22-release.json) preserves the
historical freeze hashes and predecessor entries, advancing only the previously
released campaign_player.py presentation path. All manuscripts, catalogs, raw
imports, procedure freezes and BM21 evaluation evidence still validate unchanged.
The player package registry still contains only the opening and undercastle@3.
The development page is unavailable in production and sends only its selected
filtered snapshot to the client.

Initial publication `d8c9f2214e76a0b99545d86312d69ddc3c76c2f4`
[failed hosted Verify](https://github.com/s-lund/tactical-engine/actions/runs/36962470700):
eight presentation checks could not create preview storage because a fresh
checkout has no ignored `tmp/` parent. All other root checks, including the eight
browser regressions, passed. The callable preview generator now creates that
parent itself. A fresh-directory regression reproduced the failure before the
fix; all 12 focused preview/presentation checks pass afterward. The publication
handoff records the follow-up commit and its exact hosted Verify result.

Local acceptance was completed on the worktree based on
`545ec8a27cc6b96507882a437e558c0620f351aa`. Publication was authorized on
2 October 2026; the publication handoff records the exact commit and hosted
Verify result separately. BM23 remains the next milestone: normal-player registration,
continuing-party journeys to earned level 4, save/restart acceptance and balance
review, including the existing Life Drain lethality finding. This art setup does
not certify those journeys or general campaign delivery.

Reproduction and asset prompts: [prompt log](../../../prompts/2026-10-02-blackmarsh-bm22.md).
Fixes: [learning record](../../../learnings/2026-10-02-bm22-presentation.md).
Dynamic interface wording has a dedicated [same-agent review](../../writing/bm22-interface-review.md);
it remains in the current frontend label consumer, not a newly extracted catalog.

Source credit: Blackmarsh text and cartography by Robert S. Conley (CC BY 4.0);
see [SOURCE_REVIEW.md](SOURCE_REVIEW.md). Rules attribution: [NOTICE](../../../NOTICE).

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
