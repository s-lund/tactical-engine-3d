# Botanical v6 preservation-review learning

6 October 2026. Writer and reviewer: delegated Codex
`botanical_v6_expectations_review` agent, in a separate expectation-review role
from the guidance/packet producer.

The strict preservation comparison passes: only authorized review metadata and
source-membership changes occur. Rehashing retained parents before reviewing the
new source membership prevents a metadata update from concealing a change to
inherited behavioral requirements. A matching source list does not establish
runtime admission or release readiness.

A first exact Git read of the long Guide6 revision/path failed on Windows with
`Filename too long`. That error did not prove the blob absent. Repeating the same
read with `git -c core.longpaths=true show <commit>:<path>` succeeded, and its bytes
matched the approved source. Preserve the initial failed check privately, then
record the completed byte comparison; do not turn a platform path error into a
publication defect.

Source-origin provenance and packet-copy provenance use different path domains.
The preserved origin path identifies where a source came from. The
`packet_copy_provenance.packet_path` row identifies its released location.
Membership must compare the released paths while retaining source IDs/digests;
origin paths are not candidate source paths. Generation inputs and procedure
membership agreed exactly throughout this review.

The historical 34 executable and 16 dependency pin rows are unchanged metadata.
Reading or comparing them does not validate installed code, load dependency
prose, execute consumers or prove composition. Guide6 clarifies representation
without authorizing new expected source values. Root's separate private freeze,
installed checks and dispatch, and all runtime/player gates, remain required.

[Public review](../docs/adventures/blackmarsh/BM30A_BOTANICAL_V6_EXPECTATION_REVIEW.md)
and [prompt record](../prompts/2026-10-06-blackmarsh-botanical-v6-expectation-review.md)
contain no private paths, pins or expected values. No backend/test/browser/Actions
operation was used for this documentation-only review.
