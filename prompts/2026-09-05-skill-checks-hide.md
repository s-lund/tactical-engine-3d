# Skill checks, Hide, Guidance, Savage Attacker

- Implement skill-check math (PB, Expertise, Guidance d4) and SRD 5.2 Hide / Search / Invisible from `PLAN.md`.
- Do **not** ship: character-store leveling / L4 ASI, fog of war, Alert, Cover AC math, Magic Initiate, Cunning Action Disengage, AI Hide.
- Hide is DC 15 Dexterity (Stealth) while out of every enemy’s LOS (existing `los.py` occluders). Success → Invisible; the total is the find DC. Not opposed Stealth vs Perception.
- Search is Wisdom (Perception) vs that DC. Passive Perception notices when an observer would have LOS. Player side shares a find; each AI tracks its own.
- Break Hide on attack roll (Advantage still applies to that roll) or Magic action. Walking into the open does not end Invisible.
- Cunning Action stays Bonus Dash; add a separate Bonus Hide button.
- Enable Guidance: touch, Concentration, choose a skill, +1d4 on matching checks (`CastAction.skill`).
- Savage Attacker (Soldier): once per turn, reroll weapon damage dice and keep either set.
- Pytest plus Playwright (`?check=hide`, `?check=guidance`). Playwright MCP was missing this session; used `mcp-skills` Playwright against `:3000` / `:8000`.
