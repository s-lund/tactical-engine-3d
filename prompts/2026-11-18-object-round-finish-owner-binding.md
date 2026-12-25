# Object-round finish lifecycle repair

Requested task: repair actual Blackmarsh object-round API finish failures at
runtime baseline `e9296f61f3540571208aec51f4cbf292c5c566af`, preserving paid
pending actions, accepted state/RNG, one elapsed interval, replay, persistence
and rollback. Keep legacy direct settlement supported and exercise a real
measured current-room owner. Do not relax ownership guards or add a generic
ownership bypass. Source/evaluator work is unrelated and excluded.

Root approved shared scope before implementation:
`adventure/district.py` and `game_botanical_scene_elapsed.py`, alongside owned
`adventure/district_object_round.py` and
`tests/test_bm29_object_round_integrated_api.py`. The approved composition admits
the original speculative baseline unchanged, validates the actual held round
and original mutator, prepares accepted durable Work before owner aliases bind,
and reorders the optional host only for object-round finish.

Author and initial code reviewer: the `object_round_finish_custody` worker.
Root owns the separate integration review and visualizer. No independent writer
or visual acceptance is claimed. No new player-facing copy or rule was authored.

Root reviewed the three production diffs and found no blocking issue in the
prebinding admission, private finish identity, optional-host ordering or portable
checkpoint. Root explicitly split the measured begin gap into a future consumer:
the unshipped probe failed before finish with
`botanical_flight_actual_context_required`. Its fragment and exact failure remain
under ignored `tmp/`; no incomplete measured test is published in this change.

Verification: changed Python files parsed and `git diff --check` passed. An
initial sandbox run deadlocked inside the Windows TestClient setup; its exact
owned process was inspected and stopped without touching unrelated processes.
All real checks thereafter ran escalated with `-p no:faulthandler`, unbuffered
output and isolated uv cache, pytest/OS temp and engine data directories.
The bounded original first API case passed. An exploratory run passed 14 cases
before the new measured fixture, and the remaining native-death/direct run
passed 33 cases.

Final complete-module run: **47 passed in 299.82 seconds**, with no skips or
deselections: all 18 integrated API cases (including six new optional/provenance
cases) and all 29 direct object-attack/round cases. No original assertions were
changed. The invocation from `engine-backend/` was:

```text
uv run --offline --no-sync python -u -m pytest tests/test_bm29_object_round_integrated_api.py tests/test_bm29_object_attack_round.py -p no:faulthandler --basetemp=../tmp/pytest-object-finish-v7-final --junitxml=../tmp/object-finish-v7-final.xml -vv -s --tb=short -x
```

The final log and JUnit are `tmp/object-finish-v7-final.log` and
`tmp/object-finish-v7-final.xml` in this isolated worktree. Final diff/whitespace
review passed. No root Verify or visualizer check is claimed by this worker.

Actions are waived; there is no hosted CI evidence for this branch. Root retains
broader integration verification and the future measured admission scope.
