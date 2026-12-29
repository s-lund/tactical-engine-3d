# Blackmarsh source review

Source/continuity review: Codex primary agent, 26 September 2026. Extraction and
review were performed by the same agent; no independent import run or second
model is claimed. Sources were read before consulting the adventure pipeline.

## What this campaign supplies

Blackmarsh is a frontier sandbox organized around the Smoking Bay, formed by
The Mountain That Fell. Viz, ruined imperial settlements and magical research
sites draw explorers into a region whose small settlements compete for safety,
trade and influence. The Rangers preserve cooperation; the Raven faction,
Atacyl's legacy, maritime raiders and expanding kingdoms provide conflicts.

It supplies **75 keyed locales**, **20 rumors with truth annotations**, **11 town
establishments**, regional geography, people and faction relationships. It does
not supply a single mandatory plot, an encounter-balanced level sequence, full
dungeon plans, or the consequences of every possible player choice. The old
statistics are evidence of intended identity/danger, not SRD 5.2 stat blocks.

The setting explicitly expects its referee to develop important locations and
NPC motivations, maintain events and respond to player actions. In this project,
that creative work happens before executable IR, with reviewed deterministic
outcomes. It must not be disguised as extraction or delegated to a runtime LLM.

The source has no level-four ceiling. Higher-level figures and threats remain
part of the campaign. Current level-four engine support is an opening constraint;
later releases must implement the progression and mechanics they actually need.

## Source authority and rights record

Primary text: [RTF extraction](intake/extracted/Blackmarsh_Ver_11.rtf.txt).
Retain [original input files](../../../story/Blackmarsh/) unchanged. File hashes,
tool versions, extracted-page anchors and warnings are in
[intake/sources.json](intake/sources.json). The five file-specific review records
and 143 anchored requirements are in [coverage.json](coverage.json), rendered as
[SOURCE_COVERAGE.md](SOURCE_COVERAGE.md).

