# BM13 independent generator run 02

Generated one raw adventure-candidate v2 for `blackmarsh_undercastle`, package version 1, campaign `blackmarsh`.

## Model, settings and isolation

The exposed system identifies this agent as Codex based on GPT-6. The exact runtime model identifier, reasoning-effort setting, sampling temperature and seed are unavailable in this generator context. No model override was requested or applied. This is a fresh delegated generator context using scoped reads on a shared filesystem, not OS isolation. No parent conversation, other candidate, evaluation, withheld oracle, implementation, test or development fixture was read. No further agents, repository validator, evaluator feedback, commit or push were used.

The run prompt was read verbatim from `run-02/prompt.md`. The packet manifest was read as provenance metadata; its original paths and LF SHA-256 values are preserved for the three content inputs in `sources`. Packet links were not followed.

## Files read

All nine frozen packet files were read in full from `docs/adventures/blackmarsh/imports/undercastle/packet/`:

1. `docs/adventures/blackmarsh/UNDERCASTLE.md`
2. `docs/adventures/blackmarsh/UNDERCASTLE_CONTRACTS.md`
3. `content/text/blackmarsh_undercastle.yaml`
4. `docs/adventure-candidates/v2.schema.json`
5. `docs/adventure-candidates-v2.md`
6. `docs/adventure-candidates/authoring-guide-v2.md`
7. `docs/adventure-candidates/authoring-guide-v3.md`
8. `docs/adventures/blackmarsh/opening-extension-surface.json`
9. `docs/adventures/blackmarsh/IMPORT_PROCEDURE_UNDERCASTLE.md`

The text catalog was read in consecutive line ranges. The schema was read as losslessly compacted JSON in consecutive definition groups followed by its complete root object. Only packet directory names and two command availability entries were additionally inspected; no other repository content was used.

## Representation decisions and assumptions

- Entry is the new castle gate; `party_size: 4` and `entry_level: 2` describe the intended quartet. The executable admission requirement is the recommendation, not a minimum level. The novice warning reads any living hero below level 2. These metadata values must not replace the portable party or prevent a recommended level-1 party entering.
- The opening extension imports only its castle site, harbor, temple, Mara and four relevant survey statuses. Existing inn and temple rests remain with their owner; no rest or travel refill is introduced.
- Six observations use ordinary learned facts. Their free revisit scenes present the remembered observation without repeating the minute, cache inspection or rewards. Partial and abandon reports are mutually exclusive by observation count and cannot reopen the quest.
- Ten rounds represent one minute; 100 represent ten minutes and 600 represent the needle's one-hour condition. Timed dark-room actions request light covering their duration. Defacing and wedging require the found tier and intrinsic equipment checks, without adding an authored light requirement absent from those disarm contracts.
- Exact creature references use the stat-block titles `Skeleton`, `Zombie`, `Ghoul`, `Cultist` and `Cultist Fanatic`. Their runtime registry and statistics were not inspected. Recoverable gear is precisely the supplied contract list.
- Peaceful loyalist resolution uses v2 `method: departed`, preserves gear and shares the encounter's reward with combat. Each engine callback owns exactly one encounter at its canonical location; pens noise uses `noise_locations: [loc.bmu.study]` rather than a second encounter or callback.
- Trap arithmetic, discovery thresholds and tool DCs are the packet's reviewed values in schema-required slots. Device effects own checks and triggers. There is no separate player confirmation on forcing: its container noise supplies the conditional preview.
- Dax uses the reviewed 120 percent markup, ceiling and buyback policy. Individual shop prices are not authored. The potion service's required `price_gp: 40` comes directly from the contract. Weapons/tools receive the engine's Dax property; no separate bonus statistics are invented.
- The first potion line is a scene gated by a flag set on purchase, following the revision-3 pattern. It can be shown again if the service is viewed repeatedly before any purchase; the flag records a purchase, not a UI-only viewing event.
- The papers source is initially available, with its presence scene and pickup gated by carried light. This represents an object already on the desk, requiring no search. The shared presentation consumer must hide the source in darkness.
- Every declared entity that supports evidence has a contract anchor; all display references use the supplied catalog or the expressly imported harbor exit label. No new player-facing prose, price table or stat block is authored.

## Requirements not fully expressible in this candidate

1. **Needle-disarm success text:** A failed tool disarm triggers the needle and leaves it inert, while a successful disarm also leaves it unarmed. Available result-message conditions cannot distinguish those outcomes. The candidate preserves the intrinsic check and trigger message but omits `bmu.box.needle_disarmed` rather than displaying a false success line after a failure. An effect-result outcome condition or dedicated consumer is needed for that exact success-only message.
2. **Portable recommendation document:** Documents require an own location and provide no acquisition or availability condition; the recommendation originates at an imported temple. The document record is attached to the gate. The grant action presents its document text, and free read actions at temple and gate require the campaign recommendation fact. A portable knowledge/document menu with correct acquisition gating remains a presentation-consumer requirement; no inventory item was substituted.
3. **Strongbox collection controls:** The revision-3 `granted_on_open` pattern preserves one-time contents and first-opening messages without inventing a collection label. The catalog context says collection follows normal loot controls. A separate take action is structurally possible, but the supplied catalog has no reviewed box-collection action label. Accordingly this candidate grants contents atomically on opening, and cannot certify the separate loot-control presentation. The schema also makes opening depend on capacity for this policy.
4. **Dialogue navigation and withdrawal:** Leave and Withdraw are zero-time, no-effect actions. The format has no close-dialogue or return-to-root operation. Actual movement remains on the eight bidirectional, one-minute routes; no implicit movement or extra edge was invented.
5. **Art and maps:** The pending site-map request identifies only the site and entrance stair as public subjects. Exact public-map geometry, darkness-hidden room pictures, portraits, tactical art, candle appearance and desktop layout cannot be delivered by this YAML. The map must not reveal the other rooms before visits.
6. **Generic UI labels:** The catalog's Buy, Sell and Dax-quality labels have no explicit slots on the shop model. The engine must supply shop and item-property presentation. This candidate does not hide them in metadata or create fake actions.
7. **Runtime guarantees:** Eligible living-hero selection, optional check decisions, exact monster spell behavior, all-zero-HP Accept defeat, capacity/overflow, clock/RNG rollback, source visibility in darkness, per-actor outcomes, save/restart persistence and cross-district journeys depend on the declared engine contracts. They cannot be independently proved from the nine-file packet. No validation, composition, runtime, visual or balance pass is claimed.

Only the raw candidate and this report are written. These outputs are ready for separate retention and blind evaluation; they have not been repaired using feedback.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.

