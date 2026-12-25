# Run the restructuring plan

Use the coordinator prompt when ready to start implementation. The plan itself does not launch agents.

## Coordinator prompt

> Implement [R6](../docs/restructuring/PLAN.md) using the [task queue](../docs/restructuring/tasks.yaml). Act as integration lead and delegate to up to three workers simultaneously. Read the root and scoped agent instructions, roadmap and [review evidence](../learnings/2026-12-14-restructuring-review.md). Protect unrelated edits and user saves. Do not resolve an existing merge, commit, push or publish without authorization.
>
> Start with BASE on a checkout containing this plan and Smoking Bay merge `130f809d`. Record the integrated revision, current state, applicable freezes, environment and pre-existing failures. Check the generated fixture catalog for the two missing demo aliases listed in the review. Preserve replay inputs before runtime changes.
>
> Assign T1, T2 and S1 to different agents. Give each the worker prompt and its queue record. Thereafter dispatch any pending task whose dependencies and named gate have passed, whose paths and locks are free, and for which there is capacity. Use the wave order as a default. Benchmark serially on one machine. Keep one visualizer owner. Only you update task status, checkpoint evidence and the roadmap.
>
> Review each handoff, re-run the relevant checks on the combined tree and resolve interface conflicts centrally. Require independent failure reproduction for persistence, replay and test selection. Review the first safe release after T1–T5, S1, P1–P5 and H1. Preserve the full suite and the required visual checks. Continue to FINAL unless instructed to stop at a milestone. Report measured results, remaining risks and any unresolved decisions. Never mark a task done solely on a worker's summary.

## Worker prompt

> Take task `<ID>` at `<base revision>`. Read the assigned YAML record, plan, applicable repository instructions and prerequisite handoffs. Work only in `writes`. Send requests for shared files or a changed contract to the coordinator. Keep accepted save formats, frozen paths, gameplay behavior and visual contracts intact. Do not edit the queue, stage changes, push or launch more agents.
>
> Reproduce the reported issue or capture original behavior first. Make the smallest independently testable change. Run the named check groups and all newly added regressions against isolated data. Return the handoff below. Identify unexpected changes or failed checks explicitly. If a dependency is wrong, stop only the affected work and report what would unblock it.

## Handoff template

```text
Task and base revision
Changed files and public interfaces
Original behavior or failing reproduction
Implementation and behavior preserved
Commands, selected IDs, pass/fail/skip counts, timings and evidence paths
Save compatibility, failure handling and rollback
Remaining risks, follow-up owner and integration order
Independent reviewer and result
```

## Initial assignments

| Agent | Assignment | Required handoff |
| --- | --- | --- |
| Test measurement | T1 | Timing format, example output, overhead and unchanged results |
| Test selection | T2 | Reproducible mixed-diff examples, selected file sets and fallback coverage |
| Save compatibility | S1 | Synthetic pre-change saves, compatibility matrix and three failure reproductions |

For a shorter first implementation session, replace “Continue to FINAL” with “Stop after the first safe release and its verification.”
