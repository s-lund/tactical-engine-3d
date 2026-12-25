# Object-round replay must restore history as well as Work

The real API preparation probe forced an outgoing campaign projection failure
after a genuine object-round begin. Existing session middleware correctly restored
the old campaign Work/record/pending owner, but `manual.record_event` had already
reset the manual origin and appended the new typed begin event. The request failed
without any durable commit while replay history retained that failed operation.

`tmp/object-attack-v1/staged-response-v2.log` preserves this unsuccessful result.
The ignored exact `session_runtime.py` proposal captures actual manual origin/events
before a mutation and restores exact presence/content under the existing
no-durable-commit rollback guard. It creates no second event table or storage
version. The focused real API retry probe passes in `staged-response-v3.log`.
Production shared integration remains Root-owned.

Other resolved preparation findings: outgoing pending GameState needed the actual
playback epoch for normal acknowledgments; HP0 same-cell native projections had
to leave the real arena on ordinary settlement while retaining durable tombstones;
copied snapshot rebuilds must always start from pinned originals instead of applying
dispatch twice; actual ordinary optional replay must bind the same Work tables and
RNG rather than a deepcopy detached owner. Failed logs are retained. The new packet
also proves the native permanent-source tick exclusion through source death, quiet
time and named-save load; an HP5 object cannot expire because its marker has rounds0.

Printed basic Unarmed Damage uses an explicit profile from actual Unit Strength
and Proficiency (Unarmed Strike p190, `rules/SRD_CC_v5.2.pdf`). It keeps genuine held
gear unchanged and does not inherit weapon-only benefits. Existing Sap consumes
its next-attack marker through the normal primitive; that is attack bookkeeping,
not permission to apply a held weapon mastery property to a kick. Real source
cabinet success requires HP0 at completed round settlement (Breaking Objects p178
and Root-reviewed G1), preserving damage/collection separation.

Root's independent review found a second admission mistake: the held-weapon
drop guard preceded the basic body profile branch. A genuine Fear drop removes
the active held weapon but does not remove printed Unarmed Damage (Unarmed Strike
p190, `rules/SRD_CC_v5.2.pdf`). Coherent actual record/profile checks remain first;
the native body branch now precedes only the held-weapon drop refusal. An ignored
probe pins the exact green `f37a4f786d1e7819fdc07f07b7c07533b281a45e` Fear consumer,
uses its actual drop/reconciliation helpers, then exercises quiet time, native
source death, named-save fresh load and genuine body attack without changing
carried inventory or dropped-item obligations. Held/native and cabinet strikes
still refuse before RNG or Action spend. This proves the actual helper/consumer
boundary, not full Fear spell registration on the preparation base.

Implementation and evidence: `/root/g2_v3_contract_review`; adaptation/production
review: `/root`. The same agent wrote this internal record and reviewed its wording.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
