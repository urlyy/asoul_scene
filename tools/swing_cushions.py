"""Soft furnishings on scene 28's slatted seat. Dimensions in metres."""
import numpy as np

PANEL = 96
FABRIC = 'percale'
SEAT = .630


def generate(temp):
    """Per-weave colour variation. The millimetre yarns filter out at a distance."""
    import cv2

    rnd = np.random.default_rng(2809)
    n = 1024
    y, x = np.mgrid[:n, :n].astype('f')
    # Vary the diameter and pitch of individual threads. The low contrast
    # cross-weave stays legible close to the seat and filters at distance.
    def noise(height,width):
        return cv2.resize(rnd.standard_normal((height,width),dtype='f'),(n,n),interpolation=cv2.INTER_CUBIC)
    warp = 2*np.pi*(x+.40*noise(12,71)+.18*noise(106,145))/4.38
    weft = 2*np.pi*(y+.35*noise(66,14)+.14*noise(172,93))/3.89
    grain = np.cos(warp*.5)*np.cos(weft*.5)*7.2
    grain += (3.6+noise(12,161))*np.cos(warp)+(3.5+noise(181,18))*np.cos(weft)
    grain += 2.1*noise(48,367)+1.9*noise(327,62)+1.7*noise(n,n)
    grain += 1.58*noise(106,112)+.56*noise(28,19)
    # The weave is barely visible in direct sun. Preserve its pitch and
    # irregularity without turning the white panel grey at normal distance.
    cloth = np.clip(.375*grain+253.5, 0, 255).astype('uint8')
    cv2.imencode('.jpg', cloth, [cv2.IMWRITE_JPEG_QUALITY, 93])[1].tofile(temp/(FABRIC+'.jpg'))


def _bell(t):
    return np.exp(-np.square(t))


def _tucks(u, v, left):
    # Local compression at the right-hand corners. The creases get shallower
    # and broader as the taut middle of the front panel takes over.
    from_edge = 1-u
    def fold(height, slope, width, run, amount):
        d = (v-height+slope*from_edge-1.20*from_edge**2)/(width+.018*from_edge)
        amplitude = _bell((from_edge/run)**1.5)*amount
        return amplitude*(_bell(d)-.42*_bell(d+1.42)), amplitude*_bell((d+.43)*.74)
    if left:
        ridge, shade = fold(.939, 1.15, .055, .195, 1.13)
        for crease in ((.581, 1.20, .082, .115, 1.11), (.307, 1.59, .035, .08, .82),
                       (.16, 1.6, .038, .083, .42)):
            dr, ds = fold(*crease)
            ridge += dr
            shade += ds
    else:
        # The other pillow is pulled tight at its upper tip. A narrow
        # valley bends down from the seam, dying out halfway down the face.
        t = np.clip((.854-v)/.309,0.,1.)
        d = (from_edge-.118*t*(.86+.14*t))/(.010+.018*(1-t))
        strength = _bell(((v-.721)/.172)**2)
        ridge = .58*strength*(_bell(d)-.28*_bell(d-1.55))
        shade = strength*(.67*_bell(d)+.37*_bell((d+1.1)/2.25))
        # The small triangular return catches less sky than the raised lip.
        shade += .60*_bell((v-.679-.71*from_edge)/.068)*_bell(from_edge/.057)
        dr, ds = fold(.252, .89, .035, .065, .86)
        ridge += dr
        shade += ds
    ridge -= .36*_bell(u/.117)*_bell((v-.635+u*.72)/.054)
    ridge += .28*_bell(u/.092)*_bell((v-.435-u*.86)/.058)
    return ridge, shade


def _split(x,level):
    return .08+.346*level-x-.072*_bell((x-.1)/.114)*level**4


def _backrest(z):
    # Follow the upper front edges of the staggered slats, leaving 1.4 mm
    # for the curve of the fabric between the sampled rows of the mesh.
    return .2425+(.014/.091)*(z-.68)


