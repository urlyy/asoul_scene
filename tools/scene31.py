"""Rebuild 31 with NumPy, OpenCV and Numba. See scene31_blend.py for the source file."""
from math import atan2, hypot, cos, sin, pi, tau, radians, degrees, atan
from random import Random
import numpy as np
import cv2
import scene31_mesh as m
import scene31_ground as land
import scene31_turf as turf
import scene31_light as light
from scene31_houses import house, annex
from scene31_crops import wheat,grass,flowers,_ear,clear_rails,bank_grass
from scene31_trees import tree
from scene31_stalls import stall, well
from scene31_sky import sky
from scene31_mill import tower

rng = Random(310)
u = rng.uniform


def timber():
    texture = np.random.default_rng(31)
    grain = texture.normal(0,7,(768,1024)).astype('f')
    for h,w,a in [(30,6,9),(210,9,6),(768,20,6),(640,70,3)]:
        grain += cv2.resize(texture.normal(0,a,(h,w)).astype('f'),(1024,768),interpolation=2)
    for _ in range(240):
        x,y = rng.randrange(1024),rng.randrange(768)
        cv2.ellipse(grain,(x,y),(rng.randrange(9,78),rng.randrange(1,3)),u(-4,4),0,360,u(-80,18),-1)
    m.paint('Split oak',np.repeat((228+grain)[:,:,None],3,axis=2))


def plank(points, colors, start, end, vertical=False):
    uv = [(start,.05),(end,.05),(end,.91),(start,.91)]
    if vertical:
        uv = [(start,.05),(start,.91),(end,.91),(end,.05)]
    m.face(points,colors,'Split oak',uv)


def fence(points, side=1):
    m.group('Field rails')
    tops = ([.966,1.009,1.005,.944,.971,.955,.902] if side>0 else
            [1.026,.978,.944,.961,.943,.898,.901])
    for j,((x,y),(xx,yy)) in enumerate(zip(points,points[1:])):
        if side<0 and j==4:
            # Leave a passage into the field. Preserve the seeded timber
            # variation further along the run (two posts and two boards).
            for _ in range(2*12+2*10):
                rng.random()
            continue
        a = atan2(yy-y,xx-x)
        width = hypot(xx-x,yy-y)
        # Neighboring runs are separate timbers with staggered end posts.
        with m.transform(x,y,0,a):
            posts = []
            for i in [0,1]:
                px = .089 if not i else width-.089
                py = u(-.026,.026)
                h = tops[j+i]+u(-.012,.012)
                k = u(-.072,.072)
                posts.append((px,py,h,k))
                r = u(.074,.093)
                # Widen the outward cheeks of the two posts that overlap in
                # perspective around the bend, all the way down to the ground.
                joint = j+i
                l = .112 if side<0 and joint==3 else .083
                rside = .112 if side<0 and joint==4 else .083
                base = [(px+r*p,py+v,-.034) for p,v in
                        [(-1,-rside),(1,-rside),(1,l),(-1,l)]]
                top = [(l+k,t,h+u(-.032,.032)) for l,t,z in base]
                for b in range(4):
                    col = m.rgb(['493035','5d3839','493038','38252d'][b])*u(.89,1.09)
                    plank([base[b-1],base[b],top[b],top[b-1]],[col*.68,col*.68,col,col],0,.8,True)
                m.face(top,'6a4843')
                if j==0 and side>0:
                    # Splintered foot rail. Each half still hangs from a post.
                    edge = px+(.344 if not i else -.36)
                    outer = px+(-.148 if not i else .139)
                    for k in range(3):
                        z = .163+.054*k
                        tip = edge+(.026,-.008,.003)[k]
                        drop = .104*(tip-outer)/(edge-outer)
                        pts = [(outer,.054,z),(tip,.054,z-drop),(tip,.054,z-drop+.054),(outer,.054,z+.054)]
                        back = [(s,.156,t) for s,_,t in pts]
                        plank(pts,'39222b',0,.4)
                        plank(back,'443036',0,.4)
                        for e in (0,1,2,3):
                            m.face([pts[e-1],pts[e],back[e],back[e-1]],'59343a' if e==3 else '2f1e29')
            for l in [0,1]:
                if j==0 and not l and side>0:
                    continue
                heights = [.285,.683]
                z1,z2 = heights[l]+u(-.038,.045),heights[l]+u(-.042,.051)
                if side<0 and j==1 and not l:
                    z1,z2 = .295,.084
                tint = m.rgb('402931' if side>0 and j==0 else '493739' if side<0 else '683d3d')
                phase = u(0,tau)
                rings = []
                for n in range(7):
                    t = n/6
                    z = z1*(1-t)+z2*t+.022*sin(t*6+phase)
                    r = u(.067,.089)
                    px = .047+t*(width-.094)
                    py = .105 + .006*cos(t*7+phase)
                    rings.append([(px,py+b*.052,z+c*r) for b,c in [(-1,-1),(1,-1),(1,1),(-1,1)]])
                for n in range(6):
                    for p,br in enumerate([.94,.70,.80,1.16]):
                        b = rings[n]
                        q = rings[n+1]
                        plank([b[p-1],q[p-1],q[p],b[p]],tint*br,n/7,(n+1)/7)
                m.face(rings[0],tint*.82)
                m.face(rings[-1],tint*.88)
                for idx,(px,_,h,k) in enumerate(posts):
                    z = z1 if not idx else z2
                    m.rod((px+k*z,.12,z),(px+k*z,.174,z),.018,'211621',7)
        land.shade((x+xx)/2-.14,(y+yy)/2-.07,width*1.5,.53,.24,a)
        for l,t in [(x,y),(xx,yy)]:
            land.shade(l-.23,t-.09,.85,.28,.45,.36)
    if side<0:
        # The two differently raked posts at the inside turn are scarfed
        # together. The narrow spline closes the taper above the foot rail.
        turns = [(0,0,1.54,.829),(-.03,.022,.872,.826),(.012,-.031,.258,.85)]
        for (x,y),(u0,v0,a0,h0) in zip(points[1:-1],turns):
            with m.transform(x+u0,y+v0,-.021,a0):
                m.box(0,0,h0*.5,.101,.175,h0,'3b2a32')


