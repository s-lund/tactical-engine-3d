# Authored botanical revision v1

19 November 2026. This is a separately authored revision of retained v10
run-02. Author/corrector and self-evaluator were `/root/botanical_v9_evaluation`.
Root independent review is pending. The user selected the authored delivery
route on 19 November, with approval sequencing published at
`4f8e96d1c1b6b37ee87261b5c6c4cfe2703a7235`.

The original candidate SHA-256 is
`8699db11e42a80507079e9341c141e39fe7337cb1d8a38294541929398e8a3c6`.
Its Git blob is `b8a1746fa2711c21c6c4f8ef92c8ab278655ed95`.
The final authored candidate SHA-256 is
`2e70210cdebbf31ba4343d1443919afd9a682b580644dd27c4bb263d6f83f332`.
The authored branch starts at published
`1dfe018b8dd2c6c19d2b19eafea06d4ae551ffe7`.
[Retained original](../botanical-v10/trials/procedure-v10/run-02/candidate.yaml),
[approved delivery option](../../BM30A_AUTHORED_PACKAGE_OPTION.md)

The eight changes below preserve all reward amounts, travel/action clocks,
geometry, location declarations, routes, approved text and profile fingerprints.
Every parsed field outside these changes equals the retained original.

| Change | Exact authored path | Before → after | Public authority |
| --- | --- | --- | --- |
| Report variant label | `$.rewards[8].variants[0].id`, `$.actions[12].resolution.result.effects[1].variant` | `resolved` → `reported`. Quest terminal status remains `resolved`, payout remains 0 XP / 40 gp. | G1 separate intervention report and reward table, manuscript reserve intervention, approved `bmb.annex.reported` response. |
| Fork running inspection | `$.actions[14].requires` | Admission plus unrepaired phase → admission. Native scout eligibility remains authoritative. | G1 both-bank inspection access and scout operation row. |
| Fork standing inspection | `$.actions[15].requires` | Same restriction removed. | Same source rows. |
| Glasshouse running inspection | `$.actions[19].requires` | Same restriction removed. | Same source rows. |
| Glasshouse standing inspection | `$.actions[20].requires` | Same restriction removed. | Same source rows. |
| Repaired far-bank paragraph | `$.scenes[46]` | Absent → ambient `bmb.fork.repaired` paragraph at the Glasshouse bank, requiring actual admission and repaired span phase. | G1 both-bank access, manuscript span selection and canonical paragraph context. |
| Apron background subject | `$.assets[1].subjects` | Apron plus Fork → Apron only. | Accepted G1-ASSET-APRON consumer scope and runtime one-room background contract. Fork reuse remains separately held. |
| Outdoor Annex request | `$.assets[6].visibility` | `revealed_interior` → `exterior`. | G1-ASSET-ANNEX outdoor brief, accepted Annex art scope and runtime layer check. Actual disclosure/admission/visit guards remain required. |

Exact source anchors are G1 **Graph, measured geometry and time**, lines 124–126,
and **Exact world actions**, line 149, for the four inspection declarations and
far-bank text. The scout primitive retains its existing hero, jump, endpoint,
speed and 20-round checks. Report normalization follows G1 **Existing actions
expressed exactly**, line 311, and **Reward contract**, line 338. It separates
the authored report-variant label from the quest's terminal status.
[G1](../botanical-v8/packet/docs/adventures/blackmarsh/BOTANICAL_CONTRACTS.md#graph-measured-geometry-and-time),
[manuscript span and reserve sections](../botanical-v8/packet/docs/adventures/blackmarsh/BOTANICAL.md),
[canonical paragraph and response contexts](../botanical-v8/packet/content/text/blackmarsh_botanical.yaml),
[native scout consumer](../../../../../engine-backend/adventure/botanical_operations.py#L137)

The presentation corrections follow G1 asset rows 563 and 568, the accepted
consumer table in BM31a, and `presentation_background_room` plus the background
layer check in the existing presentation validator. The author changed requests
only. Root owns guarded binding, repaired variants and unknown-Annex suppression.
[G1 asset briefs](../botanical-v8/packet/docs/adventures/blackmarsh/BOTANICAL_CONTRACTS.md#individually-releasable-asset-briefs),
[accepted environment scope](../../BM31A_ENVIRONMENT_ASSETS.md),
[presentation validation](../../../../../engine-backend/adventure/district_presentation.py#L215)

The header identifies this authored revision. All 43 declared Source triples
remain literal and ordered. No fresh source-only import or five-run acceptance
is claimed. [Review](REVIEW.md) and [verification](VERIFICATION.md) state the
remaining independent and gameplay gates.

Original Blackmarsh text and maps are by Robert S. Conley / Bat in the Attic Games,
2011, CC BY 4.0. The botanical district contains the reviewed authored additions.
See [source review](../../SOURCE_REVIEW.md) and repository NOTICE.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
