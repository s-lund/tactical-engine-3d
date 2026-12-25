# The Lower Works — briefs and editorial review

30 September 2026. Scope: the `blackmarsh_undercastle_l2` catalog (107 assets),
adapted manuscript [UNDERCASTLE_L2.md](../adventures/blackmarsh/UNDERCASTLE_L2.md)
v1 and its [contracts](../adventures/blackmarsh/UNDERCASTLE_L2_CONTRACTS.md).
Actual writer: Claude (Opus 5.5), primary agent. Actual reviewer: the same agent,
in a later continuity/editorial pass. No independent model, second reviewer,
audio or runtime writing ran.

## Scene briefs

| Scene | Purpose / voice | Facts and boundaries | Length target |
| --- | --- | --- | --- |
| Ilvaren, offer and settlement | Formal gatekeeper; rule first, then reason. Same profile as level one (copied verbatim). | Offer only after a full or partial level-one report with the chapel charted. The seal is the elves' own, set when the rangers took the castle; she opens it because loyalists want it open. One surviving page of the plans shows seven chambers. 120/40 gp; 40 gp per writing. Warn heroes below level 3. She reads only plain numerals and drawings, never the cipher. | 10–45; the offer may exceed slightly to state terms |
| Chapel, unsealed | Show the changed state plainly | Replaces level one's "unbroken" lines; true after either loyalist outcome (crawlway blocked either way). | 25–60 |
| Descent, hall | Orientation, then a clear threat | Guards do not move unless the party crosses. Counts match the attack warning. The cleared hall explains the Short Rest (barred doors). | 25–60 |
| Archive and darts | Visible room; hidden trap | No clue to the darts before a search result. The search finds holes and plate together. The ledger line does not assume the party saw level one's papers and does not name Atacyl. | 25–60 narration; short results |
| Binding room | A choice the party can refuse | Dark shows nothing and offers no attack. Lit shows three bound shapes that cannot leave. The notes' top drawing is visible; the second drawing is left to the warden. | 25–60 |
| Cistern | Threat, then aftermath | Three ghouls and two zombies. The water is scenery with no rules effect. | 25–60 |
| Castellan Voryn Thale | A sentry's challenge from the dead | Speaks once, on first arrival. Believes his oath holds until the Oathbinder releases him. Never says Atacyl lives, returned or was here after the fall. No bargain. | 10–45 |
| Workroom | The level's purpose, then the next boundary | Table, drain and rings imply what was done; no bodies, no named victims. The rubble-filled stair is a future district boundary. | 25–60 |
| Settlement and endings | Report the committed outcome | Terminal chart; writings independent; stair stays open; the rubble stays. | 30–70 |

Inputs: primary RTF lines 139, 228–237, 274 and 294; SOURCE_REVIEW.md; the BM16
record and §6 grill; the user's BM19 grill answers; docs/writing/guide.md;
UNDERCASTLE_L2.md; UNDERCASTLE_L2_CONTRACTS.md; the level-one catalog for
Ilvaren's and the narrator's profiles and the chapel's existing texts. New
profile: Castellan Voryn Thale.

## Writing pass

Wrote the warden's conversation as one exchange (offer, warning, acceptance,
reports, deliveries), then each room in route order with its state variants,
the trap and container results, observations and endings, then labels. The
warden decides and pays; the castellan orders. Neither explains the level.

## Separate continuity and editorial pass

Traced every branch that can show each line. Changes made in this pass:

- **The warden could not "find out" about her own seal.** The first offer began
  "You found the stair behind the altar". Level one shows the ward-stone cut with
  elven script, so the elves set it. The offer now says the seal is theirs, set
  when the rangers took the castle, and gives her reason to open it now: the
  party has seen who wants it open. The manuscript §1 records this as an original
  addition consistent with source lines 235–237.
- **A discrepancy that did not exist.** The full-report line and the full ending
  said the chart showed "what the old plans left out". The plans page shows all
  seven chambers, so nothing was left out. Both now say what the plans could not
  show, or what the elves have been guarding.
- **Journal leak.** The first draft started both writing requests at admission,
  so the journal would have named a ledger and binding notes before the party
  found them. Each request now starts on pickup (contracts, transitions), and the
  chart objective asks generically for "any of Atacyl's writing".
- **Knowledge in the noise warning.** The coffer warning first named the cistern's
  ghouls, which the party may not have seen. It now says "something else on this
  level". It is still shown only when that fight is unresolved (the level-one
  pattern).
- **The ledger line assumed level one's papers.** It said "the same cipher as the
  papers from above"; a party may never have picked them up. It now says only
  that the cipher cannot be read.
- **Echoes of level one.** "None of them move", the flagstone clue and "gaunt
  figures crouch over something" repeated level-one wording. Each was rewritten.
  "The guards lie broken" did not fit zombies; it now says where they fell.
- **Chapel variant.** Checked `bmu2.chapel.unsealed` against both level-one
  aftermaths: after departure the crawlway is filled with rubble; after combat its
  roof has come down. "The crawlway stays blocked" is true for both.

Checked every number against the contracts: counts in each guarded description
and attack warning (6+4, 3+2, 3, 1+2+4), 120/40 gp, 40 gp per writing, 90 gp and one
potion, 160 gp and two potions, 1- and 10-minute actions, seven chambers. Checked
that no line reveals the darts, the ledger, the coffer, the ring or the chest in
the dark. Checked that the castellan's name appears in the cleared text only
after his challenge, which always plays first. Checked the rules wording: the
Life Drain warnings say the Hit Point maximum loss lasts until a Long Rest (SRD
5.2 Resting → Long Rest). Checked the knowledge boundaries: no line says Atacyl
lives, returned or was here after the fall; the warden's reading of the notes is
her judgement; nothing mentions the helmet; nothing reads the cipher. Read the
lines aloud in scene order as an editing exercise (no audio generated).

Editorial status: approved as frozen authoring input v1 after the above review.
Catalog fingerprints bind the exact text, context, profiles and delivery to this
record. They certify review freshness, not playability or independent review.

## Remaining presentation work

No runtime package or UI consumes this catalog yet. BM20 adds the consumers (the
chapel description override, conditional rest, pickup-started requests, darts
exhaustion message selection). BM21 imports one candidate against the frozen
packet. BM22/BM23 must inspect wrapping and branch placement in the actual HUD at
desktop sizes. Editorial approval does not claim those checks passed.

Adapted Blackmarsh: Robert S. Conley (2011), Bat in the Attic Games,
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/); new characters,
dialogue, interiors and consequences authored here. Source evidence remains in
[SOURCE_REVIEW.md](../adventures/blackmarsh/SOURCE_REVIEW.md). SRD-derived
mechanics retain the repository [NOTICE](../../NOTICE).
