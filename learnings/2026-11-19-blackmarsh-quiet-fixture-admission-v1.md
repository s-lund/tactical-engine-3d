# Admit quiet-movement diagnostics through the actual geometry contract

The retained runtime tail stopped at five fixture-admission failures before
the intended causal behavior ran. Three cases placed a 2×2 Giant Spider at
`(5,10)`, overlapping the actual solid cabinet at `(5,10)`. Two reached a
synthetic staircase whose 20-foot support surfaces and 30-foot ceiling were
outside the released geometry type. Two more parameters of that staircase
test and four settlement-authority negatives share the same helper.

The [test repair](../engine-backend/tests/test_bm29_quiet_movement.py) moves
the two spider setup calls to `(6,10)`. The fighter's origin and departure
remain `(6,12)` and `(6,13)`, with minimum planar body distances of 5 and
10 feet. The cabinet, spider footprint, real attack resolution and casualties
remain unchanged.

The helper now authors a synthetic 10-foot ridge at row 2, with ground
on both sides and the existing 20-foot ceiling. The unchanged north boundary
walls and full raised row require the original links
`(3,3) → (3,2) → (3,1)`, each costing 25 feet. The final ordinary step
to `(3,0)` still costs 5 feet. This uses the existing
[strict geometry shape](../engine-backend/adventure/candidate_v6.py)
and [link validation](../engine-backend/adventure/candidate_v6_validation.py).
The [ground consumer](../engine-backend/adventure/botanical_volume_navigation.py)
requires a declared link for differing support heights. Expected endpoint
support changes from 20 to 0 feet, following the repaired fixture. Damage
still occurs after both links at 50 feet; the original two owed intervals,
death-save recovery branches, torch fuel, actual RNG, durable state and
publication rollback assertions remain.

## Verification

The isolated AST and fixture-graph inspection passed. All 165 original assertions
remain, with exactly three assertion expressions changed for the expected
support elevation. Three additional assertions check the actual Native owner,
unchanged actor coordinates and retained ground mode/zero flight altitude.
Both link costs are unchanged. The graph's shortest
55-foot route contains both links in order and its ordinary tail; removing
either link makes the target unreachable. This inspection imports no backend
runtime and is a structural cross-check, not runtime evidence.

The first isolated focused run completed with **5 passed, 6 failed in
390.22 seconds**. All 454 pinned backend Python/dependency inputs were
unchanged during that run. It cleared the original geometry-admission errors.
The origin attack/cancel case and four settlement-authority negatives passed.
The two terminal-OA cases failed in their observer during ordinary acceptance
at the hub, before the quiet movement under test, because that observer
dereferenced an absent quiet owner. The four carry-terminal cases reached the
actual elapsed service but their observer requested a fresh action-body point
after mode had become defeated, which the object-action guard correctly refused.
The retained raw output and input receipt remain in the task's ignored local
verification directory.

The coordinator approved two observer corrections. Ordinary calls without an
actual quiet owner delegate unchanged to the real elapsed service. Every
observed quiet call still requires the actual Native owner and all existing
original-graph identity assertions. The carry probe captures its validated
point before the real elapsed interval and checks the actual actor remains
there afterward, grounded with zero flight altitude. Its unchanged terminal
support and durable receipt assertions remain. It does not reopen action
permission in defeated mode.

The same focused rerun completed with **5 passed, 6 blocked by the common
production projection guard in 534.30 seconds**. All 454 pinned inputs again
remained unchanged. The same five cases passed. All six terminal cases now
fail outside the observers, during the production replay signature's
`game.to_state()` projection. That reaches
`game_authored_object_attack.AuthoredObjectAttackMixin.to_state()` and
`game_authored_object_measured._facts()`, which refuses the completed interval's
defeated state with `measured_object_actual_local_geometry_required`.
The terminal assertions remain as regression requirements. This test-only
commit does not claim their success or weaken the production guard. The
coordinator approved publication of these bounded results and owns the
separate production repair and subsequent rerun.

No full-suite, browser, earned-player or visual acceptance is claimed.
No runtime, authored package, schema, source, catalog or frozen input changes
are part of this patch. The coordinator owns integration and subsequent
release verification. GitHub Actions are waived under the user's explicit
minutes-exhausted instruction, so there is no hosted CI result or URL.

The original module's SRD citations remain unchanged, including Opportunity
Attacks, Climbing and Death Saving Throws in `rules/SRD_CC_v5.2.pdf`.
The fixture topology is diagnostic authored geometry, not a new adventure
route or a new rule. See [the task prompt](../prompts/2026-11-19-blackmarsh-quiet-fixture-admission-v1.md).

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
