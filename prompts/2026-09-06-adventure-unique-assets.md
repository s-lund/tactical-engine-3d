# Adventure unique assets prompt

- Implement the attached plan “Adventure unique assets” (do not edit that plan file). Waves 0–4 plus docs.
- Mill `river_bandit`: remap onto existing human `bandit_short_sword` (honor `reuse_key: humanoid_bandit`). Keep backend `kind: river_bandit`. No unique crossbow. Sandbox `?check=bandit` stays its own kind.
- Combatants: idle + attack/defend/hit (8-dir) + 3:4 portrait. Extra IR poses (surrender, submerged, undertow, walk_away) stay mapped onto those four. No `mill_floor_aftermath`, no new `currency_silver`.
- Kessel: barge master, wet river leathers, unshaven, hatchet, sluice-foreman seal on a cord. Not the fighter.
- Wren: malnourished scavenger, broken ankle, frightened knife; portrait is the live Mill Floor use; idle only for `?check=wren`.
- Dogs: keep `scavenger_dog`; add lean + brindle; grain-store loader assigns three kinds.
- Hollowbeck: overwrite tinted sheets; `burial_skeleton` for PDF Skeleton only; painted NPC busts; pen prisoners unique idle kinds not `cultist`.
- Props: mill + Hollowbeck item icons; hanging lantern; grain sacks; pack HUD + ledger page still (text from backend).
- Visual checks: visualizer-playwright skill (Playwright MCP `playwright` only; never cursor-ide-browser). Fallback `screenshot_map.py` / `screenshot_hud.py` on `127.0.0.1:3000`.
