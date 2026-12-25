# Blackmarsh G2 preparation: executable ROOT and raw source identity

3 October 2026. Actual preparation/review passes: `/root/g2_freeze`; independent
coordinator review: `/root`. This step generates no candidate and reads no
evaluation authority.

The existing freezer resolves every row against the executable repository ROOT,
not the manifest directory or an external `--text-root`. A packet kept elsewhere
would hash the wrong path or refuse. The preparation places all 19 approved source
copies within the full World3a checkout and gives candidate sources their exact
repository-relative packet paths. All 34 executable rows resolve to that same
unchanged checkout, supplemented by the whole executable commit/tree pin.

Windows working files can have CRLF raw bytes while approved Git blobs contain
LF. Historical review raw hashes and the freezer's LF hashes are distinct facts.
The preparation preserves approved blob bytes, uses packet-local `-text`
attributes, records original held raw/Git/LF metadata and verifies the original
catalog's 194 asset fingerprints and eight profiles without rewriting them.

`check_freeze` reads UTF-8 text for every row. The canonical rules PDF therefore
has separate `sha256_raw` authority metadata outside the textual rows. Its exact
raw SHA256 remains `cf18e1f88a360646940b6fada63fd1bd04c1c02581ca668a9115c2f4577bf8aa`.
No SRD rule is reinterpreted: generation imports the already reviewed G1
adaptation of `rules/SRD_CC_v5.2.pdf`.

The v6 CLI supports `schema` and `static-validate`; static output cannot certify
composition or runtime admission. The preparation supplies the real
`composition_current.Package.of` / `compose` API recipe for later evaluation
with pinned earlier packages. Five fresh contexts require exact allowed source
reads and access transcripts; shared tools/filesystem do not imply physical
isolation. Preserve untouched raw output before every evaluation and retain
failed trials when changing the procedure.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
