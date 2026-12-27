# Keeping a revised creature together

The lean hound lost 15 fur triangles when a tight sine wave was applied to the ribs. The body triangles interpolated between sparse points, while the much smaller fur triangles followed every ripple. Removing the high frequency change in position and defining the ribs in vertex colour kept the coat attached.

For new spider hairs a root at a single skin vertex gave thousands of disconnected islands in the Blender intersection test. The short edge of each blade now crosses a leg triangle at its centre. Check each GLB with the workshop's `check_creature.py --joins`. Its dynamic joint overlap test applies to rigid parts. Smooth skins get a bind-pose connectivity check and need motion review as well.

The bear's dark chest made a global black threshold unsafe for the comparison viewer. Flood only the background connected to the outside of the frame. Link the original source render so its pixels can be inspected without compositing.

The third pass recomputes each fur root inside a deformed triangle and blends its three sets of skin weights. This lets the lean dog's rib relief change the actual silhouette. Use narrower locks on the bear's face and shoulders than the belly. Long, broad triangular cards looked like quills in the first close-up.

The horse's old neck plates converged at their lower edges after the neck changed shape. Rebuilding the cross sections restored their spacing, but the join check found six plates sitting clear of the coat. The inner fastenings now connect the returns to the neck and share the weights of the rivets. Review this from above and behind as well as in profile.
