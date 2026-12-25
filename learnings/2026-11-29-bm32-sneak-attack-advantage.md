# Sneak Attack uses the completed attack roll

The earned Reserve playthrough exposed a front-facing Longbow hit that rolled
with Advantage from Steady Aim and still rejected Sneak Attack. Both weapon
continuations used the unobserved-attacker flag as their only Advantage input.
The targeting marker used the same narrower check.

The attack resolver already records effective Advantage after cancellation,
including when Steady Aim is consumed or Shield pauses damage. Both weapon
continuations now read the retained attack result. Weapon targeting uses the
same modifier sources for its hit estimate and Sneak Attack marker. The
existing facing trigger and Cunning Strike's before-damage choice are preserved.

The regression runs front-facing attacks through Rogue levels three and five
using Steady Aim and Guiding Bolt. Poisoned cancels Steady Aim and leaves a
single roll without Sneak Attack. On a qualifying level-five hit, choosing
Trip removes one of the three dice before damage and resolves its save after
damage.

Rules source is *Playing the Game → Advantage/Disadvantage* and
*Classes → Rogue → Sneak Attack, Steady Aim and Cunning Strike*,
`rules/SRD_CC_v5.2.pdf`. The [reviewed level-five contract](../docs/adventures/blackmarsh/C5_L5_CONTRACTS.md)
retains the game's facing adaptation. See [NOTICE](../NOTICE).
