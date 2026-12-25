# BM32 level-five feature checks

The [earned checkpoint evidence](BM32_EARNED_DEVELOPMENT_CHECKPOINT.md)
records how the BM23 party reached and confirmed Champion, Draconic, Life
and Thief at level five. It records actual Fireball, Fly, voluntary landing,
upcast Guiding Bolt and upgraded cantrips. This file covers remaining
mechanics and playthrough evidence from independent forks of that party.

## Focused production checks

On `c25279604148df958612449726d5bf2275c8a437`, four disjoint focused
selections passed 415 cases using disposable engine data. The 217-case
selection covered Fighter and Rogue consumers, Sear Undead, cantrip scaling,
Fear and forced turns, Mass Healing Word, and the paid-slot ledger. A
151-case selection covered the Font consumers, Life spell rules, and measured
quiet Revivify including restart. Eighteen cases covered Revivify production
hooks and 29 covered Sorcerous Restoration and the retained Rogue decision
through HTTP refresh.

The authored Reserve guardians are trees. Sear Undead's successful and failed
save paths use seeded undead fixtures. The accepted Blackmarsh packages also
have no source for the required personal 300-gp diamond. The earned purse
cannot fund Revivify without that material. The Revivify production cases
use a separately supplied component and cover consent, consumption, the
death deadline and persisted state. See the [G0-L contract](BM28_L_VERIFICATION.md)
and [botanical design](BOTANICAL_DESIGN.md).

## Reserve input responsiveness

The original six-square Dawn move committed after 145.6 seconds, beyond
the browser's retries. With both visibility fixes at
`1e157f0b024381b9fcd2aa95bdf414ba8a627ff3`, the same move from (11, 18)
to (11, 12) received its HTTP acknowledgement after 13.9 seconds. The
backend settled all six squares after 27.3 seconds total. Dawn retained
38 HP, both third-level slots and her Action and Bonus Action. The other
units stayed at their original positions. A combined local selection of
visibility and Fighter tests passed 47 cases.
[Movement reproduction](../../../learnings/2026-11-29-blackmarsh-reserve-known-enemy-walk.md)

## Earned Fighter turn

In the same Reserve fork, Ada spent her six regular move squares reaching
(9, 12). The normal **Pick up weapon** control readied her Greatsword.
**Second Wind** then spent her Bonus Action and reduced remaining uses from
three to two. The heal rolled 15 while Ada already had full HP. At revision
1112 the **Tactical Shift** dialog offered a three-square move to (9, 9).
Using it settled at revision 1114 with zero regular movement remaining,
the Attack action still ready and no Opportunity Attack.

Ada hit the eastern alder twice for 11 and 12 Slashing in the same turn.
The first hit displayed **Attack action: 1 attack remaining**. After the
second settled at revision 1119 the eastern alder was at 36 of 59 HP, the
Greatsword attack was unavailable and Action Surge still had one use.
The decision and completed turn PNGs were inspected at 1366 × 768.

## Earned Sorcerer turn

Ember began her first turn with five Sorcery Points and two third-level
slots. The normal **Create L3 slot** control spent five points, added a third
slot and used the Bonus Action at revision 1121. Ember retained her Action.
The creation control then displayed that five points were required to use
it again. The action and resource panel PNG was inspected at 1366 × 768.

From (10, 12), Ember aimed **Fear** toward (13, 8). The highlighted
cone and confirmation counted one target. A paid cast reduced Ember's
third-level slots from three to two. The eastern alder made its Wisdom
save, 16 against DC 14, so it remained unaffected and the cast retained
no Concentration. The cone and resolved save PNGs were inspected.

In the Rogue retest fork, Ember created the extra slot again at revision
1113. Two confirmed Fear casts then brought her third-level slots from
three to one. The eastern alder saved 15 on the first cast. On the second
cast the cone included both alders, who saved 20 and 18 against DC 14.
The party stood outside that cone.

On her next turn Ember used **Innate Sorcery** and cast her last third-level
slot on both alders. The western alder failed its Wisdom save, 8 against
DC 15. The eastern alder saved with 17. At revision 1171 Ember had zero
third-level slots and zero Sorcery Points, with ten rounds of Fear
Concentration. The failed save and cone were inspected at 1366 × 768.

Ending Dawn's next turn originally returned
`departure_actual_sight_participant_required`. The repair passes the
actual mover to the departure-sight validator and keeps route geometry in
the edge forecast. The independent replay of the same 82 earned actions
matched the named save's revision-1175 digest. End Turn then queued the
compelled Dash in 12.0 seconds. Playback settled in 17.9 seconds and used
all eight movement squares, moving the western alder from (5, 8) to (0, 0).
The alder retained 48 HP and Frightened. The original named save bytes
matched after the replay.
[Failure and repair](../../../learnings/2026-11-29-bm32-fear-departure-custody.md)

The combined runtime `1e59456aa7ffde58da0d61a8cddbb46be3e7e3a1` also
replayed the actions through the production API from a fresh load of the
earned **BM32 Reserve arrival**. The normal browser **End Turn** submitted
at revision 1175 and acknowledged revision 1176. The browser settled the
alder's Dash at revision 1177 on (0, 0), with zero movement remaining, 48 HP
and Frightened still applied. The eastern alder then took its own turn and
offered Ember the normal Shield decision. The settled northwest position
and turn transition were inspected at 1366 × 768.

## Earned Rogue replay