def village():
    houses = [
        (-11.65983,41.35426,0,4.5307,7.74151,4.44143,3.87039,-.39934,'blue',True,True),
        (10.49,45.57,0,2.66,8.208,3.12,2.553,-.543,'blue',False,False),
        (17.45866,36.07982,0,2.95916,6.86249,4.14924,3.38916,-2.69447,'blue',True,False),
        (15.26,44.32,0,2.74,3.55,3.13,3.398,-1.324,'red',False,False),
        (-21.10,41.08,3.72,5.50,6.45,3.91,3.27,1.405,'red',False,False),
        (-9.52,53.61,0,3.08,4.38,2.52,2.34,.792,'blue',False,False),
        (-9.68,64.42,3.75,3.16,4.665,3.51,2.62,.805,'blue',False,False),
        (2.47,56.3,3.83,2.63,4.46,1.52,2.19,-.675,'red',False,False),
        (5.91,55.3,3.83,1.98,4.51,1.34,2.10,-.628,'red',False,'gable'),
        (11.54,54.28,3.83,3.41,3.50,3.62,1.76,-1.4,'red',False,False),
        (25.22,44.4,0,4.6,6.2,2.2,2.4,-1.36,'slate',False,False),
        (-8.93,47.81,0,2.47,3.29,2.55,1.69,-.04,'red',False,False),
    ]
    for i,(x,y,z,w,d,h,r,a,c,win,lit) in enumerate(houses):
        house(x,y,z,w,d,h,r,a,c,win,lit,seed=i+2)
        if z==0:
            land.footprint(x,y,w,d,a)
    annex(11.92,40.79,-.446)
    land.footprint(11.76,42.83,5.11,3.74,-.866)

    stands = [
        (-6.78,38.26,'stripe',.467,.957),(-5.58,41.25,'orange',-.085,.94),
        (-5.65,44.53,'flag',.3,.85),(-4.445,49.78,'orange',.04,1.12),
        (7.24,40.24,'shop',-.279,1.155),(10.16,37.32,'flag',-1.36,1.02),
        (5.09,45.19,'flag',-.43,1.),(1.96,46.14,'stripe',.98,.98),
        (13.73,31.12,'blue',-.749,1.045),(25.02,33.28,'tent',.057,1.18)
    ]
    for i,(x,y,kind,a,k) in enumerate(stands):
        width = {0:.86,4:.832,5:.73,6:.82,7:.82}.get(i,1)
        height = {0:1.17,1:1.0,3:.888,4:1.02,5:1.126,6:.896,7:.919,
                  8:.96,9:.947}.get(i,1)
        stall(x,y,1.18 if i==3 else 0,kind,a,k,seed=620+i,width=width,height=height)
        if i != 3:
            land.footprint(x,y,(4.3 if kind=='shop' else 3.1)*k*width,2.45*k,a)
            for s in [-1,1]:
                for t in [-1,1]:
                    px,py = {'shop':(1.887,.96),'orange':(1.32,1.32),'flag':(.98,.78),
                             'stripe':(1.03,.93),'blue':(1.48,1.08),'tent':(1.88,1.18)}[kind]
                    px *= width
                    land.shade(x+k*(s*px*cos(a)-t*py*sin(a)),y+k*(s*px*sin(a)+t*py*cos(a)),.47,.33,.67)
    # Slender stakes and a low picket boundary behind the grain.
    well(-3.01,45.097)
    land.shade(-3.06,45.037,1.39,1.04,.53)
    for j in [-1,1]:
        land.shade(6.94+j*1.26,39.18-j*.355,.62,.48,.79)
    m.group('Palisade')
    for i in range(101):
        x = -24+i*.14
        h = u(1.16,1.28)
        m.box(x,34.84,h/2,.115,.073,h,'302437')
        for a in (-.037,.037):
            m.face([(x-.058,34.84+a,h),(x+.058,34.84+a,h),(x,34.84,h+.132)],'443045')
    for h in [.27,.94]:
        m.box(-17,34.91,h,14.12,.113,.088,'423340')


