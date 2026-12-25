# Reliability faults exposed by saved-party journeys

## Damaged save listing

One `RecordUnavailable` escaped `list_saves()` and prevented every healthy checkpoint from appearing. Catch record validation failures per file, expose `unavailable_reason`, and keep the file untouched. Do not swallow filesystem errors or invalid transaction journals. The load screen renders unavailable records without a load control and with recovery guidance.

## Save followed immediately by travel

The browser transport captured `If-Match` before a mutation waited in the queue. An earlier Save advanced the revision, so the queued travel arrived stale. Bind the revision at dispatch within the same incarnation. Keep the original incarnation across a restart and keep retry headers identical. A delayed-save browser check reproduced the overlap and returned 200 after the fix.

## Hollowbeck completion before payment

The generic objective checker set `quest_rewarded` after Vale's defeat and prisoner return. Bettan's settlement guard then treated the unpaid quest as paid. Keep automatic completion/reward handling for Mill; Hollowbeck marks reward completion in its explicit settlement. The regression covers return, checkpoint reload, 150 gp payment for four rescued prisoners after combat, and duplicate rejection. Existing ambiguous rewarded saves are not silently rewritten; use a checkpoint from before the premature completion.

## Treatment left a stale downed marker

Ilve's authored treatment restored the world HP bag but left `downed` in the durable unit. Exploration portraits derive downed from HP, hiding the inconsistency until a checkpoint reload or new arena. Resource reconciliation now removes only the stale `downed` marker when authoritative HP is positive. Other conditions and spent slots remain intact. Tests cover treatment, old checkpoints and the next arena.

These are persistence, transport and authored-story fixes, not new combat rules. See `docs/reliability-work.md` for bounded acceptance evidence and remaining gaps.

## Cross-party level notice

The level-up notification lived above the play screen and survived menu/load/new-party transitions. A solo level-one Wizard therefore displayed a previous party's level-two notice. Clear it on entering play and returning to the menu. The repeated solo-failure screenshot shows the corrected presentation.
