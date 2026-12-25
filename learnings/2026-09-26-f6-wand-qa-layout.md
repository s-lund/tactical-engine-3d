# F6 hosted wand-target QA layout race

Verify run 36216383239 failed the F2 wand check at commit d19da38 after local
verification passed. Its screenshot/snapshot retained active targeting and four
charges, with no cast result. The test projected a target immediately after
closing the abilities panel. That changes the controls inset via ResizeObserver
and the orthographic camera on a later frame; asset readiness does not certify
settled canvas geometry. F3 already guarded the equivalent panel transition.

F2 now waits at most five seconds for three stable bounds samples and agreement
between independently calculated QA zoom and the post-render data-zoom value.
It records both values, requires the click to produce a game/action response,
and retains all charge, bearer and Action/Bonus Action assertions. No retry cast,
resource grant, relaxed assertion or runtime rule change is introduced.

Validation: isolated f2-rewards passed with matching calculated/rendered zoom
22.83 and the original charge/action assertions; its screenshot was opened and
inspected. Root verification passed again (1,140 tests, three platform skips,
frontend and repository checks). Hosted Verify must certify the correction's
exact commit; the task handoff records that run and conclusion.

The second hosted run, 36217219486 on 7eb11a0, passed the corrected wand case and
all root checks but exposed the equivalent timing assumption in W7's first
combat journey. Its helper slept 250 ms, then combined canvas bounds with the
camera's current zoom; the screenshot retained Magic Missile targeting and the
click produced no game/action response. All eight cache journeys had passed.
Extracted the settling check into `qa_canvas.py` for both F2 and W7, explicitly
waited for panel disappearance and replaced W7's fixed sleep. A Playwright
regression verifies a 600 ms delayed zoom update and rejects a permanently stale
zoom. The tests retain one click, normal request/resource assertions and the
independent salvage oracle.

The shared correction passed all four W7 acceptance regressions, all 16 W7 UI
journeys and another root verification. Reward-handoff and reloaded-equipment
screenshots were opened and inspected. These are harness repairs; gameplay,
resources and authored reward outcomes are unchanged.
