"""Hollowbeck, from the excavation to the old powder magazine and burial vault.
Lengths in metres, local -Y faces into the aisle. All mesh details are modelled.
"""
import numpy as np
from craft import TAU, rgb, radial
from masonry import arch, emblem


def _rubble(p, x, y, width, depth, peak, count):
    for i in range(count):
        d = np.sqrt((i+.5)/count)
        at = radial(i*2.4)*[width, depth, 0]*d
        r = p.rng.uniform(.064, .165)*(1.23-.63*d)
        stone = p.rng.choice(["76695d", "857766", "5a5755", "958773", "b19c7d", "4b4945"])
        p.rock([x+at[0], y+at[1], peak*(1-d**1.7)+.018], [r*1.35, r*.8, r*.67], stone)


def pit_bench(p):
    """Split trestle, hand tools and a cord-bound parcel on the lower stretcher."""
    for x in [-.76, .76]:
        for y in [-.25, .25]:
            p.timber([x, y, .405], [.132, .13, .825], "734629", angles=(-y*.28, 0, 0))
            p.block([x, y, .10], [.15, .16, .08], "58524b", "iron")
        p.timber([x, 0, .74], [.145, .68, .132])
        p.timber([x, 0, .24], [.115, .65, .115])
    for y in [-.24, 0, .24]:
        p.timber([0, y, .854], [2.05+p.rng.uniform(0, .063), .233, .105], "b17e4c", wear=.007)
        for x in [-.78, .78]:
            p.bead([x, y, .91], [.024, .024, .011], "443e38")
    for y in [-.103, .103]:
        p.timber([0, y, .325], [1.73, .197, .075], "785335")
    p.block([.25, 0, .47], [.43, .327, .22], "d5bd85", "cloth", edge=.069)
    for x in [.12, .38]:
        p.block([x, 0, .47], [.025, .346, .24], "65462f", "cloth")
    p.timber([-.39, -.015, .955], [.907, .07, .079], "c99350", angles=(0, 0, -.33))
    p.block([-.727, .10, .995], [.147, .34, .144], "535153", "iron", angles=(0, 0, -.33))
    for j in range(3):
        x = .35+j*.115
        p.rod([[x, -.26, .934], [x, .024, .934], [x+.037, .215, .934]], [.026, .024, .009], "837d6f")
        p.rod([[x, -.28, .934], [x, -.12, .934]], .038, "693925", "wood")
    for j in range(6):
        p.ring([.831, .066, .92+j*.026], .142-.008*j, .017, "c29a62", "cloth")
    _rubble(p, -.76, -.04, .47, .24, .26, 42)


def shale_crib(p):
    """A low bank of shale, held with broken pit boards."""
    _rubble(p, -.19, .04, 1.03, .257, .57, 118)
    _rubble(p, .733, .014, .47, .209, .291, 45)
    for j, (x, length) in enumerate([(-.077, 1.89), (-.18, 1.61), (-.415, 1.13)]):
        p.timber([x, -.264, .092+.147*j], [length, .07, .14],
                 ["785133", "956338", "ac7742"][j], angles=(0, -.03, 0), wear=.007)
    for x, h in [(-.821, .57), (.155, .556), (.666, .327)]:
        p.timber([x, -.342, h/2], [.109, .091, h], "64402c", angles=(.054, .05, 0))
        for z in [.109, .248]:
            p.bead([x, -.39, z], .021, "49423a")
    p.scatter(1.161, .28, 30, "817669", .061)


