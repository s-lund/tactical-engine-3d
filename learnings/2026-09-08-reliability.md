# Reliability findings

- Queued movement segments were created with playback ID zero. Assign an ID when a segment becomes active; pair acknowledgments with the arena epoch and expected state revision. Otherwise a late acknowledgment can finish a different walk.
- A browser transport stored native `fetch` as an instance method. Browsers rejected the resulting receiver with “Illegal invocation”; Node mocks did not. Wrap the native call, and retain real browser acceptance.
- Escape could disarm targeting during combat playback. Ignore it during combat presentation and while typing; movement Escape still sends cancellation with the captured playback identity.
- React development effects can request the same debug initialization twice. Coalesce concurrent initialization for the same query; do not weaken stale-request rejection.
- A failed resume read must propagate its connection error. Catching it as “needs initialization” could replace a still-live game after a transient network failure.
- A completed Hollowbeck settlement still exposed its payment action. Remove the action after payment and enforce the same guard in the resolver; the guard survives checkpoint restoration.
- Demo catalogs carry future spell IDs. Advancement review must filter by actual slot capacity instead of displaying all newly catalogued spells as current gains.
- JSON replacement now flushes and fsyncs before atomic replacement. Validate every journal participant and destination before materialization. Reject unknown versions and preserve damaged records rather than replacing them with an older valid-looking copy.
- The UI combat driver must distinguish hostile targets from legal bystander targets and allow final playback to transition to exploration before selecting another hero. Driver timeouts at this transition were not failed encounters.
- Named smoke checks had drifted from the UI: discovered location labels, already-selected portraits, a separate Action Surge resource and sequential spell-choice dialogs. Read backend labels/identity, wait for the actual view, and assert the current resource contract. Exploration-only fixtures now have their own UI driver.

No new combat rules were introduced. See the reliability ledger for evidence and remaining acceptance work.
