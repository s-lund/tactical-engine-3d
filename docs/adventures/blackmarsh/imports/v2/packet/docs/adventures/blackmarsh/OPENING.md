# The Lanis survey — adapted manuscript, version 1

BM03 authoring input, 26 September 2026. This is a reviewed adventure design,
not runtime YAML or a playable package. Read with [scene contracts](CONTRACTS.md)
and the [canonical English text catalog](../../../content/text/blackmarsh_opening.yaml).
Those three files form the generation input; [import expectations](import-expectations.json)
are withheld from candidate generation. Versions and hashes are in
[the freeze record](opening-freeze.json).

## Authority and additions

Blackmarsh text and cartography: Robert S. Conley, copyright 2011, Bat in the
Attic Games; supplied Blackmarsh manuscript, licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
This adaptation adds the commission, named local contacts, scavengers, interior,
routes, checks, rewards and dialogue. It does not reproduce the older booklet's
separately credited illustrations. Full evidence is in [SOURCE_REVIEW.md](SOURCE_REVIEW.md).

Source references below address the unchanged [primary RTF extraction](intake/extracted/Blackmarsh_Ver_11.rtf.txt):

| Source evidence | Constraint on this adaptation |
| --- | --- |
| Line 206, locale 0712 | A Bright Empire lighthouse guided ships to the Lanis mouth; later occupiers expanded underground. Believed empty after adventurers cleared it over forty years ago. Interior and current occupants below are additions. |
| Lines 220–232, locale 0913 | Castle Blackmarsh is the port and regional hub. Atacyl's history is distinct from evidence of present activity. |
| Lines 241–242, establishment 3 | Temple of Thor encourages parties and responds to requests for aid. A temple survey commission is a compatible addition. |
| Lines 247–248, establishment 5 | Scholar's Inn has a patrons' library and resident guild members. Its steward and survey account are additions; the inn is not the Temple of Thoth. |
| Lines 235–236, establishment 1 | Castle dungeon access requires a recommendation. Completing this survey does not automatically open that dungeon. |
| Line 139, rumor 13 | Atacyl raising an army in Jorvik is false. Do not reveal it as a true clue or use it as the opening's explanation. |

The surveyed lower rooms are a small accessible part of the lighthouse complex.
A blocked continuation is a future district boundary, not proof that the entire
underground complex is empty. The source's powerful later threats stay intact.

## The party and promise

Four fresh level-one heroes arrive at Castle Blackmarsh: Fighter, Sorcerer,
Cleric and Rogue. Their existing backgrounds, equipment and resources remain
their own. No character must follow Thor, possess a particular spell, or pass a
check to finish the survey. This chapter can earn level two; the campaign later
continues beyond level four.

The opening is about learning what a ruined place can safely be used for.
There is no hidden countdown, villain resurrection or compulsory battle.
Mara Venn, an original temple clerk who arranges practical aid, wants a written
account of the landing, beacon room and accessible lower passage. She offers
40 gp to the party for all three observations, or 15 gp for a partial account.
She values an honest limit more than a claim that the ruins are safe.

An optional second request concerns a small, marked bundle of repair supplies
left by a recent temple visitor. Returning it earns 8 gp. It neither proves the
survey nor determines its payment. A party may settle either request first.

## 1. Harbor and commission

At `loc.bm.harbor`, ropes knock against mooring posts beneath the town wall.
Arrival establishes the port; it grants no quest, currency, XP or free recovery.
The temple and inn are available on the town map. Other establishments can be
background labels, but must not masquerade as functional shops.

At `loc.bm.temple`, Mara explains the three observations and both payment levels.
The party may accept, decline permanently, or leave the conversation undecided.
Acceptance arranges a free return passage to the lighthouse landing. This is an
authored charter service, not ownership of a boat. The charter remains usable
after settlement so the party can revisit the site.

