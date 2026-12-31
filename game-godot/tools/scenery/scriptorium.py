"""Dry, three-metre wall bays. The glass has a faint emissive core, no lamp."""
import numpy as np

from craft import UP, TAU, rgb, radial
from masonry import arch


def _wall(p):
    # The half piers at the ends meet on every 3 m joint. Alternate header
    # widths and bond the body of the wall behind them.
    for i in range(11):
        cuts = [-1.5, -1.12, -.37, .37, 1.12, 1.5] if i%2 else [-1.5, -.75, 0, .75, 1.5]
        for a,b in zip(cuts, cuts[1:]):
            p.block([(a+b)/2, .386, .15+.30*i], [b-a-.005,.35,.299],
                    rgb("777879")*p.rng.uniform(.72,1.17), edge=.013, wear=.003)
        for side in (-1, 1):
            width = .20 if i%2 else .26
            p.block([side*(1.498-width/2), -.013, .15+.30*i], [width,.73,.299],
                    "938877", edge=.013)
    for z, h, depth, colour in [(.15,.30,1.14,"756c61"),(.36,.12,1.18,"a09277"),
                                (3.23,.14,.97,"a39785"),(3.37,.14,1.08,"807564")]:
        p.block([0,0,z],[2.996,depth,h],colour,edge=.016)
    for side in (-1,1):
        for z in (.52,1.96,2.1,3.06):
            p.block([side*1.35,-.061,z],[.295,.84,.127],"ae9c81",edge=.014)
    arch(p,[0,-.061,1.94],1.036,1.248,.52,"ac9d80",pieces=13)


def _retort(p, pos, size, sign):
    """Round glass body with a long crooked neck, held in a bronze cradle."""
    def at(x,z):
        return pos+np.array([sign*x,0,z])*size
    p.turned(pos, np.array([(0,0),(.18,0),(.18,.048),(.129,.082),(.14,.155),(.17,.18)])*size,
             "c28b45","bronze",16)
    # A low meniscus and a dim belly under the glass. Only the liquid emits.
    p.bead(at(0,.322), np.array([.202,.202,.221])*size, "49aaae", "viz", 12)
    liquid = p.parts["viz"]
    points = liquid.V[-1]
    points[:, 2] = np.minimum(points[:, 2], at(0,.35)[2])
    liquid.C[-1] = liquid.C[-1] * (.33+.71*(points[:,2:]-pos[2])/size/.35)
    p.bead(at(0,.322), np.array([.213,.213,.233])*size, "bde6d9", "glass", 10)
    p.ring(at(0,.198), .184*size, .018*size, "d89b53","bronze")
    p.rod([at(0,.478),at(0,.59),at(.052,.639),at(.11,.651),at(.23,.607),at(.407,.512)],
          np.array([.095,.071,.066,.059,.046,.032])*size,"8db6b4","ice",12)
    p.ring(at(0,.549), .075*size, .014*size, "cb9957","bronze")
    p.bead(at(.413,.51), .036*size, "694834", "wood")
    p.rod([at(-.108,.28)+[0,-.176*size,0],at(-.086,.40)+[0,-.184*size,0]],
          [.009,.014],"e2f9ef","ice")


def _glass(p):
    for material, options in [("glass",dict(clear=.21,rough=.15)), ("viz",dict(glow=(.06,.36,.33),rough=.28))]:
        p.model.part(material, (p.parts.pop(material), p.model.surface(material, **options)))


def retort_bay(p):
    _wall(p)
    for z in (.79,1.67):
        for side in (-1,1):
            p.block([side*.89,-.05,z-.15],[.19,.47,.30],"8b806e",edge=.019)
        p.block([0,-.165,z],[2.469,.769,.109],"b3a68c")
        p.timber([0,-.545,z-.018],[2.47,.062,.103],"633625")
        for x in (-1.11,-.51,0,.51,1.11):
            p.bead([x,-.579,z-.016],.028,"dbac58","bronze")
        for i,x in enumerate((-.86,-.25,.25,.86)):
            if z > 1 and i == 1: continue
            _retort(p, np.array([x,-.26 if i%2 else -.10,z+.055]), (.82, .66, .72, .94)[i], 1 if i < 2 else -1)
    _glass(p)


