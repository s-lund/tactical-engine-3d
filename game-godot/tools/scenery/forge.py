"""Bolzak stonework and cold forge furniture, Z up. Viz emits no light on the floor."""
import numpy as np

from craft import UP, radial

SLATE = ["484552", "625e66", "575765", "6e6c77"]
BRASS = "cb9149"


def _band(p, pos, a, b, low, high, shade, surface):
    # Square chamfered sections with a flared lip at either end of the waist.
    points = []
    for z, (x, y) in ((low, a), (high, b)):
        for i in (-1, 1):
            for j in (-1, 1):
                points.extend([[i*(x-.066), j*y, z], [i*x, j*(y-.066), z]])
    p.hull(np.array(points)+pos, shade, surface)


def cold_anvil(p):
    for j in range(2):
        for i in range(10):
            a = (i+.5*j)*np.pi/5
            points = [radial(t)*r+UP*z for t in (a-.309, a+.309)
                      for z in (.012+.283*j, .289+.283*j) for r in (.71, 1.37-.103*j)]
            p.hull(points, p.rng.choice(SLATE))
    p.turned([0, 0, 0], [(.0, 0), (.82, 0), (.82, .54), (1.014, .58), (.944, .72), (.0, .72)], "444250", sides=10)
    p.ring(np.array([0, 0, .614]), .978, .033, BRASS, "bronze")
    for x in (-.57, .57):
        for y in (-.399, .399):
            p.block((x, y, .799), (.23, .216, .224), "574a41", "iron")
            p.bead([x, y, .902], [.056, .056, .037], BRASS, "bronze")
    last = (.68, .47)
    for z, z2, end, tint in [(.72, .858, (.68, .47), "49444a"), (.858, 1.05, (.426, .29), "817575"),
                             (1.05, 1.207, (.404, .294), "585256"), (1.207, 1.483, (.749, .438), "897f7c")]:
        _band(p, [.065, 0, 0], last, end, z, z2, tint, "iron")
        last = end
    p.rod([(-.51, 0, 1.493), (-.868, 0, 1.518), (-1.188, 0, 1.578), (-1.41, 0, 1.648)],
          [.273, .207, .115, .022], "9b979a", "iron", 14)
    p.block((.297, 0, 1.557), (1.747, .877, .238), "72676a", "iron", .041)
    p.block((.297, 0, 1.711), (1.77, .897, .118), "b7b9ba", "iron", .025)
    p.block((.965, .18, 1.77), (.141, .141, .008), "201f2a", "iron")
    for y in (-.449, .449):
        for x in (-.244, .047, .338):
            p.block((x, y, 1.554), (.117, .027, .117), BRASS, "bronze", angles=(0, .785, 0))


def _masonry(p, left, right):
    # Every bay has the same bearing faces and cornice. Half headers lap
    # alternate courses over the joint between neighbouring bays.
    for j in range(6):
        cuts = [left]+list(np.arange(left+(.75 if j % 2 else 1.5), right-.12, 1.5))+[right]
        for x, end in zip(cuts, cuts[1:]):
            p.block(((x+end)/2, .241, .264+j*.53), (end-x-.008, 1.206, .529),
                    p.rng.choice(SLATE), edge=.046, wear=.007)
    for z, h, depth, shade, surface in [
            (.154, .32, 1.487, "393644", "stone"), (.368, .115, 1.393, "918274", "stone"),
            (2.845, .103, 1.336, "332f3b", "stone"), (2.939, .066, 1.352, BRASS, "bronze"),
            (3.062, .19, 1.395, "92887e", "stone"), (3.247, .21, 1.476, "575364", "stone")]:
        p.block(((left+right)/2, .15, z), (right-left, depth, h), shade, surface, edge=.028)


def _buttress(p, x):
    # The projecting ribs grow out of the wall and carry the cap.
    for h, top, a, b, shade in [
            (.40, .79, .84, .634, "81777a"), (.79, 2.48, .634, .574, "56515a"),
            (2.48, 2.88, .574, .816, "81777a"), (2.88, 3.16, .816, .816, "44414d")]:
        _band(p, [x, -.119, 0], (a, .468), (b, .468), h, top, shade, "stone")
    for h in (.79, 2.49):
        p.block((x, -.533, h), (1.29, .13, .079), BRASS, "bronze")
    for dx in (-.42, .42):
        p.block((x+dx, -.576, 1.64), (.093, .045, 1.613), "9b8e81")
    for length, y, colour in [(.458, -.566, BRASS), (.314, -.576, "413845"), (.145, -.582, BRASS)]:
        p.block((x, y, 1.65), (length, .036, length), colour, "bronze", .009, angles=(0, .7854, 0))


