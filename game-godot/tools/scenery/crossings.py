"""Ridge, forest ford and salt marsh. Metres, Z up, -Y towards the viewer."""
import numpy as np
from craft import UP, TAU, k, radial, rgb
from masonry import arch, voussoir
from waterline import blade


def _tuft(p, base, size=1.):
    for i in range(9):
        d = radial(i*2.4)
        h = p.rng.uniform(.107, .361)
        blade(p, [base-UP*.043, base+(d*.063+UP*h*.63)*size, base+(d*.165+UP*h)*size],
              radial(i*2.4+TAU/4), [.007, .031*size, .001],
              p.rng.choice(["939048", "727431", "596636"]))


def _slip(x, y):
    """Relative height and tilt of the collapsed eastern roadbed."""
    t = np.clip((5.68-x+.19*np.sin(y*2)-.08*y)/4.55,0,1)
    return t*t*(3-2*t), np.arctan(2.49*6*t*(1-t)/4.55)


def _bank(p):
    """Earth retained by the wall. The exposed end has slumped into scree."""
    x, y = np.meshgrid(np.linspace(-6.48, 6.24, 76), np.linspace(.37, 6.42, 42))
    x += p.rng.uniform(-.041, .041, x.shape)
    y += p.rng.uniform(-.04, .04, x.shape)
    def fade(v):
        v = np.clip(v, 0, 1)
        return v*v*(3-2*v)
    west = fade((x+6.21-.15*np.sin(y*2.7))/1.82)
    east, _ = _slip(x,y)
    back = fade((6.03-y+.24*np.sin(1.7*x))/4.)
    ridge = np.minimum(np.minimum(west,east),back)
    noise = .077*np.sin(x*3+y*4)+.036*np.sin(y*7-x*9)+p.rng.uniform(-.061,.061,x.shape)
    z = -.075+2.49*ridge+noise*fade(ridge*10)
    # Firm bedding under the landing, turf reclaiming the weathered back edge.
    apron = (y < 2.18) & (x > -4.92) & (x < 1.58)
    z = np.where(apron, np.clip(z,2.39,2.43), z)
    # Wrap the exposed ends back into the ground. Across the middle, bury
    # this seam inside the masonry, above the crown of the drain.
    bank = np.stack([x,y,z],-1)
    toe = bank[0].copy()
    toe[:,1] -= .06+1.32*fade((-4.55-x[0])/.59)
    toe[:,2] = np.where(abs(x[0]) < 1.45, 2.32, -.1)
    bank = np.concatenate([toe[None],bank])
    v = bank.reshape(-1,3)
    f = k.grid(bank.shape[1],bank.shape[0])
    n = k.normals(v,f)
    turf = np.clip((n[:,2]-.56)*2.8+.28*np.sin(v[:,0]*3+v[:,1]),0,1)
    tint = rgb("816950")+np.outer(turf,rgb("708142")-rgb("816950"))
    p.parts["stone"].add(v,n,v[:,:2]/1.25,f,tint)
    for j in range(165):
        a,b = p.rng.integers(1,38),p.rng.integers(2,74)
        base = np.array([x[a,b],y[a,b],z[a,b]])
        if base[2] < .05 or (base[1] < 2.13 and -4.7 < base[0] < 1.67):
            continue
        if j%5 == 0:
            w = p.rng.uniform(.115,.34)
            p.rock(base,[w,w*.71,w*.55],"817965")
        else:
            _tuft(p, base)


