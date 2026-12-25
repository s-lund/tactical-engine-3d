# C1 Fighter contract and acceptance

Scope: Fighter levels 1–4, including Second Wind, Tactical Mind, Action Surge,
and Champion's level-three features. Shared feat/style/weapon completion remains
the separate C1 checklist item.

## Contract

Source: Classes → Fighter → Second Wind, Tactical Mind, Action Surge, Champion
in `rules/SRD_CC_v5.2.pdf`, read through its `tmp/c1-source.txt` extract.

| Field | Contract | Source |
| --- | --- | --- |
| Identity | `tactical_mind`, Tactical Mind, Fighter class feature at level 2 | pdf; machine ID common-sense |
| Access | Automatically available to a Fighter of level 2 or higher; only after a failed ability check | pdf |
| Economy | Optional 1d10 added to the original check; one Second Wind use spent only if the adjusted check succeeds | pdf |
| Recovery | Shares Second Wind: two uses at levels 1–3, three at level 4; Short Rest restores one, Long Rest all | pdf |
| Target/resolution | Self, original ability check and DC; no new d20, attack, save, damage, healing or target selection | pdf |
| Timing | No Action, Bonus Action, Reaction, slot, Concentration, duration, ritual or components of its own | pdf; n/a for spell-only fields |
| Interactions | Guidance and Advantage/Disadvantage remain in the original check; no offer on success, auto-failure without a roll, or exhausted Second Wind | pdf |
| Optional choice | Backend-owned Use/Skip with stable ID, no timeout; invalid/stale requests spend nothing; pause consequences until answered | existing accepted user policy |
| Presentation | Existing Tactical Mind icon in the decision; display actor, failed total/DC, shared uses and no-spend-on-failure rule; no projectile, impact or persistent VFX | common-sense: modifies a check, not a cast |
| Other targeting cases | Ally/enemy/scenery, cover, ranged-in-melee, multi-tile shapes, overlapping areas and immunities are n/a to the bonus; the original action retains its restrictions | pdf / existing action contract |
| AI | Current enemy AI does not choose Tactical Mind | existing engine boundary |

Second Wind remains a Bonus Action restoring 1d10 + Fighter level, capped at
maximum HP; guaranteed no-op healing refuses before spending (accepted policy).
Action Surge supplies one additional action except Magic, once per Short/Long
Rest. Neither progression nor encounter reconstruction replenishes spent uses.

Champion: weapon and Unarmed Strike attack rolls crit on 19–20; Advantage on
Initiative and Strength (Athletics); optional movement up to half Speed
immediately after any critical hit, without Opportunity Attacks. No new action
or resource cost. Existing movement playback and backend legal destinations
remain authoritative. These mechanical rows are `pdf`; UI/playback is the
existing accepted policy. Level-five and higher features remain out of scope.

## Acceptance tracking

- [x] Tactical Mind success/failure/Skip, depleted uses, stale input and refresh.
- [x] Combat checks and authored exploration checks; preserve original rolls,
  spend the original action once and apply consequences once.
- [x] Saved creator Fighter → sequential level 2 → level 3 Champion → level 4.
- [x] Second Wind, Action Surge, Champion critical/Athletics/Initiative/movement.
- [x] Short/Long Rest, checkpoint reconstruction and spent resources.
- [x] Isolated normal-UI journey and inspected official Playwright screenshots.
- [x] Root verification and isolated browser regressions.

Hosted Verify evidence belongs to the exact pushed commit; its run URL and
result are reported in the commit handoff, not inferred from an earlier run.

## Acceptance evidence — 15–16 September 2026

Official Playwright MCP, 1440×1000, default yaw, disposable data and ports
3047/8047 before a machine reboot; resumed the surviving save on 3048/8048.
The player's live services and saves were not used. Setup-only QA endpoints
in `scripts/qa_backend.py` award XP, select the authored encounter/location,
and control rolls. Creation, level reviews, decisions, deployment, movement,
attacks, abilities, travel, rests, and save/load use the normal UI. This is
feature acceptance, not a claim of completing the entire adventure unassisted.

- Created Human Soldier / Defense Fighter **Ada Fighter**, Greatsword, in
  **Fighter acceptance**, Drowned Mill. Confirmed levels 2, 3 and 4 in order;
  Champion is granted at 3. At 4 chose Strength +2 and Shortbow mastery.
- Sluice Investigation: failed total 9 vs DC 15; refresh retained the pending
  choice. Use rolled 8, succeeded at 17, and changed Second Wind 2 → 1.
  Next Use rolled 1 after a failed total 0, still failed, and retained 1 use.
  Skip retained the original failed total 9 and the same use. HP was unchanged.
- Champion Athletics opened the sluice with Advantage (two scripted 20s).
  Combat Initiative kept 13 from 12/13, +2 = 15; opponents used one grouped
  roll of 8, +2 = 10. Scripted checks do not grant proficiency or subclass.
- Authored bandits, `random.Random(8)`: Greatsword attack spent the Action;
  Action Surge enabled a second attack and spent its one use. A repeated
  encounter retained that spent use. The HUD displays the extra action.
- In combat, enemy Crossbow damage reduced HP 28 → 24. Second Wind rolled
  1 + Fighter level 3, restored HP to 28, spent the Bonus Action and last
  Second Wind use, and left the Action available.
- After combat, L4 increased HP 13/28 → 21/36 and Second Wind 0 → 1 (new
  capacity only); Action Surge stayed 0. At the authored Mill Floor, Short
  Rest kept HP 21 and restored Second Wind to 2, Action Surge to 1. Long Rest
  restored HP 36 and Second Wind 3. Save/load retained level and resources.
- The same progressed Champion, seeded critical encounter `[8,12,13,19]`
  followed by damage faces of 1: Greatsword 19 was a critical, 4d6+4 = 8.
  Accepted Remarkable Athlete movement (6,1) → (6,2) with regular movement
  already zero. HP stayed 36 and the adjacent enemy's Reaction stayed ready.
- Repeated the critical setup with the same Fighter, switched to the empty
  weapon set, then used Action Surge: Unarmed Strike on 19 also crit, dealt
  the unchanged flat 5 damage, and offered Remarkable Athlete. Skip kept the
  Fighter at (6,1), with movement zero and no pending decision.
- Inspected `tmp/visual-checks/fighter-tactical-mind.png`,
  `fighter-action-surge.png`, and `fighter-champion.png`. Tactical Mind has
  its existing icon and readable Use/Skip; Champion destinations and Surge's
  remaining action are visible. No new sprite or world-space VFX is needed.

Automated coverage: `test_tactical_mind.py` exercises success/failure/Skip,
multiple checks in one action, invalid/stale requests, copies/reconstruction,
shared recovery, Entangle escape economy, sequential progression and arena
reset. Existing Champion/mastery/initiative tests cover critical eligibility,
Advantage cancellation and optional movement; Action Surge and equipment
regressions verify that non-Magic actions preserve the ordinary Action for
later Magic. Root verification also checks TypeScript, lint and catalogs.

Pending decisions survive a live-session refresh. They are intentionally not
disk checkpoints: saving is disabled until the choice resolves; a server
restart resumes the last completed checkpoint.

Final local results: 977 pytest passes, 3 existing skips; root code, frontend,
catalog, skill and asset checks passed. `verify.py --browser` initially could
not start its browser cases because the reboot left an abandoned QA lock.
After checking that its process and ports were unused and clearing that lock,
all five browser cases passed individually: adventure smoke, move-and-settle,
Initiative ties, shared supplies and carrying capacity. The three W7 acceptance
harness regressions also passed. `git diff --check` passed.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
