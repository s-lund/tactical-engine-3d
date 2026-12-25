# BM13 independent generation report — run 05

Produced `candidate.yaml` for `blackmarsh_undercastle`, version 1, campaign `blackmarsh`, as an `adventure-candidate` v2 / `authored-district-v2` document. Its JSON flow syntax is valid YAML syntax. No validator, composition command, tests, runtime route, oracle or evaluator feedback was used. This is an unvalidated raw generation, not an acceptance claim.

## Context and settings

This was a fresh delegated context restricted to the frozen packet on a shared filesystem. It was not OS isolation. The task-specific instruction was read from `run-05/prompt.md` verbatim. No parent conversation, other run, development fixture, engine implementation, test or withheld oracle was read. Packet links were not followed.

The exposed agent identity describes Codex based on GPT-6. The precise model identifier, reasoning-effort setting, sampling temperature, seed and other generation settings were not exposed to this agent and are unavailable; none is inferred. No model override or further agent was used.

## Files read

Read the run instruction and `packet/manifest.json`, then all nine frozen files in full from the packet directory, using their original paths only as provenance:

1. `docs/adventures/blackmarsh/UNDERCASTLE.md`
2. `docs/adventures/blackmarsh/UNDERCASTLE_CONTRACTS.md`
3. `content/text/blackmarsh_undercastle.yaml`
4. `docs/adventure-candidates/v2.schema.json`
5. `docs/adventure-candidates-v2.md`
6. `docs/adventure-candidates/authoring-guide-v2.md`
7. `docs/adventure-candidates/authoring-guide-v3.md`
8. `docs/adventures/blackmarsh/opening-extension-surface.json`
9. `docs/adventures/blackmarsh/IMPORT_PROCEDURE_UNDERCASTLE.md`

The large catalog was read in consecutive line chunks. The schema was read first as lines and then all remaining definitions and root fields as compact JSON, preserving their contents. The three declared content-source paths and LF SHA-256 values were transcribed from the supplied manifest. No external files were consulted to corroborate them.

Only the two final outputs and `serialize_candidate.py` in this run directory were written. The helper constructs and serializes authored data with Python standard-library modules; it performs no evaluation. Generic `python`, `py`, `uv --no-project` and the existing project venv launcher were unavailable or failed before serialization. The workspace dependency tool supplied a bundled Python executable, which successfully ran the helper. That tool returned runtime paths only, not adventure content. No dependency installation was performed.

## Authored choices and assumptions

- One minute is represented as 10 rounds and one hour as 600 rounds. All eight movement edges cost 10 rounds in either direction. The gate-to-stair edge is a cross-site `passage`.
- `entry_level: 2` and `party_size: 4` describe the intended quartet. Recommendation and admission, not this descriptive level, gate access; the level-below-two condition selects the novice warning before the acceptance line.
- The chart includes `unavailable` as its initial state, following the contracts' explicit initial-state paragraph; first conversation with the recommendation transitions it to offered. Acceptance activates the independent papers quest. Report options are mutually exclusive by observed-room count.
- Once-only room charting is available during the active commission. Known observations have separate zero-effect scenes for rereading; revisiting after terminal settlement does not reopen or repay the commission.
- Exact creature `srd_ref` strings use the five exact stat-block names printed in the packet: Skeleton, Zombie, Ghoul, Cultist and Cultist Fanatic. Recoverable gear is the explicit per-creature list. No stats or extra kill XP are authored.
- The three combat completion actions are engine-owned and never appear in player scenes. Each resolves its owning encounter at its declared location. The pens declares the study as its noise location so the typed forcing operation starts the same encounter there.
- `granted_on_open` is the revision-3 pattern chosen for the box. Forty gp and the potion are granted atomically when opened; messages depend on the resulting open state. This differs from the catalog's descriptive reference to subsequent ordinary loot controls, but preserves the specified reward through a supported typed policy without inventing a take-contents label.
- The temple potion line is a first-service-offer scene gated by the flag set by a successful purchase. Payment, capacity and selected-recipient checks are owned by `use_service`.
- The papers source is initially available, with lit presence and pickup conditions at the study. This expresses visible-on-first-lit-visit behavior without adding a player search action. Its limitations are recorded below.
- Engine-owned shop policy computes prices and exclusions; no item prices are authored. The service's fixed 40 gp is a permitted explicit service price. Dax quality is the declared engine property.
- The opening's inn and temple rest behavior remains owned by the pinned opening. The new stair alone declares a Short Rest and explicitly prohibits Long Rest.

## Requirements not fully expressible or not established by this candidate

1. **Automatic papers discovery.** There is no arrival-effect or conditional-reveal field on `ItemSource`, and scene `on_talk` admits quest transitions only. Initially available papers plus light-gated scenes and pickup preserve the authored visible interaction. The candidate cannot guarantee that a generic inventory/source presentation will conceal that available source before the first lit visit; `initially_revealed: true` is an acknowledged approximation rather than a hidden search prerequisite.
2. **Needle success text.** The typed disarm operation has no exposed success/failure result predicate. Both a successful disarm and a failed disarm that triggers the one-shot needle leave `trap_armed: false`. Showing `bmu.box.needle_disarmed` under that condition would falsely claim success after failure, so the candidate omits that success-only line. The trigger line is declared and remains engine-owned. A distinct device-operation result or disarm-success condition is required to select the approved success line faithfully.
3. **Recommendation document ownership and UI.** The schema forbids a document entity at an imported location and has no add-document, portable-knowledge registration or open-document effect. The document entity is attached to the own gate; the recommendation commit includes its text and guarded zero-time actions reread it at both temple and gate. This preserves readable approved copy without an inventory item, but does not establish an everywhere-accessible journal entry or a typed document UI.
4. **Leave and Withdraw UI.** Their actions are zero-time and have no effects. Actual movement remains the eight declared bidirectional routes, so precombat withdrawal is possible. The schema has no close-dialogue or move-via-action effect; presentation must connect the approved leave/withdraw choice to its intended navigation without adding game-state writes. Likewise the dynamic force-label ellipsis, shop Buy/Sell labels and Dax-quality property label have no explicit schema binding slots.
5. **Arena rendering and maps.** The 15 by 15 dimensions, actor coordinates, facing, southern attacking deployment and recovery policies are declared. The schema has no explicit scene-free/cover-free/elevation-free arena field or arena-lighting adaptation field. The frozen contracts require those conditions and combat treated as lit. The pending site map cannot itself enforce an entrance-only public map, dark-room picture masking, exact cartography, portraits or final reviewed artwork; map locations are otherwise on-visit with only the two town nodes initially known.
6. **Runtime guarantees.** Living-party eligibility where no explicit condition exists, intrinsic tools/capacity checks, Dax modifiers, optional check decisions, exact monster trait execution, atomic rejected/stale/cancelled intents, checkpoint ordering on force, actual noise-location callback dispatch, persistent best trap discovery, no respawns, save/restart fidelity, campaign-wide Accept defeat and no entry refill rely on the documented engine consumers. They have not been tested or inferred from implementation. A package declaration cannot prove them.
7. **Longer campaign and acceptance.** The packet's intended class composition, continued advancement beyond level four, combat balance, frontend presentation and complete BM15 player journeys are not imposed or certified by this format. No additional campaign routes, countdown, Rangers route, sealed-stair edge or crawlway edge was invented.

The candidate contains only reviewed text references for displayed copy. Evidence anchors and `reward_review` are provenance/review metadata, not replacement mechanics. This report records actual uncertainty rather than claiming validation or full runtime delivery.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
