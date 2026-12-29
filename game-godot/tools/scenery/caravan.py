"""Freight for the drowned mill, quartz tailings and two lights for the road."""
import numpy as np
from craft import UP, TAU, rgb, radial, goods, k


def corded_crate(p):
    # A long shipping crate with a blue canvas cover pulled back over one end.
    for j in range(5):
        tone = p.rng.choice(["805434", "98683e", "88522e"])
        for s in [-1, 1]:
            p.timber([0, .356*s, .067+j*.127], [1.473, .061, .12], tone)
            p.timber([s*.706, 0, .067+j*.127], [.062, .651, .12], tone)
        p.timber([0, (j-2)*.131, .608], [1.35, .126, .056], "935f3a")
    for x in [-.679, .679]:
        for y in [-.387, .387]:
            p.timber([x, y, .317], [.12, .077, .637], "b38351")
            for z in [.064, .569]:
                p.bead([x, y*1.107, z], .022, "57504b")
        p.timber([x, 0, .664], [.115, .832, .067], "b88651")
    for s in [-1, 1]:
        for z in [.059, .576]:
            p.timber([0, .394*s, z], [1.241, .057, .104], "b58656")
        p.block([.153, s*.435, .507], [.152, .035, .229], "966e35", "bronze")
        p.ring([.153, s*.479, .463], .052, .013, "635244", "iron", True)
        p.bead([.153, s*.473, .516], .027, "be9558", "bronze")
    # Folded textile hangs down both sides. The binding holds it against the wood.
    cloth = k.curve([[0, -.45, .186], [0, -.453, .52], [0, -.428, .644], [0, -.298, .657],
                     [0, .267, .651], [0, .429, .643], [0, .451, .381]], 41)
    x = np.linspace(-.561, -.014, 29)
    v = np.tile(cloth[:, None, :], (1, len(x), 1))
    v[:, :, 0] = x
    folds = .013*np.sin(x*52)+.004*np.cos(x*13)
    v[:, :, 1] *= 1+folds*.87
    v[:, :, 2] += folds
    v[:8, :, 2] += np.outer(np.linspace(.072, 0, 8), np.sin(x*11))
    c = np.array([rgb("c3a96e" if j in (2, 4, 24, 26) else "42616a") for j in range(len(x))])
    f = k.grid(len(x), len(cloth))
    pts = v.reshape(-1, 3)
    uv = np.stack(np.meshgrid(x, np.linspace(0, 2, len(cloth))), -1)
    n = k.normals(pts, f)
    for s in [-1, 1]:
        p.parts["cloth"].add(pts, n*s, uv, f[:, ::s], np.tile(c, (len(cloth), 1)))
    for x in [-.301, .461]:
        y_edge, high = (.462, .677) if x < 0 else (.444, .651)
        for dx in [-.024, .024]:
            loop = [[x+dx, y, z] for y, z in [(-.41, -.012), (-y_edge, .034), (-y_edge, .628),
                    (-.399, high), (.399, high), (y_edge, .628), (y_edge, .034), (.41, -.012), (-.41, -.012)]]
            p.rod(loop, .019, "c49864", "cloth")
        p.bead([x, -.462, .393], [.065, .04, .044], "a97b47", "cloth")
        p.rod([[x, -.459, .393], [x-.093, -.488, .209], [x-.117, -.491, .159]],
              [.019, .016, .021], "af8658", "cloth", 6)


def sack_cart(p):
    # Small two-wheeled barrow with a pair of parked shafts and a prop under the bed.
    for j in range(5):
        p.timber([-.137, .142*(j-2), .461], [1.366, .135, .068], "9e693f")
    for s in [-1, 1]:
        p.timber([.187, .287*s, .396], [2.043, .086, .11], "785337")
        p.timber([.418, .287*s, .19], [.098, .103, .417], "765135", angles=(0, -.141, 0))
        for x in [-.763, .49]:
            p.timber([x, .354*s, .729], [.091, .066, .549], "6f482e")
        for z in [.553, .805]:
            p.timber([-.138, s*.41, z], [1.365, .069, .11], "92613a")
        at = np.array([-.31, .534*s, .411])
        p.ring(at, .352, .049, "83502d", "wood", True)
        p.ring(at, .395, .021, "696263", "iron", True)
        for j in range(10):
            d = radial(j*TAU/10)[[0, 2, 1]]
            p.rod([at, at+d*.212, at+d*.355], [.036, .022, .027], "a47241", "wood")
        p.bead(at+[0, s*.048, 0], [.103, .079, .103], "9d693a", "wood")
        p.bead(at+[0, s*.114, 0], .054, "615956")
    p.rod([[-.31, -.61, .411], [-.31, .61, .411]], .062, "534846")
    for z in [.552, .693, .834]:
        p.timber([-.796, 0, z], [.061, .752, .131], "97653a")
    for i, (x, y, z, angle) in enumerate([(-.42, 0, .604, 1.53), (.069, 0, .602, 1.57),
                                          (-.478, 0, .876, 1.54), (.043, 0, .878, 1.51)]):
        goods.pillow(p.parts["cloth"], i+68, at=(x, y, z), yaw=angle, long=.638, wide=.25, high=.168)
    goods.tied(p.parts["cloth"], p.parts["wood"], 48, at=(-.17, 0, 1.124), long=.804, r=.164, yaw=.07)
    p.parts["cloth"].C = [c*rgb("ceb080") for c in p.parts["cloth"].C]
    for s in [-1, 1]:
        route = [[-.558, .441*s, .826], [-.53, .337*s, 1.045], [-.474, .155*s, 1.218],
                 [-.402, .052*s, 1.309], [-.16, 0, 1.317], [.081, -.063*s, 1.307],
                 [.181, -.193*s, 1.226], [.225, -.357*s, 1.038], [.316, -.441*s, .805]]
        p.rod(k.curve(route, 32), .021, "9f7446", "cloth")


