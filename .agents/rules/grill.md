# The Grill (clarify ambiguous specs first)

When asked to implement a mechanic, asset, or feature that lacks explicit edge-case definitions:

1. **Do not write implementation code yet.** Ask 3 to 5 piercing, specific questions first.
2. **Do not re-grill rules SRD 5.2.1 already locks** (see `rules/engine-mapping.md` and `rules/SRD_CC_v5.2.1.pdf`). Grill engine adaptations instead: HUD presentation, playback timing, sandbox roster mapping, and whether a slice keeps a temporary stand-in.
3. **Use `tactical_skills.grill_user` when that MCP server is connected.** It returns `needs_user_input` immediately and never reads stdin or fabricates answers—ask the returned questions in chat and wait. If `tactical_skills` is unavailable, ask the questions directly in chat.
4. **Asset-creation exception:** when following `.agents/skills/asset-creation/SKILL.md`, ask only consequential missing identity questions and reuse answers already given (no minimum question count; an ordinary hero already implies player role and normal unit occupancy). Still grill genuinely ambiguous mechanics or scenery blocking.
5. **Focus questions on:**
   - **Edge cases:** what happens when the mechanic is interrupted, canceled, or fails?
   - **State ownership:** what does the Python backend own vs the React visualizer?
   - **Camera / spatial mapping:** how does it behave across 90° isometric yaw rotations? (Grid overlays live on world XZ, never screen space.)
