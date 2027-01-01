"""Wrecked merchant wagons and a Vasan picket's shore stores. Z is up."""
import numpy as np

from craft import TAU, UP, radial, rgb
from workings import _keg


def _wheel(p, hub, flat=False):
    for radius, thick, tint, material in [(.534, .063, "97562c", "wood"), (.602, .023, "534942", "iron")]:
        p.ring(hub, radius, thick, tint, material, vertical=not flat)
    for i in range(12):
        d = radial(i*TAU/12)
        if not flat:
            d = d[[0, 2, 1]]
        p.rod([hub, hub+d*.31, hub+d*.54], [.048, .028, .039], "bc8046", "wood")
        p.bead(hub + d*.533 + ([0, 0, .06] if flat else [0, -.06, 0]), .018, "bd8c53", "bronze")
    p.bead(hub, [.133, .133, .086] if flat else [.134, .166, .134], "774126", "wood", 7)
    p.bead(hub + ([0, 0, .075] if flat else [0, -.144, 0]), .06, "59524a")


def _wreck(p, broken):
    # A wagon upside down on its rails. The two axles cross the runners.
    for i in range(9):
        x = .22 if broken and i < 4 else 0
        p.timber([x, (i-4)*.177, .805], [3.36-2*x, .17, .095],
                 p.rng.choice(["9d693a", "bf8750", "99613b"]), wear=.006)
    for s in (-1, 1):
        p.timber([0, s*.55, .91], [3.46, .14, .16], "73412a")
        for i in range(4):
            cut = p.rng.uniform(.39, 1.18) if broken and s < 0 else 0
            z = .122+i*.19
            p.timber([cut*.5, s*.8, z], [3.32-cut, .084, .18],
                     "3f6b6d" if broken and i in (0, 3) else "a34827" if i in (0, 3) else "a67644")
            if cut:
                start = np.array([cut*.99-1.6, -.8, z])
                for dz in [-.05, .01, .06]:
                    p.rod([start+UP*dz, start+[-p.rng.uniform(.14, .48), -.051, dz-.034]],
                          [.043, .004], "e1b877", "wood", 5)
            if not broken or s > 0:
                p.timber([s*1.65, 0, z], [.09, 1.54, .18], "87552e")
        for x in (-1.59, -.77, .77, 1.59):
            if broken and x < 0 and s < 0:
                continue
            p.timber([x, s*.87, .43], [.102, .093, .855], "5c3523")
            for z in (.12, .681):
                p.bead([x, s*.914, z], .033, "bb9459", "bronze")
        # A painted wheel on the sideboard. The source leaves its pattern open.
        centre = np.array([.1 if broken else 0, s*.848, .408])
        p.ring(centre, .174, .022, "f0d892", "cloth", True)
        for a in range(4):
            d = radial(TAU*a/8)[[0, 2, 1]]*.173
            p.rod([centre-d, centre+d], .016, "f0d892", "cloth")
    for x in (-1.08, 1.08):
        snapped = broken and x < 0
        p.rod([[x, -.21 if snapped else -1.26, 1.065], [x, 1.26, 1.065]], .096, "744629", "wood")
        for s in (-1, 1):
            if s < 0 and snapped:
                _wheel(p, np.array([-1.26, -.718, .092]), flat=True)
                continue
            p.block([x, .55*s, 1.022], [.255, .17, .245], "514841", "iron")
            _wheel(p, np.array([x, 1.09*s, 1.065]))
    for i in range(6):
        p.timber([p.rng.uniform(-1.6, 1.58), -.99, .052+i*.012],
                 [p.rng.uniform(.38, .82), .087, .055], "b38659", angles=(0, 0, p.rng.uniform(-.75, .75)))


def upturned_wagon(p):
    _wreck(p, False)


def splintered_wagon(p):
    _wreck(p, True)


