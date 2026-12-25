# Botanical source supplement, revision 5

Prepared 4 October 2026 by Codex worker `/root/botanical_v4_readiness`.
**Root source/continuity review: pending.** This technical source supplement
records the user's answered geometry choices and preserves the existing read,
cache and ownership contracts. It adds no player-facing text, candidate YAML,
reward, clue or readiness claim.

## Authority and unchanged source

Preparation base: `79ff299aa81d679333fc1fd8fa1c511953b766b7`, the published
Main integration of reviewed revision4. This document is additive to
[G1 `bm25c-g1-v1`](BOTANICAL_CONTRACTS.md),
[manuscript `bm25d-text-v2`](BOTANICAL.md),
[revision3 mapping](BOTANICAL_AUTHORING_V3.md) and
[approved revision4](BOTANICAL_AUTHORING_V4.md). Their bytes, existing catalogs,
review records and [public dependency surface](botanical-dependency-surface-v4.json)
are unchanged. The original locale0814 paragraph supplies research homes and
abandoned work; the detailed cabinet/encounters/procedures remain reviewed
authored additions, as those sources already distinguish.

The user answered the two consequential geometry choices on 4 October, relayed
by coordinator `/root`: cabinet at ground `(5,10)`, one square,5ft tall and solid,
with sight/cover determined by actual body intersection; first quiet Herbarium
entry at the southern entrance formation, actual backend walking charged by
distance/effective speed for at least1 round, and genuine positions retained
after actions, loads, returns and combat. These answers are source authority.
They do not establish that any model or consumer implements them.

## Cabinet body and measured Herbarium

| Exact existing identity | Mechanical declaration / source anchor |
| --- | --- |
| `loc.bmb.herbarium` | Existing15×15 tactical grid,5ft squares; G1:390–445. |
| `object.bmb.herbarium_cabinet` | Ground origin `(x=5,y=10)`, support height0ft, footprint1×1 square, body height5ft above that support, solid occupied body. These dimensions are the user's new answer, not inferred from art. |
| `container.bmb.herbarium_cabinet` | The same actual cabinet; noun TextRef `bmb.name.cabinet`; v4:44–75. Key opening and real HP damage use its existing state and do not move or resize it. |
| `cache.bmb.herbarium_choice` | Inside that same cabinet, independently collectable from its atomic two-potion contents; v4:55–75. |
| `encounter.bmb.herbarium` | Existing two-spider encounter and its real actors, alert/noise/claims; G1:75–86,154,279–286; v3:100–123. No new encounter or reset. |

The cabinet occupies only tile `(5,10)` horizontally and the actual5ft body
above ground vertically. Its body contributes obstruction only where the real
sight/clear-path/cover geometry intersects it. It does not assign cover to every
target because it is a cabinet, because a target shares its room, or because
the painting overlaps a sprite. Actual damage/HP/open/contents states remain
authoritative; this supplement introduces no rubble hazard, reconstruction or
new blocking state after destruction.

Preserve the declared gallery at `x=1..12,y=0..2`, support10ft, and its solid
support below that height. There is no playable under-gallery square or route
through its support. Ground remains `x=0..14,y=3..14`, support0ft; boundary cells
`x in {0,13,14},y=0..2` remain solid/blocked. Ceiling underside remains20ft above
ground, with no playable ceiling/roof cells. The two10ft-wide handhold strips,
size-specific endpoints and exact movement costs remain G1:401–437. No gallery
flattening, unsupported standing footprint, extra wall link or free Fly follows
from the cabinet placement. Ground routes to the cabinet, desk/key, shutters,
spiders and exit remain available as required by G1:439–445.

## Actual quiet entry, walking and retained positions

On the **first quiet entry** to `loc.bmb.herbarium`, initialize the actual
arriving party at the existing southern entrance formation. Use G1's southern
zone `x=6..8,y=12..14` and the existing party-formation contract, with legal
complete footprints and actual roster. This is an arrival origin, not a free
adjacent placement at the cabinet or a newly constructed/refilled party.
Existing route time remains G1's route time; initializing the arrival origins
does not invent another entry clock or start Initiative.

A selected eligible movable hero approaches the cabinet through an actual
backend path from its retained origin to a legal endpoint. Retained-Web approach
keeps its separate G1:156 contract. The cabinet's real
body, occupied cells, declared walls/support and normal full-footprint movement
rules constrain that path. Real walking costs
`max(1, ceil(path_feet / effective_speed_feet))` rounds, with the hero's actual
effective speed and the source's ground/gallery movement costs. A blocked,
stale, unsupported or illegal path refuses before movement/time/resources/RNG.
There is no uncharged repositioning hidden in attack, unlock or range checks.
Walking does not perform the subsequent cabinet action or award a reward.

