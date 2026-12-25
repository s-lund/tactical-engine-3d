# Botanical v11 local trial checkpoint

5 December 2026. The current [public input list](generation-inputs.json) and
[BM33 validation contract](validator-contract.json) pin 44 ordered text inputs,
the SRD 5.2 PDF and the three released dependency packages. Fresh agents
worked from the public packet in distinct contexts. The first final pairs
are retained byte for byte. The independent expectations remained outside
the supplied packet.

| Initial | Strict CLI & compose | Public preflight | Selected declarations | Presentation binding | Sealed primary / independent review | Full routes + save/reload + loss | Final verdict |
| --- | --- | --- | --- | --- | --- | --- | --- |
| [01](trials/local-r2/run-01/candidate.yaml) | Passed | 7/7 | 114/114 | **Failed** (`presentation_background_visibility`) | REJECT / REJECT | Core/Annex/loss pass; **fails** detour-after-repair, repair-after-detour, Cistern pre-pickup sample doc | **REJECT** |
| [02](trials/local-r2/run-02/candidate.yaml) | Passed | 7/7 | 114/114 | Passed | REJECT / CONDITIONAL -> **REJECT** | Core/Annex/loss + 13 normal-UI checkpoints pass; **fails** detour-after-repair & repair-after-detour (`reward_already_claimed`, confirmed in normal UI) | **REJECT** |
| [03](trials/local-r2/run-03/candidate.yaml) | Passed | 7/7 | 114/114 | Passed | REJECT / REJECT | Core/Annex/loss pass; **fails** detour-after-repair, repair-after-detour, unguarded detour menu, replaces `bmb.glasshouse.neutral` | **REJECT** |
| [04](trials/local-r2/run-04/candidate.yaml) | Passed | 7/7 | 114/114 | Passed | REJECT / REJECT | Core/Annex/loss pass; **fails** detour-after-repair, repair-after-detour, unguarded detour menu, light-gates dark Herbarium attack | **REJECT** |
| [05](trials/local-r2/run-05/candidate.yaml) | Passed | 7/7 | 114/114 | Passed | REJECT / REJECT | Core/Annex/loss pass; **fails** detour-after-repair, repair-after-detour, unguarded cabinet damage, omits `bmb.fork.unrepaired`, Court speaker contradiction | **REJECT** |

Runs 04 and 05 resumed in their original generation contexts after a usage
interruption. The [retention receipt](retention.json) records the exact hashes
and byte counts of all five final pairs, all verified byte-identical after
evaluation.

The seven public checks include the ordered Source list and six checks for
the failure modes found in v10. The selected independent declarations cover
locations, actors, routes, quest states, rewards, source custody, exact creature
references, orientations, and sampled geometry.

## Acceptance verdict (5 December 2026): REJECTED

The all-five source-only acceptance gate is **rejected**. Both the sealed
[primary semantic review](primary-review-notes.md) and the fresh
[independent semantic review](independent-review.md) converged on rejection,
and live execution across `botanical-authored-v1` (positive control) and all
five frozen v11 initials confirmed every blocking defect (including live
normal-UI Playwright verification on `run-02` across `1440×900` and
`1920×1080`, capturing and inspecting all 12 screenshots). All five raw pairs
remain retained unmodified.

- **Shared blocker across all 5 initials:** Unconditional
  `claim_reward(reward.bmb.safe_access)` on `attempt_repair` and `survey_detour`
  causes both repair-after-detour and detour-after-repair to abort with
  `HTTP 400: reward_already_claimed` under `_DistrictSessionBase._preflight`
  (reproduced live in the normal browser UI on `run-02`). The authored control
  splits first-claim and post-claim actions and passes both routes.
- **Run-specific blockers:** `run-01` fails `validate_presentation`
  (`loc.bmb.annex.map_layer: interior` vs `asset.bmb.annex.visibility: exterior`);
  `run-03` and `run-04` leave `survey_detour` permanently offered (`once: false`
  without `fact.bmb.east_plan == 0`) and merge `reward.bmb.annex` into `scene`;
  `run-03` suppresses `bmb.glasshouse.neutral` via `description.variants`;
  `run-04` light-gates ordinary Herbarium attack; `run-05` omits
  `bmb.fork.unrepaired` at Glasshouse, omits `container_open: false` on
  `damage_cabinet`, and hides both Court tree speakers when ready to negotiate.

The published authored Botanical Dwellings package (`botanical-authored-v1`)
remains the registered runtime baseline. See the complete
[v11 reconciliation record](RECONCILIATION.md) for the exact v12 public packet
and preflight additions required before a fresh five-run generation cycle, and
the prior [follow-up record](../../BM33_IMPORT_BALANCE_FOLLOWUP.md).

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
