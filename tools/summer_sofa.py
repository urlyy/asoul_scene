"""30 · Summer lounge, continuous curved upholstery and two satin scatter cushions.

Coordinates follow 00:15. 00:40 (both pillows), 10:40 (right end) and
12:10 (seat, left end) separate the folds from the foreground silhouettes.
"""
import numpy as np
from numpy import sin, cos, pi, exp, clip

PILLOWS = [(-.419, .476, .402), (1.074, .551, .344)]


def bell(x):
    return exp(-x*x)


def blend(x):
    t = clip(x, 0, 1)
    return t*t*(3-2*t)


def rear(x):
    return -.77-.05*x*x


def rest(x):
    return rear(x)-.450-.44*blend((x-1.72)/.83)


def submit(mesh, name, positions, faces, color, tex, uv):
    mesh(name, positions.reshape(-1, 3), faces, clip(color.reshape(-1, 3), 0, 255),
         tex, 3*uv.reshape(-1, 2))


def rings(mesh, name, p, c, uv, nx, nr, split=()):
    # All caps close with short strips across the spine: no long diagonal
    # across any of the contact or sunlight gradients.
    n = 2*(nx+nr)
    faces = []
    for i in range(len(p)-1):
        if i in split:
            continue
        for j in range(n):
            a = i*(n+1)+j
            faces.append((a, a+1, a+n+2, a+n+1))
    for i in (0, len(p)-1):
        start = i*(n+1)
        for j in range(nx+nr):
            a = start+(j-nr//2)%n
            b = start+(j-nr//2+1)%n
            d = start+(n-j-nr//2)%n
            e = start+(n-j-nr//2-1)%n
            f = list(dict.fromkeys((a, b, e, d)))
            faces.append(f if i else f[::-1])
    submit(mesh, name, p, faces, 1.035*c, 'linen', uv)


def seat(mesh, plinth):
    # Radii are measured from an undulating centre-line. The separate
    # plinth meets the seat inside a narrow compression groove.
    nx, nr = 154, 48
    def span(a, b, n):
        return np.linspace(a, b, n, endpoint=False)
    spine = np.r_[span(-1.83,1.83,nx), np.full(nr,1.83),
                  span(1.83,-1.83,nx), np.full(nr+1,-1.83)]
    theta = np.r_[np.full(nx,-pi/2),span(-pi/2,pi/2,nr),
                  np.full(nx,pi/2),np.linspace(pi/2,3*pi/2,nr+1)]
    f = -2.202-.24*sin(spine*pi/3.45)**2-.025*spine
    b = rear(spine)
    if plinth:
        profile = [
            (.025,-.002,85,72,76),(.544,-.002,90,77,80),
            (.568,.000,119,104,106),(.579,.006,136,120,120),
            (.585,.017,152,136,133),(.589,.035,167,151,146),
            (.590,.054,179,163,156),(.589,.076,190,174,167),
            (.585,.094,196,179,172),(.579,.105,191,174,166),
            (.570,.111,168,151,149),(.558,.114,130,116,114),
            (.537,.116,112,96,96),(.025,.116,110,95,95)]
    else:
        profile = [
            (.025,.108,97,84,82),(.538,.108,100,83,85),
            (.557,.111,115,99,100),(.569,.116,130,114,116),
            (.578,.127,144,128,126),(.585,.149,154,137,135),
            (.590,.187,159,144,140),(.595,.245,168,153,148),
            (.598,.313,176,160,155),(.598,.357,183,167,161),
            (.596,.405,187,171,166),(.593,.430,194,177,170),
            (.588,.447,199,182,175),(.584,.453,197,182,175),
            (.579,.456,157,139,134),(.582,.458,215,200,190),
            (.583,.461,225,211,199),(.582,.464,217,201,194),
            (.579,.466,167,151,147),(.579,.468,205,191,181),
            (.573,.479,214,200,189),(.560,.492,226,212,201),
            (.544,.505,232,219,207),(.520,.517,237,225,213),
            (.488,.529,240,230,219),(.453,.538,243,233,221)]
        for r in np.linspace(.422,.008,23):
            profile.append((r,.557-.019*(r/.453)**3,245,237,225))
    s = np.asarray(profile)
    r, z = s[:,0:1], s[:,1:2]
    x = .019+spine+r*cos(theta)
    y = (b+f)*.5 + (b-f)*.5*sin(theta)*r/.59
    z = np.broadcast_to(z, x.shape).copy()
    if plinth:
        # Front rests on the rug, rear on floorboards 18 mm lower.
        z -= .018*blend((y+1.56)/.041)*blend((.052-z)/.052)
    col = np.broadcast_to(s[:,None,2:], (*x.shape, 3)).copy()
    col += ((-1.8 + 1.8*cos(theta))[None,:,None])*[1,.65,.25]
    cold = blend((-x-1.87)/.57)
    col -= cold[...,None]*[21,12,2]
    # The window casts a warm patch across the right tip, with a
    # penumbra on the roughly vertical portion of the seat.
    sun = blend((x+z*.74+.2*(y+2)-1.56)/(.46+.27*(.6-z)))
    col += sun[...,None]*[73,43,35]
    # Retain a warm cast at the brightest point of the seat.
    peak = np.maximum(col[...,0:1]-247, 0)
    col -= peak*[.89,.63,.58]
    col -= (bell((x-1.85)/.042)*blend((z-.3)/.2))[...,None]*[6,6,5]
    near = rest(x)-y
    cushion = blend((z-.50)/.05)
    # Occlusion follows the footprint of the bolster. The left seat
    # extends beyond its shoulder and remains open to skylight.
    inset = blend((x+1.72)/.24)*blend((2.46-x)/.23)
    shadow = bell((near+.02)/.183)*inset*cushion
    shadow += bell((near+.15)/.24)*bell((x-2.29)/.106)*cushion
    col -= shadow[...,None]*[74,70,60]
    for cx, w, h in PILLOWS:
        q = (x-cx)/(w*.526)
        shadow = (bell(q**2)*bell((near-.153)/.162)*cushion)
        col -= shadow[...,None]*[95,91,80]
        # Concentrate occlusion underneath the flattened hem, over
        # and above the broader soft shadow of the filled cushion.
        contact = bell(q**6)*bell((near-.180)/.036)*cushion
        col -= contact[...,None]*[54,51,46]
        z -= .008*shadow
    p = np.stack((x,y,z),axis=-1)
    # Physical grain on both the panel and the apron. UV direction
    # on the latter follows the perimeter, including its rounded ends.
    lip = 8 if plinth else 19
    p = np.insert(p,lip,p[lip],axis=0)
    col = np.insert(col,lip,col[lip],axis=0)
    uv = p[:,:,:2].copy()
    curve = np.linalg.norm(np.diff(p,axis=0),axis=2)
    length = np.linalg.norm(np.diff(p[lip],axis=0),axis=1)
    uv[:lip+1,:,0] = np.r_[0,np.cumsum(length)]
    uv[lip,:,1] = 0
    uv[:lip,:,1] = -np.cumsum(curve[:lip][::-1],axis=0)[::-1]
    rings(mesh, 'Low upholstered plinth' if plinth else 'Curved settee', p,col,uv,nx,nr,(lip,))

def back(mesh):
    # Sections run from the rear face over the crown to the front.
    # A narrow rolled welt follows the rounded shoulders.
    nx, nr = 152, 44
    pathx = np.linspace(-1.292,2.074,nx,endpoint=False)
    sx = np.r_[pathx,np.full(nr,2.074),.782+(-pathx),np.full(nr+1,-1.292)]
    a = np.r_[np.full(nx,-pi/2), np.linspace(-pi/2,pi/2,nr,endpoint=False),
              np.full(nx,pi/2), np.linspace(pi/2,3*pi/2,nr+1)]
    profile = [(.006,.394),(.173,.387),(.219,.373),(.25,.350),(.268,.323),
               (.281,.284),(.287,.24),(.29,.198),(.29,.153),(.287,.116),
               (.281,.085),(.276,.067),(.273,.061),(.275,.059),(.275,.055),
               (.271,.053),(.269,.051),(.260,.037),(.244,.024),(.220,.014),
               (.195,.008),(.166,.004),(.138,.002),(.11,.0005),(.088,0),
               (.066,0),(.044,0),(.022,0),(.006,0)]
    rad, dep = np.array(profile).T[:,:,None]
    # Leave a wide foot seated within the upholstery. Only the top
    # shoulders turn over into the end panels.
    horizontal = np.where(abs(cos(a))<1.e-7, 0., cos(a))
    foot = np.sign(horizontal)*abs(horizontal)**.36
    x = sx+rad*np.where(sin(a)<0, foot, horizontal)+.024*blend((sx-1.8)/.3)
    z = .797+rad*np.where(sin(a)<0,-abs(sin(a))**.51,sin(a)) - .017*blend((-x-.88)/.62)+.006*blend((x-.1)/1.25)
    z -= (.031+.039*blend((x-1.93)/.43))*blend((.72-z)/.176)
    y = rest(x)+dep+.048*(z-.75)
    sun = blend((x+.57*z-2.325)/.45)
    level = np.asarray([.51,.54,.57,.61,.67,.71,.77,.81,.86,.9,.94,.98,1.03,1.06,1.086])
    tone = np.interp(z, level, [78,90,114,133,149,158,166,173,180,186,193,203,214,224,237])
    tone -= blend(dep/.35)*18
    tone -= 31*bell((z-.535)/.069)
    c = tone[...,None]+[18,4,-4]
    c += sun[...,None]*[53,30,21]
    # Delicate vertical joint between the long and short bolster panels.
    c -= bell((x-.62)/.011)[...,None]*[9,9,8]
    c += bell((x-.643)/.013)[...,None]*[4,4,4]
    c -= blend((-x-1.18)/.46)[...,None]*[20,12,1]
    c -= (bell((dep-.061)/.0018)+bell((dep-.051)/.0016))[...,None]*[50,43,41]
    c += bell((dep-.056)/.002)[...,None]*[7,7,7]
    for cx,w,h in PILLOWS:
        sh = bell(((x-cx)/(.561*w))**2)*bell(((z-.541-h*.4)/(.58*h))**2)
        c -= (sh*bell(dep/.17))[...,None]*[58,55,44]
    p = np.stack((x,y,z),axis=-1)
    # Keep the back panel in its own chart, with a third strip for
    # the deep rounded sides. Split at the welt to avoid UV pinching.
    first, last = 3, 14
    p = np.insert(p,[first,last],p[[first,last]],axis=0)
    c = np.insert(c,[first,last],c[[first,last]],axis=0)
    uv = p[:,:,(0,2)].copy()
    band = p[first+1:last+2]
    length = np.linalg.norm(np.diff(band[-1],axis=0),axis=1)
    uv[first+1:last+2,:,0] = np.r_[0,np.cumsum(length)]
    uv[first+1,:,1] = 0
    uv[first+2:last+2,:,1] = np.cumsum(np.linalg.norm(np.diff(band,axis=0),axis=2),axis=0)
    rings(mesh,'Swept bolster',p,c,uv,nx,nr,(first,last+1))

def pillow(mesh, idx, cx, width, height):
    # Two separate satin panels taper to a narrow sewn edge. Side tucks
    # run inwards from the welt and soften towards the inflated centre.
    n = 112
    a = sin(np.linspace(-pi/2,pi/2,n+1))
    u,v = np.meshgrid(a,a)
    U,V = 1-u*u, 1-v*v
    # Ease the last centimetre of each sewn corner into a round tip.
    # Use the original panel coordinates for the stuffing so it dies
    # out exactly at the welt, even where the pattern curves inwards.
    ru,rv = .020/width,.020/height
    su,sv = clip(1-(1-abs(u))/ru,0,1),clip(1-(1-abs(v))/rv,0,1)
    arc_u = u-np.sign(u)*ru*su*(1-np.sqrt(1-.5*sv*sv))
    arc_v = v-np.sign(v)*rv*sv*(1-np.sqrt(1-.5*su*su))
    x = cx+.5*width*arc_u*(1-.076*(1-arc_v**2)-.035*arc_v)+.002*sin(arc_v*3.1+idx)
    t = (v+1)*.5
    z = .553+height*(arc_v+1)*.5-.012*t**4*U+.003*t*u*(1-idx*2)-.008*(1-t)**5
    y = rest(cx)+(x-cx)*(-.10*cx)-.117+.09*(t-.47)
    seam = .007+.006*V
    puff = .103*np.maximum(0,U*V)**.54
    base = np.zeros_like(puff)
    # A few diagonal pinches in the satin. Leave the outline, piping
    # and their tangents uninterrupted, including in profile.
    for side,level,slope,length,depth in [
        (1,-.86,.51,.28,.0031), (1,-.61,.19,.18,.0016),
        (1,.75,-.43,.16,.0011), (-1,-.79,.38,.22,.0026),
        (-1,.86,-.58,.21,.0015)]:
        d = 1-u*side
        band = (v-level-slope*d-.04*idx*side)/(.053+.07*d)
        base += depth*bell(d/length)*(.68*bell(band-1.18)-bell(band))
    base *= blend((1-abs(u))/.095)*blend((1-abs(v))/.10)
    edge = np.arange((n+1)**2).reshape(n+1,n+1)
    ids = edge[:-1,:-1].ravel()
    loop = np.r_[edge[0,:-1], edge[:-1,-1],edge[-1,:0:-1],edge[:0:-1,0]]
    faces = np.stack((ids,ids+1,ids+n+2,ids+n+1),axis=1)
    rim = []
    for side in (-1,1):
        p = np.stack((x, y+side*(seam+puff+base),z),axis=-1)
        # Tangents of the actual draped panels for the side sheen.
        dz,dx = np.gradient(p,axis=(0,1))
        normal = -side*np.cross(dx,dz)
        normal /= np.maximum(1e-10,np.linalg.norm(normal,axis=2,keepdims=True))
        xn,yn,zn = normal.transpose(2,0,1)
        # Fabric albedo shifts from muted plum at the lower fold
        # towards pale lilac under the broadcast screen. Use the panel
        # normals for the silk highlights and the creases near the welt.
        # Anchor the diffuse lobe at the centre-line samples from 09:22.5
        # and 35:25. The blue upper edge and warm window are separate fills.
        rise = [0,.045,.09,.14,.24,.4,.6,.79,.94,1]
        plum = [[76,61,77],[92,70,92],[100,79,101],[125,104,138],
                [163,143,181],[196,176,207],[208,191,217],
                [216,199,224],[210,208,234],[203,204,228]]
        c = np.stack([np.interp(t,rise,ch) for ch in np.transpose(plum)],axis=-1)
        c -= idx*np.array([5,5,5])
        hem = bell((t-.14)/.15)*u**2
        c += hem[...,None]*[55,48,57]
        c -= (blend((-u-.16)/.84)*blend(t/.31))[...,None]*[31,30,18]
        window = blend((u+.17)/1.12)*blend(t/.28)*(1-.72*blend((t-.74)/.26))
        c += window[...,None]*[27,21,2]
        c += (bell((xn-.49)/.23)*bell((zn+.08)/.65)*blend(u/.7))[...,None]*[14,16,7]
        c += (bell((xn+.58)/.24)*bell((zn-.1)/.71))[...,None]*[-4,10,19]
        c += (bell((t-.962)/.05)*(1-u**4))[...,None]*[1,5,4]
        # Directional glints on the puckered seams; keep the belly soft.
        c += ((zn-.39*v)*(.46+.78*abs(u)**3))[...,None]*[25,24,24]
        c += (bell((xn-.52)/.21)*bell((zn-.24)/.28)*u**4)[...,None]*[14,16,11]
        c -= (bell((t-.014)/.031)*(1-u**6))[...,None]*[14,11,10]
        c = np.minimum(c,[251,237,246])
        if side>0:
            c *= 1-.28*blend((p[:,:,1]-rest(x)+.11)/.12)[...,None]
        uv = np.stack((x,z),axis=-1)
        label = 'Iris satin %s '%(idx+1)
        submit(mesh,label+('face' if side<0 else 'back'),p,
               (faces if side<0 else faces[:,::-1]).tolist(),c,'satin',uv)
        rim.append((p.reshape(-1,3)[loop], c.reshape(-1,3)[loop]))
    f,b = rim
    # Single soft welt, without pairs of subpixel light/dark grooves.
    radial = (f[0]+b[0])*.5-[cx,rest(cx),.553+height*.5]
    radial[:,1] = 0
    radial /= np.linalg.norm(radial,axis=1,keepdims=True)
    layers,colors = [],[]
    for g, dr, light in [(0,0,1),(.16,.001,.97),(.32,.0017,.91),
                         (.43,.0027,.96),(.50,.003,1),(.57,.0027,.96),
                         (.68,.0017,.91),(.84,.001,.97),(1,0,1)]:
        layers.append(f[0]*(1-g)+b[0]*g+radial*dr)
        colors.append((f[1]*(1-g)+b[1]*g)*light)
    p = np.stack(layers)
    i = np.arange(len(loop))
    ids = i[None,:]+np.arange(len(layers)-1)[:,None]*len(loop)
    j = ids-i+(i+1)%len(loop)
    side_faces = np.stack((ids,ids+len(loop),j+len(loop),j),axis=2)
    submit(mesh,label+'piping',p,side_faces.reshape(-1,4).tolist(),
           np.stack(colors),'satin',np.stack((p[:,:,0]+p[:,:,2],p[:,:,1]),axis=-1))


def build(mesh):
    seat(mesh, True)
    seat(mesh, False)
    back(mesh)
    for k, args in enumerate(PILLOWS):
        pillow(mesh, k, *args)
