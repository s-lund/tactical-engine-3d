# The Lower Works — adapted manuscript, version 1

BM19 authoring input, 30 September 2026. This is a reviewed adventure design for
the second level beneath Castle Blackmarsh. It is not runtime YAML or a playable
package. Read it with the [scene contracts](UNDERCASTLE_L2_CONTRACTS.md) and the
[canonical English text catalog](../../../content/text/blackmarsh_undercastle_l2.yaml).
Those three files form the generation input for BM21. The
[import expectations](undercastle-l2-expectations.json) are withheld from candidate
generation. Versions and hashes are in [the freeze record](undercastle-l2-freeze.json).
Art needs are in the [asset brief](BM19_ASSET_BRIEF.md).

## Authority and additions

Blackmarsh text and cartography: Robert S. Conley, copyright 2011, Bat in the
Attic Games; supplied Blackmarsh manuscript, licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). This adaptation adds
the second level, its rooms, occupants, trap, containers, documents, the
castellan and all dialogue. The district choice and its grill are recorded in
[BM16](BM16_RECONCILIATION.md) and [BM19](BM19_VERIFICATION.md).

Source references below address the unchanged
[primary RTF extraction](intake/extracted/Blackmarsh_Ver_11.rtf.txt):

| Source evidence | Constraint on this adaptation |
| --- | --- |
| Line 230, locale 0913 | Castle Blackmarsh was the site of Atacyl's experiments and magical researches. Not all of the levels he created have been explored. |
| Lines 228, 232, locale 0913 | The mind-control helmet is only a rumor. Atacyl reappeared as a vampire forty years ago and was destroyed, "supposedly". Nothing here confirms the helmet, or that he survived or returned to these rooms. |
| Lines 235–237, establishment 1 | The elves hold the castle to keep Atacyl's former allies out of the lower levels. They lack the numbers to clear them. |
| Line 274, locale 0918 | Atacyl's undead forces included "skeletons, zombies, wights, and lesser wraiths". This justifies the level's one new creature, the Wight. The Wraith itself (CR 5) is too strong for this level and is not used. |
| Line 294, locale 1214 | Surviving magic-users later raised Atacyl as a vampire. This level may show that he studied the dead. It may not show how he was raised, or by whom. |
| Line 139, rumor 13 | Atacyl raising an army in Jorvik is false. Nothing here may present it as true. |
| [UNDERCASTLE.md](UNDERCASTLE.md) §9 and the BM17 package | The chapel's ward-stone seals the stair down. Level one leaves it intact and not enterable. |

The second level, its rooms, occupants and devices, and the castellan are
original additions. Nothing in the source maps this level. A second blocked
stair at its far end is a future district boundary, not proof that the castle
ends here.

## The party and promise

The intended party is the continuing level-3 quartet from level one's full route
(Fighter, Sorcerer, Cleric and Rogue, about 1,025 XP each; BM15's party is Ada,
Ember, Dawn and Shade). The full route of this level takes that party to level 4
through normal advancement. A party with any living hero below level 3 may
descend after a warning. The campaign continues beyond level four.

The chapter is about what Atacyl kept below his first level: his sworn guard,
his records and his study of the dead. It must not reveal that Atacyl survives,
has returned, or was ever here after his fall. It must not confirm the helmet.
There is no hidden countdown. Every fight can be declined before it starts, and
one fight can be left alone for good. No essential progress depends on one
class, one spell or one successful check.

Balance assumes the party can heal between fights with BM18's exploration
healing (1st-level slots and Potions of Healing only), rest briefly in a
secured room, and walk back to town for a Long Rest. It does not rely on
upcasting, which the engine does not yet support.

## 1. The warden's second commission

This package extends level one's castle gate. After level one's chart commission
is settled with a full or partial report, **and** the party has charted the
chapel, Warden Ilvaren Sael offers a new choice: ask about the sealed stair.
A party that abandoned level one's commission, or never charted the chapel,
gets no offer in this increment.

The ward-stone is the elves' own seal, set when the rangers took the castle (an
original addition consistent with lines 235–237). Having seen that loyalists are
trying to break it, she would rather open it herself, under guard, with the
party going first. The only surviving page of the old plans shows seven chambers
below the seal. Her sentries will break the ward-stone and hold the chapel. She
pays 120 gp for a full chart of all seven rooms, or 40 gp for part of one. Her
rule on Atacyl's writing stands: 40 gp for each piece brought to her.

If any living hero is below level 3 when the party accepts, she adds a warning
first. Accepting sets `fact.bmu2.admitted`, starts the chart commission and opens
the stair behind the chapel altar. The chart objective also reminds the party to
bring her any of Atacyl's writing. Each document's own delivery request appears
only when that document is first picked up, so the journal never names a
document the party has not found. The party may leave undecided and return
later; there is no permanent refusal here.

After admission the chapel shows its broken seal and the elven sentries. Level
one's "unbroken" chapel text is no longer shown once the seal is broken (see
the contracts, Cross-package extensions).

