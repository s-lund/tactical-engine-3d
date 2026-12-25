# BM10 — undercastle contract checkpoint evidence

Scope: adapted manuscript v1, scene/state/reward contracts, 120 reviewed English
text assets, 27 withheld expectations, a frozen input manifest and code-grounded
engine gaps. This is authoring delivery, not playable content. There is no
candidate IR, scenario registration, game-code change or art generation.

## Decisions (BM10 grill, answered by the user, 27 September 2026)

| Question | Answer | Where applied |
| --- | --- | --- |
| Recommendation gate | Any filed survey report (full or partial); refusal or abandonment gets none, with no other route in this increment | Manuscript §1; contracts, transitions; cases U02–U04 |
| Entry level | Admit level 1–2 holders of the letter; tune for level 2; warn level-1 heroes | Manuscript §3; `bmu.ilvaren.warning_novice`; U05–U06 |
| Defeat | Add a concede control, "Accept defeat", using existing recovery | Contracts, recovery; U26; ENGINE_GAPS |
| Gold sink | Both the temple healing service and a shop | Manuscript §1–2; contracts, services; U24–U25 |
| Dax quality | +20% price **and** a +1 bonus | +1 to weapon attack rolls and tool checks; declared original mechanic |
| Shop stock | Curated list plus selling | Contracts, services |
| Import evidence | Five independent imports (BM04 method) | Freeze policy; BM13 |
| Size | 5–6 rooms, 2–3 fights | Six rooms, three fights (one with a peaceful alternative) |

## Editorial and paper review

- Claude (Opus 5.5), the primary agent, wrote the work and then reviewed it in a
  separate pass. The [briefs and review](../../writing/blackmarsh-undercastle.md)
  record the scope and the seven corrections made in review.
- Re-read primary RTF lines 139, 220–233, 235–237, 241–243 and 253–255, and SRD
  5.2 Monsters (Skeleton, Zombie, Ghoul, Cultist, Cultist Fanatic, Experience
  Points by CR), Traps (Fire-Casting Statue, Poisoned Needle), Combat Encounter
  Difficulty, Equipment (weapon/armor/gear prices, Lock, Iron Spikes, Torch,
  Thieves' Tools, Selling Equipment, Spellcasting Services), Breaking Objects
  and Level Advancement in `rules/SRD_CC_v5.2.pdf`.
- XP arithmetic re-checked. The intended quartet ends at 1,025 XP each from 350
  (level 3 at 900); from 325 it reaches exactly 1,000. A level-1 partial-report
  party reaches 800 (level 2). Encounter budgets use the SRD table:
  level-2 party of four Low 400 / Moderate 600 / High 800; level-1 party Low 200
  / Moderate 300 / High 400.
- The Swarm of Rats was dropped from the roster: swarm occupancy is unsupported,
  and a silent simplification is not acceptable.

## Local artifact checks

- `scripts/text_assets.py`: PASS. 120 new assets approved with current digests;
  the opening catalog and the legacy allowance are unchanged.
- `adventure_candidates.py check-freeze docs/adventures/blackmarsh/undercastle-freeze.json`:
  PASS. Root Verify now checks this freeze (`scripts/verify.py`).
- The opening freeze, candidate contract freeze and v2 procedure freeze still pass,
  so none of the frozen BM03–BM05 evidence changed.
- `undercastle-expectations.json`: 27 unique case IDs (BM-U01–U27); every inventory
  ID and edge endpoint appears in the contracts.
- Local Markdown links and `git diff --check` pass.
- Root `scripts/verify.py` passed: **1,482 backend tests, 3 skipped**, 842/842
  image decodes, all source/freeze/text/asset checks and TypeScript/lint/frontend
  assertions (local log `tmp/bm10-verify.log`). No code behaviour changed; the only
  code edit adds the undercastle freeze to Verify.

## Freeze and next work

[undercastle-freeze.json](undercastle-freeze.json) pins the manuscript,
contracts and catalog as generation input, with the expectations withheld.
Do not refresh these hashes to pass a check. Changing any input requires a new
reviewed version and, after BM13 starts, a retained record of the old runs.

Next is **BM11**, campaign ownership across districts. BM12 then adds the
district consumers and a versioned candidate contract. BM13 runs the five
independent imports under a procedure frozen after BM12. Engine blockers are
listed in [ENGINE_GAPS.md](ENGINE_GAPS.md#undercastle-bm10).

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
