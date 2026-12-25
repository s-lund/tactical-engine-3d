# Recharge belongs to the actual start seam

Printed Recharge is a turn-start roll, not an AI query or save-roll side effect.
Repeated planner/preview calls could otherwise reroll until ready, spend extra
RNG or restore a use already spent this turn. Availability queries therefore
remain pure and only the integrator's actual once-per-turn start seam rolls.
Failed rolls preserve an already ready use; incapacitation does not grant any
Action, remove conditions or cancel recharge itself.

A typed GameSession annotation alone does not enforce that actual runtime seam.
The original held packet checked Unit identity/current turn but could accept an
impostor exposing a units map and RNG. A lazy real GameSession instance check
refuses that exact Spider case before mutation/RNG and avoids circular imports.
Unrelated legacy kinds retain their original no-op without new Game/RNG demands.
The new positive/negative probes preserve those distinct boundaries.

Source: Limited Usage / Recharge X–Y p254 and Giant Spider pp350–351,
`rules/SRD_CC_v5.2.pdf`. Exact trait membership is not installed Web contact,
climbing, AI or general condition immunity; those remain actual shared consumers.
Publication evidence belongs in `BM29A_CREATURE_VERIFICATION.md`.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
