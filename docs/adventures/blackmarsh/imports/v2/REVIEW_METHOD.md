# Evaluator method for retained revision-2 imports

Carried forward from the first trial's method, defined from the frozen
oracle/contracts before that trial's generator output was read.
This file and all evaluator tooling are excluded from the generator packet.

1. Hash each completed raw YAML and report before validation. Never repair or
   normalize that raw output. `evaluate_raw.py` retains CLI stdout/stderr/exit
   status, hashes and an inspection index with actual JSON-style field paths.
2. Inspect entity inventories, exactly seven bidirectional route pairs, correct
   sites/entry/lighting/map visibility, typed creature variant/loadout and all
   reward/check/rest/weight/time values against the frozen independent oracle.
   Different IDs require an explicit mapping, not a silent name substitution.
3. Identify actions by their effects and reviewed labels, not merely their ID
   names. For each result inspect the complete guard, intrinsic preconditions,
   time, check policy, quest writes, source writes, reward event and message guard.
4. Check observation counts 0/1/2/3 against offered/active/terminal survey states.
   Full, partial and abandon must be mutually exclusive. Settlement cannot alter
   the supplies quest, remove the charter or reopen the survey. Check the
   supplies offer/delivery after partial settlement and delivery before full.
5. Trace the route gates and guaranteed alternatives: exterior-only return;
   peaceful and combat access; full survey without store/light/check success;
   failed Investigation followed by manual clearance; store exit in darkness.
6. Inspect first-use and revisit presentation. Observation reread must be free;
   cleared rack text must replace uncleared text; removed supplies must not appear
   present; cache discovery prose requires actual discovery. History/reading/leave
   must not grant observations, rewards, terminal outcomes or interior discovery.
7. Inspect local start/callback ownership and confirmation. The same encounter
   event pays peaceful/combat resolution once. Dead-only declared gear, explicit
   precombat checkpoint and portable ownership are authored policies, not tested
   combat/save behavior.
8. Map all 22 cases to actual paths and a reasoned authoring finding. Runtime
   assertions (RNG, stale requests, capacity, persistence/restart, living-bearer
   eligibility, UI saving and old-save compatibility) remain unproven. Their
   candidate contracts can be present without an implemented consumer.
9. Retain schema/procedure omissions and generation defects separately. The
   complete five-run set fails acceptance if even one candidate fails. Do not
   feed evaluator findings into a current generator or reclassify a repaired copy
   as an independent generation. A revised procedure/schema starts a new set.

CLI validity does not determine the semantic result. Unreferenced catalog assets
are a review aid, not automatically an error: intended display may be a separate
quest/fact/document consumer. Conversely, a referenced string does not prove it
is shown in the right place or state.
