# BM04 independent generator run 03

This is one blind source-to-candidate generation, not an engine implementation.
Start with a fresh context with no parent conversation, prior candidate or evaluation.

Repository root: C:/Users/big10/projects/tactical-engine
Read only the seven files enumerated by
`docs/adventures/blackmarsh/imports/v2/packet/manifest.json`, from that packet
directory, plus this prompt. The manifest supplies the original input paths and
LF-normalized SHA-256 digests. Read all seven files in full; split large reads so
tool output truncation does not hide requirements. Links inside them are evidence,
not permission to open files outside the packet. Do not inspect any oracle,
tests, implementation, other run, campaign plan or earlier conversation.

Produce one complete `adventure-candidate` v1 YAML for the adapted opening, with
no extra fields, inline display prose, guessed powers, omitted mechanics or
invented runtime support. Declare all three content input files in `sources`
using their original paths and supplied digests. Use source IDs/section anchors
in every entity's evidence. Keep source facts, additions and variant adaptations
distinct. Use typed actions/conditions/effects, exact reviewed text IDs and the
declared pending art roles. Follow the frozen procedure, interpretation and revision-2 authoring guide, including text-slot kinds, reference domains, callback ownership and explicit presentation paths.

Write the complete YAML to
`docs/adventures/blackmarsh/imports/v2/run-03/candidate.yaml`.
Write a short generation report to
`docs/adventures/blackmarsh/imports/v2/run-03/generation-report.md`.
The report records actual exposed model/settings (say unavailable if not exposed),
files read, assumptions, and any requirement the schema cannot express. A blocker
is a separate report entry, never an inert extra YAML field or silent omission.

You may use a local script to serialize your authored data; do not run the
repository's validator, inspect other runs or change any source/schema file.
Your write scope is this run directory only. Do not commit, push, call other models
or create agents. Stop after writing both outputs. The evaluator separately
retains hashes and checks them; do not repair the output using evaluator feedback.
