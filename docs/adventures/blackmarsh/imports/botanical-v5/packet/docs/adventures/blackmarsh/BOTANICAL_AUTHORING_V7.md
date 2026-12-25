# Botanical initial orientation and neutral location source, revision 7

Prepared 5 October 2026 by Codex worker `/root/botanical_source_v7` on
`codex/blackmarsh-botanical-source-v7`, base
`2dfb9dc1d428c8ae58d4597d69c8706be26b9b77`.
**Independent Root source/continuity/prose review accepted, 5 October 2026.** This additive
source owns explicit initial enemy orientation and three actor-independent
location paragraphs. It does not contain a generated adventure candidate.

Read the approved [manuscript](BOTANICAL.md), [G1 contracts](BOTANICAL_CONTRACTS.md),
[design](BOTANICAL_DESIGN.md), authoring revisions
[3](BOTANICAL_AUTHORING_V3.md), [4](BOTANICAL_AUTHORING_V4.md),
[5](BOTANICAL_AUTHORING_V5.md), [6](BOTANICAL_AUTHORING_V6.md) and
[solid-top support note](BOTANICAL_SUPPORT_V1.md) together. Their bytes, existing
catalogs, profiles, review fingerprints and prior frozen evidence remain
unchanged. The original sparse 0814 paragraph supplies research homes, worn
stone links, abandonment, occupants and reports of unfinished plant work. The
specific dwellings, inhabitants, controls, routes and payments are reviewed
authored additions, as those earlier sources distinguish. Original Blackmarsh
text/maps: Robert S. Conley / Bat in the Attic Games, 2011, CC BY 4.0; see
[source review](SOURCE_REVIEW.md).

## Source-owned initial orientation

Coordinator `/root` supplied this bounded authoring decision within the user's
delegated design scope: **all eight actual initial enemies face `S`, toward
the existing party arrival from `S`.** It is an authored engine/map convention.
It is not a newly answered user question or a facing rule printed in SRD 5.2.
G1 already fixes the actor families, instance IDs, origins, footprints, arena
dimensions and attacking-from-south deployment. This revision makes the
previously unstated initial facing explicit; it changes none of those values.

The eight rows below are exhaustive. Coordinates are minimum occupied x/y
origins in the original five-foot grid; each starts at ground support 0 feet.
The `_1` western and `_2` eastern bindings use G1's ordered origin pairs and
the canonical actor-name contexts, not a camera or current-coordinate guess.

| Actual actor reference | Own encounter / location | Existing kind | Existing origin | Existing footprint | Explicit initial facing |
| --- | --- | --- | --- | --- | --- |
| `actor.bmb.spider_1` | `encounter.bmb.herbarium` / `loc.bmb.herbarium` | `giant_spider_natural` | `(3,3)` | `2x2` | `S` |
| `actor.bmb.spider_2` | `encounter.bmb.herbarium` / `loc.bmb.herbarium` | `giant_spider_natural` | `(9,3)` | `2x2` | `S` |
| `actor.bmb.glass_tree_1` | `encounter.bmb.glasshouse` / `loc.bmb.glasshouse` | `awakened_tree_natural` | `(3,3)` | `3x3` | `S` |
| `actor.bmb.glass_tree_2` | `encounter.bmb.glasshouse` / `loc.bmb.glasshouse` | `awakened_tree_natural` | `(14,3)` | `3x3` | `S` |
| `actor.bmb.court_tree_1` | `encounter.bmb.court` / `loc.bmb.court` | `awakened_tree_natural` | `(3,3)` | `3x3` | `S` |
| `actor.bmb.court_tree_2` | `encounter.bmb.court` / `loc.bmb.court` | `awakened_tree_natural` | `(14,3)` | `3x3` | `S` |
| `actor.bmb.annex_tree_1` | `encounter.bmb.annex` / `loc.bmb.annex` | `awakened_tree_natural` | `(3,3)` | `3x3` | `S` |
| `actor.bmb.annex_tree_2` | `encounter.bmb.annex` / `loc.bmb.annex` | `awakened_tree_natural` | `(14,3)` | `3x3` | `S` |

