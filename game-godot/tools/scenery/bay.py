"""Smoking Bay. Metres, Z up. The wood, reef and crystal all root in the seabed."""
import numpy as np
from craft import UP, TAU, k, radial, rgb
from waterline import blade


def _weeds(p, base, height, count=11):
    for i in range(count):
        d = radial(2.4*i)
        a = base+d*p.rng.uniform(.012,.13)
        h = height*p.rng.uniform(.45,1.08)
        v = np.linspace(0,1,10)
        blade(p, [a+UP*t*h+d*(.18*t+.047*np.sin(10*t)) + [h*.22*t*t,0,0] for t in v],
              radial(2.4*i+TAU/4), .003+.046*np.sin(np.pi*v)**.57,
              p.rng.choice(["879e43","739444","57976c","54806a"]))


def _limpets(p, pos, count=8):
    for i in range(count):
        c = pos+radial(i*2.4)*.041*np.sqrt(i)
        r = p.rng.uniform(.027,.058)
        p.turned(c, [(r,-.017),(.83*r,.58*r),(.62*r,r),(.34*r,r),(.31*r,.55*r),(0,.39*r)],
                 p.rng.choice(["bab68b","e7cd99","919872"]), "coral", 8)


def galley_frames(p):
    """The lower section of a side, sprung timbers still pegged to the wales."""
    p.timber([0,0,.135],[4.32,.37,.31],"554130",wear=.034)
    for i,h in enumerate([.48,.93,1.21,1.32,1.27,1.41,.84,.67]):
        x = (i-3.5)*.546
        for sign in [-1,1]:
            z = h if sign > 0 else h*p.rng.uniform(.19,.57)
            p.timber([x,sign*(.16+z*.136),z*.49],[.18,.175,z*1.1],
                     p.rng.choice(["825137","925e3f","704931"]),angles=(-sign*.32,.043*np.sin(i),0),wear=.034)
            tip = [x,sign*(.16+.30*z),z]
            for j in range(3):
                p.hull([tip+np.array([a,b,-.095]) for a in [-.055,.052] for b in [-.055,.055]]
                       +[tip+np.array([.074*(j-1),.027,p.rng.uniform(.041,.20)])],"b08b58","wood")
        if i in (0,1,4,7): _limpets(p,[x,-.12,.29])
        if i in (0,4,6): _weeds(p,np.array([x,-.33,0]),.41)
    for j,(a,b) in enumerate([(-2.2,2.1),(-1.89,2.15),(-1.61,1.75),(-1.23,1.42),(-1.09,.98)]):
        z=.19+.216*j
        p.timber([(a+b)/2,.28+.30*z,z],[b-a,.084,.226],"76482f" if j%2 else "8f6144",
                 angles=(-.31,.013*j,0),wear=.027)
        for x in np.arange(-1.91,2,.546):
            if a<x<b: p.bead([x,.32+.30*z,z-.014*j*x],[.031,.02,.031],"86ab86","bronze")
    p.timber([-.36,-.392,.334],[3.32,.069,.22],"804c32",angles=(.37,.054,-.032),wear=.028)
    p.scatter(1.86,.45,62,"80785d",.118)


def galley_bow(p):
    """A broken bow. Hull strakes share the ribs' flare and narrow to one stem."""
    def side(x,s,t):
        return np.array([x+.76*t*t, s*(.112+(2.6-x)*(.18+.19*t)), .09+t*(2.18+.74*(x/2.6)**3)])
    def beam(a,b,w,h,c):
        d = b-a
        p.timber((a+b)*.5,[np.linalg.norm(d)+.037,w,h],c,wear=.02,
                 angles=(0,-np.arctan2(d[2],np.linalg.norm(d[:2])),np.arctan2(d[1],d[0])))
    p.timber([-.125,0,.12],[5.72,.45,.32],"574032",wear=.035)
    for s in (-1,1):
        for x in np.linspace(-2.57,2.45,9):
            top = 1. if x > .12 else p.rng.uniform(.54,.91)
            v = np.linspace(0,top,5)
            for a,b in zip(v,v[1:]):
                beam(side(x,s,a),side(x,s,b),.195,.191,"795238")
            _limpets(p,side(x,s,top))
        for i in range(10):
            t=.05+.10*i
            xs = np.linspace(-2.77+(.0 if i<4 else p.rng.uniform(.38,2.69)),2.61,6)
            for j,(a,b) in enumerate(zip(xs,xs[1:])):
                if i in (4,5,6) and j in [0,1] and s<0: continue
                ends = [side(x,s,t)+[0,s*.105,0] for x in (a,b)]
                beam(*ends,.118,.24+.075*(b/2.6)**3,p.rng.choice(["734931","815031","916343","60382a"]))
                if i in (2,8):
                    for q in (.19,.83):
                        p.bead(ends[0]*(1-q)+ends[1]*q+[0,s*.065,0],.041,"b99860","bronze")
        for i in range(6):
            _weeds(p,side(-2.61+i*.72,s,0)+[0,s*.12,-.107],p.rng.uniform(.48,1.32))
    axis = [side(2.64,0,t) for t in np.linspace(0,1.19,9)]
    for a,b in zip(axis,axis[1:]): beam(a,b,.445,.33,"92633e")
    for x in (-1.24,.19,1.13,1.83): beam(side(x,-1,.38),side(x,1,.38),.191,.185,"836049")
    p.scatter(2.91,1.14,78,"6e7560",.24)


