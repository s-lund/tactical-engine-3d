# F5 — Focused quartet normal-UI journeys

Completed 25 September 2026, continuing the 17 September runs. The scope is the
exact [F1 build contract](focused-party-builds.json), not arbitrary builds or every
spell in the catalog. [F6](f6-release-evidence.md) records the subsequent release
verification and retained limits without claiming new end-to-end journeys.

## Method and provenance

All gameplay used visible controls in the normal creator, saved-party picker,
exploration HUD, formation/Initiative UI and combat canvas. Official Playwright
MCP drove the UI. Read-only `/game/state` and `/_qa/resources` captured evidence;
no QA fixture, enemy removal, forced victory, XP grant or resource grant was used
for these journeys. Combat used normal rolls, enemy turns and playback.

Disposable services ran on 3037/8037. `scripts/qa_f5_combat.js` performs one ordinary
player turn using backend-provided actions, targets and reachable tiles. It skips
optional decisions by default; the feature checks below were operated explicitly.
`scripts/qa_reliability_journey.js` records exploration actions and UI save/load
comparisons. Neither helper's success alone certifies a journey.

The [evidence ledger](f5-journey-evidence.json) contains source-export SHA-256s,
checkpoint identities, comparison fields, resource hashes, observed hero resources,
world-action sequences and rejected requests. Regenerate it with:

```powershell
.\engine-backend\.venv\Scripts\python.exe scripts/summarize_f5_evidence.py tmp/visual-checks/f5-expanded-evidence.json tmp/visual-checks/f5-final-evidence.json --output docs/f5-journey-evidence.json
```

The raw exports and unedited earned saves are local scratch evidence, not portable
test fixtures. Reproduction from a clean profile means creating the F1 quartet and
following the routes below; random combat rolls can change tactics and rest needs.

Ada, Ember, Shade and Dawn were created and saved through the UI. Their stored
scores, ancestry, backgrounds, languages, skills, Expertise, mastery choices,
equipment, divine order, fighting style and starting spells were compared with
`finalize_character(CharacterDraft(**member['draft']))` for all four F1 records:
no differences after treating unordered choice lists as sets. Correct Dawn is
`1d295f89-6764-44a3-855c-f15a455738d8`.

**Excluded evidence:** the initial `Focused quartet`/`Mill fresh entry` checkpoint
used an incorrect Dawn score draft (`91a166f6-09ac-4252-9dfb-841080c1589e`). It is
retained for audit, not acceptance. Early `Mill combat complete` and the first
Hollowbeck attempt exposed persistence bugs; their corrected route continues from
`Fixed Mill combat complete`. `Fresh Hollowbeck adit earned L2` is a mistaken
operator label: the captured level/XP is authoritative (level one, 293 XP), and
level two was actually earned after the rats (318 XP). The failed `Defeat checkpoint
recovery` comparison follows a rejected load, not a successful reload; the later
backend-restart comparison is the passing recovery evidence.

## Completed routes

| Criterion | Observed normal-UI route/result |
|---|---|
| Fresh Mill first | `F5 Mill first`: level-one quartet, food for Wren, dogs, pry bar, failed raw Strength check, successful lever, corpse/strongbox, Thieves' Tools, emergency armor, bandit combat/surrender, Kessel combat, wheel repair and full 80-silver settlement. Mill awarded zero XP. |
| Mill → Hollowbeck | Corrected Kessel checkpoint → persistent party → Hollowbeck. Crypt/journal and tailings, trapped lead box, Ilve treatment/name, ordinary cemetery/adit/rat/dig-floor fights, paid guard bribe, all four prisoners freed, Vale defeated, wand and sphere acquired, all four returned and full settlement. Earned level two and then all four F1 subclasses at level three. |
| Fresh Hollowbeck first | Independent copies of the same four level-one saved characters. Tailings + Ilve's name opened the mine without the crypt journal. Hallam supplied tools; crowbar opened the roof gap without labor's half-day cost. Cemetery, adit, rats, guard and dig-floor battles won normally; all prisoners rescued; Vale's bargain; full settlement on day three. 906 XP each plus the party remainder. |
| Hollowbeck → Mill | That independent party advanced to the exact level-three choices, then carried remaining HP/slots/uses into Mill. Promise to Wren, dogs, counterweight chain, corpse key, strongbox and armor cache, bandit surrender, ledger recital and wheel repair. All Mill objectives completed. No departure refill. |
| Water/obstacle alternatives | Mill raw Strength failure and lever route in the first run; chain route in both progressed continuations. Open sluice painted waist-deep undercroft and chest-deep wheel pit. Strongbox pick and key routes both exercised. Hollowbeck timber labor on the first run and Hallam's crowbar on the independent run. |
| Peaceful and combat aftermath | Kessel combat was replayed after Undertow cleanup; no drowning/restraint leaked. Ledger recital produced Kessel's departure, Wren's promise aftermath and working-wheel settlement. Vale combat earned the wand; the independent run completed the bargain route. |
| Partial ending | Restore the earned pre-rescue checkpoint, free only Tam, return to Bettan and settle: 25 gp, rescue objective satisfied, digging objective still false. Save/reload preserved that partial result. |
| Clock failure | Restore the same earned checkpoint, leave prisoners captive, return to tavern and take ordinary paid rests. Day six sets `flag.too_late`, fails the quest and reports time running out before recovery. Saved/reloaded failure remained failed. |
| Defeat/recovery | Fresh quartet deliberately ended turns without attacking; all four reached zero HP, one died and three stabilized. Mid-combat load was rejected. A real backend restart followed by normal Load restored the pre-fight checkpoint exactly; replay then won the fight. See the important recovery limitation below. |

