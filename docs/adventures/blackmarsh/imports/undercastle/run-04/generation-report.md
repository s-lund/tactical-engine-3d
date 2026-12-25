# BM13 generator run 04

Produced one raw `adventure-candidate` version 2 document for `blackmarsh_undercastle`, package version 1, campaign `blackmarsh`.

## Execution and isolation

This run used a fresh delegated context and scoped filesystem reads. The filesystem is shared; this was not OS isolation. The exposed instructions identify this assistant as Codex based on GPT-6. The exact serving model identifier, reasoning-effort setting, temperature, sampling seed and service tier were not exposed to this context. No model override was requested or applied. Launch metadata, if available to the invoking agent, must be retained separately rather than inferred here.

I read the run-04 frozen prompt and packet manifest, then all nine frozen files below. The large catalog was read in line chunks and the entire schema was read through its root and all definitions, with parsed JSON serialized compactly. An aggregated tool response was truncated; its affected schema and catalog ranges were re-read in bounded chunks.

No oracle, implementation, tests, development fixture, campaign plan, other run, evaluation, linked source, or parent conversation was read. Packet links were treated as provenance only. No validator, composition command, evaluator, test, browser check, further agent, commit or push was used. The output has not been certified valid or playable.

## Files read

All nine paths below were read beneath `docs/adventures/blackmarsh/imports/undercastle/packet/`, not at their original repository locations:

1. `docs/adventures/blackmarsh/UNDERCASTLE.md`
2. `docs/adventures/blackmarsh/UNDERCASTLE_CONTRACTS.md`
3. `content/text/blackmarsh_undercastle.yaml`
4. `docs/adventure-candidates/v2.schema.json`
5. `docs/adventure-candidates-v2.md`
6. `docs/adventure-candidates/authoring-guide-v2.md`
7. `docs/adventure-candidates/authoring-guide-v3.md`
8. `docs/adventures/blackmarsh/opening-extension-surface.json`
9. `docs/adventures/blackmarsh/IMPORT_PROCEDURE_UNDERCASTLE.md`

The candidate declares the three content inputs using their manifest original paths and LF SHA-256 digests. Those digests were copied as frozen provenance metadata, not claimed as a new independent hash verification. Evidence anchors name sections of the supplied contracts. Imported identities, reward variants and trap method/tier IDs use exactly the schema shapes, which do not permit adding evidence fields to those nested objects.

## Representation choices and assumptions

- The only dependency is pinned `blackmarsh_opening` version 1. The imports are the castle site, harbor and temple locations, Mara, and the four survey statuses actually read. Imported entities are never written.
- `entry_level: 2` and party size 4 describe the intended quartet. Admission depends only on the recommendation and the offered commission; a level-1 party is not excluded. The novice warning precedes the acceptance line.
- Chart includes an explicit initial `unavailable` state because the contracts require it, despite the preceding abbreviated state list. First conversation with a recommendation uses `on_talk` to offer it. Full, partial and abandon guards use observation counts 6, 1–5 and 0. Papers delivery is independent.
- One minute is 10 rounds and one hour is 600 rounds. Timed dark-room actions require carried light sufficient for their duration. Lit descriptions and zero-time pickup require active light. Engine intrinsic living-hero, tool, capacity, price and device checks are relied upon.
- The six chart actions record observations once; pens inspection belongs only to its first chart action. Known observations have free, effect-free presentation scenes. Charting remains possible on admitted revisits because the chart-room preconditions do not require the commission to remain active; terminal settlement never reopens or pays twice.
- Exact creature references use the published stat-block names: Skeleton, Zombie, Ghoul, Cultist and Cultist Fanatic. No creature statistics or invented variants are supplied. Three confirmed player starts are separate from the three encounter-owned combat callbacks. The pens callback belongs to the pens encounter's declared home location; the declared study noise location relies on the published encounter relocation consumer.
- The loyalists resolve as `departed`, retain their gear and use the same encounter reward as combat. Route return labels provide actual withdrawal from ossuary, pens and chapel; there is no extra movement edge.
- Trap arithmetic is copied into the schema-required fields from the frozen contracts, without deriving alternative numbers. Discovery, saving throws, needle-first picking and noise checkpoint behavior rely on the published typed operations. The forcing action has no authored confirmation; the container's conditional noise warning is engine-owned.
- The strongbox uses the revision-3 `granted_on_open` pattern, with conditional opening/contents messages. This grants gp and the potion atomically when opening succeeds, subject to capacity.
- Papers are an initially available source at the study, with their visible presence scene and pickup guarded by carried light. This represents ordinary, non-hidden papers without adding a search roll. Carrying, return-to-source, transfer and consumption remain source-owned.
- Dax declares all 18 stock entries, 120% markup, ceiling purchase rounding, the Dax property and the published half-cost selling policy. No shop prices are authored. The 40-gp potion service is a schema-supported explicit service rate. Its first-offer line remains eligible until a successful purchase sets its flag, following the revision-3 pattern.
- The stair explicitly permits Short Rest and forbids Long Rest. Town rest remains owned by the pinned opening; its locations and rest policies are not redeclared or modified.

