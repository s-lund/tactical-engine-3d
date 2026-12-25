# BM13 revision-2 generator run 02

Produced one raw adventure-candidate v3 for `blackmarsh_undercastle`, package version 2, campaign `blackmarsh`.

## Execution record

- Exposed identity: Codex, based on GPT-6. An exact deployment/model build, reasoning-effort setting, temperature, top-p, and random seed were not exposed to this generator.
- No model override, further agent, repository validator, evaluator, runtime test, commit, or push was used.
- This was a fresh delegated generation context. The supplied task instructions and repository instructions were present; no parent conversation history was read.
- The filesystem was shared, not OS-isolated. Reads were deliberately limited to the supplied prompt, manifest, and ten packet files. A packet-only directory listing and line/byte inventory were used to plan complete reads.
- The schema was read in six consecutive chunks covering all 4,595 lines. The text catalog was read in three consecutive chunks covering all 1,515 lines. The other eight packet files were read in full.
- The candidate was assembled in tool-session memory and serialized directly as YAML. No serialization helper file was needed. These outputs are unvalidated raw generation, not an acceptance or playable-release claim.

## Files read

Run instruction:
- `docs/adventures/blackmarsh/imports/undercastle-v2/run-02/prompt.md`

Packet manifest:
- `docs/adventures/blackmarsh/imports/undercastle-v2/packet/manifest.json`

All ten files below were read from beneath `docs/adventures/blackmarsh/imports/undercastle-v2/packet/`, retaining their original relative paths:
1. `docs/adventures/blackmarsh/UNDERCASTLE.md`
2. `docs/adventures/blackmarsh/UNDERCASTLE_CONTRACTS_V2.md`
3. `content/text/blackmarsh_undercastle.yaml`
4. `docs/adventure-candidates/v3.schema.json`
5. `docs/adventure-candidates-v3.md`
6. `docs/adventure-candidates/authoring-guide-v2.md`
7. `docs/adventure-candidates/authoring-guide-v3.md`
8. `docs/adventure-candidates/authoring-guide-v4.md`
9. `docs/adventures/blackmarsh/opening-extension-surface.json`
10. `docs/adventures/blackmarsh/IMPORT_PROCEDURE_UNDERCASTLE_V2.md`

No packet links were followed. The SRD PDF, opening implementation/catalog, source extractions, development fixture, oracle, campaign plan, previous candidates, evaluations, tests, and implementation files were not read. Exactly the first three content files are declared in candidate `sources`, with the manifest's original paths and LF-normalized digests, transcribed rather than independently recomputed.

## Representation choices and assumptions

- Revision-2 contracts and revision-4 guide override conflicting older text context. The entry is imported `loc.bm.harbor`; the gate is a destination. Only the published castle site, harbor, temple, Mara, and read-only survey states are imported.
- `entry_level: 2` describes the intended reviewed quartet, not a new admission prerequisite. Recommendation, not level, gates admission. The novice warning selects any living hero below level 2.
- Durations use ten rounds per minute and 600 rounds per hour, consistent with the schema's duration convention. All eight bidirectional routes take ten rounds.
- Observation IDs are represented as own learned facts. Chart actions are once-only, require their room's light and encounter conditions, and do not require an active chart quest. The pens cache is inspected within first charting, including after partial settlement or abandonment.
- Encounter SRD references use the exact stat-block titles supplied in the contracts: Skeleton, Zombie, Ghoul, Cultist, and Cultist Fanatic. No statistics or variants were fabricated. Creature fidelity is delegated to the declared exact-SRD consumer; no implementation was inspected to assert that fidelity.
- The recommendation is acquired by its campaign fact. The portable document is anchored at the own gate because document locations cannot be imported; that anchor does not constrain global reading. Temple and gate local rereads open the same document using typed navigation, with no effects or messages. Acquisition emits only Mara's recommendation line.
- Mara's service scene has a dedicated initially-false greeting flag. Purchase never sets or tests it. The eligible conversation both introduces the service once and continues to offer it thereafter.
- First gate conversation transitions the chart from unavailable to offered. Its reviewed offer paragraph and choices are explicit; the acceptance action itself requires offered status. Leaving dismisses the conversation without refusing the quest.
- Report variants claim one chart reward event. Papers delivery independently consumes the carried source, transitions its quest, and claims its own reward in one authored result.
- Trap searches remain repeatable even after all tiers are found or a trap ceases to be armed. Best-discovery selectors choose result copy. Disarm actions require ten rounds of carried light, and successful-disarm copy uses the direct trap-status selector.
- Strongbox opening has no collection effect. `take_action` uses the documented generic collection consumer. The box's requires-light policy covers optional later loot projection and collection.
- Dax declares markup, rounding, unlimited stock, Dax quality, stock-only resale, and exact source-listed stock. Engine item and bundle policies supply prices and properties. The potion service's explicit 40-gp price is source-authored.
- Precombat Withdraw choices dismiss the conversation; the ordinary bidirectional route provides physical withdrawal and its one-minute travel cost. This avoids inventing a movement effect outside the schema.
- Own rest support is the stair's Short Rest only. Existing inn and temple Long Rest behavior remains in the pinned opening and is not redefined.
- Pending map/background assets are requests only. No generated visual, registration, or player acceptance is claimed.

## Requirements not independently expressible or established by this candidate

1. The general condition union has no living-party predicate. Charting and forcing retain all representable source prerequisites; the source's eligible-living-party requirement must be enforced by the existing action/effect interpreter. This candidate cannot independently encode that generic predicate.
2. Exact public-map artwork (entrance stair only), room picture masking in darkness, town-map placement, sealed-stair/crawlway depiction, and actual background art are not executable fields in the supplied candidate format. Pending assets and location reveal/light declarations preserve the intended hooks, but their final visuals and masking need presentation integration.
3. Shop purchase/sale lists and Short Rest controls are generic consumers. The schema has no authored shop-menu or rest-action operation. Their reviewed Buy/Sell labels, Dax-quality label presentation, and exact normal-player menu layout therefore remain integration work. The shop and rest mechanics are declared.
4. The source requires all-zero-HP defeat concession, persistence, atomic stale/cancel rejection (including RNG), whole-checkpoint recovery before noisy forcing, capacity/transfer rules, exact creature traits and spell use, shared XP splitting, and normal advancement without refill or cap changes. Typed policies select these existing consumers; the YAML cannot implement or verify those engine guarantees. No alternative mechanics were substituted.
5. The supplied schema limits `entry_level` to 1–4 and contains no advancement-cap field. The source's campaign continuation beyond level four is not encoded as a new cap or assignment. It remains an external campaign/runtime requirement.
6. The packet describes global portable-document and optional container-collection backend support, while explicitly separating actual controls, art, registration, and normal-player journeys. Their UI, save/reload, and cross-district acceptance remain untested here.

No additional player-facing prose, item prices, creature statistics, movement edges, deeper-level access, source claims about Atacyl's survival, or unsupported schema fields were invented.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
