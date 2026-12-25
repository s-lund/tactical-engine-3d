# Godot client: findings from story, saving and the two adventures (25 December 2026)

Step 6 of [prompts/1-game-to-godot.md](../prompts/1-game-to-godot.md). State and tests:
[game-godot/PROGRESS.md](../game-godot/PROGRESS.md).

## Faults that only showed when a whole adventure was played

- **Portraits kept the hit points of the previous fight.** The battle map is only told about a
  state when there is a map. After a fight, or after loading, the story has none, so the figures
  of the fight stayed, and the portraits asked them. Now the figures are swept away as soon as a
  story is shown (`_sweep` in `scripts/battle.gd`).
- **Saving was locked, but the map of the site was not.** While the server is asked, every button
  is locked. The marks on the map are drawn, they are no buttons, and still took clicks. They now
  wait like everything else (`SiteMap.wait`), and the test compares what is locked while busy.
- **A card of a dog from the fight before stood in the fight with the bandits.** The controls of
  a fight are hidden during the story and shown again afterwards, and the card beside the mouse
  was in that list, so it was made visible whenever the state changed, with whatever it had shown
  last. No comparison of states finds this, a look at the pictures did. The scripted player now
  checks in every frame that the card belongs to somebody on the map.
- A hero who was deleted from the list lost body and face in a saved party. A party has copies of
  its own, look included, so `scripts/roster.gd` reads those as well.

## Saves

- An old save says with its version what it may contain. A made-up old save for a test must not
  have fields that are newer than its version, or the server rightly refuses it.
- Loading an older save continues as a copy of the party. Only the answer to the loading says so
  (`party_notice`), the state afterwards does not, so it has to be shown at once.
- After a restart of the server the same session does not exist any more. Loading works because
  the save has everything; the session gets a new incarnation, as `docs/session-protocol.md` says.

## Comparing with the browser version

- Eight players who choose by chance reach most states, but rarely the end. The scripted player
  can write down every state of its game (`--record`), and the test takes those too. So "at every
  step of the way" is really compared.
- Two unexplored places can have the same name on the map. A comparison by name mixes them up;
  it has to go by order.
- The equipment of a party has thousands of buttons. Unfolding list after list made the test slow;
  now it unfolds all at once (`all_open`) and looks at each hero's equipment once per state.
- The test of the fights (`same_choices`) contains one fight out of an adventure. Since the column
  of the story exists it would be compared there as well, against a part of the page that this test
  does not run. It hides the column; `same_story` is responsible for it.

## Godot

- **A test that rebuilds hundreds of screens within one frame crashes Godot** (signal 11): deferred
  calls pile up until their queue is full. Waiting one frame per state helps. The game itself
  never does that.
- `--headless` without `--size` has a tiny window: the mouse of the scripted player then finds
  nothing, and every click is reported as "without effect". Always give a size.
- JSON has only one kind of number for Godot. What goes back to the server needs whole numbers
  again (`Link.whole`), also inside saves that a test changes.

## Text from the server

- The description of the mill's undercroft contains a sentence for authors: "The authored noise
  penalty has no defined mechanic; no extra penalty applies." The browser version shows it too.
  Not changed, because it belongs to the adventure's text.

## Part B: Hollowbeck and new levels

- **A test that compares everything still did not see that a button was off the screen.** The sheet
  for a new level was as high as its spell list, and "Confirm" lay below the edge at 1280x720. All
  texts, locks and answers were right. Only the scripted player, who has to hit the button with the
  mouse, found it. `same_levels` now also checks that every sheet fits the window.
- **The keyboard could not get from one "Level up" to the next.** Godot looks for the nearest
  neighbor, and between two of these buttons there is a portrait. The neighbors are now named
  (`focus_neighbor_top` and `_bottom` in `scripts/party.gd`).
- **The log ended after 200 lines.** Nobody notices in one fight; an adventure has several hundred.
  New lines are now appended instead of building all of them again, so there is no need for a limit.
- **"Saved parties" showed for a moment what the party had before the game**: level 1 and 35 gold
  pieces instead of level 3 and 159. The old list stayed until the new one had come. A picture
  showed it, taken while the computer was busy. Coming back from a game now empties the list.
- **The scripted player never used the map in Hollowbeck and nobody missed it.** A new condition
  compared with `travel:` where the server says `map-travel:`, so every way was done with buttons.
  The log of a good run has to be read too: it says how often something happened, not only faults.
- The server's map shows the places of one site. Trips to another site are only in the list of
  choices, in the browser version too.
- Hollowbeck ends by itself after twelve half-days, on day 6. A long rest takes half a day or more, so
  a scripted player who rests after every scratch never reaches the full ending; one who never rests
  dies.

## A fault in the rules server (both versions, fixed)

Ilve's healing in the chapel (`restore_hp` in `_service()`, `engine-backend/adventure/world.py`) gave
every hero full hit points, dead ones too, and they stayed dead. It was easy to run into: a hero who
is dying at the end of a fight can die on the way to the chapel, nothing says so between fights, and
afterwards the portrait showed full hit points. In the next fight that hero lay on the ground and
counted as standing: monsters kept going for them, and when all the others were down, the fight did
not end, conceding was not offered, and loading is locked during a fight. The scripted player ran into
it twice.

The cause: the world keeps hit points in a list of its own (`party_hp`), and the service filled that
list without looking at the hero. Now it leaves out the dead, as a long rest always did (Rules
Glossary, "Dead", `rules/SRD_CC_v5.2.pdf`: only magic that revives gives a dead creature hit points
again). `test_chapel_healing_leaves_the_dead_at_zero_hit_points` checks it up to conceding the next
fight, and the scripted player reports a dead hero with hit points as a fault.

A save made before this, with a dead hero who was "healed", is not repaired: that hero keeps the hit
points.
