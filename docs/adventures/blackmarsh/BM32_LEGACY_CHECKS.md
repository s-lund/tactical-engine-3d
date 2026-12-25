# BM32 legacy combat, rest and recovery checks

These checks used production runtime at `c25279604148df958612449726d5bf2275c8a437`.
The ordinary REST routes were exercised through FastAPI TestClient. Each
restart check launched a separate Python process on the same disposable copy.
The [earned development record](BM32_EARNED_DEVELOPMENT_CHECKPOINT.md) contains
the separate browser load and visual inspection of the two BM08 saves.

## Drowned Mill and Hollowbeck

| Preserved input | Actual rest and combat | Restart result |
| --- | --- | --- |
| BM08 Mill regression, `67c225e0-2997-425e-8d22-1e11648bc1f6` | Loaded the Grain Store and walked upstairs for a free Long Rest. Clock 22 → 4,822. Dawn and Ember each recovered two first-level slots from zero. The party returned, took the Iron Pry Bar, opened the sluice and entered the Undercroft. Confirmed formation and settled a legal move and an End Turn. Saving in combat returned HTTP 409. A separate run cast a paid first-level Magic Missile, and the bandits surrendered. | After interrupting the first run, Load Game restored the Sluice Gate quiet checkpoint with matching HP and no arena playback. After the separate surrender, a fresh process loaded the cleared Undercroft in exploration with Ember's spent slot retained (one remaining). |
| BM08 Hollowbeck regression, `db5eea42-2473-43a9-8ddf-e961d25b5a2a` | Loaded Hollowbeck Street and took the tavern Long Rest. Clock 20 → 7,220 and purse 47 → 46 gp. The party entered Desecrated Row, confirmed formation and settled a legal move and an End Turn. Ember spent a first-level slot on Magic Missile and reduced a Skeleton from 13 to 2 HP. Saving in combat returned HTTP 409 and left the checkpoint bytes equal. | A new process loaded the Cemetery Grounds quiet checkpoint with matching HP and no arena playback. Re-entering Desecrated Row started combat and projected Ember with both of the checkpoint's first-level slots. |

These are affected backend paths following the genuine save loads. The
[full legacy player journeys](../../f5-journeys.md) remain separate evidence.

## BM23 Life Drain and Q-P2

The regular named-save load forked **BM23 drained binding**
(`01b7ff74-d7ae-4fe4-8c1f-397ac5440c37`) at revision 611 into a new
expedition with the same three package pins. Its migrated campaign state apart
from the fork identity, and its RNG, matched the named origin. At the Binding
Ring, Ada was 10/10 with 18 drain and Dawn was 17/17 with 7 drain. Ember had
zero first-level slots and Dawn had two. An attempted Long Rest there returned
HTTP 400 `rest_unavailable` and left the entire autosave equal.

A fresh Python process resumed the exact same durable record. The party took
eight offered exits to the inn at `loc.bm.inn`. HP, reduced maxima, slots and XP
matched the arrival before taking the offered Long Rest. The rest advanced the
clock from 63,621 to 77,846, including its wait, and charged 1 gp (142 → 141).
At revision 620 Ada was 28/28 and Dawn was 24/24, both with zero drain. Ember
and Dawn had four first-level slots each and everyone retained 1,300 XP.

The [preservation manifest](evidence/bm25q-provenance.json) verified the SHA-256
of each of the 16 retained files. Read-only checks on the campaign copies found
all 12 original autosave payloads and all four original named-save payloads
equal. Each REST run used a disposable directory. The legacy scenarios update
their latest save ID in that directory as part of normal play.

## Legacy replay and Q-P4

The focused pytest selection passed 81 cases. Genuine BM10 fixtures passed
quiet-save branching with unchanged source bytes, version-bound refusal of a
combat replay with no branch published, and explicit recovery before an
interrupted autosave could join a district. The genuine BM11 exploration save
still loaded with its settled survey. The BM15 fixtures passed
quiet-save migration with source bytes preserved and engine-version refusal of
the old Pens combat replay. The selection also covered a real lower-works Life
Drain across a process restart, a legacy checkpoint restored after a stale
transport token, and both legacy world, rest and resource suites.

## Combined integration replay

The four isolated play and restart pairs passed again against combined
rehearsal `099649627ffc670dcdf060e728ec2d285f9d4b14`. Mill recovered the
interrupted Sluice Gate checkpoint and separately retained Ember's spent
slot after surrender. Hollowbeck's paid Magic Missile took the Skeleton from
13 to 3 HP in this replay. Its fresh-process checkpoint restored both slots.
BM23 again preserved its exact three pins and RNG, refused the Binding Ring
rest atomically and cleared both Life Drain reductions at the inn. Every
pair preserved the 16 source files, 12 original autosaves and four named
saves. A separate focused integration selection passed 152 persistence and
legacy tests.

## Production registry replay

The Mill paid-spell surrender and Hollowbeck interruption were replayed on
`d614ccf8b23a5f29e974d3d23125f0e807cf55ea` with the normal player registry.
In the Mill, a paid Magic Missile led to surrender. A fresh process loaded
the cleared Undercroft with Ember's one remaining first-level slot. In
Hollowbeck, Magic Missile took the Skeleton from 13 to 3 HP and spent one
slot. Combat saving returned HTTP 409. A new process loaded the matching
Cemetery Grounds checkpoint, and re-entry offered both saved slots. An
initial Hollowbeck driver passed Ember's turn too early. The successful
play and restart used a fresh disposable copy.

On the same revision, the ordinary browser loaded **BM23 drained binding**
into a separate expedition with the fourth package pin. Ada's 18-point
and Dawn's seven-point reductions and spent slots survived all eight exits
to the Scholar’s Inn. The Long Rest charged 1 gp and advanced the clock
from 63621 to 77846 including the wait. Ada and Dawn returned to 28/28 and
24/24 HP, both casters regained all first-level slots, and each hero kept
1,300 XP. The Binding room and inn were inspected at 1366 × 768. The
preserved 16 source files, 12 autosaves, and four named saves matched.
