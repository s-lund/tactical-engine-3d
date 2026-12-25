# Earned level five in the Botanical Dwellings preview

Ordinary visualizer controls were used on a disposable copy of the preserved
BM23 earned level-four expedition. The authored district used its four-package
development registration. The 21 November replay used the combined runtime
at `cc0b563afef0987ade737e6f0484259f9a62d746`, with the approved
[authored source](imports/botanical-authored-v1/REVIEW.md) and
[presentation companion](BM31_BOTANICAL_DEVELOPMENT_PREVIEW.md).

## Core route and progression

Shade resolved the Herbarium without combat after loading the separately named
locked-cabinet checkpoint through the normal menu. The party charted the room,
surveyed the dry eastern circuit, answered both sets of guardians peacefully,
charting each site, and learned the research method before surrendering the
ledger. The Cistern recording advanced by exactly 100 rounds, reduced the
carried torch from 139 to 39 rounds of fuel, and made the actual written record
available. Both browser attempts timed out before the action became visible.
The next ordinary resume showed the single committed revision and allowed the
record to be taken.

The Court feed vents, drain shutter and frame release completed in order. At
the castle gate, the full survey, ledger, sample record and containment report
settled separately. The eight core rewards yielded 15,000 party XP and 360 gp.
The four existing heroes moved from 2,775 to 6,525 XP each. The party purse
read 859 gp. The same four characters separately confirmed level five as
Champion, Draconic, Life and Thief. Ember added Fireball and Fog Cloud while
retaining her seven earlier prepared spells and both earlier Metamagic choices.

## Named checkpoints and Annex

| Name | Save ID | Revision / clock | Retained result |
| --- | --- | --- | --- |
| BM32 earned level 5 | `383a0b08-1a46-46d5-8247-d2beeb092b29` | 1087 / 111397 | Full core, four confirmed levels, Annex unavailable, Ember and Dawn each with two third-level slots. |
| BM32 Reserve arrival | `516abb76-5b96-4e4f-8136-d12a2c2c6d98` | 1093 / 113477 | Ilvaren offered the commission after a fresh conversation. Accepting it exposed the reserve route. Arrival preserved the core rewards and all four builds. |

After a separate backend process restart on 22 November, the normal Load Game
menu loaded **BM32 Reserve arrival** into a fresh expedition. The response
retained revision 1093, clock 113477, 859 gp, all four confirmed level-five
builds at 6,525 XP and both third-level slots each for Ember and Dawn. The
unresolved reserve encounter was available again. The source named save
remains available for the combined Fireball and flight replay.

The inspected images include the Glasshouse, lit Cistern, Court and reserve
scenes, the 1920 × 1080 earned-level-five scene, and the reserve formation at
four 1366 × 768 camera yaws. At the narrow viewport, the corners of the
21 × 21 combat grid can extend under the top or bottom edge of the view.

### Peaceful Reserve branch

The restarted preview at `196727578bca6ec61d8a39bc0a55ce93700ad0f8` let the
same earned party agree to work from the reserve stones, inspect the outlet,
and reset the shutter. Returning via the eastern circuit and raised apron to
the castle gate opened the report in Ilvaren's conversation. The branch
autosaved at revision 1102, clock 115697. The reserve encounter recorded
`peaceful` and the commission recorded `resolved`. Each hero reached 6,750 XP
and kept full hit points. The separate report added 40 gp, taking the purse
from 859 to 899 gp. The report control disappeared after use. The 3440 × 1440
arrival and the 1920 × 1080 reset and report were inspected in Playwright.
The preserved input files and the original campaign and manual-save rows
matched their recorded bytes.

The same preview loaded both original BM08 saves through the regular menu.
The Mill returned to the Grain Store with its cleared map marker, the Sluice
Gate exit, and the Iron Pry Bar pickup. Hollowbeck returned to Hollowbeck
Street with the Adit disabled and undisclosed. Both loads returned HTTP 200
and their scenes and controls were inspected at 1920 × 1080. This covers the
legacy load and projection path. Affected legacy combat, rest, and recovery
checks are still open.

