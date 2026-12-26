"""Exterior return stair and the narrow-window service bay west of the trees."""
from street_layout import Y


# Metres from the bollard line. The separate storey and half-storey landings
# line up with the pale spine in B44, B52–56 and the right return in B88.
BASE, PITCH, FLOORS = .124, 2.596, 6
WEST, LEFT, RIGHT, EAST = -13.69, -12.41, -9.902, -8.466
FRONT, MID, INNER, BACK = 7.77, 8.993, 9.116, 10.325
SLAB, GUARD = .36, 1.102
TOP = 18.76


def _flight(g, z, returning=False):
    """Solid sawtooth profile. Both flights reach the next landing exactly."""
    a,b,u,v = (RIGHT,LEFT,INNER,BACK) if returning else (LEFT,RIGHT,FRONT,MID)
    n = 10
    dz = PITCH / 2
    dx = (b-a) / n
    bottom = [(a,u,z-SLAB),(a,v,z-SLAB),(b,v,z+dz-SLAB),(b,u,z+dz-SLAB)]
    g.face(bottom[::-1] if returning else bottom,'222738',False)
    # The opposite edges of the two runs terminate inside the central wall.
    for y,reverse in ((u,returning),(v,not returning)):
        if y in (INNER,MID):
            continue
        for h,k,cols in ((-SLAB,-.284,('222737','282d3d')),
                         (-.284,0,('2e3343','373c4b'))):
            edge = [(a,y,z+h),(b,y,z+dz+h),(b,y,z+dz+k),(a,y,z+k)]
            g.face(edge[::-1] if reverse else edge,
                   [cols[1],cols[1],cols[0],cols[0]] if reverse else
                   [cols[0],cols[0],cols[1],cols[1]],False)
    for i in range(n):
        x,xx = a+i*dx,a+(i+1)*dx
        h,k = z+dz*i/n,z+dz*(i+1)/n
        # The small light triangles visible below the guard are the exposed
        # ends of the steps themselves. No overlaid stripes or floating trim.
        if not returning:
            g.face([(x,u,h),(xx,u,k),(x,u,k)],['434961','5a6274','6e788e'],False)
        else:
            g.face([(x,v,h),(xx,v,k),(x,v,k)],'4e576c')
        pts = [(x,u,h),(x,u,k),(x,v,k),(x,v,h)]
        g.face(pts[::-1] if returning else pts,'626b81')
        pts = [(x,u,k),(xx,u,k),(xx,v,k),(x,v,k)]
        g.face(pts[::-1] if returning else pts,'5d6578')


def _guard(g, a, b, z, rise=0, cap=False):
    """Parapet recessed from the noses of the steps by 8 cm."""
    p,q = FRONT+.080,FRONT+.194
    def surface(lo,hi,c0,c1):
        g.face([(a,p,z+lo),(b,p,z+rise+lo),(b,p,z+rise+hi),(a,p,z+hi)],
               [c0,c0,c1,c1],False)
    surface(0,.054,'262b3a','2d3243')
    surface(.054,.13,'32384b','383f54')
    surface(.13,GUARD-.026,'393f53','40475d')
    surface(GUARD-.026,GUARD,'434a5e','4b5367')
    g.face([(b,q,z+rise),(a,q,z),(a,q,z+GUARD),(b,q,z+rise+GUARD)],'474e65')
    g.face([(a,p,z+GUARD),(b,p,z+rise+GUARD),(b,q,z+rise+GUARD),
            (a,q,z+GUARD)],'535969')
    if cap:
        g.face([(a,p,z+PITCH/20),(a,p,z+GUARD),(a,q,z+GUARD),
                (a,q,z+PITCH/20)],'393f53')
    # Narrow expansion joint where the cast sections turn onto a landing.
    if not rise:
        x = a+.052 if a==RIGHT else b-.052
        g.box((x,p-.006,z+.55),(.017,.022,.99),'2a3043')


