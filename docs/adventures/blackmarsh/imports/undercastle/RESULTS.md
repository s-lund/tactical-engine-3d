# BM13 undercastle import trial — retained, not accepted

27 September 2026. **This five-run set fails the binding all-five acceptance
gate.** No raw output was repaired or replaced, no passing runs were combined
across procedures, and no freeze, implementation or player registration changed.
The next decision is whether to review/version the procedure or contract and
run another independent set. BM14 art and BM15 player integration remain pending.

| Raw run | Actions / scenes | Frozen CLI/composition | Mapped oracle cases | BM12 route assertions | Supplemental checks | Isolated negative rejections |
| --- | --- | --- | --- | --- | --- | --- |
| [01](run-01/evaluation.json) | 38 / 31 | pass | 27 reviewed | 46 pass / 4 fail | 8 pass | 6/6 |
| [02](run-02/evaluation.json) | 38 / 30 | pass | 27 reviewed | 46 pass / 4 fail | 6 pass / 2 fail | 6/6 |
| [03](run-03/evaluation.json) | 38 / 30 | pass | 27 reviewed | 45 pass / 5 fail | 8 pass | 6/6 |
| [04](run-04/evaluation.json) | 36 / 27 | **reject** | 27 static reviews only | 50 setup errors | 8 setup errors | 0/6; baseline invalid |
| [05](run-05/evaluation.json) | 38 / 31 | pass | 27 reviewed | 45 pass / 5 fail | 6 pass / 2 fail | 6/6 |

There are **135 mapped case reviews**, not 135 passed runtime cases. Every
inventory member, eight graph edges per run and every fixed-value group/leaf is
mapped to indexed raw paths. Fixed-value policy translations and observed scalar
paths are retained alongside the complete guards/effects. CLI results, original
test failures and supplementary evidence are separate; none is silently waived.
The 30 mutation attempts produced 24 isolated rejections and six rejections of
an already-invalid baseline. Run04 cannot certify those six mutation checks.

## Findings and attribution

- **All five — entry mismatch.** `$.entry` is `loc.bmu.gate`; the withheld oracle
  expects `loc.bm.harbor`. Composition starts at the primary opening's harbor,
  but that does not erase the raw inventory disagreement. Clarify the district
  entry/source/oracle convention through a reviewed revision, not a candidate edit.
- **Run04 — invalid scene.** `$.scenes[7]` has `on_talk` effects but no paragraphs
  or actions. The frozen validator rejects it. Its otherwise reviewed content
  has no successful composition, executable-route or isolated-mutation proof.
- **Runs02/05 — extra chart gate.** Chart actions and scenes require
  `quest.bmu.chart=active`. The contract's chart-room preconditions require room,
  living-party, resolution and light eligibility, while admission persists after
  terminal settlement. Both supplementary post-partial and post-abandon chart
  routes fail. The restriction can also prevent the first pens-cache inspection.
- **All five — representation gaps reported by generators.** The format lacks
  portable document acquisition/global reread and typed presentation navigation.
  The document is gate-owned; gate reread is exercised via test-only bindings;
  a temple action cannot open that gate-owned document. Success-only needle
  disarm copy has no result selector. Potion introduction uses a purchase flag
  instead of first-view persistence. Grant-on-open follows the guide but differs
  from the catalog's later loot-controls wording. The independent reviewer also
  identified a gameplay consequence: no spare potion capacity can refuse the
  entire opening. These are retained gaps, not
  evidence that a future presentation layer already implements them.
- **Accept defeat scope.** The source/oracle say Blackmarsh campaign combat;
  candidate v2/BM12 implement package-owned district encounters. The real lost
  ossuary probe restores its checkpoint; opening fights explicitly lack this
  action. The prior bounded BM12 scope does not establish full source fidelity.
- **Retained test differences.** Runs01/02/03/05 emit the recommendation document
  text with Mara's message; BM12 asserts only Mara's message (two failures/run).
  They retain search choices after maximum discovery (two failures/run), while
  the frozen source explicitly calls searches repeatable. Run03 also emits the
  departed location text as a result message (one failure). Supplementary tests
  exercise subsequent recommendation, departure, deface and needle/contents
  behavior without replacing these original failures.
- **Run05 driver assumption, not candidate ID defect.** Its encounter reward
  variant `neutralized` is consistent and valid. The reused full-route test
  literally expects `resolved`. A supplementary route uses the candidate's own
  variant IDs and verifies all once-only events, +675 XP per hero and +125 gp
  including the optional strongbox, with papers delivered before the full report.

See the [separate fresh-context review](independent-review.md) and its
[primary reconciliation](review-reconciliation.md). The reviewer additionally
identified continuing-light disarm and armed-only search restrictions. A later
primary backend read found that the current consumer also imposes disarm light
across all candidates; this is a broader source/consumer question, not evidence
that the other candidates support dark disarming. Primary reviews are timestamped
before reviewer launch, and neither review was rewritten to agree with the other.

## Boundaries

All three content-source digests match the unchanged BM10 freeze. All nine
packet files and the frozen v2 engine/schema/guide/procedure inputs retain their
hashes. The primary evaluator used the development fixture only to translate
existing test-driver labels/locations to each raw candidate's IDs; that fixture
was never a generator input or substituted for the executed candidate. Maps
are retained in each `action-map.json`.

Most exploration routes use explicitly labelled synthetic fight settlement;
separate seeded real pens and chapel fights and ossuary loss/recovery run on
each valid candidate. API and genuine legacy-save migration checks are also
candidate-specific. This is backend evidence, not five normal-player journeys,
balance, map disclosure, BM14 visual acceptance, BM15 registration, arbitrary
source import, or completion of root I1–I4.

The generators and reviewer are separate fresh Codex contexts (GPT-6 family
description; exact serving model/settings unavailable), sharing a filesystem
with explicit read scopes. This is not operating-system isolation or proof of
different-model diversity. [Prompts and launch records](README.md) and raw reports
retain those limits. No feedback was returned to a retained generation.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
