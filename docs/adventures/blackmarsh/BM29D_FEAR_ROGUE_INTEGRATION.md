# BM29d — ordinary-grid Fear and Rogue integration

Coordinator and integration author: `/root`, 4 October 2026. Original consumer
authors: `/root/fear_consumer_preparation` and `/root/rogue_consumer_preparation`;
Root independently reviewed their modules, shared packets and evidence. Root
authored and reviewed its additional adapters in separate same-agent passes.
The Fear worker independently reviewed the common skill-check change. This is
a bounded development consumer; G3, G4, G5 and BM33 remain open.

## Accepted inputs and actual consumers

- Fear `a1bfe4a12760129adba65b9acab92aa9580b8d1a`,
  [exact Verify37146812153](https://github.com/s-lund/tactical-engine/actions/runs/37146812153).
  Root integrated the reviewed v4 shared packet, SHA-256
  `60fb880a92057d6f6233dc57b5cd3ce29e0832569797b3e5f2e70f0aa77d472f`.
- Rogue `9bc5d6f172e9577db9b55b13e6ca9bcdfb9a9eb7`,
  [exact Verify37147134578](https://github.com/s-lund/tactical-engine/actions/runs/37147134578).
  Root integrated the reviewed v2 packet, SHA-256
  `38c6365bba3e062dd5c1f3e442cc57faf316757dca9bdd714f013e9a4cefbe22`.

Production GameSession now dispatches Fear, Cunning Strike and Uncanny Dodge.
It preserves the accepted Mass Healing Word, navigation, class/slot/restoration
and ordinary action consumers. Cunning Strike retains the weapon hit, asks
before Sneak Attack dice, pays its one-die cost before critical doubling, and
uses the actual personal Poisoner's Kit for Poison. Withdraw uses its retained
independent movement award. Uncanny Dodge offers a visible completed hit,
retains final damage faces/types and halves once before defenses; its Reaction
is shared with Shield and Opportunity Attacks.

The generic spell finisher and the separate Acid Arrow/Spiritual Weapon
finishers now offer that same decision. Acid Arrow's later damage remains a
separate timed effect. Poison expires on an actual global-round fallback when
its source can no longer receive an individual turn; quiet time uses the
existing world clock. A Fear source lost during queued movement releases the
remaining turn for actual AI planning with the already spent Dash. Queued
Opportunity Attacks recheck sight before spending a Reaction or rolling dice.
Fear's printed catalog metadata puts its control in Spells and does not add it
to the accepted ordinary spell-selection scope.

Source: Fear, Frightened, Cunning Strike, Uncanny Dodge, Acid Arrow, Spiritual
Weapon, Dash and Opportunity Attacks in
[rules/SRD_CC_v5.2.pdf](../../../rules/SRD_CC_v5.2.pdf); attribution: [NOTICE](../../../NOTICE).
Source-owned held equipment is removed from actual personal records before
gear refresh/aftermath. Durable pickup, light-fuel recovery, focus admission and
measured drop heights remain required integration work.

## Verification and inspected controls

Combined consumer checks passed139 cases in52.83s. Root's actual L2/quiet/round
checks passed8 cases in1.12s. The actual queue/sight/projection and historical
release checks passed5 cases in2.28s. Diagnostic fixture checks passed54 cases
and86 aliases. These use ordinary diagnostic actors, not the earned BM23 party.

The first complete combined verifier passed3,359 backend tests/three skips,
but failed two historical release tests and four freeze gates because the new
common Frightened skill-check hook changes `srd/checks.py`. This was an
unsuccessful run. Four narrowly scoped cumulative BM29d release records retain
each original freeze and prior release, repeat their original hashes, and
release exactly that one additional reviewed path. A legacy test now selects
the latest exact-target cumulative v1 release while preserving the original
Rope release assertion; it no longer assumes only one release can ever exist.
The stable second run reached the last backend tests without assertion failures
but timed out after 1,200 seconds; every static/frontend gate and all 936 image
decodes passed. It remains unsuccessful. The complete backend suite now has
a bounded 1,800-second budget, with a 45-minute hosted job to retain all browser
journeys. All other step limits and every check are unchanged. The third stable
combined root verifier passed: 3,364 backend tests/three existing skips in
1,140.17 seconds, all 936 image decodes, all source/schema/freeze gates and
TypeScript, zero-warning lint and frontend assertions. Publication remains
pending its new exact-commit hosted Verify; earlier branch CI does not certify
this combined revision.
The retained successful log is `tmp/blackmarsh-parallel/coordinator/fear-rogue-integration-root-attempt3.log`,
SHA-256 `0cd8cb80baaee97bb586b8b3fa1ad1a1d22433c4aff72731123f0ce447ce2ce2`.

Root operated one disposable QA server pair on3042/8042 with separate data and
the official Playwright MCP. Normal map clicks reached Cunning Strike; choosing
Trip used two Sneak dice and applied the failed-save Prone effect. Uncanny Dodge
Use reduced rolled3 to1; Skip took3. The subsequent individual turn correctly
refreshes the Reaction. Fear preview/Cancel retained two slots and its Action;
Confirm spent one slot/Action, resolved one Wisdom save and projected the actual
Frightened source. The corrected Spells menu, concentration icon and source
badge were inspected. Root read all four 1920×1080 yaw preview PNGs, plus the
1366×768 and 3440×1440 previews. The narrow top information region deliberately
scrolls; the confirmation text and both controls remain visible on the bar.

Retained PNGs/logs live under gitignored `tmp/`; relevant names start
`fear-rogue-`. The first Trip image exposed a missing icon; Root generated four
dedicated physical Rogue icons, reviewed their source images and resized exact
RGBA256×256 derivatives. Both rich manifests and source/public/generated copies
are synchronized. Uncanny Dodge's new icon and the refreshed 1366×768 Cunning
Strike modal were inspected. Actual Poison choice applied its failed-save
condition and retained the two paid Sneak dice. The diagnostic actors' generous
HP and scripted rolls are declared; no earned-party outcome is implied.

Measured Fly interactions, botanical procedure3/candidate/runtime admission,
true combined restart/manual saves, native corpse/material consumers, burning
object clocks, actual owned equipment recovery and the earned level-five route
remain open. Neither branch CI nor these diagnostic screens closes those gates.