def sealed_cargo(p):
    """Lidded Viz case with a double cord and a broken spill of ingots."""
    for x,y,z,w,d,h in [(-.12,.08,0,1.02,.85,.58),(-.21,.04,.58,.68,.59,.41)]:
        for i in range(6):
            p.timber([x+w*((i+.5)/6-.5),y,z+h*.5],[w/6-.006,d,h],"8b5837" if i%2 else "a3794c")
        for s in [-1,1]:
            u=x+s*w*.338
            for b in [-1,1]:
                p.block([u,y+b*d*.5,z+h*.5],[.064,.025,h+.025],"57827a","bronze")
                for t in (.11,.88): p.bead([u,y+b*(d*.5+.018),z+t*h],.021,"bea161","bronze")
            p.block([u,y,z+h],[.064,d,.029],"57827a","bronze")
        for dx in [-.025,.025]:
            p.rod([[x+dx,y+d*.49,z],[x+dx,y+d*.51,z+h+.026],[x+dx,y-d*.51,z+h+.026],
                   [x+dx,y-d*.51,z]],.014,"c2995e","cloth")
        p.bead([x,y-d*.53,z+h*.76],[.091,.033,.081],"ad3227","cloth")
        _limpets(p,[x-w*.32,y+.105,z+h+.023],4)
    for i in range(4):
        p.block([.51,.382-.235*i,.068],[.182,.215,.132],"6898a9","iron",angles=(0,.06,.18*i),wear=.012)
    for i in range(50):
        c=radial(i*2.4)*np.sqrt(i)*.041+[.033,-.472,.029]
        c[1] = max(-.663,c[1])
        p.bead(c,[.046,.046,.017],"fac356","bronze")
    _weeds(p,np.array([-.466,.401,0]),.46)


def _plate(p, at, size, phase):
    """Undulating coral plate with a lighter growing lip and fluted underside."""
    theta, radius = np.meshgrid(np.linspace(0, TAU, 49), [.006,.17,.41,.69,.88,1.,.98,.61,.09,.006])
    r = size*radius*(1+.082*np.sin(5*theta+phase)+.036*np.sin(11*theta-phase))
    z = size*(.36*radius**2+.09*radius*np.sin(4*theta+phase)+.022*radius**2*np.cos(23*theta))
    z[6:] -= size*.091
    pts = np.stack([r*np.cos(theta),r*np.sin(theta),z],-1).reshape(-1,3)+at
    f = k.grid(theta.shape[1],theta.shape[0])[:,::-1]
    colour = p.rng.choice(["e87644","ef9577","d56150","dc5964","f58b52"])
    c = np.repeat([rgb("ffe4a3" if i in (5,6) else colour)*(.51 if i>=7 else 1)
                   for i in range(len(radius))],theta.shape[1],axis=0)
    p.parts["coral"].add(pts,k.normals(pts,f),pts[:,:2],f,c)


def _colony(p, at, scale):
    for i in range(9):
        pos = at+radial(i*2.4)*.083*np.sqrt(i)*scale
        h = p.rng.uniform(.28,.65)*scale
        r = p.rng.uniform(.047,.079)*scale
        p.turned(pos,[(r,-.06),(r*.91,h*.44),(r*1.25,h),(r*.93,h),(r*.76,h-.12),(0,h-.136)],
                 p.rng.choice(["b35a9a","a864bf","8943a4"]), "coral", 12)
        p.ring(pos+UP*h,r*1.07,.014,"ffbaca","coral")


def coral_bommie(p):
    """A low isolated reef head with overlapping plates and tube sponges."""
    for j in range(3):
        p.rock([.065*j,.05*j,.2+.249*j],[1.27-.24*j,1.22-.21*j,.407],"658879",count=45)
    for i in range(11):
        u = i/11
        d = radial(2.4*i)
        _plate(p, d*(.868-.47*u)+UP*(.51+.65*u), .411+.081*np.cos(i*5), i*.8)
    _colony(p,np.array([.22,.11,.985]),.88)
    _colony(p,np.array([-.62,-.36,.41]),.9)
    for a in [0,.38,2.,4.7]: _weeds(p,radial(a)*1.02,.58)
    p.scatter(1.09,1.09,55,"dac19c",.156)


