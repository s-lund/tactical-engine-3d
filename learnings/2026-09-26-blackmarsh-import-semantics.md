# Blackmarsh import trial: schema shape did not explain semantic slots

BM04's first five fresh, source-only imports produced one valid authoring
candidate and four rejected candidates. Raw outputs and complete reviews are
retained in [the trial record](../docs/adventures/blackmarsh/imports/v1/RESULTS.md).

Root cause: the exported JSON Schema shares TextRef and ID types across fields,
while semantic validation applies narrower domains. Generators reused reviewed
objective labels as scene prose, listed a route as a map subject, or treated
Action.encounter as a general target instead of an engine callback owner.
The original guide did not enumerate those restrictions. Two candidates also
assumed free fact rereading without authoring a separate presentation path.

Fix: a versioned generic authoring guide listing every text-slot kind,
reference domains, start/callback distinction and explicit no-effect reread
patterns. It changes no mechanics or oracle and includes no Blackmarsh candidate
answer. The new procedure/packet was frozen before five fresh imports.
The [revised trial](../docs/adventures/blackmarsh/imports/v2/RESULTS.md) passed
all five unchanged raw outputs, 110 mapped expectation cases, 30 negative probes
and separate semantic review. This supports the guide for the reviewed adaptation;
it does not establish general source conversion or runtime behavior.

Keep failures immutable and distinguish authoring from execution. Notes about
navigation, roster admission and map geometry expose later integration work;
they are not evidence that runtime behavior exists. A valid candidate plus
negative validator probes is useful evidence, but cannot replace five imports
or actual player journeys.

Evaluator pitfall: Python's default Windows text encoding can garble correct
UTF-8 punctuation in inspection output. Read candidate/catalog files explicitly
with `encoding="utf-8"` before treating display corruption as an authoring defect.