def _left_hem(u,v):
    # Ease the two ends of the sewn edge out into points. The same path
    # is used on both faces so it doesn't pinch the filling flat.
    hem = -.011*np.exp(-(1-v)/.045) - .010*np.exp(-v/.040)
    hem += .007*_bell((v-.874)/.127) - .004*_bell((v-.648)/.101)
    hem += .010*_bell((v-.407)/.105) - .009*_bell((v-.214)/.066)
    hem += .0032*_bell((v-.176)/.022) - .0016*_bell((v-.143)/.021)
    hem -= .005*_bell((v-.110)/.060)
    return hem*np.clip(1-u/.204,0,1)**3


def _right_hem(u,v):
    # Draw the edge in beneath the upper point, then let the filling
    # spread out again below the short pinch near the seat.
    upper = .038*np.exp(-(1-v)/.126)+.006*_bell((v-.85)/.075)
    lower = .013*np.exp(-v/.052)-.019*_bell((v-.165)/.17)
    hem = upper+lower-.006-.009*_bell((v-.743)/.09)
    hem -= .006*_bell((v-.415)/.182)+.014*_bell((v-.104)/.075)
    return hem*_bell((1-u)/.158)


def _fit(x,y,z,left):
    split = _split(x,(z-SEAT)/.48)
    y = np.minimum(y,split-.002) if left else np.maximum(y,split+.002)
    return np.minimum(y,_backrest(z))


