# BM29 measured scene runtime preparation

Writer: `/root/botanical_v4_readiness`, 4 October 2026. Root review and shared
integration remain pending. This is backend preparation; it does not accept
Source quiet gameplay, G2, C5, registration or an earned player journey.

The isolated branch starts at `337743d74a3df84e54e1a9ef60ccae34354ef482`.
The [parallel plan](PARALLEL_PLAN.md), [Source v5](BOTANICAL_AUTHORING_V5.md),
[Source v6](BOTANICAL_AUTHORING_V6.md) and [C5 interfaces](C5_L5_INTERFACES.md)
retain their own gates. Original position publication
`a57467faf7c934255df5ecc7575fec498f0615d4`, quiet publication
`e886144958e19b17b60d94d38c8aecad28774a3e`, their carriers, patches and evidence
remain unchanged. The released ground approach helper is exact
`a98cbe070762e1c5e644bfc6033578007e599e00`; planning spends nothing.

## Spatial ownership

[Scene positions](../../../engine-backend/adventure/botanical_scene_positions.py)
defines an immutable, strict version-two receipt for a Source-owned location and
encounter. Required fields include geometry and Source fingerprints, every party
identity, integer XY/z0, facing, mode, absolute feet, actual support feet, explicit
nullable object support and retained genuine fall events. JSON restoration alone
converts recursive arrays to tuples. Python lists, Boolean/numeric version
coercion, extra fields, nonfinite values, duplicate/missing heroes, stale geometry,
unsupported full footprints and full five-foot hero bodies crossing the ceiling
refuse. Living HP0 and dead party members retain their positions.

Source metadata must be the actual composed Candidate8 owner's declared
`measured_scenes` and `object_placements`; legacy metadata injection and imported
writes refuse. Southern formation uses the existing attacking/S deployment
helper only at truthful first initialization. Already visited locations missing
receipts require an explicit migration. Re-entry does not seed entrance positions.
The historical Web aftermath table is not a general scene-position table.

[Scene runtime](../../../engine-backend/game_botanical_scene_runtime.py) binds
the actual Work, Program, Game, RNG, complete party and record roster. Combat
keeps its genuine arena clones and stock owners. Quiet uses a separate ephemeral
`game.units` dictionary containing exact current State hero resource references;
Source scenery/native projections never enter `State.party.units`. Temporary
XY/species/facing are restored before portable publication, while the receipt
retains actual spatial truth. HP, equipment, slots, status, flight and movement
spending remain the existing Unit/record owners.

Forced creature overlaps require genuine before/after body frames and the
actual returned settled-fall result, Source/context/clock and exactly current
intersecting pairs. Raw row parsing cannot create private live proof. Proof clears
after actual separation; changed or voluntary overlaps refuse. Solid scenery has
no overlap exception. Full Campaign hydration is a separate trusted complete
record/State/Work/Program restore; it must validate persisted events without
rerunning old dice or inventing a new authentication system.

## Cabinet support

[Object support](../../../engine-backend/game_botanical_object_support.py)
uses the accepted live solid cabinet at `(5,10)`, 1×1, ground feet0/body5/top5.
Current typed placement, full-footprint clearance and actual positive object HP
own its top. No Grid/Source height mutation or `Unit.z` overload occurs.
`ObjectSupportRef` requires `object_id`, exact `placement_sha256` and a strict
integer `top_feet` of at least5 in five-foot voxels. Serialized values are separate
from the registry's exact current Unit reference. Raw references cannot grant
height; genuine settlement or authoritative restoration must bind them.

The actual current-body helpers are `actual_current_body(game, unit)`,
`actual_current_feet(game, unit)`, `actual_support_distance_feet(game, a, b)` and
`actual_support_clear_path(game, observer, target)`. They reuse actual mixed
Source bodies and the released distance/clear-path policy. Clear path does not
decide sight, light, target eligibility or spell resources.

Loss of Fly lands on the highest genuine uniform support at or below prior feet,
including a live solid top; creatures never support another creature. Destroying
the supporting cabinet preserves the real prior height until another actual
settlement. All registered support-loss plans preflight before the first occupant
settles. Its real five-foot descent rolls no damage dice and adds no damage-derived
Prone. Equal support is permitted by the accepted physical policy; current strict
cabinet geometry supplies no equal-height surviving support, so no such Source
geometry is invented for a test.

