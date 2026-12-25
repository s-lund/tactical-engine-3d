# Beneath Blackmarsh Castle — adapted manuscript, version 1

BM10 authoring input, 27 September 2026. This is a reviewed adventure design,
not runtime YAML or a playable package. Read it with the
[scene contracts](UNDERCASTLE_CONTRACTS.md) and the
[canonical English text catalog](../../../content/text/blackmarsh_undercastle.yaml).
Those three files form the generation input. The
[import expectations](undercastle-expectations.json) are withheld from candidate
generation. Versions and hashes are in [the freeze record](undercastle-freeze.json).

## Authority and additions

Blackmarsh text and cartography: Robert S. Conley, copyright 2011, Bat in the
Attic Games; supplied Blackmarsh manuscript, licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). This adaptation adds
the warden, the commission, the undercastle's first level, its occupants, traps,
the Dax Brothers shopkeeper and all dialogue. Full evidence is in
[SOURCE_REVIEW.md](SOURCE_REVIEW.md); the district choice is recorded in
[BM09](BM09_RECONCILIATION.md).

Source references below address the unchanged
[primary RTF extraction](intake/extracted/Blackmarsh_Ver_11.rtf.txt):

| Source evidence | Constraint on this adaptation |
| --- | --- |
| Lines 235–237, establishment 1 | The Greywood elves hold the castle alone, to keep Atacyl's former allies out of the lower levels. They lack the numbers to clear them. They admit parties recommended by the Rangers or the Temple of Thor, and arranged healing at good rates with that temple. |
| Lines 220–233, locale 0913 | The castle hosted Atacyl's experiments; not all of his levels have been explored. He was destroyed, supposedly, forty years ago. |
| Lines 241–243, establishment 3 | The Temple of Thor sends new parties to the elves to explore the castle, and once cleared the town of magical traps, devices and creatures. |
| Lines 253–255, establishment 7 | Dax Brothers Outfitters: prices 20% above normal; quality gear gives a small bonus to rolls involving its use. Run today by many cousins. |
| Line 139, rumor 13 | Atacyl raising an army in Jorvik is false. Nothing here may present it as true. |
| [OPENING.md](OPENING.md), authority table | Finishing the survey does not open the dungeon by itself. |

The undercastle's first level, its rooms, occupants and devices are original
additions. The town map is not a dungeon plan. A sealed stair to deeper levels
is a future district boundary, not proof that the rest of the complex is empty.
The Rangers' recommendation route is a source fact but is not playable in this
increment; dialogue does not direct players toward it.

## The party and promise

The intended party is the level-2 quartet from a full lighthouse survey (Fighter,
Sorcerer, Cleric, Rogue; about 350 XP each). Any party holding the temple's
recommendation may enter, including level-1 heroes from a partial report; the
warden warns them it will be hard. This chapter can earn level 3 for the
intended quartet. The campaign continues beyond level four.

The chapter is about finding out what Atacyl left behind, and who is trying to
reach it. It must not reveal that Atacyl survives or has returned. There is no
hidden countdown. Every fight can be declined before it starts. No essential
progress depends on one class, one spell or one successful check.

## 1. Recommendation (Temple of Thor)

This package extends the opening's temple. After the survey settles as full or
partial, Mara Venn offers a new choice: ask about further work. She writes the
party a recommendation to the castle's warden. This sets the campaign fact
`fact.bm.temple_recommendation` and adds the readable
`document.bmu.recommendation`. The letter is knowledge, not an inventory item;
it cannot be lost, sold or transferred.

If the survey was refused or abandoned, Mara declines: the temple recommends only
parties whose work it has seen. There is no other route in this increment.

Once the party has been admitted to the castle, Mara also sells Potions of
Healing at the elves' arranged rate (40 gp, below the SRD 50 gp). This is a
temple service owned by this package, not a general shop.

Use `bmu.mara.recommendation`, `bmu.mara.no_recommendation`, `bmu.mara.potions`
and `bmu.document.recommendation`.

## 2. Dax Brothers Outfitters

`loc.bmu.dax` is a new town location reached from the harbor. Wenna Dax, one of
the many cousins who run the shop, sells a short list of equipment at 20% above
SRD prices, rounded up to whole gold. Every weapon and tool she sells is
**Dax-quality**: +1 to attack rolls with that weapon, or to ability checks made
with that tool. The bonus is non-magical. Armor, shields and gear get no bonus,
because no roll "involves their use". This bonus is an original mechanic beyond
SRD 5.2, recorded as a declared adaptation.

