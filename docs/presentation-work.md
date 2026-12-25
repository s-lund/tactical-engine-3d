# Controls, readability and art

Accepted scope, 8 September 2026: mouse play with Q/E rotation; formation before every combat; existing character identities; indexed creator art plus saved custom requests. Keyboard tile/target navigation remains deferred by the player.

## Formation

Normal sandbox initialization/start and every authored adventure encounter enter a backend-owned deployment phase. The same nine tiles come from `deployment.py`, using encounter and approach. The Mill's water arenas enter from the east; the authored winch flank enters from the north. Diagnostic pose/ability fixtures may skip setup.

Select a portrait or hero, then click a highlighted tile to place them. Clicking an occupied ally tile swaps the two heroes. Use portraits to change selection without swapping. Selection and placement spend no movement, Action, Bonus Action, spell slots, items or other resources. Downed members remain downed. Confirmation ends setup exactly once; normal movement and combat resume. Q/E changes only camera yaw, and text inputs retain keyboard focus. Mouse ground-plane hover remains unchanged.

The backend reserves the complete 3×3 zone. Any conflicting authored enemy/scenery is relocated to the nearest unoccupied, in-bounds position outside it before hero placement; it keeps identity, facing and resources. Placement validates complete footprints and rejects tiles outside the zone. Formation survives browser refresh within the active tab/session. Exploration checkpoints retain their existing save semantics.

## Creator artwork

The Confirm step previews the suggested species/class appearance after equipment choices. The player can choose any complete indexed player appearance. Every choice includes idle, attack, defend, hit and portrait assets. Pictured equipment is presentation and never changes equipped items, scores, class or abilities; the library does not promise an exact equipment variant.

“Request custom art” saves an editable identity prompt on the character record. The saved-character summary exposes the prompt, character ID and a downloadable request. This is an agent-assisted commission, not a running image-generation service or an automatic job queue.

For a commission:

1. Read the saved request and current character record. Reuse established identity decisions. Generate only the idle South preview using the asset-creation skill.
2. Show that preview and wait for the player's acceptance. A rejection changes the preview; it does not start the other directions.
3. After acceptance, create and inspect eight directions of idle/attack/defend/hit and a 384×512 portrait. Preserve the canonical cell, foot anchor, binary alpha and camera conventions.
4. Register a dedicated backend `UnitKind` and matching frontend type; add rich bindings to `assets_index.json`, then run `scripts/sync_assets.py --write`. Never replace a shared hero kind to personalize one character.
5. Bind the accepted indexed kind with `PATCH /characters/{id}/appearance` and `{ "kind": "accepted_kind" }`, preserving the character's mechanics, equipment, stash and progression. The endpoint also accepts an optional edited `art_prompt`; it never re-finalizes the character. Verify the saved record and a fresh adventure. Existing running adventures/checkpoints keep their recorded appearance until explicitly updated.
6. Run pixel checks, inspect map screenshots at four yaws and combat poses, and verify the portrait. Record prompts and the accepted-preview reference.

## Scene consumers

River bandits retain their human identity and portrait, with crossbow idle/attack/defend/hit art. The sandbox short-sword bandit keeps its weapon. Surrender is an exploration illustration tied to the actual undercroft surrender outcome; defeated combatants are not left on an empty arena.

Kessel retains his hatchet, foreman's seal and appearance. Backend water state paints a waterline/ripple on his existing sprite. Undertow serializes the defender's original tile alongside its already-resolved destination. The renderer animates that displacement, then holds the water effect; it does not move a logical unit or resolve a second action. The existing Escape action is exposed as “Escape hold.” Departure art is tied to the authored peaceful ledger resolution and gives way to the turning wheel after restart.

Starry Wisp has its own four-frame, omnidirectional pale stellar mote. This replaces only its projectile-art ID. The existing bounded resolver remains unchanged; the remaining illumination/invisibility rule slice is not certified by this artwork. Rule reference: “Starry Wisp,” page 165, `rules/SRD_CC_v5.2.pdf`.

Directional and downed repairs preserve the existing creatures. Round scenery, radial swarms and unadorned bone piles can remain direction-invariant; directional combatants must not silently repeat South or become a different species on defeat. Tavern world models remain conditional on an actual scene; no new aftermath story is invented.

## Repeatable review

`scripts/qa_presentation_fixtures.py` supplies disposable gallery, downed, water, projectile and authored-outcome cases through the existing QA harness. Production exposes none of those mutation routes. `scripts/import_pose_render.py` splits reviewed generated panoramas and calls the canonical asset stitcher and pixel checker. Source renders remain with their assets.

Run `scripts/verify.py` and the affected browser matrix. Browser evidence must include actual PNG inspection; animation evidence is separate from held-pose screenshots. Recheck four yaws, idle/attack/defend/hit/downed, feet/overlays/portraits/projectiles/tree zoom, desktop sizes, south-edge visibility, long logs/tooltips and focus/errors when those consumers change.

## Acceptance, 8 September 2026

`scripts/verify.py` passed: 693 backend tests, asset manifests/copies/decoding, 22-identity directional coverage, generated catalogs, skill mirrors, fresh route types, TypeScript, zero-warning lint and frontend assertions. Full output is in `tmp/p-root-verify-final.log`. New render imports also passed the canonical pixel/foot-anchor checker.

Official Playwright MCP exercised disposable services on ports 3041/8041. The following PNGs were opened and inspected in `tmp/visual-checks/`:

| Check | Evidence / result |
| --- | --- |
| Five poses × four camera yaws | `p-gallery-{idle,attack,defend,hit,downed}-yaw{0..3}.png`; all assets loaded without errors; `scripts/qa_presentation.js` reproduces the matrix. |
| Formation and mouse swaps | Four-yaw deployment and smaller-desktop checks; fighter/mage swapped through actual tile clicks without resource changes. Normal creator → start → refresh retained pending formation and the chosen mage appearance on a Fighter; confirmation ended setup. |
| Kessel water / actual motion | `p-water-before-final.png`, `p-water-held-final.png`, `p-undertow-motion-{1,2}.png`; backend origin `(2,7)` animated toward the resolved destination. Dry allies stayed dry. Escape cleared both conditions and spent the existing Action. |
| Starry Wisp / actual flight | `p-wisp-animation-{1,3,5}.png`; pale mote travels to the bandit, backend projectile asset is `starry_wisp`, playback settles with no pending/failed assets. |
| Surrender and departure | `p-presentation-surrender.png`, `p-departure-small-final.png`; whole departure illustration remains visible beside the sidebar at 1280×720. |
| Logs, tooltip and zoom | `p-long-log-tooltip.png` after ten real enemy turns; `p-tree-zoom-final.png`. |
| Creator requests and recovery | `p-creator-final.png`, `p-art-retry.png`; Q/E typed into the request, saved download retained the text, a simulated appearances 503 showed Retry and recovered all seven options. |

The small circular N in development screenshots is Next's development indicator, not a game control. The automated image API remains outside the running game: custom requests enter the documented preview/acceptance workflow when the player asks the agent to work on one.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
