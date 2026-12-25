# Blackmarsh botanical additive messages, revision 3

Approved after separate review, 3 October 2026. Dedicated writer: Codex worker
`/root/botanical_authoring_text_v3`, identified as Codex/GPT-6 in the session;
no more specific model variant is exposed and no additional writing model was
dispatched. Independent editorial/source reviewer: coordinator `/root`, who read the exact
eight texts, contexts and provenance rows, mapping and brief, then explicitly
approved them. Only afterward did the writer record the reviewed fingerprints.

This step owns eight new message assets in an additive
[supplement](../../content/text/supplements/blackmarsh_botanical_authoring_v3.yaml),
the [source-to-slot mapping](../adventures/blackmarsh/BOTANICAL_AUTHORING_V3.md)
and this review record. The original 194 texts and eight profiles in the
[approved catalog](../../content/text/blackmarsh_botanical.yaml) stay unchanged.
The [original botanical brief](blackmarsh-botanical.md), approved
[manuscript](../adventures/blackmarsh/BOTANICAL.md),
[G1 `bm25c-g1-v1`](../adventures/blackmarsh/BOTANICAL_CONTRACTS.md),
[writing guide](guide.md), [text workflow](../text-authoring.md) and mandatory
[skill](../../.agents/skills/text-authoring/SKILL.md)/
[rule](../../.agents/rules/text-authoring.md) govern the pass.

## Scene brief and dedicated writing pass

Viewpoint is a neutral narrator reporting a single chart result or previewing
an ordinary fight. Use present tense, the established dwelling names and plain
complete messages. The original room paragraphs and conversations provide the
atmosphere; these small result/confirmation slots need precise wording without
padding. No new speaker, voiced protagonist, delivery/profile change, variable
interpolation, audio or translation is introduced.

| Slot | Fact to communicate | Branch/revisit limits and forbidden claims |
| --- | --- | --- |
| Herbarium chart completion | The herbarium house is marked on the plan. | Actual first 10-round chart, sufficient light and resolved guarded scene. Do not assert shutter success, source pickup or method knowledge. |
| Glasshouse chart completion | The residence and plot are marked on the plan. | Actual first 10-round chart after scene resolution. Do not replace the dwelling with just its outdoor bed or assert detour work or living-actor count. |
| Cistern chart completion | The cistern dwelling is marked on the plan. | Actual first 10-round chart with light. Sample documentation, pickup and method knowledge remain independent. |
| Court chart completion | The cottage and root court are marked on the plan. | Actual first 10-round chart after scene resolution. Frame release, completed isolation and safety report remain independent. |
| Herbarium ordinary attack confirmation | Attacking starts the immediate spider fight. | Unresolved actual two-spider encounter. Separate from the confirmed shutter check and cabinet noise; no payout or new option. |
| Glasshouse ordinary attack confirmation | Attacking starts the immediate glasshouse guardian fight. | Unresolved actual two-tree scene; no implied agreement, actor revival or replay. |
| Court ordinary attack confirmation | Attacking starts the immediate court guardian fight. | Unresolved actual two-tree scene; no method/record prerequisite invented for attacking, no control operated. |
| Admitted annex ordinary attack confirmation | Attacking starts the immediate reserve guardian fight. | Actual prior disclosure/admission and unresolved distinct two-tree scene; no early reveal, core actor replay or outlet repair claim. |

The writer read all 194 approved botanical text/context entries and eight
profiles, the complete manuscript, G1 contract and existing brief before drafting.
The eight lines were drafted together with their source actions and adjacent
approved labels/result paragraphs. The editing exercise checked cadence and
read-aloud wording. Short parallel chart messages identify each actual dwelling;
short attack messages state the immediate consequence without a tactical promise.
Plural actor counts are omitted from visible wording so it does not assert a
stale living count; each context binds the exact current encounter and members.
The writer's continuity preflight is not independent approval.

## Exact independently approved copy

| Stable ID | Complete text |
| --- | --- |
| `bmb.observation.herbarium` | The herbarium house is marked on the plan. |
| `bmb.observation.glasshouse` | The glasshouse residence and plot are marked on the plan. |
| `bmb.observation.cistern` | The cistern dwelling is marked on the plan. |
| `bmb.observation.court` | The cottage and root court are marked on the plan. |
| `bmb.confirmation.herbarium.attack` | Attacking starts a fight with the herbarium spiders. |
| `bmb.confirmation.glasshouse.attack` | Attacking starts a fight with the glasshouse guardians. |
| `bmb.confirmation.court.attack` | Attacking starts a fight with the court guardians. |
| `bmb.confirmation.annex.attack` | Attacking starts a fight with the reserve guardians. |