def ash_pit(p):
    p.bead([0, 0, .026], [.77, .72, .07], "393332", "stone", 10)
    for i in range(13):
        d = radial(TAU*i/13)*.693
        p.rock(d+UP*.09, [.205, .19, p.rng.uniform(.12, .24)], p.rng.choice(["74675a", "958470", "58534f"]))
    for i in range(9):
        d = radial(i*2.39)
        a = d*.55+UP*.12
        p.rod([a, -d*.265+UP*(.16+.021*i)], [.073, .082], "3f3028", "wood")
        p.bead(a, .066, "989084", "stone")
    p.scatter(.92, .92, 45, "847362")


def shore_kettle(p):
    ash_pit(p)
    for i in range(3):
        d = radial(TAU*i/3+.48)
        p.rod([d*.928, -d*.121+UP*1.97], [.067, .043], "89603b", "wood")
    for j in range(5):
        p.ring([0, 0, 1.65+.033*j], .116, .025, "bf9361", "cloth")
    p.rod([[0, 0, 1.73], [0, 0, 1.183]], .018, "3f3734")
    p.turned([0, 0, .37], [(0, 0), (.3, .027), (.426, .146), (.442, .36), (.368, .48),
                            (.386, .506), (.342, .507), (.32, .445), (0, .36)], "494445", "iron")
    p.ring([0, 0, .873], .371, .027, "b78a58", "bronze")
    p.rod([[.422*np.cos(t), 0, .77+.432*np.sin(t)] for t in np.linspace(0, TAU/2, 19)], .022, "857052")


def driftwood_screen(p):
    # Sun-bleached branches, uneven tops and cross-lashed stays, without spikes.
    for i in range(20):
        x = (i-9.5)*.204
        z = p.rng.uniform(1., 1.52)
        y = p.rng.uniform(-.054, .05)
        p.rod([[x, y, -.033], [x-.024, y, .63], [x+p.rng.uniform(-.076, .075), y+.064, z]],
              [.117, .101, p.rng.uniform(.044, .111)], p.rng.choice(["ac9170", "71604e", "c0a888", "80644c"]), "wood")
    for z in (.29, .889):
        p.rod([[-2.103, -.218, z], [-.72, -.19, z+.061], [1., -.211, z-.04], [2.089, -.162, z]],
              [.047, .093, .072, .077], "7f5836", "wood")
    for x in (-1.756, -.563, .562, 1.756):
        p.rod([[x, .18, 0], [x, .17, 1.571]], .091, "714226", "wood")
        p.rod([[x, .622, .015], [x, .195, 1.06]], .064, "75614a", "wood")
        for z in (.31, .895):
            for d in (-1, 1):
                for i in (-.023, .023):
                    p.rod([[x-.139, .244, z-.13*d+i], [x-.157, -.28, z-.13*d+i],
                           [x+.157, -.302, z+.13*d+i], [x+.14, .245, z+.13*d+i]], .019, "dbc58f", "cloth")
    p.scatter(1.81, .38, 45, "907e6d", .086)


def cask_rack(p):
    for i, x in enumerate((-.923, .01, .922)):
        h = (1.13, 1., 1.154)[i]
        _keg(p, x, -.096, .427, h)
        for z in (.21, .76):
            p.ring([x, -.096, z*h], .412, .04, "353436")
    # Two forked uprights hold three spare ash oars on the seaward side.
    for x in (-.86, .86):
        for y in (.369, .616):
            p.timber([x, y, .724], [.078, .074, 1.47], "69523b")
        p.timber([x, .495, .929], [.085, .34, .093], "694829")
        for z in (1.01, 1.34):
            p.rod([[x-.07, .347, z], [x-.07, .658, z], [x+.07, .658, z], [x+.07, .347, z],
                   [x-.07, .347, z]], .022, "c4a06a", "cloth")
    for i, s in enumerate((-1, 1, -1)):
        z = 1.035+i*.158
        p.rod([[-1.402*s, .493, z], [.99*s, .493, z]], .043, "d6af75", "wood")
        p.hull([[x*s, .493+dy, z+dz] for x, w in [(.8, .03), (1.02, .091), (1.424, .109)]
                for dy in (-w, w) for dz in (-.026, .026)], "d3aa6a", "wood")
        p.timber([1.289*s, .493, z], [.047, .218, .057], "315d65")