def orchard():
    def grow(x,y,z,h,r,c='teal'):
        seed = rng.randrange(100000)
        # Keep the open glade on the right and the view across its low bank.
        if (26<x<31 and 31<y<34) or (37<x<44 and 44<y<49.05):
            return
        if -28<x<-26 and 30<y<33:
            x,y,h,r,c = -50.2,51.76,14.84,7.8,'far'
        if 40<x<41 and 36<y<38:
            x,y,h,r = 44.18,36.3,9.65,3.81
        if -40<x<-37 and 56<y<59:
            h,r,c = 13.7,7.4,'far'
        if abs(x)>27 or y<0:
            ground = land.tree_base(x,y)
            h = max(h*.7,h-(ground-z))
            z = ground
        turf.roots.append((x,y,z,r))
        tree(x,y,z,h,r,c,seed=seed)
        if z==0:
            land.shade(x-.29*r,y-.22*r,r*2,r*1.42,.29,.45)
    for spec in [(-31.17,37.47,0,6.52,2.74,'lime'),(-17.71,32.,0,8.37,3.18,'sunlit'),
                 (-5.71,57.41,3.75,5.42,2.32,'crown'),(3.98,49.06,.18,4.45,1.13),
                 (8.13,50.34,1.26,8.74,2.16),(13.04,36.85,0,2.76,.698,'bush'),
                 (28.42,38.,0,11.86,3.19,'crown'),(20.91,31.95,0,3.76,.94),
                 (-17.18,37.65,3.68,1.51,.91,'bush'),(-6.24,46.27,.398,1.4,.72,'lime')]:
        grow(*spec)
    for x in [-.05,.58,1.24,1.67]:
        grow(x,52.43,3.83,u(.48,.78),u(.31,.42),'mint')
    for i in range(54):
        a = tau*(i+u(-.34,.34))/54
        x = cos(a)*u(38,54)
        y = 30+sin(a)*u(56,67)
        if y>61 and abs(x)<21 or (y>46 and abs(x)<31):
            continue
        grow(x,y,0,u(5,12),u(2.85,5.4),rng.choice(['teal','lime']))
    for i in range(19):
        x = i*3.4-29.4
        grow(x,u(98,105),0,u(6,8) if 2<x<14 else u(11,17),u(3.8,5.1),rng.choice(['teal','teal','lime']))
    grow(7.38,71.19,7.805,3.12,1.85)
    grow(-8.41,72.18,3.75,6.87,2.92)
    for sign in [-1,1]:
        for i in range(8):
            grow(sign*u(26,32),u(4,34),0,u(4.7,9.42),u(2.1,3.75),rng.choice(['lime','teal']))
        for i in range(10):
            grow(sign*u(6,29),u(-13,-3),0,u(4.7,8),u(2.25,3.18),rng.choice(['lime','teal']))
    for x,y,z,h,r,c in [(-35,44,1.46,5.03,2.6,'teal'),(-32.7,53.71,1.12,6.8,3.31,'lime'),
                        (-35.21,50.66,1.44,2.81,1.3,'lime'),(-30,58.2,0,6.68,3.29,'teal'),
                        (31.96,36.14,0,4.99,1.48,'teal'),(35.88,46.56,1.35,6.66,3.31,'sunlime'),
                        (43.34,42.,1.05,8.88,2.87,'sunlime'),(36.93,42.78,1.31,7.00,2.75,'sunlime'),
                        (31.48,44.53,0,3.24,1.68,'bush'),(31.91,41.18,.51,4.38,2.33,'lime'),
                        (-32.45,62.52,0,14.44,7.4,'far'),(-27.54,69.8,0,16.37,8.1,'teal'),
                        (29.57,94.64,0,16.81,7.2,'far'),(34.31,91.79,0,15.76,6.01,'teal'),
                        (16.45,70.47,3.83,12.27,6.72,'teal'),(-8.72,76.72,3.75,11.55,7.3,'far'),
                        (17.51,50.47,1.23,4.71,1.71,'teal'),(43.1,47.96,0,7.23,3.12,'sunlime'),
                        (-43.79,49.89,0,15.94,7.46,'far'),(-32.1,39.71,0,6.42,2.61,'lime'),
                        (24.53,53.41,0,13.49,6.54,'teal'),(34.9,59.8,0,13.62,5.39,'teal'),
                        (43.78,46.86,0,10.49,3.71,'sunlime')]:
        grow(x,y,z,h,r,c)


