# BM25b — the botanical dwellings, source and adaptation design

Design revision 1, 2 October 2026. Author: Codex worker `/root/bm25b`.
Separate source, rules and design reviewer: the coordinating Codex agent;
review disposition is recorded in [BM25b verification](BM25B_VERIFICATION.md).
This is a paper design for BM25c/d. It is not a released G1 contract, frozen
generation packet, registered adventure, commissioned art or accepted gameplay.

Baseline: `810f991f981831af879e77e3f38ea51b57c7561c`, the parallel planning
revision. Preserve the four [accepted BM24 decisions](BM24_RECONCILIATION.md#accepted-decisions):
0814 next; Champion/Draconic/Life/Thief level-five support first; the continuing
quartet's full route earns level five; connected optional arcs. The
[parallel plan](PARALLEL_PLAN.md) owns dependencies and exclusive file ownership.

## Source facts and additions

The authority is Robert S. Conley's supplied *Blackmarsh*, RTF version 11,
SHA-256 `852316ea8141f6f935ea3fba168fcffb3d544ee7b229874a3afb9c3e84274d5b`.
The literal [0814 entry, lines 214–215](intake/extracted/Blackmarsh_Ver_11.rtf.txt#L214)
agrees with the older [booklet page 12](intake/extracted/Blackmarsh%20Rev%205.pdf.txt#L466).
Read with the [source decisions](SOURCE_REVIEW.md) and
[whole-source coverage](SOURCE_COVERAGE.md). Earlier frozen imports remain intact.

| Exact source obligation | Proposed adaptation / status |
| --- | --- |
| Several small buildings scattered in bogs, formerly homes of plant/herb researchers | Four research dwellings: herbarium house, glasshouse residence beside its outdoor plot, cistern dwelling, and root-court cottage beside its outdoor court; plus an arrival apron and dry-path fork. Their names, interiors and relative placements are additions. |
| Stone sunk in the bog supports dry connecting paths | Raised stone paths and a measured broken span; a dry eastern circuit supplies a reliable alternative. No invented regional water shortcut. |
| Abandoned in the century after the Bright Empire fell; paths worn away | Relative history only. No exact abandonment year, surviving researcher, compulsory disaster clock or new global timeline. |
| Various creatures later occupied the dwellings | Exact SRD Giant Spiders occupy one residence; Awakened Trees occupy outdoor research plots. Species, numbers, motivations and encounters are authored. |
| Reports of unfinished experiments and strange plant forms | Reports begin as reports. Direct observations and recovered research establish this bounded site's experiment. No purported source explanation, viz power, universal cure or automatic magical-item power. |
| No commission, NPC names, keys, treasure, XP, rooms or ending given | All below are deliberately authored additions. Do not label a generated candidate faithful to a nonexistent source dungeon. |

The original regional map was rendered and personally inspected: 0814 is in
the Black Marshes southwest of Castle Blackmarsh 0913. Regional hexes are
five miles; the town map's hexes are forty feet. Neither fixes a tactical square,
interior plan, reliable walking distance or printed-label gameplay coordinate.
The town map was also rendered and read. Use the standalone maps, not the
separately licensed combined Southland image or old booklet illustrations.

Blackmarsh text/cartography credit: Robert S. Conley / Bat in the Attic Games,
copyright 2011, supplied Blackmarsh manuscript, licensed CC BY 4.0 as recorded
in [SOURCE_REVIEW.md](SOURCE_REVIEW.md#source-authority-and-rights-record).
The proposed adventure and later images modify and expand that material;
no endorsement is implied. SRD credit remains separately verbatim below.

## Campaign ownership and knowledge

Proposed package `blackmarsh_botanical@1`, namespace `bmb`, site
`site.bmb.dwellings`, source key `blackmarsh.hex.0814`. BM25c assigns the final
operation signatures, persistent IDs and versioned extension surface before
any consumer starts. Keep all accepted opening/undercastle/lower-works pins,
catalogs, saves and historical evaluated freezes readable and unchanged.

Reuse **Warden Ilvaren Sael**, `actor.bmu.ilvaren`, at the existing town-facing
`loc.bmu.gate`, imported from `blackmarsh_undercastle@3`. Reuse his existing
profile verbatim and portrait `blackmarsh/undercastle/ilvaren.png`. The botanical
offer/report choices extend that surface, use new `bmb` text/quest/fact IDs and
write only botanical state. Ilvaren is an existing authored Greywood warden,
not a new source botanist. Castellan Thale is the lower-works Wight and is not
recast as a living commissioner. Mara, Wenna Dax, old quest states and prior
reward events retain their owners.

The authored hook is a request to document safe access and recover records of
the old plant work. It does not make botanical completion mandatory for later
Ranger, political or Atacyl-legacy arcs. Town can disclose 0814's exterior and
the source report; no undiscovered interior, cache, creature identity or annex
appears on the map or journal before the corresponding observation/offer.
Prior lower-works completion explains the continuing quartet's invitation;
the actual join/offer policy must also preserve partial earlier outcomes and
give unsupported builds a truthful higher-level limitation, rather than erase
their XP. Claimed journey coverage is the continuing four-person BM23 quartet
at confirmed level four, 2,775 XP each, with real current equipment/resources.
Different party sizes/builds/starting XP receive the declared awards; they are
not promised the same attained level or encounter safety.

Backend owns party, quests, outcomes, disclosures, routes, selected checks,
encounter resolution, rewards, clock, rest availability and persistence. The
visualizer renders released lists/text/assets; it infers none of these.

## Paper graph and both-side traversal

All listed edges are bidirectional. Town is always reachable from the arrival
apron outside a live encounter. Departure, partial settlement and peaceful
resolution never silently remove a return edge. Interior descriptions have
engine-selected guarded/resolved/collected variants. Location names are design
labels, not finalized player copy.

| Endpoint A | Endpoint B | Cost each way | Geometry, gates and knowledge |
| --- | --- | --- | --- |
| Town gate | Arrival apron | 1,800 rounds / 3 hours | Authored roughly 7½-mile guided foot itinerary southwest into 0814, including difficult footing; fixed summarized travel, not free hex simulation or a claimed printed-map measurement. Offer accepted; no admission cost or entry refill. |
| Arrival apron | Path fork | 50 rounds / 5 minutes | Dry stone approach, 10 feet wide, level. No encounter gate. |
| Path fork | Herbarium house | 20 rounds / 2 minutes | 10-foot dry path, level. Spiders are warned before voluntary engagement; exit remains available before combat. Essential field ledger lies on an accessible desk, outside the optional locked cache. |
| Path fork | Glasshouse plot | 20 rounds / 2 minutes once repaired | Broken causeway has a 5-foot horizontal gap, equal-height dry landing banks (not Difficult Terrain), 10-foot run-up on either bank, 2-foot maximum drop into bounded shallow mud. Both ends expose the same warning, inspection, repair and bypass choices. |
| Path fork | Eastern walk | 200 rounds / 20 minutes | Dry, stable detour, 5 feet wide and level; no tools, rolls, swimming or Fly required. Mapping it can satisfy the safe-access objective instead of repair. |
| Eastern walk | Glasshouse plot | 30 rounds / 3 minutes | Level dry return edge; always usable. Do not require the broken span to be crossed to discover or use the detour. |
| Glasshouse plot | Cistern dwelling | 30 rounds / 3 minutes | Intact dry path. The plot's peaceful/combat resolution grants safe access; merely painting dead trees does not open it. |
| Cistern dwelling | Root court | 20 rounds / 2 minutes | Ground-level service door, no essential key or one-shot check. Containment evidence/controls are inspectable before tree dialogue or combat. |
| Root court | Eastern walk | 80 rounds / 8 minutes | Dry drainage-side path; available before/after resolution so root court is not a one-way dead end. |
| Eastern walk | Reserve annex | 30 rounds / 3 minutes | Separate optional post-full-report offer/key; no pre-report map revelation. Access/re-entry never resets its encounter. |

The gap is an **authored route adaptation**, not a generic failed-jump trap.
A named-hero scouting action temporarily crosses out and back in 20 rounds / two minutes and learns only a support/measurement fact. It does not change party location, visit/chart the far dwelling, persist a split party or unlock whole-party travel. Permit the scout only when the pinned Long Jump distance supports
five feet using the declared run-up/standing choice; a Thief may use Dexterity
under Second-Story Work. The ordinary party route crosses only after permanent repair or uses the reliable detour; its ownership remains one party location. Both route endpoints offer the same out-and-back inspection once reached normally. Insufficient distance, no selected eligible hero,
cancellation or stale intent refuses atomically. No extra Athletics roll is
invented for a jump already allowed by the rule. The shallow slip is descriptive:
the two-foot drop is not ten feet of falling damage, drowning or a new condition.

Repair needs personally carried Rope, two Iron Spikes and a held blunt object. One selected eligible hero makes the printed Rope DC 10 Dexterity (Sleight of Hand) knot check before installing the spikes; the attempt takes 100 rounds / 10 minutes. Success consumes two Iron Spikes and persistently opens the span; Rope is retained. Failure spends the ten minutes, consumes no supplies and leaves the detour available. The engineering attempt is once per party; no infinite reroll or spike/rope duplication occurs. The exact operation remains a BM25c/29b contract dependency. Iron Spikes are reliably purchasable as the existing `iron_spikes_10` bundle from Wenna Dax at `loc.bmu.dax`, using its actual markup/rounding and personal weight. Rope is **not** in current shop prices/stock: add an explicit botanical supply service at the imported town gate, 1 gp for one personal `rope` item, 5 lb, atomically checking ownership/capacity/currency. It is optional unlimited mundane stock, not a free entry grant or a change to frozen Dax stock. BM29b owns the missing supported item/price/service consumer; before it exists, repair must be rejected and the detour remains solvable. No fifty-foot length is invented from the pinned Rope entry.
The alternative is to survey the eastern circuit for the same ten minutes;
neither access nor the full XP floor depends on having supplies or one hero's
check. Repair and detour survey share one safe-access reward event. Repeating
inspection/search is allowed when informative but yields no new reward.

Optional roof access in the herbarium is a measured **10-foot climb** with
handholds and an adjacent landing; it shortens access to a nonessential cache
only. Normal climbing movement pays the printed extra cost, while a Climb Speed
uses its own allowance. No collapsing roof, failed-check damage, airborne
shortcut or undisclosed fall is added. The ground tool/force path stays available.
Tactical spider climb uses declared 10-foot surfaces and ground alternatives;
if its actual elevation/reach consumer is missing, that is a blocking primitive,
not permission to relabel the spider as ground-only. Fog, water and roofs drawn
in illustrations create no unmeasured terrain effects.

Rules read: Playing the Game → Combat → Creature Size and Space (p.16), Rules
Glossary → Climbing, Jumping/Long Jump, Falling, and Classes → Rogue → Thief →
Second-Story Work, [rules/SRD_CC_v5.2.pdf](../../../rules/SRD_CC_v5.2.pdf).
Equipment → Adventuring Gear → Rope and Spikes, Iron were also read from the pinned PDF. Distances, summarized route durations, recipe/attempt ordering and once-per-party engineering policy are additions; the knot check is the printed rule.

## Creatures, encounters and alternatives

Every creature reference must resolve to the exact pinned entry or fail loudly.
Current [resolver](../../../engine-backend/adventure/srd_ref.py),
[v2 monster blocks](../../../engine-backend/srd/monsters.py) and
[v5 blocks](../../../engine-backend/srd/monsters_v5.py) do not support either new
family. Scenery `oak_tree` is not an Awakened Tree; a spider icon is not a Beast.

| Scene resolution | Authored occupants and exact rules | Resolution and once-only event |
| --- | --- | --- |
| Herbarium occupation | Two Giant Spiders, Large 2×2, CR 1 / 200 XP each. HP 26, AC 14, printed Initiative +3; Bite includes Piercing and Poison; climb, Web Walker and Web are real traits/actions. | Defeat both, or use the mapped roof/outer corridor and isolate the occupied room with its existing shutters, leaving living spiders there. Both resolve `encounter.bmb.herbarium` and claim the same 400-XP event. A failed optional quiet check alerts the spiders and leaves escape/combat available; it grants no peaceful payout. |
| Glasshouse plot | Two Awakened Trees, Huge 3×3, CR 2 / 450 each. HP 59, AC 13, Initiative −2, Speed 20 feet; Bludgeoning/Piercing resistance, Fire vulnerability, Slam +6, 10-foot reach, 3d6+4 Bludgeoning. Intelligent Neutral Plants speaking Common plus an authored second language. | Agree on a safe marked passage after inspecting their boundary notice, or defeat them. Trees retain neutral identity and can refuse unsafe cutting; hostility is an explicit act, not assumed from creature type. One 900-XP event for either method. |
| Root court | Two separate exact Awakened Trees; same rules, named stable actors, no substituted boss stats or shortened reach. | Show the recovered records and complete the safe containment sequence, or defeat the blocking guardians and perform the same manual isolation. One 900-XP scene event. Containment's separate objective pays for its distinct procedure, not for defeating these trees twice. |
| Reserve annex, optional after full report | Two further exact Awakened Trees in a distinct outdoor reserve, initially unresolved and inaccessible; opening the annex does not respawn any dead actor. | A new offered follow-up asks the party to stop roots breaking a drainage shutter. A declared intervention/peaceful outcome or actual combat resolves the separate encounter, with 900 optional XP. Acceptance may choose combat to demonstrate earned level-five tools. |

Giant Spider rules read: Monsters → Giant Spider, pp.350–351,
[rules/SRD_CC_v5.2.pdf](../../../rules/SRD_CC_v5.2.pdf). Its Web recharges on 5–6,
uses DC 13 Dexterity against one visible creature within 60 feet and Restrains
until the actual web is destroyed. Web object: AC 10, HP 5, Fire vulnerability,
Poison/Psychic immunity. Track owner/target, damage, removal, duplicate/stale
targets and recharge in real combat state; freeing a target is not an invented
ability check, timer or copy of the area *Web* spell. Printed senses, skills,
speed and Spider Climb/Web Walker must be mapped as well.

Awakened Tree rules read: Monsters → Awakened Plants → Awakened Tree, p.257,
same PDF. Huge occupied cells govern spawn validation, deployment exclusion,
path blocking, strike distances, areas, movement, sprite center and saves.
Two trees need spacious arenas (proposed 21×21, reviewed final geometry in G1);
neither tree is squeezed into a one-cell actor or the scenery oak's 2×2 bounds.
No natural attack, bark armor, branch or spider poison becomes equipment loot.

The four-level quartet's printed Low/Moderate/High budgets are 1,000/1,500/2,000
XP. Core encounter totals are 400/900/900; those arithmetic totals **do not
certify safety**. Spider Restrained/Bite focus fire and tree reach/resistance
can demand real healing, fire damage, Disengage, movement and retreat. Publish
warnings and escape access, test full and depleted parties, and preserve real
deaths/resource pressure. No legacy Specter/Wight retuning is authorized. The
annex's earned level-five budget remains separate from actual tactical evidence.
Rules read: Gameplay Toolbox → Combat Encounters → Combat Encounter Difficulty,
pp.202–203; Monsters → Experience Points, p.254, same pinned PDF.

## Rewards and level pacing

Core full-route awards total **15,000 new party XP**, divided by the normal
party XP consumer: continuing quartet 3,750 each, 2,775 → **6,525 each**.
This clears the pinned 6,500 level-five threshold by 25 each. No entry grant,
manufactured advancement, repeated combat, old reward replay or annex payout
is needed. Confirm choices through ordinary controls; acquisition of XP does
not itself claim all level-five features/spells are implemented.

| Once-only event | Core full variant: party XP / gp | Partial/alternate rule |
| --- | --- | --- |
| Herbarium scene resolution | 400 / 0 | Peaceful isolation or combat share the event; bypass alone without isolation gives none. |
| Glasshouse scene resolution | 900 / 0 | Safe-passage agreement or combat share the event. |
| Root-court scene resolution | 900 / 0 | Guardian agreement or combat share the event. |
| Safe-access plan | 2,400 / 0 | Repair OR mapped reliable eastern route, same event; doing both later grants no second XP. |
| Four-dwelling survey and complete report | 3,200 / 160 | Terminal partial report with one to three complete observations: 800 / 40; zero observations: abandon with 0 / 0. Full and partial share the settlement event. |
| Field ledger recovered and delivered | 2,400 / 60 | Reliable desk item; remove owned item atomically on delivery. Independent of survey settlement; no generic reading XP. |
| Cistern samples documented and delivered | 2,000 / 60 | Safe, nonmagical specimen record; no spell or plant-loot power. Independent item delivery; optional carrier capacity refusal leaves source intact. |
| Experiment isolated and durable safety record reported | 2,800 / 80 | Nonmagical shutters/sluice sequence is achievable after either root-court scene method. Procedure then reporting form one event; partial survey does not block it. |
| **Guaranteed full route** | **15,000 / 360** | 2,200 scene-resolution + **12,800 explicitly authored objective XP**. |
| Reserve-annex follow-up | 900 / 40, outside core total | One separate optional encounter/objective event. Offered after full report and confirmed supported L5 choices; no refills or reset of core state. |

Objective XP is an intentional authoring choice to meet accepted progression,
not XP printed in the setting or a disguised monster award. SRD Rules Glossary
→ Experience Points permits awards for overcoming challenges/completing
adventures; it does not prescribe these amounts. Rebalance only through a
reviewed version, preserving historical frozen values and earned saves.

The four dwelling observations are herbarium house, the residence remains beside the glasshouse plot, cistern dwelling, and the cottage remains beside root court. The latter two outdoor arenas do not turn outdoor plots into houses; their adjacent residence remains are explicitly included in the survey and illustrations. Charting takes ten rounds / one minute the first time and needs
living witnesses, required light and scene safety; no survey-quest-active gate
prevents charting after partial settlement. Safe access is earned for the
whole-party plan rather than one exploratory hop. Item deliveries, charts,
procedure completion and report have distinct claim identities. All rewards
are atomic with state/item/currency/XP changes and survive restart/manual load.

An optional locked herbarium cabinet holds two Potions of Healing and one
regional missing-useful equipment choice. Use actual supported mundane pool
members (Thieves' Tools, shortbow/longbow, shortsword/rapier, light/medium armor
when trained) and no filler on pool exhaustion. Do not force a Wizard item or
duplicate owned useful gear. Spikes have the declared existing purchase path; Rope requires the explicit new optional supply consumer above. Essential records are reliably accessible; cache discovery/Perception never gates completion.
Lock: ordinary key acquired from the visible desk; Thieves' Tools Dexterity
(Sleight of Hand) DC 15; or force with a suitable held melee weapon against
declared object AC/HP. Quiet/key/roof access and ground force remain possible.
Force noise alerts the same living herbarium spiders only; dead/resolved
spiders do not respawn. Warning precedes commitment. No trap is required by
0814, and no invented poisonous needle is hidden behind research flavor.

Money uses remain actual town services: potions, existing supported Dax
weapons/tools, fuel/spikes and an inn/temple Long Rest. BM28-L's personal
300-gp diamond service/material consumer is a named prerequisite for optional
Revivify access; the botanical cache does not fabricate a free diamond. The
BM23 499-gp checkpoint plus core 360 gp affords a diamond and meaningful
recovery spending if the player chooses, subject to actual spending/capacity.
No promise is made that every prior resource state can afford it. See
[equipment/reward policy](../../equipment-rewards.md); test optional collection,
weight overflow, personal bearer/transfer and exact once-only sources.

## Settlement, alternatives, withdrawal and loss

| Paper route | Expected outcome / continued access | New party XP example |
| --- | --- | --- |
| Full peaceful route | Map detour; isolate spiders; obtain tree agreement; all observations; deliver both records; isolate/report experiment; full report. All core events once, living inhabitants retain possessions, persistent safe paths. | 15,000; quartet 6,525 each. |
| Full combat route | Three separate core fights, same observations/deliveries/isolation/report; actual resource spending/rests. No added peaceful-resolution awards afterward. | 15,000; identical progression, different survivors/state. |
| Partial research route | Resolve/isolate herbarium, map bypass, chart herbarium, deliver ledger, confirm partial report. Survey terminal partial; safety/evidence work can continue, full-survey top-up never becomes available. | 400 + 2,400 + 2,400 + 800 = 6,000; quartet 4,275 each. |
| Partial survey but later independent objectives | Complete every other core objective and scene after partial settlement; permanent access/observations stay available. No conversion of partial to full payout. Annex full-report offer remains unavailable. | Maximum 12,600; quartet 5,925 each. |
| Refuse offered commission | Distinct confirmed refusal, no admission/XP/gp/item movement and no forced departure. Can reconsider a later offer; refusal is not terminal abandonment or a reward. | 0. |
| Leave dialogue / temporary field withdrawal | No terminal quest transition. Return to town for actual rest/spending, then continue the same admitted district, unresolved enemies, source items and clock. | Earned events retained; no withdrawal bonus. |
| Abandon with no observations | Explicit confirmation closes the survey only, no report payout. Persistent admission remains; later records/safety objectives may still be completed, while the survey cannot reopen. | No survey XP; other independently earned events retained. |
| Voluntary early partial report | Show exact loss of the full-report reward before confirmation. No hidden deadline or later failure turns a still-active survey partial automatically. | Exactly the partial variant once. |
| Quiet failure / blocked traversal / empty useful pool | Failed optional check may alert spiders; no peaceful reward. Unsupported jump/tool/capacity refuses without partial spend. Reliable detour/key/ground path remains. Empty useful pool grants no filler. | Only actual resolved events. |
| Retreat or defeat | Preserve real HP, conditions, spent resources/deaths and current encounter state. Existing all-heroes-zero Accept defeat restores the precombat checkpoint under campaign policy, without awarding victory/loot. Named load branches from immutable earned checkpoints. | No failed-encounter payout or reset farming. |

There is no hidden away-time catastrophe, compulsory rest tax or automatic
plant spread. A later arc can read a newly declared botanical safety fact,
never infer it from descriptive prose or write earlier package flags. Dead
actors, resolved rooms, opened sources, partial/full settlements and optional
annex resolution persist individually. Old imported quests remain untouched.

## Clock, rests and resource budget

One round is six seconds. Core round trip is at least six hours of regional
travel, 28–70 minutes of local movement on the reviewed direct/detour circuits,
four minutes of observations, ten minutes of route planning, ten minutes of
sample recording, ten minutes of containment, and actual combat/rest rounds.
Durations are authored additions, not a simulated whole-region travel system.
BM25c records exact action durations and the chosen route sequence's sum.

Arrival apron allows a real one-hour Short Rest when no live combat/pending
decision blocks time; no Long Rest. Town offers the existing paid inn/free
temple Long Rest with actual eight-hour elapse, SRD frequency/recovery and
owned-light consumption. No travel/entry/delivery restores slots, HP, Sorcery
Points, Hit Dice, gear, fuel or supplies. Long-lived conditions and timed
effects expire through the actual time consumer; no spell duration is frozen
while walking three hours. Spending/recovery of new slot tier and class
features belongs to G0/BM26a/BM27/BM28, not adventure prose.

Exteriors are authored bright overcast scenes; interiors herbarium/cistern
are dark and require sufficient real carried light for each timed reading or
task. No automatic night/day weather simulation is implied. Extinguishing a
torch before regional travel is a real player choice; lit fuel burns during
travel. One hour of light is enough for a direct interior procedure route,
but not six hours of lit regional walking. Rest/death/maximum-HP-zero policies
must be checked against BM25a and existing Life Drain limitations. Botanical
tasks do not promise to revive a reduced-maximum-zero victim.

## Scene briefs and asset reuse

These are briefs, not final player copy. BM25d supplies the dedicated strong
writing pass, separate editorial/source review, canonical catalog/profiles,
stable text references and frozen packet. No model-generated narration runs
at play time. Voice/accent/delivery remain inert metadata. Apply
[writing guide](../../writing/guide.md) and [text-authoring scope](../../text-authoring.md).

| Scene / consumer | Brief and permitted facts | Disclosure / variants / art need |
| --- | --- | --- |
| Town offer and reports | Ilvaren asks for an access survey and usable records; careful practical voice matching existing profile. Explain report finality, later independent deliveries and no guaranteed safe fight. | Existing gate/Ilvaren art. Distinct offered/refused/active/full/partial/abandoned and delivery responses; no annex reveal until full report. |
| Arrival apron and fork | Old stone above reed mud, visible worn span and roofs; clear return/detour orientation. No narrator dictates feelings. | New site map showing exterior paths only; mark visited rooms progressively. Guarded/safe/span-repaired variants. |
| Herbarium | Broad drawers, webbed inner room, visible reliable ledger, usable shutters; warning before noise/engagement. | New illustration; safe/occupied/isolated/defeated/records-taken variants. Cache contents/roof route disclosed only by declared inspection. |
| Glasshouse plot | The small glasshouse residence remains sit beside outdoor beds and broken glazing; articulate neutral trees insist on boundaries. Source experiment remains uncertain until evidence. | New plot illustration and full Awakened Tree combat assets/bust. Tree speaker profile distinct from Ilvaren; agreement and hostile states. |
| Cistern dwelling | Mineral staining, labelled sample niches, accessible manual sluice; avoid invented potion effects. | New interior illustration; dark/lit/documented/taken variants, actual light-gated picture. |
| Root court | A small ruined cottage opens onto roots lifting old test frames; records let the party distinguish containment from damaging the site. Explain exact safe procedure. | New court illustration; unresolved/agreed/defeated/isolated states. No undiscovered annex on core map. |
| Reserve annex follow-up | After earned full report/L5 confirmation, offer a separate field intervention and preview actual risk. Player may decline permanently or defer. | New annex illustration/map layer and existing new tree-family assets. Separate offered/active/resolved/declined states; no old battle replay. |

Both rich indexes were read and compared: **447 entries, identical mappings**.
Reuse the quartet's idle/attack/defend/hit sheets and portraits, Ilvaren's portrait,
town gate/inn/temple/Dax art and existing region/castle maps. Indexed oak/birch/pine
terrain sheets and thorny hedge may paint ordinary scenery only; they are not
Huge Plant combat pose sets. The indexed `spider_climb` icon does not supply a
spider sprite or portrait. There is no indexed Giant Spider/Awakened Tree
combatant set or botanical dwelling map/scene. Proposed commissions: two exact
creature families with full four pose sheets/eight directions plus 3:4 inspect
portraits, one source-geography site map with hidden layers, and six location
illustrations (arrival/fork may share a reviewed composition). No image has
been commissioned here. BM25c releases each asset brief individually; BM31a
stages sources, and the sole BM31b worker binds both indexes and inspects actual
footprints/portraits/world XZ overlays at four yaws. Do not alter locked foot
placement for an asset or let art invent blocking/path geometry.

## Required handoffs and actual missing consumers

| Owner / gate | Reviewable next output |
| --- | --- |
| BM25c / G1 | Freeze stable actors/items/reward claims/observations and final route/arena geometry; specify both-side traversal, party crossing, supplies, light/time, optional failure and annex offer semantics. Confirm import references/versions and exact operations. |
| BM25a / G0 | Quartet L5 XP/proficiency/slot/recovery/death-time/movement contracts; confirm the route's measured climb/jump and annex spell surfaces. This design neither grants nor resolves features. |
| BM26b | Versioned candidate admission for L5 and new operations/references, strict negative checks, semantic graph/disclosure/reward validation; historical v1–v5 untouched. Actual operations are required before G2. |
| BM29a | Exact two-family sheets/resolver registration; Huge/Large footprints, reach/defenses and real Giant Spider Web/recharge/destructible object/climbing consumers; appropriate focused real-engine tests. Do not register a close substitute. |
| BM29b | Single-location party travel and temporary out-and-back scouting; Rope supply service/item/price/weight and once-per-party knot/repair resource consumption; persistent noncombat isolation, per-objective delivery/report and partial states; exact once-only peaceful/combat payout; optional annex admission/death state; restart/manual-load comparisons. Existing generic reward, flag, source, quest and conditional-rest consumers should be reused where real. |
| BM25d / G2 | Manuscript/catalog/profiles under scene briefs plus independent withheld expectations; freeze inputs/hashes after separate review. Generator receives only approved packet in fresh context and never these withheld expectations. |
| BM31a/b | Individually released asset identities; source creation then one visualizer owner for real binding/geometry/picture/portrait checks. No staged source is called shipped gameplay. |
| BM25q / BM30b / BM32b | Independent exact reward/partial/once-only probes, earned BM23 → 15,000 → four ordinary L5 confirmations → new tool spending and optional annex, true restart/named load, real alternatives/loss and affected legacy journeys. |

Current executable reuse: typed generic quests/rewards/source items and atomic
effects in candidate/district consumers; route duration and owned-light elapse;
conditional Short Rest; reliable key/tool/force containers; composition of
versioned extensions; source-owned Restrained/defenses and authored tactical
interactions. **Gaps remain:** the two exact creature references/blocks; Huge
and Large arena wiring/semantic placement checks; spider Web rather than area
Web; declared climb/elevation/reach; party-level measured travel/repair recipe
semantics; slot-three/material/L5 consumers; new admission/asset bindings. A
generic field, catalog row, painted surface or metadata-only declaration cannot
close these gaps. BM25c/25a must name the smallest real primitive each requires.

Paper review found reliable full and partial routes, no essential random key,
no one-sided return hazard, and a distinct new-tools continuation after earning
L5. This is a design conclusion to verify against the eventual contracts and
runtime; it is not source-import, balance, visual, persistence or player evidence.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
