# BM29 native Web measured preparation

Owner: independent contract/runtime preparation worker. Root is the separate
source and integration reviewer. Base: `b28da23df59b47ee17c99ff874d20b2a26378866`.
Its full local Verify passed 3,438 tests with three existing skips and the
remaining gates. Hosted Verify37196738957 failed before executing any steps
because of a GitHub account billing restriction; that is not a hosted code pass.
The user subsequently waived hosted CI after exhausting account Actions
minutes. Root confirmed workflow354302265 `disabled_manually`. This step runs
local verification and publishes its scoped branch without requesting Actions.

This preparation adds a source-owned measured consumer and an ignored proposed
shared-hook packet. It does not register a botanical import, change the frozen
geometry frames, complete quiet storage coupling, or certify player journeys.

## Rules contract before implementation

Canonical authority: Giant Spider, pp350–351; Cover, p179;
Playing on a Grid, pp14–16, `rules/SRD_CC_v5.2.pdf`. Geometry and body heights are
the previously reviewed G1 adaptation, not heights derived from creature Size.
The existing native Web action and one authoritative `State.monster_webs` table
remain the action/lifecycle consumers. No new damage owner is introduced.

| Property | Exact scope | Source |
| --- | --- | --- |
| SRD name / label | Web | pdf |
| Section / source | Giant Spider, pp350–351, canonical PDF | pdf |
| Machine ID / kind | Existing `monster_web`; monster action (the skill's spell/class/item taxonomy does not rename it) | common-sense / pdf |
| Level / prepared / known | n/a; native monster action | pdf |
| Art reuse | Existing reviewed native projection/presentation; no new image or icon in this step | user |
| Action cost | Native Action, not Magic or an Extra Attack strike | pdf |
| Slot / components / ritual | n/a; native monster action | pdf |
| Consumption | Existing legal-action consumer spends Action and available recharge exactly once; refused admission spends nothing | pdf / common-sense |
| Concentration | No concentration ownership or source-death cancellation | pdf |
| Duration | Restrained until its own Web is destroyed; no spell timer | pdf |
| Uses | Recharge5–6 through existing real monster resource consumer | pdf |
| Target shape / maximum | One creature the spider can see | pdf |
| AI targets | Existing bounded botanical policy: own actual party, conscious living eligible heroes; downed/immunity exclusions are AI policy, not printed target prohibitions | user |
| Friendly fire | General printed action does not exclude allies; existing botanical AI policy is narrower | pdf / user |
| Range |60 feet; minimum full-footprint cell-pair max-axis XYZ distance at actual feet | pdf / user |
| Origin / radius | Actual spider; n/a radius, no area | pdf |
| Sight samples | Existing full-footprint samples, exactly5 feet above each actual foot height | user |
| Clear path / cover | Real walls, solid support volumes below declared height and actual creature bodies; native objects remain validated non-solid projections and other scenery is held; Total Cover refuses | pdf / user |
| Preview / cancel | Existing native AI planning consumes no Action/use/RNG; no new frontend targeting mode | common-sense |
| Resolution / save | Actual DC13 Dexterity saving throw; no attack roll or ranged-in-melee Disadvantage | pdf |
| Success / failure | Success creates no object; failure creates its own HP5 object and source-specific Restrained | pdf |
| Crit / damage / upcast | n/a for Web action; destruction uses actual subsequent object damage | pdf |
| Healing / temporary HP / cure | n/a; this action grants none | pdf |
| Forced movement / terrain | No forced movement or spell-Web terrain; actual forced target movement updates full contacts atomically | pdf / user |
| Defenses | AC10, HP5, Fire vulnerability, Poison/Psychic immunity | pdf |
| Partial footprint | Contacts equal the entire actual target footprint at its absolute actual feet | user |
| Immune recipient | Existing AI policy excludes Restrained immunity; no guaranteed no-op spend | user |
| Downed / dead recipient | AI does not choose it; an already attached living Web retains exact contacts through downed/dead target state | user / pdf |
| Ally / enemy / scenery / empty | Actual authored spider provenance and party recipient identity required; scenery/empty are not recipients | user / pdf |
| Source in own area | n/a; one-target action | pdf |
| Existing concentration | Unchanged; native Web adds no concentration replacement | pdf |
| Multiple webs / other restraints | Stable IDs remain independent; destruction removes only its source and retains other conditions | pdf / user |
| Adventure tags | No conversion of unrelated tags into SRD conditions | common-sense |
| AI choice | Existing deterministic eligible-target policy; measured eligibility revalidated at actual resolution | user |
| Spell Web | No Athletics escape,5-foot layer, burning timer, depth, concentration or expiry borrowed from Spell Web | pdf |
| Body geometry | Hero5 feet, Giant Spider10, Awakened Tree15; gallery support10, ceiling20; full footprints and genuine solids | user |
| Unknown / quiet roster | Missing measurement and borrowed quiet-roster projection remain refused until Root installs their real consumers | user |
| HP0 projection | Durable tombstone remains; a validated destroyed disposable projection is non-solid and must not obstruct subsequent movement | user |
| Playback / art / browser | Existing native save playback; Root owns visual and measured frontend integration; no browser/service use in this assignment | user |
| Demo / registration | Synthetic diagnostics only; no debug route or botanical import registration | user |

## Implementation and evidence

The owned [consumer](../../../engine-backend/game_monster_web_measured.py) reads
the initialized native transaction context, actual composed encounter, actual
GameSession roster and ConsumableStock records. It uses the unchanged measured
`_context`, `_body` and `_support` primitives. It derives complete absolute
contacts, minimum cell-pair XYZ distance and uniform five-foot eye samples. The
existing native consumer retains Action/recharge/save/RNG and durable HP
authority. No replacement roster, CharacterRecord, State owner or RNG stream is
introduced. Read-only model validation never installs its result.

Live rows must match the recipient's entire current footprint and feet. The
projection factory validates the authored source, recipient, unique full contact
and measured support/ceiling, then derives the existing typed MonsterWebObject.
An elevated object's movement fields encode physical projection metadata only.
It has no Fly source, Speed, Action or automatic fall. Destroyed rows preserve
their destruction-site contacts; validated HP0 pending projections are non-solid,
including after the released hero moves. Different Web IDs and other restraints
remain independent.

Tracked [tests](../../../engine-backend/tests/test_bm29_native_web_measured.py)
use actual public GameSession/Program/State/RNG owners. They check full Hero5,
Spider10 and Tree15 bodies, source-specific ordinary-grid destruction, dead
source/recipient retention and atomic malformed owner/record/geometry/contact/
projection refusals. Their explicit airborne scalar diagnostics prove helper
math; they do not claim an installed public Fly/native join. The unchanged
ordinary-grid API suite separately retains native transaction/replay evidence.

The ignored review packet is `tmp/native-web-measured-v1/`. Root's immutable
31-file dependency input has raw pins SHA256
`59e617f235a0ed2a3b5932a8b556e374bcc070c1ce17ff282de404e6db6975e8`.
It is unpublished Root preparation, not certified integration. The exact
`root-dependency-join.patch` SHA256 is
`47e24f8134194ed706a5dc31efcee747798a7f7de731f298eb0c4faaf194cfff`.
It joins the input against b28 through the actual Git ancestor and preserves
newer Fear, Rogue, C5, v7 and native semantics. Twelve overlapping hunks were
resolved explicitly; original inputs and join dispositions remain in the packet.

`native-measured-hooks.patch` SHA256 is
`b346a3c69571b766b331a9d91bb179dd5b3b147ce09aa8c622cf061f67465667`.
The final `pins.json` SHA256 is
`d79a1d990a5054b5c3c99a1f2963ae7d2420920ae20bfacebf192da34c42d15a`;
it pins38 staged source/test files, exact join scripts and complete logs. The
original packet pins and first hook patch remain separately preserved.
Its proposed shared write allowlist is exactly:

- `engine-backend/game_monster_web.py`: measured geometry/contact/admission
  dispatch, common `_native_web_projection(key,row)` used by reconciliation and
  damage checks, full current projection validation, and actual-height Fire
  exposure of separate Spell Web layers.
- `engine-backend/adventure/botanical_runtime_bodies.py`: use that same factory,
  compare physical movement metadata, and omit validated HP0 tombstones from
  creature solids without requiring their former recipient contact to move.
  Root additionally reviewed a single retained-record guard when typed native
  projections or actual current-encounter rows exist, including a missing live
  projection, malformed native status and object flags before movement spend.
- `engine-backend/game_c5_flight.py`: exclude only validated typed native objects
  from creature flight loss; refresh live contacts after actual landing, including
  dead recipients; refresh immediately after physical landing before fall damage
  can cause nested concentration loss; retrieve each current Unit by captured ID
  after reconciliation can replace/remove disposable projections; construct and
  validate the actual runtime frame before normalizing remaining movement.

Root owns these writes. Its separate common object-attack native projection
check must use the same factory when integrated; this publication contains no
object-attack shared edit. No old schema, model, validator, frame, catalog,
campaign storage, registration or frontend file changes here.

The staged snapshot installs these exact real production joins and uses the
actual public GameSession with C5FlightMixin and native apply ownership. Its final
45 tests pass (120.04 seconds):31 actual GameSession probes, three campaign API
probes and11 unchanged Fear/Rogue integration regressions. They cover paid Fly
plus actual native planner/event/save at
heights5/10/gallery15, exact60-foot XYZ boundary, real support10 and wall20
occlusion, actual DEX Half Cover bonus, source-death/tick retention, Poison
immunity/Fire destruction, airborne native Fire Bolt separate from floor Spell
Web, HP0 pending projection followed by real movement, living/dead Fly loss,
seven corruption cases before Action/use/save RNG, and genuine campaign
middleware/Work/optional Bardic Inspiration Use/Skip, request deduplication,
stale CAS and failed-owner rollback. Additional probes cover simultaneous real
Hero/Spider/Tree bodies, seven read-only body/frame corruption refusals, missing
live projection and a genuine paid two-caster Fly concentration/fall chain. The
planner probes explicitly select a
diagnostic recipient; they do not certify closest-target AI journeys. Source
solid declarations and starting levels/turns are synthetic diagnostics. Real
discovery stops remain and subsequent movement uses a new actual intent and the
remaining allowance.

Unsuccessful attempts remain in the ignored UTF8 logs. Early fixture failures
included missing subclass progression/initiative counts, a seed selecting an AI
turn, the real AI choosing a nearer recipient, an incorrect concentration method,
fixture recursion, owner initialization/copy comparisons, reserved deployment
collision and an actual discovery stop. The actual consumer failure was a stale
projection reference in a captured Unit list after landing refreshed it; the
Root-reviewed captured-ID loop is meaningfully retested. A genuine two-caster
Fly chain exposed stale contacts during nested fall/concentration callbacks;
the reviewed immediate landing refresh is tested without a second State or RNG.
The later `staged-final-02.log` retains43 passing and two failing tests: corrupt
HP0 flight requests normalized remaining movement before frame validation. The
reviewed frame-first ordering passes both exact read-only rollback negatives in
`staged-final-03.log`. The earlier24-test pass remains evidence for its original
packet only. The first owned run's
three test-fixture errors and one missing log-directory attempt remain in the
conversation. Later passing runs do not relabel them.

Full local root Verify passed unchanged: 3,460 backend tests and three existing
skips in1,323.73 seconds, all source/schema/freeze/static/frontend gates, and
936/936 image decoding. The UTF8 `full-local-01.log` is retained in the ignored
packet. No browser/services or manually inspected visual gate ran in this step.
The final tracked targeted run passed34 tests (22 owned helper/identity cases
plus12 unchanged ordinary-grid API cases) in59.58 seconds. No old tracked file
changed. Hosted CI remains explicitly waived, never reported passed.

Remaining gates belong to Root: real shared dispatch/body installation, quiet
borrowed-roster separation and durable measured/flight persistence, common object
attacks, measured frontend/presentation, source-accepted fresh imports, earned
runtime journeys and visual review. The existing durable snapshot guard still
requires Web contacts at declared support; the paid airborne direct GameSession
probe does not certify campaign saving an airborne retained Web. No general
scenery geometry, Fly grant for objects, falling for objects or printed general
monster-target policy is inferred from this bounded preparation.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