Alternate partial/failure branches restore the byte-for-byte 17 September earned
save `e4a75f3c-7848-4470-82fa-b03e20433dcd` at `2026-09-17T05:25:46+00:00`.
SHA-256: `94705788cbba3813fa5d7ad447da4819b79eb677a45a63d4199aa693f0a5e1a0`.
This is after the paid bribe and before freeing prisoners. Older saves create
independent party branches through the existing load behavior; save contents were
not edited. The original progressed party and independent fresh party remain intact.

## Earned features, equipment and persistence

- Ada used Second Wind, Action Surge and Savage Attacker; Champion criticals
  occurred after earned level three. Shade's directional Sneak Attack both applied
  and correctly failed to apply in ordinary fights. Cunning Action and other
  supported features remained bounded by the F1 contract.
- Ember used Innate Sorcery. At earned level three, Quickened Magic Missile spent
  two points, Empowered rerolled the chosen low die for the third point, and an
  Action Fire Bolt remained available. Recorded state shows zero Sorcery Points,
  both actions spent and the original spell selections preserved.
- Dawn used healing slots and Divine Spark; Life's Healing Word rolled `2d4+5`
  (including Disciple of Life), restoring seven missing HP from a nine-point roll.
- Shade used the earned Wand of Magic Missiles through Fast Hands: one charge
  (7 → 6), Bonus Action spent, normal Action retained and used for a weapon attack.
  Bearer, charges and subclass choices survived save/load, departure and restart.
- Strongbox tools succeeded on the first route; the crypt trap disarm failed and
  caused its stated damage. Emergency Studded Leather was collected, transferred
  to Shade and equipped. Ada configured a shortbow second set and switched during
  combat: attack profile changed and the Action was spent.
- Capacity check used only existing carried equipment: moving Ada's spare gear
  brought Ember to 138/150 lb; transferring Dawn's 29-lb pack was rejected with
  `The recipient cannot carry that item.` The item stayed with Dawn. This is an
  actual inventory overflow check; exhaustive full-party loot-source overflow is
  supplemental isolated browser coverage, not claimed as a fresh-route occurrence.

Save/load comparisons cover complete durable combatants (HP, slots, points/uses,
Hit Dice and conditions), inventory, equipment, currency, flags, quests, XP, party
level and advancement choices. The final real restart used a progressed party
with six wand charges, not a fresh/full-resource baseline: all twelve comparison
groups passed, including the wand and advancement views. Combat itself remains
ephemeral; recovery is from the last exploration checkpoint.

## Problems found, repairs and assessment

1. The creator had no controls for the two standard languages, so the exact F1
   quartet could not be authored normally. Added Common + two backend-listed
   language selectors, duplicate prevention and Rogue-language conflict clearing.
2. Kessel's legacy Undertow survived encounter completion. Clear its encounter
   drowning/hold while preserving a separate source-owned restraint.
3. Ilve's authored positive-HP treatment could leave the zero-HP unconscious
   source behind. Reuse source-aware consciousness recovery, preserving unrelated
   magical sleep, Prone and the weapon-retrieval requirement.
4. Dropped weapon coordinates referred to a prior arena. Durable/arena copies now
   clear that coordinate while retaining the requirement to retrieve the weapon.
5. Vex effects from one source against two targets shared a React key. Effect IDs
   now include the marked target.

No encounter statistics, rewards, deadline or rest prices were changed. The Mill
is survivable at level one with the available rests but currently provides no XP;
it cannot introduce subclasses. Hollowbeck's longer combat route reached level two
earlier than the tailings/name route, which stayed level one through the rats.
Both reached level three only after settlement. First-route rests and travel
reached day five; the crowbar/bargain route finished on day three. This demonstrates
a workable margin for those routes, not a statistical difficulty assessment.

**Remaining recovery limitation:** an all-down party with stable survivors stays
in combat for the implemented 1–4-hour natural recovery; the UI has no fast-forward
or abandon-to-checkpoint action and blocks Load during combat. Backend-restart
recovery works, but this is poor player ergonomics. It is explicitly deferred for
a separately agreed recovery/abandon flow, not hidden by calling this a terminal
wipe or by modifying death rules. General source-overflow permutations, every
level-three feature combination and level-four playthroughs are not certified here.

## Validation

- Seven new targeted regressions cover Undertow victory/wipe cleanup, independent
  restraint, authored healing with/without magical sleep, old weapon coordinates
  and unique Vex effect IDs.
- `scripts/verify.py --browser`: **passed**; **1,140 backend tests passed, three
  skipped**, repository/asset checks, fresh frontend types, zero-warning lint,
  frontend assertions and all eight isolated browser checks passed.
- Official Playwright screenshots were opened and inspected: language selectors,
  Kessel combat in the first session, and the final peaceful Mill presentation.
  Final local images: `tmp/visual-checks/f5-creator.png`, `f5-kessel.png`,
  `f5-ending.png`. Duplicate-language options were checked after React settled.
- Hosted Verify must be checked for the exact pushed commit; the task's final
  response supplies its commit and run link. A prior green run is not evidence
  for this revision.

Rules-derived build/recovery behavior refers to Character Creation → Choose
Languages and Dropping to 0 Hit Points / Unconscious in `rules/SRD_CC_v5.2.pdf`.
See repository `NOTICE` for the required SRD 5.2 attribution and CC-BY-4.0 license.
