# 4. The road to the castle: the two early adventures as the start of the Blackmarsh campaign

A starting prompt for a new thread, written on 29 December 2026. The facts below were checked against the
files that day. If the code or the source text says something else now, they are right and this is wrong.

## 1. The task

**Think this through deeply and design it. Build nothing yet.**

The game has one large campaign, Blackmarsh, and two short adventures that stand alone: *The Drowned Mill
of Ashgate* and *The Hollowbeck Digging*. I want the two to become an optional beginning of the campaign:
things that happen to the party on the road to Castle Blackmarsh. They must feel as if they had always
belonged to this region, and fit what we know about it.

Three things have to come out right together:

- **A. What we have stays.** There is a lot of finished material. Fit the two adventures to it, not it to them.
- **B. The two adventures come in,** as whole stories with their own choices and endings.
- **C. There is room for more.** Later stories should find a place the same way, on the road or elsewhere,
  without another redesign. Design that place, and use these two as its first two cases.

What I have already decided:

- The beginning is optional. Starting directly at the castle works as it does today.
- Whoever plays the two first is a bit too strong for the first castle chapters. That is fine, because it only
  matters at the very low levels. Do not rebalance anything for it.
- The game is free and its code is public.

The result is one design document, `docs/adventures/blackmarsh/road_to_the_castle/DESIGN.md`. Then stop, give me a
short summary, and wait for my answer.

## 2. Read first

| What | Where |
|---|---|
| The two stories | `story/fixture-drowned-mill.md`, `story/fixture-hollowbeck.md`: Part 1 is the story; "Deliberate gaps" (Part 5 in the mill, Part 6 in Hollowbeck) says what is left open on purpose |
| Their texts and data in the game | `content/text/drowned_mill.yaml`, `content/text/hollowbeck.yaml`, the same names in `engine-backend/adventure/fixtures/` |
| The region, complete | `docs/adventures/blackmarsh/intake/extracted/Blackmarsh_Ver_11.rtf.txt` |
| Decisions about the region | `docs/adventures/blackmarsh/SOURCE_REVIEW.md` |
| How the campaign begins today | `docs/adventures/blackmarsh/OPENING.md`, `CONTRACTS.md`, `UNDERCASTLE.md`; the texts in `content/text/blackmarsh_opening.yaml` |
| What comes later | `PLAN.md` in each region folder under `docs/adventures/blackmarsh/`; start with `southern_frontier`, `borders`, `legacy` and `castle_intrigue` |
| Work rules | `AGENTS.md`, `.agents/rules/story-to-game.md`, `.agents/rules/text-authoring.md`, `.agents/rules/grill.md` |

Look at the region map too (`story/Blackmarsh/Blackmarsh Map Rev 3.pdf`), not only the text. Do not use `story/Blackmarsh/potential extension/`: its rights are
unclear, and nothing from it may reach the public code.

## 3. What is known

**The campaign today**
- Four new level 1 heroes *arrive* at Castle Blackmarsh (map hex 0913). Nothing says where they come from. The
  clerk Mara Venn at the Temple of Thor sends them by boat to survey the old lighthouse (0712).
- The order is lighthouse, two levels under the castle, the Botanical Dwellings (0814), then ten larger regions,
  most of them from level 5 or 6 up.
- The planning notes say the two adventures are *not* assumed to lie in Blackmarsh
  (`docs/adventures/blackmarsh/PLAN.md`, "Existing Mill/Hollowbeck packages…" and row K4). My wish above replaces
  that. The design should say so, so that the notes can be corrected later.

**The Drowned Mill** (levels 1 to 3): a mill on the river Ash has sent no flour downriver for five weeks. The barge
master Kessel Vane holds it, changed into something nobody explains. His ledger lists eleven barge crossings, and
nobody knows what they carried.

**Hollowbeck** (levels 1 to 3): a village of two hundred on the Ridgewater road, "three days from anywhere that
matters". Eleven people went missing in five weeks. Corrin Vale raises the dead to dig for a stone door in an old
silver mine, and the party has six days. A warm, seamless grey sphere came out of the wall there. The story calls
it "the hook for whatever comes next".

