# Blackmarsh Reserve walking with all enemies visible

From **BM32 Reserve arrival**, confirm the default formation and skip
Initiative swaps. On Dawn's first turn, walk six squares from (11, 18) to
(11, 12). Both alders are already visible. The original preview committed
the move request after 145.6 seconds, after the browser had timed out twice.
The stack trace showed the engine rechecking the program pin for every
sight probe as it walked the candidate route.

After the initial visibility read, movement discovery now captures the set
of unseen living enemies. An empty set permits the whole chosen route
without probing intermediate positions. If the set has members, the engine
still checks each position and stops on the first newly visible enemy.
Movement settlement and Opportunity Attacks retain their existing paths.

The regression checks that a route with every living enemy visible takes
one visibility read and retains all its positions and facings. The existing
hidden-enemy regression still checks the real discovery stop and unspent
movement.
