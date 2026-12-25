# BM33 development integration rehearsal

29 November 2026. The isolated rehearsal combines the authored development
revision `c25279604148df958612449726d5bf2275c8a437` with the committed C2 class
journey baseline `473a4311f075a9d017a8d6aa506061b64add358b`. The initial
rehearsal used explicit Botanical Dwellings preview registration while the
earned journeys and presentation fixes were being verified.

The conflict resolution keeps both asset indexes synchronized, along with the
atomic named-save publication path, C2 spell handlers and measured botanical
area custody. Grease retains its independent duration when a caster ends
Concentration. Measured casts retain their room provenance. Fireball retains
both ordinary and measured dispatch alongside the C2 area spells.

Campaign and named-save schema 10 combine the two previously published area
shapes. The C2 schema 8 format already had area metadata. The authored schema
9 format had measured origin and object-burning fields. The explicit migration
adds only the missing empty area metadata and the false last-weapon-hit critical
flag. It preserves actual values and requires the complete new shape at the
current-schema admission boundary. Historical quiet save digests can omit only
the exact added defaults for their earlier lineage. Older combat and
pending-decision save replays remain bound to the originating engine fingerprint.

The first combined revision passed the static part of `scripts/verify.py` and
12 targeted area and migration cases, including genuine BM15 save data. The
latest C1/C2 class and Wave B/C/D suite passed 55 tests. The full verification
command hit its 2,700-second backend timeout and then passed the static checks.
The stalled HTTP probe traced the Windows sandbox failure to local socket
creation. The [parallel plan](PARALLEL_PLAN.md) defines the remaining gates.

The production named-save loader opened copies of the genuine earned Reserve
arrival and completed-report saves into separate schema 10 expeditions. Their
elapsed clocks were 113477 and 115681, and both RNG states matched their
sources. It refused a prior-engine all-down combat replay before dispatching
any history. All three original named payloads matched byte for byte afterward.

The next rehearsal revision integrates authored `1e157f0`. It keeps the
viewport and supplies updates alongside the campaign and legacy defeat
controls. The combined Reserve movement and Fog suite passed 30 cases. The
ordinary BM10 combat-save API refusal passed with Windows loopback access.
The integrated static Verify suite passed again, including TypeScript, lint,
frontend assertions, frozen artifact checks and all 976 image decodes.

