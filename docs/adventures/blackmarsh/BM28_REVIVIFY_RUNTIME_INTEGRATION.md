# BM28 Revivify and spell-turn integration

Coordinator and reviewer: Codex primary agent, with a separate same-agent
integration review. Spell-turn implementation and legacy test successors were
prepared by the spell worker; no independent visual reviewer is claimed.

The reviewed production hooks now resolve Revivify through actual death-time,
material, consent, inventory and replay owners. A transient paid-spell ledger
enforces one spell-slot cast per turn, including Reaction casts attributed to
the actual active turn. The two Life spell metadata rows use the canonical SRD
schools and class lists; character ownership and subclass access remain filtered
by the backend. See [production hooks](BM28_REVIVIFY_PRODUCTION_HOOKS_REFRESH.md)
and [spell-turn contract and retained failures](BM28_SPELL_SLOT_TURN.md).

Rules: Spellcasting and Revivify, `rules/SRD_CC_v5.2.pdf`; attribution is in
[NOTICE](../../../NOTICE). This preparation retains the established bounded
material/time and measured-range contracts. Quiet measured-scene revival,
cabinet-top Touch, native elapsed effects, Fireball, botanical registration and
earned level-five acceptance remain separate integration work.

The actual normal-source complete command was the isolated checkout's pinned
Python running `scripts/verify.py --browser`. Full-v2 exited0 without timeout or
launcher error in2389.234 seconds. Backend: **4001 passed, three existing skips**
in1907.01 seconds. All source/schema/freeze, text, catalog, image, TypeScript,
zero-warning lint and frontend assertion gates passed, together with all eight
isolated browser regressions. All6899 actual verification inputs were rehashed
unchanged before/after the complete run; no source transform or guard bypass ran.

Retained local evidence under `tmp/root-revivify-runtime-v1/full-v2/`:

- `inputs.json`: `f52341a115d822c7a79b93ad24795ccc61ef3d18998df96fe97ba5b1e24dd93d`.
- `verify.log`: `687a6cc75e5dfafed16cd40dabbb98b7fb092b2fcb43a6e01e24bf8f5b39d095`.
- `result.json`: `585f39dc3699a57df3cc47989ddda1c81f11f0c41823116116e59e1d1494e07c`.

The earlier complete full-v1 remains failed:3996 passes/five failures/three skips.
The reviewed legacy tests retain all existing behavioral assertions, use genuine
later turns for paid repeat casts, and reacquire live Units after atomic refusal
restores. The corrected four-module focus passed101 with zero failures/errors/
skips. These corrections changed no production casting budget or rule.

Root personally inspected five actual UI screenshots at1366,1920/yaw90 and3440
pixels. Refuse and re-offer were unpaid; accepted revival produced1HP/alive/Prone,
spent exactly one third-level slot and the Action, and kept the Bonus Action.
Mass Healing Word showed the paid-turn refusal. An actual End turn/AI/player
boundary then enabled it; its cast spent the remaining third-level slot and
Bonus Action, healing the dying Fighter to11HP. These are isolated seeded
diagnostics, not an earned campaign journey. The retained manual receipt is
`01262dc2540b8b544a0c2f8accf8cf52955b51209b968399c271480c6035fe65`.

After full completion, Root adopted only the exact three evidence-document Git
blobs from pushed producer `79292768c51f2546a903f4dcde7d3e2c71f491a6`;
all other6896 inputs remained exact. Adoption receipt:
`c97405ad1688c0b268bf55bc7930a94ad9cece388a784e03cf3d529a22bff67b`.
This new record, its prompt and learning add no gameplay change. The joined
`codex/blackmarsh-parallel` tree, including Aid, requires its own review and
complete verification after adoption. This checkout's pass does not certify it.

The user explicitly authorized these Blackmarsh pushes and waived GitHub Actions
after exhausting account minutes. Hosted Verify is **waived/disabled**, with no
run URL or green-CI claim. G3–G5 and BM33 remain open.
