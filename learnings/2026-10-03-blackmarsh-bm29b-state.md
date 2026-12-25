# BM29b-STATE: one actual Roll authority without a circular import

New botanical durable records reference the existing district Roll. Importing it
from `district_state` would form a cycle when that module imports the new records
as children of State6. Move the unchanged shared Model/Roll declarations to
`district_record_base`, then re-export the same classes from `district_state`.
The new helper imports that shared base. The legacy record shape and config stay
unchanged; strict raw nested Roll validation belongs only to the new RepairAttempt.

A real cross-module identity/model-dump/object-reuse probe confirms no independent
Roll authority. Strict record probes preserve failed attempts and actual prepared
revision history, terminal repair success and Web destruction tombstones. Their
standalone green result does not prove contextual State6 migration or runtime
source ownership. The historical frozen district-state path also requires a new
explicit release record, preserving the older hashes and releases.

Source: reviewed G1 typed durable-state contract; SRD_CC_v5.2.pdf Giant Spider
pages 350–351 and Breaking Objects pages 177–178. Worker `/root/bm25a`;
coordinator separately reviewed the exact packet/import correction.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
