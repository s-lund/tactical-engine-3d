# BM28 Aid, Revivify and paid spell turns: combined integration

The actual integration tree now combines the previously reviewed Aid consumers
with Revivify, Mass Healing Word and the paid spell-slot turn ledger. Revivify
acceptance rechecks the caster, corpse, deadline, material and Touch eligibility;
refusal preserves the complete Units. A paid revival spends the Action, actual
third-level slot and material once. Another paid spell waits for a genuine later
turn. Aid's actual maximum, current HP and elapsed-duration consumers remain in
the joined GameSession and quiet clock. Mechanical grounding remains the named
spell entries and Spellcasting in `rules/SRD_CC_v5.2.pdf`; see
[spell turns](BM28_SPELL_SLOT_TURN.md), [Aid](BM28_AID_RUNTIME_INTEGRATION.md) and
[Revival](BM28_REVIVIFY_RUNTIME_INTEGRATION.md).

Root performed the integration and a separate same-agent review. The responsible
producers' publications remain distinct: Revivify runtime
`01c034160df93fa5e0022749d4c178b5d81535bf` and spell-turn documentation
`79292768c51f2546a903f4dcde7d3e2c71f491a6`. The accepted Main base was
`a439e13150a57760578e3a7fe9215689897c6742`. Eight intersecting paths were reviewed;
the other 47 producer Git blobs and the nonintersecting Aid paths remain exact.
The new [joined release witness](candidate-contract-v3-rr-aid-revivify-runtime-release.json)
preserves all 15 historical release rows and records 20 current runtime pins.
No historical freeze, validator, checker or accepted candidate was rewritten.

## Verification and retained failure

The actual complete `scripts/verify.py --browser` v3 run exited **0** on 6 October:
**4,059 backend tests passed, 3 existing skips**, with zero failures/errors;
all source/freeze/schema/catalog checks, 936 image decodes, TypeScript,
zero-warning lint, frontend assertions and all eight isolated browser checks
passed. All **6,982** recorded source inputs remained unchanged. The backend
reported 24,643.06 seconds; the wrapper reported 25,174.281 seconds with its
timeout flag false. The original inner/outer bounds were unchanged; no cause for
that long elapsed interval is inferred here.

Actual input receipt SHA-256:
`d902db501f2d094f762063fbca491ffccf6535b4e382d31f5e0b67c6d08b5577`.
Complete log SHA-256:
`7158407a8516ce72d8b3a3b57b921a36ac8c0124b28c49d599bd8053f5bc1e59`.
Final result SHA-256:
`9bc3c4b3bc5a9b6432ccac1a61f62ff6496d4e6878d983c84641db04c0a07695`.
Full receipts remain ignored under
`tmp/blackmarsh-parallel/coordinator/aid-revivify-integrated-full-v3/`.

The preceding complete v2 failure is retained: 4,058 passed, one failed, three
skipped. Its sole failing Aid/healing fixture manually replenished an Action and
the legacy leveled-spell flag, then attempted another paid spell during the same
turn. The successor uses actual `EndTurnAction`, proves round/current-caster and
Action/Bonus availability, and proves Aid lost exactly one elapsed round. Every
old assertion is retained. Only that test file changed between the two runs;
production code and checks remained exact. The seven-module focus passed
247 tests with zero failures/errors/skips before the successful complete repeat.
The retained v2 result is
`b85f6f4fd085da4b316a8956ac794befecb657c01f93adedc55ad2eebb569de5`;
the focused log is
`ec598f04155267484a18684c908680a41749e64bd8d2079713298f53ae58945d`.

## Inspected controls and scope

Root personally inspected six PNGs from actual seeded normal controls: consent,
refusal, paid revival, later-turn Mass Healing Word, three desktop sizes and
all four camera yaws. The complete Units matched on refusal. Acceptance restored
the Fighter to 1 HP, alive and Prone, and spent one third-level slot and the
Cleric's Action. Mass Healing Word was disabled by the same-turn paid rule.
Actual End turn and enemy attacks then allowed the later spell: the Fighter
reached 11 HP, the next third-level slot was spent, the Bonus Action was spent
and the Action remained available. There were zero console errors and one
development warning. Manual receipt:
`7b7dd828389bde171755de4a1959dbd4d2a8bba89c3b81417c99c30857cb8ff7`.
The screenshots/state records remain under `tmp/visual-checks/` and the ignored
coordinator directory. These seeded diagnostics are not earned-player acceptance.

Only qualified integration evidence, prompt/learning and roadmap/ledger text
were added after the frozen pass. Scoped diff/link/hash review precedes the
authorized integration commit and exact remote-SHA check. The user waived and
disabled GitHub Actions because included minutes are exhausted; no hosted pass
or CI URL is claimed. Native scene/support and quiet revival joins, elapsed
survivors, burning/Fireball, final botanical import/admission, assets and registry,
true persistence and the earned BM23-to-level-five journeys remain open through
G3–G5 and BM33. The four accepted BM24 choices remain unchanged.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
