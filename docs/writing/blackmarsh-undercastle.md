# Beneath Blackmarsh Castle — briefs and editorial review

27 September 2026. Scope: the `blackmarsh_undercastle` catalog (120 assets),
adapted manuscript v1 and its scene/state/reward contracts. Actual writer:
Claude (Opus 5.5), primary agent. Actual reviewer: the same agent, in a later
continuity/editorial pass. No independent model, second reviewer, audio or
runtime writing ran.

## Scene briefs

| Scene | Purpose / voice | Facts and boundaries | Length target |
| --- | --- | --- | --- |
| Mara, recommendation | Practical approval; say where to go next | Only after a full or partial survey report. A refused or abandoned survey gets a plain refusal with no alternative route. | 10–45 per turn |
| Mara, potions | State the arranged price | 40 gp, only after admission; the elves subsidise the price. No other healing service. | 10–45 |
| Wenna Dax | Proud, frank trade talk | 20% premium; +1 for weapons (attack rolls) and tools (checks) only; buyback at half the usual price, excluding quest, equipped and magic items. | 10–45 |
| Warden Ilvaren | Formal gatekeeper; rule first, then reason | Temple letter required (Rangers route not mentioned: not playable). Six rooms, 60/20 gp, papers rule 25 gp. Warn heroes below level 2. Believes the stair is the only way in. | 10–45; the offer may exceed slightly to state terms |
| Stair, ossuary | Orientation and a clear threat | Undead guard the far doors and do not move unless someone crosses. Exact counts match the attack warning. | 25–60 |
| Gallery | Visible clue without revealing the trap | Soot fan in front of a robed statue; glyph and plate only on search results. | 25–60 narration; short results |
| Study | Separate the constant room from state-driven items | Desk and strongbox are constant. Papers presence is a separate line. The cipher is unreadable, and the papers are not named as Atacyl's until the warden identifies them. | 25–60 |
| Pens | Threat, then aftermath | Two ghouls; collapsed cage as scenery; cache only on a Perception success. | 25–60 |
| Chapel and Sefton | A reasonable-sounding offer from someone in the wrong | Living loyalists, ward-stone intact, crawlway breach. He never claims Atacyl lives; his view of the council is belief, not fact. | 10–45 per turn |
| Settlement and endings | Report the committed outcome | Terminal chart; papers independent; stair stays open; sealed stair remains a future boundary. | 30–70 |

Inputs: primary RTF lines 139, 220–233, 235–237, 241–243 and 253–255;
SOURCE_REVIEW.md; campaign PLAN.md and BM09 record; the user's BM10 grill answers;
docs/writing/guide.md; UNDERCASTLE.md; UNDERCASTLE_CONTRACTS.md; the opening
catalog for Mara's existing profile. Mara's profile and the narrator profile are
copied verbatim, so her voice is unchanged. New profiles: Ilvaren, Wenna, Sefton.

## Writing pass

Wrote each scene as a whole conversation with its choices, then the state
variants, trap and box results, observations and endings, then labels. Each
speaker has a distinct purpose: Mara approves or declines on evidence, Ilvaren
sets rules, Wenna sells with honest limits, and Sefton negotiates an exit.

## Separate continuity and editorial pass

Traced every branch that can show each line. Changes made in this pass:

- **Sefton's opening line was wrong for the intended party.** "You're not elves"
  fails when the party includes an elf rogue, as the intended quartet does.
  Changed to "You're not the warden's sentries".
- **Sefton's parting line named no one.** "Whatever they say about him" left
  "him" unclear; it now names Atacyl's council and keeps it as his belief.
- **The warden's offer contradicted itself.** "Never charted" clashed with "old
  plans"; it now reads "no one has charted since Atacyl's time".
- **Wenna's buyback price was ambiguous.** "Half what it costs new" could mean her
  own marked-up price; it now says half the usual market price, matching the
  floor(SRD cost ÷ 2) contract.
- **The papers had no link to the warden's request.** The line now notes they are
  the only writing in the room. The narrator still does not assert authorship.
- **Counts and wording.** The ossuary line now states four skeletons, matching
  the attack warning. The gate description dropped an awkward "and no farther".
  The chapel observation dropped an ominous "for now" (guide: avoid ominous
  closers).

Checked the partial settlement and repeat lines against the contract: revisits
stay allowed after settlement, so no line says the level is closed. Checked
that the attack warnings offer only pre-combat alternatives, and that Accept
defeat describes the existing precombat recovery exactly. Checked that no
line reveals the glyph, plate or needle before its search result, and that dark
variants reveal nothing. Checked all numbers against the contracts: 60/20/25 gp,
40 gp potions, the 20% premium, 1-minute and 10-minute actions, and six rooms.
Read the lines aloud in scene order as an editing exercise (no audio generated).

Editorial status: approved as frozen authoring input v1 after the above review.
Catalog fingerprints bind the exact text, context, profiles and delivery to this
record. They certify review freshness, not playability or independent review.

## Remaining presentation work

No runtime package or UI consumes this catalog yet. BM11–BM13 must add typed
consumers for the cross-package temple actions, state-selected variants, trap
and box results, shop lists and the Accept defeat confirmation. BM14/BM15 must
inspect wrapping and branch placement in the actual HUD at desktop sizes.
Editorial approval does not claim those checks passed.

Adapted Blackmarsh: Robert S. Conley (2011), Bat in the Attic Games,
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/); new characters,
dialogue, interiors and consequences authored here. Source evidence remains in
[SOURCE_REVIEW.md](../adventures/blackmarsh/SOURCE_REVIEW.md). SRD-derived
mechanics retain the repository [NOTICE](../../NOTICE).