def haul_ramp(p):
    """Two-tile deck over a 30 cm raised strip, sloped entry on its south lip."""
    for x in [-1.25, 0, 1.25]:
        p.timber([x, 0, .155], [.19, 1.54, .24], "593924")
    for i in range(12):
        x = (i-5.5)*.25
        colour = rgb("96663d")*p.rng.uniform(.78, 1.32)
        p.timber([x, 0, .284], [.243, 1.484, .064], colour, wear=.003)
        p.timber([x, -.937, .135], [.243, .50, .064], colour, angles=(.642, 0, 0), wear=.003)
        for y in [-.64, .48]:
            p.bead([x, y, .316], [.019, .019, .009], "4b4644")
    p.timber([0, .674, .387], [2.998, .144, .146], "67432b")
    for x in [-1.38, 1.38]:
        p.timber([x, .665, .616], [.135, .139, .83], "775137")
        for z in [.51, .868, .938]:
            p.ring([x, .665, z], .094, .022, "c29c61", "cloth")
    p.rod([[x, .665, .735+.17*(x/1.38)**2] for x in np.linspace(-1.38, 1.38, 20)],
          .027, "b5955c", "cloth")


def _link(p, centre, turn, colour="665a49"):
    a = np.linspace(0, TAU, 15)
    p.rod(centre+np.c_[.041*np.cos(a)*np.cos(turn), .041*np.cos(a)*np.sin(turn),
                        .069*np.sin(a)], .012, colour)


def chain_wall(p):
    """One return of a magazine wall. The end stones tie alternate courses together."""
    for j in range(7):
        cuts = [-1.5, -.748, 0, .748, 1.5] if j%2 == 0 else [-1.5, -1.13, -.38, .38, 1.13, 1.5]
        for lo, hi in zip(cuts, cuts[1:]):
            p.block([(lo+hi)*.5, 0, .143+.29*j], [hi-lo-.003, .444, .288],
                    rgb("857d70")*p.rng.uniform(.67, 1.19), edge=.016, wear=.008)
    for i in range(3):
        p.block([i-1, 0, 2.134], [.996, .516, .208], "998e78", wear=.009)
    for side in [-1, 1]:
        for x in [-.766, .766]:
            p.block([x, side*.242, 1.295], [.202, .065, .264], "554e43", "iron")
            for z in [1.21, 1.39]:
                p.bead([x, side*.277, z], .029, "a27d50", "bronze")
            p.ring([x, side*.30, 1.23], .09, .022, "54473b", vertical=True)
            for i in range(9 if x < 0 else 6):
                _link(p, np.array([x, side*.319, 1.099-.105*i]), i*np.pi/2+.5)
            p.ring([x, side*.319, .121 if x < 0 else .44], .102, .024, "645343", vertical=True)


def _keg(p, x, y, r, h):
    # Tapered coopered body with individual staves, inset head, hoops and bung.
    sides = 17
    for i in range(sides):
        a,b = [(i+u)*TAU/sides for u in [.01, .99]]
        colour = rgb("a16a38")*p.rng.uniform(.73, 1.26)
        levels = [[np.array([x,y,z*h])+radial(t)*r*f for t in (a,b)]
                  for z,f in [(0,.845),(.21,.959),(.5,1),(.79,.959),(1,.845)]]
        for low, high in zip(levels, levels[1:]):
            p.face("wood", [*low,*high[::-1]], colour)
    p.turned([x,y,0], [(0,0),(.838*r,0),(.971*r,.5*h),(.84*r,h),(0,h)], "694323", "wood")
    for z, f in [(.084,.895),(.26,.967),(.74,.967),(.916,.895)]:
        p.turned([x,y,z*h], [(r*f-.036,-.024),(r*f+.009,-.024),(r*f+.009,.024),(r*f-.036,.024)],
                 "65594a", "iron")
        for t in range(8):
            p.bead(np.array([x,y,h*z])+radial(t*TAU/8)*r*f, .019, "c79a57", "bronze")
    p.ring([x,y,h], .832*r, .019, "88542d", "wood")
    for i in [-2,-1,0,1,2]:
        d = r*.289*i
        p.timber([x,y+d,h+.008], [2*np.sqrt((r*.81)**2-(abs(d)+r*.12)**2), r*.28,.018], "b48147")
    p.turned([x+r*.41,y,h+.01], [(0,0),(.042,0),(.043,.024),(0,.024)], "68462c", "wood", 12)