def _terrace(p):
    """Nine courses and twelve steps meet the same 2.52 m road surface."""
    def stone():
        return rgb(p.rng.choice(["958977","8c8574","968f7c","a09a85"]))*p.rng.uniform(.84,1.08)

    def course(breaks, y, z, depth, height):
        for a,b in zip(breaks,breaks[1:]):
            p.block([(a+b)/2,y,z],[b-a-.008,depth,height],stone(),edge=.026,wear=.009)

    # Bond the two faces at the stair corners. The alternate long stones turn
    # into the stair cheeks. The outer wall has fallen away at the east end.
    ends = [5.26,4.94,4.37,3.98,3.25,3.03,2.57,2.19,1.63]
    for j,right in enumerate(ends):
        z = .28*j+.135
        corner = -2.76 if j%2 == 0 else -2.11
        if j < 8:
            # Cut each spandrel stone to the outside of the arch, with a
            # continuous backing along the curved joint.
            inner = .93
            if j >= 3:
                inner = 1.8 if j%2 else 1.56
                for s in [-1,1]:
                    low, high = j*.28, (j+1)*.28-.009
                    points = []
                    for h in [low,high]:
                        radius = np.sqrt(max(.018,1.37**2-(h-.84)**2))
                        for x in [radius-.074,inner-.005]:
                            points.extend([[s*x,y,h] for y in [-.568,.568]])
                    p.hull(points,stone())
            left = [corner,-1.88,-inner] if j == 0 or j == 2 else [corner,-1.54,-inner] if j == 1 else [corner,-inner]
            course(left,0,z,1.16,.279)
            start = inner
        else:
            start = corner
        # Alternate joint locations on both sides of the arch.
        cuts = [start]+[x for x in np.arange(-2.27+.42*(j%2),5.2,.84) if start+.36 < x < right-.34]+[right]
        course(cuts,0,z,1.16,.279)
        for side,x in [(-1,-4.65),(1,-2.435)]:
            limit = .58 if side < 0 or j%2 else -.58
            toe = -3.08+.31*max(0,j-1)
            joints = [toe]+[v for v in np.arange(-2.57+.375*(j%2),limit,.75) if toe+.28 < v < limit-.32]+[limit]
            for a,b in zip(joints,joints[1:]):
                p.block([x,(a+b)/2,z],[.641,b-a-.008,.277],stone(),edge=.023,wear=.009)
    # The stair rises between the returns. A few split treads and irregular
    # nosings survive. The upper roadway continues above the culvert.
    for j in range(12):
        y = -3.12+(j+.5)*.31
        cuts = [-4.33,-2.76] if j not in (0,3,7,10) else [-4.33,p.rng.uniform(-3.9,-3.15),-2.76]
        course(cuts,y,.21*j+.102,.326,.214)
        if j: p.block([-3.545,y,j*.105],[1.53,.306,j*.21],"695e4c",edge=.006)
    for j, (left, end) in enumerate([(-4.92,1.64), (-4.89,1.39), (-4.42,.79), (-3.81,.41)]):
        cuts = [left]+[x for x in np.arange(-4.42+j%2*.369,end,.78) if left+.29 < x < end-.36]+[end]
        for a,b in zip(cuts,cuts[1:]):
            x = (a+b)/2
            if j == 3 and -1.6 < x < -.5:
                _tuft(p, np.array([x,1.94,2.41]))
                continue
            broken = j == 3 or (j >= 1 and (b == end or a == left))
            tilt = p.rng.uniform(-.12,.12,3) if broken else (0,0,0)
            p.block([x,.77+j*.39,2.414 if broken else 2.443],[b-a-.014,.381,.144],
                    stone(), wear=.019 if broken else .009, angles=tilt)
    # Fallen flags trace the continuation of the road down the slip. Tilt
    # each to the local slope of the eroded eastern bank.
    for x,y in [(1.96,.79),(1.72,1.26),(1.09,1.77),(2.72,.87),(2.49,1.43),
                (3.15,1.55),(3.68,1.22),(4.33,1.15),(4.19,1.78),(4.76,.86)]:
        height,dip = _slip(x,y)
        p.block([x,y,-.075+2.49*height],[.68,.37,.22],stone(),wear=.043,
                angles=(p.rng.uniform(-.14,.14),dip,p.rng.uniform(-.39,.39)))
    for step, x in [(1,-4.21),(2,-4.27),(7,-2.83),(10,-4.23)]:
        _tuft(p, np.array([x,-3.15+.31*step,.21*step]),.61)
    # Remains of the parapet. The same stagger runs across the keystone.
    course([-2.76,-1.96,-1.13,-.30,.59,1.18],-.23,2.654,.64,.276)
    course([-2.67,-2.29,-1.48,-.71],-.23,2.932,.64,.276)
    course([-2.75,-1.91,-1.26],-.23,3.209,.64,.276)
    course([-2.77,-2.21],-.23,3.487,.64,.276)
    # Creepers rooted in the open joints hang clear of the arch stones.
    for x,top,drop,lean in [(-1.68,3.36,1.71,-.25),(-1.54,3.36,.89,.34),
                            (-1.88,3.36,1.12,-.36),(2.32,1.96,.79,-.23),(2.41,1.96,.52,.16)]:
        t = np.linspace(0,1,int(drop*23))
        stems = np.c_[x+lean*t+.064*np.sin(t*12), -.62+.02*np.sin(t*16),top-drop*t]
        p.rod([[x,-.44,top],*stems],.012,"53562e","wood",5)
        for i,base in enumerate(stems):
            v = np.array([(-1)**i,-.41,p.rng.uniform(-1.24,.26)])*p.rng.uniform(.076,.166)
            blade(p,[base,base+.43*v,base+v],k.unit(np.cross(v,[0,1,0])),
                  [.007,.061,.001],p.rng.choice(["657534","83903c","55692c"]))
    for j,(x,y,angle) in enumerate([(3.78,-1.04,.45),(4.36,-1.36,-.25),(4.99,-.92,.13),
                                     (5.16,-1.59,.48),(2.86,-1.12,-.16),(3.97,-1.19,-.75)]):
        p.block([x,y,.17 if j<5 else .471],[.73,.46,.32],stone(),wear=.034,angles=(.12,.13,angle))
    for i in range(79):
        at = np.array([p.rng.uniform(1.52,5.49),p.rng.uniform(-1.91,-.61),.012])
        r = p.rng.uniform(.033,.152)
        p.rock(at,[r,r*.81,r*.59],stone(),count=13)