Ordinary supported-top sight, attacks, casts, explicit landing, local descent and
egress are required joins. The preparatory Game guard refuses older action/view
consumers while an actor stands on an object top. That refusal is not final user
acceptance. A hero must have genuine ordinary egress after Fly ends; no free
upward walk, fictional movement link, departure landing or regional flight
shortcut is supplied.

## Persistence and lifecycle joins

[Quiet owner](../../../engine-backend/game_botanical_quiet.py) retains a strict
table by location, captures against `work.game is actual_game` before retirement,
and validates actual current Source geometry. Current noise encounters use the
Source location. It requires genuine native-death authority, State7 and State8;
missing consumers refuse. Quiet flight expiry requires the current room's real
owner. Past room rows are spatial history, never another resource or flight owner.
Airborne departure and cabinet-top departure refuse until actual local landing
or descent is integrated.

The proposed schema order is historical State6 → genuine native-corpse State7 →
scene State8 → later burning migration. The original spatial-only proposal-v2
adds `scene_positions`. The separately preserved successor proposal-v3 adds
`scene_positions` and `native_scene_receipts`, without changing historical State7.
`record-v7-to-v8` adds explicit empty tables to current and precombat snapshots;
it does not reconstruct visited positions. Full complete-snapshot validation
refuses missing current fields, historical future-field conflicts and visited
measured rooms without truthful receipts. Canonical JSON read/revalidation joins
must preserve strict tuple restoration. The existing full-State digest includes
all receipt values. Native and spatial migrations must not be collapsed.

Required shared consumers remain explicit: first arrival before marking visited,
travel/withdrawal capture before location change, quiet ownership around actual
optional-check/CAS transactions and real ticks, arena receipt restoration before
combat, actual Work rebind on replay, capture before aftermath's mode switch and
retirement, canonical save/load/fall/support restoration, and backend transport.
Root owns their integration. Native death stamps come only from genuine native
death consumers; this package does not create them.

Root separately approved preparation of `NativeSceneReceipt`: complete genuine
surviving native Unit snapshots by location, with exact own encounter/Source
fingerprint and actor roster, separate from full-party spatial receipts and Stock.
Actual current authority is `Game.units[combatant.actor]`; existing aftermath
retains only outcomes and otherwise retires native HP/status/positions. Rebuilding
survivors from Source starts would refill resources. First creation is limited to
genuine never-visited Source presence. Existing authority elsewhere is not cloned
into another room. Current Source noise transfers, dead-native body retirement,
elapsed status consumers and genuine turn reset boundaries require reviewed joins.
The native receipt's required nested `dead_bodies` retains complete genuine
dead/HP0 own-native Units separately from surviving resources. The actual Game
retains dead-native footprints, no-stand/enemy difficult cells and the same Source
body/cover/render geometry. These fields are preserved without corpse flattening,
standing correction or a new occupancy rule. First entry never creates a corpse;
missing actual dead-body provenance refuses. Dead bodies are neither Stock owners
nor party resources, hero native-corpse stamps, new loot or revival authority.
Before-retirement versus hydrated complete-frame and forced-fall comparisons
remain required actual integration proof.

Saved old action/reaction/movement flags never grant a new turn. Applicable elapsed
conditions must be advanced by actual consumers; stale timed rows explicitly
refuse. Published Source-v6:87–114 declares only the primary Herbarium measured
frame. Source-v3:118–123's additional noise membership means alerting, and supplies
no cross-room NPC path or placement. A start requiring resources held elsewhere
refuses `native_scene_transfer_consumer_required`; no generic relocation follows
from that list. Same-room combat borrows complete retained resource copies only
after the prior arena is retired. While combat runs, actual Game Units own actions;
saved precombat rows are history and cannot overwrite them.

These native models and guards are a later unexecuted proposal, outside
the 55-test support/scene receipt freeze below.

Static review of this unexecuted successor found that ordinary `Unit.model_dump`
excludes exactly six fields: `unlit_cells`, `obscured_cells`,
`lightly_obscured_cells`, `terrain_cover`, `stat_block` and `species_id`.
The native serializer explicitly retains every field, and strict restoration
requires the complete current Unit field set plus those exact six exclusions.
It refuses a future excluded field rather than silently inventing its default.
Retained visibility/cache values grant no current visibility or Source availability;
actual consumers must reproject them from the genuinely owned frame.
The original unexecuted `native-scene-readset-v1.json` remains unchanged as hash
history. It was a read-set manifest, without an immutable copy of each then-current
owned source file. The serializer revision has a separate frozen raw review packet;
it is not a repair of any executed result or historical save.