def powder_kegs(p):
    _keg(p,-.39,.012,.357,.872)
    _keg(p,.24,.082,.278,.688)
    _keg(p,.672,-.155,.19,.427)
    for j in range(4):
        p.ring([.661,.202,.026+j*.034], .133, .024, "ba995e", "cloth")


def straw_pallet(p):
    p.block([0,0,.056], [1.83,.636,.115], "b19453","cloth", edge=.033)
    for i in range(270):
        x, y = p.rng.uniform(-.875,.875), p.rng.uniform(-.285,.285)
        p.rod([[x-.128,y+.036,.055],[x,y,.11],[x+.148,y-.037,.105]], .009,
              p.rng.choice(["ccac67","c49247","958049","efcf87"]), "cloth", 4)
    for x in [-.764,.71]:
        p.block([x,0,.067], [.033,.693,.136], "715031","cloth")
    # Cross-sections along the bed form folds in an old wool blanket.
    rows = []
    for i in range(27):
        t = i/26
        x = -.49+1.276*t
        rows.append([[x+.031*np.cos(5*y+t*8),y,.103+.099*np.cos(y*4.34)+.031*np.sin(29*t+5*y)]
                     for y in np.linspace(-.344,.344,10)])
    for i,(l,r) in enumerate(zip(rows,rows[1:])):
        for j in range(9):
            p.face("cloth", [l[j],r[j],r[j+1],l[j+1]], "bb9d6c" if i in (2,4,22,23) else "66716c")
    p.bead([-.69,0,.202],[.206,.314,.112],"947453","cloth",8)
    p.turned([1.116,-.097,0],[(0,0),(.076,0),(.151,.115),(.142,.13),(.092,.055),(0,.04)],"9e643b","stone")
    p.turned([1.066,.199,0],[(0,0),(.1,0),(.117,.16),(.059,.224),(.064,.281),(.05,.29),(.046,.21),(0,.189)],
             "77503a","stone")


def vault_bay(p):
    """A complete arched recess. Deep jambs return around a removable shelf."""
    for level in range(10):
        z = .27*level
        # Back courses stop inside the ring of wedge stones.
        half = min(1.34, np.sqrt(1.32**2 - max(0, z+.27-1.62)**2))
        cuts = [-half]+[v for v in np.arange(-1.06+.35*(level%2), 1.16, .7)
                       if abs(v) < half-.13]+[half]
        for a,b in zip(cuts,cuts[1:]):
            p.block([.5*(a+b),.415,z+.133],[b-a-.003,.19,.268],
                    rgb("6c706c")*p.rng.uniform(.72,1.14), edge=.013, wear=.005)
    arch(p,[0,0,1.62],1.094,1.414,.648,"aaa18b",pieces=13)
    for side in [-1,1]:
        x = side*1.254
        p.block([x,0,.108],[.484,.939,.216],"797564")
        for i in range(4):
            p.block([x,0,.363+i*.30],[.33,.79,.298],rgb("928c80")*p.rng.uniform(.82,1.16),
                    edge=.012, wear=.005)
        p.block([x,0,1.464],[.406,.861,.101],"90816c")
        p.block([x,0,1.564],[.462,.916,.11],"aea48f")
        p.turned([x,-.4,.202],[(0,0),(.133,0),(.133,.11),(.088,.16),(.087,1.102),
                                  (.113,1.137),(.115,1.214),(0,1.214)],"a1967c","stone",12)
    emblem(p,0,.316,2.273,.229,"c7ac75")
    for z in [2.83,2.892,2.954]:
        p.bead([0,-.365,z],.032,"cda554","bronze")


