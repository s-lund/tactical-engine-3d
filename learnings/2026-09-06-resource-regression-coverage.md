# Resource regression coverage

The original refill bug and ownership fixes are documented in
`2026-09-06-encounter-resources-and-rest.md` and
`2026-09-06-shared-consumables.md`. Their maintained tests already covered
consumable competition, encounter completion, checkpoint restoration, resource
snapshots, and explicit rest recovery.

The remaining integration gap was a single saved-character API test spanning
spell/feature spending, victory, disk checkpoint restoration, and next-arena
construction. Added
`test_saved_party_spending_survives_completion_reload_and_next_encounter` to
`engine-backend/tests/test_adventure_resources.py`.

It creates disposable fighter/wizard records, spends Mage Armor and Second Wind,
and completes a bounded dog encounter through attack and playback settlement.
It reopens the JSON store, replaces the active adventure with a sandbox session,
then loads the automatically written completion checkpoint. Picking up the pry
bar and opening the sluice through world actions leads to the bandit arena.
Spent slots and feature uses remain spent while action availability resets.

The fixture initially attempted a scripted sluice skill check by replacing
`WorldSession.rng`; its existing Dice object retained the original RNG. Using
the available pry bar instead removes that unrelated randomness and exercises
the normal item/obstacle path without changing engine behavior.

Validation: `cd engine-backend` then `uv run pytest -q`: **329 passed**.
The installed uv cache/runtime required execution outside the filesystem
sandbox. Tests used temporary JSON stores; no live services or player saves
were touched. No player-visible behavior changed, so browser QA is outside
this test-only slice. Enemy HP/placement setup is deliberate and does not
qualify this fixture as a Priority 3 complete UI journey.

Existing rule fixtures reference Spell Descriptions / Classes in
`rules/SRD_CC_v5.2.pdf`; no new mechanics were implemented.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