The optional supplies request is offered after survey acceptance. Declining it
does not decline the survey. Mara does not suggest taking the scavengers' own
possessions. When asked about Atacyl, she reports the old clearance account and
explicitly distinguishes it from knowledge of the site's present condition.

At `loc.bm.inn`, the original steward Oren Pell offers lodging and access to a
short recent account, `document.bm.survey_note`. Reading is free in this bounded
chapter, grants background knowledge only, and is never an essential gate. The
account describes a visitor's experience, not a complete dungeon plan. An
authored hearth can kindle the party's existing held lighting supplies. Oren
does not grant new spells, healing services or access to the guild's secrets.

Use `bm.harbor.description`, `bm.temple.description`, `bm.mara.offer`,
`bm.mara.history`, `bm.mara.supplies`, `bm.inn.description`, `bm.oren.welcome`
and `bm.document.survey_note` from the catalog. Choice IDs and text selections
are specified in the contracts; prose never chooses its own branch.

## 2. Arrival at the lighthouse

The charter connects only Castle Blackmarsh harbor and `loc.bm.landing`.
It costs one half-day each way. It follows the bay-side approach to the Lanis
mouth, avoiding the open-bay maelstrom at 0909. Its exact painted course will be
checked against the source map in BM07; no intermediate hex becomes playable.
There is no fare, departure timetable, weather roll or ship combat in this slice.

At the landing, the party can record an exterior observation immediately. The
stone landing remains usable; the tower's beacon is unlit. That observation is
enough for an honest partial report. Tavin and Bera, two original local
scavengers, have brought their own small boat and are recovering loose scrap.
They are not Atacyl's servants or members of an invented faction conspiracy.

Tavin speaks; Bera remains an explicitly present second actor. They stand in
the approach to the tower. Neither attacks on arrival, repeated visits, failed
checks elsewhere or the passage of time. Tavin will allow the survey without
a roll if the party agrees to leave their scrap alone. They retain their gear
and keep working outside; this resolution persists.

The party may instead leave with its observations, postpone the conversation,
or explicitly attack after a warning. Attacking starts the declared two-person
encounter with normal deployment. A peaceful agreement removes the attack
option for this bounded encounter; the chapter does not implement a general
post-agreement betrayal or theft simulation. No hidden social check is required.

After combat, report each actor's actual engine outcome. Do not call both dead
merely because combat ended. Only dead actors contribute their declared
recoverable equipment. The group does not respawn on travel, reload or return.

Use `bm.landing.description`, `bm.tavin.first`, `bm.tavin.agreement`,
`bm.warning.attack`, `bm.landing.peaceful` and `bm.landing.combat_resolved`.

## 3. Tower and beacon room

Resolving the approach opens `loc.bm.tower`. Its masonry stair leads to
`loc.bm.beacon`; a second stair descends to `loc.bm.lower`. Both are ordinary
authored room connections, not a free-climbing or multi-storey combat system.
The tower's common description remains true before and after the party passes.

In the beacon room, the party can inspect the empty mounting and damaged
shutters. The beacon cannot presently guide ships; no restoration action or
magical lens is supplied. Recording this observation requires no roll, tool,
spell or carried item. It says nothing about monsters elsewhere in the region.

In the lower vestibule, a broad opening to the exterior provides the authored
dim ambient light needed to inspect the accessible passage. A mound of fallen
masonry blocks the deeper continuation. Recording this limit completes the
third survey observation. The party cannot enter, excavate or see through the
blocked continuation in this chapter. No map image may disclose what lies beyond.

Use `bm.tower.description`, `bm.beacon.description`, `bm.lower.description`
and the three `bm.observation.*` messages. Observations are durable knowledge,
not inventory objects that can be lost or consumed by the supplies quest.

## 4. The optional store