def _panel(left, front):
    # Coordinates run from the lower left corner to the upper right; the
    # nearer cushion leans against the other rather than sharing its angle.
    v, u = np.mgrid[0:1:complex(PANEL+1), 0:1:complex(PANEL+1)]
    inset = 4*v*(1-v)
    crown = 4*u*(1-u)
    ridge, shade = _tucks(u, v, left)
    if left:
        x = -.39+.586*u+.107*v-.026*u*v
        y = .035-.17*u+(.214+.054*u)*v
        x -= .015*_bell((1-u)/.21)*(_bell((v-.32)/.22)+.56*_bell((v-.7)/.3))
        y += .046*_bell((1-u)/.101)*_bell((v-.516)/.44)
        height = .497-.044*u
    else:
        x = .035+.671*u+.081*v-.131*u*v
        y = .045+.045*u+(.218-.059*u)*v
        height = .482+.007*u
    corner = _bell(v/.175)
    x += .042*inset*(1-2*u)
    x -= corner*((.024 if left else .007)*_bell((1-u)/.091)-.009*_bell(u/.076))
    if left:
        x += .004*(_bell((v-.156)/.071)-.52*_bell((v-.203)/.033))*_bell((1-u)/.12)
        # The lower corners splay along the seat. The seam draws in just
        # above the tips while retaining the full width of the side panel.
        x += (.009*_bell((v-.16)/.122)-.017*_bell(v/.095))*_bell(u/.107)
        x += (.019*_bell(v/.089)-.005*_bell((v-.18)/.115))*_bell((1-u)/.125)
        x += .016*_bell((1-v)/.114)*(_bell((1-u)/.095)-_bell(u/.105))
        x -= .008*_bell(u/.112)*_bell((v-.57)/.38)
    x += (.009*_bell((v-.214)/.164)-.006*_bell((v-.45)/.098))*_bell(u/.106)
    y += .016*corner*(_bell((u-.962)/.031)-.72*_bell((u-.073)/.031))
    y -= .014*inset*_bell((u-.843)/.096)
    x -= .007*ridge*inset
    x += .008*_bell((v-1)/.077)*(_bell(u/.038)-_bell((1-u)/.043))
    z = SEAT+.00035+v*height-.039*crown*v**4
    z += .0064*corner*(_bell((u-.08)/.096)+.71*_bell((u-.869)/.059))
    z += .004*inset*(np.sin(8*u+v*5) + .52*np.sin(18*u+v*3))
    # The two sewn faces end on either side of a stuffed gusset.
    # Round off the corners and reserve room below for its flattened sole.
    ease = _bell((u-.5)/.45)
    gather = np.exp(-11*(np.minimum(u,1-u)+np.minimum(v,1-v)))
    x -= .011*(2*u-1)*gather
    z -= .010*v*gather + .011*v**9
    z += .013*(1-v)**6
    if left:
        x += _left_hem(u,v)
        z += .013*np.exp(-(u+1-v)/.053) - .0125*np.exp(-(u+v)/.053)
    else:
        x += _right_hem(u,v)
        # Settle the outer end farther forward. Keep a little air under
        # the one small gather where the underside turns over the slat.
        y -= .082*_bell(v/.266)*_bell((1-u)/.49)
        y -= .022*_bell(v/.18)*_bell((u-.933)/.112)
        y -= .012*_bell(v/.194)*_bell((u-.602)/.224)
        z += .018*np.exp(-(2-u-v)/.083) - .012*np.exp(-(1-u+v)/.051)
        z += .0045*_bell((u-.55)/.035)*_bell(v/.091)
        z -= .005*_bell((u-.87)/.095)*_bell(v/.08)
        z -= .0036*_bell((u-.95)/.035)*_bell(v/.06)*(1-np.exp(-(1-u)/.018))
        z += (.006*_bell((u-.537)/.107)-.009*_bell((u-.665)/.044))*_bell((1-v)/.097)
    level = (z-SEAT)/.48
    back = _backrest(z)
    limit = _split(x,level)
    if left:
        y = np.minimum(y,limit-.049)
    else:
        y = np.maximum(y,limit+.041)
    y = np.minimum(y,back-.036)
    # A compressed fill spreads towards the seat and sits off-centre.
    # Keep the seam on its original path while increasing the visible camber.
    half = .024+.008*ease+.003*inset
    loft = (inset*crown)**.51
    peak = .43 if left else .58
    lower = _bell((v-.29)/.33)*_bell((u-peak)/.39)
    fullness = (.177 if left else .18)+.022*lower
    fullness += .009*_bell((u-peak+.09)/.23)*_bell((v-.57)/.29)
    # Shallow diagonal gathers run into the seam where the fabric is in
    # tension. Vary both their widths and their reach across the panel.
    stretch = np.zeros_like(u)
    for x0,z0,dx,dz,length,width,strength in (
        (.018,.03,.65,.76,.132,.014,.010),
        (.037,.004,.93,.37,.16,.019,.007),
        (.007,.895,.86,-.51,.156,.021,.008),
        (.16,.981,.64,-.77,.102,.018,.006),
        (.864,.99,-.61,-.79,.113,.017,.008),
        (.957,.009,-.38,.92,.139,.012,.012),
        (.997,.041,-.78,.62,.133,.022,.011),
        (.008,.46,.88,.46,.109,.027,.005)):
        if not left:
            z0 += .016
            dx += .08
        t = (u-x0)*dx+(v-z0)*dz
        cross = ((u-x0)*dz-(v-z0)*dx+.52*t*t)/(width+.066*abs(t))
        stretch += strength*_bell(t/length)*(_bell(cross)-.46*_bell(cross-1.44))
    fullness -= .041*ridge
    # Local puckers radiating from the hem and a gentle settling crease.
    if left:
        stretch += .003*_bell((v-.022-.43*u)/.017)*_bell((u-.107)/.062)
        stretch += .006*_bell((v-.211+.64*(u-.713))/.028)*_bell((u-.88)/.072)
        stretch -= .0044*_bell((v-.175+.91*(u-.835))/.021)*_bell((u-.918)/.065)
    else:
        stretch += .0023*_bell((v-.139+.36*(u-.721))/.026)*_bell((u-.864)/.078)
    stretch += .005*_bell((u-.108+v*.19)/.019)*_bell((v-.13)/.154)
    stretch += (.01 if left else .005)*_bell((u-.924-v*.20)/.018)*_bell((v-.115)/.17)
    depth = half+loft*(fullness-half)-np.sqrt(loft)*stretch
    if not front:
        depth = -(half+loft*(.144-.013*ridge-half))
    if left:
        x -= depth*(.16+.15*loft)
        if front:
            # The lower left corner twists out along the seat.
            x -= .006*_bell((u+v)/.054)
    y -= depth
    split = _split(x,level)
    y = _fit(x,y,z,left)
    p = np.stack((x,y,z),axis=2)
    return p, (u,v,shade,loft,split,back)