Shade's Steady Aim produced two attack dice and a visible Longbow hit
against a front-facing alder. The targeting preview and combat log
omitted Sneak Attack. The reviewed correction uses the effective attack
roll after Advantage and Disadvantage cancel. It applies to the preview,
ordinary Sneak Attack and the level-five Cunning Strike continuation.
The correction passed 272 targeted and adjacent tests.
[Issue and regression evidence](../../../learnings/2026-11-29-bm32-sneak-attack-advantage.md)

Runtime `247ae03b516d40b97ba89e341fb857eac59d7953` replayed the hit from a
fresh fork of **BM32 Reserve arrival**. At revision 1105 the targeting
response projected Sneak Attack at
96% hit chance and the hit offered **Cunning Strike**. Shade chose
**Withdraw (forgo 1d6)**. The settled revision 1107 logged the same
Advantage roll of 12 and 2, then rolled two Sneak Attack dice. The western
alder went from 59 to 48 HP after its Piercing resistance. Steady Aim kept
Shade at zero Speed for the turn. The Cunning Strike choice was inspected
at 1366 × 768.

In round two Shade used Cunning Action to Dash and approached both alders
at (8, 11). Retreating to (8, 13) triggered their Opportunity Attacks.
The western alder missed. The eastern alder scored a critical hit for
27 damage and the **Uncanny Dodge** dialog offered **Use** or **Skip**.
**Use** spent Shade's Reaction, rounded the damage down to 13 and left her
at 25 of 38 HP. The ordinary movement then settled at (8, 13). The decision
PNG was inspected at 1366 × 768.

## Earned Life Cleric healing

The round-two alders wounded Ada and Shade. On Dawn's next turn she armed
**Mass Healing Word**, selected Ada, and canceled. The cancellation retained
both third-level slots and the Bonus Action. She armed it again, selected
Ada and Shade, and confirmed the two targets. At settled revision 1150 one
third-level slot and the Bonus Action were spent while the Action remained
ready. The cast restored Ada from 15 to 25 HP and Shade from 25 to 35 HP.
The two-target preview and resulting healing log were inspected at 1366 × 768.
Dawn then used the retained Action to cast Sacred Flame on the eastern
alder. It failed its save and took 10 Radiant damage from two cantrip dice.

## Earned Sorcerous Restoration and rest persistence

After the compelled Dash, Ember converted two second-level slots and one
first-level slot to raise her Sorcery Points from zero to five. She spent
all five on **Create L3 slot** at revision 1194 and retained her Action.
A Fireball preview at (9, 6) selected only the eastern alder. It failed its
Dexterity save and took 42 Fire damage, which defeated it. Ember's created
third-level slot was spent.

Shade and Ember then wounded the western alder. Dawn's third-level
Guiding Bolt dealt 21 Radiant and left it at four HP. Shade finished it with
the Longbow. The settled scene at revision 1224 returned to exploration at
the Reserve with all four heroes at 6,750 XP. Ember retained 25 HP, zero
Sorcery Points and 3/1/0 first-, second- and third-level slots.

The party walked through the eastern circuit and fork to the raised apron.
At revision 1227 the clock was 113763. **Short Rest — 1 hour** advanced it
600 rounds and offered Ember either one or two Sorcery Points. The two-point
choice restored exactly two at revision 1229. It spent no Hit Point Die
and left her 3/1/0 slots and 25 HP intact. Both restoration options
disappeared. A second ordinary Short Rest advanced another 600 rounds and
offered no restoration. Its Finish control settled at revision 1232 and
clock 114963. The offer and its removal were inspected at 1366 × 768.

The normal menu saved **BM32 earned restored resources**
(`d62dcbdb-78f3-44d8-bc3a-783f9539b327`). After a true backend restart the
normal Load Game menu opened the save in a separate expedition. It kept
revision 1232, clock 114963, the two Sorcery Points, 3/1/0 slots, 25 HP and
the once-per-Long-Rest marker. At the Scholar’s Inn the party bought the
eight-hour Long Rest at revision 1236. It charged 1 gp (859 → 858) and
advanced 4,800 rounds (116783 → 121583). Ember returned to 42 HP, five
Sorcery Points and 4/3/2 slots. Her restoration marker reset. Dawn also
regained 4/3/2 slots, and all four heroes had full HP and retained
6,750 XP each.

The preserved source audit matched all 16 files, 12 campaign rows and
four named saves. Both new named saves for the Fear and rest branches
matched their recorded hashes after the restart and Long Rest.

The resource drawer had omitted third-level slots even though the backend
stored their counts, and disabled Fly at the apron displayed its internal
error key. The campaign projection now includes rank three when its
capacity is positive and explains the local map requirement in the
disabled control. A fresh ordinary load showed Ember at **0 / 2** with
the corrected Fly message at 1366 × 768. After a paid Long Rest, Ember
and Dawn both displayed **2 / 2** at 1920 × 1080. Ada and Shade
received no third-level row. Ten focused API, historical rest, registry
and room control cases passed locally.

## Seeded Sear Undead browser checks

The earned Reserve arrival has six resolved earlier undead encounters.
An isolated diagnostic arena seeded a level-five Life Cleric, a Skeleton
and two Zombies with scripted first-turn rolls. Both trials used the
ordinary **Turn Undead** and decision controls and completed normal playback.

| Choice | Skeleton HP | West Zombie HP | East Zombie HP |
| --- | ---: | ---: | ---: |
| Use | 4 | 6 | 15 |
| Skip | 13 | 15 | 15 |

The Skeleton and west Zombie failed their saves and retained Frightened and
Incapacitated in both trials. The east Zombie saved. **Use** dealt the same
9 Radiant damage to each failed target. **Skip** spent no Radiant roll.
Both choices spent one Channel Divinity use and the Action and retained
all spell slots. The decision and resolved PNGs were inspected at 1366 × 768.