def breached_drain(p):
    """A grated outlet through the revetment that carries the keep road."""
    _bank(p)
    _terrace(p)
    arch(p, [0, 0, .84], .93, 1.37, 1.29, "999077", 13)
    voussoir(p, [0, .51, .84], 0, .94, 0, np.pi*.5, .15, "191814")
    voussoir(p, [0, .51, .84], 0, .94, np.pi*.5, np.pi, .15, "191814")
    p.block([0, .51, .43], [1.89, .15, .89], "191814")
    for s in [-1, 1]:
        for i in range(3):
            p.block([s*1.07, -.95-.59*i, .134-.035*i], [.329, .613, .31],
                    "827967", wear=.015, angles=(0, 0, s*.02*i))
    for j in range(-4, 5):
        x = j*.203
        z = .92+np.sqrt(.93**2-x*x)
        tip = .06 if abs(j) > 2 else .87-.11*abs(j)
        p.rod([[x, -.368, z], [x, -.38, 1.11], [x*1.09, -.446, (1.11+tip)/2],
               [x*1.12, -.46 if abs(j)>2 else -.79, tip]], [.038, .041, .035, .031], "794634")
        p.bead([x, -.455, 1.121], .046, "ad7247", n=3)
    p.block([0, -.401, 1.12], [1.858, .068, .112], "5c4336", "iron")
    # One low continuous pool with a scalloped lip and bubbles at the grate.
    u,v = np.meshgrid(np.linspace(-1,1,29),np.linspace(0,1,48))
    x = u*(.922+.08*np.cos(12*v))+.046*np.sin(14*v)
    y = .49-v*(3.46-.61*u*u+.108*np.sin(8*u))
    z = .057+.019*np.cos(5*x+8*y)+.016*np.sin(13*y-11*x)-.081*v**12-.05*u**10
    points = np.stack([x,y,z],-1).reshape(-1,3)
    f = k.grid(u.shape[1],u.shape[0])[:,::-1]
    tint = np.outer((.81+.24*np.cos(12*x+3*y)+.13*np.sin(22*x-y)).ravel(),rgb("d28a16"))
    p.parts["ice"].add(points,k.normals(points,f),points[:,:2],f,tint)
    for i in range(23):
        x,y = p.rng.uniform(-.65,.65), p.rng.uniform(-2.43,-.44)
        r = p.rng.uniform(.029,.092)
        p.bead([x,y,.054], [r,r,r*.79], "ecad36", "ice", 5)