The [checkpoint Verify run](https://github.com/s-lund/tactical-engine/actions/runs/46227271943)
finished with zero steps on all ten jobs. GitHub attributed the block to
account billing or the spending limit.

All eight backend shards completed for `099649627ffc670dcdf060e728ec2d285f9d4b14`.
They collected 5,065 cases. Of these, 5,061 passed, three were skipped and one
failed. The failure was an old diagnostic assertion for flat melee reach.
C2 Wave B (`744cc82`) already measured flat adjacency from complete occupied
footprints. The updated diagnostic checks that the Giant Spider can Bite
from an adjacent footprint cell on either map. It also checks that the
Awakened Tree's longer printed reach requires the measured arena at the
selected separation, and that attacks beyond the valid reach fail under
both policies. The follow-up passed all 93 native creature, arena, C2 Wave B and
C2 Wave D1 tests. Its diff contains the diagnostic and this evidence.

The integrated Rogue effective Advantage patch (`247ae03`) preserves the C2
roll modifiers for Blur, Enfeebled, Heat Metal, Bane, Magic Weapon and
Shillelagh. The roll preview and actual resolver share the Advantage and
Disadvantage inputs so both apply the same cancellation before Sneak Attack.
All 102 targeted Rogue, C2 and native range tests passed.

The W4 and W7 merge incorporates the committed `494e8d3` baseline. W7 armor
Disadvantage feeds the shared Rogue attack roll, including the cancellation of
Steady Aim. The measured arena keeps complete native footprints and printed
reach. The flat fixture checks W4's origin-distance rule and its Enlarge/Reduce
footprint exception. Dancing Lights registers its persistent area through the
existing measured scene owner.

Schema 11 moves the previous tagged critical hit from its standalone Unit
field to W4's `feature_uses` ledger. Five published serialization cases retain
nondefault hit and area values through migration and reproduce their historical
named-save digests. Conflicting duplicate hit flags refuse. Copies of the
same genuine Reserve arrival and completed-report saves loaded as separate
schema 11 expeditions with original clock and RNG. The prior combat replay
received its version-bound refusal and all three original named payloads
matched byte for byte.

Combined tests passed 107 W4, W7, Rogue and native/C2 cases and 15 targeted
migration cases. A focused follow-up passed all 11 effective Advantage and
conflicting-custody cases.

The published W4 Batch 2 baseline `90a4a56` merged in `97a2298`. Its 75 local
W4 utility, Fear and opportunity-sight regression cases passed, along with
root static verification including all 976 image decodes and the frontend
assertions. The [exact hosted Verify](https://github.com/s-lund/tactical-engine/actions/runs/46298353348)
recorded zero steps across all ten jobs.

The held registration tests use the actual authored package through an
explicit test registry. They cover one- and four-hero quiet joins with
party, clock and RNG preserved, repeat resume without a second join, the
exterior-only offer, travel gated on acceptance, a hidden Annex and refusal
of a mismatched fingerprint before activation. The integration selection
passed 54 registry, restoration, legacy rest and lighting cases.

The Fear fix merged in `1e59456`. It passed 97 focused Fear, sight, native
reaction and registry checks and root static verification. The
[exact hosted Verify](https://github.com/s-lund/tactical-engine/actions/runs/46299486572)
was blocked by GitHub billing with zero steps across ten jobs. The
[earned Fear check](BM32_C5_FEATURE_CHECKS.md#earned-sorcerer-turn)
now includes the browser End Turn and compelled movement. The
[earned rest check](BM32_C5_FEATURE_CHECKS.md#earned-sorcerous-restoration-and-rest-persistence)
passed the ordinary Short Rest, repeat refusal by omission, named load
after a backend restart and paid Long Rest. The resource projection fixes
were confirmed in that same earned checkpoint at the apron and the inn.

The western alder's earned Fear destination exposed clipping at the
far corner. The large-board camera fit now includes clearance for its
sprite. Playwright confirmed the tree and tiles at 1366 × 768, 1920 × 1080
and 3440 × 1440. The wider displays kept their default zoom.
[Camera reproduction](../../../learnings/2026-11-30-blackmarsh-reserve-camera-height.md)

## Production registry in the release rehearsal

The normal registry now adds the reviewed authored
`blackmarsh_botanical@1` after the opening, corrected undercastle and
lower works. Its package fingerprint is
`a64b7a1ce379db96cc5fa578c1a5598beb7e11b08018a5bd85c9820ae50e40f4`.
The old BM15, BM22 and BM23 fixture tests still hold their exact historical
registry explicitly. New checks exercise the ordinary registry after quiet
join, explicit interrupted recovery and the retired undercastle upgrade.

In the browser with the production registry, the genuine **BM23 earned
level 4** save joined the fourth pin in a new expedition at revision
1045 and clock 106666. All four level-four heroes retained 2,775 XP and
the party kept 499 gp. The botanical map and commission were hidden.
Speaking to Warden Ilvaren Sael exposed the commission and the apron
marker alone. The route appeared after acceptance. Taking it advanced
1,800 rounds to revision 1048 and left the Annex hidden. The ordinary
load of **BM32 earned restored resources** also kept its quiet revision
1232, clock 114963, spent third-level slots and restoration marker.
The offer, arrival and earned load were inspected at 1366 × 768.

The separate genuine revision-1053 autosave resumed through the production
API on a fresh archive copy. The join advanced it to revision 1054 and kept
clock 106747, Ember's lit torch with 559 rounds of fuel, party data, visited
locations and RNG. A second Resume left the durable record equal.

## Authored source and alternate settlements

The coordinator independently compared the authored v1 source with the
preserved v10 run-02 original. The recorded raw hashes and all 43 ordered
Source entries matched their respective provenance. The parsed difference
contained only the eight documented corrections. The public G1 contract
supports the report variant, both-bank access and added repaired-bank
description. The two art requests agree with the reviewed apron and outdoor
Reserve briefs. The strict current Candidate8 validator passed against the
approved catalog. [Correction record](imports/botanical-authored-v1/CHANGELOG.md)

Separate ordinary browser forks from **BM23 earned level 4** exercised
the survey alternatives on the production registry. Declining at the
first offer kept the apron route closed and left gold and time unchanged.
A new conversation offered acceptance again. Closing a survey with zero
observations kept 499 gp and 2,775 XP per hero, removed the report, and
retained the admitted route. Canceling the confirmation in that fork
kept its original revision.

For the partial report the party used the eastern circuit and court path,
lit a torch in the Cistern and recorded its only observation in ten
rounds. The confirmation paid 40 gp and 200 XP per hero without advancing
the clock. The report disappeared, while the apron remained reachable.
The named save **BM33 earned partial survey** loaded as a separate expedition
at revision 1061 and clock 110977. Ilvaren offered no repeat report and
the Annex remained hidden. The closing screens and reloaded Partial
commission were inspected at 1366 × 768.

## Final verification status

The eight backend shards on `d614ccf8b23a5f29e974d3d23125f0e807cf55ea`
collected 5,117 cases. They recorded 5,110 passes, three skips and four
fixture failures. Root static verification and all eight isolated browser
smoke checks passed on that revision.

The Life Drain recovery probe now spends End Turn instead of attacking
when it is testing a concession. It retains actual enemy turns and
the exact checkpoint comparison. The Druidcraft probe uses a fixed hero
identity so the scripted Initiative roll belongs to the intended caster.
The two retained-Web probes now select Acid Splash through the fixture
build before it is copied into the campaign. These changes apply to tests
and preserve the production runtime tested in the full run. The coordinator
reran all four failures with the fixes combined. Both Web probes passed,
as did Life Drain recovery and the Druidcraft Initiative probe.

The [exact hosted run for the registered runtime](https://github.com/s-lund/tactical-engine/actions/runs/46354632879)
recorded zero steps in ten jobs after GitHub declined to start them
because of billing. The verified earned mechanics and old saves are recorded in
[level-five checks](BM32_C5_FEATURE_CHECKS.md) and
[legacy journeys](BM32_LEGACY_CHECKS.md).

## 4 December target reconciliation

The target advanced to `f909aae8a56d8c3bbc33d6f92f95fe2b9b040de7` independently of
the tested release checkpoint `62d3fd0ce836ba4a1cd978ea1cf416503c43e555`.
The isolated merge keeps the registry, C5 ledgers and measured consumers, and
brings in the C4 progression work, Wave D2 and the P7 art revisions. The two
apron PNGs now match their public copies byte for byte. The original source
package fingerprint and historical art receipts retain their original scope.

A fresh-process legacy check resumed the BM23 autosave from revision 1053 to
1054 with the same clock, party, RNG and lit torch fuel. The named BM23 level
four, BM32 Reserve Arrival and BM32 restored-resource saves each loaded into an
independent expedition with four pins and matching party state and RNG. The
historic Fear combat save returned the exact engine-version refusal without
opening a fork or replacing the active expedition. The probe compared 16
source file hashes and the existing campaign and manual-save rows. The earned
restored-resource save also loaded through the normal browser menu. The rendered
unrepaired apron was inspected at 1366 × 768, 1920 × 1080 and 3440 × 1440.
The repaired PNG was inspected separately from its public URL. The span-state
binding is exercised by the repair, detour and resume tests.

Wave D2's flat Feather Fall continuation skipped the measured landing's Web
check even after declining the Reaction. It is unavailable on botanical maps
pending support for resuming a measured fall. A paid Fly descent still settles
on the 5-foot cabinet or on the floor, tests actual Web contact and spends no
Feather Fall slot or Reaction. Ordinary flat combat Use and Skip and the
legacy pit path passed. District combat also disables actions that insert a
summon into the exact durable roster. An actual Magic Initiate cast now gives
the same availability reason as the action bar and leaves the battle, RNG and
resources intact. The D2 standalone/legacy summon paths continue to pass.
[Compatibility review](../../../learnings/2026-12-04-bm33-wave-d2-compatibility.md)

All jobs passed for `62d3fd0ce836ba4a1cd978ea1cf416503c43e555`.
[Hosted Verify for the integration checkpoint](https://github.com/s-lund/tactical-engine/actions/runs/47269659937)

The reconciled `06dcc39381468efdfd9e9a57d5803f76d6aa609b` passed the
static/browser job and seven of eight backend shards. The remaining shard
failed the level-two Ranger Deft Explorer regression. The test read its
starting language count from the same character record that C4 now updates
on confirmation. The corrected test keeps the original character record,
checks that the upgraded record stores the two selected languages, and
restores a serialized checkpoint from the original record to verify the
exact languages and Expertise. The focused advancement and ten-class
acceptance suites passed 25 tests. The production advancement code is
unchanged in this follow-up.
[Hosted Verify for the reconciled revision](https://github.com/s-lund/tactical-engine/actions/runs/47271814024)

A fresh production-registry preview at `06dcc39` loaded a disposable copy
of **BM32 Reserve combat reported** through the ordinary **Load game** menu.
The castle gate showed the settled Reserve commission, 899 gp and all four
level-five heroes with 6,750 XP each. The 1366 × 768 capture was inspected.

## Next source decision

Darkheart's conclave at `0918` is the next source candidate identified in
the BM24 review. Its entry level, route and reward budget remain to be
reviewed after this release gate. The source's Wraith and legacy commander
need exact SRD conversion and a fresh Life Drain balance review before
encounter approval. Further undercastle remains the documented alternative.

The four [BM24 decisions](BM24_RECONCILIATION.md) govern the scope. The approved
[source package route](BM30A_AUTHORED_PACKAGE_OPTION.md) leaves five-run source-only
acceptance and I1–I4 unproven. Earlier Balance X2 Life Drain risk remains open.
