# 2026-12-12 — Blackmarsh Vasan Succession sequential integration

Scope: Merged `feat/blackmarsh-vasan` (Phase 1 isolated package) onto `master` and completed the
deferred sequential gate: shared K1/K3 registries, live SRD 5.2 combat traits, `campaign_arcs`
integration (`campaign_arcs_vasan.py`), asset registration/sync, `VasanArcWorkspace` UI, and
isolated Playwright QA (`scripts/qa_vasan_live.py`, ports `:3093`/`:8093`).

## 1. Circular registries: Vasan K1/K3 declarations had to move into the shared modules

- **Symptom:** The handoff asked to "append `VASAN_FACTIONS` / `VASAN_K3_CLOCKS` into
  `BLACKMARSH_*`", but `vasan_operations.py` imports `k1_factions`/`k3_travel`, so importing the
  other way round would be circular.
- **Fix:** The declarations now live in `k1_factions.py` (`faction.bm.vasans`,
  `BLACKMARSH_VASAN_KNOWLEDGE`, `VASAN_WITNESS_REPORTS`) and `k3_travel.py`
  (`BLACKMARSH_VASAN_CLOCKS`, `BLACKMARSH_VASAN_LEGS`, both folded into `BLACKMARSH_ALL_*`).
  `vasan_operations.py` keeps the old names as aliases so Phase 1 tests are unchanged.

## 2. `PlayerCampaignSession.state` is a deep copy

- **Symptom:** Test setup lines such as `session.state.location = "loc.bm.market"` or
  `session.state.party.currency_gp = 400` silently did nothing (the Raven test's
  `class_level = 9` loop has the same latent no-op).
- **Fix:** Tests that must stage state use `session._work.state`; everything else goes through
  real intents. Do not trust a passing assertion that depends on a write to `session.state`.

## 3. `loc.bm.market` is not a real Castle Blackmarsh location

- **Symptom:** The Phase 1 signet hook descriptor targeted `loc.bm.market`; the hub hook never
  appeared because the campaign IR has no such room (`CASTLE_HUB_LOCATIONS` lists it, but the
  graph only has harbor/temple/inn/landing/tower/beacon/lower/store).
- **Fix:** The additive 0913 jeweler hook now targets `loc.bm.harbor`
  (`CASTLE_BLACKMARSH_SIGNET_HOOK.target_location`, `SIGNET_HOOK_LOCATION`).

## 4. PowerShell 5.1 `Get-Content | Set-Content` corrupts UTF-8 sources

- **Symptom:** A quick in-place replace produced `â€”` mojibake in `campaign_packages.py` titles and
  a UTF-8 BOM on two files.
- **Fix:** Repaired via `s.encode('cp1252').decode('utf-8')`, stripped BOMs. Use the edit tool or
  Python for source edits; never PS 5.1 `Set-Content` on non-ASCII files.

## 5. Bloodied Frenzy was never live

- **Symptom:** `bloodied_frenzy` existed on Raven/Vasan blocks but only the balance harnesses read it.
- **Fix:** `srd.creatures_vasan.bloodied_frenzy_active()` now grants Advantage on attack rolls
  (`combat._attack_roll_flags`) and saving throws (`srd/saves.py`) while Bloodied, per
  Monsters → Berserker (p. 260, rules/SRD_CC_v5.2.pdf). This also applies to Raven orc berserkers.

## 6. Live QA needs the initiative/decision prompts drained

- `Alert: Initiative Swap` and tied-initiative dialogs intercept pointer events over
  `Withdraw & Regroup`; `qa_vasan_live.py` skips open decision dialogs before withdrawing.
- `scripts/qa.py` creates directory junctions (`mklink /J`), which the command sandbox blocks;
  run the QA driver outside the sandbox (it still only binds loopback QA ports and uses a
  disposable `ENGINE_DATA_DIR`).

## 7. Live visual QA & Windows sandbox notes

- **Visual inspection caught 3 real UI/campaign defects** that unit tests missed: Taldane's armory
  cache prompt read `"Search the wreckage"`, Tavis's `1515` shrine restoration (`40 gp`) and
  class-legal scroll shop were not wired into `campaign_arcs_vasan.py`, and `Party XP` rendered
  with OS locale dots (`112.000`) instead of `toLocaleString("en-US")` (`112,000`). All three
  were fixed, covered by regression assertions, and re-verified in fresh Playwright captures.
- **Windows sandbox + `TestClient` / `asyncio.new_event_loop()`:** Running `fastapi.testclient.TestClient`
  inside the Windows command sandbox hangs on loopback socketpair creation; run backend pytest
  suites that import `TestClient` outside the sandbox while keeping `--without-backend` static,
  asset, lint, and TypeScript verification inside the sandbox.