Wenna also buys the party's mundane equipment at half its SRD cost, rounded
down to whole gold, whatever it cost the party. She does not buy quest items,
the recommendation, Atacyl's papers or anything worth less than 1 gp. Equipped
items must be removed first. Exact stock and prices are in the contracts.

Use `bmu.dax.description`, `bmu.wenna.welcome`, `bmu.wenna.quality` and
`bmu.wenna.buyback`.

## 3. The castle gate

`loc.bmu.gate` is a new town location reached from the harbor. Warden Ilvaren
Sael, a Greywood elf, keeps the inner gate. Without the recommendation she
refuses entry politely and plainly. With it, she offers the commission: chart
the first level beneath the east wing and report what still moves there. She
pays 60 gp for a full chart of all six rooms, or 20 gp for part of one.

She also sets one rule: anything of Atacyl's writing found below is to be
brought to her. This starts the separate papers request, which pays 25 gp on
delivery. It is part of admission and cannot be declined, but nothing forces
delivery.

If any living hero is below level 2 when the party accepts, she adds a warning
first. Accepting sets `fact.bmu.admitted` and opens the stair. The party may leave
undecided and return later; there is no permanent refusal here.

Use `bmu.gate.description`, `bmu.ilvaren.no_letter`, `bmu.ilvaren.offer`,
`bmu.ilvaren.warning_novice` and `bmu.ilvaren.accepted`.

## 4. The warded stair

`loc.bmu.stair` descends from the castle's east wing. Elven lamps keep it dimly
lit, and sentries at the top keep watch. A Short Rest is allowed here; a Long
Rest is not. The party can chart the stair at once.

Use `bmu.stair.description`.

## 5. The ossuary hall

`loc.bmu.ossuary` is dark. The lamplight from the stair reaches the first rows
of niches, and the undead standing between them: four skeletons and two zombies,
Atacyl's guards still keeping the far doors. They do not move unless someone
tries to cross the hall. The party may withdraw or attack (confirmed). This
fight is the only way deeper into the level.

After the fight, the hall is open. Charting it needs the party's own light. The
undead do not return.

Use `bmu.ossuary.guarded`, `bmu.ossuary.cleared` and `bmu.warning.attack_ossuary`.

## 6. The gallery and the fire-casting statue

`loc.bmu.gallery` is dark. With light, the party sees a robed stone figure
beside the passage to the study, and old scorch marks on the floor in front of
it. That visible clue invites a search. The statue is SRD 5.2's **Fire-Casting
Statue** (deadly trap, levels 1–4), and the pressure plate lies in the passage
to the study.

- **Search** (1 minute, repeatable, needs light): every eligible living hero
  rolls Wisdom (Perception). A 10 or higher finds the glyph on the statue; a
  15 or higher also finds the pressure plate.
- **Deface the glyph** (after finding it; 1 minute): any hero carrying a
  slashing or piercing weapon, or Thieves' Tools, disarms the trap. No roll.
- **Wedge the plate** (after finding it; 1 minute): uses one spike from a
  carried Iron Spikes bundle. No roll. The trap cannot trigger again.
- **Cross while armed:** each crossing, in either direction, fires the statue.
  Every living hero makes a DC 15 Dexterity save, taking 2d10 Fire damage on a
  failure or half on a success. No warning is shown unless the plate has been
  found.

Charting the gallery needs light and does not require disarming. Detect Magic
and the Arcana study from the SRD entry are not implemented here and are not
required.

Use `bmu.gallery.dark`, `bmu.gallery.lit` and the `bmu.statue.*` and
`bmu.search.*` messages.

## 7. Atacyl's study

`loc.bmu.study` is dark. With light, the party finds a writing desk holding a
bundle of papers in a private cipher, and an iron strongbox with a lock.

**Papers.** `item.bmu.papers` (2 lb, quest-only, no sale) can be picked up once
visible. They cannot be read; the cipher is part of what the warden wants.
Delivering them to the warden settles the papers request.

**Strongbox.** Iron, locked, with SRD 5.2's **Poisoned Needle** (nuisance trap,
levels 1–4) in the lock.

- **Search the box** (1 minute, repeatable): every eligible living hero rolls
  Wisdom (Perception) against DC 15. Success reveals the needle.
- **Disarm the needle** (after finding it; 1 minute): one hero with Thieves'
  Tools makes a DC 15 Dexterity (Sleight of Hand) check. Failure triggers the
  needle on that hero.