def fields():
    wheat(-25,-4.25,21.26,33.25,34)
    wheat(4.83,25,22.14,27.59,35)
    wheat(-25,-6.52,19.87,21.26,36)
    wheat(-4.25,-3.76,23.10,28.85,37)
    wheat(3.97,4.83,26.01,28.47,38)
    wheat(4.68,9.26,27.59,30.97,39)
    wheat(8.34,24.1,20.72,22.25,40)
    left = [(-5.64,19.78),(-4.18,20.54),(-3.27,21.23),(-2.78,22.75),
            (-2.39,23.70),(-2.15,25.01),(-2.44,30.23)]
    right = [(6.55,20.48),(5.18,21.44),(3.875,21.94),(3.256,23.70),
             (3.49,25.20),(3.73,29.30),(3.85,32.27)]
    fence(left,1)
    fence(right,-1)
    for sign in [-1,1]:
        for row in range(4):
            y = 12.13+row*2.04
            for k in range(11):
                x = .48+sign*(4.05+2.18*k+u(-.48,.51))
                grass(x,y+u(-.79,.79),u(.96,1.63),seed=rng.randrange(50000))
        for i in range(14):
            grass(sign*(3.21+u(.08,.41))+.51,18.44+1.21*i,u(.55,1.02),seed=rng.randrange(50000))
        for i in range(15):
            grass(sign*u(5.26,23),u(-.6,3.15),u(.8,2.4),seed=rng.randrange(50000))
        for i in range(9):
            flowers(sign*((12.34 if sign<0 else 6.62)+i*1.31),u(15.78,18.1),'pink' if sign<0 or i>3 else 'blue',seed=rng.randrange(50000))
    for x,y,r in [(-2.46,15.66,.67),(-1.98,17.4,.56),(2.92,16.5,.88),(2.94,13.6,.85),
                  (-2.46,13.11,.38),(-3.12,11.37,.31),(-3.35,10.75,.29),
                  (2.42,14.28,.44),(2.37,11.72,.27),(3.11,10.61,.61),
                  (-2.54,14.09,.54),(-2.72,14.98,.54),(-1.93,15.59,.32),
                  (3.25,14.77,1.12),(3.16,16.67,.87),(3.53,12.37,.73),
                  (5.4,20.6,.74),(6.33,20.52,.79),(-5.63,18.9,.69)]:
        grass(x,y,r,seed=rng.randrange(10000))
    flowers(-9.32,16.02,'pink',seed=122)
    clear_rails([left,right[:5],right[5:]])
    bank_grass()
    m.group('31 Wheat')
    stems = Random(423)
    for x,y in [(-3.55,20.41),(4.74,21.07)]:
        for j in range(4):
            _ear(x+.029*j,y,stems.uniform(.38,.56),np.array([198,212,211]),stems)


