# BM22 presentation findings

Primary implementation and separate same-agent review, 1–2 October 2026.

* Imported description variants live beside the composed v1 program. Validating
  chapel art against only the program rejected the accepted unsealed text ID.
  The companion now receives the session's validated imported description IDs,
  checks that each selector belongs to its room, and chooses art from the resolved
  backend description. All default and variant URLs participate in disclosure
  collision checks. No new frontend gameplay selector or frozen import edit.
* A fifth map tab wrapped onto another line and flex-shrank the 1366×768 map to
  about 33 pixels. Keep the map's bounded region at a 320-pixel minimum with no
  flex shrink; let its surrounding panel scroll. The inspected final ordinary
  HUD has usable controls and map at 1366, 1920 and 3440 widths.
* Wight weapons outside crown-to-sole extent reduced body scale. Wide attack
  stance/sideways blades also failed center/feet checks. Regenerate those source
  frames with a compact stance and contained gear. An upright downed crouch did
  not read as fallen; use a side collapse with limp empty hands. Remove extra
  arrows and repair wrong NW facing. Clear only the reviewed enclosed West
  background gap with a seed. Five sheet checks, gray/checker review, four live
  idle yaws, held poses and matching HUD portrait then pass. Do not change the
  locked billboard placement or alpha pipeline.
* An unseeded settlement transport test let AI turns randomly down its fighter
  before the walk under test. Give this one fixture a fixed Random(7) session;
  leave gameplay and HTTP semantics intact. Its duplicate acknowledgement still
  preserves the next walk's playback ID and rejects stale settlement.
* A disposable drain UI fixture initially changed only the combatant, causing
  campaign_hero_hp validation to refuse the next transaction. Seed both the
  unit and its character record consistently before starting the encounter.
  The UI paints 19/19 current HP with a seven-point maximum reduction marker.
  It never subtracts the reduction again. Real Life Drain and persistence remain
  BM20/BM21 evidence (Wight, rules/SRD_CC_v5.2.pdf; see NOTICE).
* Freeze release hashes refer to the historical freeze. A successor release
  must retain prior released entries and those historical hashes; refreshing
  them to current runtime file hashes fails validation. The BM22 record advances
  only the already released campaign_player.py presentation path.