Measured quiet Revivify remains held: the reviewed native resolver deliberately
copies only the caster for deferred spending. It requires no pre-existing consent
Game; ordinary quiet spatial identity requires exact State hero references. A
separate trusted current-caster/consent spatial rebind is required. Neither that
caster copy nor ordinary quiet identity is weakened here.

## Evidence and boundaries

Ignored task evidence is under `tmp/measured-scene-runtime/`. Original Root95
receipt SHA `cd8c0743fd8b9eb538322f5d12da34f77fffff3511b381950e413e7c213c2f04`
and original staged bytes remain immutable. Corrected97 raw adoption refused a
changed documentation pin before copying. A conscious successor stage uses
immutable Git `84c1776033e27f4564b8db5c4947d1f23edda8ec` LF blobs, distinguished
from Root's raw tested checkout and publication receipt
`57ed954cfa8b963efba2c91e77804d7ca1f15ece252195152a522f9e7c00eef3`.

Focused attempt1: 7 passed/46 failed at the diagnostic fixture's missing real
fixed combat callback. Attempt2: 51 passed/3 failed from one Campaign record
import and two diagnostic expectations. Original logs/receipts are preserved.
Attempt3: **55 passed**, 29.72s, exit0, actual Game/Program/Work inputs. Receipt
`focused-v3-inputs.json` SHA
`116210add03b9627213c8878c3d3016b24b261c2f2d4eee86f6113ffa5fa2904`;
log SHA `3bbf777329613f9414e3b911a7492f524efac4084ddb91d6d743527ccc4ef4c3`.
Exact staged shared focus-v2 patch SHA
`5bb72218a004484cb80642caedcf402168f90961494372325eef1d460d185c43`
contains real Game MRO/body/fall/object-destruction joins, including batch
preflight. Native State7 and spatial State8 were absent and explicitly refused
in that run. It does not prove quiet persistence or normal UI gameplay.

Native review-v9 patch
`004d33678b56482b6c285f7f83b114668f93cb6ef7320e8e1d031fc623b29caf`
was hash-checked into a separate read-set, SHA
`bd7d65e8a13da2e2abfe2df960a614d3222ca0b0a2a56d0e3eadb55bb5087267`.
It is a reviewed, unexecuted/unpublished prerequisite. State8 proposal-v2 patch
`026ee12f4f6a8e8dfb7523db1d08d8d6f2c65e781e5137031b386b658b7867ba`
is separately staged, unexecuted and not admitted. Complete focused integration,
default local Verify, post-run pin/link/diff checks and scoped publication remain
pending. Hosted Actions are expressly waived and disabled; no browser/services
were launched by this worker.

Successor proposal-v3 patch SHA
`f65c17e57fe600f6347252d1e02d978c0fe4d54bfe096262c0305e818cbcda13`
adds the native table on the same exact State7 predecessor. Its four files passed
AST parsing and predecessor-relative `git apply --check`; no backend run was made.
Native review-v13 later reports120 focused passes while its default run remains
active. Its runtime predecessor is unchanged review-v9; publication/certification
is still pending. The proposed nested dead bodies and new native tests are not
covered by the earlier55-pass receipt.

An additional two-file aftermath proposal, SHA
`153c4ee6400e4f261e236b3a9ce88372a29735a96654a4e5d15b76355806089f`,
passes AST parsing and exact predecessor-relative `git apply --check` only.
It binds the current real combat Work, retains existing cleanup/outcome order,
and validates both captures before assigning either table and before mode flip.
Constructor, travel, arena/native borrowing, elapsed consumers, replay and complete
Campaign hydration remain required separate shared joins.

No private expectations, golden Botanical candidate or original raw trials were
read; no candidate or Source packet was authored. BM24's 0814 selection, first
Champion/Draconic/Life/Thief atL5, actual earned2775 plus15000 party XP →6525 each, connected
optional arcs and severe BM23 LifeDrain remain unchanged.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