- **Pick the lock** (1 minute, repeatable): one hero with Thieves' Tools makes a
  DC 15 Dexterity (Sleight of Hand) check. If the needle is still armed, picking
  triggers it on that hero first, whether or not the check succeeds.
- **Force it open** (10 minutes, no roll): any party. The needle does not
  trigger, but the noise is previewed and has one consequence: if the holding
  pens' fight is unresolved, the ghouls come, and that fight starts here.
- **Needle:** Constitution save DC 11; 1d10 Poison damage and the Poisoned
  condition for 1 hour on a failure, half damage only on a success. After it
  triggers once, it is inert.

Inside: 40 gp and one Potion of Healing.

Use `bmu.study.dark`, `bmu.study.lit`, `bmu.papers.found`, `bmu.box.*` and
`bmu.warning.force_box`.

## 8. The holding pens

`loc.bmu.pens` held the subjects of Atacyl's experiments. Two ghouls still
feed among the broken cages. Entering shows them; they do not follow the party
out. The party may withdraw or attack (confirmed). Charting needs the fight to
be resolved and the party's own light.

On the first lit charting after the fight, every eligible living hero rolls
Wisdom (Perception) against DC 12 once. Any success finds a concealed cache under
a collapsed cage: one useful choice from chain shirt, shield or healer's kit, or
nothing if none helps. There is no retry.

Use `bmu.pens.guarded`, `bmu.pens.cleared`, `bmu.cache.found` and
`bmu.warning.attack_pens`.

## 9. The chapel of the oath

`loc.bmu.chapel` is lit by the loyalists' own candles. Sefton Hale and two
companions, living Atacyl loyalists, are chiselling at a ward-stone that seals
a stair to the deeper levels. They came in through a crawlway from the town.

Sefton speaks first. He offers to leave by the way they came, if the party lets
them. The party may:
- **let them leave:** they go through the crawlway and bring it down behind them,
  keeping their gear;
- **attack** (confirmed);
- **withdraw.**

Letting them leave and defeating them both neutralize the encounter and earn
the same XP. The ward-stone is scratched but intact. The sealed stair is not
enterable in this chapter. Charting the chapel needs the encounter to be
resolved.

Sefton believes Atacyl's work below can "restore the council" of old
Castle Blackmarsh. He never claims Atacyl is alive. His beliefs are not
presented as facts.

Use `bmu.chapel.occupied`, `bmu.chapel.after_departed`, `bmu.chapel.after_combat`,
`bmu.sefton.first`, `bmu.sefton.departing` and `bmu.warning.attack_loyalists`.

## 10. Report, rest and return

The warden's report options follow the rooms actually charted. With all six,
the party can file the full report: 60 gp. With one to five, a partial report:
20 gp, confirmed as final. With none, the party can abandon the commission for
nothing, confirmed. When the chapel was charted, she adds one line about the
breach. Papers delivery is independent and can come before or after the report.

After settlement, the level stays open for revisits. Nothing respawns. Resolved
encounters, disarmed traps, the opened strongbox and collected items persist.

Rests: Short Rest at the stair. Long Rest in town at the opening's inn (1 gp)
or temple (free). Travel and entry never refill resources.

Defeat uses the existing precombat checkpoint recovery. When every party member
is at 0 Hit Points, the combat menu offers **Accept defeat**, which ends the
fight as a defeat and goes straight to that recovery. It does not change the
death rules, and it is not available while any hero is still above 0 HP.

Use `bmu.ilvaren.full`, `bmu.ilvaren.partial`, `bmu.ilvaren.abandoned`,
`bmu.ilvaren.breach`, `bmu.ilvaren.papers`, `bmu.ilvaren.repeat`, the
`bmu.ending.*` texts and the report labels.

## Pacing and review boundary

Three fights: the required ossuary guard (Low), the pens (Low), and the chapel
(Low to Moderate; peaceful alternative). Two SRD traps: one deadly but visibly
clued and disarmable in two ways, one nuisance on an optional reward. A full
chart with the papers takes the intended quartet to level 3. Money gets two
real uses: potions and Dax equipment. Exact totals are in the contracts.

This is a paper review for the intended quartet. Real resource pressure, combat
difficulty, HUD fit and save/restart behaviour still require BM11–BM15. The lack
of a time limit means the party can rest in town between fights; the chapter's
pressure comes from the traps and from each fight on its own.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