def _landing(g, z, half=False, last=False):
    a,b = (RIGHT,EAST) if half else (WEST,LEFT)
    g.face([(a,FRONT,z),(b,FRONT,z),(b,BACK,z),(a,BACK,z)],'565d70')
    g.face([(a,FRONT,z-SLAB),(a,BACK,z-SLAB),(b,BACK,z-SLAB),
            (b,FRONT,z-SLAB)],'1e2331',False)
    g.face([(a,FRONT,z-SLAB),(b,FRONT,z-SLAB),(b,FRONT,z),(a,FRONT,z)],
           ['292e40','272b38','373a48','3c404d'],False)
    # End reveal and the outside parapet of the turn.
    x,sign = (b,1) if half else (a,-1)
    edge = [(x,FRONT,z-SLAB),(x,BACK,z-SLAB),(x,BACK,z),(x,FRONT,z)]
    g.face(edge if half else edge[::-1],'3a4052')
    if z > BASE:
        _guard(g,a,b,z)
        stop = 8.835 if half else 8.735
        g.box((x-sign*.079,(FRONT+.184+stop)/2,z+GUARD/2-.012),
              (.116,stop-FRONT-.184,GUARD+.008),'393f54')
    if last or z==BASE:
        u,v = (FRONT,MID) if last else (INNER,BACK)
        g.face([(b,u,z-SLAB),(b,v,z-SLAB),(b,v,z),(b,u,z)],'3e445a')
        if last:
            g.box((b-.076,(u+.186+v)/2,z+GUARD/2-.015),
                  (.122,v-u-.186,GUARD+.014),'3f475e')


def _spine(g):
    # The wall between the runs carries the landings and casts the dark
    # recess beneath each return. Formwork joints interrupt its front face.
    u,v = MID,INNER
    for j in range(FLOORS+1):
        h = BASE+j*PITCH if j else .062
        k = BASE+(j+1)*PITCH if j<FLOORS else TOP
        for lo,hi,lower,upper in ((h,h+.016,'434b62','454f67'),
                                  (h+.016,h+.037,'626f89','566382'),
                                  (h+.037,h+.30,'545f7b','5a6684'),
                                  (h+.30,k-.38,'5a6684','586482'),
                                  (k-.38,k,'586482','525c76')):
            g.face([(LEFT,u,lo),(RIGHT,u,lo),(RIGHT,u,hi),(LEFT,u,hi)],
                   [lower,lower,upper,upper],False)
    for x in (LEFT,RIGHT):
        pts=[(x,u,.062),(x,v,.062),(x,v,TOP),(x,u,TOP)]
        g.face(pts if x==RIGHT else pts[::-1],'454d66')
    g.face([(RIGHT,v,.062),(LEFT,v,.062),(LEFT,v,TOP),(RIGHT,v,TOP)],'565e73')
    # The back wall is just forward of the pre-existing building. Its doors
    # are at full-storey height, unobstructed by the rear flight.
    g.box(((WEST+EAST)/2,10.381,TOP/2),(EAST-WEST+.048,.122,TOP+.079),'202638')
    for j in range(FLOORS+1):
        z=BASE+j*PITCH
        x=WEST+.65
        g.box((x,10.277,z+1.052),(.964,.102,2.115),'30364a')
        g.box((x,10.220,z+1.023),(.853,.026,2.060),'2a3042')
        g.box((x+.33,10.192,z+.965),(.035,.054,.21),'6c7080')
    g.box((-8.211,9.603,TOP/2),(.528,1.568,TOP),'22293e')
    g.box((-12.79,9.135,18.726),(9.83,2.603,.222),'373d51')


