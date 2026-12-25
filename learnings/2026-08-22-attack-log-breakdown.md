# Combat log: hit math vs Disadvantage

Date: 2026-08-22

## What the player saw

`d20 8 + 5 = 13 vs AC 12 — at Disadvantage — hit` looked like Disadvantage might be a hidden modifier, and did not say what the `+5` was.

## Rules

SRD 5.2 Playing the Game → Advantage/Disadvantage: roll two d20s, keep the lower (Disadvantage) or higher (Advantage). They cancel; they do not stack. This is **not** a −N to the total.

Attack Rolls: kept d20 + attack bonus vs Armor Class. Natural 1 misses; natural 20 hits and is a critical. Sandbox attack bonus is ability modifier + Proficiency Bonus (wizard Fire Bolt = INT + PB).

Ranged Attacks in Close Combat: Disadvantage if a living hostile who can see you is within 5 ft (one adjacent square). Sandbox assumes every eligible enemy can see.

## Fix

`AttackResult` keeps the discarded face as `d20_other`. Backend-owned log text is two lines:

```
Mage casts Fire Bolt at Bandit — hit
2d20 8/14 keep 8 +5 (INT +3, PB +2) = 13 vs AC 12 · Disadvantage (enemy within 5 ft)
```

Visualizer still only paints `text`. Targeting HUD appends `· Disadvantage` when `AttackableUnit.disadvantage` is true (hit % already used the two-dice estimate).
