# Compact HUD, effects list, sneak preview

Date: 2026-08-29

## Player report

The Spells / Abilities slab covered the south deployment rank. Shield of Faith only appeared in the log. Ability buttons had names but no what-it-does. Sneak Attack was a log line after the hit, not a targeting tell.

## What shipped

- Backend `Unit.effects` snapshot (Concentration, Bless, Shield of Faith, Guidance, Guiding Bolt mark). Visualizer paints that list; no React timers.
- `CombatActionView.description` from named SRD 5.2 entries (`rules/SRD_CC_v5.2.pdf`). Tooltip + one armed-group line.
- `AttackableUnit.sneak_applied` / `implicit_effects` while a Finesse weapon is armed. Overlay is a gold ring + pip on world XZ.
- Compact ~40px icon bar. Canvas `bottom-36` inset (presentation only; `gridToWorld` / stand nudge unchanged).

## Overlay/HUD bugs hit

- Disabled spell reasons used to dump every group’s paragraph (Guidance + slots + Bonus). One line under the armed group; the rest stay in the **custom** hover/focus tooltip (not a native `title=` only). Guidance stays on the bar, always disabled, with English `reason` “No skill checks in this fight.” Visible on hover/focus; do not restore the tall text wall.
- Spell-group `overflow-x-auto` would clip tooltips. Wrap instead.
- `iconForAbility(action.id)` invented `/icons/dash.png` and `/icons/dagger.png`. Only use `action.icon` from the backend.
- Persist rims now key off `effects[]` (skip “Concentrating: …” rows so the caster is not gold-rimmed when Bless is only on allies).

## Still not this slice

Life Domain, Channel Divinity, Magic Initiate, Mace Sap, Initiative, Cover math.
