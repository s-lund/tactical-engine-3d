# Side-turn assumptions exposed by Initiative

E1 replaces normal combat ownership with one active ID. Previously the side switch reset every allied Reaction and planned all enemies before any playback settled. Retaining those hooks would allow resource refreshes on another hero's turn and stale AI plans. The individual scheduler plans one enemy, settles its playback, runs end hooks, then advances.

The same side assumption affected Hold Person saves, Sleep's allied-target delay, source-owned Color Spray/Guiding Bolt expiry, combat equipment switching and adventure elapsed time. These now use actor/source/target identity or round boundaries. Resource integration tests had to reach a hero through End Turn/settlement instead of selecting a different hero immediately; their persistence assertions were preserved.

Visual inspection at 1280×720 found the first Initiative strip obscured the title/Menu area. Rendering it inside the combat HUD and scrolling the current entry into view keeps both controls and the active turn readable.

Rules reviewed: The Order of Combat, Reactions, Rules Glossary conditions, and relevant Spell Descriptions in `rules/SRD_CC_v5.2.pdf`. Attribution/license: root `NOTICE`.
