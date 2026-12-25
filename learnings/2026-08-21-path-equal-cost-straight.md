# Equal-cost paths preferred the first parent (L-shape)

Date: 2026-08-21

## Player report

Hero walks dog-legged when a straight (or straight-then-one-diagonal) route existed. Enter cost is 1 ortho or diagonal, so those routes have the same cost.

## Root cause

`dijkstra_reachable` / `cheapest_path` stored the **first** parent that reached a tile at the cheapest cost. Neighbor order is S, SW, W, … so equal-cost NE-then-SE (or S-then-E) won over a row of East. Costs were correct; the reconstructed path was not the geometrically straight one.

## Fix

Keep the cost fill. Reconstruct each destination on the cheapest DAG with key `(turns, line deviation, diagonal count, delayed diagonals)`. Fewest turns kills dog-legs; along-the-line plus later diagonals yields “straight then one diagonal.” Tests: 15×15, 8×8, pure diagonal, wall wrap still cheapest. Visualizer still plays backend `playback.path`.