def hazel_hurdle(p):
    """Field boundary woven alternately round seven sharpened stakes."""
    for j in range(7):
        x, h = (j-3)*.441, p.rng.uniform(1.02, 1.28)
        p.rod([[x, 0, -.058], [x, 0, h-.115], [x+.028, 0, h]], [.061, .044, .007], "765138", "wood")
        for z in [.19, .23, .883, .921]:
            p.ring([x, 0, z], .09, .018, "b6915f", "cloth")
    for j in range(14):
        x = np.linspace(-1.438, 1.44 if j<10 else 1.07, 47)
        y = .084*np.cos(x*np.pi/.441 + j*np.pi)
        z = .086+j*.062+.009*np.sin(5*x+j)+.024*np.sin(x*2)
        p.rod(np.stack([x,y,z], 1), np.linspace(.037,.022,len(x)),
              p.rng.choice(["a67847", "876035", "765134", "af824f"]), "wood", 6)
    for i in range(14):
        d = radial(i*2.4)
        base = np.array([p.rng.uniform(-1.34,1.34), p.rng.choice([-.155,.155]), -.015])
        blade(p, [base, base+d*.08+UP*.132, base+d*.17+UP*.22], radial(1.57+i*2.4),
              [.009,.034,.001], "898332")


def orchard_baskets(p):
    """Fruit in two coppice baskets, including one half picked over."""
    for x, y, h in [(-.285, .11, .559), (.393, -.228, .364)]:
        centre = np.array([x,y,0.])
        p.turned(centre, [(0,0),(.235,0),(.332,h),(.311,h),(.224,.052),(0,.052)], "735031", "wood")
        for a in np.arange(20)*TAU/20:
            p.rod([centre+radial(a)*.23, centre+UP*h+radial(a)*.33], .014, "ac7846", "wood", 5)
        for j,z in enumerate(np.linspace(.017,h,round(h/.032))):
            p.ring(centre+UP*z, .236+.10*z/h, .017, "c09054" if j%3 else "976536", "wood")
        for side in [-1,1]:
            arc = np.linspace(0,np.pi,13)
            p.rod(centre+np.c_[arc*0+side*.314, .099*np.cos(arc), h+.106*np.sin(arc)], .02, "936139","wood")
        for j in range(21):
            fruit = centre+radial(j*2.4)*.051*np.sqrt(j)+UP*(h+.047-.0043*j-(.052 if x>0 else 0))
            p.bead(fruit,[.068,.068,.066],p.rng.choice(["ab3321","d65320","aa2016","bfa64f"]),"cloth")
            p.rod([fruit+UP*.061, fruit+UP*.088+[.011,0,0]], .006, "513822","wood",5)
    for x,y in [(-.48,-.36),(-.21,-.51),(.218,-.688),(-.684,-.24),(-.792,-.55)]:
        p.bead([x,y,.066],[.078,.077,.075],"ba3620","cloth")


def corduroy_ford(p):
    """Low crossing laid with transverse split logs and two tied guard rails."""
    for side in [-1,1]:
        p.timber([0,side*.68,.108],[4.92,.203,.224],"624632")
    for i in range(23):
        x = (i-11)*.218
        z = .232+.045*np.cos(x*1.25)
        p.timber([x,0,z],[.213,p.rng.uniform(1.97,2.095),.139],"976842",wear=.012)
        for s in [-1,1]:
            p.bead([x, s*.684,z+.071],[.024,.024,.013],"494033",n=3)
    for s in [-1,1]:
        for x in [-2.25, 0, 2.25]:
            base = np.array([x,s*.949,0])
            p.rod([base-UP*.07, base+UP*1.081], .092, "604233", "wood", 10)
            p.bead(base+UP*1.083, [.09,.09,.015], "c79a5a", "wood")
            for h in [.37,.405,.829,.865,.901,.937]:
                p.ring(base+UP*h, .107,.021,"ca9e66","cloth")
        for x in [-2.25,0]:
            p.rod([[x, s*.95,.895],[x+1.12,s*.95,.806],[x+2.25,s*.95,.895]], .052,"9f7346","wood")


