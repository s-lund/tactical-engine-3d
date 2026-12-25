# BM13 independent generator run 01

The raw output is `candidate.yaml`: one `adventure-candidate`, schema version 2, profile `authored-district-v2`, package `blackmarsh_undercastle` version 1 in campaign `blackmarsh`. It was authored without repository validation or evaluation feedback. No claim of validation, composition, runtime correctness, or player-journey acceptance is made.

## Model, settings and scope

- The exposed runtime instructions identify this agent as Codex, based on GPT-6. A more specific model identifier, reasoning-effort setting, temperature, sampling seed, and launch configuration were unavailable to this generator. No model override was requested or used.
- This was a fresh delegated generator context on a shared filesystem, not OS isolation. Generation used only the nine frozen packet files listed below. The task instruction and frozen prompt supplied the scope; the packet manifest supplied provenance paths and LF-normalized SHA-256 digests. Parent generation history, other candidate outputs, and evaluations were not consulted.
- No oracle, implementation, repository tests, development fixture, campaign plan, external linked document, or live version of a packet source was read. Links in the packet were treated as provenance only. No subagents, validator, evaluator, commit, or push were used.
- A standard-library-only authoring/serialization helper, `serialize_candidate.py`, was written in this run directory. It constructs the candidate and emits block-style YAML; it does not load project code, validate the candidate, or read other content inputs. The retained raw candidate was emitted once.
- Runtime discovery was environment metadata only. `python` was not on PATH. Attempts to use `uv` failed because its default cache and managed-runtime directory were inaccessible. The workspace-dependencies tool then supplied the bundled Python path, which successfully ran the helper without escalation: `C:/Users/big10/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe`. A parent message supplied an alternate runtime path, but it was not used. No runtime-access approval or escalation was performed.

## Files read

Control files: `run-01/prompt.md` and `packet/manifest.json` under `docs/adventures/blackmarsh/imports/undercastle/`. A file inventory was limited to that packet directory.

All nine content/contract files were read from that same frozen `packet/` directory, in full. Large schema and catalog reads were split into contiguous character chunks. A combined initial output was truncated in the contracts section; the complete contracts were then read in two separate line ranges. The original paths below identify provenance, not alternate files consulted:

1. `docs/adventures/blackmarsh/UNDERCASTLE.md`
2. `docs/adventures/blackmarsh/UNDERCASTLE_CONTRACTS.md`
3. `content/text/blackmarsh_undercastle.yaml`
4. `docs/adventure-candidates/v2.schema.json`
5. `docs/adventure-candidates-v2.md`
6. `docs/adventure-candidates/authoring-guide-v2.md`
7. `docs/adventure-candidates/authoring-guide-v3.md`
8. `docs/adventures/blackmarsh/opening-extension-surface.json`
9. `docs/adventures/blackmarsh/IMPORT_PROCEDURE_UNDERCASTLE.md`

The manifest identifies base commit `99cd3ba0ec18e8545a11dc53a0b59eb385e55b33`. The candidate declares the three content inputs with the manifest's original paths and digests. Live originals and repository history were not checked.

## Authored representation and assumptions

- The opening dependency imports only its published castle site, harbor and temple locations, Mara actor, and the four survey statuses actually read. The opening remains read-only. The two new campaign facts are declared by this package, including the recommendation's `fact.bm.*` identity.
- The entry is the castle gate. Four heroes at level 2 describe the intended party. Admission itself depends on the recommendation and offered commission, never a level gate; the novice line precedes the acceptance line in the committed result's message order.
- The explicit initial-state sentence controls the chart quest: `unavailable` is included alongside offered, active and terminal states. First conversation with the recommendation offers it through `on_talk`; leaving has no quest effect.
- One minute is ten rounds, and one hour is 600 rounds. Dark-room timed actions require sufficient active carried-light duration for the action; instant visibility/pickup uses active light with minimum zero rounds. The stair and chapel charting do not require carried light.
- Charting is gated by an unknown observation, the relevant resolved encounter and light. It is not additionally gated by the active chart quest, because the contract's chart-room preconditions do not state that restriction and revisits stay open. Later charting cannot reopen or repay a terminal commission. Known observations have separate zero-time scene presentation without repeating checks, cache inspection or learning.
- The exact SRD creature names supplied in the packet are used as `srd_ref` values: `Skeleton`, `Zombie`, `Ghoul`, `Cultist`, and `Cultist Fanatic`. No statistics or variants were invented. The encounter callback for the pens belongs to its declared primary location; its `noise_locations` authorizes the study start using the same encounter.
- The papers source is initially revealed, with all presence/pickup presentation gated by light and pickup also gated by the active papers request. This models papers visible on the first lit visit without adding an unsupported arrival effect or an extra search. Source ownership, capacity, transfer and return-to-source behavior are delegated to the typed source consumer.
- The strongbox uses revision 3's `granted_on_open` pattern, with contents messages after successful opening. This chooses the available atomic opening/collection representation; the catalog's normal-loot-controls context is a presentation requirement rather than a fabricated additional action label.
- The first potion-service paragraph is shown while a package flag is false. A successful purchase sets it. Thus it is shown on the first service offer and may be offered again if no purchase commits, as the guide's first-time-line pattern allows.
- The needle has no fabricated label because the catalog supplies none specifically for it and the schema permits omission. Non-speaking undead similarly use the exact creature names; the reviewed Loyalist label names the two non-speaking cultists.

