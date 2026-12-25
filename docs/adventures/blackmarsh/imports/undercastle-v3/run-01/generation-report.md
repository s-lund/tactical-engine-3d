# BM13 revision-3 run 01 generation report

Produced one raw adventure-candidate v3, package blackmarsh_undercastle version 2, campaign blackmarsh. No validator, evaluator, implementation, tests, prior candidate, development fixture, oracle, campaign plan or external provenance links were read or executed. No additional agents, commit or push were used. The shared filesystem is not OS isolation.

## Exposed model and settings

The context identifies this assistant as Codex based on GPT-6. The exact deployed model identifier, reasoning effort, temperature, seed and service tier were not exposed to this generator. No model override was requested or applied. This was the fresh run-01 delegated context; parent conversation history was not used as adventure input.

## Files read

The run prompt and packet manifest were read as trial controls. The packet directory file inventory was listed to locate nested paths. Exactly the following eleven packet files were read fully (schema in four chunks and catalog in three chunks); these are original paths inside the packet:

1. docs/adventures/blackmarsh/UNDERCASTLE.md
2. docs/adventures/blackmarsh/UNDERCASTLE_CONTRACTS_V2.md
3. content/text/blackmarsh_undercastle.yaml
4. docs/adventure-candidates/v3.schema.json
5. docs/adventure-candidates-v3.md
6. docs/adventure-candidates/authoring-guide-v2.md
7. docs/adventure-candidates/authoring-guide-v3.md
8. docs/adventure-candidates/authoring-guide-v4.md
9. docs/adventure-candidates/authoring-guide-v5.md
10. docs/adventures/blackmarsh/opening-extension-surface.json
11. docs/adventures/blackmarsh/IMPORT_PROCEDURE_UNDERCASTLE_V3.md

The three content-source declarations use original paths and manifest LF SHA-256 values verbatim. Bundled Python was used with -I only to serialize authored data; Only standard-library pathlib and json are imported; no repository imports. PyYAML was unavailable on the first serialization attempt, before output creation; a pure standard-library YAML emitter was substituted without validation. The helper is retained in this run directory. An initial oversized shell write failed at process creation due to Windows command length; the helper was then written in bounded chunks, without changing generation inputs or obtaining feedback.

## Authoring decisions and assumptions

- Version2 contracts govern conflicts with manuscript and catalog context. Guides4/5 supersede older purchase-greeting and grant-on-open patterns.
- Entry is imported loc.bm.harbor. Only the opening surface's castle site, harbor, temple, Mara and read-only survey states are imported. The opening inn and its rests remain owned by the existing package.
- entry_level 2 describes the intended quartet; no level guard restricts admission. Novices receive the reviewed warning before the acceptance line.
- One minute is 10 rounds; one hour is 600 rounds. Source duration and carried-light requirements are on relevant actions, with intrinsic primitives supplying selected-hero/tool/capacity and living-party checks.
- The recommendation is anchored at the own gate because documents require an own location. Acquisition is the campaign fact; portable availability and temple/gate navigation use the same document. Acquiring it emits only Mara's recommendation line.
- First-conversation potion dialogue uses a dedicated initially false greeting flag, untouched by authored prerequisites or effects. Purchases remain independently repeatable.
- Charting has observation, room encounter and applicable light prerequisites, with no active-chart-quest gate. The pens chart runs the cache primitive once even after settlement.
- Both searches remain repeatable after maximum discovery and after disarm or trigger. Successful-disarm messages use trap_status disarmed. Both SRD traps have separate nonempty exploration adaptations.
- Strongbox opening never takes contents. Its take_action policy delegates optional zero-time, atomic collection to ordinary backend loot controls. Contents copy is conditional on successful opening.
- Papers are initially revealed at their desk but their available-source visibility and found paragraph require carried light. Pickup also requires the active papers quest. Carried sources remain inventory-visible under the supplied primitive policy.
- Reports atomically transition the chart and claim its single reward event; abandonment only transitions, with no reward. Papers consumption, transition and reward are independent of chart status.
- Exact creature names are used as srd_ref values; no statistics or variants are invented. Encounter callbacks stay at canonical encounter locations; pens noise uses its declared study alternative and engine checkpoint handling.
- Dax declares stock-only resale and backend price derivation. Named bundles and dax quality use the supplied typed policies.
- Every top-level identified content entity has source evidence. Nested registry identifiers, tiers, methods and reward variants inherit their declaration's evidence because their schema has no evidence slot.

## Unrepresentable requirements and consumer boundaries

- The navigation types cannot move a party through a route. Withdraw choices dismiss without state effects; physical retreat uses the bidirectional one-minute return route. Literal one-click withdraw-and-travel needs a presentation consumer preserving route cost.
- No shop-open navigation or label slots exist for Buy, Sell and Dax quality, no document title slot exists, and no rest action primitive exists. Shop lists, quality labels, document headings and stair rest controls require generic consumers. No fake effects or new prose were added.
- Conditional removal of the force-box label's ellipsis when noise is no longer relevant has no alternate reviewed label or conditional-label field. Intrinsic noise confirmation only applies while the pens encounter is unresolved.
- Art, entrance-only public map masking, room pictures and dark-state visibility, map geometry, UI registration, portable journal controls, speaker/profile integration and normal player/save/reload journeys cannot be certified by a candidate. A pending site-map request records the visual integration boundary.
- There is no general living-party condition in the schema. Chart and other exploration interactions rely on consumer living-party eligibility; no unsupported predicate was invented.
- This candidate does not implement or verify SRD creature resolvers, optional decisions, Dax equipment mechanics, transaction atomicity, encounter outcomes or checkpoint restoration. It declares the supplied contracts and registry references. Campaign-scoped Accept defeat explicitly covers opening encounters without changing their identity.
- The packet excludes the canonical SRD PDF and runtime registry. Creature and trap declarations are grounded only in supplied reviewed contracts and schema; no independent PDF or implementation verification is claimed.

No repository validation or evaluator feedback was used. These are raw generation outputs, not a validation pass claim.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
