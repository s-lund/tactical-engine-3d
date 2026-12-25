# Aid expires once at the actual round endpoint

Aid107/Combining Spell Effects106 and Healing/Maximum0 (17),
`rules/SRD_CC_v5.2.pdf`; see NOTICE. Root implementation, independently read by
the measured-scene worker, 4 October 2026.

The earlier actor timer could expire a single Aid mirror without advancing its
retained sources. The real dispatcher now uses the aggregate source planner,
and elapsed combat/quiet clocks own the sole tick. Quiet native status/death-save
events occur at their existing interval start; Aid expiry occurs at its endpoint.
Preflight every source before moving the verified origin so maximum-zero death
can later use the actual native observer at the correct time.

Two focused failures came from an obsolete direct fixture: ScriptedRng exposes
remaining rolls rather than getstate, and cloned creatures shared a tile with
the caster. The guard properly rejected that physical setup. Retain the failures;
use the actual RNG queue and separate lawful creature tiles. The revised module
passed 41 checks without weakening runtime admission.

World's quiet simulation also used the real RNG for discarded sandbox scenery.
Use a private diagnostic RNG, clear its arena, then attach the actual resource
Units and rule RNG. This preserves genuine HP/status/resource ownership and
avoids unrelated quiet-time randomness.

The ordinary joins do not certify native corpse provenance, solid-top targeting,
Source quiet frames or final persistence/player acceptance. Those actual
consumers and combined checks remain required.
