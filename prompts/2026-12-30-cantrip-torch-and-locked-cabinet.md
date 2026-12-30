# A cantrip that crashed on a torch, and a locked button that looked missing

Fix the two faults that the campaign comparison shows: the HTTP 500 when a fire cantrip lights a fresh torch, and the button "Strike the locked cabinet" that only Godot seems to have. Find out from what the server offers which client is right. Neither client may work out rules itself.

```powershell
$env:WAYS = "11,34,48"; node game-godot/tests/same_campaign.mjs <Godot console program> 100 - <file for the states>
```

Ways 11 and 34 cast the cantrips, way 48 brings a level 7 party to the herbarium. A new worktree needs `npm ci` in `map-visualizer/`, the generated folders `game-godot/{art,heroes,models,sprites}`, and `godot --headless --path game-godot --import`. The causes are in [the note](../learnings/2026-12-30-cantrip-torch-and-locked-cabinet.md).
