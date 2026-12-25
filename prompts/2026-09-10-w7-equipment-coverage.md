# W7 coverage request

User: “plan.md W7 — Remaining equipment/reward coverage: test additional party
compositions and equipment routes.” First plan the implementation order: image
generation needs first, then the hardest/most important parts, then the rest.
Start the plan and clearly state starts and finishes.

Execution scope: audit existing art needs (none); expand existing-contract tests
for roster sizes 1–4, both adventure orders, authored rewards/salvage, equipment
ownership and persistence, capacity/transfer failures and quiet/trap alternatives;
run focused and repository checks. Keep full W7 rules and normal UI acceptance
open. Preserve unrelated working-tree edits.

UI follow-up: "Close W7 by adding the remaining UI acceptance journey coverage
(not backend/API checks)." Use existing seeded flows; cover save/load persistence,
combat-to-reward handoff, normal cache/container collection and multiple party
sizes/adventure orders. Update the plan as each slice finishes. Implement only
acceptance coverage of the accepted W6 contract; preserve the separately listed
unfinished rules and unrelated working-tree changes.

Review follow-up, 14 September: "Please fix these two issues": remove forced and
JavaScript click fallbacks from decision cancellation, require the intended
decision to resolve, and check combat salvage against defeated enemies' declared
equipment independently of the generated loot list. Add negative regressions and
rerun the UI matrix and root verification; preserve unrelated workspace changes.

Publication follow-up: "commit and send it to ci". Commit the W7 acceptance work,
run its regressions and full UI matrix in Verify, push, and inspect the hosted run
for the exact pushed commit.

CI follow-up: Verify run 34869366494 exposed an existing shared-potion test race.
Wait for the actual potion-cast response before checking playback/HP, rerun the
isolated regression, then push the fix and inspect the new commit's complete CI.
