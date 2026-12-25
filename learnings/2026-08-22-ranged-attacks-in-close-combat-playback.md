# Ranged attacks in close combat playback

The combat playback and combat-log contracts keep the effective d20 face and
add a boolean `disadvantage` field. They do not expose both rolled faces.

This matches `Playing the Game → D20 Tests` and
`Playing the Game → Advantage/Disadvantage` in
`rules/SRD_CC_v5.2.pdf`: Disadvantage rolls two d20s but resolves the lower
one, and the selected face is the one used for modifiers, natural 1, natural
20, and critical-hit handling. Keeping the existing `d20` and `d20_total`
fields avoids breaking visualizer and external-client consumers while the
boolean makes the modifier visible to clients and logs.

The hit-chance estimate enumerates the same two-d20 outcomes. The close-combat
modifier is backend-owned: current ranged attacks use it when a living,
non-surrendered hostile occupies an adjacent Chebyshev square. The sandbox has
no visibility conditions, so eligible hostiles count as able to see the
attacker.
