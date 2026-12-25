# Actual Mass Healing Word consumer

Implementer, source reviewer, writer and visual reviewer: coordinator `/root`.
Writing and editorial review were separate passes by the same agent; no
independent model review is claimed. This step builds on exact-green caster
`0d9de35a480b3406099b63ab94a2492de5f4c5a7`
([Verify](https://github.com/s-lund/tactical-engine/actions/runs/37126430361))
and the separately reviewed G0-L arithmetic/source contract. See the full
[consumer contract](C5_MASS_WORD_CONSUMER_CONTRACT.md).

## Source and actual behavior

The canonical entry is Mass Healing Word p148, with Disciple of Life p40 and
Regaining Hit Points/Death Saving Throws in
[rules/SRD_CC_v5.2.pdf](../../../rules/SRD_CC_v5.2.pdf); see [NOTICE](../../../NOTICE).
The actual catalog, ordinary cast dispatch and existing multi-confirm controls
now admit up to six distinct living seen creatures within60feet, including the
caster, allies and enemies. One common2d4 plus spell modifier, including the
Life bonus once, is capped against each selected creature's current missing HP.
One third-level slot and the Bonus Action are spent on legal confirmation.
The Action, prior Concentration and temporary HP remain intact.

Whole selected-set no-op, dead/scenery/unseen/out-of-range/duplicate/seventh
targets refuse before dice or resources. A mixed legal set may include a full
or healing-blocked recipient receiving zero. Healing a living zero-HP creature
uses the existing consciousness recovery; Prone and spent turn resources remain.
The source-owned paid/effective slot context and ordinary ownership checks are
reused. Unimplemented required spells have no placeholder catalog entries.

## Checks actually performed

The focused actual Mass Word/source Life/shared casting/cleric suite passed
**142 tests in11.58s**. It checks common-roll/capped recipients, one slot/Bonus
Action, zero-HP recovery, refusal before RNG/payment, free preview/toggle/cancel,
last-slot behavior, dynamic HUD arithmetic and retained Concentration. The
capability and importer inventories were regenerated through their real CLIs.
The new disposable diagnostic QA case is included in the generated fixture
catalog; all46 named cases and86 aliases passed its check.

The sole coordinator used one isolated QA pair at3042/8042, real backend state,
official Playwright MCP and native mouse clicks on projected ground tiles.
Synthetic Life5, placed units, explicit spent resources and deterministic rolls
are diagnostic fixtures, not earned advancement. Actual controls selected self,
fighter and living downed rogue. Selecting and ordinary Cancel kept both slots,
Action and Bonus Action unchanged. Repeating selection and Confirm healed each
by12: caster10→22, fighter10→22 and rogue0→12. The third-level slots changed2→1;
Bonus Action became spent; Action stayed ready. The rogue retained Prone and all
three spent turn resources. Actual frontend playback settled every healing beat.
No direct cast API or fabricated result replaced these player-control clicks.

The coordinator personally read the preview, selected-set and resolved PNGs,
then corrected a misleading shared `To hit` prefix to `Targeting` and read its
rebuilt actual preview and all four yaw views. The dedicated accepted icon,
portraits, gold target rings, resource labels, downed recovery and held caster
pose appeared coherent. The first preview remains retained separately from the
corrected one. An invalid browser wait expression after Confirm failed in the
probe; actual state subsequently confirmed successful settlement, without a
second cast. Initial rotation assertions used the wrong clockwise sign; actual
yaw metadata was read and captures corrected. These were probe mistakes, not
engine failures. PNGs are in the integration checkout's ignored
`tmp/visual-checks/c5-mass-word-*.png`.

The new dynamic spell description and cast/heal messages were reviewed against
the writing guide and their source numbers. `Targeting` describes the existing
backend-fed target summary for attacks, saves and automatic healing without
implying an attack roll. These Python/frontend consumers are not yet catalog
consumers; no frozen legacy-inline allowance was added or changed.

Final self-contained root verification **passed**: 2,378 backend tests passed,
three skipped in 1,067.52s; all 906 images decoded; source, schema, freeze,
inventory and fixture checks passed, as did fresh Next types, strict TypeScript,
zero-warning lint and all eight frontend assertion suites. The retained log is
`tmp/mass-word-root-verify.log` in this checkout. Own commit/push and exact-head
Verify remain pending. Reviewed integration receives its own complete
verification and hosted exact-commit result.

## Remaining gates

Measured gallery sight/footprint spell reach, actual named persistence and
earned Life5 use remain part of the combined later gates. Revivify, Fear, Fly,
Fireball and real botanical admission/operations are separate unfinished work.
This step does not certify G3/G4/G5 or BM33. Retained original BM23 sources and
all four accepted BM24 decisions remain unchanged.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”)
by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD
5.2 is licensed under the Creative Commons Attribution 4.0 International License,
available at https://creativecommons.org/licenses/by/4.0/legalcode.
