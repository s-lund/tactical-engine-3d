# Prompts — log_new heading

Date: 2026-08-21

Player is unhappy with the HUD label **JUST NOW**. Depending on context it should be things like **Information from Wren**, **You just learned**, and after a successful perception check **Leila suddenly realizes: ...**.

Backend owns the heading (dumb visualizer). Field `world.log_new_heading`. Empty/null hides the badge. Mill mappings: Wren talk facts; discoveries; travel `You entered` (not You just learned); combat-start heading without encounter ids. Perception contract only — do not invent Leila or Perception dice. All-adventures policy in PLAN.md. Tests after Talk to Wren. Visual check: Mill Floor after Wren, loft after travel; no Just now.
