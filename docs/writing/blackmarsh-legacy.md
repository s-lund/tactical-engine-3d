# Blackmarsh: Atacyl's Legacy (Slice 1) — Scene Briefs & Editorial Review

Date: 10 December 2026  
Catalog: [`content/text/blackmarsh_legacy.yaml`](../../content/text/blackmarsh_legacy.yaml)  
Authoring & Review Disclosure: Written in a dedicated prose-authoring pass by the primary agent and audited in a separate same-agent continuity/editorial review pass against `docs/writing/guide.md`, `MANUSCRIPT.md`, `CONTRACTS.md`, `X2_BALANCE_REVIEW.md`, and `rules/SRD_CC_v5.2.pdf`. No independent second model or external reviewer is claimed.

---

## 1. Scene Briefs & Voice Profiles

### Shared Reused Speakers (Copied Verbatim from Frozen Catalogs)
- **`actor.bm.mara` (Mara Venn, Temple of Thor):** Verbatim from `blackmarsh_opening.yaml` — plain, attentive, businesslike; states exact gold, limits, and risks without salesmanship.
- **`actor.bmu.ilvaren` (Warden Ilvaren Sael, Castle Gate):** Verbatim from `blackmarsh_undercastle.yaml` — formal, measured, courteous; rule first, then reason; no flattery.
- **`narrator`:** Verbatim from `blackmarsh_opening.yaml` — concrete present-tense low fantasy; never dictates player feelings or promotes rumors to facts.

### New Slice 1 Speakers
- **`actor.bml.maren` (Elder Maren Vael, 1214 Surviving Coven):** Aging marsh warlock who watched Atacyl slaughter half her circle a century ago. Dry, unsentimental, weary of old loyalties; bargains strictly for survival against Darkheart's expanding hold. **Forbidden:** must never hint Atacyl survived or lives in Jorvik; must never claim divine authority or offer free miracles.
- **`actor.bml.darkheart` (Sir Autse Darkheart, 0918 Wraith Commander):** Former veteran knight-commander turned undead wraith forty years ago. Clipped, martial, frigidly proud; treats the conclave bluff as an active garrison post held by oath alone. **Forbidden:** must never claim Atacyl still lives or commands him now; must never confirm the rumored mind-control helmet.

### Knowledge Boundaries & Continuity Locks
1. **Rumor 13 Lock:** Tavern rumors of Atacyl in Jorvik are presented strictly as unverified gossip when Mara mentions them, and are explicitly contradicted by Elder Maren's testimony and Darkheart's own words/orders.
2. **Exact Mechanical Disclosure:** Every pre-combat warning states the true SRD 5.2 hazard — Wraith `Life Drain` reduces Hit Point maximum on a hit with **no saving throw**, reaching maximum 0 kills outright, Wraiths can raise a fresh Humanoid corpse as a Specter within one minute, and **sunlight** (`Daylight`, `Sunbeam`, or open roof shutters) weakens them via `Sunlight Sensitivity`.
3. **Exact Economic & Rest Truth:** Choice labels state exact gold prices (`120 gp` Temple restoration, `60 gp` allied Coven restoration, `150/300/350/400/500 gp` scrolls) and exact rest boundaries (Short Rest at sunlit Bluff Overlook; Long Rest at Castle Blackmarsh only).
4. **Revisit Accuracy:** Every room has separate guarded/cleared or shutter-closed/shutter-open variants so no static paragraph claims enemies stand watch after defeat or shutters remain closed after opening.

---

## 2. Editorial & Continuity Review Log

- **Pass 1 (Drafting):** Authored 47 complete English assets covering site/location names, Mara Venn's offer/L5 warning/settlement/restoration/scroll prompts, Warden Ilvaren's briefing and ledger/orders deliveries, all five 0918 bluff locations (guarded/cleared/sunlit variants + pre-combat Life Drain warnings + Darkheart's challenge), and both 1214 Coven island locales (Maren's eyewitness account, alliance pact, ward charm briefing, Marsh Restoration, and hostile aftermath).
- **Pass 2 (Read-Aloud & Fact Check):**
  - Verified zero references to unlicensed trademarks (`D&D` / `Dungeons & Dragons`).
  - Verified zero text suggesting Atacyl survived or returned, and zero confirmation of the rumored mind-control helmet.
  - Verified every gold amount (`450 / 150 / 120 / 180 / 120 / 60 gp`), shutter action, and rest policy matches `CONTRACTS.md` and `adventure/legacy_operations.py` 1:1.
  - Verified reused speaker blocks (`actor.bm.mara`, `actor.bmu.ilvaren`, `narrator`) are byte-for-byte identical to `blackmarsh_opening.yaml` and `blackmarsh_undercastle.yaml` so `scripts/text_assets.py` cross-catalog speaker check passes cleanly.
  - Inspected exact fingerprints via `uv run --project engine-backend --locked python scripts/text_assets.py --inspect blackmarsh_legacy` before marking all 47 assets `review.status: approved`.
- **Pass 3 (26 December 2026 — B3 Copy Cleanup):** Removed planning/statblock notation (`CR`, `X1`, `(Hex 0918)`) from `bml.scriptorium.warning`, `bml.barracks.warning`, `bml.sanctum.warning`, and `bml.doc.conclave_ledger` while preserving exact tactical hazards and source facts. Revised and continuity-reviewed aloud by the same agent (no independent second model claimed); digests refreshed via `scripts/text_assets.py --inspect blackmarsh_legacy`.

---

## 3. Attribution

Blackmarsh text and cartography: Robert S. Conley, copyright 2011, Bat in the Attic Games; CC BY 4.0. Rules terminology grounded in `rules/SRD_CC_v5.2.pdf` (see repo-root `NOTICE`).