def _soften(a, count=1):
    for _ in range(count):
        padded = np.pad(a, ((1,1),(1,1)), mode='edge')
        a = .36*a+.16*(padded[1:-1,:-2]+padded[1:-1,2:]+padded[:-2,1:-1]+padded[2:,1:-1])
    return a


def _normals(p):
    dv,du = np.gradient(p,axis=(0,1))
    n = np.cross(du,dv)
    return n/np.maximum(np.linalg.norm(n,axis=2,keepdims=True),1e-9)


def _neighbour(other,points):
    # Project a soft shadow from the actual neighbouring fabric, including
    # both panels and the gusset. Distances are in object space.
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    a,b = other
    ids = np.arange(a.shape[0]*a.shape[1]).reshape(a.shape[:2])
    quads = np.stack([ids[:-1,:-1],ids[:-1,1:],ids[1:,1:],ids[1:,:-1]],-1).reshape(-1,4)
    edge = np.r_[ids[0,:-1], ids[:-1,-1], ids[-1,:0:-1], ids[:0:-1,0]]
    next_id = np.roll(edge,-1)
    wall = np.stack((edge,next_id,next_id+ids.size,edge+ids.size),axis=-1)
    bvh = BVHTree.FromPolygons(np.vstack([a,b]).reshape(-1,3),np.vstack([quads,quads+ids.size,wall]).tolist())
    sun = Vector((-.43,-.79,.52)).normalized()
    rays = [(sun+.46*Vector((np.cos(t),0.,np.sin(t)))).normalized()
            for t in np.arange(12)*np.pi/6]
    shade = np.zeros(points.shape[:2])
    for j,i in zip(*np.nonzero((points[...,0]>-.06)&(points[...,0]<.54))):
        source = Vector(points[j,i])
        distance = bvh.find_nearest(source,.31)[3]
        if distance is None:
            continue
        shade[j,i] = .88*np.exp(-distance/.038)+.19*np.exp(-distance/.105)
        if distance < .24:
            shade[j,i] += .53*sum(bvh.ray_cast(source,r,.40)[3] is not None for r in rays)/len(rays)
    return _soften(shade,5)


