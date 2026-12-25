# Evidence for the testing and engine restructuring

Review date 14 December 2026. [Proposed work](../docs/restructuring/PLAN.md) · [Task queue](../docs/restructuring/tasks.yaml)

The snapshot was `11372751` plus an in-progress Smoking Bay merge with `e29784f0`. Both tracked asset manifests remained unmerged in the index although the working copies matched. Reconfirm all numbers and failure cases on the integrated revision. The following are review findings, not fixes or release certification.

## Three failures to preserve as regressions

Use disposable data, [the tab helper](../engine-backend/tests/test_session_runtime.py), [the level-five campaign builder](../engine-backend/tests/test_campaign_regional_arcs.py) and [the level-eight builder](../engine-backend/tests/test_smoking_bay_campaign_integration.py). Use current session headers for each new request. For restart checks open the SQLite database from a fresh owner. Also exercise a new Python process before accepting a migration.

| ID | Reproduction | Observed | Required assertion |
| --- | --- | --- | --- |
| P2 | Resume a level-five campaign. Enter Borders Slice 1. Fail `ArcStore.put` with an injected `OSError` during `travel_regional` for `leg.bm.0913_to_0912`. Resume independently. | HTTP 503. Revision 1 became 2, elapsed rounds 0 became 1,200 and the party was still at `loc.bm.harbor`. | Both stores and the live view retain the original state. Move the fault to the equivalent precommit point after extraction. |
| P4 | Enter Smoking Bay Slice 1, travel to Neptar Grotto, attend the funeral with the pledge, travel to Maelstrom and start `encounter.bmsb.0909_maelstrom`. Send `confirm_deployment` with the previous campaign revision and fresh, valid tab headers. | Campaign revision 5, tab revision 6, request body revision 4. HTTP 200 cleared deployment. | HTTP 409. Deployment, pending events, actor, RNG and revisions stay unchanged. Current request succeeds exactly once. |
| P5 | Enter Borders Slice 2, move to `loc.bmb1.blackoak_hall`, accept the Sigrun dispatch, request Slice 1 and then Slice 2. Inspect the stored snapshot. | `sigrun_dispatch_accepted` changed from true to false. | Preserve progress and the running clock across switches, resume and named-save branches. |

**Root causes.** [The campaign writer](../engine-backend/adventure/campaign.py#L288) commits before [the regional write](../engine-backend/campaign_arcs.py#L2054). The same sequence occurs at settlement, concession and retreat. [Regional combat](../engine-backend/campaign_api.py#L201) applies directly to the live game outside the ordinary campaign revision check. [Borders entry](../engine-backend/campaign_arcs.py#L1532) can replace the single progressed snapshot with a fresh earlier one. Independent persistence and direct application existed in the pre-merge code as well.

## Measurements and how to repeat them

The locked local Python was 3.12.12. Results are wall-clock observations on one Windows machine. Separate the Windows event-loop startup problem in the restricted environment from actual test execution. Successful HTTP timings used the in-process FastAPI test client with working loopback access. All data was temporary.

| Workload | Observed | Implication |
| --- | --- | --- |
| Pytest collection | 5,807 cases in 327 files, about 17 s for one collection | A 15 s quick budget requires preselection before collection. |
| `--backend-suite fast` | 5,601 cases, 96.5% of the collection | The marker detects use of HTTP or subprocesses. Six regional journey tests identified as unit took about 183 s together. |
| Four local workers, eight files | 105 passed in 297 s. Worker totals were 22 in 277.5 s, 6 in 183.2 s, 19 in 297 s and 58 in 53.4 s. | File length and case count miss runtime differences. |
| Separate sample of nine files filtered to unit | 152 passed in 58.05 s. One Smoking Bay integration case took 19.76 s. The 54 level 4–6 spell cases together took 2.48 s. | A small number of cases can dominate. Samples overlap and must not be added together. |
| Store fixture experiment in one interpreter | Existing 36 tests passed in 18.55 s. The same 36 passed in 2.77 s with one opening seed. 34 calls to `opening()` cost 16.13 s, including 10.97 s in candidate loading. | The second run was warm. Repeat with independent processes and reversed order before claiming a durable speedup. |
| Eight alternating HTTP travel actions | 21.86 s total, 17.15 s inside 80 program fingerprint computations. Each request saw ten matching program identities and digests. | The production path accounted for most of this cost. Repeated equality in this sample does not prove immutability. |

### Measurement recipes

- **T1 and T5.** Use the command below for the same worker mix. Preserve individual pytest durations including setup and teardown. Compare the union against collection. CI currently uses test counts plus a subprocess weight. Local scheduling uses file bytes.
- **T2.** Run the real planner from the repository root with a synthetic changed path list containing `engine-backend/adventure/smoking_bay_operations.py` and `engine-backend/tests/test_smoking_bay_campaign_integration.py`. It selected 161 files and omitted the edited test. Repeat for Vasan. [The classifier](../engine-backend/tests/suite_registry.py#L719) receives a short path that cannot be opened from the root, so import inference falls back to infrastructure. Separately, `engine-backend/game_smoking_bay.py` triggers the complete non-browser fallback in this checkout.
- **T4.** In [the store test module](../engine-backend/tests/test_campaign_store.py#L16), measure the existing factory. For the comparison only, reuse the initial input to `record()`, keeping its per-call state copy, RNG snapshot and unique IDs. Retain every real SQLite operation and per-test temporary directory. Verify no mutations escape.
- **H1.** With the saved party from [the campaign API tests](../engine-backend/tests/test_campaign_api.py#L51), alternate harbor and temple four round trips. Alternate pairs using the existing helper with pairs taking revision and exit ID from the last successful response. Time the entire action and wrap [the program check](../engine-backend/game_botanical_scene_elapsed.py#L129) with a monotonic timer that always calls the original. Record count, object identity, result equality and time. Exclude initial party and expedition creation. A separate profile implicated [the recursive walk](../engine-backend/game_c5_revivify_inventory_delta.py#L268). Profiled elapsed time is excluded from the wall-clock results.

```powershell
uv run --project engine-backend --locked python scripts/verify.py --scope backend -j 4 --backend-paths tests/test_campaign_store.py tests/test_campaign_api.py tests/test_campaign_manual_saves.py tests/test_campaign_regional_arcs.py tests/test_session_runtime.py tests/test_vasan_campaign_integration.py tests/test_smoking_bay_campaign_integration.py tests/test_player_deployment.py
```

Frontend type checking, lint, assertions, assets and contract checks passed in the reviewed snapshot. The deterministic fixture catalog lacked `dragon_turtle` and `water_elemental`. No full-suite duration or browser certification was established by the review.