def ranger_blaze(p):
    """An axe-cut trail marker with a forked green pennant and brass oak leaf."""
    p.rod([[0,0,-.08],[0,0,2.39],[0,0,2.59]],[.138,.102,.018],"714b2d","wood",9)
    p.timber([.366,0,2.191],[1.274,.082,.086],"9a6940")
    for z in [2.12,2.155,2.203,2.24]:
        p.ring([0,0,z],.121,.019,"c4a06a","cloth")
    # Seam, fork and leaf all follow the same folds.
    def cloth(u,v):
        return [.175+u*.739+.055*v, -.068+.074*np.sin(u*7.7+v*1.7)*v, 2.151-v*1.247]
    for i in range(20):
        u = i/20
        def end(t):
            return 1-.34*(1-abs(t*2-1))
        for j in range(18):
            quad = [cloth(t,q/18*end(t)) for t,q in [(u,j),(u,j+1),(u+.05,j+1),(u+.05,j)]]
            tone = "e0b766" if i in (0,19) or j==17 else "1e6347"
            p.face("cloth",quad,tone)
            p.face("cloth",quad[::-1],tone)
    for x in [.22,.50,.84]:
        p.timber([x,-.06,2.174],[.062,.056,.145],"b58954")
    for side in [-1,1]:
        off = np.array([0,side*.017,0])
        p.rod([cloth(.5,v)+off for v in [.22,.38,.56]],.011,"d8b15c","bronze")
        for s in [-1,1]:
            for j in range(3):
                v=.27+j*.088
                a,b,c = [cloth(u,t)+off for u,t in [(.5,v+.052),(.5+s*.157,v-.047),(.5+s*.107,v+.047)]]
                p.face("cloth",[a,b,c],"f5ce70")
                p.face("cloth",[c,b,a],"f5ce70")
    p.scatter(.23,.24,16,size=.164)


def timber_stack(p):
    """Unpeeled, sawn and pegged against rolling, with two rope lashings."""
    for x in [-.84,.84]:
        p.timber([x,0,.057],[.19,1.47,.137],"5d3c25")
        for y in [-.594,.594]:
            p.rod([[x,y,-.041],[x,y,.683]],.058,"976a46","wood")
    for row in range(3):
        for j in range(3-row):
            y, z = (j-1+row*.5)*.352, .295+row*.296
            a,b = -p.rng.uniform(1.14,1.42),p.rng.uniform(1.15,1.38)
            # A flat saw cut needs its own UVs. The default conical tube cap
            # projects beyond the growth rings and has a singular tangent.
            bark = p.rng.choice(["624128","815432","4f3826"])
            k.tube(p.parts["wood"], [[a,y,z],[b,y,z]], .174, 16, (.9,2), rgb(bark), cap=False)
            for x,s in [(a,-1),(b,1)]:
                t = np.arange(16)*TAU*s/16
                rim = np.c_[x+t*0,y+.174*np.cos(t),z+.174*np.sin(t)]
                p.face("wood",rim,bark)
                for j,(r,tone) in enumerate([(.151,"d8ad71"),(.118,"b6814b"),(.106,"dfae6c"),
                                              (.069,"b6814b"),(.059,"d6a467"),(.018,"986434")]):
                    disc = np.c_[x+s*(j+1)*.001+t*0, y+r*np.cos(t)+.008, z+r*np.sin(t)]
                    p.face("wood",disc,tone)
    for x in [-.84,.84]:
        for dx in [-.029,.025]:
            p.rod([[x+dx,y,z] for y,z in [(-.68,.085),(-.62,.49),(-.141,1.02),(0,1.097),
                                          (.141,1.02),(.62,.49),(.68,.085)]], .026,"c39d64","cloth")