def quartz_spoil(p):
    for j in range(126):
        d = np.sqrt(j/126)
        at = radial(2.4*j)*[.96, .645, 0]*d+UP*.59*(1-d*d)
        r = p.rng.uniform(.093, .219)
        p.rock(at, [r*1.4, r, .619*r], p.rng.choice(["524b4d", "685f60", "635854", "988777"]), count=15)
    for j in range(25):
        d = radial(j*2.4)
        foot = d*.38+UP*.331
        length = p.rng.uniform(.256, .77)
        direction = k.unit(d*p.rng.uniform(.24, 1.43)+UP)
        a, b = k.frame(direction)
        r = p.rng.uniform(.048, .11)
        rim = [foot+r*(a*np.cos(t)+b*np.sin(t)) for t in np.arange(6)*TAU/6]
        top = [q+direction*length for q in rim]
        p.hull(rim+top, p.rng.choice(["decab1", "c79b91", "cdbaaf", "a7a5a3"]), "ice")
        p.hull(top+[foot+direction*(length+r*1.42)], "f3e5cd", "ice")
    # A shallow riddle leaning against the tailings.
    def local(x, z):
        return [.645+x, -.672+.339*z, .051+z]
    for s in [-1, 1]:
        p.timber(local(.346*s, .306), [.077, .079, .704], "9c6842", angles=(-.327, 0, 0))
        p.timber(local(0, .301+.305*s), [.722, .088, .067], "a97751", angles=(-.327, 0, 0))
    for j in range(8):
        x = -.286+.081*j
        p.rod([local(x, 0), local(x, .598)], .008, "7b6e5d")
        p.rod([local(-.344, j*.075+.048), local(.344, j*.075+.048)], .007, "706764")
    p.scatter(.949, .716, 59, size=.104)


def hex_lamp(p, base, stone):
    metal = "7c6744" if stone else "98612e"
    p.turned(base, [(0, 0), (.161, .01), (.176, .065), (.143, .095), (.0, .095)], metal, "bronze", 6)
    for i in range(6):
        d = radial(TAU*i/6)
        for s in [-1, 1]:
            v = radial(TAU*(i+.5*s)/6)
            p.rod([base+.132*d+UP*.07, base+.177*v+UP*.239, base+.195*d+UP*.465],
                  [.014, .011, .018], "b58a4d", "bronze", 6)
    for z, r in [(.071, .153), (.446, .211)]:
        pts = [base+radial(i*TAU/6)*r+UP*z for i in range(7)]
        p.rod(pts, .015, "d2a35a", "bronze")
    p.turned(base, [(.087, .095), (.081, .134), (.096, .163), (.034, .168)], "91623c", "bronze", 12)
    p.rod([base+UP*z+radial(14*z)*.019 for z in [.151, .194, .273, .312, .393]],
          [.016, .069, .059, .039, .001], "ffc76c", "flame", 9)
    p.turned(base, [(0, .443), (.245, .443), (.25, .48), (.154, .506), (.071, .634),
                    (.074, .664), (0, .664)], metal, "bronze", 6)
    p.model.light = [0, float(base[2]+.249), 0]


def pilgrim_lantern(p):
    hex_lamp(p, UP*.014, False)
    handle = [[x, 0, z] for x, z in [(0, .651), (-.114, .807), (0, .956), (.114, .807), (0, .651)]]
    p.rod(k.curve(handle, 37), .016, "826641", "bronze")
    p.bead([0, 0, .678], .044, "bd8c52", "bronze")


def shrine_post(p):
    p.block([0, 0, .094], [.82, .82, .211], "746f61", wear=.011)
    p.turned(UP*.187, [(.436, 0), (.433, .158), (.297, .254), (.196, .282), (.176, 1.18),
                       (.31, 1.286), (.364, 1.308), (.37, 1.391), (0, 1.391)], "a6a18a", sides=8)
    for z in [.461, 1.346]:
        p.ring(UP*z, .182, .037, "846b4a", "bronze")
    hex_lamp(p, UP*1.572, True)
    for j in range(4):
        d = radial(j*TAU/4+TAU/8)
        p.rod([d*.289+UP*1.541, d*.289+UP*2.138], .046, "8b8475", "stone", 8)
    p.turned(UP*2.103, [(0, .0), (.487, .0), (.498, .079), (.394, .124),
                        (.096, .349), (.096, .41), (.0, .41)], "898980", "stone", 8)
    p.bead([0, 0, 2.562], .103, "a58b56", "bronze")
    p.scatter(.466, .465, size=.069)
