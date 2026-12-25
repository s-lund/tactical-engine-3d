# Visualizer startup Credits slice

Date: 2026-08-22

- Implement only the Phase 5 Visualizer Credits/About slice.
- Show a minimal Credits screen at startup, before sandbox or adventure gameplay, then remove it after Continue.
- Quote only the required sentence from `NOTICE` as plain text; do not add clickable links or extra legal paragraphs.
- Retitle the visualizer metadata neutrally without changing the action bar, combat log, backend, or combat math.
- Update `PLAN.md`, `AGENTS.md`, `rules/README.md`, and the required iteration notes.
- Run `npm lint` and verify the startup, sandbox, and drowned-mill explore views with Playwright.
