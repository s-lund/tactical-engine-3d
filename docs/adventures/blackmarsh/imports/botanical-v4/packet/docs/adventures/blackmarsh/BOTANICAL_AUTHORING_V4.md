# Botanical source and authoring corrections, revision 4

Independent source/editorial review, 4 October 2026. Author: Codex worker
`/root/botanical_import_v3_01`. Coordinator `/root` approved the exact new
label/context/source/fingerprint, cabinet association, dependency ownership
mapping and the exact carried-read scope matching the user's new answer.
This worker performs source preparation only and is ineligible for subsequent
candidate generation.

This record supplements the approved [manuscript](BOTANICAL.md),
[G1 contracts](BOTANICAL_CONTRACTS.md) and [revision-3 mapping](BOTANICAL_AUTHORING_V3.md).
It records the new user-selected cache duration and carried-read scope,
makes the independently reviewed cabinet association explicit, supplies one
object noun name, and corrects the dependency declaration guidance
against the actual accepted packages. The historical sources, catalogs,
profiles, frozen packets and earlier raw imports remain unchanged.

## Authority and preservation

The preparation base is `b28da23df59b47ee17c99ff874d20b2a26378866` on
`codex/blackmarsh-botanical-authoring-v4`. The [public dependency surface](botanical-dependency-surface-v4.json)
records exact accepted package versions, runtime package fingerprints, Git blob
IDs, LF SHA-256 values and local raw-byte pins at that commit. It was derived
from the registered primary, undercastle@3 and lower-works@1 sources and the
actual ownership resolver. No botanical candidate or private expected result
supplied these rows.

The original catalog remains `blackmarsh_botanical`, with its 194 approved
assets and eight profiles. The revision-3 supplement retains its eight approved
messages. The [revision-4 supplement](../../../content/text/supplements/blackmarsh_botanical_authoring_v4.yaml)
has the same catalog identity, schema 1 and source locale `en`, adds exactly one
`label`, and has no speaker profiles. Future consuming source declares the base
catalog and both additive supplements; merging must preserve all previous
asset IDs, wording, contexts, sources, profiles and review fingerprints. The
[writing record](../../writing/blackmarsh-botanical-authoring-v4.md) records the
new label's actual fingerprint and review disposition.

The sparse 0814 paragraph establishes former research homes, worn dry stone
links, abandonment, occupants and reported unfinished work. The detailed
cabinet, cache, commissioning, procedures, inhabitants and rewards are reviewed
authored additions. Original Blackmarsh text/maps: Robert S. Conley / Bat in
the Attic Games, 2011, CC BY 4.0; see [source review](SOURCE_REVIEW.md).

## Cabinet name and physical association

The noun name for `container.bmb.herbarium_cabinet`, and its associated
`object.bmb.herbarium_cabinet` at `loc.bmb.herbarium`, is **Herbarium cabinet**,
using new label `bmb.name.cabinet`. This is the object identity in locked,
open, damaged, destroyed and contents-taken states. It promises neither an
intact cabinet nor uncollected loot. It supplies the container's required
`name` slot; action labels such as `bmb.choice.cabinet.inspect`,
`.unlock`, `.attack`, `.potions` and `.equipment` remain their distinct verbs.
It grants no new name to a location, cache, actor or action.

The optional `cache.bmb.herbarium_choice` is physically **inside that same
cabinet**. This precise source association was independently approved by
coordinator `/root` in this v4 review; it is distinct from the user's answer
choosing the inspection duration. Its eligible inspection and collection require the actual cabinet
to be open, sufficient owned light and the existing source/owner eligibility.
Key opening and damage opening lead to the same cabinet/cache association.
The cache is not a second room, external shelf or reachable closed-cabinet
source. The physical association must be represented by actual container-open
prerequisites on the cache inspection and equipment collection, alongside
their existing light and persistent cache-state prerequisites. No new flag or
parallel opening state substitutes for the container's real state.

