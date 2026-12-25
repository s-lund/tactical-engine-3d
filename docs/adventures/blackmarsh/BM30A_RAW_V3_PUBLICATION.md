# BM30a: publication of the five original rejected v3 imports

4 October 2026. Coordinator reviewer: `/root`, independent byte review of each
producer publication. Integration base: `6d040625f03f984fac9adf255f6298c7ddcd380b`.

All ten files below are the exact original raw outputs captured before parsing.
Root compared each published Git blob byte-for-byte with its preserved original
and checked that each producer commit contains only its two reserved files.
The [machine receipt](imports/botanical-v3/raw-publication-receipt.json) records
the full commit, raw SHA-256, size and path for every file.

| Run | Published worker SHA | Retained output | Original gate result |
| --- | --- | --- | --- |
| 01 | `75a809c02bd27d560a14d5aa0f37a54cb2ca879e` | [candidate](imports/botanical-v3/trials/procedure-v3/run-01/candidate.yaml), [report](imports/botanical-v3/trials/procedure-v3/run-01/generation-report.md) | Static validation passed; castle ownership/composition failed. |
| 02 | `251029c87d8d21b51d799f95933e52ed3ca2253d` | [candidate](imports/botanical-v3/trials/procedure-v3/run-02/candidate.yaml), [report](imports/botanical-v3/trials/procedure-v3/run-02/generation-report.md) | Two static failures: container name and null cache binding. |
| 03 | `f116d5fa3d4d4ac2b5fb3b1aaae84f8d6dd707d8` | [candidate](imports/botanical-v3/trials/procedure-v3/run-03/candidate.yaml), [report](imports/botanical-v3/trials/procedure-v3/run-03/generation-report.md) | Five static failures: name, lock, force, method/adaptation and cache time. |
| 04 | `a5df11e2165e3600bea2a27716db46c7e8810739` | [candidate](imports/botanical-v3/trials/procedure-v3/run-04/candidate.yaml), [report](imports/botanical-v3/trials/procedure-v3/run-04/generation-report.md) | 120 static failures from null Message.when values. |
| 05 | `253fb87c447470b39cd247ce86d06effa04c9296` | [candidate](imports/botanical-v3/trials/procedure-v3/run-05/candidate.yaml), [report](imports/botanical-v3/trials/procedure-v3/run-05/generation-report.md) | Quest self-transition refused; rejected unchanged. |

Each worker independently ran full default local Verify before publishing its
opaque two-file delivery. Root integration is documentation/history only:
exact blob/hash checks, allowlist review, local links and staged whitespace.
The integration changes no engine or evaluated packet, and does not parse,
repair or accept these rejected candidates. All historical gate failures,
source packets and private expectations remain unchanged. G2 remains open.

The previous implementation revision passed whole local Verify with 3,599
backend tests, three existing skips, all 936 image decodes and eight isolated
browser cases. That result describes the unchanged engine revision; it is
not a new implementation or player-journey certification for these files.

GitHub Actions remain disabled and waived by the user after exhausting the
account minutes. This publication claims no new CI run or hosted pass.
