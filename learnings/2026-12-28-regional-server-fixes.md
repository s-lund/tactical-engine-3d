# Regional server fixes: root causes (28 and 29 December 2026)

Base commit: `a987ea6`. The faults were found by playing the Blackmarsh regions in Godot and are listed in
[2026-12-26-godot-regions.md](2026-12-26-godot-regions.md). Rules: `rules/SRD_CC_v5.2.pdf` only.

## Combat rules version 2 (now 3)

These fixes change what a replayed fight does, so `COMBAT_RULES_VERSION` went from 1 to 2
(`engine-backend/combat_rules_version.py`), as [B6](2026-12-26-b6-save-update-survival.md) asks. **A save made in the
middle of a fight under version 1 can no longer go on from that round.** Both clients offer "Load before this fight"
for it. Saves outside fights are not affected. `tests/fixtures/combat_rules_v2/` is the new replay bundle; `v1` stays
to prove the clean refusal.

Version 3 followed on 29 December for the last Castle Intrigue faults ([below](#the-last-three-in-castle-intrigue-29-december-2026)).
It costs the same once more, for saves of every region made under version 2. The bundle is `combat_rules_v3/`.

The replay check in `scripts/verify.py` found this, not the unit tests. Anything that touches a monster's sheet, its
AI or a spell needs that check.

## Crashes and lost progress

1. **Bloodied Swarm of Venomous Snakes.** Three places wrote `attack_die`, a field `Unit` does not have. All three now
   call `_apply_swarm_bloodied_die`, which sets `damage_die`.
2. **Lists in `Unit.spell_modifiers`.** The field is `dict[str, dict]`, but assignment is not validated, so a bare list
   or `True` was only refused when the whole `CampaignRecord` was read back: at settlement, withdrawal or concession.
   Weretiger curse immunity, Horrific Visage immunity and Create Undead now write dicts. Readers still accept the old
   shapes, because an open arena may hold them.
3. **`nixie_sister`.** The encounter table used an id that no stat block has. It is `western_wilds:nixie` now, and
   `tests/test_regional_encounter_sweep.py` starts, wins and reloads every fight of the eight newer regions, so a wrong
   id cannot hide again.
4. **Winning at the Ochre ship (2618) in part 1.** The adapter noted the part before the victory opened part 2. All
   adapters now read it after settlement. Of the 42 fights that can start in part 1, only this one opens part 2.
5. **Vasan field services.** The Vasan snapshot keeps `k3_travel` and `k1_factions` twice. Only the inner copy was
   updated. Both are now written together.

## Fights and conditions

6. **Fallen heroes after a victory.** They now wake at 1 HP in all eleven regions. This is an adaptation and replaces
   the one of 26 December (Stable at 0 HP). Dead heroes stay dead after a victory. After a defeat, withdrawal or
   concession they still come back at 1 HP, as decided on 26 December.
7. **Monsters with a Fighter's feat.** Monsters without a sheet of their own were built on the Fighter's. `_bare_enemy`
   gives them a neutral base. It covers every regional spawn, not only the four regions named in the report.
8. **Promised bonuses.** `sf_silver_edge`, `gw_ash_ward`, `nw_ant_balm` and `ww_viz_alloy_edge` now add 1 to attack
   and damage. The damage is read from the condition when it is rolled, so nothing has to be taken off again.
   Quicklime works only against oozes. The causeway of 1609 has real snare ground now, for both sides, and bog waders
   ignore it. Found on the way: Pyrocantha's AC, Camden's attack bonus and the lent diving gear also stayed on the
   heroes after a fight.
9. **Combat conditions in exploration.** Charm, fear, slow and Innate Sorcery end with the arena. A foe's spell that has
   its own running time and needs no Concentration goes on, and so do curses.
10. **Crystalline Colossus.** A single long wait marks the clock `expired` before the stage is checked. Both `active`
    and `expired` now count.
11. **Order of the log.** Extra damage was logged while the damage was being worked out, before the attack line itself.
    The lines are collected and written after it. **This also explains the report that King Graptar's missed hammer
    blow poisoned Bram:** the poison line belonged to the hit that followed. In a check with 11 misses none did damage.
    The 1d6 from torches, fire-flasks and the Mist-Flask came from another hook (`_block_on_hit`) and was missed at
    first. It has a step of its own now, `_prep_damage_on_hit`, whose lines the attack takes over.
12. **Fire under water.** The log and the animation showed the full damage while half was taken. Both now show what was
    taken.

## Found while checking

- **Hold Person held those who had saved.** `_begin_concentration` marks its targets Paralyzed at once, before anybody
  rolls, and a target that saved kept it. In the live fight at 2618 Tamsin rolled 26 against DC 13 and could not act
  for the rest of it; nothing held her, so nothing ever let her go. With two targets, a later save was undone by the next
  `sync_status`, because the source entry was still there. Both are repaired (Spell Descriptions → Hold Person).
  Tests: `tests/test_hold_person_saves.py`.
- **`managed_conditions` is not proof of a source.** `sync_status` puts a derived Incapacitated into it. The clean-up
  after a fight asks `active_sources` instead.

## Castle Intrigue

The region came to `master` (`c902743`) while this branch was open. It had five of the same faults and a crash of its
own. It is repaired in the same way and is part of the shared tests (`SPEC_ARCS`), which failed on it first.

- **The last two fights stopped the server.** The Vampire Spawn's bite and the Clay Golem's slam called
  `_native_reduce_hp_max` with arguments it does not take, so the first drain ended in an error. Only the fight over
  HTTP showed it. `test_regional_encounter_sweep.py` now lets the foes of all 50 fights act for two rounds; the other
  44 had no such fault.
- The Shadow's Strength drain wrote a number into `spell_modifiers`. A hero who had been drained could not be saved.
- The fallen did not wake after a victory.
- Thil's Vault-Anchor Charm promised +1 to attack and damage and gave only the attack.
- The view listed knowledge that the party had not heard, and `unheard` entries could overwrite what the region knew.
- Varek Vance and his assassin kept their portraits after the raid on their cellar.

## What the player is told

13. **Rumors.** The summaries say what people say, and the truth comes with the evidence. The same texts exist in
    `adventure/k1_factions.py` and had to change there too. A ledger entry that is still `unheard` no longer overwrites
    one the region already knows. Views leave out `unheard` entries.
14. **Portraits.** They follow the outcome: whoever is beaten or gone is not shown. Those with whom the party made peace
    stay. Ostrobard had the same fault and is included. A calmed maelstrom keeps its elemental, because its fight is
    still offered. Ragnar's death, the empty hall and a contested moot with dead claimants have texts of their own.
15. **Small things.** Own names for "Underwater" and "Suffocating", icons for two monster effects, no diving warnings on
    dry land. The Archmage of 1309 prefers a line of lightning that spares his guardian. The browser's Dragon Mountain
    labels use the keys that the server sends. `same_campaign.mjs` then showed the old keys in
    `game-godot/scripts/dragon_mountain.gd` as the only difference, so those three labels were changed too.

## The three that were left open (29 December 2026)

- **Concentration.** The settlement copied each hero alone, and ending a spell reaches other units, so it was left out.
  A Fighter still held a dead foe for the rest of the minute. `_end_arena_concentration` now works on a copy of the whole
  arena and follows the districts: a spell on foes or on an area ends, one on the party goes on without the foes it also
  held (Rules Glossary → Concentration, p. 179, `rules/SRD_CC_v5.2.pdf`). Summon Dragon and Animate Objects name only
  their caster as target, so they are listed by name.
- **Icons.** `frightful_presence`, `horrific_visage`, `stone_golem_slow` and `sprite_charm` had no entry in
  `srd/effects.py`: no icon, no explanation, and "10 rounds" for something that ends after one or two turns. The time
  shown now comes from `target_turn_ends`; that also corrects Trash Lob and the Captain's Charm.
- **Flyers in the browser.** Not `hover_z` was missing but a reader: outside measured scenes the server sends only
  `flight_altitude_feet`, and the browser never looked at it. `map-visualizer/lib/unitLift.ts` does, with Godot's numbers.
  The black dragon of 0214 flies too, so it was never only Dragon Mountain. Shadows used to rise with whoever levitated
  or hovered; now they stay on the ground.

## The last three in Castle Intrigue (29 December 2026)

Base commit: `030cdbc`.

- **The charm and Life Drain.** Slam and bite each asked for the charm themselves, Life Drain did not ask at all.
  `_native_reduce_hp_max` now asks for both wards (`_hp_max_ward`) and writes the one log line, "Vault-Anchor Charm shields
  Tamsin's Hit Point maximum from reduction."; slam and bite have no check of their own any more. Before, a bite against a
  ward said nothing at all, and the slam had a line of its own. Without the charm nothing changes: Specter (p. 324), Wraith
  (p. 340) and Aura of Life (p. 111), `rules/SRD_CC_v5.2.pdf`. Who has both is told of the aura.
- **The lantern's banner.** The setup now says `sunlight_active`. The arena is not told, because there the flag means open
  sun-shutters: it marks every foe as standing in sunlight and logs shutters that this vault does not have. The chip in both
  clients reads "Solar-Prism Sunlight" here and "Sun-Shutter Sunlight" elsewhere.
- **Where the party is after a defeat.** The message changed, not the place. No region moves the party, and from
  Thornbrush Island a move would skip hours at sea without any clock running. The message after a withdrawal, "to regroup in
  Castle Blackmarsh", had the same fault. The Northeast Wilds still name a place after a defeat (the Crimson Hills spur).
- **Druids and the Shadow.** Found while testing the Strength drain: whoever changed shape during the fight got the Strength
  of the wrong body back. `_restore_drained_strength` treats the hero and the Beast apart (Druid → Wild Shape, p. 42).
- **A save that could never be loaded.** While Uncanny Dodge asks, the prompt holds the `Dice`, and
  `canonical_json_value` wrote its default `repr` into the digest, with the memory address. Every load was refused with
  `live_checkpoint_replay_digest_mismatch`, in every region. Such objects now count by the name of their class.
- **Why version 3.** Three fights were saved with the old code and loaded with the new one. The one with neither charm nor
  lantern went on; the other two were refused. An unclear refusal in the middle of a load is worse than a clear one before it.
- **The two repairs of 28 December hold.** Strength drain and the assassin's poison: win, withdrawal and defeat, each after a real
  hit by a foe. Those tests pass on the old code too, so they only guard.
- **Left as it is.** The golem's slam lowers the maximum by a 1d12 of its own instead of the Acid damage taken (p. 271).
  Draining Swipe stops at Strength 1, where the target should die at 0 (p. 320). The assassin's poison ends with the target's
  turn, not at the start of the assassin's next one (p. 257).

## Checked

- `scripts/verify.py`, with `master` at `5ff1c84` merged: passed. 7,909 server tests, 3 skipped; 17 of 17 freezes; both replay bundles; 8 of 8 golden traces.
- Over HTTP on servers of their own, each with its own data folder: 0302, 0415, 0515, 1709, 2201 and 2618 (from part 1),
  each won and then loaded again, and light, healing and a utility spell in Vasan while a clock ran. The heroes had
  raised hit points and attack numbers, so that a script could win; one began at 6 HP, so that somebody would fall.
- The blood-scriptorium of Castle Intrigue in the same way: won in round 23, and in another run left in round 10. Its
  crucible was only played by the tests.
- `game-godot/tests/same_campaign.mjs`: 50 games, 2,979 states, all the same.
- Browser: the ledger and the portrait at 2105 after three different outcomes.
- 29 December, the three that were left open: `scripts/verify.py` passed again (7,915 server tests, 3 skipped; 17 of 17
  freezes; both replay bundles; 8 of 8 golden traces). The six new server tests fail on the old code. Over HTTP in 1306,
  Hold Person and Bane ended when the party withdrew, and Bless went on; the same after loading. In the browser: the
  chimera of 1309 and the black dragon of 0214 in the air, a Guiding Bolt at the chimera, and the four conditions with
  their tooltips, each from a real fight. The levitating figure in the picture got its height from a changed answer.
  `same_campaign.mjs`: 50 games, 3,010 states, all the same.
- 29 December, the last three in Castle Intrigue: `scripts/verify.py` passed (7,953 server tests, 3 skipped; 17 of 17
  freezes; `v1` and `v2` refused cleanly, `v3` replayed). Of the 75 tests in `test_regional_server_fixes.py`, 22 fail on
  `030cdbc`. Over HTTP, each fight on a server and in a data folder of its own: golem, vampire, Specter and Wraith each
  lowered the maximum without the charm and were stopped with it. A drained wizard came back from the autosave after a
  restart of the server, still 7 below his Strength, and had all of it again after a withdrawal and after a defeat. The
  assassin's poison was gone after both. `WAYS=50,51,52,53 same_campaign.mjs`: 594 states, all the same, 25 of them with
  the lantern lit. Browser: `scripts/qa_castle_intrigue_live.py --skip-demos`, 20 pictures, and one of Godot.
- `same_campaign.mjs` in a fresh worktree needs `game-godot/tools/import_art.py` and `--headless --import` first. Without
  the art it reports every picture as a difference.

## Lessons

- A test that ends a fight by setting the foes to 0 HP does not see what a real fight does or leaves behind. The Hold Person
  fault came up only because the fight was played out over HTTP.
- A script that writes or loads campaign saves outside the server has to `import main` first. That import draws one id, so
  without it the ids of a replay are off by one and a good save is refused.
- A new test proves something only after it has failed on the old code. For every fault above at least one did, in a
  scratch checkout of `a987ea6`.
