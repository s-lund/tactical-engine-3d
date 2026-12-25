# Prompt log: Skeleton chase sandbox

## Intent
Bring in one skeleton on the top edge of the map. On its turn it chases the mage. No attack logic yet.

## Clarifications
1. Refill MP at the beginning of each side's turn (mage and skeleton).
2. Skeleton movement budget matches mage (5; ortho 1.0 / diagonal 1.5).
3. Spawn at `(7, 0)` facing south.
4. Occupied tiles impassable; when adjacent to mage, skeleton ends its turn with no move.
5. Skeleton is AI-only (player cannot select/move it).

## Flow
Player End Turn → enemy turn starts (skeleton MP refill) → chase → player turn starts (mage MP refill).
