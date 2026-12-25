# Dodge action prompt

- Implement the Dodge action from `PLAN.md` (Next up: Disengage / Dodge / Reaction).
- Follow SRD 5.2 `Rules Glossary → Dodge [Action]` (p. 181):
  - Spends an Action.
  - Until the start of the next turn, any attack roll made against you has Disadvantage if the attacker can see you, and you make Dexterity saving throws with Advantage.
  - Benefits are lost if Incapacitated or if Speed is 0.
- Update `effective_ac`, `resolve_unit_attack`, and `hit_chance` to apply Disadvantage against a dodging defender.
- Update `_resolve_sacred_flame` to apply Advantage on Dexterity saves for a dodging target.
- Add `dodge` condition lasting 1 round, expiring at the start of the unit's next turn.
- Surface Dodge on the combat action bar (`group: "dodge"`) and in the HUD unit effects list.
- Log `Disadvantage (target is dodging)` in the combat log.
- Verify with unit tests in `test_dodge.py` and visual screenshots with Playwright.
