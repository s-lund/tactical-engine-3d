# Beneath Blackmarsh Castle, revision 3 — study-side labels and upgrade notice

29 September 2026 (BM17). Scope: three label assets in the
[`blackmarsh_undercastle-r3` supplement](../../content/text/supplements/blackmarsh_undercastle-r3.yaml)
and one Python interface line in `campaign_packages.upgrade_notes`. Actual writer:
Claude (Opus 5.5), primary agent. Actual reviewer: the same agent, in a later
continuity/editorial pass. No independent model, second reviewer, audio or
runtime writing ran. The base catalog and its [review](blackmarsh-undercastle.md)
are unchanged.

## Brief

| Text | Purpose | Facts and boundaries | Length |
| --- | --- | --- | --- |
| Study-side search label | Offer the statue search from the dead-end study | Same one-minute, lit, repeatable search as the gallery. It must be distinguishable from "Search the strongbox (1 minute)" in the same list, and must not imply a crossing. | One line, ≤ 8 words plus time |
| Study-side deface label | Offer defacing once the glyph is found | Same requirements and permanence as the gallery. The study has no statue of its own, so name the statue. | One line |
| Study-side wedge label | Offer wedging once the plate is found | Same one-spike cost. The results call it a flagstone in the passage, and the gallery label calls it the plate. | One line |
| Upgrade notice | Say, once, that a saved expedition now uses the corrected package | Reports the change only. It names the statue only to a party that has already found the trap or been caught by it. Adds no clue, rule or reward. | 1–2 sentences |

Inputs: [ERRATUM.md](../adventures/blackmarsh/undercastle-r3/ERRATUM.md),
UNDERCASTLE.md §6–7, UNDERCASTLE_CONTRACTS_V2.md (Traps and the strongbox), the
gallery labels and result messages in the base catalog, [the guide](guide.md),
and the user's BM17 grill answers (new labels, reused results, one-time notice).

## Writing pass

- `bmu.choice.search_passage_study`: "Search the passage to the gallery (1 minute)".
- `bmu.choice.deface_study`: "Deface the statue's glyph (1 minute)".
- `bmu.choice.wedge_study`: "Wedge the passage plate with an iron spike (1 minute)".
- Notice: "This expedition now uses the corrected undercastle. Your progress is
  unchanged." A party that already knows the trap also reads: "The statue
  passage can now also be searched and disarmed from the study."

## Separate continuity and editorial pass

- **Where the player stands.** All three labels appear only in the study, beside
  the strongbox choices. "Passage to the gallery" orients the search away from
  the box. The deface label names the statue because the study has none.
- **Reused results read correctly from the study.** "Nothing out of place turns
  up, though the scorch marks are still there", the glyph on "the statue's
  raised palm", the raised flagstone "in the passage", and the defaced/wedged
  lines all describe the passage and the statue at its gallery end. None says
  the party is in the gallery. They were kept unchanged, as decided.
- **Precision.** Each label keeps the gallery label's cost and duration. None
  promises safety: the statue still fires on an armed crossing. "Wedge the
  passage plate" matches the gallery's "plate" and the result's "flagstone in
  the passage".
- **Revisits and state.** The search stays offered after disarming, as in the
  gallery (it is repeatable). Deface and wedge disappear once the statue is
  disarmed from either side. Everything is hidden in darkness, as in the gallery.
- **Notice.** First draft: "Undercastle revision 3 is now in use". It was changed
  because a revision number is internal. The statue sentence was restricted to
  parties with a found tier or a triggered crossing: for a party that has only
  seen the gallery, "disarmed" would confirm a trap the gallery narration only
  hints at. "Your progress is unchanged" is true: the migration carries all
  state by stable ID.

Read aloud; lengths are within the label/interface norms. Normal-HUD wrapping
is checked in the BM17 browser journey.
