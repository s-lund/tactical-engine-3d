# Candidate8 public wire guidance: inheritance is field-specific

The public schema/model audit exposed two documentation hazards without reading
an import result or evaluator outcome. A later guide can focus on new fields
and leave inherited required/list/text fields implicit; a same-named class can
also exist in multiple versions with different literal domains. Selecting the
highest-numbered class by name alone does not establish the type used by v8.

The concrete public example is `ResolveEncounter`: Candidate8's Effect union
selects `v1.ResolveEncounter` (`peaceful`, `combat`), while its encounter-status
reads and resolution-reward map also permit `departed`. The new guide records
that exact split; it does not widen the type, suggest an adventure substitute or
repair source/candidate bytes. Scene provides another inherited example:
`paragraphs`, `actions` and `on_talk` are lists with distinct item shapes, and
talk writes permit only own quest transitions and known-location reveals.

The documentation fix is an additive generic guide with focused shape tables,
exact inherited model pointers and semantic prose alongside the frozen schema.
An exhaustive export/model inventory is retained only in ignored review evidence
to avoid duplicating the schema in the public guide. A
static text-only declaration check traces all 45 root properties and 131
definitions, including requiredness, without importing backend models or
executing runtime/tests. Optional representation and source-required content
remain distinct. Exact inspected public files and pins are recorded in
[the preparation record](../docs/adventures/blackmarsh/BM30A_GUIDANCE_V6_PREPARATION.md).

Writer and editorial reviewer were the same delegated Codex worker in separate
passes; Root provides independent integration review. Local documentation checks
do not establish new candidate validity, source fidelity or gameplay acceptance.
The separate fresh-generation procedure and withheld expectations still require
Root's review/freeze/dispatch. Historical source and evidence bytes stay intact.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
