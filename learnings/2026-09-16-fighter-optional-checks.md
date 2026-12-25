# Fighter optional checks and restricted actions

Source: Fighter / Tactical Mind / Action Surge / Champion,
`rules/SRD_CC_v5.2.pdf`; attribution in `NOTICE`.

Authored ability checks had synchronous consumers: failure could advance time,
change flags or spend an Action before the player could choose Tactical Mind.
The check runner now copies pre-action state and RNG, suspends on an eligible
failed check, and re-evaluates that same action with recorded Use/Skip answers.
Only resolved consequences commit. Multiple checks retain ordered signatures;
stale decisions and changed checks reject without spending. World rollback
preserves the arena object's identity shared with Runtime. Arena reset clears
suspended checks. Pending choices are live-session state, never disk saves.

Action Surge consumed the ordinary Action first even for non-Magic actions,
which wrongly prevented a later Magic action. Prefer the restricted extra
action for non-Magic intents, including the existing weapon-switch adaptation.
The HUD previously showed only the spent ordinary Action; it now also paints
the backend's extra-action flag. No frontend resource accounting was added.

Verification and normal-progression evidence: `docs/c1-fighter.md`.
