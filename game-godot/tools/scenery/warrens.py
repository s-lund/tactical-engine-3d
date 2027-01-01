"""An unopened cube, a clutch of twenty and a clay gallery rib."""
import numpy as np

from craft import UP, k, radial, rgb


def sealed_cube(p):
    # Ten feet on the campaign grid. A single flush door, without a handle.
    p.block([0, 0, 1.5], [3, 3, 3], "262937", "iron", edge=.035)
    p.block([0, -1.5, 1.19], [1.32, .009, 2.26], "090f17", "iron", edge=.002)
    p.block([0, -1.504, 1.19], [1.242, .009, 2.187], "323748", "iron", edge=.002)
    for x in (-.626, .626):
        p.block([x, -1.51, 1.19], [.011, .004, 2.18], "858692", "iron", edge=.001)
    p.block([0, -1.51, 2.283], [1.26, .004, .011], "989bab", "iron", edge=.001)


def brood_clutch(p):
    # Ten on the bed, seven nested between them, three on top. Only the
    # centre egg of the top tier glimmers. Emission adds no light source.
    p.bead([0, 0, .068], [1.37, .644, .173], "784931", "stone", 10)
    p.scatter(1.175, .526, 31, "975736", .093)
    for j in range(63):
        a = j*2.4
        d = radial(a)
        pos = d*[1.17, .554, 0]+UP*p.rng.uniform(.076, .197)
        p.rod([pos-.19*radial(a+1.23), pos, pos+.166*radial(a+1.23)],
              [.004, .022, .007], p.rng.choice(["d1995e", "b18152", "7c5134"]), "wood", 5)
    for z, count, y in [(.402, 5, -.242), (.402, 5, .234), (.855, 4, -.212),
                        (.855, 3, .219), (1.322, 3, -.043)]:
        for i in range(count):
            viz = z > 1 and i == 1
            x = (i-(count-1)*.5)*.443
            mat = "viz" if viz else "shell"
            p.bead([x, y, z+p.rng.uniform(-.027, .027)], [.231, .23, .334],
                   "60dcff" if viz else rgb("f2deb6")*p.rng.uniform(.78, 1.11), mat, 10)
            # Darker amber below the rim and a pearly cap on each egg.
            shell = p.parts[mat]
            cap = (shell.N[-1][:, 2:3]+1)*.5
            shell.C[-1] = shell.C[-1]*(.37+.63*cap)
            shell.C[-1] += cap**5*rgb("7b8fa1" if viz else "948478")
    k.shade(p.parts["shell"], dark=.42)
    for mat, options in [("viz", dict(glow=(.24, .71, 1.), rough=.18)), ("shell", dict(rough=.31))]:
        p.model.part(mat, (p.parts.pop(mat), p.model.surface(mat, **options)))


def clay_rib(p):
    # Fluted earthen buttress, with pale limestone chips in the lower seam.
    for i, h in enumerate((.39, .75, .91, 1.29, 1.41, 1.03, .76, .47)):
        x = (i-3.5)*.32
        y = .095*np.sin(3.2*x)
        for z, size, tint in [(.22, .58, "8e462e"), (.51, .5, "ae5b37"), (.75, .407, "c17849")]:
            p.rock([x, y, z*h], [.334, size, .24*h+.063], rgb(tint)*p.rng.uniform(.84, 1.12), count=32)
    for i in range(47):
        x = p.rng.uniform(-1.26, 1.26)
        y = p.rng.choice([-1, 1])*p.rng.uniform(.378, .586)
        r = p.rng.uniform(.04, .117)
        p.rock([x, y, r*.31], [r*1.41, r, r], p.rng.choice(["d7b897", "ab6648", "a68971"]), count=11)
    for i in range(15):
        x = p.rng.uniform(-.91, .896)
        z = .374+.096*x
        p.rock([x, -.425+.089*np.sin(3.2*x), z], [.151, .099, .056], "d5ae8a", count=12)
