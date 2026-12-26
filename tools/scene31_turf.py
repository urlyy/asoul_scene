"""Scene 31. Continuous woodland floor, turf and canopy shadows in metres."""
from functools import lru_cache

import cv2
import numpy as np

import scene31_mesh as m
import scene31_light as light

COVER = '31 Ground cover'
PERIOD = 18.
# The road painting has a two metre guard band outside this rectangle.
LEFT, RIGHT, FRONT, BACK = -30, 30, -3, 88


@lru_cache(maxsize=1)
def material():
    """Seamless matted grass with small, tapered leaf clusters."""
    rng = np.random.default_rng(31481)
    n = 2048

    def patch(k):
        noise = rng.standard_normal((k,k),dtype='f')
        t = (np.arange(n,dtype='f')+.5)*(k/n)
        u,v = np.meshgrid(t,t)
        return cv2.remap(noise,u,v,cv2.INTER_CUBIC,borderMode=cv2.BORDER_WRAP)

    # Strokes near a border wrap into the opposite side of the tile.
    strokes = np.zeros((n+64,n+64),'f')
    for x,y,angle,scale in rng.uniform([32,32,0,.4],[n+32,n+32,6.283,1.],(14100,4)):
        for a,reach,gain in rng.uniform([-.99,5,-31],[.99,21,51],(6,3)):
            u,v = np.cos(a+angle),np.sin(a+angle)
            px,py = x+u*scale*reach*.48,y+v*scale*reach*.48
            w = 1.6*scale
            poly = np.int32([(x,y),(px-v*w,py+u*w),(x+u*scale*reach,y+v*scale*reach),
                             (px+v*w,py-u*w)])
            cv2.fillConvexPoly(strokes,poly,gain*scale)
    strokes[32:64] += strokes[n+32:]
    strokes[n:n+32] += strokes[:32]
    strokes[:,32:64] += strokes[:,n+32:]
    strokes[:,n:n+32] += strokes[:,:32]
    leaves = strokes[32:-32,32:-32]
    leaves = cv2.GaussianBlur(np.pad(leaves,2,mode='wrap'),(5,5),.72)[2:-2,2:-2]
    lichen = patch(22)
    mottling = (7*patch(11)+6*patch(49)+5*patch(142)+4*patch(380)
                + 2.4*patch(731)+leaves)
    img = np.stack((225+1.27*mottling+7*lichen,225+.87*mottling+1.5*lichen,
                    225+.93*mottling-9*lichen),axis=2)
    m.paint(COVER,img)
    return cv2.imdecode(m.paints[COVER][0],cv2.IMREAD_COLOR)[:,:,::-1].copy()


def cap(center, rim):
    """Tessellate the turf for local tree occlusion instead of a single radial fan."""
    rim = np.asarray(rim)
    center = np.asarray(center)
    radius = np.linalg.norm(rim-center,axis=1).max()
    count = max(10,round(radius*2.7))
    prev = None
    for j in range(1,count+1):
        ring = center+(rim-center)*(j/count)
        for i in range(len(rim)):
            p = [center,ring[i-1],ring[i]] if prev is None else [prev[i-1],ring[i-1],ring[i],prev[i]]
            m.face(p,'ffffff',COVER,np.array(p)[:,:2]/PERIOD)
        prev = ring


def _smooth(v):
    t = np.clip(v,0.,1.)
    return t*t*(3.-2.*t)


def _sample(img,x,y):
    # Keep both remap axes below OpenCV's signed 16-bit dimension limit.
    if x.ndim==1:
        shape = (-1,512)
        xx,yy = (np.pad(t,(0,-len(t)%512)).reshape(shape) for t in (x,y))
        return _sample(img,xx,yy).ravel()[:len(x)]
    return cv2.remap(img,x.astype('f'),y.astype('f'),cv2.INTER_LINEAR)


def _palette(x,y):
    # Broad patches of grass and clover do not repeat with the detail texture.
    wash = .41*np.sin(.41*x+.29*y)+.36*np.sin(.81*y-.21*x)+.23*np.cos(.67*x+.21*np.sin(y))
    moss = .44*np.sin(.17*x-.24*y+wash)+.32*np.sin(.75*x+.49*y)+.24*np.sin(1.36*y+.64*x)
    t = (1.-_smooth((y-39.)/45.))
    return np.stack((110+12*t+22*wash+12*moss,164+9*t+12*wash+12*moss,
                     114-17*t-10*wash+5*moss),axis=-1)


def _lit(points, sun, ambient, ridge=None):
    x,y,z = points.T
    rgb = _palette(x,y)
    # Soft filtered sunlight on the flat. On slopes test actual receiver height.
    if ridge is not None:
        _rise(x,y,z,rgb,*ridge[:2])
    shadow = _sample(ambient,(x+light.ORIGIN[0]-z*light.SUN[0])*light.SCALE,
                     (y+light.ORIGIN[1]-z*light.SUN[1])*light.SCALE)
    if ridge is None and np.any(z>.01):
        high = z>.01
        occlusion = 0.
        for dx,dy in [(0,0),(.13,0),(-.13,0),(0,.13),(0,-.13)]:
            p = points[high]+np.array([dx,dy,0],dtype='f')
            occlusion += light.shadow_amount(p,sun,light.SUN)*.20
        amount = _smooth(z[high]/.21)
        shadow[high] += (occlusion-shadow[high])*amount
        rgb[high] += np.minimum(z[high,None],2.6)*[6.,4.,-1.6]
    rgb *= 1.-shadow[:,None]*[.335,.255,.098]
    rgb += shadow[:,None]*[1,1,7]
    for px,py,pz,r in roots:
        inside = (abs(x-px)<r*1.3)&(abs(y-py)<r*1.3)&(abs(z-pz)<.75)
        if inside.any():
            dist = ((x[inside]-px)**2+(y[inside]-py)**2)/(r*r)
            dim = .16*np.exp(-dist*4.7)+.35*np.exp(-dist*64)
            rgb[inside] *= 1.-dim[:,None]*[1.,.9,.59]
    return np.clip(rgb,0,220)


