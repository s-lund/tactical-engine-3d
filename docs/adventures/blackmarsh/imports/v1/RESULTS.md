# BM04 v1 results — acceptance failed

All five fresh generators completed using the same frozen six-file packet.
Only run 02 passed the candidate loader. The other four raw candidates are
retained unchanged, with exact CLI errors and all 22 expectation cases mapped
in each run's `evaluation.json`. The primary oracle-aware Codex agent performed
the semantic review; no independent reviewer model is claimed.

| Run | Loader | Exact rejected paths | Review |
| --- | --- | --- | --- |
| 01 | rejected | `$.scenes[1].paragraphs[0]`, `[5].paragraphs[0]`, `[14].paragraphs[0]`: objective labels in paragraph slots | [22 cases](run-01/evaluation.json) |
| 02 | valid authoring candidate | none | [22 cases](run-02/evaluation.json); individual authoring pass, batch failed |
| 03 | rejected | `$.assets[0].subjects`: includes a route | [22 cases](run-03/evaluation.json) |
| 04 | rejected | `$.actions[13].trigger`: player action also declares callback owner; `$.assets[0].subjects`: includes a route | [22 cases](run-04/evaluation.json) |
| 05 | rejected | `$.scenes[3].paragraphs[0]`, `[6].paragraphs[0]`: objective labels in paragraph slots | [22 cases](run-05/evaluation.json) |

The successful candidate remains an authoring artifact. It is not registered,
loaded into gameplay or certified for save/restart, combat, capacity, UI or art.
All `runtime_proven` fields remain false. The five-run acceptance gate remains
open; passing one candidate or manually repairing four does not close it.

## What the trial taught us

The common JSON `TextRef` and ID shapes hide semantic restrictions. The packet
mentioned text-kind validation but did not list the permitted kinds per slot;
it did not enumerate map-asset subject domains or explicitly distinguish the
top-level callback owner from a start effect's encounter target. These are
generator-facing documentation gaps. The validator correctly rejected them;
loosening it would conceal the problem.

Runs 04 and 05 also rely on an assumed generic fact viewer for free rereading.
They declare fact text and once-only observation actions but no separate free
reread action or known-fact scene. The frozen semantics require a separate
presentation path. Run 01 uses known-fact scenes; runs 02/03 author explicit
free reread actions. The next guide makes that obligation concrete without
changing the source or feeding a Blackmarsh answer to generators.

All five preserve the reviewed eight-location/seven-edge graph, independent
survey and supplies quests, reward amounts, exterior-only partial return,
peace/combat alternatives, Investigation/manual clearance, carried-light gate,
separate physical bundle/cache, rest costs and explicit creature adaptation.
The worksheets record exact guards/effects and limitations; agreement among
candidates alone is not the evidence for these findings.

Five controlled mutations of valid run 02 were rejected: unknown operation,
missing actor, missing text, false exact Bandit alias and charter unlock placed
behind its own gate. Other runs were not used for mutation claims because their
baselines were already invalid. See [negative evidence](run-02/negative-validation.json).

## Deferred consumer issues

- Zero-effect leave/history actions and document references preserve state/copy,
  but v1 has no explicit dialogue-dismissal/root-return/document-view operation.
  BM05b needs an explicit presentation contract and normal-UI verification.
- Party size/entry level are typed; exact fresh class composition is a proving
  roster, not a typed admission rule. Do not claim arbitrary roster support or
  invent an enforced restriction through `reward_review`.
- Instance ownership, whole checkpoints, stale-intent transactions, fuel,
  capacity, cache usefulness and legacy save preservation are authored policies.
  BM05b/BM06/BM08 must execute and verify them.
- Pending assets cannot encode or prove painted course, scale, crops, lighting
  or concealed interiors. Geographic/visual acceptance remains BM07/BM08.

## Next retained iteration

Prepared a reusable [authoring guide, revision 2](../../../../adventure-candidates/authoring-guide-v2.md)
and [revised procedure](../../IMPORT_PROCEDURE_V2.md). They clarify existing
semantics; schema, validator, BM03 source/catalog and oracle are unchanged.
Freeze those instructions and run a new independent five-candidate set next.
That set has **not** been launched or accepted. Preserve this failed set in full.

Local evidence checks passed: unchanged packet/content/oracle/validator hashes,
schema export freshness, all 110 review paths/cases, raw output/report/prompt
hashes and documentation links. `check_evidence.py` reproduces the archive
integrity check; it does not rerun or replace the manual semantic review.
Git preserves raw candidate bytes through checkout using `.gitattributes`.
No frontend or gameplay implementation changed, so no new browser journey or
full runtime verification is claimed for this documentation/evidence checkpoint.

BM05a's published commit is `dd15c96cf10db775b79b7a8c5057ee85dcf085c7`;
[hosted Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/36236205303).
This subsequent BM04 work remains local and has no hosted CI result of its own.
