# Status mechanics, visibility and spell access

User requested completion of the nine spells identified in the status audit:
Protection from Poison, Blindness/Deafness, Ensnaring Strike, Mirror Image,
Charm Person, Color Spray, Invisibility, See Invisibility, and Sleep.
Implement their missing shared conditions, make them available through normal
spell access, and update PLAN and capability inventories.

Accepted display: up to three icons above battle-map creatures, overflow +N,
name/duration tooltips, stable through camera rotation and movement. Reuse
existing icons. Invisible allies remain translucent; concealed enemies show
neither sprite nor icons. User approved area preview then Confirm (Esc free),
and contextual wake / escape-help controls.

Source: rules/SRD_CC_v5.2.pdf. Contract and verification tracker:
learnings/2026-09-07-status-spells-contract.md. Use isolated QA data and ports.
