# MS-3 · TKT-123

Play a seeded fight with the keyboard alone at yaw 0–3: pick a hero, place, swap,
confirm formation, move, cycle forward and back, attack, answer a decision,
cancel and confirm a ground cast. Repeat it with the mouse. Require identical
intents and identical backend units, turn, costs and log. Cover an empty legal
list, a target that disappears, a 2×2 creature, input during playback and focus
after a dialog. Then resume a normal Blackmarsh campaign and fight by keyboard.
Use isolated ports and disposable saves. Read every PNG.

`uv run --project engine-backend --locked --group qa python scripts/qa_keyboard_journey.py`
