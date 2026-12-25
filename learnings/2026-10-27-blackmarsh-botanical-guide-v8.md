# Clarifying both-end HeroOperations without widening Candidate8

Date: 27 October 2026. Writer: delegated Codex `botanical_guide_v8`.
Editorial/contract review: a separate pass by the same agent. Independent Root
review was pending at this author handoff; see the 29 October follow-up.

The inherited Action schema contains `mirror_of`, while revision 7 already says
that a HeroOperation has no mirror. An author applying the legacy route-end trap
pattern to arbitrary work can therefore choose a property that exists in the
schema but is semantically forbidden for that resolution. The documentation gap
is operational clarity about two permitted access locations, not a missing wire
feature or a reason to weaken the validator.

The unchanged native validator is explicit: `_definition_checks` rejects a
HeroOperation with nonzero enclosing duration, a non-player trigger, any
navigation or any nonnull `mirror_of`. Its subtype checks also bind operations
to real owned targets and permitted locations. The nested Operation and
HeroOperation types have no independent ID field. Separate endpoint Action rows
therefore need distinct Action IDs and complete nested declarations; the shared
actual target remains one declaration. Applicable guards, branch Results and
once-only consequences still come from the released source.

The correction must remain narrow. `_mirror_checks` retains its legacy fixed
single-trap search/disarm mirror contract; `_v5_checks` separately rejects mirrors
for the registered v5 traps and checks their direct permitted endpoints. Neither
pattern authorizes HeroOperation mirroring. Guidance revision 8 explains that
distinction and uses fictional pseudocode without adventure facts, source
answers, outcome values or new gameplay policy.

Public authorities inspected: root `AGENTS.md`, `PLAN.md`, `.gitignore`;
`.agents/rules/story-to-game.md`; `.agents/skills/story-to-game/{SKILL,parser,acceptance}.md`;
`docs/adventures/blackmarsh/PARALLEL_PLAN.md`;
`docs/adventure-candidates/authoring-guide-candidate-v8.md`,
`authoring-guide-candidate-v8-botanical-v7.md` and `v8.schema.json`;
`engine-backend/adventure/{candidate,candidate_v4,candidate_v6,candidate_v7,candidate_v8,candidate_v8_validation}.py`.
The read-only fallback used these files in the main checkout because the assigned
sparse checkout initially contained only `.git`. No adventure manuscript was
needed or read. This is a declared task read set, not a claim of operating-system
access isolation or visibility into unrelated automatic platform context.

No prior candidate/report, private expectation/oracle, evaluation helper,
source-review JSON, transcript or other worker artifact was read. No candidate
was generated, repaired or evaluated. Existing source, guides, schema, validator,
runtime, frozen packets and outputs were not modified. Canonical import
acceptance still needs five independently generated new source-only initials,
with all five passing; this document supplies no such evidence. Root review,
release, a new packet/private freeze and future generation remain separate steps.

Documentation-only verification uses standard-library AST/JSON inspection of
the public wire contract, local link closure against the public read-only
fallback, LF/UTF-8/trailing-whitespace checks, exact-byte hashes and a self-edit
for source neutrality and the three-file boundary. The retained local proof is
`tmp/guide-v8/verification.json`, with its check helper and exact public read-set
hashes beside it. These checks neither import backend modules nor execute their
validators. They do not certify candidate validity, runtime support or source
fidelity. No tests, services, browser, Git mutations, commit, push or PR were run;
hosted Actions were waived/disabled for this assignment. Independent Root review
is required before any publication or new generation. The final local check
passed 34 assertions, including 15 resolved local links. The three documents use
UTF-8 without BOM, LF line endings and no trailing whitespace. Public authority
hashes matched before and after the read-only check. This comparison covers the
inspection interval; it is not a baseline Git comparison or a packet freeze.

References: [clarification](../docs/adventure-candidates/authoring-guide-candidate-v8-botanical-v8.md),
[prompt](../prompts/2026-10-27-blackmarsh-botanical-guide-v8.md),
[native validator](../engine-backend/adventure/candidate_v8_validation.py),
[parser procedure](../.agents/skills/story-to-game/parser.md).

29 October review follow-up: independent public-contract reviewer
`botanical_guide_v8_review` checked the three drafts and public authorities.
Root read all three documents and accepted the one correction: `action_completed`
reads completion state; it does not write that state. The correction changes no
wire contract, source fact, validator or initial output. The author's earlier
checks/readset remain historical evidence. Only these three documents are
released for documentation publication; a new packet/private freeze and
five fresh source-only initials remain separate, unreleased work.
