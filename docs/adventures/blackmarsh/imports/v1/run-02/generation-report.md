# BM04 independent generation — run 02

Date: 2026-09-26 (session date). Output: `candidate.yaml`.

## Execution record

- Exposed identity: Codex, described by the host as based on GPT-6. Exact model identifier, reasoning-effort setting, sampling settings and token budget are unavailable to this generator. Parent model/settings were inherited; no override, model call or agent creation was made.
- Isolation: separate source-only generator task. Only the run prompt, manifest and six enumerated frozen packet files were opened. No oracle, prior candidate, evaluator, implementation, tests, campaign plan or parent task history was read.
- All six packet files were read in full. The initial long text-catalog read was truncated, so the entire catalog was reread in bounded consecutive chunks. The schema was likewise read in consecutive chunks.
- No repository validator, evaluator, runtime, test or source modification was performed. Candidate data was authored in ephemeral tool memory and serialized as YAML. Evaluation and retained hashes are the parent's separate work.

## Files read

Paths below are original identities; actual reads used their frozen copies under `docs/adventures/blackmarsh/imports/v1/packet/`.

| Input | LF SHA-256 supplied by manifest |
| --- | --- |
| `docs/adventures/blackmarsh/OPENING.md` | `a2cb9c5a6a4aa0e3f3228504aeb93472fa67c2764349b1dfa1e75e75da5e2988` |
| `docs/adventures/blackmarsh/CONTRACTS.md` | `a16e90465206764ba90fc349a9606a21e83adabe640b2c3f4651606b12a1bad1` |
| `content/text/blackmarsh_opening.yaml` | `9c43508947fe708bb0cafe2d2a7b6962ea75bf2704d8600c504d7fc27dce2f53` |
| `docs/adventure-candidates/v1.schema.json` | `082688c4fd87b45efd342f5272fbf07b7bde881d7ef070a312551884ad5bef14` |
| `docs/adventure-candidates.md` | `4c998a6aa70a1feecf52cd2a437aba5a744d94249faa54d8d8e109fb029c9009` |
| `docs/adventures/blackmarsh/IMPORT_PROCEDURE.md` | `d54086218e374d6b84e72c9a1680b4aca29e813332314c935ad7a577558bd7ea` |

Also read: this run's `prompt.md` and the packet's `manifest.json`. The manifest declares base commit `dd15c96cf10db775b79b7a8c5057ee85dcf085c7`. Digests were copied, not independently certified by this generator.

## Interpretation and assumptions

- One minute is represented as 10 rounds; ten minutes as 100; the half-day charter as 7200. Tower and beacon use bright authored room lighting; lower vestibule is dim and store dark. No weather, sun or tactical height simulation is inferred.
- Conditions enforce execution gates; scenes only organize reviewed presentation. Living-party eligibility, atomic stale/cancel rejection, clock/fuel progression, capacity/ownership transfer, dead-only salvage, cache attempts and checkpoint consistency rely on the frozen intended execution semantics.
- Fresh observation actions cost one minute and are once-only. Separate no-effect reread actions cost zero. Store inspection is one action combining visible-source revelation and the separate persisted cache check. Pickup remains repeatable only when the same bundle has been returned to its source.
- The two loadouts use `variant: bandit_shortsword_v1`, preserving the specified shortsword-only adaptation. Recoverable IDs remain exactly `leather` and `shortsword`; no unobserved catalog remapping is claimed. The shared authored approach reward is 100 party XP, with no additional creature defeat XP.
- Existing rest/ignition and equipment controls are represented by their typed location/source policies, not new rules. Quest objectives remain in the quest records. The engine-only combat callback has the required landing-name label and appears in no player scene.
- Site evidence separates extracted locale identities from authored details; encounter evidence marks the loadout adaptation. All display prose is catalog-referenced. Maps, portraits and backgrounds remain pending visual review.

## Separate schema blockers / unexpressed requirements

1. **Dialogue navigation:** v1 has no typed close-dialogue, return-to-current-root or open-document operation. Leave actions are zero-time empty results; history/read actions emit only the reviewed text, and the document is separately declared. These preserve state/content but cannot themselves enforce dialogue closure, history return navigation or a distinct document panel. A consumer contract or schema extension is required for those UI transitions; no hidden metadata behavior is asserted.
2. **Party archetype enforcement:** v1 encodes party size and entry level, but has no typed class roster or explicit fresh-character requirement. The declared Fighter/Sorcerer/Cleric/Rogue quartet is retained in the permitted reward-review metadata, not enforced by data.
3. **Cartographic route and art selection:** v1 records site source keys, abstract endpoints, discovery layers and pending assets, but cannot encode the painted bay-side course avoiding hex 0909, source-map scale, crop restrictions beyond rubble, or state-specific background illumination. Those remain explicit BM07 visual acceptance requirements, not completed runtime support.

This authoring candidate does not certify a gameplay consumer, save/restart behavior, campaign instance selection UI, combat balance or reviewed art. Those remain later integration/acceptance work under the frozen procedure.

Blackmarsh text and cartography: Robert S. Conley, copyright 2011, Bat in the Attic Games, CC BY 4.0. This candidate describes the supplied original adaptation and does not reproduce separately credited illustrations.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
