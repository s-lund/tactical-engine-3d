# BM13 independent generation — run 03

Raw generation completed from the frozen nine-file packet. No repository validator, composition checker, evaluator, tests, implementation, withheld oracle, development fixture, other candidate or parent conversation was used. No additional agents, model overrides, commits or pushes were performed. This was a fresh-context scoped generation on a shared filesystem, not OS isolation.

## Model and settings

The session exposes the general Codex / GPT-6 description, but does not expose an authoritative exact serving model identifier, reasoning-effort setting, sampling temperature, seed, or service tier. Those settings are unavailable to this generator; no exact model or configuration is inferred from tool catalog offerings. No override was requested or used.

## Files read

The frozen instruction was read verbatim from `run-03/prompt.md`; `packet/manifest.json` supplied the packet inventory and content-input provenance. The following nine files were read in full, exclusively from the packet subtree:

1. `docs/adventures/blackmarsh/UNDERCASTLE.md`
2. `docs/adventures/blackmarsh/UNDERCASTLE_CONTRACTS.md`
3. `content/text/blackmarsh_undercastle.yaml`
4. `docs/adventure-candidates/v2.schema.json`
5. `docs/adventure-candidates-v2.md`
6. `docs/adventure-candidates/authoring-guide-v2.md`
7. `docs/adventure-candidates/authoring-guide-v3.md`
8. `docs/adventures/blackmarsh/opening-extension-surface.json`
9. `docs/adventures/blackmarsh/IMPORT_PROCEDURE_UNDERCASTLE.md`

Large schema and catalog reads were split. A truncated catalog output was followed by a focused reread of the missing middle section. The manifest's original paths and LF SHA-256 values are used as provenance, not as authorization to open original files. Packet links were not followed. The candidate declares exactly the three content inputs and their manifest digests in `sources`.

## Representation and assumptions

- Package identity is `blackmarsh_undercastle`, version 1, campaign `blackmarsh`, extending `blackmarsh_opening` version 1. Imports are limited to the published castle site, harbor, temple, Mara and four read-only survey statuses.
- The eight new locations and eight bidirectional edges reproduce the contract graph. Travel costs ten rounds per minute. No route is authored to the sealed stair or crawlway. Stair rest allows Short Rest only. Existing town rest policy belongs to the opening and is not rewritten.
- The six room observations are ordinary learnable facts, distinct from the two campaign-owned boolean facts. Recommendation and admission are irreversible. On-talk offers the chart quest; acceptance activates both quests. Reports are exclusive by observation count. Papers delivery remains independent after every chart settlement.
- Every top-level identified content entity has evidence. Nested identifiers whose schema forbids evidence (discovery tiers, disarm methods and reward variants) derive from their containing entity's evidence. Input declarations and imports use their schema-defined provenance fields rather than extra evidence fields.
- `entry_level: 2` and `party_size: 4` describe the intended quartet. There is no action or route level requirement. Novice advice is conditional; recommendation-bearing level-1 parties remain admissible. No level assignment or advancement cap is authored.
- Exact creatures use the source's stat-block names as `srd_ref`: Skeleton, Zombie, Ghoul, Cultist and Cultist Fanatic. No creature statistics or variants are invented. The declared encounter recovery and salvage policies delegate per-actor outcomes, dead-only gear and precombat restoration to the engine.
- Three combat start actions have confirmed single-effect starts. Three engine completion callbacks own and resolve their corresponding encounters at their declared home locations. The pens' declared noise location is the study; its callback remains owned by the pens encounter. Loyalist departure uses `method: departed` and the same once-only encounter reward.
- Device values are the exact values in the frozen contracts. One minute is ten rounds and one hour is 600. No search uses the once-per-party skill-check primitive; repeatable trap search and one-time cache inspection use the dedicated effects.
- Papers are a revealed source whose presentation and pickup are gated by carried light; this avoids adding a search or charting prerequisite that the source does not require. Their availability persists, while pickup requires the active papers quest.
- Strongbox contents use the guide's `granted_on_open` pattern, with conditional opening and contents messages. Thus opening and capacity-checked acquisition are atomic. The catalog's reference to normal loot controls is recorded below because the schema offers no reviewed take-contents action label.
- Shop prices and buyback exclusions come from the declared engine policies. Only the expressly specified temple service price, rewards and container currency are authored. The item bundle labels are the reviewed catalog labels. Dax quality, torch rounding, statue crossing and force-open abstractions are declared adaptations.
- First-use charting is timed and once-only. Known-observation scenes permit rereading without learning, rewards or time. Settled chart quests never reopen; admission and all device/encounter/item states remain persistent.
- All player-facing references use frozen catalog text. Only return routes to the imported harbor use its published owner label. Mara is the imported speaker; her identical profile is already in the frozen undercastle catalog.

