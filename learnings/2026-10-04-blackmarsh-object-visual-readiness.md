# Object geometry and tile targeting

Native Web shares its restrained hero's tile. A first-occupant lookup selected
that hero while the backend actually listed Web as the armed weapon target.
Prioritize only backend-listed targets while armed, preserving ordinary
selection and formation behavior.

Scene readiness counted SpriteBillboard mounts, while native Web/cabinet use
procedural geometry. Count genuinely mounted typed-object geometry by unit ID
alongside sprites. Exclude deliberate HP0 typed-object omissions; do not excuse
arbitrary missing scenery or sprite assets. Read before/after PNGs and inspect
the actual owner/settlement through public integration tests. Synthetic
coordinates/roll seeds are diagnostics, not source or earned acceptance.

Starting a turn Restrained exposes a remaining budget bug: release removes
the condition without restoring an allowance derived from actual movement
spent. The measured movement ledger must fix that; a frontend reset or a fresh
full allowance would hide it. Breaking Objects and Giant Spider:
`rules/SRD_CC_v5.2.pdf`; see `NOTICE`.
