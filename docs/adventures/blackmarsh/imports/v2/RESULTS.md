# BM04 revised trial: five passing authoring imports

26 September 2026. **BM04's bounded adapted-manuscript authoring gate is complete.**
All five fresh candidates pass the unchanged v1 loader and primary semantic
review against the frozen 22-case oracle. A separate fresh-context reviewer
found no material authored-semantic deviations. No raw candidate was corrected.
These are authoring results; every evaluation retains `runtime_proven: false`.

| Run | Actions / scenes | CLI | Mapped expectation cases | Negative probes |
| --- | --- | --- | --- | --- |
| [01](run-01/evaluation.json) | 23 / 23 | pass | 22 authoring passes | 6 rejected as required |
| [02](run-02/evaluation.json) | 23 / 22 | pass | 22 authoring passes | 6 rejected as required |
| [03](run-03/evaluation.json) | 23 / 27 | pass | 22 authoring passes | 6 rejected as required |
| [04](run-04/evaluation.json) | 23 / 26 | pass | 22 authoring passes | 6 rejected as required |
| [05](run-05/evaluation.json) | 23 / 24 | pass | 22 authoring passes | 6 rejected as required |

The 110 cases map exact candidate paths and values to the pre-existing oracle;
they are not 110 executed gameplay tests. The 30 negative probes reject unknown
operations, missing actors, missing quests, missing text, a false exact Bandit
alias and a charter unlock producer trapped behind its own gate. These probes
supplement the five genuine generated imports; they do not count as imports.

## What changed and what stayed frozen

The [first trial](../v1/RESULTS.md) remains failed and retained: one valid
candidate and four rejections. The revised [generic guide](../../../../adventure-candidates/authoring-guide-v2.md)
explains text-slot kinds, reference domains, encounter start/callback ownership
and explicit free reread paths. It supplies no Blackmarsh answer candidate.
The [revision-2 procedure](../../IMPORT_PROCEDURE_V2.md) and guide were frozen
before generation; the source manuscript, behavior contracts, reviewed catalog,
oracle, schema and validator were unchanged.

The [seven-file packet](packet/manifest.json) and [procedure freeze](procedure-freeze.json)
retain hashes. Each run retains its prompt, actual launch request, provenance,
raw YAML/report, CLI output, inspection, probes and per-case evaluation. All five
reference the 83 reviewed text assets and preserve the eight locations, seven
routes, two independent quests, three observations, actor/variant declarations,
reward amounts, guards, timing, checks, light/cache policies and rest costs.

## Independence and review

Each generator used `fork_turns=none`, inherited primary model/reasoning settings
and a separate output directory. Exact effective serving model/effort were not
exposed. No weaker-model substitution was made. Their allowed read scope excluded
the oracle, previous trials, runtime implementation, tests, evaluations and parent
conversation. This was fresh-context isolation on a shared filesystem, not OS
isolation or a claim of different model families.

The primary agent performed the [mapped reviews](REVIEW_METHOD.md). A separate
fresh-context agent, `/root/bm04_v2_review`, independently read the source,
contracts, oracle, interpretation guidance, all five raw candidates/reports and
selected catalog entries. It did not read the primary evaluations, CLI results,
inspection exports or v1 candidates/reviews. Its [retained report](independent-review.md)
records exact entity paths and the boundary between authored policy and execution.
Its review was completed before final acceptance was recorded.

Legitimate variation was mapped explicitly. Run 04 uses different local route
and callback IDs with identical endpoints/ownership. Run 05 uses a different
charter flag ID with the same false initial state, acceptance-only producer and
route guard. Run 04 declares only `full` in the survey's `required_success` list,
so the conservative prerequisite filter checks fewer targets; the partial
terminal state, action, reward and scene remain present and manually reachable.
That is narrower validator coverage, not a missing partial route. Scene counts
differ because candidates compose their guarded presentation differently.

## Remaining implementation work

BM05b is next: generic deterministic quest, scene and action consumers, independent
once-only settlement, and explicit dialogue dismissal/root return/document viewing.
Consumers must filter choices by backend eligibility, deduplicate composed scene
references and show quest progress. Zero-effect actions and known-fact scenes
preserve authoring intent but do not themselves implement these interfaces.

Atomicity, actual reward/item ownership, check attempts, light fuel, cache selection,
actor outcomes and recovery are still unexecuted candidate policies. Campaign
ownership, saves/restarts and legacy migration remain BM06. Interior map masking,
geometry and art remain BM07; grouped map assets cannot reveal unvisited rooms.
Picker registration and normal player journeys remain BM08. Exact proving-quartet
composition is not enforced merely by candidate party-size/entry-level metadata.
See the maintained [engine gaps](../../ENGINE_GAPS.md).

This reviewed adaptation does not certify arbitrary unseen Markdown, raw PDF/map
conversion, the whole campaign, or root I1/I3/I4 completion. The campaign continues
beyond level four; this opening does not change that scope.

## Verification and publication

[Local root Verify](VERIFICATION.md) passed: 1,241 backend tests, 3 skipped,
schema/freeze/source/text/asset/catalog checks, TypeScript, lint and frontend
assertions. The completed evidence-integrity check also passed. No player-facing
implementation changed and no Blackmarsh browser journey is claimed.

BM04 work remains local/uncommitted after published BM05a
`dd15c96cf10db775b79b7a8c5057ee85dcf085c7`. That earlier commit's hosted CI
does not certify these later artifacts.