## Requirements not fully representable in this schema

1. **Recommendation acquisition and document UI.** There is no `add_document`, conditional document availability, or open-document effect. Document declarations must be at an owned location, so `document.bmu.recommendation` is declared at the gate. Granting the recommendation displays its reviewed document text and sets its campaign fact; guarded, zero-time rereads are provided at temple and gate. These preserve knowledge and copy without creating an inventory item, but a persistent acquired-document list and a globally accessible reader still need a presentation consumer. The declaration alone must not expose the document before the fact is set.
2. **Successful needle-disarm message.** Both successful disarming and failed disarming followed by the one-use trigger end with `trap_armed: false`. No supplied condition distinguishes those outcomes. The candidate preserves the tool check, failure trigger and reviewed trigger message, but deliberately does not attach `bmu.box.needle_disarmed` to that shared final condition: doing so would falsely describe a failed attempt as harmless. The success-only line requires an engine outcome selector not present in the schema.
3. **Leave/withdraw navigation.** Zero-effect Leave and Withdraw actions preserve the reviewed labels and do not mutate quests, encounters or time. Actual movement is supplied by the exact bidirectional routes. There is no typed close-dialogue or action movement effect that can make the button itself leave the room; that UI behavior requires integration. No extra movement edge was added to simulate it.
4. **Map and picture presentation.** `initially_known`, `map_reveal`, lighting and a pending site-map asset preserve the available policy. Precise public-map geometry showing only the entrance stair, fog/reveal rendering, hiding room pictures in darkness, portraits, and arena presentation require visual consumers and review. Pending art metadata does not implement them.
5. **Shop UI details and buyback scope.** The shop's typed price, Dax quality, stock, and half-cost policy are declared. There is no field binding `bmu.choice.buy`, `bmu.choice.sell`, or `bmu.label.dax_quality` to the engine's lists/property UI, nor a separate buyback whitelist field to enforce the contract's wording limiting resale to its table. The declared policy delegates price rounding, quality applicability and standard exclusions to the engine; narrower resale scope cannot be independently expressed here.
6. **Dynamic punctuation and offered-result timing.** The reviewed force label includes an ellipsis, but only the engine's unresolved-noise preview makes confirmation conditional. No supported label variant removes that ellipsis after the pens resolve. Result messages are selected after atomic commit; there is no precommit dialogue phase for the novice line, though the candidate orders it before `bmu.ilvaren.accepted` as specified by the catalog.
7. **Living-party and persistence guarantees.** The condition vocabulary has no generic living-party predicate. Typed device, cache, encounter, rest, service and inventory operations must enforce their stated intrinsic eligibility. The plain observation-learning action cannot independently encode that predicate. Full checkpoint persistence of campaign, party, clock and RNG, cancellation/staleness guarantees, optional resolver decisions, exact monster implementation, cross-district saves, inherited town rests, no entry refill and normal advancement are engine/composition responsibilities. This raw candidate does not establish them through metadata or testing.

No new player-facing prose, item prices, monster statistics, or extra schema fields were authored. Existing reviewed text references carry the narrative claims; Atacyl's survival is not established as a fact. No route enters the sealed stair or crawlway.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