def _slabs(p, levels):
    for x in [-.944,.944]:
        p.block([x,0,.08],[.211,.772,.16],"766c60")
        for a,b in zip(levels, levels[1:]):
            p.block([x,.061,(a+b)*.5],[.178,.601,b-a-.1],"8f8676",wear=.006)
    for z in levels:
        p.block([0,0,z],[2.109,.762,.127],"afa289",wear=.006)
        p.block([0,-.38,z],[2.018,.056,.054],"726752",edge=.008)
        for x in [-.925,.925]:
            p.bead([x,-.411,z],.029,"c19655","bronze")


def shrouded_shelves(p):
    """Two tapered linen bundles bound to wooden biers."""
    _slabs(p,[.22,.93])
    for i,base in enumerate([.289,.999]):
        p.timber([0,0,base+.029],[1.69,.559,.061],"654731")
        # A section for head, neck, shoulders, knees and feet. Tighten at each tie.
        stations = [(-.82,.029,.045),(-.78,.114,.117),(-.62,.147,.152),(-.518,.109,.116),
                    (-.43,.231,.154),(-.31,.25,.168),(-.164,.228,.151),(-.135,.206,.139),
                    (-.109,.22,.151),(.204,.19,.14),(.455,.165,.119),(.526,.138,.093),
                    (.551,.151,.113),(.72,.121,.121),(.79,.107,.144),(.822,.041,.092)]
        if i: stations = [(-x,w,h) for x,w,h in stations[::-1]]
        rings = []
        for x,w,h in stations:
            rings.append([[x, np.cos(a)*w,base+.058+h*(1+np.sin(a))+.006*np.sin(a*7+x*28)]
                          for a in np.linspace(0,TAU,21)])
        for left,right in zip(rings,rings[1:]):
            for j in range(20):
                p.face("cloth",[left[j],left[j+1],right[j+1],right[j]],["ab9f7b","c7bc99"][i])
        for end in (rings[0], rings[-1]):
            p.face("cloth",end[:-1] if end[0][0]>0 else end[-1:0:-1],"ab9f7b")
        for band in [7,11]:
            pts = np.array(rings[-band-1 if i else band])
            p.rod(pts,.017,"674528","cloth")
            p.bead(pts[5],[.042,.026,.033],"805639","cloth")


def reliquary_box(p):
    """Three shelves. One bears a hinged lead coffer and a cluster of offerings."""
    _slabs(p,[.22,.826,1.432])
    z = 1.50
    for h,w,d,t in [(.031,.832,.509,.058),(.167,.79,.471,.249),(.321,.832,.51,.069)]:
        p.block([-.223,0,z+h],[w,d,t],"777d82","iron",edge=.017)
    for x in [-.498,.052]:
        p.block([x,0,z+.189],[.061,.533,.377],"a99060","bronze")
        for h in [.105,.27]:
            p.bead([x,-.277,z+h],.018,"d8bf80","bronze")
    p.block([-.223,-.267,z+.233],[.145,.052,.171],"c7a364","bronze")
    p.ring([-.223,-.312,z+.199],.052,.011,"594430",vertical=True)
    p.bead([-.223,-.30,z+.251],.024,"d8b260","bronze")
    for x,y,n in [(.405,.05,6),(.512,-.04,3),(.348,-.16,1),(.411,-.135,2),(.56,-.213,1)]:
        for j in range(n):
            p.turned([x,y,z+.016*j],[(0,0),(.044,0),(.044,.014),(0,.014)],"e6ad46","bronze",14)
    p.turned([.747,.077,z],[(0,0),(.067,0),(.102,.043),(.097,.168),(.043,.212),
                              (.04,.274),(.064,.279),(.061,.304),(0,.304)],"9e3134","iron")
    p.ring([.747,.077,z+.169],.097,.009,"daae59","bronze")
    p.rod([[.747,.077,z+.298],[.747,.077,z+.348]],.043,"a57a4c","wood")
    p.ring([.763,-.19,z+.018],.096,.013,"ddd6bc")
    for i in range(6):
        pt = np.array([.763,-.19,z+.016])
        p.rod([pt,pt+radial(i*TAU/6)*.086],.01,"ddd6bc")
