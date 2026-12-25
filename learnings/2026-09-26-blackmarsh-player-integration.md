# Campaign player integration must preserve the transaction boundary

BM08 connects the district interpreter to HTTP, normal controls and shared combat
presentation. The frozen candidate, approved narrative and BM06 State schema stay
unchanged. Problems found during integration:

- A campaign contains an RLock and pending replay closures; generic deep-copy
  rollback is inappropriate. HTTP failure handling retains the previous Work,
  record and pending-check references. Restore live-only changes only while the
  durable revision is unchanged; never rewind a successfully committed campaign.
- A valid district view is not necessarily a valid complete player response.
  Validate maps, scenes, resources and progression projections before initial
  creation or transaction publication. Projection errors and SQL failures before
  commit must preserve disk, live state, RNG and HTTP revision together.
- Combat light eligibility originally read precombat HP through the exploration
  adapter. A hero healed in the arena still appeared unconscious to light controls.
  Use current arena HP when constructing the combat adapter; retain durable units
  as exploration owners. A synthetic healed-bearer regression covers the boundary.
- Transport types must not depend on a JSX component module. Keep the shared
  district presentation contract in the plain TypeScript library so non-JSX
  assertion compilation and UI compilation consume the same types.
- Source return means the authored original source, not a new loot pile at the
  current location. Controls must describe and enforce that ownership behavior;
  presentation must not imply arbitrary dropping or respawning.
- Both HTTP and campaign revisions matter. Retried animation acknowledgments
  retain playback ID/epoch; delayed responses must not replace newer client state.
  A stale durable campaign must reject before exposing a speculative optional check.

The passive quartet test also reproduced the already deferred F5 limitation:
stable survivors at zero HP retain turns for natural recovery. It did not prove
terminal defeat. A separate solo Cleric reached actual death and exercised the
explicit recovery control. No fast-forward, abandonment or death-rule change was
introduced to turn that observation into a passing test.

Publication follow-up: hosted W7 exposed a menu race after travel updated a saved
party. Returning to the menu and immediately opening Saved parties displayed the
previous list while the new reads were pending. Its enabled departure button sent
the old party revision; the backend correctly rejected it. Track menu-refresh
activity separately from mutations and disable frame actions until the current
refresh completes. A superseded refresh cannot clear that busy state or publish
an error; a failed current refresh clears stale parties. Keep the backend revision
guard. The Hollowbeck/one-member/cache W7 journey now holds party-list requests,
asserts departure is disabled, releases them, and proves normal departure works.
The fresh-context rerun also caught a click on server-rendered Credits before
client setup had completed: the button took focus but never opened the menu or
established a session. Keep Continue disabled until the existing setup-restored
signal is true, so the normal click waits for an attached handler.

Existing Character Advancement, Spellcasting and Dropping to 0 Hit Points rules
remain those implemented from `rules/SRD_CC_v5.2.pdf`; see [NOTICE](../NOTICE).
Implementation/API review: primary and separate inherited-primary backend agents.
Normal UI journeys: primary. Final visual/regression acceptance remains owned by
the [BM08 delivery record](../docs/adventures/blackmarsh/BM08_PLAYER_JOURNEYS.md).