### Combat Reserve branch

In the initial reserve battle, normal Alert swaps brought Ember to the first turn.
She cast Fly on herself and actually spent one third-level slot. The backend
projected Concentration for 100 rounds and offered a 10-foot destination.
The browser submitted the actual destination `(8, 9, 10 ft)` and timed out
while the engine repeatedly checked flight-path discovery. Fireball appeared in
her spell list with two slots before the Fly cast but was incorrectly disabled
in the flat reserve arena by a measured-scene ownership check.

On 23 November the restarted preview loaded the same named arrival at revision
1093. The Fireball, ground and flight reaction, and flight discovery fixes were
tested together. Normal formation and Alert choices brought Ember to the first
turn. Fireball at `(3, 3)` previewed one guardian. After confirming and declining
Empowered Spell, it spent one third-level slot and dealt 68 Fire damage on the
western guardian's failed Dexterity save, dropping it from 59 hit points to zero.
The eastern guardian completed its turn. In round two Ember spent her remaining
third-level slot on Fly and moved to `(8, 9, 10 ft)`. The movement and playback
settlement returned HTTP 200 in 32.559 and 16.126 seconds, respectively. The HUD
showed `Flying at 10 ft`, 5 feet of movement remaining, and 100 rounds of Fly.
The 1920 × 1080 Fireball area, Fly target, destination, and settled altitude
were inspected in Playwright. All 29 focused checks on the combined source passed.

Ember used Shield to turn the eastern guardian's first hit into a miss while
airborne. Dawn's Guiding Bolt, Shade's Longbow and Ember's Fire Bolt left the
guardian at four hit points. Its next Slam hit Ember for 12. Dawn's Sacred
Flame brought the last guardian down on round three. The subsequent settlement
returned HTTP 400 with `scene_position_airborne_current_source_frame_required`
while Ember was still at 10 feet. The Reserve's exploration scene has no
measured frame. The encounter payout and combat-route report are still open.
The last accepted revision was 1135. The original named arrival and the
42 accepted ordinary player and playback intents were preserved separately.

On 28 November the combined runtime at `0d22bdf91be1db9ddbca69bde4d6732aa6b749cb`
loaded the same named arrival. Ordinary player controls reproduced the fight,
including both third-level slot spends and both guardian defeats. The last
attack settled at revision 1136 with Ember still at 10 feet and the combat map
still open. The combat log displayed a landing instruction once. In round
four, Ember chose 0 feet and selected **Land here** at `(8, 9)`.

Movement playback returned to exploration at revision 1141. The autosave
stored the combat outcome and the scene reward of 900 party XP as one receipt.
All four heroes reached 6,750 XP. Ember was on the ground with 30/42 HP, no
third-level slots and 98 rounds of Fly remaining. The same branch inspected
and reset the outlet, walked back to the castle gate and reported to Ilvaren.
The separate report added 40 gp. At revision 1149 and clock 115681 the
autosave recorded the commission as resolved, 899 gp, both reward receipts
and the original combat outcome. The report control disappeared. The
landing, Reserve aftermath and Ilvaren report screenshots were inspected at
1920 × 1080. All 12 original campaign rows, four original named saves and
16 retained input files matched their preserved bytes.

The normal menu saved **BM32 Reserve combat reported**
(`4934ee9c-1bca-4120-b50a-d38d18f965b4`). After a true backend restart the
normal Load Game menu opened it in a separate expedition. The saved revision,
clock, gold, two reward receipts, encounter and commission states, and all
four sets of HP and spell slots matched the report autosave. The loaded
castle gate and unavailable report control were inspected at 1920 × 1080.

The focused campaign regression exercised the approved landing before this
earned replay with a diagnostic terminal opponent.

### Interrupted combat recovery

