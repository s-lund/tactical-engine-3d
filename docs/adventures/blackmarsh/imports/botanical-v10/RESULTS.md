# Botanical v10 bounded rejection

15 November 2026. **The all-five import gate is rejected.** The exact released
Candidate8 CLI rejects untouched run-01 at `$.quests[4].required_success`.
That quest is `quest.bmb.annex` and its required-success list is empty.
The frozen Quest schema requires at least one entry.

The native error is `too_short` at `quests.4.required_success`, reporting zero
items against the minimum of one. The declaration in the original candidate,
the frozen JSON Schema and the native Pydantic model independently agree with
that diagnostic. The candidate remains literal.

This nonempty cardinality requirement predates v10. A guidance clarification
can remind authors to retain at least one source-owned success reference for
each Quest. It requires no new gameplay decision.

| Initial | Strict static CLI | Full composition | Full semantic acceptance |
| --- | --- | --- | --- |
| run-01 | rejected, empty required-success list | blocked by static rejection | incomplete, uncertified |
| run-02 | passed | passed | incomplete, uncertified |
| run-03 | passed | passed | incomplete, uncertified |
| run-04 | passed | passed | incomplete, uncertified |
| run-05 | passed | passed | incomplete, uncertified |

The schema check passes. Every candidate retains the exact ordered 43 Source
triples. The four complete compositions use the unchanged Candidate8, approved
packet catalog and actual opening@1, undercastle@3 and lower-works@1 dependencies.
Each merged botanical catalog has 206 assets and eight profiles.

All five raw candidate/report pairs, their actual native generation streams and
the actual parent dispatch were preserved before evaluation. Originals and
evaluation copies match. All 625 recorded inputs remain unchanged through
evaluation and publication review. The actual private freeze matches its
reviewed proposal and review receipt.

Root accepted this decisive static rejection and stopping exhaustive mapping.
Full Source and private expectation-family semantic mapping remains incomplete
for every run. The precise schema rejection prevents all-five acceptance.
Static and composition passes alone confer no individual semantic acceptance.
Actual runtime, visual, persistence, earned-player and BM33 gates remain open.

Root owns separate publication of the ten unchanged initial files and review
and integration of this evidence. Actions is waived by the user, and there is
no hosted Verify URL.

[Machine results](evaluation.json), [verification](VERIFICATION.md),
[untouched run-01](trials/procedure-v10/run-01/candidate.yaml),
[frozen schema](../botanical-v8/packet/docs/adventure-candidates/v8.schema.json),
[procedure](procedure-v10.json) and [release](../../BM30A_BOTANICAL_V10_RELEASE.md)
record the bounded result.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
