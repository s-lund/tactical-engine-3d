# Combat log hit/miss breakdown

Date: 2026-08-22

User asked what Disadvantage does on a Fire Bolt (is it a modifier?), which numbers go into hit/miss, and to show that more clearly in the log without making it noisy.

Backend `combat_log.format_attack_line` now prints both d20 faces when Disadvantage/Advantage applied, splits `+N` into ability + PB when those two add up, and labels the close-combat reason. Not a frontend-only reconstruction.
