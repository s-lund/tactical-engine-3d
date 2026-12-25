# Foreign Fog readers — Source preparation

31 October 2026. Source-only work by the responsible foreign-Fog worker. No backend
imports, tests, services, browser or Git run is authorized. Historical Native
V12, ReactionV2 and the earlier owned files remain unchanged. Root owns shared
composition, independent review, execution, publication and acceptance.

## Existing ability contract and unchanged rules

Canonical read: Fog Cloud p133, `rules/SRD_CC_v5.2.pdf`, PDF SHA256
`cf18e1f88a360646940b6fada63fd1bd04c1c02581ca668a9115c2f4577bf8aa`.
Existing E6 contract: `docs/combat-engine-work.md`. This is a consumer correction,
not a new spell, cast option, targeting rule or elapsed clock.

| Checklist fields | Retained contract | Source |
| --- | --- | --- |
| Name/section/label | Fog Cloud, Spell Descriptions p133 in the canonical PDF | pdf |
| Machine identity/kind | `fog_cloud`, spell; existing stable area IDs | common-sense/pdf |
| Class/level/preparation | Rank1 Conjuration; Druid/Ranger/Sorcerer/Wizard; existing legal selection/access, no new grants | pdf |
| Reuse/art identity | Existing Fog assets and procedural mist; no new asset | common-sense |
| Cost/slot/payment | Action, rank1+ slot, existing legal confirmation payment; no-spend preview/cancel | pdf/common-sense |
| Concentration/duration | Concentration up to1hour; actual existing source-owned elapsed consumers | pdf/user |
| Rest uses/ritual/components | Slots bound uses; not Ritual; V/S; existing sandbox policy unchanged | pdf/user |
| Shape/origin/range/radius | Sphere at chosen point within120ft; radius20ft plus20ft per higher rank | pdf |
| Grid/height | Existing fixed floor-point origin, admitted measured max-axis sphere and real Source solids; no relocated origin or absent caster body | user/common-sense |
| LOS/line of effect | Existing clear-path rules and energy-shadow ray kernel; Fog obscures sight without creating a physical wall or Cover | pdf/user |
| Valid targets/friendly fire/maximum | Area affects all applicable sight rays/occupants, including allies/caster; no creature target count or selective exclusion | pdf |
| Preview/cancel lists | Existing backend targeting/area lists and cancellation; n/a new lists because no cast interface changes | common-sense |
| Resolution/save/DC/crit/damage | Heavily Obscured; no attack, save, DC, critical or damage | pdf |
| Healing/tempHP/condition cure | n/a, no healing or cure | pdf |
| Forced movement/terrain/defenses | n/a, no movement/terrain change/resistance/vulnerability or cover bonus | pdf |
| Partial/multitile/self/empty | Existing actual sight samples and rays; full footprints and occupied bodies stay real; empty cloud useful | pdf/user |
| Immune/downed/wrong condition | Existing sense/incapacity/death eligibility stays with sight consumers; no new immunity or body/turn grant | pdf/user |
| Ranged-in-melee | n/a to Fog resolution, no attack roll | pdf |
| Existing Concentration/overlap | Actual source replacement/expiry; independent clouds combine by union, not new lifetime or refund | pdf |
| Entry/exit/strong wind | Existing rays track physical position and admitted cloud energy; existing declared strong-wind dispersal only | pdf/user |
| Adventure tags/AI | No new tag interpretation or AI spell-selection policy | user |
| HUD/icon/travel/impact/persist/pose | Reuse shipped Fog icon/cloud/pose/playback; no new art/UI text/API | common-sense |
| Primitives/resolve | New read-only actual area registry adapter plus ignored shared-reader proposals; no duplicated producer/clock/cache | user |
| Check/fix | Source inspection and frozen dependency SHA checks here; parsing/imports, pytest and inspected browser checks remain Root-held | user |

## Required custody

