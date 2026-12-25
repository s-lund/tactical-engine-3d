# Healing uses the shared target summary

The actual Mass Healing Word preview reused a HUD heading labelled `To hit`.
The backend correctly offered automatic healing targets and no attack roll, but
the heading implied an attack. Rename the shared presentation prefix to
`Targeting`; keep backend attack/save/healing summaries and eligibility intact.
The rebuilt official Playwright preview was personally inspected at four yaws.
Mass Healing Word p148 and Disciple of Life p40 in rules/SRD_CC_v5.2.pdf govern
the new consumer; see repository NOTICE.