def _light(p,params,left,front,other):
    u,v,crease,loft,split,back = params
    y,z = p[...,1],p[...,2]
    n = _normals(p)
    h = (z-SEAT)/.48
    if not front:
        c = np.array([226.,244.,226.])*(.82+.16*v-.16*_bell((y-back)/.045))[...,None]
        c -= (crease*.55+.25*_bell((1-u)/.086)+.18*_bell((y-split)/.05))[...,None]*[110,66,84]
        return np.clip(c,0,255)

    # Broad diffuse response of white cloth in sun, with pale leaf-green
    # half-tones and a warmer, darker reflected colour on the underside.
    # Use the smoothed normal for the large-scale roll of the stuffing.
    roll = _soften(n[...,2],6)
    side = _soften(n[...,0],3)
    key = _soften(n@[-.153,-.548,.822],3)
    # Incident sky light is screened by the seat near the hem. The lowest
    # point of each bulge rolls over slightly to one side of its support.
    if left:
        pressure = .023*_bell((u-.422)/.203)-.009
    else:
        pressure = .018+.019*_bell((u-.34)/.159)
    exposure = h+.038*roll+.018*key-pressure*_bell(h/.34)
    exposure += .042*abs(2*u-1)**3*_bell(h/.19)
    stops = [-.07,0.,.05,.095,.137,.176,.227,.287,.41,.56,.72,1.]
    rgb = [(63,74,38),(101,125,86),(130,161,126),(145,178,146),
           (167,199,173),(204,227,206),(226,240,225),(238,247,235),
           (245,253,242),(249,255,247),(255,255,255),(255,255,255)]
    c = np.stack([np.interp(exposure,stops,col) for col in zip(*rgb)],axis=2)
    # A broad lobe of skylight rounds the shoulders and softens the change
    # from the sunlit pillow face into the shadow of the side panels.
    facing = _soften(-n[...,1],3)
    diffuse = np.clip(.66*key+.34*facing,0.,1.)
    transport = (1.-diffuse)**1.45
    c -= (transport*np.clip(h/.34,0.,1.))[...,None]*[42,26,34]
    # Light is reflected back into the soft front of the fabric. The lower
    # seam is shaded under the cushion where it meets the slats.
    c += (loft*4.5*_bell((v-.39)/.32))[...,None]*[1.,.65,.80]
    c -= (_bell(h/.042)*(1.1-loft))[...,None]*[13,14,17]
    c += (_bell((v-.85)/.23)*np.maximum(roll,0.)*8.)[...,None]
    seat_bounce = _bell((h-.155)/.128)*loft
    if left:
        seat_bounce *= 1.-1.75*_bell((u-.362)/.205)
    else:
        seat_bounce *= -.61
    c += seat_bounce[...,None]*[8,6,9]
    # At the hem the fabric is tucked under. Pick up the local change in
    # direction on the raised lips of folds and darken their returns.
    curl = _soften(key-_soften(key,18),1)
    c += curl[...,None]*[30,21,26]
    shoulder = _bell(u/(.06 if left else .14))+.77*_bell((1-u)/.12)
    c -= (shoulder*(1.-facing)*_bell((v-.55)/.47))[...,None]*[31,18,26]
    if left:
        # Short indents interrupt the skylight on the outward roll.
        rim = _bell(u/.083)*np.clip((h-.08)/.16,0.,1.)
        bounce = np.array([248.,253.,245.])
        c += rim[...,None]*.68*np.maximum(bounce-c,0.)
        dents = .8*_bell(u/.021)*_bell((v-.700+u*.79)/.048)
        dents += 1.04*_bell(u/.016)*_bell((v-.536+u*.65)/.042)
        dents += .67*_bell(u/.017)*_bell((v-.18+u*.45)/.029)
        c -= dents[...,None]*[55,35,44]
        c -= (_bell(u/.019)*_bell((v-.625)/.345))[...,None]*[22,13,18]
    else:
        c -= (_bell(u/.064)*(_bell((v-.665)/.082)+.78*_bell((v-.50)/.068)))[...,None]*[40,23,32]
        # Softer bounced light under the exposed right cushion. The
        # narrow contact shadow itself is cast onto the wooden slats.
        c -= (_bell((h-.54)/.39)*np.clip(u/.48,0,1))[...,None]*[7,4,6]
        base = np.array([168.,197.,175.])
        bounce = (1-np.clip((h-.068)/.093,0,1))**.8
        c += bounce[...,None]*np.maximum(base-c,0.)
        c += (_bell((h-.123)/.096)*loft)[...,None]*[-2,-3,5]
        c -= _bell(h/.035)[...,None]*[11,10,14]
    # Leave the convex bridge between successive tucks in daylight. A
    # trough and cast shadow share the same skylight, so they cannot
    # subtract it twice where the two cushions meet.
    occluded = _neighbour(other,p) * (.32 if left else .57)
    if not left:
        occluded *= 1-.81*_bell((v-.90)/.22)
    tucks = _soften(crease,2) * (.85+.28*np.clip(1.1-key,0.,1.))
    if not left:
        tucks *= .97
    edge = np.maximum(side,0.)**2*_bell((v-.5)/.46)
    shade = np.maximum(tucks,.41*edge)
    shade += np.maximum(occluded-.65*shade,0.)
    shade = np.clip(shade,0.,1.)*np.clip(h*12.,0.,1.)
    shade_colour = np.array([131.,170.,147.] if left else [136.,170.,161.])
    c += shade[...,None]*(np.minimum(c,shade_colour)-c)
    if left:
        # A fold catches diffuse light along its length, with no specular
        # hot spot between the two diagonal shadows.
        lip = _bell((v-.715+.71*(1-u))/.077)*_bell((1-u)/.20)
        c += lip[...,None]*([229.,241.,229.]-c)*.42
        # The pinched corner lifts off the seat and reveals small folds.
        toe = _bell((u-.94)/.115)*_bell(v/.17)
        gather = .51*_bell((u-.963-.082*v)/.023)+.33*_bell((u-.864+.132*v)/.024)
        c += (toe*(1-gather))[...,None]*[55,42,64]
        c -= (_bell((u-.972)/.042)*_bell((v-.169)/.121))[...,None]*[19,11,16]
        # Reflected light wraps around each raised tip, tapering the
        # shade under the stuffing before it reaches the side seam.
        tips = _bell(u/.072)+.56*_bell((1-u)/.082)
        lift = tips*_bell((h-.131)/.092)
        c += lift[...,None]*np.maximum(np.array([235.,247.,233.])-c,0.)*.68
    else:
        # A little reflected light separates the foot of the long fold
        # from the smaller return running back out to the side seam.
        lip = _bell((v-.588-.67*(1-u))/.032)*_bell((u-.961)/.036)
        c += lip[...,None]*[19,13,15]
        tip = _bell((1-u)/.079)*_bell((h-.12)/.098)
        c += tip[...,None]*np.maximum(np.array([232.,245.,231.])-c,0.)*.71
    c -= (_bell(h/.106)*(1.-.59*_bell(u/.04)))[...,None]*[9,10,11]
    return np.clip(c,0,255)


