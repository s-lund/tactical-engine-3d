# V7 runtime mixin dispatch and source-owned outcomes

A preparation integration test exposed a concrete MRO error: changing the
existing `class DistrictSession` to inherit a new mixin did not install its
execute/start/guard/preflight behavior because the existing class already defines
those methods. A real failed EncounterCheck loaded from a named pending save
recorded a failure but stayed in exploration.

Keep the original interpreter methods in `_DistrictSessionBase` and expose
`DistrictSession(DistrictV7OperationsMixin, _DistrictSessionBase)` so real new
hooks run first and `super()` preserves old behavior. The fix remains in the
ignored shared review packet until Root integrates/reproduces it. No production
shared file was changed by this worker. Actual API construction, middleware
duplicate/stale decisions and fresh-process named-save replay verify ordering;
shape/static checks alone could not catch it.

Root's separate review also found the module-first circular import: the new
module imported district helpers before defining its class while the staged
district imported that class at module end. Keep Work only under TYPE_CHECKING,
with future annotations, and import actual IntentError/condition lazily inside
the methods that need them. Both fresh-process import orders now pass alongside
the actual API/save snapshot probes (six total).

The base peaceful effect also resets every encounter actor to alive. The new
typed check success must preserve actual dead/unconscious/departed outcomes from
the reviewed G1 source while invoking the existing one-time reward primitive.
Its sole outcome consumer does that directly; no source creature or validation
projection is substituted. Dark-check full-interval fuel is proved before time;
the exact last fuel round can expire on completion without requiring a second
interval. Post-time actual eligibility/target/latch/reward revalidation remains.

Existing campaign State6 serialized checks, all-null milestone claims/statuses
and latch flags without failure. Consequently campaign_state remains unchanged.
The absent source-required shared object Attack-round consumer is an explicit
remaining dependency, not a reason to invent an object-only roll/counter.

Rules reused: Ability Checks page 6, Fighter → Tactical Mind page 48,
`rules/SRD_CC_v5.2.pdf`; native Giant Spider/deployment/resource consumers.
See repository NOTICE. This is diagnostic feature evidence, not fresh imports or
earned/player/visual acceptance.