A separate ordinary load of **BM32 Reserve arrival** started the guardian
fight and kept both guardians alive. Ember spent a first-level Shield slot.
After the browser driver timed out, the Load Game menu offered **Restore
precombat checkpoint** on the exact interrupted expedition at revision 1185.
The normal control returned to the unresolved Reserve at revision 1186.
A read-only comparison found the complete saved state and RNG equal to the
named arrival after accounting for the new expedition identity and revision.
The four heroes had 6,525 XP each and their original HP, gear and slots.
The purse was 859 gp and the clock was 113477. No Reserve reward, salvage
or completed report was recorded. The restored scene and available encounter
control were inspected at 1366 × 768.

### Terminal defeat and recovery

A second ordinary load of **BM32 Reserve arrival** reached four actual
deaths. Deliberate friendly fire with Fireball and Acid Splash led to three
deaths while leaving both guardians alive. The eastern guardian downed
Ember, and her death saves resolved through **End Turn**. The game offered
**Accept defeat** during the all-down stage. The run saved that stage as
**BM32 Reserve all down** and continued to terminal defeat.

At revision 1177 and clock 113493, the autosave marked all four heroes dead
and retained Ember's spent spell slots. All heroes remained at 6,525 XP
and the purse remained 859 gp. The encounter stayed unresolved, the
commission stayed active, and no Reserve reward, salvage, or report appeared.
The only scene action was **Restore precombat checkpoint**. Using it restored
exploration at revision 1178. The full saved state and RNG matched the named
arrival except for the fork identity and updated revision. The terminal,
all-down and recovered views were inspected at 1366 × 768.

### Accept defeat

A third ordinary load of **BM32 Reserve arrival** confirmed the concession
separately. Ember spent both third-level slots on friendly fire and died.
Ada stayed down after the second Fireball. The guardians downed Dawn and
Shade, leaving all four at zero hit points in round five.
**Cancel** dismissed the concession confirmation
and kept combat at revision 1136. Reopening **Accept defeat** and choosing
**Confirm** restored the precombat expedition at revision 1137.

The restored campaign matched the named arrival's saved state and RNG.
It retained 859 gp, 6,525 XP per hero, original HP, equipment, spell slots
and clock 113477. The Reserve remained unresolved and recorded no new
reward, salvage or report. The confirmation and restored scene were
inspected at 1366 × 768. A preservation audit matched the 12 original
campaign rows, four original named saves and 16 retained input files.

All three loss checks used the same runtime as the earned Reserve victory.
Three existing focused regressions passed locally, covering terminal defeat
recovery, checkpoint preservation of earlier drains, and recovery after a
genuine campaign restart.

See the [remaining level-five checks](BM32_C5_FEATURE_CHECKS.md) and the
[affected legacy play and restart evidence](BM32_LEGACY_CHECKS.md).
Final integration verification remains open. Five-run source-only
acceptance and I1–I4 remain deferred under the approved authored route.

## Hosted verification

The original hosted jobs for
[integrated battle visibility](https://github.com/s-lund/tactical-engine/actions/runs/45046264410),
[flight discovery](https://github.com/s-lund/tactical-engine/actions/runs/45045929173),
[departure sight](https://github.com/s-lund/tactical-engine/actions/runs/45047919413),
and [flat Fireball](https://github.com/s-lund/tactical-engine/actions/runs/45048294930)
hit the 45-minute limit during backend pytest. The three worker patches passed
their local suites, including 71 existing Fireball tests and 123 departure
sight and movement tests. The combined runtime passed 29 focused cases.

The replacement workflow partitions the default backend collection by test
file into eight jobs. The required `verify` job depends on those shards and
the existing static and browser checks. The original full local verification
remains the default command.

The first [complete sharded run](https://github.com/s-lund/tactical-engine/actions/runs/45117754419)
passed static and browser checks and finished backend collection with 4,883
passing and 17 failing tests. The combined development candidate aligns the
affected fixtures with current runtime and repairs the independent Web area
ID forwarding used by measured fire effects. Its focused regression run passed
29 cases, and the separate combined fixture check passed seven. Local static
verification also passed. See the combined runtime's
[exact hosted run](https://github.com/s-lund/tactical-engine/actions/runs/46138157900).
