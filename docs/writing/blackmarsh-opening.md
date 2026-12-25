# Blackmarsh opening — briefs and editorial review

26 September 2026. Scope: `blackmarsh_opening` catalog, adapted manuscript v1,
and scene/state/reward contracts. Actual writer: current Codex primary agent,
GPT-6. Actual reviewer: the same agent in a subsequent continuity/editorial pass.
No independent model, second reviewer, audio audition or runtime writing ran.

## Scene briefs

| Scene | Purpose / voice | Facts and boundaries | Length target |
| --- | --- | --- | --- |
| Harbor | Concrete arrival; orient the party | Port, temple and inn. No accepted quest or free grant. | 25–60 words |
| Mara at temple | Practical invitation; clear terms | Three survey observations, 40/15 gp, optional separate 8-gp supplies request; known old account is not present proof. | 10–45 per dialogue turn; terms may exceed slightly |
| Oren at inn | Useful hospitality, restrained warmth | Lodging, recent note and existing hearth. No wizard secrets, spell gifts or implied shop. | 10–45 per turn |
| Tavin and Bera | Ownership dispute with a simple agreement | Two scavengers guarding their own scrap, both live on peace; no hidden affiliation or forced check. | 10–45 per turn |
| Tower / beacon | Clear orientation and visible damage | Up/down stairs; damaged beacon cannot be restored in this chapter. | 25–60 per description |
| Lower / store | Separate survey evidence from optional reward | Rubble limits survey; rack has alternate; darkness and cleared/uncleared variants; visible supplies separate from hidden cache. | 25–60 narration; explicit action previews |
| Settlement / revisits | Report actual outcomes | Terminal survey, independent supplies, charter retained, no automatic dungeon recommendation. Refusal differs from temporary exit. | 30–70 per ending |

Inputs: primary RTF locale 0712, 0913 and establishments 3/5; SOURCE_REVIEW.md;
accepted campaign PLAN.md; docs/writing/guide.md; docs/equipment-rewards.md;
OPENING.md and CONTRACTS.md. Prose is an original faithful expansion. Neither
these notes nor voice/delivery metadata may execute game logic.

## Writing pass

Wrote complete scene conversations with their choices, then the observation,
obstacle and ending texts. Recorded character profiles before line packaging.
Mara asks for usable limits; Oren distinguishes a recent note from certainty;
Tavin wants his belongings left alone. Bera has no dialogue in this slice and
therefore needs an actor identity, not an invented speaking profile.

Catalog is canonical for the 83 final English assets. OPENING.md is generation
provenance/context and references final copy by ID; it is not an alternate
runtime prose source. Stable IDs cover descriptions, state variants, names,
choices, objectives, observations, document, warnings and endings.

## Separate continuity and editorial pass

- Traced offered → active → each survey terminal state; checked that temporary
  dialogue exit cannot accidentally refuse, and that partial report is final.
- Traced supplies delivery before and after survey payment; neither ending
  claims both quests done. Added explicit terms for accepted-but-abandoned work.
- Checked first arrival, agreement, combat aftermath and return. The aftermath
  text says the path is open; it does not invent deaths or confiscate living gear.
- Split lower description into blocked-rack and cleared-rack variants. The
  deeper rubble never disappears as a side effect of clearing loose timber.
- Kept bundle presence separate from static store prose. Dark entry cannot
  reveal the bundle or trigger the optional cache's visual discovery check.
- Removed any implied lens restoration, treasure beyond the rubble, proven
  vampire survival, full-site clearance or automatic castle recommendation.
- Checked numbers against contracts: 40/15 survey, 8 supplies, 1-gp inn,
  five-pound bundle, DC 10 and one/ten-minute alternatives. UI labels expose
  confirmation points; mechanics do not rely on the wording of those labels.
- Read the lines in scene order and performed a cadence/read-aloud editing pass
  without generating audio. Kept the scavenger exchange plain and shortened
  ending claims to the state actually settled.

Editorial status: approved for frozen authoring input v1 after the above review.
Catalog fingerprints bind exact text, context, profiles and delivery to this
record. They certify review freshness, not playability, literary quality or
independent review. Machine checks and freeze evidence are in
[BM03 verification](../adventures/blackmarsh/BM03_VERIFICATION.md).

## Remaining presentation work

No Blackmarsh runtime package or UI consumes this catalog yet. BM05 must add
explicit consumers for dynamic descriptions, route labels and confirmations;
existing supported slots use stable `{text_id: ...}` references. BM07/BM08 must
inspect wrapping, long choice labels, branch placement, repetition and actual
HUD context. Editorial approval is not a claim that those checks have passed.

No voice provider, synthetic speech or translation was commissioned. Existing
Mill/Hollowbeck text and the frozen inline-prose allowance remain unchanged.

Adapted Blackmarsh: Robert S. Conley (2011), Bat in the Attic Games,
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/); new dialogue, contacts,
interiors and consequences authored here. Source evidence and modification notes
remain in [SOURCE_REVIEW.md](../adventures/blackmarsh/SOURCE_REVIEW.md).
SRD-derived mechanics retain the repository [NOTICE](../../NOTICE).