The full Main Support Action module is the dependency, SHA256
`4277aaff89e980e08fe2ef0f4b2afd40512dd8c93083805b032517e629fe14b6`.
Do not replace it with the smaller Native forecast excerpt. Current reads use
V12 `actual_current_source_areas`; detached reads use the separately proven
timer plus `local_source_areas`. Sources/areas remain the actual resource-owned
objects with genuine stored origin room/encounter/Source fingerprint. An absent
caster supplies identity and Concentration only, never a local body, feet, eyes,
occupancy, support, target or obstacle observer. No reader mutates duration,
resources, RNG, area IDs, local roster or a World location.

The old Fog kernel passes the source into `obstacles` as an observer. That is
not valid for a foreign resource reference. The proposed factoring will retain
the exact ray-intersection/energy-shadow algorithm, while deriving foreign
cloud energy obstacles from the real room bodies/Source geometry independently
of that absent source. Five-foot creature sight points, support-top feet,
floor/gallery origins, blocked solids and existing height semantics stay intact.

One persistent party location and the released Spider/Tree roster constrain
causal coverage. A real party Fog after departure is in the detached old room;
the party moved together. Do not fabricate a split party or native Fog spell to
claim a current Support/foreign-caster positive case. Real paid old-room Fog,
last-room binding, expiry/death/Concentration replacement and strict no-body
reads are the required cause chain; other released current forecasts stay
read-only and local behavior must be preserved.

`refuse_unjoined_foreign_fog_forecast` remains fail-closed until Root verifies
the real shared joins. This Source task does not remove that gate, certify
Main/G3/BM33, create a PR, or claim new runtime/player acceptance. Actions remain
waived/disabled.

## Reviewable delivery and exact joins

The existing source-v1 draft and its frozen shared files are preserved. The
owned helper/test/preparation before-images are retained in ignored
`tmp/foreign-fog-readers/source-v2/before/`. The source-v2 packet contains exact
copies of the four source-v1 shared patches, whose before hashes match the
frozen `tmp/bm-nqr3` inputs. Nothing in that packet is installed automatically.

1. `adventure/botanical_spell_volumes.py`: factor the existing fixed-origin
   volume and ray/energy-shadow closure into `_fog_volume` and `_fog_ray_query`.
   The original local `fog_ray_test` retains its original obstacle observer.
2. Full `game_botanical_support_actions.py`: allow an observer-free room-energy
   obstacle query using the actual room's mechanical cover and actual bodies;
   join both `_visible` and `_forecast_floor_visible` to `fog_ray_tests(game)`
   inside their existing Support scope. Preserve their real forecast samples.
3. `adventure/botanical_sight.py`: ordinary measured creature sight reads
   `context_fog_ray_tests` with the exact context, roster and participants.
4. `game_status.py`: declared strong-wind cleanup enumerates actual local
   source areas so an absent source can be ended by the existing consumer.

`measured_floor_visible` is an owned actual-position floor reader for genuine
detached natives. It reads existing sight points, clear solids, lighting and
the same Fog closure; it grants no forecast body, movement, support or target.
The Support forecast retains its original body samples and delegates only its
Fog enumeration. Clear-path spell targeting remains separate from visibility.

Defined tests now trace genuine paid Fog through normal departure to the
actual detached native timer/receipt, exact source and area references,
native-to-native sight and native-to-floor sight. Full-duration expiry reopens
both sight paths. Existing cases cover death, replacement, wind, independent
paid overlap, gallery height, lighting, copied participants and changed source
origin. Added cases reject an equal copied Game under the active timer scope
and compare local paid Fog against the original ray kernel at multiple heights.
The intentional wind cleanup explicitly opts out of the read-only assertion;
all observation operations continue to assert unchanged state, RNG and identity.

These are source definitions, not passing results. No imports, tests, services,
browser, Git or hosted Actions were run in this worker. Root must review the
single packet, compose its shared joins with Native/Reaction/Quiet and full
Support, and explicitly release isolated focused execution. The unchanged
`refuse_unjoined_foreign_fog_forecast` gate still blocks unsupported current
forecast combinations. A genuine current Support/foreign-caster positive is
unavailable with the one-location party and released Spider/Tree casters.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
