# Bounded combat panels and complete target reset

The old action list grew by wrapping every spell and feature. A bounded scrolling panel fixes list growth, but a normal flex column still lets a tall status block push its bottom controls outside a short viewport. Anchor controls at the bottom, measure their height, and bound the status/sidebar independently. Reserve the portrait column. Reducing the canvas height also requires proportionally scaling displayed zoom; preserve the user's zoom separately so closing the panel restores it. Keep world tile positions and picking unchanged.

Weapon switching previously assigned `armed_action_id = None` directly, leaving selected targets, area aim and chosen slot behind. Reuse `GameSession._disarm()` for the complete reset. Equipment guards now return one specific unavailable reason used by both the boolean permission and the UI. No timing rules were changed.

Catalog `kind=cantrip` also describes follow-up attacks such as Flame Blade Attack. Use the existing spell-list metadata to determine which actions belong in spell-level filters; follow-up actions belong in Abilities. Resolution groups stay compatible.

Keep per-hero presentation preferences above the conditional selected-hero panel: otherwise enemy turns unmount it and lose memory. Browser tests must wait for backend acknowledgments before testing the next key; an enabled-looking previous render is not proof that an arm/cancel request has settled. Off-turn portrait clicks inspect under individual Initiative, so unrestricted selection checks belong to an explicit side-turn fixture.

Category/filter controls also wait while the parent action/selection update is pending. Otherwise a local panel change can land on the outgoing render and disappear when selection commits. The status-spell browser regression exposed this; wait for the selected portrait and use the same pending guard as other combat controls.