Provenance for existing values: G1 [identity inventory](BOTANICAL_CONTRACTS.md#identity-inventory),
[exact rules and arenas](BOTANICAL_CONTRACTS.md#exact-rules-arenas-and-spider-aftermath)
and [gallery/paths](BOTANICAL_CONTRACTS.md#declared-herbarium-gallery-and-legal-paths),
plus the canonical catalog's `bmb.actor.<suffix>.name` contexts. Provenance for
all eight new `S` values: the coordinator authoring decision recorded above.
Do not infer a different value from artwork or a generator default.

Keep the Herbarium 15x15 grid, gallery, ceiling, handhold links and southern
3x3 party zone. Keep each tree arena 21x21, dry, flat and open overhead, its
existing southern formation and complete body/footprint declarations. Source-v5/6
and the support note keep the actual cabinet, quiet arrival, charged walking,
retained positions and supported-top policy. This is an initial enemy placement
declaration only. It must not reset later movement/facing, saved origins, actor
outcomes or resources on display, return, load or resolution. Camera yaw remains
presentation and does not rotate logical `S`.

No attack, reach, Initiative, reaction, flank or Sneak Attack adaptation changes.
The exact existing creature rules, existing flank/Sneak Attack consumers and
accepted trigger policy remain their owners' authority. An explicit initial
orientation is not a new advantage condition, combat reward or AI tactic.

## Actor-independent location paragraphs

The additive canonical text supplement is
[blackmarsh_botanical_neutral.yaml](../../../content/text/supplements/blackmarsh_botanical_neutral.yaml),
identity `blackmarsh_botanical`, schema 1, source locale `en`. It adds
exactly three `narration` assets with stable IDs to the frozen base. It copies the existing
`narrator` profile verbatim and assigns that narrator explicitly to each asset
so its existing identity participates in their review fingerprints. No new
character profile, voice direction or delivery metadata is introduced.
The [brief and review](../../writing/blackmarsh-botanical-neutral.md) records the
complete source context, writing pass and separate review boundary.

| Actual consuming location | New base/fallback reference | Stable visible source details | Display boundary |
| --- | --- | --- | --- |
| `loc.bmb.glasshouse` | `{text_id: bmb.glasshouse.neutral}` | Ruined residence, beds, low stone borders, broken glazing, dry stone path | Only after actual core admission and actual entry; every legitimate revisit and encounter state. |
| `loc.bmb.court` | `{text_id: bmb.court.neutral}` | Ruined cottage, dry court, old test frame, three visible ground-level control labels | Only after actual core admission and actual entry; all unresolved/resolved and ordered-control stages. |
| `loc.bmb.annex` | `{text_id: bmb.annex.neutral}` | Outdoor outlet, low retaining wall, drainage shutter, existing guides, dry stone approach | Only after actual `fact.bmb.annex_admitted` and actual annex entry; all legitimate intervention stages and revisits. |

These paragraphs can supply each location's physical `description_seed` or its
actor-independent fallback. They are true when an encounter is unresolved with
dead, unconscious, departed or absent eligible guardians, and after peaceful
or combat resolution. Court text remains true after any control stage and
completed isolation; annex text remains true after inspection, repair and
report. They assert no living/watching/speaking guardian, agreed access,
resolution, crooked/unrepaired shutter, root pressure, clue, reward, tool,
action completion or player thought. The annex paragraph cannot be displayed
on the eastern walk, a core map or an offer before actual annex admission.

The court's **feed vents / drain shutter / frame release** names and marked
order are already visible in the original unresolved scene before the guardian
resolution and controls inspection. Naming them here supplies no new clue or
procedure. It neither learns `fact.bmb.research_method` nor sets
`flag.bmb.samples_documented`, activates safety or performs the existing
30/30/40-round ordered actions. Their actual state remains authoritative.

## Preserve actual dynamic selection

All original unresolved/resolved/state-specific paragraphs and their catalog
contexts remain byte-identical. Backend-selected variants continue to use the
real scene, actor eligibility, admission and stage guards that make every claim
in that paragraph true. Source context describes those guards; it is not an
executable condition or a frontend decision.

| Original variant family | Source guard that must remain real |
| --- | --- |
| `bmb.glasshouse.unresolved` | Actual unresolved scene with an eligible present living guardian supporting the branch/voice claim; no dead, unconscious, departed or absent substitute. |
| `bmb.glasshouse.peaceful` / `.combat_resolved` | Actual corresponding resolution method; neutral prose grants no boundary agreement or unbarred passage. |
| `bmb.court.unresolved` | Actual unresolved scene and eligible present living guardians supporting its watch claim; visible control labels alone do not establish guardians. |
| `bmb.court.resolved` / `.isolated` | Actual peaceful/combat resolution and the existing isolation-stage selection; completed-control positions require actual completed isolation. |
| `bmb.annex.unresolved` | Actual admitted annex, unresolved scene and eligible present living guardians supporting the held-approach claim. |
| `bmb.annex.resolved` / `.inspected` / `.repaired` | Actual admitted annex and corresponding resolution/inspection/repair flags; no stale request to repeat completed work or crooked-shutter claim after repair. |
| Every guardian dialogue line | Its exact real speaker is eligible and present under the existing speech predicate; no replacement actor or revival. |

When those dynamic claims cannot honestly be made, the neutral paragraph still
describes the place. It never resolves the scene, revives an actor, unlocks a
route, admits speech, supplies permission or chooses mechanical state. Actual
operation gates, outcomes and rewards remain unchanged. Future integration
must bind the reviewed catalog in supported presentation slots and retain the
original variants with their correct guards; publishing this source does not
install the new location bindings or loosen text fingerprint validation.

The existing strict `load_supplemented` consumer merges catalog
`blackmarsh_botanical` with `blackmarsh_botanical_authoring_v3`,
`blackmarsh_botanical_authoring_v4` and `blackmarsh_botanical_neutral`, retaining
all 203 earlier assets and adding only these three, for 206 assets and the same
eight profiles. The supplement repeats only the identical narrator profile;
it creates no ninth profile or replacement asset. The new three fingerprints
are computed as members of `blackmarsh_botanical`. The coordinator's initial
standalone-catalog assignment was corrected against this actual consumer before
final source integration; its historical draft/approval/inspect evidence and
published standalone commit remain historical, not a certificate of this merge.

## Preserved decisions and remaining gates

Preserve the four BM24 decisions: 0814 first, Champion/Draconic/Life/Thief L5
first, full continuing route earns L5, and connected optional arcs. Core full
route remains 15,000 party XP/360 gp, giving the genuinely earned BM23 quartet
6,525 XP each before its four real advancement confirmations. Optional annex
remains separate 900 XP/40 gp. Keep BM23's severe Life Drain risk, selected five
spell contracts and accepted geometry/timing decisions. This source changes no
creature, scene outcome, supply, personal ownership, clock, light, claim or save
policy, and grants no shortcut to L5 or annex admission.

The author performed a dedicated writing pass followed by a separate same-agent
prose/continuity pass. Coordinator `/root` then independently read all five
frozen drafts, the exact three wording/context/source rows, verbatim narrator
profile and original scenes/contracts/name contexts. It accepted the complete
source mapping and prose on 5 October. Only then did the writer obtain the three
canonical inspect fingerprints and approve those exact three assets. The linked
writing record preserves the reviewed input hashes and fingerprint evidence.
The [prompt](../../../prompts/2026-10-05-blackmarsh-botanical-source-v7.md) and
[learning](../../../learnings/2026-10-05-blackmarsh-botanical-source-v7.md) record
scope and source preservation.

Source-only publication follows that independent review and relevant local
text/diff/link checks. Runtime integration, G2 packet freeze and fresh imports,
browser/HUD inspection, persistence and earned-player acceptance remain Root's
separate gates. This worker reads no candidate, trial, evaluation, oracle,
private expectation or native-generator transcript, produces no candidate YAML
and runs no frontend, browser, service or heavy suite. GitHub Actions are
explicitly waived/disabled due exhausted minutes; no hosted pass is claimed.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