**Levels.** By its own budget Hollowbeck brings four heroes to about 930 to 1,130 XP each, which is level 3. The mill's
data file has no XP values; check what it really gives. The first level under the castle is tuned for level 2 and brings
a party to level 3. XP thresholds grow fast, so the head start should fade by itself. Check that no gate turns
a stronger party away, and leave the rest.

**Leads, not decisions.** Follow them, reject them, or find better ones:
- Both stories have the number eleven and the same five weeks. The Hollowbeck text calls a mix-up of the two a mistake,
  because they were written as separate tests. In one campaign it could be a link: did the barges carry something
  for Vale, or people?
- The region has rivers with barge trade (the Lanis flows north from Southland past the lighthouse), caravans to
  Southland, abandoned settlements, ruined wizards' houses south of the Black Marshes, and strange artifacts left by
  The Mountain That Fell.
- The Temple of Thor looks for newcomers and answers calls for help. The Company of Honorable Men lives from
  illegal business. The Blackmarsh Rangers are recruiting.
- Atacyl Oathbinder is the easy explanation for everything undead. Be careful with him: the campaign keeps his fate
  open, and a small story gets smaller when the big villain is behind it.

**A technical obstacle, tried out on 29 December.** The campaign refuses a party that has shared items, a wand, or silver
and copper that do not add up to whole gold (`portable_party` in `engine-backend/campaign_player.py`). A party that only
*entered* the mill and left again was refused because of one leftover ration. Hollowbeck gives out a wand and potions, so
expect the same there. Today, then, a party cannot reliably go from these adventures into the campaign at all.

Also, the campaign makes its own *copy* of the party, and its adventure packages are fixed by checksum, so that old saves
keep working. Do not plan to edit those files in place.

## 4. What to work out

1. **Place.** Where do Ashgate, the river Ash, Hollowbeck and the Ridgewater mine lie? Name the map hexes and check them
   against rivers, roads, distances, neighbors and who rules there. An invented village must not contradict the source.
2. **The road.** Where does the party come from, why is it going to the castle, and in what order do the two happen?
   What if someone plays only one, turns back, fails, or lets the six days run out?
3. **Links.** What connects the two with each other and with the castle? A few strong links beat many weak ones. For each
   say what the player notices, and when.
4. **After arrival.** What do people at the castle know, and what changes? Think of Mara, a survivor who turns up, the
   ledger, the sphere. Name the later chapter that could pick up each open thread. The stone door may stay closed.
5. **What stays, what changes.** List every sentence, name, number or reward in the two adventures that would have to
   change, and why. Keep it short. Their endings and hard choices stay.
6. **Room for more.** What is a "story on the road" in general: how it is offered, entered, left, remembered and skipped?
   Test the idea on paper with two invented examples, one on the road and one much later elsewhere.
7. **Technically.** How does the party get from one to the next with its things, XP, wounds, days and decisions? What
   happens to wand, ration, silver, sphere and ledger? Do the two stay playable alone? What happens to old saves?
   What does each client need, Godot first? Compare at least two ways, with effort and risk.

## 5. How to work

- Develop **two or three really different concepts** before you choose. Then recommend one and say what speaks
  against it.
- Try to break your favorite: against the source text, against the later regions, and against a player who does everything
  in the wrong order.
- Mark every statement about the region as **source** (with line number) or **our addition**.
- Rules come only from `rules/SRD_CC_v5.2.pdf`. Text for players is in American English with metric units.
- Settle small things yourself and write them down. Bring me only the questions that change the story or the effort,
  each with your recommendation.
- Work in the main folder. Another thread has unfinished portrait and hero work there. Write only your design document,
  commit nothing, and leave other files and running programs alone.

## 6. The document

At most about five pages, for a reader who does not program:

1. The recommended idea in ten sentences, as a player would live through it
2. Map and timeline
3. The links, and which later chapter picks them up
4. The other concepts, and why not them
5. What changes in the two adventures, and what stays
6. The pattern for future stories, with the two test examples
7. The technical way in plain words, with the details in an appendix
8. Steps for building it, each small enough to be tried out on its own
9. Open questions for me
