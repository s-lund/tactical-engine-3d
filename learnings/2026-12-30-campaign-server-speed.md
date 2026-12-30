# Campaign server speed

**A limit that the data outgrew.** `_actual_frame_observation` guards its frame with compiled identity checks. The allowance was 20,000 nodes. With the botanical district the composed Program reached 23,509, so the guard was refused 18 times in a room-map step. Nothing failed: the code took its slow, equally correct path. The refusal also dropped the good guard from the shared cache, so the next caller compiled it again. A [test](../engine-backend/tests/test_campaign_program_identity.py) now fails before the Program passes half of the new allowance.

**Work that was thrown away.** A regional fight built a complete checkpoint for every action and offered it to a store that refuses it while autosave is off, which is the default. District fights already asked first. A district fight also built the player's view twice: once to validate it before the commit, once for the reply.

**Copying.** Each action works on a private copy of the fight. `copy.deepcopy` spends most of its time on one function call per number or string. [`fast_copy.py`](../engine-backend/fast_copy.py) handles those inline and keeps the memo, so aliases inside a fight stay aliases. Classes with copy or pickle rules of their own still go to the standard library.

**Measuring.** Timings on a machine in use drift by half within minutes. The first comparison showed no gain from the guard fix because the later run was slowed by other programs. Alternating old and new code in one sitting showed it at once. Two district runs also differed until the heroes got fixed ids, because random ids changed the order of targets.
