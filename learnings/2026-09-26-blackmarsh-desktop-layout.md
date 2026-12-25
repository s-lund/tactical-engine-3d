# Blackmarsh must be composed for a PC screen

The player's wide-monitor screenshot exposed an acceptance gap in BM08. A
centered `max-w-7xl` page, vertically stacked management sections and an
uncapped portrait map wasted screen width and forced scrolling. The earlier
390px overflow check proved a fallback, not suitability for desktop play.

Campaign exploration now uses the viewport: party rail, flexible scene and a
bounded actions/map column. Text, resources and long action lists scroll inside
their panes. Commissions, supplies/rest and equipment open in native dialogs;
equipment selects one hero with side-by-side weapon sets. Dialogs return keyboard
focus to their opener. The shared expanded map fits its original aspect ratio
inside the viewport, keeping marker coordinates aligned. Existing adventures
retain their default inline map layout.

For future PC presentation acceptance, inspect 1280x720 or 1366x768 first, then
1920x1080 and a wide monitor. Check the whole composition, ordinary actions,
long dialogue, maps and management overlays. A narrow fallback is supplemental.
Do not infer visual quality from DOM overflow measurements alone.

This is presentation work only: the backend still owns destinations, action
permissions, equipment options, resource spending and campaign progress.
