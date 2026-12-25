# BM05a — strict candidate foundation

26 September 2026. Implementation and a separate review pass by the same Codex
agent; no independent model review or import run is claimed.

## Delivered boundary

`adventure/candidate.py` defines `adventure-candidate` schema version 1, profile
`authored-district-v1`. Every executable field is typed, unknown fields/operations
fail, scalar coercion is refused, and display prose references reviewed text.
`load_candidate` runs semantic validation. The legacy gameplay loader refuses
this envelope instead of silently ignoring the new operations. Mill/Hollowbeck
keep their existing unversioned path.

[Format and interpretation](../../adventure-candidates.md),
[exported schema](../../adventure-candidates/v1.schema.json),
[frozen contract](candidate-contract-freeze.json),
[BM04 procedure](IMPORT_PROCEDURE.md).

The frozen opening and oracle are unchanged. This milestone creates no
Blackmarsh candidate/golden, picker entry, artwork, runtime interpreter or saves.
The entire campaign still extends beyond level four; the entry-level bound is
this initial authoring profile's supported scope.

## Opening contract expressibility review

This is a schema/contract review, not execution or a generated import.

| Frozen requirement | Representation | Remaining consumer/evidence |
| --- | --- | --- |
| Eight locations, local/charter travel and discovery | Sites, locations, route gates and integer round durations; 1 minute = 10 rounds, half-day = 7,200 rounds; exterior/interior reveal and pending asset subjects | BM04 verifies exact graph/costs; BM06/BM07 travel/discovery/maps |
| Independent survey and supplies states | Separate quest state sets and terminal states; atomic multi-quest acceptance; independent state conditions | BM05b state machine; BM08 partial report followed by delivery |
| Full/partial/refused/abandoned routes | Bounded observation-count conditions; terminal transitions, shared reward-event variants, confirmation text references | BM04 checks authored values; BM05b once-only transactions |
| Observation and rack actions | Facts, once-only timed actions; selected-hero Investigation check with persisted attempt ID and separate outcomes; manual clearance flag | BM05b check/clock/reread consumers |
| Dark store, visible bundle and optional cache | Explicit carried-light duration guard; source reveal distinct from pickup; typed cache policy, Perception DC and equipment pool | BM05b actual living bearer/fuel/roll/selection behavior |
| Weighted physical supplies delivery | One quest-bundle source identity, weight, transfer/leave policy; terminal payout consumes that carried source in the same result | BM05b/BM06 portable inventory/overflow/persistence |
| Voluntary encounter and peaceful alternative | Confirmed combat-start action, matching engine callback, shared resolution reward, persistent combatant actors and declared salvage | BM05b execution/aftermath; BM08 combat/death/balance |
| Honest Bandit adaptation | Fixed `bandit_shortsword_v1` provenance; exact `Bandit` remains unresolved; gear must match reviewed loadout | Existing sheet reused later; BM07/BM08 art/journey verification |
| State-selected prose, documents and NPC dialogue | Ordered location variants, conditional scenes, post-commit result messages, document and label references, speaker checks | BM05b/BM07 rendering and UI |
| Hub rest, ignition and defeat recovery | Explicit existing-rest profile/fees, kindling-fire declaration and whole-campaign precombat checkpoint policy | BM06/BM08 ownership and restart/recovery evidence |

Source/reward notes are inert review metadata. The frozen procedure tells a
generator to report an unrepresentable requirement rather than hide it there.
BM04 must still show that all 22 independent expectations map to actual
candidate fields. Reviewing expressibility does not certify generated fidelity.

## Verification

- 65 focused tests passed. Synthetic hand-authored probes cover two independent
  quests, reward/delivery transactions, IDs/states/text, unknown nested operations,
  scalar coercion, deadlocks/missing producers, light guards, conditional messages,
  checks/attempts, encounter callbacks/deployment/provenance, duplicate writes,
  legacy loading, schema export, frozen source membership and oracle exclusion.
- Full root Verify passed: **1,241 backend tests passed, 3 skipped**; reviewed
  text, schema export, both authoring freezes, source/coverage checks, assets,
  inventories, fresh frontend route types, TypeScript, zero-warning lint and
  all seven frontend assertion suites passed.
- Schema export and both authoring manifests are checked by root Verify. Freeze
  hashes normalize UTF-8 line endings to LF, preserving meaningful content.
- No player-visible behavior changed, so no new browser/visual acceptance is
  claimed. Existing-adventure backend regressions run in root Verify.
- Publication follow-up, 26 September: committed and pushed BM05a as
  `dd15c96cf10db775b79b7a8c5057ee85dcf085c7` to `origin/master`.
  Hosted [Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/36236205303)
  for that exact commit, including the root browser checks, W7 acceptance,
  class HUD regressions and equipment/reward UI journeys. Subsequent BM04
  preparation is separate local work and is not certified by this run.
- Diff/whitespace review passed; 113 local file links across eight edited
  documents resolve. Frozen BM03 inputs and the withheld oracle are unchanged.

Commands run from repository root:

```text
uv --cache-dir tmp/uv-cache run --project engine-backend --locked python -m pytest engine-backend/tests/test_candidate.py engine-backend/tests/test_candidate_cli.py -q --basetemp tmp/bm05a-pytest-4
uv --cache-dir tmp/uv-cache run --project engine-backend --locked python scripts/verify.py
```

The semantic prerequisite pass is deliberately a relaxation. It rejects success
states that cannot be reached even with optimistic resources, checks and light.
It combines exclusive alternatives and does not prove consumed-item exclusivity,
fuel sufficiency, all failure branches or complete solvability. A test explicitly
preserves the case where two separate quests can each consume the same bundle
in isolation. Joint completion is not certified. Runtime/route proof remains
BM05b/BM08; the broader root W1/W2 items remain open.

## Next step

BM04: five actually isolated imports using the frozen generator packet, retaining
raw candidates and later evaluator findings. The current conversation has seen
the oracle; outputs produced here cannot be described as blind independent runs.
The procedure records actual model/settings and isolation; it does not authorize
launching extra agents by itself.

Rules provenance: SRD 5.2 Monsters → Bandits; Equipment → Weapons;
`rules/SRD_CC_v5.2.pdf`. No new combat resolver was implemented. See
[NOTICE](../../../NOTICE).
