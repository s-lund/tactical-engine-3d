# BM04 v2 run 03 generation report

Produced one source-only adventure-candidate v1 for `blackmarsh_opening`, package version 1, and this report. No repository validator, evaluator, runtime, tests, other run, oracle, implementation, campaign plan, linked external source, or other model was accessed.

## Identity and isolation

The exposed identity is Codex, based on GPT-6. The exact backend model identifier, reasoning-effort setting, temperature, and other sampling settings are unavailable to this generator. Parent settings were inherited without an override. This task used a fresh source-only generation context and shared filesystem access, not operating-system isolation. No agents or models were spawned.

## Files read

The run-specific `docs/adventures/blackmarsh/imports/v2/run-03/prompt.md` and `docs/adventures/blackmarsh/imports/v2/packet/manifest.json` were read. All seven frozen packet files were read in full, using their mirrored paths under that packet directory:

- `docs/adventures/blackmarsh/OPENING.md`
- `docs/adventures/blackmarsh/CONTRACTS.md`
- `content/text/blackmarsh_opening.yaml`
- `docs/adventure-candidates/v1.schema.json`
- `docs/adventure-candidates.md`
- `docs/adventure-candidates/authoring-guide-v2.md`
- `docs/adventures/blackmarsh/IMPORT_PROCEDURE_V2.md`

An initially truncated combined read was replaced with complete bounded catalog reads and a complete whitespace-compacted schema read. The candidate declares the three content inputs using the original paths and LF-normalized digests supplied by the manifest.

## Authoring choices and assumptions

- Durations use six-second rounds: one minute is 10 rounds, ten minutes is 100, and one half-day is twelve hours / 7,200 rounds. No other travel cost or recovery is introduced.
- The eight locations and seven bidirectional edges are the complete opening graph. Town nodes and the landing landmark are initially known; lighthouse interiors reveal on visits. No deeper continuation, castle dungeon, intermediate route hex, merchant, or regional movement is authored.
- Original source locales are evidenced as extracted; new scenes, transactions and contacts are authored additions; the adapted creature encounter explicitly uses `bandit_shortsword_v1`. It does not claim an exact Bandit reference. Recoverable IDs remain the contract's `leather` and `shortsword`; no unprovided catalog mapping was guessed. The reference is intended to preserve AC 12, HP 11, speed 30 feet, Shortsword +3 / 1d6+1 piercing, leather armor, and no ranged weapon.
- Survey and supplies states and rewards remain independent. Full/partial settlement share one survey event; peaceful/combat resolution share one encounter-owned event. Bundle delivery consumes the precise source instance atomically with its transition and reward.
- Each observation has its own timed first-use action and a free known-fact scene at its location, plus free progress presentation at the temple. Store presence and cache rereading use no-effect scenes. Result messages never determine outcomes.
- The store inspection flag expresses the first successful lit inspection explicitly; insufficient light cannot commit it. The cache policy separately persists all first-inspection member attempts and freezes any selected equipment. Pickup is repeatable only when the same source instance is available and the supplies quest remains active, allowing collection again after returning that instance to its source.
- Active temple scenes use permitted narration alongside conditionally eligible actions. Quest-objective labels stay in objective slots. Every dialogue-containing scene/action declares its matching speaker. The combat completion action is engine-triggered, owns the encounter callback, and is absent from every player scene.
- All map, portrait and background requests remain `pending_visual_review`. Their subjects are only declared sites, locations or actors. Exterior and revealed-interior artwork are separate.

## Requirements outside the schema / integration blockers

1. **Presentation navigation:** v1 has no typed close-dialogue, return-to-current-root, or open-document UI operation. Leave/history/read actions preserve zero-time state behavior and reviewed copy; the document is declared separately. Their navigation and reading UI still need a presentation consumer. The required internal callback label reuses an approved label but never presents the callback as a choice. Free observation rereading uses scenes because no reviewed reread action label was supplied.
2. **Runtime and persistence:** this candidate does not implement gameplay, action availability rendering, quest-progress display, route labels, confirmations, save migration, or durable campaign instance selection. The frozen semantics require atomic rejection/commit, current-location and living-party checks, one monotonic clock, portable ownership, source transfer/leave, cache loot collection, active owned-light/fuel handling, hub rest eligibility/waiting, and engine-only encounter completion. These remain runtime obligations, not claims established by this generation.
3. **Checkpoint and actor consumers:** the encounter declares whole-campaign/party checkpoint recovery and dead-only salvage. Actual per-actor engine outcomes, no duplicate creature defeat XP, pre-deployment checkpoint consistency including RNG/attempts/reward ledger, restart behavior, and unchanged independent legacy saves require integration and journey evidence. No in-world revival or automatic rest is authored.
4. **Party creation and campaign scope:** entry level and party size are expressible, but v1 cannot enforce the exact fresh Fighter/Sorcerer/Cleric/Rogue quartet or its unchanged backgrounds, initial equipment and resources. It cannot implement the later campaign beyond level four, recommendation-gated castle dungeon access, or a level-cap change. None is simulated with metadata.
5. **Visual integration:** asset requests cannot express or verify the precise source-map course avoiding hex 0909, five-mile/forty-foot map scales, lighting-sensitive artwork, concealed room contents, or actual image geometry. BM07 must review these. The arena uses the declared clear 15×15 grid, normal attacking deployment from south and two prescribed positions; it adds no blocking scenery, water traversal, cover, elevation or bystanders.
6. **Verification boundary:** the output is an unevaluated authoring candidate. No schema/semantic validation or source-fidelity evaluator feedback was used, and no runtime, balance, visual, save/restart, or hosted-CI pass is claimed.

Blackmarsh text and cartography: Robert S. Conley, copyright 2011, Bat in the Attic Games; adaptation from the supplied manuscript under CC BY 4.0. No separately credited booklet illustrations are reproduced.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