def _narrow_bay(g):
    g.group('西楼 · 后巷窄窗')
    # One vertical light per floor on the outside return, not two painted
    # windows at different scales. Deep reveals and a narrow metal sill.
    x0,x1 = -17.68,WEST+.012
    front=8.716
    g.box(((x0+x1)/2,9.575,TOP/2),(x1-x0,1.718,TOP),'617293')
    # The wall turns dark about one window-width to the left of the sash.
    split=-15.357
    g.box(((x0+split)/2,8.643,2.532),(split-x0-.036,.157,4.952),'37435d')
    g.box(((x0+split)/2,8.57,11.82),(split-x0-.012,.315,13.796),'202738')
    for i in range(7):
        g.box((split-.142-.367*i,8.383,6.476),(.076,.091,2.909),'2b3144')
    g.box((split-.634,8.389,8.982),(.214,.096,2.708),'504c57')
    g.box((split-.606,8.398,4.926),(1.214,.102,.067),'262a39')
    for x in (-15.754,-16.159):
        g.box((x,8.466,1.802),(.368,.212,.642),'434d65')
        g.box((x,8.352,1.827),(.298,.051,.478),'353e53')
    x=-14.863
    for j in range(FLOORS+1):
        z = BASE+j*PITCH
        g.face([(split,front-.008,z),(x1,front-.008,z),
                (x1,front-.008,z+.024),(split,front-.008,z+.024)],'4b5770')
        # The light-blue return has another, darker door at right angles
        # to this window. Its two edges are visible in the oblique B52 view.
        r=x1+.016
        g.face([(r,front,z),(r,10.31,z),(r,10.31,z+PITCH),(r,front,z+PITCH)],
               ['475b79','38506e','445b78','5a7292'],False)
        g.box((r+.017,9.509,z+1.065),(.061,.872,2.124),'2c354a')
        g.box((r+.049,9.509,z+1.024),(.027,.778,2.061),'29344b')
        h=z+1.163
        g.box((x,front-.026,h+.410),(.514,.096,.86),'2b3448')
        g.box((x,front-.077,h-.008),(.559,.142,.035),'545970')
        g.face([(x-.201,front-.086,h+.033),(x+.201,front-.086,h+.033),
                (x+.201,front-.086,h+.772),(x-.201,front-.086,h+.772)],
               ['52546c','4c5168','353c57','363e56'] if j else
               ['796675','786676','393d57','444457'],False)
        if j in (0,3):
            lamp=x+.096 if j else x
            w=.043 if j else .105
            c='b2a0a0' if j else 'fff3d3'
            g.face([(lamp-w,front-.097,h+.099),(lamp+w,front-.097,h+.099),
                    (lamp+w,front-.097,h+.099+1.45*w),
                    (lamp-w,front-.097,h+.099+1.45*w)],c,False)


def _services(g):
    # Recessed backlit slots in the flank behind the street lamps.
    for i,y in enumerate((10.827,12.696)):
        x=-6.956+.066*i
        g.box((x,y,1.955),(.107,.974,1.147),'343241')
        g.box((x+.057,y,1.953),(.043,.837,1.017),'6e5150')
        for j in range(4):
            c1,c2=('c5937a','604858') if j!=1 else ('e3ab8e','846365')
            g.face([(x+.087,y-.393+j*.201,1.501),(x+.087,y-.219+j*.201,1.501),
                    (x+.087,y-.219+j*.201,2.419),(x+.087,y-.393+j*.201,2.419)],
                   [c1,c1,c2,c2],False)
    # East-facing display cases with brackets behind the side faces.
    for j,z in enumerate((4.302,8.635,12.968)):
        g.box((-8.403,8.306,z+1.68),(.178,.993,3.426),'252734')
        g.panel([(-8.303,y,k) for y,k in ((7.851,z+.038),(8.782,z+.038),
                 (8.782,z+3.304),(7.851,z+3.304))],'sideB' if j%2==0 else 'sideA')
    for i in range(2):
        x=-8.25+i*.297
        h=.45+i*.258
        bend=9.67-i*.344
        outer=-7.506-i*.212
        for a,b in ((h,1.398),(2.008,3.265)):
            g.tube((x,7.697,a),(x,7.697,b),.028,'50586d')
        g.box((x,7.704,1.716),(.252,.221,.694),'3c4353')
        g.box((x,7.59,1.736),(.211,.039,.534),'4a5263')
        g.box((x,7.555,1.772),(.128,.041,.135),'434959')
        g.tube((x,7.528,1.77),(x,7.536,1.77),.047,'777f86',12)
        for z in (1.453,3.245):
            g.box((x,8.266,z),(.067,1.202,.054),'323b51')
        path=[(-9.485,8.84,h),(-9.485,7.783,h),(-9.355,7.653,h),
              (outer-.165,7.653,h),(outer,7.818,h),(outer,bend-.14,h),
              (outer,bend,h+.14),(outer,bend,4.125),(-8.002,bend,4.125)]
        for a,b in zip(path,path[1:]):
            g.tube(a,b,.072,'41495d',12)
        g.tube((-8.926,7.653,h),(-8.677,7.653,h),.091,'636878',12)
    g.box((-9.485,8.819,.408),(.232,.229,.638),'35394b')


def build(g):
    g.reset_frame((0,Y,0))
    g.group('西楼 · 安全梯与管线')
    _spine(g)
    for j in range(FLOORS+1):
        z=BASE+PITCH*j
        _landing(g,z,last=j==FLOORS)
        if j<FLOORS:
            _flight(g,z)
            _guard(g,LEFT,RIGHT,z,PITCH/2,cap=(j==0))
            _landing(g,z+PITCH/2,half=True)
            _flight(g,z+PITCH/2,returning=True)
    _services(g)
    _narrow_bay(g)
    g.reset_frame()