def grotto_ledge(p):
    """Layered limestone terrace with living coral on the shelf edges."""
    for j in range(3):
        height = j*.6
        centre = np.array([-.22*j,.48*j,height])
        rim = [radial(t)*[2.65-.36*j,1.32-.22*j,0]*p.rng.uniform(.92,1.10)
               for t in np.arange(18)*TAU/18]
        p.hull([centre+d*s+UP*(h+p.rng.uniform(-.092,.074))
                for h,s in [(-.1,.77),(.358,1.),(.62,.95)] for d in rim],
               lambda v,n: rgb("a99879")+np.outer(np.maximum(0,n[:,2]),rgb("336953")))
        # Each colony follows a fissure along a shelf edge. The breaks
        # between fans leave limestone visible even at the top of the tier.
        _colony(p,centre+np.array([[-1.71,.12,.87][j],-.82+.21*j,.51]),.85+.22*j)
        for i in range(4):
            at = centre + [[1.23,-1.34,-.67][j]+.38*np.cos(i*2.4),-.69+j*.18+.22*np.sin(i*2.4),.574+.095*i]
            _plate(p,at,.55-.057*i,j+i)
        _weeds(p,centre+np.array([[-.88,1.4,-.23][j],-.46,.557]),.97)
    for i in range(8):
        d = radial(i*2.4)
        _weeds(p,d*[2.42,1.21,0],.81)
    p.scatter(2.46,1.32,58,"809689",.218)


def sea_plumes(p):
    """Feather-shaped sea fans rooted together, all bent by one current."""
    p.rock([0,0,.063],[.49,.38,.225],"68816c")
    for j in range(9):
        h = p.rng.uniform(.89,1.77)
        side = radial(p.rng.uniform(-.8,.8))
        t = np.linspace(0,1,25)
        stem = [radial(j*2.4)*(.16+.51*a)+UP*(.085+h*a)+[.36*a*a,0,0] for a in t]
        p.rod(stem,np.linspace(.021,.005,len(t)),"ae6738","coral",6)
        for i in range(5,len(t)-1):
            for s in [-1,1]:
                d = side*s*.246*np.sin(t[i]*np.pi)**.64
                b = stem[i]
                blade(p,[b,b+d*.55+UP*.039,b+d+UP*.15],UP,
                      [.011,.029,.001],"ffc256" if j%3 else "ffd98a","coral")
    _weeds(p,np.zeros(3),.45)


def _crystal(p, a, b, r, tip):
    """Split prisms with a darker root and bright facets at the breaks."""
    axis = k.unit(np.subtract(b,a))
    u = k.unit(np.cross(axis,[.13,1.,.074]))
    v = np.cross(u,axis)
    rim = [u*np.cos(t)+v*np.sin(t) for t in np.arange(7)*TAU/7]
    def tint(pts,n):
        t = np.clip(.44+.26*n[:,2]+.16*n[:,1]+.17*np.sin(pts[:,2]*4),0,1)
        return rgb("354274")+np.outer(t,rgb("80dce5")-rgb("354274"))
    p.hull([a+r*d for d in rim]+[b+tip*d+axis*p.rng.uniform(-.077,.018) for d in rim],tint,"ice")
    if tip>.08:
        p.hull([b+tip*.93*d-axis*.057 for d in rim]+[b+axis*.075],"b7fcf5","ice")


def crystal_spine(p):
    """Two interlocking vertebrae with flared processes and a neural arch."""
    for j in [-1,1]:
        centre = np.array([.631*j,0,.353])
        for s in [-1,1]:
            _crystal(p,centre,centre+[s*.525,0,0],.361,.466)
            _crystal(p,centre+[0,0,.23],centre+[.26,s*.656,.537],.187,.063)
            points = [centre+[0,.283*s,.24],centre+[0,.303*s,.641],centre+[0,0,.794]]
            for a,b in zip(points,points[1:]): _crystal(p,a,b,.139,.118)
        _crystal(p,centre+[0,0,.745],centre+[.272,0,1.032+.108*j],.175,.039)
    p.scatter(1.15,.532,47,"648496",.152)


def glass_ribs(p):
    """A paired run of ribs curving from a single buried spinal axis."""
    for i in range(3):
        c = np.array([(i-1)*1.37,0,.19])
        _crystal(p,c+[-.74,0,0],c+[.74,0,0],.387,.376)
        for s in [-1,1]:
            angle = [1.32,2.25,2.94][i] if s<0 else [2.77,3.015,2.12][i]
            u = np.linspace(0,angle,9)
            chain = [c+[.31*a,s*1.79*np.sin(a),1.71*(1-np.cos(a))] for a in u]
            for j,(a,b) in enumerate(zip(chain,chain[1:])):
                _crystal(p,a,b,.29-.021*j,.289-.024*j if j<7 else .034)
    p.scatter(1.81,.59,49,"5b6672",.176)


def vent_field(p):
    """Mineral chimneys along a single line of fractures in the trench mud."""
    for i in range(11):
        at = np.array([i*.23-1.14,.242*np.sin(2*i),0.])
        h = .217+.81*np.sin(i*1.74)**6
        r = .14+.051*np.cos(i)
        p.turned(at,[(r*1.6,-.04),(r*1.28,h*.4),(r*.78,h),(r*.52,h),(.039,h-.14),(0,h-.17)],
                 "46536a","stone",9)
        p.ring(at+UP*h,.702*r,.021,"55a5ae","ice")
        for j in range(4):
            q=at+radial(1.6*j)*r
            _crystal(p,q+UP*.046,q+radial(1.6*j)*.141+UP*h*.63,.085,.014)
    p.scatter(1.27,.55,56,"596981",.193)