roots = []


def _rise(x,y,z,rgb,radius,profile):
    """Lift the same surface into the wooded hills, blending the pigments before lighting."""
    outside = np.hypot(x,y-30.)>64.
    u,v = x[outside],y[outside]-30.
    a = np.arctan2(u,v)*(len(radius)/(2*np.pi))
    i = np.floor(a).astype(int)
    t = a-i
    def along(values):
        return values[i]*(1.-t)+values[i+1]*t
    dr = np.hypot(u,v)-along(radius)
    heights = np.zeros_like(dr)
    color = rgb[outside].copy()
    for (r0,h0,c0),(r1,h1,c1) in zip(profile,profile[1:]):
        sel = (dr>=r0)&(dr<r1)
        p = ((dr[sel]-r0)/(r1-r0))
        heights[sel] = along(h0)[sel]*(1.-p)+along(h1)[sel]*p
        for ch in range(3):
            color[sel,ch] = along(c0[:,ch])[sel]*(1.-p)+along(c1[:,ch])[sel]*p
    z[outside] = np.maximum(heights,0.)
    blend = _smooth((dr+35.)/14.)*_smooth((26.-dr)/6.)
    rgb[outside] += (color-rgb[outside])*blend[:,None]


def _distant_shade(axes,points,colors,trees):
    """Soft crown and foot shadows beyond the limits of the fine sun map."""
    X,Y = axes
    p = points.reshape(len(Y),len(X),3)
    field = np.zeros(p.shape[:2],dtype='f')
    for x,y,z,h,r in trees:
        a = h*.7+2.*r
        x0,x1 = X.searchsorted([x-a,x+a])
        y0,y1 = Y.searchsorted([y-a,y+a])
        u,v,w = np.moveaxis(p[y0:y1,x0:x1],2,0)
        dz = z+.61*h-w
        d = ((u-x+dz*light.SUN[0])**2+(v-y+dz*light.SUN[1])**2)/(r*r)
        foot = ((u-x)**2+(v-y)**2)/max(1.3,r*r)
        occlusion = .9*np.exp(-1.08*d)+.59*np.exp(-2.8*foot)+.61*np.exp(-12.*foot)
        field[y0:y1,x0:x1] += occlusion
    colors *= 1.-np.tanh(field.ravel()[:,None])*[.30,.24,.10]


def outer(sun, occlusion, ridge):
    """Shared vertices for the shadow field. The actual surface has equal UV scale on both axes."""
    tile = material()
    penumbra = cv2.GaussianBlur(occlusion,(0,0),5.7)
    for name in ['Bluffs','Rolling ground']:
        p,c,uv,idx = m.groups[name,COVER]
        p = np.asarray(p,'f')
        rgb = _lit(p,sun,penumbra)
        if name=='Rolling ground':
            rgb *= .63+.37*np.clip(np.asarray(c)/[130.,181.,107.],.77,1.19)
        m.groups[name,COVER] = p,rgb*(255./225.),uv,idx

    # A 1/3 m spacing under the trees, tapering to a coarse grid beyond the last crowns.
    X = np.r_[-170,-150,np.arange(-134,-68),np.arange(-68*3,68*3)/3,np.arange(68,135),150,170]
    Y = np.r_[-140,-120,np.arange(-104,-50),np.arange(-50*3,120*3)/3,np.arange(120,165),180,200]
    x,y = np.meshgrid(X.astype('f'),Y.astype('f'))
    vertices = np.stack((x,y,np.zeros_like(x)),axis=-1).reshape(-1,3)
    values = _lit(vertices,sun,penumbra,ridge)
    _distant_shade((X,Y),vertices,values,ridge[2])
    width = len(X)
    ids = np.arange(x.size).reshape(x.shape)[:-1,:-1]
    blank = (x[:-1,:-1]>=LEFT)&(x[:-1,:-1]<RIGHT)&(y[:-1,:-1]>=FRONT)&(y[:-1,:-1]<BACK)
    strips = ids[~blank,None]+np.array([0,1,width+1,0,width+1,width])
    keep,indices = np.unique(strips.ravel(),return_inverse=True)
    m.groups['Paths',COVER] = (vertices[keep],values[keep]*(255./225.),
                                (vertices[keep,:2]/PERIOD).tolist(),indices.ravel())
    # Continue the very same grass into the margins of the road painting.
    lightfield = values.reshape((*x.shape,3)).astype('f')
    reduced = cv2.resize(tile,(720,720),interpolation=cv2.INTER_AREA)
    def fringe(x,y,pixels):
        dist = np.minimum(np.minimum(x-LEFT,RIGHT-x),np.minimum(y-FRONT,BACK-y))
        use = dist<3.4
        if not use.any():
            return
        tint = cv2.remap(lightfield,x*3+int(X.searchsorted(0.)),y*3+int(Y.searchsorted(0.)),cv2.INTER_LINEAR)
        field = cv2.remap(reduced,x*(720/PERIOD)-.5,y*(720/PERIOD)-.5,cv2.INTER_LINEAR,
                          borderMode=cv2.BORDER_WRAP)
        weight = _smooth((dist-.18)/3.1)[:,:,None]
        pixels[:] = np.clip(pixels*weight+tint*(field/225.)*(1.-weight),0,255)
    return fringe