def mirror_shaft(p):
    """A shuttered brass light well above the spring line, without a floor opening."""
    _wall(p)
    for x in (-.58,.58):
        p.block([x,.037,2.84],[.163,.63,2.69],"967143","bronze")
    p.block([0,.045,3.38],[1.16,.41,1.59],"524531","iron")
    for z in (3.48,3.61,4.14):
        p.block([0,.04,z],[1.49,.78,.103],"dbac63","bronze")
    at = np.array([0,-.44,2.114])
    for r, thick, tint in ((.882,.089,"876137"),(.799,.041,"d19e50"),(.724,.051,"b57937")):
        p.ring(at,r,thick,tint,"bronze",True)
    # A tube's end cap is domed. Seat it behind every louvre.
    p.rod([[0,.23,2.114],[0,-.019,2.114]],.872,"423121","iron",36)
    # Overlapping slats close the whole aperture. Brass trunnions and chain
    # identify the mechanism without suggesting a floor-level doorway.
    for i in range(-4,5):
        h = i*.157
        w = np.sqrt(.755**2-h*h)
        p.block([0,-.411,2.114+h],[2*w,.083,.176], "9c703d" if i%2 else "715438",
                "bronze", edge=.009, angles=(.19,0,0))
    for j in range(16):
        d = radial(j*TAU/16)[[0,2,1]]
        p.bead(at+d*.876+[0,-.084,0],.033,"e0b967","bronze")
    p.block([0,-.49,2.114],[.082,.041,1.43],"cc9b58","bronze",edge=.006)
    p.bead([0,-.521,2.114],[.116,.053,.116],"bf9655","bronze",8)
    for side in (-1,1):
        p.block([side*.997,-.185,2.114],[.235,.695,.212],"ad834c","bronze")
    p.rod([[1.032,-.461,2.13],[1.032,-.461,.963]],.019,"91714b")
    p.ring([1.032,-.461,.877],.092,.018,"d6a152","bronze",True)


def scriptorium_table(p):
    """Inferred trestle table with a writing slope, sheets, quills and a retort."""
    for x in (-1.56,1.56):
        for z in (.087,.874):
            p.timber([x,0,z],[.27,1.22,.167],"754529")
        for s in (-1,1):
            p.timber([x,.405*s,.48],[.205,.206,.849],"925739",angles=(s*.148,0,0))
            p.block([x,.451*s,.197],[.216,.229,.071],"735d44","iron")
    p.timber([0,0,.31],[3.77,.137,.144],"673821")
    for j in range(6):
        p.timber([0,(j-2.5)*.216,1.01],[4.165,.212,.12],p.rng.choice(["9a5c35","ae7245","a6653c"]))
    for s in (-1,1):
        p.timber([2.112*s,0,1.012],[.074,1.334,.144],"593727")
        for x in (-1.58,1.58):
            p.bead([x,.596*s,1.073],.029,"49342a")
    p.timber([-.36,0,1.13],[.96,.724,.102],"5b3524",angles=(.114,0,0))
    for s in (-1,1):
        p.block([-.36+s*.178,0,1.201],[.347,.567,.039],"ede0b9","cloth",angles=(.114,0,0))
        for j in range(8):
            p.block([-.36+s*.178,.027*j-.108,1.223+.0031*j-.012],[.244,.009,.003],"6e4131","wood")
        p.rod([[.5,s*.16,1.138],[1.111,s*.16,1.138]],.068,"dfc792","cloth",14)
        p.rod([[.76,s*.16,1.138],[.804,s*.16,1.138]],.072,"982e23","cloth",14)
    p.turned([-1.31,-.15,1.07],[(0,0),(.096,0),(.083,.124),(.05,.151),(.063,.19),(0,.19)],"443532","iron")
    p.rod([[-1.31,-.15,1.22],[-1.54,-.076,1.68]],[.015,.008],"e6cfac","wood")
    for j in range(13):
        root = np.array([-1.39-.011*j,-.124+.0035*j,1.38+.022*j])
        for side in (-1,1):
            tip = root + [-.02+.053*side*np.sin(j*.24),0,.072]
            p.rod([root,tip],[.014,.003],"d3c09a","cloth",5)
    _retort(p,np.array([1.68,.17,1.07]),.92,-1)
    _glass(p)
