# Hosted QA port reuse — 9 September 2026

The initial hosted run of ab8a8b0 passed 745 backend tests, frontend/asset checks and the exploration browser smoke, then rejected the next QA port bind. POSIX accepted connections can retain TIME_WAIT after the owned server exits. The probe did not use the SO_REUSEADDR option used by the servers. Match that option on POSIX while retaining Windows exclusive binding. Regression coverage checks active listeners with and without reuse and a closed POSIX connection; Windows passes eight checks and skips the POSIX-only case. Hosted validation must confirm sequential browser runs.

Initial evidence: https://github.com/s-lund/tactical-engine/actions/runs/34391879474

The follow-up hosted run passed all three sequential browser checks and the POSIX port regression. It exposed an unrelated equipment-test flake: random character UUID ordering changes which participant receives each seeded Initiative roll. The test now fixes its hero ID, scripts the hero-first roll and asserts the active unit before testing the equipment action. This changes test setup only, not gameplay.

A subsequent hosted run exposed the sandbox stash persistence fixture's unseeded combat: the solo hero could die before the test reached consumption. Scripted misses now preserve real Initiative/settlement while making the persistence precondition reliable. No gameplay behavior changed.