Blackmarsh text and cartography: **Robert S. Conley, copyright 2011**.
The supplied RTF's “Creative Commons License” designation states that the
entire document, Blackmarsh Region map and Castle Blackmarsh map are under
[Creative Commons Attribution 4.0](https://creativecommons.org/licenses/by/4.0/).
Source credit: Robert S. Conley / Bat in the Attic Games, supplied Blackmarsh manuscript.
The author confirms the license on the [Blackmarsh page](https://www.batintheattic.com/blackmarsh.php)
(“Licensed under the OGL or CC-BY 4.0”) and in the
[announcement of Version 11](https://batintheattic.blogspot.com/2018/11/blackmarsh-updated.html), 18 November 2018.
This project preserves the originals; generated plain-text extracts, source
indices and editorial descriptions are adaptations. Later game writing/art
must identify their own modifications and retain this credit. No endorsement
is implied. Do not reuse the old PDF's separately credited illustration assets.

### Files taken out of the repository, 29 December 2026

Three reviewed files and the two text extracts made from them were removed because
this repository is public. No playable content depends on them, and no line of the
coverage ledger cites them. The hashes identify the exact files reviewed:

| File | SHA-256 | Why |
| --- | --- | --- |
| `Blackmarsh Rev 5.pdf` | `3f2357220a489eca27d08b2cf3ed9a3940355b7864aeec5ddca8104b8f37c89d` | OGL 1.0a only; its license excludes all artwork. Version 11 replaces it. |
| `Blackmarsh_Southland_Combined_Rev_1.jpg` | `860a6f220ab011655b6d07510111ce044bd4e766b6df2473e8d16b668bfe290d` | “CC-SA” or OGL, without a Creative Commons version. |
| `combined_map_notes.txt` | `1c7f22e98e5ee25286f0b97db93578b7d80711bd287440a1559fb932e85ce00f` | Belongs to that map, same terms. |

They remain in older commits. The PDF comparisons below were made while the
booklet was still here.

The combined regional image and `combined_map_notes.txt` refer to separate
share-alike terms and neighboring products. They were inspected as geographical
context only. They do not authorize importing absent neighboring modules, and
are excluded from the first release's playable content and generated map inputs.
The text's standalone Blackmarsh region and town maps are the art references.

SRD rules are a separate source. Retain the exact repository [NOTICE](../../../NOTICE)
when producing rules-derived material; do not transplant the old PDF's OGL-era
rules attribution into new SRD 5.2 mechanics.

## Identity and discrepancy decisions

The extracted files remain literal evidence. Corrections below apply to future
authored content; they do not rewrite the source or resolve every ambiguity.

| Issue / evidence | Decision |
| --- | --- |
| RTF vs PDF: Gamla is 2509 in the RTF and map, 2508 in the PDF's own entry | Use stable source key `blackmarsh.hex.2509`; retain the PDF alias in provenance. |
| Scytheback reference at 1902 points to 2015 in PDF, 2105 in RTF | Use 2105, matching the dragon's own entry; 2015 is Egil's supply guards. |
| Troll caravan at 0702 comes from Englafeld in PDF, Muncaester in RTF | Use Muncaester, matching referenced 1305. |
| Oldan / Olden Hold (0217); Strangeholm / Strangeholms (0409) | Same entities. Preserve primary entry keys; use Oldan Hold and Strangeholms as canonical source-ledger names, retain alternate spellings for search. |
| Atacyl / Actacyl / Actayl Oathbinder | One historic figure, canonical display Atacyl Oathbinder; rumor wording remains evidence, not a new person. |
| Inuacus / Incanus / Incanus-like variants; Sir / Governor Causari (1113/1213) | One keep and one person. Use Inuacus Keep and Sir Causari; do not infer a second office/actor from typographical variants. |
| Castle Taldene / Taldane (2505); Caedwin / Caedwine (1305) | Use RTF primary entry names Castle Taldane and Duke Caedwine; retain map/text aliases. |
| Lake King 0515 refers to 0515 for his daughters; sisters' actual entry is 0415 | Record proposed reference correction to 0415; confirm in that district's contract before implementing the kidnapping/rescue quest. |
| Kinkaris at 2109 has conflicting level/alignment descriptions in the same entry | Unresolved mechanical/characterization choice. Preserve both; block that NPC's combat/stat conversion until reviewed. |
| Impact and recovery chronology use inconsistent roughly two-/two-and-a-half-millennium dates | Preserve relative history; do not invent an exact campaign calendar date from this text. |
| A false rumor says Atacyl survived and raises an army in Jorvik; history says supposedly destroyed | Keep rumor 13 false. Historical uncertainty does not justify authoring his resurrection into the opening. |
| Ramat 1213 points to *The Ruins of Ramat*, absent from supplied sources | Keep the local hook but mark the external adventure missing. No invented reconstruction of that publication. |
| Unknown functions of submerged pillars, cube, curse and growing skeleton | Retain as unresolved authoring/rules requirements, not inert fields described as implemented powers. |
| Regional symbols/labels occupy space near hex boundaries | Use source keys as identity, inspect geography independently, and review exact art anchors before route creation. Do not compute gameplay coordinates from printed label positions. |

The first playable contract may author the survey commission, its contacts,
scavengers and missing lighthouse interior. None is an extracted source fact.
The town map is **not** a plan of the unexplored castle dungeons.

## Factions, knowledge and campaign consequences

- Rangers/Temple of Thor support exploration and aid. Greywood control of Castle
  Blackmarsh is distinct from the Raven faction's elven supremacy.
- Jorvik's ambitions, Causari's preference for human rule and organized crime are
  distinct interests, not one interchangeable antagonist faction.
- Vasan succession connects Ragnar, Yngvar, Kalfvald and Hamdir; deaths and timing
  can change political outcomes. Store identities before scheduling simulation.
- Dragon alliances, tributes, raiding fleets and large camps are regional facts.
  Do not spawn every named population as one tactical encounter.
- A heard rumor, true world fact, discovered landmark, mapped interior and visited
  location are different states. False rumors must not unlock factual objectives
  or expose a secret interior merely because their text names a place.
- “Currently,” “at sunrise,” “per day,” “each full moon” and annual activities
  need explicit trigger/repeat/away-time decisions before becoming clocks.

## Opening source constraints

Castle Blackmarsh is a walled port with Misery Bay, docks and Greenfield Hamlet.
The town plan has forty-foot hexes; the regional map has five-mile hexes. Neither
is the combat grid. Keep these coordinate systems distinct.

The lighthouse once guided traffic to the Lanis River. It is reported cleared
forty years ago and expanded underground by successive occupiers. The opening
will survey a bounded portion; it will not claim to exhaust the entire complex.
Missing interiors and a source-compatible local scavenger dispute require the
BM03 scene contract. A plotted water crossing is not a swimming ability or a
ship-combat system. Route geometry, duration, return and rest policy must be
explicit before map art is accepted.

Known first-release gaps: generic per-quest state, declared settlement effects,
campaign ownership/site snapshots, package-driven illustrations and discovery,
and exact required creature resolution. Full merchant inventory, viz powers,
random wilderness encounters, maritime combat, global faction simulation and
higher-level progression belong to their dependent later increments.

## Extraction evidence and limits

- Read the manuscript, all 24 booklet pages, both standalone map PDFs and all
  three JPEGs; read the combined notes. Map PDFs were rendered for inspection.
- RTF extraction retains 20 rumor rows, all keyed entries, accent/punctuation,
  and the town-map insertion placeholder. A second Windows RichTextBox read was
  used during reconnaissance; this is a different reader, not independent
  source interpretation. Durable extraction uses locked cross-platform readers.
- The standalone map PDFs have no text layer. Booklet page 14 yields only its
  page number. Intake flags these instead of calling them covered text.
- PDF reader repair warnings are recorded. No OCR, machine-derived terrain,
  stat conversion, independent source-only imports, or runtime acceptance has
  occurred. `--check` validates reproduction and traceability only.

Reproduce intake and check the authored ledger:

```powershell
uv run --project engine-backend --locked python scripts/intake_source.py story/Blackmarsh --output docs/adventures/blackmarsh/intake --check --review docs/adventures/blackmarsh/coverage.json
uv run --project engine-backend --locked python scripts/render_source_review.py docs/adventures/blackmarsh --check
```

Do not refresh review hashes just to make these checks pass after changing a
source. Re-read changed spans, preserve prior decisions, and update affected
coverage deliberately. Coverage counts do not certify the truth of a summary.
