# Combat engine integration failures and fixes

Source rules: Dropping to 0 Hit Points, Temporary Hit Points, Climbing, Cover,
Grappling and Equipment → Mastery Properties, `rules/SRD_CC_v5.2.pdf`; see NOTICE.

- Damage-type arguments were absent in several spell paths. Typed components
  now reach a single defense/event pipeline; Hunter's Mark is Force separately
  from weapon damage. Temporary HP still count as damage for Concentration.
- A downed marker alone could not distinguish magical Sleep, dying, stable and
  dead. Zero HP now owns its own condition source and counters. Healing removes
  that source without standing the hero or refunding the current turn.
- LOS treated every creature as a solid wall. Creature/low-sack cover now grants
  its degree while full obstacles still block direct targets. Geometry caching
  includes positions, footprints and declarations to avoid stale cover.
- A pending choice can interrupt an already queued walk. The continuation now
  revalidates origin and budget; a displaced actor cannot teleport back onto an
  old path. Dragged targets keep relative position and cannot make an OA against
  a grappler whose reach they never leave.
- Hidden units have no billboard to acknowledge movement. The client now
  immediately acknowledges that presentation; it does not invent a move outcome.
- Hosted run `34442730064` passed 813 backend tests but stalled the Initiative
  browser journey on the second enemy walk. The animation completion guard was
  a boolean reset in a passive effect, allowing the previous animation's guard
  to suppress a fast completion before the reset ran. It is now keyed by session
  epoch, playback kind and id; consecutive events need no effect-time reset.
  Concealed actors are also treated as unrendered when acknowledging movement.
- The local Initiative rerun also exposed a test-driver race: automatic live
  session restoration can remove the Continue button between visibility and
  click. The driver accepts that click timeout only if the Initiative region
  actually appears; the existing state/order and enemy-settlement assertions
  remain unchanged.
- Hosted rerun `34444036768` passed the Initiative journey and all other checks,
  then failed deleting its temporary Next directory. POSIX cleanup waited only
  for the launcher; workers could still write after that parent exited. Cleanup
  now terminates remaining members of the owned process group, including when
  the launcher has already exited. Two POSIX regressions retain a worker that
  ignores SIGTERM and verify its inherited output descriptor closes on cleanup.
- Initial fog spheres and vine rings repeated visibly on each tile. Inspected
  PNGs prompted procedural mist and branching vines. World-XZ placement survives
  camera rotation; footprints and gameplay cells remain backend-owned.
- Cleave correctly omitted the positive ability modifier in damage, but the log
  formatted the original weapon modifier. It now derives the displayed modifier
  from the resolved weapon component. A recovered hero's dropped weapon also
  has its own disabled reason instead of incorrectly reporting a spent Action.
- The visibility QA boulders initially used the scenery helper's default 1×1
  footprint, leaving sight gaps. Declaring their intended 2×2 footprints makes
  the authored barrier solid; normal UI movement then demonstrates discovery
  stopping before the requested destination and retaining unused movement.
- One gear test depended on random character UUID ordering in Initiative, and a
  queue test advanced a segment without settling its predecessor. Tests now
  establish the intended turn and settle the actual walk, preserving their
  original gear/resource and event-skipping assertions.
- Windows' default pytest temp directory was inaccessible. Verification uses
  `PYTEST_ADDOPTS` with an explicit workspace `--basetemp` and disables the cache
  provider; no production permission changes are required.