Coordinator `/root` separately read all eight complete texts, contexts and
provenance rows plus the new mapping and scene brief against the approved
manuscript/G1. It explicitly approved draft raw SHA-256
`105545e1145287515ab2dbaf26011c6182f53e046bcbadeeabbad1f7eddd56dd`
and the eight canonical fingerprints below. It found that chart wording remains
factual across other outcomes and attack wording preserves actual unresolved
actors without a stale living-count claim. It also separately approved the
new Safe Access survey ownership and future typed check/latch direction as
source authoring, without treating them as current runtime capabilities.
No text, context or provenance revision was requested. The writer changed only
review bookkeeping; all eight fingerprint inputs stayed exact. No approval was
inferred from the schema checks. Future input revisions require actual rereview.

| Approved asset | Canonical review fingerprint |
| --- | --- |
| `bmb.observation.herbarium` | `e8832b4fd2b0d885eaee0f66dd821edf04e15128e2a49983553d9abb2487fbb9` |
| `bmb.observation.glasshouse` | `1ab195d99ccf2836f7226c3febc4b6ce034ae66d2d47f3b042d28d3018606a67` |
| `bmb.observation.cistern` | `e198abbb06b22f70f1c8a76aa428d5cb53094b253b1282c098ae28e34ade6dd1` |
| `bmb.observation.court` | `63ba44e9cb6906bb4500e8b432ba795dd9f7dbb12acef3588b61e38c8f80bc1a` |
| `bmb.confirmation.herbarium.attack` | `cd0d70a79233198d53afc45c4e9f6a27f670d14de08fe3986bb2efac35a88f75` |
| `bmb.confirmation.glasshouse.attack` | `90a8faf7b64b4debdd042da040d324db1f2b61a9f125659ff1f344a0f84fa2ec` |
| `bmb.confirmation.court.attack` | `24d80ffe3b43c3dcaed6f3b6257a424b3cc948eebf56986a405741a54e48055e` |
| `bmb.confirmation.annex.attack` | `5432ee849f8baabf91e27f84bed44738d8a1aa3f35bde800934d491a0ce4281a` |

The approved supplement is UTF-8 with LF; raw and LF-normalized SHA-256 both
`c18c7a42de3e712c4275ce1f1f40388dc836ecf6507e11cd5b60ac6a9bcf1258`.
This file hash is separate from the per-asset normalized review fingerprints.

## Verification and integration limits

Draft inspection uses the actual supplement workflow:

```powershell
uv run --project engine-backend --locked python scripts/text_assets.py --inspect blackmarsh_botanical_authoring_v3 --supplement
```

Actual local checks on 3 October:

- Draft inspection through `scripts/text_assets.py --inspect ... --supplement`
  succeeded and produced the eight fingerprints independently reviewed above.
- The actual full `scripts/text_assets.py` checker passed after approval:
  reviewed text assets and the frozen legacy prose inventory.
- The strict additive loader accepted the supplement under existing catalog
  identity `blackmarsh_botanical`, locale `en`, with eight `message` assets,
  zero new speakers, no replacement/collision and fresh approvals. The merged
  result is 202 assets and the same eight speaker profiles.
- Raw byte comparisons preserved the six source files pinned in the mapping,
  including every historical botanical text and profile. Tracked historical
  diff is empty; only the four new allowlisted files enter the publication.
- Local Markdown destinations/anchors, final newlines and whitespace passed.
  Staged diff review and `git diff --cached --check` passed before commit.

This documentation/content-only change receives bounded local checks. No
implementation was edited, and no local full runtime verification is claimed.
The hosted workflow still runs the repository's full Verify on publication;
its exact SHA, URL and result are supplied in the delivery handoff.

The supplement remains unregistered. No browser/map/service was opened and no
HUD wrapping, consuming UI, runtime route, earned-player acceptance or G2/import
success is claimed. Those gates belong to later consuming integration and the
sole visualizer owner. Publication requires the new commit's actual hosted
Verify success; the starting commit's green run does not certify this change.
The [prompt record](../../prompts/2026-10-03-blackmarsh-botanical-authoring-text-v3.md)
records the bounded assignment and source/review restrictions.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