Retain genuinely initialized positions for this location after ordinary
actions and departures, and restore those same positions on return/load. A new
visit or redisplayed scene cannot recreate the entrance formation, normalize
origins to `(0,0)`, or grant an adjacent target position. At a combat-to-quiet
transition retain the actual final party origins and support heights, rather
than replacing them with the old entrance positions. This includes the existing
retained-Web aftermath obligations and actual retained bodies in G1:511–529;
it grants no movement to an ineligible/dead/bound hero. Destroying the last Web
removes that binding, not the requirement to preserve genuine quiet positions.
There remains one persistent party location and one resource/clock/RNG owner.

This paragraph adds a bounded quiet Herbarium movement/retention policy. Other
locations and encounters keep their reviewed declarations; it supplies no
general exploration geometry, flight, rest, healing or resource-refresh rule.

## Original room read and carried study

The reliable ledger is `item.bmb.ledger` in `source.bmb.ledger`, carrying
`document.bmb.ledger`; the learned fact is `fact.bmb.research_method`. Preserve
the actual source/item/document association, source ownership and original
Herbarium location from G1:82–83,270–278 and v4:160–185.

| First learning path | Actual eligibility and clock |
| --- | --- |
| Timed Read of the unrecovered original room ledger | At `loc.bmb.herbarium`, the same reliable source is actually available there, an eligible living visual reader can read it, the method is not already learned, and actual owned light covers all10 rounds. Explicit completion learns the fact; acquisition/redisplay does not. |
| Timed Study while carried | At any quiet location, the selected eligible living visual reader actually carries that same ledger source, the document is genuinely available, the method is not already learned, and actual owned light covers all10 rounds. Explicit completion learns the same durable fact. |

Both paths cost exactly **10 real rounds** and advance the actual shared clock,
fuel and ongoing effects. Full-duration light means actual eligible owned
light throughout the interval; an initial fuel count alone does not authorize
reading through later loss of eligible light. Exact fuel expiry at completion
does not require another minute. The original room path and carried path are
different eligibility paths to the same fact, not two documents or two rewards.

Taking, transferring, opening or redisplaying the ledger never teaches the
method or awards reading XP. Delivery consumes the original source, making it
unavailable for first learning in either path; no second room copy, replacement,
Ilvaren teaching action or automatic learned flag is created. Previously learned
knowledge remains after delivery. Court agreement keeps its learned-method and
documented-samples gates, with no new carried-paper gate; v4:167–181.

## Optional cabinet inspection and collection

Preserve v4:55–96 and G1:348–357: the first eligible lit inspection of
`cache.bmb.herbarium_choice` costs exactly **10 real rounds**, with party
PerceptionDC14, eligible visual inspectors, the actual cabinet open and actual
owned light through the full interval. Persist the first result/rolls and
selected supported missing-useful equipment or none. Failure, revisit,
redisplay, refresh and load permit no second first-inspection attempt.

Collection also requires the **same actual cabinet open and actual owned
light**, plus the real revealed/untaken cache state and eligible personal
capacity. It has no newly added collection clock, roll, copy or reward.
The cabinet's optional two Healing Potions remain one separate atomic contents
group; equipment collection is independent. Opening requires capacity for
neither source and silently grants neither. Essential ledger/key/sample record
remain outside the optional cache; no pool expansion or fallback filler.

## Root implementation conventions and review boundary

The source above declares physical dimensions, existing ownership, movement
semantics and exact clocks. Typed field layout, durable storage shape, strict
owner/reference/bounds/support/overlap validation, transaction sequencing and
API affordances are Root's engine responsibilities. In particular, target-sample
counts/positions, sight-origin height, ray-boundary tie policy and the conversion
of actual intersections into cover categories are **engine conventions**. This
supplement supplies no new sample algorithm or claim that the user authored or
approved one. They must faithfully consume the declared body/support geometry
and keep previews/confirmed operations consistent; their validation is not
additional adventure lore. Existing quiet actor eligibility is not replaced
with a newly invented LOS/range rule.

No new flags, actions inferred from required structural fields, self-transitions,
reward claims, creature abilities, clues, source copies or deadlines are added.
Revision4's actual opening@1 site owner, undercastle@3 gate/Ilvaren owners and
transitive lower-works precedent remain exact. Keep the four BM24 decisions:
botanical0814 first; Champion/Draconic/Life/Thief L5 first; actual2775 earned plus
15000 party gives6525each with real advancement; optional connected arcs.
Severe BM23 Life Drain remains unchanged.

The same worker wrote this technical supplement and performed its continuity
pass; independent Root review is pending. The
[prompt](../../../prompts/2026-10-04-blackmarsh-botanical-source-v5.md) and
[learning](../../../learnings/2026-10-04-blackmarsh-botanical-source-v5.md)
record scope and checks. No player-facing catalog text changed. No candidate,
oracle, trial, runtime, model-readiness or G2 acceptance is produced here.
Root owns later source promotion, consumer integration and freeze. Hosted
Actions were explicitly waived/disabled; no Actions, heavy tests, PR, frontend,
browser or service are part of this source-only step.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
