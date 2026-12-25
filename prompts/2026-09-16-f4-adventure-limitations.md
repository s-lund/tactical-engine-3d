# F4 request and accepted decisions

Implement F4 from PLAN.md; validate, commit, push and inspect CI for that commit.

Clarifications: give heroes usable lanterns/torches, allow a torch in an off hand
and as a weapon, describe rooms with no light and offer sources actually available
(including an authored fire). Retain undefined noise/shoulder consequences as
disclosed limitations and remove the unsupported penalty. Defer wider equipment
timing; the existing interface prevents untrained armor.

Implementation uses owned pack contents, source-authored Hallam/tavern objects,
the pinned SRD's item economy/radii, existing game time and persistence, and
backend light projection into the existing visualizer. Do not certify F5 journeys
with seeded tests or change adventure balance/rewards under that label.