## Requirements the format cannot independently express or prove

1. **Portable document acquisition and document UI.** There is no add-document effect or conditional document ownership field. The recommendation campaign fact gates zero-time read actions at both temple and gate. The required document entity is attached to the own gate, since documents may not be attached to imported locations. This preserves the reviewed document text and state-gated reading choices, but does not implement acquiring a portable journal entry, global access, or an open-document UI. A consumer must not expose the static document before the fact.
2. **Conditional source discovery on entry.** There is no on-entry/on-light source-reveal effect. The papers source is available, and all authored presentation/pickup paths require light; the format cannot independently guarantee that a generic inventory/source UI also hides it during a dark visit.
3. **Needle-disarm success message.** `disarm_trap` is a fixed-result typed effect; no condition distinguishes successful disarming from failed disarming that triggers the needle and makes it inert. Both end with `trap_armed: false`. The candidate does not falsely display `bmu.box.needle_disarmed` on a failed check. The engine trigger message is declared, but selecting the success-only reviewed line requires an outcome-aware consumer or a format addition.
4. **Opening versus separate loot controls.** The reviewed box-contents context mentions normal loot collection controls. There is no reviewed take-contents label in this catalog. The revision-3 grant-on-open pattern is used instead of inventing display text. Separate collection UI and timing are not represented by that choice.
5. **Dialogue navigation.** Leave actions spend no time and change no state, but the format has no close-dialogue/return-to-root operation. Buy/sell and rest controls are intrinsic consumers, not fabricated player actions with invented labels.
6. **Visual presentation.** Pending site-map metadata cannot enforce an entrance-only public illustration, exact cartography, dark-room picture hiding, tactical art, HUD fit, or the conditional ellipsis on the force-box label. Location discovery and lighting are declared, but final presentation requires its own work. There are no routes to the sealed stair or crawlway.
7. **Engine and campaign guarantees.** Character composition restrictions, no entry refill, original-opening rest prices, correct level progression, exact creature behavior, spell AI, complete save/restart persistence, cancellations and stale intent atomicity, all-zero-HP defeat availability, and full checkpoint/RNG restoration cannot be proven by a candidate. Their published typed policies are used; no new runtime implementation or journey evidence is claimed. Accept defeat is declared for this package's fights, not imposed on another package.
8. **Selling whitelist.** The schema exposes the published `srd_half_cost_floor_whole_gp` policy, not a separate per-shop sell whitelist. Price-floor, quest, equipped and magic exclusions rely on that consumer. If “with an SRD price in this table” requires a stricter whitelist than that published policy, it needs a consumer or schema change.

## Raw output scope

Only `run-04/candidate.yaml` and `run-04/generation-report.md` were written. The candidate has 8 own locations, 8 routes, 13 actors, 2 quests, 2 campaign facts, 6 observations, 3 encounters, 2 traps, 1 strongbox, 1 cache, 1 shop, 1 service, 36 actions and 27 scenes. These are generation inventory counts, not validator results. No repairs based on evaluator feedback were made.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
