# Mill pilot: brief and editorial review

Date: 26 September 2026. Scope: six text assets, Wren and narrator profiles.
Source: `story/fixture-drowned-mill.md`, Parts 1 and 5; current authored runtime
fixture and W5 narrative decisions. Existing interpretation takes precedence over
inventing another explanation of the river-bound Kessel or the crossings.

## Brief

Wren is a hungry scavenger with a broken ankle. She trades information for food
or a promised escort and shuts down when threatened. Her three knowledge entries
are displayed separately by the engine after cooperation. Preserve that timing;
do not leak them in the initial plea or suppress the chain instructions. Her
refusal remains reopenable via food. A promise is not a completed rescue.

The Mill Floor is stripped and damaged, with stairs toward moving water and a
ladder to an empty loft. The description also appears on revisits. No new clues,
objects, searches or contents may be invented. Dynamic light and Wren presence
remain engine-authored additions to the paragraph.

Kessel's two completion vignettes are selected by existing departure/death flags
after the wheel runs. Preserve both meanings. Papers may not have been collected.
Wren's state and payment are handled independently. Do not rewrite their outcomes.

## Writing assignment

Role: dedicated strong writer, separate from implementation. Inputs: this brief,
the project writing guide, source sections and the full Wren conversation/options
plus both ending conditions. Output: complete revised scene text and performance
metadata in `content/text/drowned_mill.yaml`. Use plain, specific language and a
restrained low-fantasy register. Retain good existing lines rather than changing
everything to prove a rewrite happened. Flag desired gameplay changes separately.

Pilot execution: the current Codex agent performed the writing and subsequent
continuity/editorial passes separately. No alternate model was dispatched and no
comparative model-quality claim is made. Future assignments select a strong
writing-capable model from the available configuration and record its actual
identity when exposed; they do not hardcode a vendor/model into the asset schema.

## Review decisions

| Asset | Editorial decision and continuity check |
| --- | --- |
| mill.wren.intro | Shorter bargaining clauses, with restrained fear. Retains food OR escort, injury, and no early factual rewards. |
| mill.wren.trades | Breaks up the polished original line into overheard observations. Does not assume food and escort both happened; three separate knowledge messages remain intact. |
| mill.wren.refuses | Retains the existing effective line. Adds clipped, exhausted delivery; no knowledge reward. |
| mill.floor.description | Keeps cut sacks, damaged stones, missing brass and water below. Removes the permanent claim that the stones are silent so revisits after restoration remain coherent. |
| mill.ending.kessel_departed | Retains release, turning wheel and last landing; makes the rope image less wordy. No additional facts, payout or rescue. |
| mill.ending.kessel_dead | Retains death and unanswered history. Conditional wording for recovered papers avoids claiming the ledger was acquired. |

Editorial status: approved for this bounded pilot after source, branch and
phrasing review. Catalog review fingerprints bind this decision to the exact
text, context, delivery and speaker profiles. They are change detection, not
automated evidence that writing is good. Runtime/browser evidence is recorded
in `docs/text-authoring.md`; do not infer a full adventure acceptance rerun.

No voice audition, audio generation or translation was performed. The pronunciation
notes and accent directions are provisional creative references for eventual casting.
