# Regional server fixes

Fix the open faults of the Blackmarsh regions that were found by playing them in Godot (`learnings/2026-12-26-godot-regions.md`), on a branch from `a987ea6`. Rules: `rules/SRD_CC_v5.2.pdf` only. Leave `game-godot/` alone unless its comparison with the browser shows a difference. Add a regression test for every item. Do not push.

**First: crashes and lost progress**

1. A Bloodied Swarm of Venomous Snakes crashes the fight (`attack_die` is no field of `Unit`).
2. Values that are not dicts in `Unit.spell_modifiers`: Weretiger curse immunity, Horrific Visage immunity, Create Undead.
3. The two nixie fights of the Western Wilds do not start (`nixie_sister`).
4. Winning at the Ochre ship (2618) in part 1 cannot be settled. Check the same order in every other region.
5. Light, healing and utility spells inside Vasan are refused while a Vasan clock runs.

**Then: rules in every region**

6. Wake fallen heroes after a victory. Dead heroes stay dead.
7. No monster has a Fighter's `Savage Attacker` or `second_wind`.
8. Preparations do what their text promises: +1 damage, and bog waders at 1609.
9. Conditions that belong to a fight end with it.
10. The Crystalline Skeleton reaches `complete` after one long wait.
11. Extra damage is logged after its attack.
12. The log shows the damage that Fire really does under water. Golden traces stay as they are.

**Last: what the player sees**

13. Rumors do not give away their own truth, and unheard knowledge stays hidden.
14. Beaten or departed foes have no portrait. Texts after Ragnar's death fit what happened. Huscarls are called Huscarls.
15. Labels and icons of conditions, diving warnings on dry land, the Archmage's lightning, the browser's Dragon Mountain labels.

**Afterwards (29 December)**

16. A hero's Concentration on foes, areas or summoned creatures ends when a regional fight closes. One on the party goes on.
17. Frightful Presence, Horrific Visage, the Stone Golem's Slow and the sprite's charm have an icon, an explanation and their real duration.
18. Flying creatures rise from the ground in the browser as they do in Godot, with their shadow left on their tile.

**Last in Castle Intrigue (29 December, from `030cdbc`)**

19. The Vault-Anchor Charm stops all four drains of maximum Hit Points, checked in one place (`_native_reduce_hp_max`), with one log line each. Aura of Life stays as it is.
20. The Solar-Prism Lantern sets `sunlight_active`, and both clients name it in the banner.
21. The message after conceding fits the place where the party is.
22. Tests for what `d756d6b` repaired: a drained hero is saved and loaded in the middle of a fight, and Strength and the assassin's poison are put right after a win, a withdrawal and a defeat.

**Verify:** targeted suites, full `scripts/verify.py`, fights over HTTP on a server of its own (never port 8000, never `engine-backend/data`), and `node game-godot/tests/same_campaign.mjs` with 0 differences. Write the causes to `learnings/2026-12-28-regional-server-fixes.md`.