## Unrepresentable requirements and presentation limits

1. **Document acquisition and availability.** The schema has no add-document effect, document availability predicate, portable document inventory, or typed open-document UI operation. A document must also belong to an owned location, so it cannot be located at the imported temple. The candidate declares `document.bmu.recommendation` at the gate, emits the reviewed document on granting the campaign fact, and provides zero-time, no-effect reread actions at temple and gate conditioned on that fact. This preserves knowledge and repeatable copy without pretending that the schema implements a portable document browser or acquisition event.
2. **Needle success-only message.** Both successful disarming and a failed disarm that triggers the one-shot needle leave it unarmed. Available post-commit conditions cannot distinguish these outcomes. The candidate therefore does not attach `bmu.box.needle_disarmed` to an unarmed condition: that would falsely claim harmless success after failure. Trigger copy is bound to the trap itself. Correct success-only display requires a device-result selector/consumer beyond the published format.
3. **Leave and withdraw UI.** Zero-time, no-effect actions preserve the reviewed leave/withdraw labels and make no state changes. Actual room travel uses the existing bidirectional routes. The schema has no typed close-dialogue or return-to-root operation and cannot make the leave action itself navigate.
4. **Separate strongbox loot controls.** A later `take_container` action is structurally possible, but the packet provides no suitable reviewed take-contents label. Inventing display prose or misusing another choice label would violate the frozen instruction. The candidate uses the guide's explicit granted-on-open alternative. A separate loot-selection UI, and the catalog's wording about collection following normal loot controls, require the presentation consumer.
5. **Engine-only UI copy bindings.** The shop schema has no slots for `bmu.choice.buy`, `bmu.choice.sell` or `bmu.label.dax_quality`; these cannot be attached through invented fields. The force-box action has one static reviewed label including an ellipsis, while the catalog requests the ellipsis only when unresolved noise will cause combat. The engine correctly owns conditional noise confirmation, but conditional label punctuation is not expressible here.
6. **Art and maps.** A pending map asset records the undercastle site's public entrance-stair scope. The candidate cannot supply actual image assets, map geometry, progressive masking or desktop layout. Darkness hiding room pictures and lit tactical presentation depend on the documented engine/presentation consumers. A pending asset is not evidence of visual acceptance.
7. **Global lifecycle and living-party prerequisites.** The published condition union has no general living-party condition, no campaign-wide rules toggle, no transaction/restart/save-migration behavior and no full party-creation constraints. The candidate relies on the format's intrinsic engine checks and documented recovery semantics for living eligibility, rejected/stale/cancelled atomicity, light, tools, carry capacity, price, RNG/clock, timed statuses, shared XP and no entry refill. These behaviors cannot be proven by generation.
8. **Campaign-wide Accept defeat.** The format explicitly declares Accept defeat for this package's encounters. It does not extend that declaration into all opening-package Blackmarsh combats. The broader campaign wording in the source is engine integration work outside this package's write surface.
9. **Rules fidelity and acceptance.** Stat-block traits and enemy spell use, Dax checks, source transfer, no respawns, optional resolver decisions, recovery before noisy forcing, and restart/persistence depend on the advertised consumers. No code was inspected and no runtime or validation pass is claimed. The source's BM14/BM15 presentation and journey acceptance remain unproven.

## Output

`candidate.yaml` is the raw candidate generated for this run. `generation-report.md` is this report. No evaluator feedback was available, and the retained raw outputs were not repaired after evaluation.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.

