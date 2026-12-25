# Rogue, Bard and Cleric C1 implementation

Implement the three named C1 rows from PLAN.md: Thief Fast Hands, Steady Aim,
authored Second-Story Work and languages; Lore's three skills and Cutting Words,
with optional Inspiration spending/recovery; Life Preserve Life allocation and
the existing Cleric feature audit. Preserve the named existing passives and the
user-approved directional Sneak Attack adaptation.

Accepted user decisions: explicit Action/Bonus Action choice; authored locks,
traps and accessible pockets with declared DCs, contents and failure consequences;
equipment remains recoverable after combat. Worn armor cannot be pickpocketed.
Add suitable existing-adventure opportunities and require the new-adventure
workflow to review interactions/traversal, without inventing runtime content.

Read the canonical SRD 5.2 entries, write the ability contract, implement backend
authority and normal player controls, generate four class-feature icons, verify
focused regressions and root checks, and inspect isolated Playwright screenshots.
Follow-up: commit the completed changes, push, and run hosted CI. Inspect the
Verify run for the exact pushed commit and fix any failures before reporting.