Use `bmu2.choice.ask_seal`, `bmu2.ilvaren.offer`, `bmu2.ilvaren.warning_novice`,
`bmu2.ilvaren.accepted` and `bmu2.chapel.unsealed`.

## 2. The broken stair

`loc.bmu2.descent` turns down behind the chapel altar through the broken seal.
The sentries have hung a hooded lamp at the top, so the stair is dim and can be
charted at once without the party's own light. No rest is allowed here.

Use `bmu2.descent.description`.

## 3. The hall of oaths

`loc.bmu2.hall` is dark. Along both walls, stone tablets carry long lists of
names, each cut by a different hand. Six skeletons stand at the benches beneath
them and four zombies wait by the inner doors: Atacyl's sworn guard, still at
their posts. They do not move unless someone tries to cross the hall. The party
may withdraw or attack (confirmed). This fight is the only way deeper into the
level.

After the fight the hall's inner doors can be barred from this side. From then
on the party may take a **Short Rest** here. No Long Rest is allowed. Charting
needs the fight resolved and the party's own light.

Use `bmu2.hall.guarded`, `bmu2.hall.cleared` and `bmu2.warning.attack_hall`.

## 4. The archive and the dart passage

A short passage runs from the hall to `loc.bmu2.archive`, a dead end. The passage
holds SRD 5.2's **Poisoned Darts** (deadly trap, levels 1–4): a pressure plate
in the floor and dart holes hidden in the carved walls on both sides.

- **Search the passage** (1 minute, repeatable, needs light, from either end):
  every eligible living hero rolls Wisdom (Perception). A 15 or higher finds both
  the dart holes and the plate.
- **Wedge the plate** (after finding it; 1 minute; from either end): uses one
  spike from a carried Iron Spikes bundle. No roll. The trap cannot fire again.
- **Plug the holes** (after finding them; 10 minutes; from either end): the party
  stuffs every hole with cloth and grit. No roll and no item. The trap cannot
  fire again.
- **Cross while armed:** each crossing, in either direction, fires the darts.
  Every living hero makes a DC 13 Dexterity save. On a failure, that hero is struck
  by 1d3 darts and takes 1d6 Poison damage per dart. On a success, no damage.
  After it has fired three times, the trap is empty and inert. A warning is shown
  only once the plate has been found.

Search and both disarms are offered at both ends of the passage because the
archive is a dead end. A party that enters without searching can make the
passage safe from the archive side before it leaves.

The archive is dark. With light, the party sees shelves of rotted books, a
reading stand with one ledger bound in black leather, and a small iron coffer
chained to the wall.

**Ledger.** `item.bmu2.ledger` (2 lb, quest-only, no sale) can be picked up once
visible. Its entries are in the same cipher as the papers from level one, but
some columns are plain numerals. The narration does not assume the party saw
those papers. Picking it up starts the ledger request; delivering it to the
warden settles it.

**Coffer.** Iron, with an ordinary lock (SRD 5.2 Lock). No trap.

- **Pick the lock** (1 minute, repeatable): one hero with Thieves' Tools makes a
  DC 15 Dexterity (Sleight of Hand) check.
- **Force it open** (10 minutes, no roll): any party. The noise is previewed and
  has one consequence: if the cistern's fight is unresolved, its occupants come,
  and that fight starts here in the archive.

Inside: 90 gp and one Potion of Healing.

Charting the archive needs light. It does not require disarming the passage.

Use `bmu2.archive.dark`, `bmu2.archive.lit`, `bmu2.ledger.found`, the `bmu2.darts.*`,
`bmu2.search.*` and `bmu2.coffer.*` messages, and `bmu2.warning.darts_cross` and
`bmu2.warning.force_coffer`.

## 5. The binding room

`loc.bmu2.ring` is a dead end off the hall, and dark. With light, the party sees
a ring of silver set into the floor, scored with small marks. Inside it, three
grey shapes drift without touching the ground. A bundle of leaves lies on the
floor at the ring's center.

The shapes are specters held by the ring. They cannot leave it, and they do not
act while the party stays outside. Stepping into the ring breaks it and starts
the fight (confirmed). The party can also leave them alone. The room can be
charted from the threshold with light, **without fighting**. The attack choice
is not offered in the dark.

Each specter's Life Drain lowers the target's Hit Point maximum by the damage
taken. The reduction lasts until that hero finishes a Long Rest (in town), as
SRD 5.2 states. Short Rests, exploration healing and potions cannot restore it.

**Binding notes.** `item.bmu2.notes` (1 lb, quest-only, no sale) lie inside the
ring. They can be taken only after the specters are destroyed. They are mostly
drawings: a figure laid inside a ring, and the same figure drawn again, standing.
The annotations are in the cipher. Picking them up starts the notes request.

Use `bmu2.ring.dark`, `bmu2.ring.bound`, `bmu2.ring.cleared`, `bmu2.notes.found`
and `bmu2.warning.attack_ring`.