The two Healing Potions remain the container's separate optional **atomic
two-potion contents group**, with no gold. The revealed equipment choice is
independently collectable when its selected owner has capacity, and collection
does not depend on taking the potions. Taking the potions does not consume the
equipment choice. Opening does not collect either source, require room for
both, or silently fill bags. Capacity refusal changes neither opening nor an
uncollected source. Use the source's separate collection policy, preserving
the existing supported equipment pool and missing-useful choice behavior.
The ledger and key remain reliable desk sources outside the cabinet.

## First lit optional inspection clock

The user explicitly chose **10 real rounds / 1 minute** for the first eligible
lit inspection of `cache.bmb.herbarium_choice`. This is newly recorded v4
authoring authority; the older catalog label remains exactly **Inspect the
cabinet**. Its label's omission of a duration does not make the operation free.

Inspection retains **DC 14 Wisdom (Perception)** under the existing eligible
party inspection consumer. The actual first result is persistent and once per
cache; failure, success, revisit, refresh and load do not permit another roll.
An already inspected cache cannot charge another first-inspection duration.
The full ten rounds advance the shared clock, fuel and effects once and require
eligible owned light throughout. A rejected or stale inspection does not roll,
spend or elapse time. Neither inspection nor revealing a useful choice grants
an item or reward; actual capacity-checked collection remains separate.

This ten-round duration applies to the optional cache inspection. It does not
replace the ten-round key unlock, the shared Attack-action round for damaging
the cabinet, the research-method read, or any chart, travel, repair or sample
documentation clock. No new deadline, retry, reward or scene geometry is added.

## Actual dependency ownership and read-only attachment

The [surface JSON](botanical-dependency-surface-v4.json) includes source paths and
exact rows, with these ownership results from the composed accepted packages:

| Identity | Actual declaring owner | Required read-only meaning |
| --- | --- | --- |
| `site.bm.castle` | `blackmarsh_opening@1` | Declared primary site; importing it never transfers its ownership. |
| `loc.bmu.gate` | `blackmarsh_undercastle@3` | Actual `site: site.bm.castle`, `name: {text_id: bmu.name.gate}`. |
| `actor.bmu.ilvaren` | `blackmarsh_undercastle@3` | Actual `location: loc.bmu.gate`; retain her accepted profile and existing gate choices. |

G1's phrase importing `site.bm.castle` "from undercastle@3" is corrected by
this new record: undercastle@3 imports that site from opening@1; it does not
declare it. Any explicit site import names opening@1 as the declared owner.
Gate and Ilvaren attach imports name undercastle@3 as their declared owner.
The gate's existing site is proved transitively through undercastle's accepted
opening import. Authors must not redeclare any of these IDs or write their
state, rewrite old gate choices, rename the gate or duplicate Ilvaren.

The accepted lower-works@1 package extends undercastle@3 with the exact site
list **`[site.bm.undercastle]`**. It imports `loc.bmu.gate` with
`site.bm.castle`, which is absent from that extension's site list. This is the
established transitive gate-site example: the dependency itself imports the
castle site from opening@1. Do not describe the accepted lower-works full
extension as `sites: []`. A future gate-only botanical attachment may have
`sites: []` where composition proves the same declared-owner and transitive
site relationship; an imported site's presence cannot pretend it is declared
by the dependency. Lower-works@1 remains the actual preceding accepted package,
not the owner of the gate, Ilvaren or the castle site. This surface defines no
botanical extension YAML and supplies no generated botanical candidate.

## Source-to-slot and required technical guidance

These assignments supplement v3's eight message/confirmation bindings. They
preserve the strict inherited technical contract rather than relaxing fields
to fit a guessed shape. The [v6 guide](../../adventure-candidates/authoring-guide-candidate-v6-bm26b.md)
and [v7 guide](../../adventure-candidates/authoring-guide-candidate-v7-bm30a.md)
remain successor representation guidance; this source record claims no new
consumer readiness.

