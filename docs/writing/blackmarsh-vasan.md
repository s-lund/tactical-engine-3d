# Blackmarsh: Vasan Succession & Coastal Conflict — Scene Briefs & Editorial Review

Date: 11 December 2026

Catalogs:
- [`content/text/blackmarsh_vasan_slice1.yaml`](../../content/text/blackmarsh_vasan_slice1.yaml) (Slice 1: `2411`, `1515`, `2707`, `2706`, `2015`, `1406`)
- [`content/text/blackmarsh_vasan_slice2.yaml`](../../content/text/blackmarsh_vasan_slice2.yaml) (Slice 2: `2505`, `2509`, `2704`, `0913` signet hook, Thingstead settlement)

Authoring & Review Disclosure: Written in a dedicated prose-authoring pass by the primary agent and audited in a separate same-agent continuity/editorial review pass against `docs/writing/guide.md`, `docs/adventures/blackmarsh/vasan/MANUSCRIPT.md`, `CONTRACTS.md`, `X2_BALANCE_REVIEW.md`, and `rules/SRD_CC_v5.2.pdf`. No independent second model or external reviewer is claimed.

---

## 1. Scene Briefs & Voice Profiles

### Shared Reused Profile
- **`narrator`:** Copied verbatim from `content/text/blackmarsh_borders.yaml` / `blackmarsh_legacy.yaml` — clear present-tense low fantasy; one orienting detail followed by the actionable feature; never dictates player feelings or promotes unverified rumors to established truth.

### New Vasan Cast Profiles
- **`actor.bmv.bjarni` (Chief Bjarni, `2411` Ysby, `Ftr5`):** Weather-hardened harbor chief of a sleepy eighty-soul fishing hamlet that once sheltered Vasa exiles (`RTF L388–391`). Terse, pragmatic, neutral broker between Taldane and Gamla; admits `rumor.bm.08` openly as harbor talk while keeping his own nets out of noble feuds.
- **`actor.bmv.tavis` (Tavis of Mannann, `1515` Shrine, `Clr8`):** Sea-priest sworn to aid shipwreck survivors (`RTF L332–333`). Calm, attentive, practical; gives exact coastal bearings, sea-ward healing, and fair warning of Egil's dawn fleet.
- **`actor.bmv.kostbera` (Kostbera, `2707` Driftwood Hut):** Isolated seeress on a wave-swept spit who burns driftwood and kelp for food and supplies (`RTF L412–413`). Spare, salt-sharpened phrasing anchored in ember, tide, and driftwood; never fabricates false rumors or claims divine certainty.
- **`actor.bmv.egil` (Egil Longhair, `1406` Raiding Fleet, `Ftr8`):** Bold longship chief resting two crews of 75 warriors before a sunrise strike (`RTF L324–325`). Brash and greedy when supplied, coldly calculating once `2015` return-stores are lost or challenged in open holmgang.
- **`actor.bmv.ragnar` (King Ragnar the Ringless, `2505` Castle Taldane, `Ftr9`):** Proud exile king slumped in drunken bitterness over his lost finger and stolen signet ring (`RTF L394–399`). Slurred, snapping, dog-bitten resentment while broken; sharp, regal iron once sobered by the signet ring or crisis.
- **`actor.bmv.yngvar` (Chief Yngvar, `2509` Gamla, `Ftr12`):** Blunt farmer-warlord guarding prosperous swamp-ringed holdings (`RTF L400–403`). Measured scorn for Ragnar's stupor; speaks like a Thingstead law-giver and veteran champion who yields only to true strength or formal compact.
- **`actor.bmv.kalfvald` (Chief Kalfvald, `2704` Daretop, `Ftr8`):** Aging loyal chief past his prime who feeds Castle Taldane (`RTF L406–409`). Gravel-voiced, stubbornly bound to sworn oaths even as breath fails him.
- **`actor.bmv.hamdir` (Hamdir, `2704` Daretop, `Ftr7`):** Kalfvald's restless, skeptical son (`RTF L406–409`). Sharp-tongued, protective of Daretop's barns and kin over Ragnar's dreams of Vasa; willing to trade grain allegiance or cross steel in the yard.

