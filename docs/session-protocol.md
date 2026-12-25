# Live session protocol

The visualizer creates a UUID per browser tab and sends `X-Game-Session` on every request. Reloading the tab retains that ID. A live-tab probe prevents an opener-created tab from reusing inherited session storage. Characters, saved parties and checkpoints remain a shared library.

Read `GET /game/state` before sending a mutation. Responses expose `X-Game-Incarnation` and `X-State-Revision`; game state also includes `session_instance` and `state_revision`.

Every mutation supplies:

- `X-Game-Session`: the tab UUID.
- `X-Game-Incarnation`: the identity returned by the current backend runtime.
- `If-Match`: the observed numeric state revision.
- `X-Request-Id`: a fresh UUID for the logical operation.

`POST /characters/preview` is a read-only projection: it does not advance the game revision or invalidate an outstanding intent.

After an uncertain network failure, retry the exact request with the same request ID, body and revision. The server replays retained successful responses without executing them again. Reusing an ID with a different request or sending an outdated revision produces HTTP 409. Fetch current state before issuing a new intent. The replay cache retains the latest 64 successful requests per live session; revisions still prevent old requests from mutating state after eviction.

For `settle_move`, `settle_combat` and `cancel_move`, include the displayed `playback_id` and `playback_epoch` beside `action` in the JSON envelope. A delayed acknowledgment cannot settle another movement segment or another arena. Clients should ignore older state responses, including responses from a retired incarnation.

Mutations are serialized, including shared-library transactions. Failed mutations restore the live session snapshot. Durable party/stash journals retain their existing commit-and-roll-forward semantics. Saved-party revisions independently protect shared progress between sessions.

The browser binds a queued mutation's revision when dispatching, after preceding mutations in the same tab complete. Its original incarnation is retained, so an intent queued before a restart cannot silently cross into the new runtime. Once dispatched, uncertain retries keep the same revision, request ID and body.

A backend restart discards live sessions. An old mutation is rejected with a checkpoint-recovery message. Fetch state, then load the last exploration checkpoint. Refreshing a browser while the same backend is running resumes the live arena, including pending playback. Combat is not a durable checkpoint.

Headerless requests retain the historical direct/debug arena for existing Python integrations and fixture tooling. They do not participate in the tab protocol; new interactive clients should always send session headers.

## Visualizer Client Orchestration & Wire Type Contract (Post-R6 `V1`–`V3`)

- **Generated wire contract (`scripts/export_api_types.py` → `map-visualizer/lib/generated-api.ts`):** Request/response envelopes, discriminated unions (`GameAction`, `Playback`, `QuietMoveAction`, `QuietMoveTarget`, `CampaignIntent`, `ObjectAttackIntent`), revisions, error payloads, and `ArcOptionView.launch_intent` (`ArcLaunchIntentSpec`) are generated deterministically one-way from backend FastAPI/Pydantic schemas and verified by `scripts/verify.py --scope contracts,frontend`. Regional launchers consume backend-supplied `launch_intent` verbatim (`map-visualizer/lib/regional-launch.ts`) instead of hardcoding arc-to-method switches.
- **Single displayed-arena selector (`map-visualizer/lib/arena-selection.ts`):** Initial load, campaign updates, refreshes, and resumes all derive the displayed arena through one pure selector (`resolveDisplayedArena` / `selectNextArenaPreservingDecision`), rejecting stale revisions, retired incarnations, and cross-mode in-flight overwrites without inventing frontend-only game state.
- **Focused orchestration hooks (`map-visualizer/app/hooks/`):** `useSessionRestoration`, `useCampaignOrchestration`, `usePlaybackAck`, and `useArenaInput` preserve the existing serialized transport queue (`sessionTransport.ts`):
  - `useSessionRestoration` separates `restoreGenerationRef` from `menuGenerationRef`, so dismissing `StartupCredits` never cancels an in-flight tab-reload restore and never kicks an already-restored active play session back to the menu, while explicit user navigation (`returnToMenu`, `enterPlay`, `enterCampaign`, sub-screens) invalidates stale restores.
  - `usePlaybackAck` tracks `ignoredKey` and `settlingKey` across `settle_move`, `settle_combat`, `cancel_move`, and `flight_cancel`, preventing duplicate cancellation mutations on rapid repeated `Escape` presses while allowing new playback envelopes to settle cleanly.
  - 90° isometric camera yaw (`Q`/`E` / `setRotationSteps`) remains strictly local presentation state, and all tactical overlays stay anchored on world XZ coordinates.