| Reviewed source meaning | Required slot or representation |
| --- | --- |
| Same cabinet across all real object/container states | `Container.name` references `bmb.name.cabinet`; keep its actual authored object/container IDs paired. |
| First eligible lit optional cache inspection | Positive strict integer `Action.duration_rounds: 10`, actual `inspect_cache` target `cache.bmb.herbarium_choice`; require the associated container open and owned light through all ten rounds. |
| Independent equipment collection from that cabinet | Real cache revelation/untaken/capacity state and cabinet-open prerequisite; separate from the container's atomic potion collection and `ContainerTaken` state. |
| A result message true unconditionally for that result | Required non-null `Message.when: {op: always}`. Omission or null is not an unconditional condition. |
| Cabinet's inherited structural definition | Required non-null `Container.name`, `lock` and `force`; `Force.method` and `Force.adaptation` are required. Preserve the schema's complete lock and force shapes. |
| HP-owned cabinet damage and retained-key opening | Real bound hero operations; outer action duration is strict integer `0`, because the operation owns its actual time. Do not use inherited no-roll force to bypass AC, HP, Attack strikes, key ownership or noise settlement. |
| A source-timed ordinary read/chart/inspection/task | Its source's actual strict integer duration, with whole-duration light where required; neither an omitted duration, a Boolean nor a quoted number supplies it. |
| A real quest transition | `to_state` must be absent from `from_states`; unchanged status does not justify a self-transition. |
| First ledger/sample-record pickup | Actual source/capacity transfer plus its delivery quest's `unavailable` → `active` transition; first pickup does not read the method. |
| Later legitimate pickup of a returned source | Actual source/capacity transfer with current quest status preserved; no `active` → `active` transition and no delivered-quest reopening. |

The inherited `Force.method: no_roll` field remains required structural data,
with truthful adaptation text explaining that the HP-owned cabinet uses its
real damage operation. Its presence does not authorize a force action. The
same applies to the required inherited lock definition: do not invent a
lock-picking option, difficulty or tool bypass from the existence of that
field. Key opening and actual damage remain the reviewed authored choices.
If a successor cannot represent required structural fields without contradicting
the reviewed source, report that incompatibility explicitly for its owner.

## Research method and user-selected carried first learning

The explicit first research-method read remains **10 real rounds**, with
sufficient owned light and actual reliable room/carried-source availability.
That authored read learns `fact.bmb.research_method`. Taking the ledger,
activating its delivery quest, rendering `bmb.document.ledger`, picking up a
sample record, or displaying the marked control sequence does not learn it.
The first pickup and first read remain separate. The sample-documentation
flag and learned method remain the existing court-agreement knowledge gates;
no carried-paper gate is added after records are delivered.

The user explicitly resolved the carried first-learning scope on 4 October:
the first timed research-method read is allowed **at any quiet location where
the actual ledger is carried**, for **10 real rounds**, with sufficient actual
owned light throughout. The source still has its explicit reliable room-copy
read at the herbarium. Neither location access nor acquisition substitutes for
the timed read; generic portable document rendering does not learn the fact.
The user-selected carried scope adds no extra clue, reward or reading XP.

Once the ledger is delivered and its actual source is consumed, it cannot
provide first learning. A previously learned research-method fact remains
known after delivery. Do not create a second room copy, replacement ledger,
Ilvaren teaching action or automatic learned flag on pickup/delivery. Portable
redisplay after prior learning creates no second learning/reward event. This
precise carried-copy rule resolves the earlier held scope rather than granting
a zero-time or post-delivery bypass.

## Review and remaining gates

Coordinator `/root` independently approved the exact label/context/source,
actual fingerprint, cabinet association, dependency ownership mapping and
carried-read scope on 4 October. The public dependency derivation concerns only the
three accepted historical packages. This source preparation implements no
runtime or frontend change, registers no botanical package, performs no fresh
candidate generation and claims no import, static, runtime, map or earned-player
readiness. Root owns the separate consumer work, source freeze and visual checks.
Hosted Actions lookup/wait/rerun is waived by the user and Verify is disabled;
that missing hosted evidence is intentional, not a green gate.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
