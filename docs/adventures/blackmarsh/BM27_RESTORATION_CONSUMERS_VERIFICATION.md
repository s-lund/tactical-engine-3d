# BM27 Sorcerous Restoration consumers

Status: separately reviewed actual backend consumers, locally verified for publication
on `codex/blackmarsh-restoration-consumers`. Publication base is
`83444205859edd5ed6418a91b98c943eaf7875f1`, whose exact
[Verify run](https://github.com/s-lund/tactical-engine/actions/runs/37130779558)
passed. Only the reviewed Restoration hunks are applied to that newer base;
already integrated Aid and other operations are preserved.
Actual writer: BM25q (`/root/bm25q`). Publication worker:
`/root/restoration_publication`. Separate source/code/editorial reviewer:
coordinator (`/root`), accepted before publication. Rendered and earned-player
acceptance remain separate coordinator work.

## Source and contract

Read Sorcerer → Level 5: Sorcerous Restoration (p66) and Rules Glossary → Short
Rest (p187) in [rules/SRD_CC_v5.2.pdf](../../../rules/SRD_CC_v5.2.pdf).
Canonical PDF SHA256:
`cf18e1f88a360646940b6fada63fd1bd04c1c02581ca668a9115c2f4577bf8aa`.
The unchanged approved helpers and durable resource fields are described in
[BM27_CS_VERIFICATION.md](BM27_CS_VERIFICATION.md). See [NOTICE](../../../NOTICE).

| Property | Accepted value or scope | Source |
| --- | --- | --- |
| Identity | Sorcerous Restoration; `sorcerous_restoration`; class feature | pdf / common-sense machine ID |
| Class and level | Sorcerer level 5; existing supported Draconic Sorcery slice and canonical class-kit eligibility | pdf / user bounded class scope |
| Access | Class feature after actual completed Short Rest; no spell preparation/selection | pdf |
| Economy | Optional recovery; no Action, Bonus Action or Reaction spend | pdf |
| Slots/components/ritual | n/a; class feature consumes no slot, components or ritual | pdf |
| Concentration/duration | No new concentration or timed effect; regain chosen expended points immediately | pdf |
| Uses | One positive use until completion of a Long Rest | pdf |
| Amount | Up to half Sorcerer level, rounded down, capped by actual expended points; supported L5 choice 1 or 2 | pdf |
| Clock | Reuse existing completed authored Short Rest, advancing 600 engine rounds; recovery choice advances no clock | pdf / user existing rest adaptation |
| Target/shape/range/origin | Self, actual resting personal hero; no grid targeting, radius, LOS or line of effect | pdf |
| Max targets/friendly fire | One owner per choice; others unchanged; friendly fire n/a | pdf |
| Resolution/attack/save/DC/crit | Automatic legal recovery; attacks, saves, DC and criticals n/a | pdf |
| Damage/heal/temp HP | n/a; no damage, HP, maximum HP or temporary HP change | pdf |
| Conditions/forced movement/terrain | n/a; no status or geometry change | pdf |
| Defenses/cover | n/a; no damage or attack | pdf |
| Preview | Backend existing Service intents or legacy World action IDs expose only positive legal amounts | common-sense / reviewed adaptation |
| Cancel/Skip | Existing Finish Short Rest or ordinary departure closes the choice window without marker or point spend; later completed rests may offer again until positive use | pdf optional benefit / reviewed adaptation |
| Art/reuse key | Rest-service presentation; no map travel, impact, persist or combat pose. Dedicated feature control/icon binding and actual HUD check remain coordinator-owned | common-sense / user exclusive UI ownership |

Interaction checklist: already-full SP, malformed/missing resource, unsupported
class/subclass, level below 5, dead or zero-HP owner and already-used marker yield
no recovery control and refuse without spending. Full HP is irrelevant. No new
Incapacitated or turn-action gate applies. Unrelated conditions, concentration,
slots, HP and other heroes remain intact. Areas, scenery, footprints, ranged
Disadvantage, overlapping spell areas and enemy combat AI are n/a because this
is an owned rest-window benefit. An adventure tag cannot grant eligibility.

## Actual ownership and transport

Only Restoration hunks in six assigned files change:
`adventure/district_services.py`, `adventure/district.py`, `campaign_player.py`,
`campaign_api.py`, `campaign_api_models.py`, `adventure/world.py`.
The shared helper `srd/c5_sorcerer.py`, durable schema and rest clocks stay intact.

The strict campaign intent is
`{type: "sorcerous_restoration", hero: string, amount: integer 1..2}`.
`RestView` remains byte-for-byte unchanged. Backend Service intents supply each
legal amount. `/campaigns/{id}/intent` dispatches through the actual revisioned
DistrictSession transaction with `rest_choice=True`; storage CAS failure rolls
back the resource/marker change. The real owned rest window and living hero are
checked before `use_restoration` changes anything.

Legacy World actions are `short-rest:restoration:{hero}:{amount}`. Existing
`WorldSession.do` admits only the actual available action ID; the handler also
rechecks the owner/window and calls the same helper. No client amount arithmetic
or new decline flag exists. Positive recovery of 1 uses the marker even when 2
could have been chosen. Finish/departure spends neither points nor marker.

Coordinator UI request: add the strict Intent union variant, group the new
Service with actual rest choices and forward its exact backend intent/revision.
Do not add caps or independent eligibility in React. Check dedicated feature
control/icon binding, ordinary Use 1/2 and Finish/departure Skip in the rendered
campaign and legacy presentation. The coordinator reviewed the actual source,
code, labels and outcome text separately and accepted the current copy. This
publication preserves it. The dynamic Python messages remain outside the current
text-catalog consumer; no catalog-migration or rendered-wrapping claim is made.

## Local evidence

The reviewed source packet was prepared from the earlier exact green caster base
`0d9de35a480b3406099b63ab94a2492de5f4c5a7`. It contains 333 committed inputs,
with immutable archive/input hashes. Its original manifest and review packet are
preserved without edits or refreshed pins. Manifest raw SHA256:
`5eea0a75d84371ecfd5c5823e18afc0615b0a1e0dcdc9e818eb2432c5b642940`;
normalized owned diff SHA256:
`53a8e4b4e9b4a7bcfaa0c4668e1ed45170bdf16f0ec94241415b22adb569f1c5`;
unique test SHA256:
`e5cac63bfc87083dd0fd1c988e4ccef247ed629c8dfb5e88b50c502b13fbf991`.
Only the six assigned Restoration source hunks, unique test, this evidence and
task prompt are runtime/test/evidence publication changes. The coordinator also
reviewed and released ownership of the one additive v3 freeze-release record
described below. No live services, oracle, botanical
candidate, or original retained data were used for these runtime probes.
Synthetic L5, XP6500 and spent SP are explicitly diagnostic fixtures, not
earned-player evidence.

The first unique test run was 23 passed / 2 failed (33.09s). Both failures were
invalid probe setup: World read normalization correctly reconciled Draconic
passive HP levels and the authoritative party HP mirror. The tests now normalize
their starting fixture and mirror before taking refusal snapshots. No engine
change was made for these fixture failures.

The writer's final actual unique/rest/helper suite passed **81 tests in 36.95s**.
The coordinator independently ran the immutable actual source and passed
**81 tests in 44.14s**. The publication worker ran the same suite in the final
newer-base checkout and passed **81 tests in 42.68s**, including
genuine campaign API dispatch, strict 422 rejection, unknown/closed owner 400,
stale API 409, two independently resumed owners with real storage CAS and exact
rollback, completed rest time, Use 1/2, Finish/departure Skip, reopen until use,
Long Rest reset, canonical class/subclass refusal and no invented action or
Incapacitated restriction. Fresh subprocesses resume campaign and legacy open
windows, use recovery, restart again and refuse reuse. A real named manual save
loads in a fresh process onto a distinct branch, retaining the old save payload
and original campaign while its own recovery differs. No resolver or store is
mocked.

Publication focused command: `uv run --project engine-backend --locked --group qa
python -m pytest engine-backend/tests/test_bm27_restoration_consumers.py
engine-backend/tests/test_short_rest.py engine-backend/tests/test_bm27_cs_features.py
-q`. Its log is `tmp/restoration-publication/focused-final.log`. The separate
coordinator log is `tmp/blackmarsh-parallel/coordinator/restoration-independent-v1.log`
in the retained main workspace. The unique test bytes match the reviewed pin.
Final self-contained root verification passed. Exact publication-commit hosted
Verify is pending at the time of this pre-commit source record. Terminal hosted
status, full SHA and run URL accompany the final publication handoff; the
publication base's older green run does not certify these new consumers.
Frontend transport/rendering and reviewed integration remain coordinator-owned.

The first full root run is retained as
`tmp/restoration-publication/root-verify-attempt-1.log`: **2 failed, 2,761 passed,
3 skipped in 1,128.32s**. The only backend failures were the existing BM17/BM18
freeze-release tests. The root v3 freeze gate also failed for the same missing
release of `engine-backend/adventure/district_services.py`. Every other root gate
passed, including 906/906 image decodes, source/schema/inventory checks, fresh
frontend types, zero-warning lint and all eight frontend assertion suites.

The coordinator reviewed the exact additive proposal before releasing ownership
of [candidate-contract-v3-bm29c-restoration-release.json](candidate-contract-v3-bm29c-restoration-release.json).
It supersedes the current BM29b World v3 release, retaining all 12 prior released
paths and historical hashes and adding only `district_services.py` with original
frozen LF SHA256
`6441658cdf7917402339da333e0e9b3597d369e86f43b9b41b222aac9b3eae6e`.
That is also the actual publication-base source hash; the six reviewed added
lines yield LF SHA256
`651546951cb73e353a619f160d50850ea0fcb3cfdaa0241f05b72cf5a5cdeef8`.
The exact new record's raw SHA256 is
`10e913a5464eaacec6110491916ea7f37848869701e93afa878bb2a30860db1b`.
Original freeze/prior release bytes and all maintained tests remain unchanged;
no hash was refreshed to clear the gate.
The unchanged release validator passed all 13 recorded paths, and the two exact
maintained freeze regressions then passed **2 tests in 2.34s**. Logs:
`tmp/restoration-publication/release-check.log` and `release-regressions.log`.

Git's Windows apply converted the new unique test to CRLF. Its LF-normalized
bytes matched the immutable test throughout. With coordinator approval, the
publication worker restored the packet's original LF bytes before final checks;
its raw SHA256 now matches the immutable test pin above. No test behavior changed.

Final command: `uv run --project engine-backend --locked --group qa python
scripts/verify.py`. It passed with **2,763 backend tests passed, 3 skipped in
1,108.60s**, 906/906 image decodes, every reviewed-text, source/coverage,
schema/freeze, asset, fixture, capability/spell-inventory and adapter gate,
fresh Next route types, TypeScript, zero-warning lint and all eight frontend
assertion suites. Final log: `tmp/restoration-publication/root-verify-final.log`.
Local browser or battle-map operations were reserved for the coordinator; this
backend worker performed none and makes no visual acceptance claim.

The final ownership/hunk audit confirms exactly ten authorized paths: the nine
original assigned paths plus the separately approved new release record. All 43
changed source lines match the reviewed diff exactly; the original manifest,
unique test and exact approved release pins match. All five local documentation
links resolve and diff whitespace checks pass. No campaign-state or candidate
schema, shared workflow policy, generated inventory, roadmap, frontend,
asset-index or original retained data changed.

## Remaining acceptance

This preparation does not certify ordinary rendered controls, final feature
icon binding, genuine earned-quartet L5 recovery, affected old-save runtime
journeys or the BM33 player gates. Original BM23 immutable saves remain source
material; their migration acceptance uses separate disposable copies. Schema5
and JSON2 already carry the marker; this step adds no fields, record versions,
historical defaults or reset policy.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”)
by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD
5.2 is licensed under the Creative Commons Attribution 4.0 International License,
available at https://creativecommons.org/licenses/by/4.0/legalcode.