def build(grid,rng):
    pair = {left:[_panel(left,front) for front in (True,False)] for left in (True,False)}
    for left in (True,False):
        label = 'Mint left' if left else 'Mint right'
        (front, fp),(rear, rp) = pair[left]
        other = [part[0] for part in pair[not left]]
        lit = _light(front,fp,left,True,other)
        fill = _light(rear,rp,left,False,other)
        for face, points, colours in [('face', front, lit), ('reverse', rear, fill)]:
            def panel(u,v):
                ij = round(v*PANEL),round(u*PANEL)
                return points[ij],colours[ij],(u,v)
            grid(label+' '+face,PANEL,PANEL,panel,FABRIC)

        # A rolled side panel continues past both faces. Its middle ridge
        # is the fabric-covered cord; the two narrow troughs are stitch lines.
        def boundary(a):
            return np.concatenate([a[0,:-1],a[:-1,-1],a[-1,:0:-1],a[:0:-1,0]])
        a,b = boundary(front),boundary(rear)
        ca,cb = boundary(lit),boundary(fill)
        middle = (a+b)*.5
        tangent = np.roll(middle,-2,axis=0)-np.roll(middle,2,axis=0)
        outward = np.cross(tangent,[0,-1,0])
        outward /= np.linalg.norm(outward,axis=1,keepdims=True)
        # Smaller piping radius around the two sharp turns on the left.
        # Keep the separation of the front and back seams unchanged.
        along = np.arange(len(a))/PANEL
        if left:
            corner = np.minimum(np.abs(along-3),np.minimum(along,4-along))
        else:
            corner = np.minimum(np.abs(along-1),np.abs(along-2))
        turn = 1-.83*np.exp(-corner/.048)
        def gusset(u,v):
            i = round(u*len(a))%len(a)
            roll = np.sin(np.pi*v)
            cord = _bell((v-.5)/.068)
            stitches = _bell((abs(v-.5)-.091)/.049)
            edge = (.012*roll+.0021*cord-.0006*stitches)*turn[i]
            p = (1-v)*a[i]+v*b[i]+edge*outward[i]
            if left:
                # Carry the cord through the tip, rounding the turn in depth.
                p[0] -= .005*roll*_bell(corner[i]/.052)
                toe = roll*_bell(min(along[i],4-along[i])/.037)
                p[0] -= .008*toe
                p[2] -= .002*toe
            else:
                p[0] += .007*roll*_bell(corner[i]/.049)
                p[2] -= .002*roll*_bell((along[i]-1)/.036)
            p[2] = max(SEAT+.00035,p[2])
            p[1] = _fit(*p,left)
            tint = (1-v)*ca[i]+v*cb[i]
            light = roll*(.082*outward[i,2]-.087-.02*outward[i,0])
            if left:
                # The return of the seam faces the slats. Shade the piping
                # most strongly where the roll passes alongside a board.
                level = (p[2]-SEAT)/.48
                side = max(0.,-outward[i,0])
                shade = .095+.156*_bell((level-.69)/.38)
                shade += .095*_bell((level-.19)/.035)
                light -= roll*side*shade
            return p,tint*(1+light+.012*cord-.025*stitches),(4*u,v*.122)
        grid(label+' gusset',4*PANEL,18,gusset,FABRIC)