---

## 2. Knowledge Boundaries & Continuity Locks

1. **Canonical Names & Aliases:** Runtime prose consistently displays **Castle Taldane** (`2505`) and **Gamla** (`2509`), never inventing conflicting names or forcing one fixed succession winner.
2. **Epistemic Separation:** `rumor.bm.08` ("King Ragnar's grip on the throne of Castle Taldane is weak. Civil war is about to ensue", `True`) begins as heard harbor rumor in Ysby (`rumor_heard`) and becomes verified only after inspecting `2505`/`2509`/`2704` directly.
3. **Bounded Forces & Honest Combat Warnings:** Pre-combat warnings accurately disclose bounded skirmish threats (`2015` Pack Tactics + Bloodied Frenzy; `2706` Giant Crab Claw Grapple DC 11/14; `1406` Egil's lethal unweakened rush vs sabotaged vanguard; `2509` Yngvar `Ftr12` lethality vs formal Holmgang `<= 25%` HP yield) without promising 150-man or 200-man tactical brawls or ship-to-ship cannon rules.
4. **Revisit & Branch Accuracy:** Location descriptions split into `initial` / `guarded`, `sabotaged` / `cleared`, and post-settlement variants so revisits never claim Egil's ships remain poised after defeat/withdrawal or that Ragnar slumps drunk after ring restoration.

---

## 3. Editorial & Continuity Review Log

- **Pass 1 (Drafting):** Authored complete English text assets across `content/text/blackmarsh_vasan_slice1.yaml` and `content/text/blackmarsh_vasan_slice2.yaml` covering all site/location names, descriptions, NPC dialogues, omen beats, combat warnings, noncombat parity prompts, and all four succession endings.
- **Pass 2 (Read-Aloud, Rules & Digest Verification):**
  - Verified zero unlicensed trademarks (`D&D` / `Dungeons & Dragons`) and verbatim SRD 5.2 / Blackmarsh attribution discipline.
  - Verified exact prices, XP values, and rest rules match `CONTRACTS.md` and `vasan_operations.py` 1:1.
  - Verified `narrator` profile matches existing catalogs verbatim so `scripts/text_assets.py` cross-catalog speaker check passes cleanly.
  - Computed and verified exact SHA-256 `review.digest` values via `scripts/text_assets.py --inspect` before marking every asset `review.status: approved`.
- **Pass 3 (26 December 2026 — B3 Diegetic Place Names & Warning Cleanup):** Replaced raw hex numbers (`1406`, `2015`, `0913 hook`) and statblock/planning labels (`Ftr9`, `Ftr12`, `CR 5/7/9`, `Non-lethal`, `high-tier`) across 10 assets in `blackmarsh_vasan_slice1.yaml` and `blackmarsh_vasan_slice2.yaml` with natural coastal landmarks and plain tactical stakes. Same-agent edit and read-aloud continuity review (no independent second model claimed); digests refreshed via `scripts/text_assets.py --inspect`.
- **Pass 4 (28 December 2026 — Slain Claimants):** Added five assets to `blackmarsh_vasan_slice2.yaml`: `bmv2.ragnar.slain` (result after Ragnar dies; the engine used to repeat his living, drunken line), `bmv2.taldane.fallen` (revisit narration for Castle Taldane without its king), and `bmv2.ending.contested_standoff.ragnar_slain` / `.yngvar_slain` / `.both_slain` (a contested moot no longer names a dead claimant as ruling). Continuity check: the texts name no successor, count no dead huscarls, promise no reward, and work for both a killing in open battle and a betrayed holmgang. `bmv2.taldane.fallen` also holds after another ending is settled. Same-agent edit and read-aloud review (no independent second model claimed); digests from `scripts/text_assets.py --inspect`.

---

Blackmarsh setting credit: Robert S. Conley, copyright 2011, Bat in the Attic Games; CC BY 4.0. Rules terminology grounded in `rules/SRD_CC_v5.2.pdf` (see repo-root `NOTICE`).
