# Accepted equipment and adventure reward request

Implement body slots, two quick weapon sets, carrying capacity, meaningful adventure
reward distribution and mandatory checks for new adventures. Update overlapping PLAN
entries. Enemies drop actual worn/held gear; party adaptation chiefly affects stashes,
respects regional plausibility and weapon specialization, and avoids tiny loot spam.
Add traps/disarming, locks/picking/noisy weapon forcing, and Perception-gated caches.

Accepted answers: head/neck/cloak/armor/hands/belt/boots/two rings, two main/off-hand
sets; two-handed occupancy. Group optional encounter salvage. Auto-distribute by free
capacity. Roll Perception for living members on entry; persist failure until a meaningful
authored change. Preview trap and noise consequences before commitment.

Verification uses disposable data and backend 8041; browser requests to the existing
frontend are routed to that isolated backend, preserving the player's live session.
