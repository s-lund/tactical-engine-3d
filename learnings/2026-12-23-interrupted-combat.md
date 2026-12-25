# Interrupted combat against an uninterrupted control (TKT-130)

## What is compared

`engine-backend/tests/test_campaign_combat_restart.py` launches one district and one
regional fight with a fixed seed. The process that launched a fight plays it to a real
victory without ever stopping: that is the control. On the way it copies its data
folder at launch, after the first spent slot, and just before the settlement. Other
processes continue those copies and leave through `os._exit`, so nothing is flushed or
closed for them. Every state is compared as the whole public view: arena, party,
exploration view, regional arcs and revision. Only identity that must differ is removed
(playback epoch, state counter, session) and UUIDs are renamed by order of appearance.

| Moment | What must hold |
| --- | --- |
| An animation is waiting | Two recoveries give the same state; the old page's acknowledgment and a repeated one get HTTP 409 |
| Autosave switched off, then on | The saved fight disappears; the next action publishes a complete one |
| The disk refuses a commit | The request fails and the fight has not moved |
| The process dies before a commit | The action never happened |
| The process dies after a commit nobody heard about | The action happened once: one slot, one hit |
| Either side of the settlement commit | XP, gold and regional progress are paid once |
| Autosave off, damaged save, other build | The reason is stated, the before-combat fallback works, manual saves keep their bytes |

`tests/fixtures/live_combat/2026-12-23/` holds a recorded mid-fight folder per owner.
On the build that recorded it the fight resumes; on every later build it must be
refused with its before-combat fallback intact. Record a further set with
`tests/fixtures/record_live_combat.py <name>`; the script never replaces one.

## Findings

No engine defect was found, and no engine file changed. Three things are worth knowing:

- A regional fight without a live save offers no recovery choice at all. It reopens at
  its launch through the plain "Resume expedition", as the contract says.
- A combat manual save from another build is refused with HTTP 400, not 409.
- A new process needs 15 to 20 seconds to load the adventure packages before it can
  replay anything. The tests run independent branches side by side for that reason.

The full verification run exposed a race in the harness. `scripts/verify.py` started its
pytest workers in one folder with one shared cache, so a worker could list another's
`pytest-cache-files-*` folder just before it was deleted and stop collecting. Each
parallel worker now has its own cache in the run's scratch folder.

QA found a race in the new test file itself. Its two shared fixtures called
`tmp_path_factory.mktemp` from worker threads. Pytest creates its base folder on first
use without a lock, so when this file ran first in a process, two threads could each
create one and fail with "district is not a normalized and relative path". Full runs hid
it because an earlier test had already created the folder. A fresh factory failed 10 of
40 times with threads and 0 of 40 with the folders made first, which both fixtures now do.
Run a new test file alone as well as inside the full suite.

## Limits

- The regional test fight replaces the Maelstrom's two elementals with one Hunter Shark
  in every process, because the full fight outlasts a test. Launch, replay, damage and
  settlement run the shipped code. The browser check uses the real encounter.
- "Another build" is simulated by changing the fingerprint the process reports.
- `os._exit` ends the process, not the machine. SQLite's own durability on power loss
  is not tested.
- After a regional rewind the "Just now" line still says the fight was engaged. The
  rewind reopens the launch revision, whose stored message that is. Nothing else of the
  fight remains.

## Visual evidence

`docs/visual/live-restart/` has eight images and a report per fight: autosave off, on,
before the kill, the choices, resumed, next turn, rewound, and the list afterwards.

## Commands

    cd engine-backend
    uv run --locked pytest -q tests/test_campaign_combat_restart.py
    cd ..
    uv run --project engine-backend --locked --group qa python scripts/qa_live_restart.py --only district
    uv run --project engine-backend --locked --group qa python scripts/qa_live_restart.py --only regional --port 3140
