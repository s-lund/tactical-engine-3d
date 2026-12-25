# BM25d — The Botanical Dwellings, Part 1 authoring input

**Reviewed `bm25d-text-v2`, 3 October 2026. Not a G2 freeze or playable import.**
Dedicated writer: Codex worker `/root/bm25b`. Separate editorial/source reviewer:
coordinator `/root`, complete pass and accepted focused reread of four revisions.
No independent second writing model is
claimed. The complete canonical English copy and actor profiles are in
[blackmarsh_botanical.yaml](../../../content/text/blackmarsh_botanical.yaml);
this manuscript specifies their consumers, guards and outcome boundaries.
Read [writing review/briefs](../../writing/blackmarsh-botanical.md),
[BM25d evidence](BM25D_VERIFICATION.md), [reviewed design](BOTANICAL_DESIGN.md)
and [reviewed G1 contracts](BOTANICAL_CONTRACTS.md) together. Catalog review
status is approved with fresh canonical fingerprints after that actual review.

## Authority, provenance and unchanged decisions

Source authority is the supplied `story/Blackmarsh/Blackmarsh_Ver_11.rtf`,
0814 paragraph at [extracted lines214–215](intake/extracted/Blackmarsh_Ver_11.rtf.txt#L214),
SHA-256 `852316ea8141f6f935ea3fba168fcffb3d544ee7b229874a3afb9c3e84274d5b`.
It establishes scattered former plant/herb research homes, worn stone links in
the marsh, abandonment a century after the Empire's fall, new occupants and
reports of unfinished experiments/strange plants. It names no room, species,
commission, method, cache, measured route or reward. The source's uncertain
reports are not a guarantee of medicine or magic.

Original Blackmarsh text/maps: Robert S. Conley / Bat in the Attic Games, 2011,
supplied under CC BY4.0; see [source review](SOURCE_REVIEW.md). This district
adds the four specific research dwellings, their inhabitants/procedures, items,
commission/rewards, measured routing and separate reserve intervention. Standalone
region/town maps anchor0814 southwest of Blackmarsh; region hex5 miles, town
hex40 feet and tactical square5 feet remain different scales. No map trace
certifies the authored7½-mile bog itinerary. Species/stat rules come only from
the pinned [SRD5.2 PDF](../../../rules/SRD_CC_v5.2.pdf); all creature/body,
range, object, light, rest, resource and turn consumers remain the G1/G0 owners'
responsibility. Dialogue is fixed authored text, never runtime improvisation.

Preserve BM24: **0814 first; Champion/Draconic/Life/Thief quartet L5 first;
the continuing full route earns L5 through at least14,900 new party XP;
connected optional arcs.** Exact reviewed core route pays15,000 new party XP
(2,200 scenes +12,800 explicitly authored objectives) and360gp. Starting at
BM23's2,775 each, the quartet earns6,525 each; ordinary advancement still needs
four actual confirmations and selections. XP alone grants no class level,
feature, spell or annex admission. No Fly shortcut is assumed.

## Import and source ownership

New package/catalog `blackmarsh_botanical@1`; campaign `blackmarsh`; prefix`bmb`;
site `site.bmb.dwellings` uses source key `blackmarsh.hex.0814`. Join only at a
quiet checkpoint with accepted `blackmarsh_opening@1`, `blackmarsh_undercastle@3`
and `blackmarsh_undercastle_l2@1` pins. The actual imported entry is
`loc.bmu.gate`; commissioner/speaker is existing `actor.bmu.ilvaren`. Retain
earlier gate choices, facts, outcomes, profiles and portrait. Do not create a
duplicate town, replace Thale, rewrite undercastle freezes or replenish a party.

Ilvaren's profile and narrator profile are copied verbatim from the accepted
undercastle catalog. New tree speakers have one real actor/profile per instance:
`actor.bmb.glass_tree_1/_2`, `court_tree_1/_2`, `annex_tree_1/_2`. Only actual
alive speakers talk through the existing suppression predicate. Catalog suffix
`.1` or`.2` binds that exact actor, not whichever monster an image resembles.
Preserve recorded dead/unconscious/departed actors on peaceful resolution;
the current generic alive-reset is an identified integration hazard. Spiders
have no dialogue, language or invented human motive.

Exact identities, source quantities/weights, eight ordinary stage flags and
ordinary versus campaign fact tables are G1's inventory. Narrative selection
uses those real fields; prose and delivery metadata never set them. All supported
presentation fields use `{text_id: bmb.…}`. Resolve references before typed IR
validation. An asset's catalog context is not executable code or a new gate.
Unsupported generic error/advancement messages remain authoring references until
the named consumer deliberately adopts them; their mere existence changes no UI.
All new site/location/actor/item names also have canonical label IDs:
`bmb.site.name`, `bmb.location.<suffix>.name`, `bmb.actor.<suffix>.name` and
`bmb.item.<suffix>.name`. Western/eastern actor names identify the actual initial
postings, with no personal name or current-coordinate/camera inference.
Use ending assets in the existing resolution-message presentation slot; scene
paragraphs accept narration/dialogue/message and do not accept ending kind.

## Gate commission, settlements and continued work

Use `bmb.offer` plus `bmb.offer.partial_terms` for the initial/reconsidered offer.
The offer discloses the exterior site landmark. Accept (`bmb.choice.accept`)
activates survey and admits the party atomically; `bmb.accepted` then gives the
apron/fork/eastern-circuit orientation. Refuse (`bmb.choice.refuse` /`bmb.refused`)
sets only the acknowledgment flag and retains offered. Leaving dialogue changes
nothing. Returning with an active survey selects `bmb.active`.

Full report requires active survey +all four actual observation facts, not four
visits or a picture of four buildings. Use `bmb.choice.report.full`,
`bmb.report.full` and `bmb.ending.full`; one full claim3200XP/160gp. This does
not assert completed independent objectives, repaired span, dead guardians or
confirmed L5. Partial requires active+one to three observations; use
`bmb.choice.report.partial`, `bmb.confirmation.report.partial`,
`bmb.report.partial` and `bmb.ending.partial`, one terminal800XP/40gp. Zero
observations use `bmb.choice.report.abandon`, its confirmation, report and ending;
terminal abandoned0/0. Refusal before acceptance is not abandonment.

Partial/abandoned surveys cannot be reopened/topped up, but charting, sources,
independent deliveries, safety work and admitted return routes remain available.
Temporary travel withdrawal retains all active states; use
`bmb.ending.withdrawal` only after a real return, never as a tactical escape
button. Defeat uses `bmb.ending.loss` only in the real defeated campaign state,
with existing explicit recovery/named-save controls and no completion reward.
No ending chooses a later arc, undoes damage or restores resources.

The ledger/sample source must be personally carried by an actual member at
delivery. Gate choices `bmb.choice.ledger.deliver` and `.samples.deliver`
consume the matching reliable source, deliver the independent quest and claim
2400XP/60gp or2000XP/60gp atomically; use the corresponding Ilvaren response.
Safety report requires real experiment_isolated and pays2800XP/80gp once,
selecting `bmb.safety.reported`. These accounts are independent of survey status.
Taking/rendering a document grants no research fact or reward by itself.

## Exterior paths, measured span and travel

At apron use `bmb.apron.description`; at fork choose `bmb.fork.unrepaired` or
`.repaired` from typed span phase, independently of the2400XP claim. At eastern
walk use `bmb.east.description`. `bmb.east.annex_disclosed` is an additional
paragraph only after the actual reserve offer; its route still requires admission.
No core map/background/room document exposes the hidden annex earlier.

All routes are bidirectional and use G1's exact costs/gates. Separate complete
forward/reverse labels `bmb.route.<suffix>.out/.back` exist for town_apron1800r,
apron_fork50r, fork_herbarium20r, west_span20r, fork_east200r,
east_glasshouse30r, glasshouse_cistern30r, cistern_court20r, court_east80r and
east_annex30r. Actual clock, fuel and effects advance once in either direction;
unavailable routes refuse without time/RNG/spend. Town return always uses3hours,
not a zero-time report shortcut. Required whole-party traversal is repaired span
or reliable dry detour, with one persistent party location.

`bmb.choice.span.scout` is only a selected eligible hero's20-round temporary
out-and-back, using legal running/standing Long Jump distance of at least5ft,
including printed Thief Dex substitution. It learns fact.bmb.west_support and
returns, with no location/visit/chart/item/fight/whole-party unlock or XP.
No extra Athletics check or persistent party split. Both dry banks are equal
height, gap5ft, run-up10ft on each side, shallow mud2ft below. Inspect/repair/
re-preparation is offered on either normally reached bank.

`bmb.choice.span.repair` requires prepared typed revision plus that selected
hero's actual Rope/two Iron Spikes/held blunt object. The real DC10 Dexterity
(Sleight of Hand) knot takes100rounds. Success opens span, consumes exactly two
personal spikes, retains Rope and claims shared safe_access2400XP once; failure
retains supplies/time/roll and requires actual100-round re-preparation before
another attempt. `bmb.choice.span.prepare` increments preparation revision;
no refresh/Skip/reroll shortcuts. `bmb.choice.detour.survey` takes100rounds,
learns east_plan/safe_access and shares that same claim. Later repair or detour
work can update access but cannot pay twice.

Rope is an explicit optional new gate supply: `bmb.choice.supply.rope` charges
1gp/adds one personally owned5lb Rope with capacity checked. No undeclared
length, entry gift or party-bag substitute. Spikes use existing supported Dax
stock and actual price/ownership; repair needs two from a real carried stack.

## Four dwellings and fixed scene writing

### Herbarium house — loc.bmb.herbarium

The herbarium is one research residence, including its outer desk, shuttered
workroom and measured stone gallery. Dark selects `bmb.herbarium.dark`; lit
selects the state-safe base `bmb.herbarium.lit`. Add ledger/key presence paragraphs
independently only while each actual source is available; the cleared-desk
paragraph requires both absent. This prevents a half-taken or opened cabinet
from leaving a stale ledger/key/lock claim. Cabinet-open paragraph requires its
real status; contents/taken states remain actual source/atomic-group consumers.

Unresolved spiders select `bmb.herbarium.guarded` only with an actual visible
alive occupant. `bmb.choice.herbarium.isolate` presents the exact risk confirmation:
DC14 Dexterity(Stealth),20rounds, once while unalerted. Success resolves peaceful
400XP and selects peaceful/isolation text without killing/looting spiders.
Failure records alerted and begins the same encounter; attack/cabinet noise
also alert it. Combat resolution pays that same400 and selects
`bmb.herbarium.combat_resolved`; no new re-fight choice. Timed work/charting
needs actual eligible light/witness and scene resolution where guarded.

Use `bmb.herbarium.gallery` for declared handholds; G1's exact north platform,
10ft support,20ft ceiling and size-aware links remain authoritative. Ground
access reaches every required desk/shutter/object. There is no playable roof
or ceiling cell, free climb movement or assumed flight.

Desk sources ledger/key are reliable, qty1 and personal capacity checked;
reading research method10r with sufficient light learns research_method. Taking
the ledger activates its delivery quest but does not read it. Key use takes10r,
retains key and opens without noise/roll. Cabinet damage uses real AC15/HP10 and
the reviewed joint Attack round/Extra Attack budget, one completed action=one
round. Preview noise, start unresolved spiders only after the action settles,
preserve remaining strikes and actual HP. No v2 force-rule rewrite.

First lit optional cache inspection uses persistent PerceptionDC14; no reroll.
Contents are optional: two Healing Potions as one real atomic group, plus a
separate revealed supported missing-useful equipment choice. Capacity refusal
does not close the cabinet or silently grant items. No essential document/key
is in this cache, no rapier or material ingredient is invented, and no living
spider possession becomes loot. First chart gives observation.bmb.herbarium10r.

### Glasshouse residence and outdoor plot — loc.bmb.glasshouse

This survey station includes the actual small residence remains beside outdoor
beds and broken glazing, not an outdoor plot substituted for a fourth house.
Unresolved/peaceful/combat-resolved paragraphs are separate. Talk to the actual
alive glass_tree_1 or_2 using matching boundary/agreed text and profiles.
Inspection10r precedes voluntary agreement20r; no check/spell/tool required.
Agreement and real attack/combat resolution share900XP once. Harmless casting
creates no automatic social success/hostility/witness rule. Recorded deceased
or departed actors cannot return to speak. Chart residence/plot10r only with
actual guarded scene resolved. Passage to cistern requires that resolution.

### Cistern research dwelling — loc.bmb.cistern

Dark/lit descriptions never reveal labels through an unlit variant. With actual
owned light covering100rounds, record the sample niches; set samples_documented,
reveal the reliable written sample_record and use `bmb.message.samples.recorded`.
It is paper, not harvested plants or medicine. Pickup has actual1lb capacity/
source ownership and activates the independent delivery quest. Its document
does not substitute for reading the method. Chart this dwelling10r with light.
The ground passage to the court needs no swimming, spell or hidden key.

### Cottage remains and root court — loc.bmb.court

The actual cottage remains adjoin the outdoor test-frame court. Controls are
visible before the unresolved guardian scene; inspection10r activates safety.
Living court_tree_1/_2 use matching requirements text. Actual research_method
plus samples_documented permits20r agreement; paper may already have been
delivered, so do not add a carried-record gate. Agreement/combat share900XP
once. Chart the cottage/court10r after resolution. Peaceful resolution preserves
already recorded actor outcomes and pays no second scene claim.

After either resolution, perform three distinct ordered actions: close feed
vents30r, open drain shutter30r, release test frame40r. Set their exact stage
flags in order; last sets campaign experiment_isolated. Wrong order/repeat
refuses without time/RNG/spend or invented toxic penalty. The method/control
document explains that already reviewed procedure; speech/rendering never
performs it. Select completed-isolation paragraph only after all stages. Return
to gate for the separate safety payout; containment itself does not hand it out.

## One-time reserve intervention — loc.bmb.annex

Only full survey plus all actual supported party units confirmed L5 through
shared advancement_cap/records/selections permits the reserve offer. Use
Ilvaren's offer, accept/defer/permanent-decline copy and distinct confirmation.
Defer leaves offered. Confirmed decline closes only this commission; core
access/rewards remain. Acceptance reveals/admit east_annex, using real ground
travel30r both ways. Return never requires winning or an active quest.

This is a new offered route/quest/encounter with annex_tree_1/_2, not restored
core actors or seeded XP/refills. Actual alive speaker text allows voluntary
20r boundary agreement; combat is the same900XP event. Scene resolution claims
`reward.bmb.annex`900XP/0gp immediately once. It does not finish the intervention.
After that, inspect20r then reset the outlet100r; select unresolved/resolved/
inspected/repaired descriptions from actual encounter/stage flags. No new
rope/spike/key/material recipe, spell or flight gate. Actual report then resolves
quest and claims `reward.bmb.annex_report`0XP/40gp once. Both claims total optional
900XP/40gp outside guaranteed core15000; decline/withdrawal loses no earlier work.

## Real aftermath, light, rest and persistence boundaries

Monster Web is printed Giant Spider Web, not the area spell. A fight ending,
spider death or cleared arena does not destroy its AC10/HP5 object or release
Restrained. Select retained-web paragraph/actual attack/approach actions only
when schema6 records exist. Exact saved origins/contact IDs, source defenses,
shared Attack/Magic/Extra Attack accounting and legitimate own-web attacks at
Restrained Disadvantage are G1. Other restraints remain after destroying one.
No free-all button, escape check, generic expiry, bound-hero teleport or softlock
from wrongly treating Restrained as unable to attack. Ordinary departure must
resolve bindings on departing members/bodies, including a retained dead body.

Apron supplies a real600r Short Rest, not Long Rest. Existing town inn/temple
Long Rest requires actual8hours/frequency; preserved HP/deaths/maximum reduction,
slots1/2/3, feature uses/Sorcery Points/Hit Dice, inventory/currency/light/RNG/time
come from real consumers. Exteriors are authored bright; herbarium/cistern dark.
Interior reads/charts/tasks require eligible owned light for their entire time.
Regional travel is3hours each way and burns active fuel/effects; players may
extinguish first. No automatic day/night deadline or plant spread simulation.

True restart/named load preserves actual claims, sources, actors, failed repair
revisions, object HP, retained web/tombstones/aftermath origins and clock. G1
requests strict schema6/digest6 after closed G0 schema5, historical digest
verification and explicit current/precombat migration. Prose cannot add defaults,
revive a reduced-maximum-zero victim or rewind progress. Existing Life Drain,
death/rest/recovery and accepted Sneak trigger policies remain unchanged.

## Payout/disclosure invariants and next handoff

Core event arithmetic is400+900+900+2400+3200+2400+2000+2800=15000/360gp.
Scene peaceful/combat and access repair/detour share claims. Partial maximum
12600/240gp; herbarium+detour+ledger+partial example6000/100gp; abandoned
maximum11800/200gp. Partial cannot acquire later full top-up. Every report,
delivery/encounter/intervention claim persists; read/talk/chart/return never
improvises another reward. No route/end paragraph asserts that full survey alone
earned L5 or finished every account.

This manuscript/catalog undergo dedicated writing then coordinator editorial/
source review and actual fingerprints before publication. G2 additionally needs
real BM26b schema/validator/guide/composition surface, exact BM29a references,
evaluator-owned withheld expectations and approved packet hashes/procedure.
This worker does not read/write the withheld oracle or generate a candidate.
No Part2/golden YAML, registered scenario, art/public binding, audio/translation,
runtime/visual/player acceptance or G2 freeze is claimed by these drafts.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
