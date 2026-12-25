# BM29 object Attack round preparation

This bounded preparation resolves cabinet strikes and retained native Web attacks
through real `GameSession` Attack/Magic actions, C5 strike budgets, pending
decisions, playback settlement and the actual campaign `Work`. Shared dispatch,
live measured geometry, storage, quiet presentation and player acceptance remain
Root integration work. This document does not certify botanical imports or G3–G5.

The isolated branch starts at native Web publication
`641bf67d643cfcaf02a636ef4b09a63240ecbfe7`, whole Verify
[37184192116](https://github.com/s-lund/tactical-engine/actions/runs/37184192116).
The original v1–v6 contracts, source catalogs, freezes, trials and native Web
publication remain unchanged. No oracle or evaluation files were used.

## Source and reviewed adaptation

The authority is [BOTANICAL_CONTRACTS.md](BOTANICAL_CONTRACTS.md), especially
lines155–156,167–197,208–218, and the named sections in
[rules/SRD_CC_v5.2.pdf](../../../rules/SRD_CC_v5.2.pdf): Attack p177,
Breaking Objects pp177–178, Unarmed Strike p190, Fighter Extra Attack p48,
Savage Attacker p87 and Giant Spider p351. See [NOTICE](../../../NOTICE).
The exact mechanical entries were read, including the printed native Web save
and object rule; this preparation adds no spell-Web escape or timer behavior.

Root separately reviewed and accepted these adaptation boundaries:

- Cabinet requires the actual suitable held melee weapon. Unarmed and Torch
  Strike refuse. AC15/HP10 and Poison/Psychic immunity come from G1. HP0 opens
  its actual container through damage; collection remains a separate action.
- Native Web accepts the printed basic Unarmed Damage profile: actual Strength
  modifier plus Proficiency Bonus, five-foot reach and `1 + STR` Bludgeoning.
  A held weapon does not replace the body profile or require fabricated gear.
  An actual Fear-dropped weapon likewise does not prohibit that body attack;
  dropped held-weapon/native and cabinet strikes still refuse. The actual record,
  carried inventory and dropped-item obligations remain intact.
  Weapon style, Magic/Sacred Weapon, Savage Attacker and weapon mastery properties
  do not enter the basic profile. Existing attack conditions and optional Bardic
  Inspiration retain their normal consumers; an existing Sap next-attack mark
  is consumed by that actual attack roll. Grapple/Shove remain creature-only.
- One authored action round contains the selected hero's real Attack action and
  available Extra Attack strike. Noise never forfeits an unspent strike or grants
  a new action. Explicit Finish/Skip forfeits what remains and settles one round.
- Source success/failure dispatch occurs only after complete settlement. Success
  means the original selected object reached HP0 through genuine round damage,
  not merely that an attack hit. Partial strikes dispatch no authored output.
- The precombat checkpoint contains completed HP/time/fuel/resource settlement,
  then the existing noise encounter starts through the reviewed common latch and
  deployment seam. No named-save checkpoint is allowed during an unfinished round.
- Actual positions, full footprints and blockers come from the caller's typed
  live frame. This preparation refuses measured heights/flight instead of
  inventing coordinates from source location IDs or flattening them.

The supported roster evidence is the reviewed quartet, including a genuinely
advanced Champion5. It does not certify every class's specialized Unarmed,
natural weapon, mastery, ammunition or object spell interactions. Fire Bolt is
the sole supported native-object Magic action in this packet; other spells
require their real released consumers. Alter Self specialized body profiles and
Wild Shape refuse here pending their appropriate common profile hook.

## Owned consumers

[game_authored_object_attack.py](../../../engine-backend/game_authored_object_attack.py)
owns a typed disposable authored-object Unit projection backed by the existing
actual `AuthoredObjectState` HP and container record. Native Web uses its existing
real per-ID owner/table. Range, clear path, actual held profile, defenses and
stale projection checks precede RNG or action spend. Objects do not enter the
creature Sneak/Poison/Trip/Uncanny damage path. Genuine HP0 removes only the scenery
projection at normal settlement/refresh; the durable tombstone remains and all
creature removal delegates unchanged. Attached same-cell native Web attacks are
legal when the actual attachment owns that hero and no wall blocks its contact.

[district_object_round.py](../../../engine-backend/adventure/district_object_round.py)
holds one transient staged actual `Work`, never a second durable State or district
strike counter. Its real Game owns C5 Attack accounting. Each continuation copies
the accepted pending Work and validates its outgoing view before replacement;
failed requests retain the prior owner and RNG. An object transaction ID and
request epoch prevent stale replay; ordinary optional decisions and playback IDs
remain genuine engine primitives. Final settlement copies real party outcomes,
captures native aftermath before normalization, uses the existing one-round clock
and fuel tick, and commits through the actual outer transaction/store CAS.

Context variables bind pointers to the actual Work tables through the existing
optional replay; they hold no shadow HP table. Normal rollback restores the actual
authored/native tables and preserves the Work RNG identity.

## Ignored exact shared review packet

`tmp/object-attack-v1/shared-hooks.patch` proposes changes against the exact green
base; `stage_packet.py`, `pins.json`, `run_staged.py` and `test_actual_api.py` preserve
the precise reproducible ordinary-grid snapshot. Root alone owns production edits.
The accepted v7 runtime module is copied byte-identically from publication
`a182e0823839005070fa505c78395b1f0b6eb01b` as a pinned dependency, not a new shared
definition. The exact `game_c5_fear.py` Git object from green publication
`f37a4f786d1e7819fdc07f07b7c07533b281a45e` is an additional ignored probe-only
dependency. Its real drop and held-record reconciliation helpers create the
body-attack test state; this snapshot does not install Fear spell dispatch or
claim a full Fear casting journey. Fourteen actual shared paths are proposed:

| Shared path | Real consumer seam |
| --- | --- |
| `models.py` | Native/authored object Unit kinds |
| `srd/status.py` | Native source-owned restriction aggregation |
| `game_status.py` | Native permanent-source tick exclusion; no generic rounds0 expiry |
| `srd/effects.py` | Actual native restriction projection |
| `srd/abilities.py` | Printed Fire Bolt native-object admission |
| `game.py` | Class-owned apply wrapper and native AI/contact hooks plus object mixin |
| `adventure/district.py` | Genuine v7/object consumer dispatch and actual combat binding |
| `adventure/district_combat.py` | Capture actual native aftermath before normalization |
| `adventure/composition_current.py` | Direct typed7 validation and actual transitive import checks |
| `campaign_api_models.py` | Closed begin/continue/finish intents in existing Intent union; pending view |
| `campaign_player.py` | Actual pending projection and completed prospective commit validation |
| `campaign_api.py` | Typed intent dispatch and quiet/load switching guards |
| `campaign_manual_saves.py` | Keep existing typed IntentEvent history while pending; refuse partial save |
| `session_runtime.py` | Roll back actual pending owner, finish closure and manual event/origin history |

No event kind, durable schema/digest bump, dummy handler, legacy projection,
filtered error, authored combat effect or duplicated attack counter is introduced.
The same typed Candidate7 and real `Package/compose` reach real API sessions.
Original manual versions1–6 retain their existing models/digests. Root's separately
reviewed storage release must compose these seams with its actual later schema.

The real API failure probe found that restoring Work alone left manual replay
events from a failed outgoing response. The proposed middleware captures and
restores exact `_manual_origin`/`_manual_events` presence/content only under its
existing no-durable-commit rollback guard. See the learning record. Quiet-clock
tests also require the native permanent-source tick exclusion already present in
the frozen native review packet: spider death and rounds0 do not destroy an HP5 Web.
The separate `legacy-native-tick-negative.log` retains both real API failures
with only that tick hook absent: unchanged generic expiry removes the status
marker while authoritative HP5 persists, and `campaign_web_status` refuses it.
Those negative results are evidence for the required shared hook, not passes.

## Evidence and remaining gates

The owned core tests and ignored composed actual API tests use synthetic
diagnostic IR, the genuine unchanged opening@1/undercastle@3/lowerworks@1 objects,
real confirmed quartet advancement, actual `TestClient`, session middleware,
Work/check/RNG, JSON/SQLite stores, CAS and manual save replay. Diagnostic positions,
fuel, seeds and prior damaged HP are declared fixture setup, not earned evidence.

`tmp/object-attack-v1/staged-final-v2.log`: **41 passed in116.31s**. This includes
ordinary C5 double misses, HP/immunity/stale-profile/clear-path guards, held-weapon
Unarmed damage without weapon bonuses, exact import orders, ordinary optional
Bardic Use/Skip replay, partial-round save/quiet refusal, genuine failed store CAS,
failed outgoing projection rollback, request idempotency, destruction-only output,
immediate noise-fight named save/fresh load and one-/two-owner native Web quiet
clock/source-death/persist/release. Same-cell destruction followed by actual
settlement/reachable refresh is explicitly tested.
Both one-/two-owner variants also use the pinned real Fear drop/reconciliation
helpers, preserve those obligations through actual fresh load, reject actual
dropped held/native and cabinet requests without Work/RNG/pending changes, then
perform genuine basic body strikes without weapon bonus leakage or inventory loss.
The earlier passing `staged-fifth.log` and `staged-final-v1.log` remain retained;
they precede the independently reviewed dropped-weapon admission correction.
The plain unchanged-base owned/native check in `owned-native-final-v1.log` passes
**53 tests in12.40s**, separately from the ignored composed API snapshot.

Earlier unsuccessful fixture, API accessor, playback-epoch, snapshot rebuild and
missing manual-history rollback probes remain under the ignored packet with their
original logs. They are not counted as passes or overwritten.

Final local root verification and publication remain pending until recorded in
the final handoff. Passing preparation probes certify neither production shared
registration nor the source's measured scene. Root must integrate/review the exact
shared hooks, measured full-footprint frame/geometry, later storage/quiet owner,
actual player intent/menu/overlay controls, art/browser use and G3–G5 earned gates.

Implementation/preparation reviewer: `/root/g2_v3_contract_review`.
Source/adaptation and production integration reviewer: `/root`. No independent
generator context or writing-model authorship is claimed.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
