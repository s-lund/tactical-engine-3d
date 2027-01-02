"""Ostrobard farmyard. Workshop coordinates are metres, Z up."""
import numpy as np

from craft import rgb


def _straw(p, x, y, rx, ry):
    for _ in range(90):
        a, b = p.rng.uniform(-1, 1, 2)
        q = np.array([x+rx*a, y+ry*b, .025+.04*(1-a*a)*(1-b*b)])
        p.rod([q, q+p.rng.uniform([-.18, -.12, -.012], [.18, .12, .06])],
              [.018, .008], p.rng.choice(["cfa354", "ab7330", "edd17a"]), "wood", 4)


def broken_sty(p):
    # The lean-to still rests on the back rail. One front corner has dropped.
    for x, y, h in [(-1.91, -1.08, 1.12), (-1.91, -.42, 1.67), (-1.91, 1.12, 1.74),
                    (.14, -.42, 1.28), (.14, 1.12, 1.4), (1.91, 1.12, 1.02), (1.91, -1.08, .51)]:
        p.timber((x, y, h/2), (.164, .164, h), "785139", wear=.014)
    for i in range(5):
        h = .14+i*.187
        for side in (-1, 1):
            n = 2.2 if side == -1 or i < 2 else p.rng.uniform(.65, 1.28)
            p.timber((side*2., 1.12-n/2, h), (.076, n, .155), "af8151", wear=.012)
        p.timber((0, 1.21, h), (4.02, .08, .171), "926342", wear=.009)
        p.timber((-.98, -1.17, h), (2., .08, .17), "a77945", wear=.011)
    for y in (-.43, 1.12):
        p.timber((-.88, y, 1.56+y*.083), (2.31, .136, .14), "7a4c29", angles=(0, .174, 0))
    # Layered thatch with a ragged edge, bound to the rafters.
    for i in range(39):
        x = -2.046+.061*i
        length = p.rng.uniform(1.76, 2.) if i < 34 else p.rng.uniform(1., 1.66)
        h = 1.61-(x+.88)*.174
        start = np.array([x, 1.33, h+.19])
        end = [x+p.rng.uniform(-.038, .038), 1.33-length, h-.04]
        p.rod([start, end], [.094, .066], rgb("dba755")*p.rng.uniform(.67, 1.18), "wood", 7)
        for z in [0, .075]:
            p.rod([start+[0, 0, z], np.array(end)+[.017, -.085, z]],
                  [.031, .019], "edc074", "wood", 5)
    for y in (.05, .94):
        p.timber((-.96, y, 1.796+y*.117), (2.29, .064, .052), "81522d", angles=(0, .174, 0))
    # Broken gate, hinge and split ends.
    for i, x in enumerate((.47, .98, 1.51)):
        p.timber((x, -1.12, .49-.135*i), (1.05, .072, .16), "99653d",
                 angles=(0, .29, .11), wear=.013)
    for i in range(6):
        x, y = p.rng.uniform(1.85, 1.97), p.rng.uniform(-1.14, -1.03)
        p.rod([(x, y, .49), (x+.03, y, p.rng.uniform(.58, .86))], [.032, .003], "e2b474", "wood", 4)
    for y in (-.29, .27):
        p.timber((1.01, y, .24), (1.38, .08, .41), "976440", angles=(.26 if y < 0 else -.26, 0, 0))
    for x in (.38, 1.64):
        p.timber((x, -.01, .24), (.105, .68, .47), "794c2e")
    p.timber((1., -.01, .086), (1.28, .5, .15), "5a402a")
    _straw(p, -.88, -.5, .92, .63)
    _straw(p, 1.1, -.65, .71, .33)


def tipped_coop(p):
    # Resting on one gable. The feet point left and the shingled ridge right.
    for y in (-.49, .49):
        for z in (.115, 1.206):
            p.timber((-.48, y, z), (1.78, .104, .11), "a97643", wear=.006)
        for x in (-.91, .355):
            p.timber((x, y, .66), (.102, .11, 1.316), "976540")
        for i in range(10):
            if y < 0 and i in (3, 5): continue
            p.timber((-.815+.112*i, y, .66), (.06, .062, 1.05), "ddac6a", wear=.004)
        for row in range(3):
            for i in range(7):
                p.timber((.53+row*.24, y*(1.09-row*.422), .104+i*.187),
                         (.449, .077, .181), rgb("b24628")*p.rng.uniform(.72, 1.18),
                         angles=(0, 0, -.68*np.sign(y)), wear=.008)
    for z in (.052, 1.28):
        for i in range(7):
            p.timber((-.25, (i-3)*.14, z), (1.31, .138, .084), "965f39")
        for i in range(4):
            p.timber((.476+.175*i, 0, z), (.175, 1.03-i*.279, .082), "bd7349")
    p.timber((1.193, 0, .676), (.107, .125, 1.386), "753825")
    for i in range(6):
        p.timber((-.95, (i-2.5)*.167, .651), (.072, .159, 1.115), "654031")
    p.timber((-.29, -.598, .56), (1.43, .061, .082), "b07a48", angles=(0, -.628, 0))
    _straw(p, -.21, -.47, .94, .124)


def field_wall(p):
    # End faces stay flush so several lengths can share one straight run.
    for row in range(4):
        cuts = [-2.16] + list(np.arange(-1.83 if row%2 else -1.49, 1.9, .665)) + [2.16]
        for x, end in zip(cuts, cuts[1:]):
            p.block(((x+end)/2, 0, .109+row*.21), (end-x-.009, .715-.05*row, .217),
                    p.rng.choice(["958878", "ada088", "756c60", "86806c"]), edge=.047, wear=.018)
    for i in range(18):
        p.block((-2.04+.24*i, 0, .949), (.229, .575, p.rng.uniform(.218, .316)),
                p.rng.choice(["877964", "aa9c84", "b6a387"]), edge=.042, angles=(0, .118, 0), wear=.021)