def heights():
    land.rock_map()
    for i,(x,y,z,w,d) in enumerate([
        (-22.12,43.18,3.72,6.28,8.79),
        (34,78,3.1,9,11),(-48,85,2.52,8,12),(-27,-21,1.67,23,9),
        (34,-12,2.05,12,13)
    ]):
        land.terrace(x,y,z,w,d,439+i)
    land.knoll(-36,42,2.75,13.9,15.1)
    land.knoll(39,46,2.61,12.3,12.8)
    tower(1.21,64.18,7.805)
    m.group('Lamp posts')
    for x,y,z in [(-1.56,59.52,6.91),(2.68,60.46,7.805)]:
        m.rod((x,y,z-.36),(x,y,z+1.505),.047,'453647',7)
        m.rod((x-.1,y,z+1.425),(x+.88,y,z+1.425),.035,'443649',7)
        m.rod((x,y,z+.895),(x+.47,y,z+1.425),.024,'443649',6)
        m.rod((x+.74,y,z+1.445),(x+.74,y,z+1.165),.017,'423141',6)
        m.rod((x+.74,y,z+.905),(x+.74,y,z+1.185),.102,'30293e',6,1.34)

    m.group('Lanterns')
    # String between two distinct anchor points, each bulb has a socket.
    def chain(t):
        return (-6.818+7.123*t,53.969+4.179*t+.33*max(0.,1.-t/.19)**2,
                5.457+2.881*t-3.944*t*(1.-t))
    knots = [-.027]+[(2*(i//2)+.79*(i%2))/18 for i in range(19)]+[1.05]
    for i,t in enumerate(knots):
        x,y,z = chain(t)
        if i:
            m.rod(chain(knots[i-1]),(x,y,z),.013,'523d3d',5)
        if 0<i<len(knots)-1:
            m.rod((x,y,z+.018),(x,y,z-.063),.036,'725040',6)
            m.bulb(x,y,z-.116,.077)
    x,y,z = chain(knots[-1])
    m.rod((x,y,6.37),(x,y,z+.04),.056,'483543',7)
    x,y,z = chain(knots[0])
    m.rod((x,y,-.024),(x,y,z+.067),.068,'443140',7)


if __name__=='__main__':
    turf.material()
    ridge = sky()
    timber()
    heights()
    village()
    fields()
    orchard()
    sun = light.bake()
    occlusion = light.meadow_shadows(sun)
    fringe = turf.outer(sun,occlusion,ridge)
    land.hillside(land.ground(occlusion,fringe),sun)
    pitch = radians(-3.91682)/2
    m.export(pose=dict(position=[0,1.48339,-3.6],quaternion=[sin(pitch),0,0,cos(pitch)],
                       fov=degrees(2*atan(450/1803.891952)),shift=[0,0]))