def forge_bay(p):
    """Six-metre bay with a blind corbelled recess and paired jambs."""
    _masonry(p, -3., 3.)
    # Full-depth quoins meet the perpendicular return at a corner.
    for sign in (-1, 1):
        for j in range(6):
            w = .71 if j % 2 else .48
            p.block((sign*(3-w/2), 0, .279+j*.556), (w-.008, 1.8, .555), "514c59", edge=.049)
        _buttress(p, sign*2.09)
    # A shallow blind arch with a sealed, riveted iron backplate.
    for i in range(-2, 3):
        h = 2.14-.27*abs(i)
        x = i*.413
        p.block((x, -.377, .56+h/2), (.405, .112, h), "676673", "iron")
        for z in (.79, .37+h):
            p.bead([x, -.436, z], [.042, .027, .042], BRASS, "bronze")
    p.block((0, -.446, 1.51), (.676, .073, .676), "a5804a", "bronze", angles=(0, .7854, 0))
    p.block((0, -.458, 1.51), (.467, .082, .467), "574b4a", "iron", angles=(0, .7854, 0))
    p.block((0, -.403, .519), (2.834, .378, .196), "706671")
    for sign in (-1, 1):
        for j in range(5):
            x = 1.312-.29*max(0, j-1)
            p.block((x*sign, -.433, 1.66+.25*j), (.6, .291, .249), "827779", edge=.036)
        for j in range(3):
            p.block((sign*1.194, -.406, .762+j*.31), (.358, .31, .315), "655d6b")
    p.block((0, -.441, 2.66), (.389, .315, .336), "ac804f", "bronze")

    for uv in p.parts["stone"].U:
        uv *= .47


def viz_seam(p):
    # A fractured stretch of the same hall caught between intact jambs.
    for left, right, rib in [(-7.5, -5.16, -6.19), (5.16, 7.5, 6.19)]:
        _masonry(p, left, right)
        _buttress(p, rib)
    # Interlocking courses above a rough seam. The fissure climbs through
    # several beds and branches along the bedding planes.
    for j in range(4):
        joints = [-5.16]+list(np.arange(-4.52 if j%2 else -3.86, 4.82, 1.28))+[5.16]
        for x, end in zip(joints, joints[1:]):
            p.block(((x+end)/2, .206, .31+j*.616), (end-x-.012, 1.272, .615),
                    p.rng.choice(SLATE), edge=.067, wear=.032)
    for x in np.linspace(-4.7, 4.7, 12):
        h = p.rng.uniform(.224, 1.056)
        p.rock([x, .211, 2.294], [.61, .621, h], p.rng.choice(SLATE), count=38)
    for _ in range(91):
        x = p.rng.uniform(-4.976, 4.976)
        p.rock([x, -.406, .194], [.178, .184, p.rng.uniform(.21, .401)], p.rng.choice(SLATE), count=11)
    for branch in [[(-4.813, .57), (-4.105, 1.032), (-3.453, .898), (-2.67, 1.31),
                    (-2.15, .95), (-1.63, 1.188), (-.94, 1.08), (-.53, 1.43), (.16, 1.24),
                    (.63, 1.73), (1.46, 1.88), (1.86, 2.386), (2.154, 2.28), (2.73, 2.437)],
                   [(-.923, 1.079), (-.78, .81), (-.176, .617), (.32, .625), (.56, .278)],
                   [(-.53, 1.429), (-.76, 1.882), (-1.202, 2.153), (-1.154, 2.469)],
                   [(-2.67, 1.31), (-2.815, 1.831), (-3.408, 2.243)],
                   [(.651, 1.709), (1.204, 1.41), (1.203, 1.16), (1.839, .855),
                    (2.385, 1.097), (2.671, .94), (3.326, 1.438), (4.146, 1.33), (4.912, 1.908)],
                   [(3.326, 1.438), (3.492, 1.86), (4.028, 2.065)]]:
        path = np.array([[x, -.425, z] for x, z in branch])
        for a, b in zip(path, path[1:]):
            n = int(np.linalg.norm(b-a)*19)
            normal = np.cross(b-a, [0, 1, 0])
            for i in range(n):
                t = i/n
                centre = a*(1-t)+b*t+normal*p.rng.uniform(-.067, .067)
                r = p.rng.uniform(.032, .105)
                p.rock(centre, [.118, .068, r*1.14], "244050", "iron", count=10)
                p.rock(centre-[0, .057, 0], [.081, .049, r*.77],
                       p.rng.choice(["88bbf3", "c39bdd", "8ff9dd", "e2faf7"]), "viz", count=10)
                if i%3 == 0:
                    p.rock(centre+normal*.19, [.053, .064, .065], "6ac5d1", "viz", count=9)
    p.model.part("viz", (p.parts.pop("viz"), p.model.surface("viz", glow=(.145, .32, .39), rough=.21)))
