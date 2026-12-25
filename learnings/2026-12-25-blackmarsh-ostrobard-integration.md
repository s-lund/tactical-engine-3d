# Blackmarsh — Ostrobard Heartland & Dragonbane Integration Learnings (25 December 2026)

## Scope

Full implementation, art generation (4-pose 8-direction sprite maps + portraits + scenes as 3D modelling foundations), verification, and isolated live Playwright playtest of the 7-hex **Ostrobard Heartland & Dragonbane (L5–10)** optional Blackmarsh campaign arc (`1305`, `1002`, `1103`, `1503`, `1302`, `1506`, `1706`).

Rules authority: `rules/SRD_CC_v5.2.pdf` (`Centaur Trooper` p. 269, `Griffon` p. 292, `Hippogriff` p. 295, `Roc` p. 317).

## Root Causes & Reusable Findings

1. **`Unit` model fields for oversized creatures and custom trait payloads:**
   - `Unit` tracks square footprints via `footprint_w` and `footprint_h` (not `footprint_squares`), movement via `speed_feet`, `movement_max`, and `movement_remaining`, and validates `spell_modifiers` as `dict[str, dict[str, Any]]`.
   - Writing raw scalars into `unit.spell_modifiers` fails Pydantic validation; store custom regional creature trait metadata under a nested dict key (e.g., `unit.spell_modifiers["ostrobard_traits"] = {...}`).
2. **Non-overlapping Gargantuan (`4×4`) multi-boss arena placement:**
   - `campaign_arcs._build_arc_arena` previously assumed small/medium enemy footprints (`1×1`), which would overlap two Gargantuan `4×4` Rocs in `encounter.bmo.1706_roc_unprepared`.
   - Placing enemies with footprint-aware collision checks (`footprint_w × footprint_h` occupancy set with wide arena fallback) guarantees clean separation for `2×2`, `3×3`, and `4×4` foes.
3. **Live combat checkpoint `ArcId` literal union:**
   - Adding a new regional arc requires updating `ArcId` in `engine-backend/campaign_live_checkpoint.py` in addition to `campaign_arc_contract.ArcTarget`, `campaign_regions.py`, `campaign_arcs.py`, `campaign_api_models.py`, and `campaign_packages.py`. Missing `campaign_live_checkpoint.ArcId` surfaces only when entering real live tactical combat from a persisted campaign session.
4. **Preserving Schema 13 & immutable baseline SQLite fixtures when extending K1/K3 ledgers:**
   - Existing immutable SQLite test fixtures under `engine-backend/tests/fixtures/restructuring/` contain only the baseline K1 knowledge/clock sets.
   - Keeping `BLACKMARSH_BASELINE_KNOWLEDGE`/`BLACKMARSH_BASELINE_CLOCKS` separate from `BLACKMARSH_OSTROBARD_KNOWLEDGE`/`BLACKMARSH_OSTROBARD_CLOCKS` (with `BLACKMARSH_ALL_*` union for active runtimes) and gating `_require_campaign_ledgers(..., require_ostrobard=...)` ensures 100% lossless loading of historical baseline saves while refusing lossy baseline-v1 downgrade whenever Ostrobard progress exists.
5. **2×2 turnaround sprite quads & `check_sheet.py` alignment for quadrupeds/winged beasts:**
   - Generating 4 orthogonal isometric angles in a single 1:1 `1024×1024` quad on flat `#000000` (no dividing lines/labels, clear black gap across `x=50%` and `y=50%`) keeps cross-angle proportion and plumage consistent while reducing generation volume 4×.
   - `build_sheet.py` scales to `target_height=210` (clamped at `width <= 252`) and aligns `foot_contact_x` (centroid of bottom 8 opaque rows) to `x=128` (`±3px` idle, `±8px` combat). Flat-crouched side profiles or wide outstretched wings trigger `width > 252` scaling shrinkage and horizontal paste clamping.
   - Prompting **upright compact silhouettes (`height >= width`)** — wings folded or raised steeply upward like a tall mantle, tails tucked downward, and front/hind feet planted on the same horizontal ground line — makes combat and idle sheets pass `check_sheet.py` reliably. Tiny 2°–3° horizon tilts on quadruped side profiles are cleanly corrected by micro-leveling source renders.
6. **Isolated live Playwright playtesting ports & CORS wiring:**
   - The Next.js visualizer reads **`NEXT_PUBLIC_API_BASE`** (not `NEXT_PUBLIC_API_URL`) in `map-visualizer/lib/api.ts`, and `engine-backend/main.py` requires **`ENGINE_CORS_ORIGINS`** for non-`:3000` origins.
   - For isolated playtests on `:8094`/`:3094` with disposable `ENGINE_DATA_DIR`, setting both `ENGINE_CORS_ORIGINS=http://127.0.0.1:3094,http://localhost:3094` and `NEXT_PUBLIC_API_BASE=http://127.0.0.1:8094` avoids disturbing `:8000`/`:3000`/`engine-backend/data` and eliminates `Failed to fetch` errors.
   - Waiting on `networkidle` plus ~4s settle before capturing Three.js/R3F canvas screenshots prevents catching `<Suspense>` mid-texture decode.
