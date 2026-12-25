# BM04 v2 run 05 generation report

Generated one source-only adventure-candidate v1 for blackmarsh_opening. This is authored candidate data, not a playable package or an assertion of validator acceptance.

## Identity and isolation

The exposed role identifies Codex as based on GPT-6. The exact deployed model identifier, reasoning effort, sampling settings and service tier are unavailable in this generation context; none are guessed. Parent-inherited settings were retained without an override. No models or agents were spawned. This was a fresh source-only subagent context on a shared filesystem, not OS-level isolation. No parent task history, oracle, implementation, tests, other run, prior candidate or campaign plan was inspected.

## Files read

- This run's prompt.md.
- The v2 packet manifest.json.
- Frozen packet docs/adventures/blackmarsh/OPENING.md, read completely.
- Frozen packet docs/adventures/blackmarsh/CONTRACTS.md, read completely.
- Frozen packet content/text/blackmarsh_opening.yaml, read completely using split reads after an initial tool truncation.
- Frozen packet docs/adventure-candidates/v1.schema.json, read completely as its root and all definition objects in compact, split output.
- Frozen packet docs/adventure-candidates.md.
- Frozen packet docs/adventure-candidates/authoring-guide-v2.md.
- Frozen packet docs/adventures/blackmarsh/IMPORT_PROCEDURE_V2.md.

Only the three content inputs are declared in candidate sources, using their original paths and the manifest's supplied LF-normalized digests. Links in the packet were not followed. No repository validator, schema validator, tests, evaluator or feedback was used. The authored object was serialized directly to YAML.

## Assumptions and representation choices

- One minute is 10 six-second rounds; ten minutes is 100 rounds; half a day is twelve hours, or 7200 rounds.
- All seven edges are explicitly bidirectional. The charter flag survives all survey terminal states. Room entry alone grants no observations or loot.
- The reviewed variant bandit_shortsword_v1 represents the declared bandit_short_sword loadout. It is not an exact Bandit alias; the encounter records adapted provenance. Recoverable equipment uses the source's leather and shortsword identifiers without guessing alternative catalog spellings.
- The action profile supplies living-party and current-location eligibility, exploration-only execution, atomic precondition rechecking, capacity checks, active fuel handling, durable identity and persistence. These are prescribed execution semantics, not claims of implemented support.
- Survey full and partial are alternate variants of reward.bm.survey. Supplies delivery remains independent after any accepted-survey settlement. Encounter resolution owns one 100-party-XP reward for either method, with no additional creature XP.
- Explicit known-observation scenes provide free rereading without replaying the timed recording action. Store reread scenes are free, require current light, and condition presence on the actual source/cache state. First lit inspection alone performs discovery and persisted cache checks.
- Active quest objectives use the quest objective slots. Scene paragraphs use permitted narration/dialogue/message kinds. Local route labels reuse reviewed location names; no new display copy was authored.
- Pending assets include region, town and separated exterior/interior site maps, four portraits and location backgrounds. Subjects refer only to sites, locations or actors. Asset metadata does not certify lighting or hidden-content safety.

## Separate blockers and schema limits

1. Presentation navigation: v1 has no typed close-dialogue, return-to-root or open-document UI operation. Leave/history/read actions preserve state and reviewed copy; a presentation consumer must close the conversation, return history to its current root, and open document.bm.survey_note. No quest flags simulate these operations.
2. Party creation: party_size and entry_level describe the reviewed quartet but cannot enforce fresh Fighter, Sorcerer, Cleric and Rogue selection, preserve their chosen backgrounds/equipment, or express a later campaign ceiling beyond four. This requires party-creation integration; no replacement stock or level assignment is authored.
3. Visual geometry and layered disclosure: source_key preserves 0913/0712, and map visibility separates exterior from visited interiors. V1 cannot encode the painted charter course avoiding 0909, five-mile/forty-foot source scales, precise map anchors, unnamed adjacent-door affordances, rack art variants, lit/dark background selection, or concealment of all contents beyond the blocked lower passage. Pending art must be integrated and visually checked in BM07, without adding playable hexes or deeper nodes.
4. Actor aftermath presentation: encounter salvage and recovery policies preserve actual per-actor outcomes and dead-only gear, but v1 has no explicit actor-outcome UI text slots. An engine consumer must display each actual outcome separately; the generic combat-resolution narration deliberately does not assert either actor dead.
5. Runtime, recovery and persistence: this schema describes intended atomic behavior and existing controls, but supplies no interpreter, campaign-instance selection UI, save migration, isolated restart proof, checkpoint storage implementation, rest UI, source transfer/leave UI, cache loot UI, or owned-light control UI. Existing consumers must retain their real labels and rules. Whole-party/campaign/clock/RNG/attempt/reward checkpoint restoration, no reward respawn, no automatic travel recovery, and independent old saves require BM05–BM08 implementation and verification.
6. Credit presentation: the candidate schema has no attribution field or credits-screen integration slot. Licensing notice is retained below in this report; runtime distribution must preserve the source credits and notice through an appropriate supported consumer, not an extra candidate field.

## Attribution

Blackmarsh text and cartography: Robert S. Conley, copyright 2011, Bat in the Attic Games; licensed under CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). The commission, named contacts, scavengers, interior, routes, checks, rewards and dialogue are adaptation additions as distinguished in the frozen manuscript. Older separately credited illustrations are not included.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
