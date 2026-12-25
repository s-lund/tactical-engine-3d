# Compact HUD, effects, ability tooltips, sneak preview

Implement four player-visible HUD/combat-presentation improvements:

1. Compact icon-first action bar so the south map rank stays visible (wrap, tooltips, one armed-group context line, optional camera/canvas padding — do not change gridToWorld / stand nudge).
2. Backend-owned `effects` on each unit from live Concentration/buffs (Shield of Faith, Bless, Guidance, Guiding Bolt mark). HUD lists them; optional world-XZ chrome from that list.
3. Short English `description` on every CombatActionView from named SRD 5.2 PDF entries. Tooltip on hover/focus.
4. Implicit-effect targeting: while the Rogue’s Dagger is armed, `sneak_applied` / `implicit_effects` on AttackableUnit using existing `srd/sneak.py` flank/behind. Distinct overlay. Mace Sap not live.

Architecture: backend source of truth. Playwright MCP playwright only (fallback screenshot_hud.py). Never cursor-ide-browser.
