# Dodge action slice (SRD 5.2)

Date: 2026-09-03. Canonical reference: `rules/SRD_CC_v5.2.pdf` (Rules Glossary → Dodge [Action], p. 181).

## SRD 5.2 Rules baseline

> **Dodge [Action]**
> If you take the Dodge action, you gain the following benefits: until the start of your next turn, any attack roll made against you has Disadvantage if you can see the attacker, and you make Dexterity saving throws with Advantage.
> You lose these benefits if you have the Incapacitated condition or if your Speed is 0.

## Implementation Architecture

1. **Backend Action & Condition (`engine-backend/`):**
   - Model: `DodgeAction(type="dodge", unit_id=str)` added to `GameAction` union.
   - `_spend_dodge`: Consumes unit's Action (`_consume_action(unit, magic=False)`), validates unit is not scenery/downed/incapacitated and has Speed > 0, and sets timed condition `"dodge"` for 1 round (`_set_timed(unit, "dodge", 1)`).
   - `is_dodging(unit: Unit) -> bool` helper in `combat.py`: Checks `"dodge" in unit.conditions` and verifies `unit.hp > 0`, `"downed" not in unit.conditions`, `"incapacitated" not in unit.conditions`, `"restrained" not in unit.conditions`, and `unit.speed_feet > 0`.
   - `resolve_unit_attack` and `hit_chance`: In `combat.py`, checks `is_dodging(defender)` and applies Disadvantage if the defender is dodging.
   - Dexterity saving throws: In `_resolve_sacred_flame`, passes `advantage=is_dodging(target)` to `resolve_save`.
   - Expiration: `_tick_timed_conditions` ticks down `"dodge"` at the start of the unit's next turn (`_begin_player_turn()`).
   - Loss of benefit: If unit is downed, incapacitated, or restrained, `is_dodging` returns `False`, and `_remove_dead` clears the condition.

2. **Presentation & Combat Log:**
   - Action bar: `CombatActionView` with `group: "dodge"`, `id: "dodge"`, `label: "Dodge"`. Disabled with reason when Action is spent, Speed is 0, incapacitated, or already dodging.
   - Effect badge: `_BUFF_ROWS["dodge"]` in `srd/effects.py` surfaces `UnitEffectView` ("Attacks against you have Disadvantage; Advantage on Dex saves").
   - Attack log: `disadvantage_reason` annotates `Disadvantage (target is dodging)`.
   - Save log: `format_save_line` formats `2d20 keep high` with `· Advantage` when dodging creature makes a Dex save.

3. **Frontend (`map-visualizer/`):**
   - `types.ts`: Updated `CombatActionView.group` to include `"dodge"`, and `GameAction` union to include `{ type: "dodge", unit_id: string }`.
   - `BattleHUD.tsx`: Renders Dodge action button with amber tone under `ActionGroup heading="Dodge"`.
   - `page.tsx`: Dispatches `{ type: "dodge", unit_id: selected.id }` on click.