def skyfall_monolith(p):
    """A single slab with a few bright inclusions on a knoll of flaked basalt."""
    for level, count in [(0,13),(1,8)]:
        for i in range(count):
            d = radial((i+.37*level)*TAU/count)
            at = d*[1.71-.57*level,1.225-.432*level,0]+UP*(.24+.369*level)
            p.rock(at,[.731,.556,.416+.056*level],p.rng.choice(["423e40","373538","525151","46464a"]),count=31)
    p.rock([0,0,.62],[1.68,1.23,.53],"444247",count=51)
    p.block([0,0,3.376],[1.93,1.269,5.46],"22222a","stone",edge=.094)
    for s in [-1,1]:
        for j in range(120):
            x = p.rng.uniform(-.863,.863)
            z = p.rng.uniform(1,5.99)
            h = p.rng.uniform(.004,.023)
            p.face("stone", [[x-h,.636*s,z], [x+h,.636*s,z+h*s],
                             [x+h*.52,.636*s,z+h*.41*s]], p.rng.choice(["989693","686468","c4b79e"]))
    p.scatter(2.294,1.66,64,"49434a",.284)


def moon_lilies(p):
    """Pads with a split reaching to the petiole. The water surface is at 14 cm."""
    for i in range(19):
        a = i*2.4
        c = radial(a)*np.sqrt(i)*[.266,.205,0]+UP*p.rng.uniform(.15,.16)
        p.rod([c-UP*.178,c],.009,"4e6932","wood",5)
        r = p.rng.uniform(.137,.25)
        angles = np.linspace(a+.21,a+TAU-.21,18)
        leaf = [c+radial(t)*r+UP*(.012+.006*np.sin(t*5)) for t in angles]
        for u,v in zip(leaf,leaf[1:]):
            p.face("cloth",[c,u,v],rgb("66903e")*p.rng.uniform(.84,1.12))
        if i not in (0,4,7,9,13,16):
            continue
        c = c+radial(a)*.147+UP*.049
        p.rod([c-UP*.223,c],.013,"6e8339","wood",5)
        for j in range(23):
            d = radial(2.4*j)
            radius = .152-j*.0044
            blade(p,[c, c+d*radius*.39+UP*.021, c+d*radius*.74+UP*.05,
                     c+d*radius+UP*(.076+.005*j)],radial(2.4*j+TAU/4),
                  [.006,.034,.036,.001],"f4e9e9" if j>8 else "d6cedb")
        p.bead(c+UP*.064,.051,"ffc031","cloth")


def claw_tracks(p):
    """A staggered trail of broad cat prints through the damp silt."""
    for i in range(6):
        side = 1 if i%2 else -1
        at = np.array([side*.18+.048*np.sin(i), (2.5-i)*.441, .002])
        pads = [(0,.046,.108,.073)]
        for j in range(4):
            x = (j-1.5)*.069
            y = -.099+.042*(abs(j-1.5)-.5)
            pads.append((x,y,.037,.046))
            p.rock(at+[x,y-.061,.008],[.012,.037,.008],"302726","stone",12)
        for x,y,w,d in pads:
            p.bead(at+[x,y,.002],[w,d,.009],"342b25","ice")
            t = np.linspace(0, TAU, 18)
            p.rod(at+[x,y,.009]+np.c_[w*np.cos(t),d*np.sin(t),.007*np.cos(5*t)],
                  .014,"7d603c","stone",5)
        for j in range(5):
            r = p.rng.uniform(.014,.059)
            p.rock(at+[side*p.rng.uniform(.18,.37),p.rng.uniform(-.2,.2),0],[r,r*.7,r*.55],"756347")
    for i in range(14):
        root = np.array([.468,-.989,-.02])+radial(i*2.4)*.063
        blade(p, [root, root+UP*.138+radial(i*2.4)*.057,
                  root+UP*p.rng.uniform(.18,.333)+radial(i*2.4)*.131],
              radial(i*2.4+TAU/4),[.007,.014,.001],"8b883d")
