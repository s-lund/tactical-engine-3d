# Occupancy and chase AI

Units block tiles for pathfinding (`blocked` set passed into Dijkstra). A unit never pathfinds onto another unit's cell.

Skeleton chase targets the cheapest path to any **adjacent** walkable tile around the mage. If already adjacent, the AI no-ops and the turn ends. Movement is applied as a prefix of that path within remaining MP.
