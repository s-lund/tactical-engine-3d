# BM04 revision-2 generation report — run 02

Generated one complete authored candidate from the frozen packet. This is an authoring artifact, not a playable package or a claim of validation success.

## Identity and isolation

The exposed developer identity says Codex, based on GPT-6. The exact execution model ID and reasoning-effort setting are unavailable in this context; no model override was requested or applied. No agents or other models were called. This run used the assigned source-only task and seven-file packet, with shared filesystem access rather than OS isolation. No prior candidate, evaluator, oracle, implementation, tests, campaign plan or parent task history was opened.

## Files read

- This run's `prompt.md`.
- `imports/v2/packet/manifest.json`.
- Frozen `docs/adventures/blackmarsh/OPENING.md`, in full.
- Frozen `docs/adventures/blackmarsh/CONTRACTS.md`, in full.
- Frozen `content/text/blackmarsh_opening.yaml`, in full.
- Frozen `docs/adventure-candidates/v1.schema.json`, in full.
- Frozen `docs/adventure-candidates.md`, in full.
- Frozen `docs/adventure-candidates/authoring-guide-v2.md`, in full.
- Frozen `docs/adventures/blackmarsh/IMPORT_PROCEDURE_V2.md`, in full.

The seven files were read only beneath the packet directory; links were not followed. Large reads were split, with the truncated schema region reread in smaller overlapping slices. Original content paths and supplied LF digests are copied into the candidate's three source declarations.

## Authoring decisions and assumptions

- Time is expressed as six-second rounds: one minute = 10, ten minutes = 100, one half-day = twelve hours = 7200. Combat, fuel, light controls and rest retain the packet's existing-engine semantics.
- Local route labels reuse the approved destination/source name labels; charter labels use the exact approved outbound/return labels. No new copy was authored.
- Only the harbor, temple, inn and lighthouse landing are initially known. Interior location revelation is on visit; public exterior art and revealed interior requests are separate. Asset subjects are sites, locations and actors.
- Survey and supplies remain independent terminal state machines. The charter is a separate durable flag. Only survey acceptance unlocks it; subsequent settlement never clears it.
- Each observation has a timed first-use action and a separate fact-guarded, effect-free scene at its observation location for free rereading. Store revisits use light-, source- and cache-guarded scenes, never replay discovery.
- Shared approach resolution is owned by the encounter. The confirmed player start has no callback-owner field and grants no reward. The engine callback is absent from every player scene and resolves only its own encounter.
- The callback's schema-required label reuses the approved agreement label solely as non-player callback metadata; it is never presented as a selectable agreement after combat. There is no approved callback-specific label in the packet.
- The reviewed `bandit_shortsword_v1` variant preserves the explicit Shortsword/no-crossbow adaptation. Recoverable IDs stay `leather` and `shortsword` as supplied; no catalog remapping or exact Bandit alias was guessed.
- Result conditions apply after commitment. Supplies presence requires its available source; cache text requires actual revelation. Reading the inn document changes no observations, items or XP.
- Evidence distinguishes extracted site identities, authored opening content and adapted combatants. Pending art requests are not completed or validated art.

## Representation and integration blockers

1. **Dialogue navigation and document UI:** v1 has no close-dialogue, return-to-current-root or open-document operation. Leave/history/read actions are zero-time and effect-free; the document entity and result reference preserve exact copy. A presentation consumer must implement closing, returning and opening without quest mutation. This is a blocker for claiming the requested UI works.
2. **Runtime and persistence:** the packet explicitly declares no candidate gameplay consumer. Atomic intent validation/commit, stale-request rejection, the campaign clock, light ownership/fuel, capacity-aware source collection/transfer/return, frozen cache attempts, actor aftermath, salvage and whole-checkpoint recovery must be implemented with the declared profile semantics. YAML cannot establish save/restart correctness, consistent RNG restoration, old-save compatibility or independent campaign-instance creation/resume.
3. **Party creation and progression:** `party_size: 4` and `entry_level: 1` do not encode the exact fresh Fighter/Sorcerer/Cleric/Rogue roster, unchanged backgrounds/equipment/resources or future campaign continuation beyond level four. Those requirements remain party-creation/integration acceptance work. No starter purse, spell, free recovery, assigned level or cap change is added.
4. **Visual geography and discovery:** pending assets cannot encode or certify the painted charter course avoiding 0909, map scale separation, exact source-map anchor registration, room-level masking, an unnamed adjacent-door affordance, authored-light rendering or concealment of the deeper blocked continuation. BM07 must implement and inspect those presentation requirements. No deeper node or extra route is invented.
5. **Stateful presentation:** objective labels remain only in quest slots. Scene actions rely on their authoritative typed preconditions for availability. A consumer must render objective progress, exact per-actor combat outcomes and normal rest/ignition/equipment controls, and avoid rendering duplicate location narration when composing location displays and scenes. The schema cannot certify that UI behavior.
6. **Opening attribution/credits:** the candidate carries source attribution and the required SRD notice as comments; v1 has no runtime credits field. Distribution needs the existing credits/notice consumer.

No requirement gap is represented by an extra YAML field. No repository validation, evaluator feedback, engine execution, test, image generation, commit or push occurred. Writes are limited to `candidate.yaml` and this report within run 02; evaluator retention and hashing are separate.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
