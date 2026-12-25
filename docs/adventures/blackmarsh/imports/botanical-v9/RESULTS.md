# Botanical v9 bounded rejection

11 November 2026. **The all-five import gate is rejected.** All five untouched
initials pass the released Candidate8 static CLI and full dependency composition.
Independent source review finds an exact presentation mismatch in run-04.

In a lit Herbarium with an unresolved encounter and a visible living spider,
run-04 selects `bmb.herbarium.guarded` as the room description. Its first matching
variant wins over `bmb.herbarium.lit`. No separate paragraph binds that required
base. The reviewed manuscript requires the physical lit-room description, and
the catalog identifies the guarded paragraph as an additional warning.
Ordinary scene paragraphs can express that addition.

The exact paths are `$.locations[2].description.variants[2]` and the later lit
variant `$.locations[2].description.variants[3]`. The native frozen description
selector reproduces the missing base. The same diagnostic preserves both base
and warning for runs 01, 02, 03 and 05.

| Initial | Strict static CLI | Full composition | Full semantic acceptance |
| --- | --- | --- | --- |
| run-01 | passed | passed | incomplete, uncertified |
| run-02 | passed | passed | incomplete, uncertified |
| run-03 | passed | passed | incomplete, uncertified |
| run-04 | passed | passed | rejected, missing lit Herbarium base |
| run-05 | passed | passed | incomplete, uncertified |

The schema check passes. Each candidate retains the exact ordered 42 Source
triples. Full compositions use the complete Candidate8 and approved packet
catalog with opening@1, undercastle@3 and lower-works@1. All 619 pinned inputs
remain unchanged through static, composition and bounded semantic work.

Root accepted this decisive finding for bounded evidence. Exhaustive
Source/withheld-expectation mapping remains incomplete for every run. An early
detour-prerequisite concern was withdrawn after checking the native route and
party guards. It supplies no rejection finding.

Root separately published all ten literal initial files at `ff36e02`.
Actual runtime, visual, persistence, earned-level-five and BM33 acceptance remain
open. Actions are waived and there is no hosted Verify URL.

[Source manuscript](../botanical-v8/packet/docs/adventures/blackmarsh/BOTANICAL.md#herbarium-house--locbmbherbarium),
[catalog contexts](../botanical-v8/packet/content/text/blackmarsh_botanical.yaml),
[run-04](trials/procedure-v9/run-04/candidate.yaml),
[machine results](evaluation.json) and [verification](VERIFICATION.md)
record the exact scope.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