## 6. The cistern

`loc.bmu2.cistern` is dark. A vaulted cistern holds knee-deep black water. Three
ghouls are feeding at the edge of the water, and two zombies stand in it. The
fight starts only when the party attacks (confirmed); the occupants do not follow
the party out. It is the only way on to the castellan's hall.

The water is scenery only; it has no rules effect in the fight or out of it.

Use `bmu2.cistern.guarded`, `bmu2.cistern.cleared` and `bmu2.warning.attack_cistern`.

## 7. The castellan's hall

`loc.bmu2.castellan` is dark. A high-backed chair stands against the far wall.
Castellan Voryn Thale, once the officer of Atacyl's guard and now a wight, rises
from it when the party enters. Two ghouls crouch beside the chair and four
zombies stand along the walls.

On the party's first arrival, and only then, the castellan speaks: he names the
oath he swore and orders them out. He holds the door to the workroom and will
not bargain. The party may withdraw or attack (confirmed). He does not pursue.

The castellan uses SRD 5.2's **Wight** stat block. Its Life Drain lowers the Hit
Point maximum as the specters' does. The SRD also has a Humanoid slain by Life
Drain rise as a Zombie 24 hours later; this is not simulated here (see the
contracts, Encounters).

The castellan believes his oath holds until the Oathbinder releases him. That is
his belief, not a fact about Atacyl. He never says Atacyl lives, has returned or
was ever here after the fall.

Use `bmu2.castellan.guarded`, `bmu2.castellan.cleared`, `bmu2.thale.challenge`
and `bmu2.warning.attack_castellan`.

## 8. The workroom

`loc.bmu2.workroom` is dark and lies behind the castellan's hall. With light, the
party sees a long stone table with channels cut into its top, running down to
a drain. Iron rings are set into its sides. An iron-bound chest stands against
one wall. At the back of the room a second stair leads down, packed full with
rubble from a deliberate collapse of the ceiling above it.

**Chest.** Iron-bound, with an ordinary lock (SRD 5.2 Lock). No trap.

- **Pick the lock** (1 minute, repeatable): one hero with Thieves' Tools makes a
  DC 15 Dexterity (Sleight of Hand) check.
- **Force it open** (10 minutes, no roll): any party. No noise consequence;
  nothing unresolved can hear it.

Inside: 160 gp and two Potions of Healing.

The rubble cannot be cleared in this chapter. It is a future district boundary.
Charting the workroom needs light and the castellan's fight resolved.

Use `bmu2.workroom.dark`, `bmu2.workroom.lit` and the `bmu2.chest.*` messages.

## 9. Report, rest and return

Report options follow the rooms actually charted. With all seven, the party can
file the full report: 120 gp. With one to six, a partial report: 40 gp,
confirmed as final. With none, the party can abandon the commission for nothing,
confirmed. When the workroom was charted, she adds one line about the blocked
stair. Each writing's delivery is independent of the chart and of the other
writing, and can come before or after the report.

When she receives the ledger, she reads only what is not in cipher: numbers of
people brought below, year on year. When she receives the binding notes, she
remarks that he drew the dead standing up. Neither delivery reads the cipher.

After settlement, the level stays open for revisits. Nothing respawns. Resolved
encounters, the disarmed or spent trap, opened containers and collected items
persist. The specters stay bound in their ring until the party attacks them,
before or after settlement.

Rests: Short Rest in the cleared hall of oaths, and still at level one's warded
stair. Long Rest in town at the inn (1 gp) or the temple (free). Only a Long
Rest restores a Hit Point maximum lowered by Life Drain. Travel and entry never
refill resources.

Defeat uses the existing precombat checkpoint recovery and Accept defeat, as on
level one.

Use `bmu2.ilvaren.full`, `bmu2.ilvaren.partial`, `bmu2.ilvaren.abandoned`,
`bmu2.ilvaren.rubble`, `bmu2.ilvaren.ledger`, `bmu2.ilvaren.notes`,
`bmu2.ilvaren.repeat`, the `bmu2.ending.*` texts and the report labels.

## Pacing and review boundary

Four fights: the required hall guard (below Low for a level-3 party), the
cistern (Low), the optional binding room (Low, with lasting Hit Point maximum
loss), and the castellan (between Moderate and High). One SRD trap, deadly for
levels 1–4, clued only by search, disarmable in two ways from either end, and
exhausted after three firings. Two locked containers without traps, one with a
noise consequence. Two documents for the warden. A full route with both writings
takes the intended quartet from 1,025 to 2,775 XP each (level 4). Exact totals are
in the contracts.

This is a paper review. Real resource pressure, combat difficulty, HUD fit and
save/restart behaviour still require BM20–BM23. There is no time limit, so the
party can return to town between fights. The level's pressure comes from each
fight, the dart passage and the Hit Point maximum loss that only a Long Rest
removes.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
