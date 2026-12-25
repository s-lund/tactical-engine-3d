# Frozen provenance retains literal paths as well as text digests

A source's text digest and its provenance path answer different questions.
Copying exact UTF-8/LF content to a new frozen packet can preserve the digest
while necessarily changing the literal repository-relative path. Original
authoring locations, basenames and current-working-directory paths cannot stand
in for the released manifest value. Equal digests do not merge distinct inputs.

Packet revision 7 therefore preserves the 39 prior Source IDs and byte content,
uses whole literal v7 packet paths in every manifest/procedure row, and adds the
published generic Guide7 as the fortieth input. Its narrow instruction repeats
all released `(id, path, sha256_lf)` triples and the row count. Static inspection
of the approved CLI shows the existing membership comparison checks path/digest
pairs and count; Source ID preservation remains a separate authoring obligation.
No validator or schema was changed.

Copy raw Git blobs with newline conversion disabled, then check raw and LF
digests independently. Derive the inventory from actual files and exclude its
own receipt: this packet has 45 inventory rows and 46 public files including
the receipt. Private evaluator metadata remains outside the public packet.

Writer and same-agent review: delegated Codex `botanical_packet_v7`. Root's
independent exact-byte review is pending. This records a provenance preparation
lesson, not a candidate defect or evidence of generation/runtime acceptance.

See [the preparation record](../docs/adventures/blackmarsh/BM26B_BOTANICAL_PACKET_V7_PREPARATION.md).
