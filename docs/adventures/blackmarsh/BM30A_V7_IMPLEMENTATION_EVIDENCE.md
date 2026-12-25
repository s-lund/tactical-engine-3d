# BM30A candidate7 implementation evidence

Evaluator preparation only. This file, the invariant inventory and the tests are
excluded from source-only generator inputs. No candidate in this evidence is a
fresh independent initial import, source oracle or gameplay acceptance.

The implementation descends from `d3738a71e6ebe6d0e835a5a5ebc53eb256f3995f`
through the bounded review commit `dfa024e043e91c1a79b39c175cab99696f462282`.
That documentation commit's exact-head Verify run
[37140053762](https://github.com/s-lund/tactical-engine/actions/runs/37140053762)
passed before Root released the new implementation paths. Root separately
reviewed the source-preserving milestone/check boundaries and direct validation
design. Actual implementation/review agent: Codex `g2_v3_contract_review`.
Root's final production-source and integration review remains separate.

## Actual implementation

[candidate_v7.py](../../../engine-backend/adventure/candidate_v7.py) inherits all
strict candidate6 types and overrides only version/profile, Action's resolution
union and Encounter's alert latch. EncounterCheck remains a SkillCheck subtype;
actual model roundtrips retain that type and the inherited attempt identity.

[candidate_v7_validation.py](../../../engine-backend/adventure/candidate_v7_validation.py)
checks actual input directly. It ports the complete explicit v2 direct invariant
pass and v3–v6 additions into new functions, using only unchanged pure helpers
for tree traversal, exact registries, full geometry and owned-state restrictions.
It calls no old complete validator or projection, filters no legacy errors, and
neutralizes no reward, owner, effect, predicate or creature. The direct solver
evaluates actual predicates and typed consequences under its explicit optimistic
resource/import/light/party-level assumptions. It retains actual declared result
effects, required-success refusal and circular-gate diagnostics.

The [per-site inventory](../../adventure-candidates/v7-invariants.json) pins each
actual frozen v2–v6 validator's LF SHA256 and records source function, line,
predicate/error expression, direct target function/line, reviewed policy and
actual execution cases. There are 223 explicit error-call/accumulator sites;
this includes the solver accumulator missed by the first 222-site draft.
Additional immutable explicit runtime/helper raise boundaries are also listed.
Pydantic constraints remain inherited; the actual exported schema is checked.

The actual line-traced suite passed **341 tests**: the two new v7 test modules
plus immutable `test_bm26b_contract.py`. It executed **221/223** recorded
error-call sites. Isolated actual-input stage negatives explicitly cover
predicates shadowed by stricter earlier rejection in the complete checker.
Those stage probes never constitute an admission path. The two remaining sites
are individually explained:

- The old direct imported-site restriction has the candidate5 transitive-site
  policy. Actual dependency composition proves it. Static7 reports composition
  not performed; Root must dispatch version7 through that real check and test it.
- The defensive ceiling-clearance helper remains byte-identical. Valid surface
  heights are exactly 0/10 ft and a nonnull ceiling exactly 20 ft, so the actual
  schema already guarantees that inequality. A real height-20 model negative
  proves structural refusal before helper execution.

Differential negatives preserve frozen v6 generic/cabinet safeguards and frozen
v5 trap/import/text safeguards. Published hand-authored v5 development and
approved v4 mirror package shapes are re-versioned only in evaluator tests, with
explicit flat geometry for their actual creatures. No creature, predicate,
effect or event is substituted. Valid shape adapters pass separately before
semantic negatives run. None of the five retained raw botanical trials is used
as a positive, repaired candidate or expected-answer fixture.

## Local verification and immutable evidence

`uv run --project engine-backend --locked --group qa python scripts/verify.py`
passed, using this checkout's locked dependencies and disposable data. It ran
the full backend suite, reviewed text, historical schemas/freezes, asset and
source checks, capability checks, frontend type/lint checks and assertions.
No services, browser, map screenshots or playable journey were started.

After the final trace-specific test/evidence refinements, focused inventory and
actual typed-input purity checks also passed. Schema/CLI probes read original
files without rewriting them, reject stale exports/actual latch violations and
unapproved text, enforce exact frozen generation-source membership, and never
open a named withheld oracle. CLI output explicitly reports runtime admission
and composition not performed.

The repeated raw/LF hash audit confirmed all 31 reviewed source/contract/packet
paths and all 15 retained candidate/report/static-log files unchanged. Original
botanical catalog remains LF SHA256
`615f67bfe9c1f9ae255a26d7de52423d191aa7674b74b7ae08eeed1a51968c57`;
source contract remains
`3809b028e2cf43a65d17a0827d33c59c4caf7d5334b2a89974699c4a225a3c4e`.
Old candidate1–6 files, all 194 original text assets, freezes and procedure2
remain unchanged. Hosted Verify evidence must identify the exact implementation
commit after push; the prior documentation result does not certify this code.

## Required handoff

Root owns actual version7 dispatch in composition, actual EncounterCheck
transaction/time/failure settlement, real encounter-start alert latching, object
attack/noise consumers and integration verification wiring. Candidate7 introduces
no alternate admission API. Ordinary StartEncounter/SkillCheck safety remains
unchanged. Existing milestone payout primitive semantics preserve owner status;
the real once-only transaction and restoration paths still need integration
coverage with candidate7.

Writing separately owns the reviewed source mapping, scene brief and additive
four observation/four ordinary-attack message supplement. Generator guides contain
generic semantics only. campaign_state remains held unless a real roundtrip
failure proves a necessary change. Source oracle, five fresh-context initial
trials, earned/runtime gates and publication remain Root's independent work.

## Rules attribution

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