Beside the lower vestibule is `loc.bm.store`. A fallen timber rack obstructs
its threshold. Its crosspiece and release catch can be reached from the
vestibule floor. Inspecting the mechanism is an Intelligence (Investigation)
check, DC 10: one selected eligible hero, one persisted attempt for the party.
Success releases it in one minute; failure spends one minute without injury,
noise escalation or consuming equipment. The attempt does not reroll on reload
or by selecting another hero. Clearing the loose pieces by hand takes ten
minutes and always works. This alternative remains available after failure.

This is loose wreckage, not a lock, trap, lifting challenge or jumping gap.
Thieves' Tools, Athletics, a crowbar and future Thief features are not required.
The selected Intelligence check is a useful shortcut, not a gate on the survey.

The store has no ambient light. Entry is possible, but visual inspection,
discovering its optional equipment cache and locating the supplies require a
living party member's active carried light. Existing light ownership, fuel and
duration rules apply; the first lit inspection takes one minute and needs enough
fuel to cover it. A party without light may return to the hub or finish
the survey without the store. Darkness does not grant a free abstract light.

The marked supplies become visibly available once the room is lit, without a
Perception roll. They are one authored five-pound quest bundle, with no combat
power or sale price. It can be left, carried, transferred or returned to its
site-owned source if capacity prevents travel. Only physical delivery to Mara
settles the supplies request. No copy is created by examining or discussing it.

A separate optional equipment cache is concealed under the store's bench.
Once the room is first inspected with light, each eligible living party member
makes the existing persisted Wisdom (Perception) check, DC 12. Failure leaves it
undiscovered for this chapter; there is no repeatable retry flag. The regional
pool is studded leather armor, a shortbow or Thieves' Tools. Select at most one
missing usable choice using existing cache selection, or no equipment if none
helps. These are local repair/survey materials, not magic or Dax-quality goods.
The supplies are never placed in this hidden cache.

Use `bm.obstacle.description`, `bm.obstacle.success`, `bm.obstacle.failure`,
`bm.store.dark`, `bm.store.lit`, `bm.supplies.found` and `bm.cache.found`.

## 5. Report, rest and return

Mara's available report actions reflect the actual observation set. With all
three, the party can submit the full report for 40 gp. With one or two, it can
submit a partial report for 15 gp or keep exploring. With none, it can abandon
the accepted commission for no payment. Confirmations preview that settlement
is final: a partial report cannot later be upgraded or paid again.

The survey's ending does not close the campaign. The optional supplies quest
can remain active after any survey settlement and pays only when its bundle
is delivered. Clearing the store, cache checks, actor outcomes and collected
gear persist across return visits. Uncollected items remain at their sources.

The inn offers the existing authored Long Rest for 1 gp per party; the temple
offers a free basic rest space. Both use existing recovery and waiting rules.
Neither travel nor entry refills HP, spell slots, fuel or equipment. No rest is
available at the lighthouse in this chapter. A party with no money can recover
at the temple without repeating or exploiting a reward.

Defeat uses the existing explicit checkpoint recovery flow. The restored world,
party, clock and reward ledger must be from the same pre-combat checkpoint.
It is not an in-world rescue, revival, surrender bargain or free post-defeat
rest. Successful actions after that checkpoint are rolled back consistently.

Use `bm.mara.full`, `bm.mara.partial`, `bm.mara.abandoned`, `bm.mara.returned`,
`bm.mara.repeat`, `bm.ending.full`, `bm.ending.partial`, `bm.ending.refused`,
`bm.ending.abandoned` and the report/settlement labels in the catalog.

## Pacing and review boundary

There is one optional combat against two mundane scavengers. A guaranteed
peaceful route earns the same encounter-resolution XP. Full survey settlement
is the substantial progression reward; optional supplies and hidden equipment
are additional opportunities, not requirements to earn level two. Exact totals,
costs and once-only identities are in CONTRACTS.md.

This is a paper balance review for the declared quartet. Real resource pressure,
combat difficulty, HUD fit and save/restart behavior still require BM05–BM08.
No claims about arbitrary party sizes, source-only import success or later
campaign balance follow from this manuscript.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
