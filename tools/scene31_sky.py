"""Distant hills and a seamless, procedurally painted sky for 31."""
from math import sin, cos, tau
import cv2
import numpy as np
import scene31_mesh as m
import scene31_trees as leaves


def _noise(rng, w, h, period):
    # The horizontal period is an integer so that clouds close at the meridian.
    k = round(w/period)
    grid = rng.standard_normal((max(3, round(h/period)), k)).astype('f')
    grid = np.pad(grid, ((0, 0), (2, 2)), mode='wrap')
    return cv2.resize(grid, (w+4*period, h), interpolation=cv2.INTER_CUBIC)[:, 2*period:-2*period]


def _sky_map():
    rng = np.random.default_rng(3181)
    w, h = 6144, 768
    t = np.arange(w, dtype='f')[None, :]*tau/w
    z = np.linspace(.66, -.12, h, dtype='f')[:, None]
    glow = (.5+.5*np.cos(t-1.3))**4
    depth = np.clip(z/.55, 0, 1)**.67
    body = np.empty((h,w,3), dtype='f')
    for k in range(3):
        body[:,:,k] = ((1-depth)*[132,192,218][k] + depth*[58,120,182][k]
                       + (1-depth)*glow*[9,10,13][k])

    # Paint overlapping sunlit lobes with a common shallow cloud base.
    # Disturb their silhouettes at several scales to break up the outlines.
    field = np.full((h,w), -3., dtype='f')
    for i in range(42):
        x = i*tau/42+rng.uniform(-.06,.06)
        base = rng.uniform(.084,.21) if i%3 else rng.uniform(.23,.40)
        r = rng.uniform(.028,.115)
        if i == 1:
            x, base, r = .107, .085, .054
        if i == 6:
            x, base, r = .87, .091, .094
        ids = np.arange(int((x-.31)*w/tau), int((x+.31)*w/tau))
        dx = ids[None,:].astype('f')*tau/w-x
        fy = slice(int((.66-base-1.65*r)*h/.78),int((.66-base+.65*r)*h/.78))
        dy = z[fy]-base
        cluster = -((dx/(r*1.65))**2 + (dy/(r*.22))**2)
        for j in range(14):
            u = rng.uniform(-1.72,1.72)
            s = rng.uniform(.13,.53)*r*(1-.28*abs(u))
            v = (1-abs(u)*.56)*rng.uniform(.12,.68)*r
            lobe = -(((dx-u*r)/s)**2 + ((dy-v)/s)**2)
            cluster = np.maximum(cluster,lobe)
        field[fy, ids%w] = np.maximum(field[fy, ids%w], 1+cluster)
    rough = sum(a*_noise(rng,w,h,p) for p,a in [(32,.21),(16,.17),(8,.15),(4,.101),(2,.072)])
    cloud = field + rough
    opacity = np.clip(.62+cloud*1.7, 0, 1)
    opacity *= .73 + .16*np.sin(t*7. + 1.7)
    light = np.clip((np.roll(field, 6, 0) - field)*-.6 + .39+rough*.76, 0., 1.)
    for k in range(3):
        tint = [149,180,215][k] + light*[109,71,41][k]
        body[:,:,k] += (tint-body[:,:,k])*opacity
    # Both poles meet a constant-colour band. Texture filtering never blends
    # the blue zenith directly into the lower hemisphere.
    return np.clip(body,0,255).astype('uint8')


def _point(a, radius, z):
    return (radius*sin(a), 30+radius*cos(a), z)


def _copse(a, radius, z, rng):
    """Individual tree silhouettes with compact crossed leaf clusters."""
    rand = rng.uniform
    x, y, _ = _point(a, radius, z)
    h = rand(4.3,8.4)
    width = h*rand(.29,.54)
    palette = [('438b7a','85c68d'),('65a171','bad789'),('508c80','78c99c')]
    low, high = [m.rgb(c)*rand(.95,1.04) for c in palette[rng.integers(3)]]
    m.rod((x,y,z-.52),(x,y,z+h*.72),h*.029,'4c6061',n=5,taper=.68)
    center = np.array([x,y,z+h*.61])
    up = np.array([0.,0.,h*.4])
    phase = rand(0,tau)
    for j in range(7):
        b = phase + j*2.4
        v = np.array([cos(b),sin(b),0.])
        tip = center + (v*.46*width+up*rand(-.32,.32) if j<6 else up*.41)
        base = low*(.92+.08*sin(b))
        sun = high if j==6 else low+(high-low)*rand(.39,.85)
        for k in range(3):
            c = b+k*tau/3
            axis = np.array([cos(c),sin(c),0.])
            side = np.array([-sin(c),cos(c),0.])
            leaves._spray(tip,side*width*.74,up*.79+axis*width*rand(-.46,.48),
                          rng.integers(4),base,sun)
        leaves._spray(tip+.21*up,axis*width*.73,side*width*.62+.21*up,
                      rng.integers(4),base,sun)
    return x,y,z,h,width


def _hills(forest):
    """A near grassy ridge, a tree-covered rise and a distant chain of rock peaks."""
    rng = np.random.default_rng(3116 if forest else 3123)
    n = 512 if forest else 768
    a = np.arange(n)*tau/n
    def rolling(k):
        return np.interp(np.arange(n)*k/n,np.arange(k),rng.uniform(-1,1,k),period=k)
    if forest:
        m.paint(leaves._LEAVES, leaves._atlas(), mask=True)
        radius = 113 + 5*np.sin(9*a) + 3*rolling(29)
        line = 4.3+1.3*np.cos(11*a)+1.1*np.sin(7*a+1)+.74*rolling(32)
        line *= 1-.49*np.exp(-((np.cos(a)-1)/.036)**2)
        sections = [(-40,-1,'628653'),(-32,.24,'87b961'),(-25,.52,'92c36d'),
                    (-19,.62,'79ab61'),(-11,.39,'59926b'),(-6,.78,'6da176'),
                    (0,1,'8bb074'),(7,.83,'5f987a'),(17,.37,'6ba07b'),(26,-2,'597e73')]
    else:
        line = (10.7+3.1*np.cos(8*a)+2.3*np.sin(18*a)+2*rolling(54)+.62*rolling(228))
        line *= 1-.53*np.exp(-((np.cos(a)-1)/.035)**2)
        for loc in (.92,1.77,2.44,3.4,4.1,4.28,5.65):
            delta = abs(a-loc)
            shoulder = np.maximum(1-delta/.096,0)
            line += (10.65 if loc==.92 else 10)*shoulder
            line += shoulder*(.74*np.sin(311*a)+.66*np.sin(173*a)+1.46*np.cos(71*a))
        radius = 151 + 3*np.cos(6*a)+4*rolling(96)
        sections = [(-32,-2,'75a497'),(-26,.24,'78a398'),(-17,.54,'708da1'),
                    (-6,.76,'506a98'),(0,1,'859bc1'),(19,.4,'617e9e'),(35,-60,'4e6594')]
    prev = None
    profile,trees = [],[]
    for dr,h,base in sections:
        ring = []
        z = line*h + rolling(39)*.56 if h>0 else np.full(n,h)
        rough = rolling(41)*.06+rolling(16)*.05
        tint = m.rgb(base)
        for i in range(n):
            xyz = _point(a[i],radius[i]+dr,z[i])
            k = 1 + rough[i] + (.02 if forest else .09)*np.clip(line[i-1]-line[i],-1,1)
            if not forest:
                k += .16*np.sin(367*a[i]+dr*.16)*max(0.,h-.22)
            ring.append((xyz,tint*k))
            if forest and dr in (-19,-11,0,7):
                density = {-19:.069,-11:.14,0:.23,7:.21}[dr]
                if rng.random()<density:
                    trees.append(_copse(a[i],radius[i]+dr,z[i],rng))
        if forest:
            # The rising forest and the meadow are one continuous mesh.
            # Return heights and pigments instead of overlapping the two.
            profile.append((dr,z,np.asarray([t for _,t in ring])))
        elif prev:
            for i in range(n):
                data = [prev[i-1],prev[i],ring[i],ring[i-1]]
                m.face(*zip(*data))
        prev = ring
    return radius,profile,trees


def sky():
    m.group('Horizon')
    _hills(False)
    ridge = _hills(True)
    m.group('Clouds')
    m.paint('31 Clouds', _sky_map())
    for i in range(192):
        u, v = i/192, (i+1)/192
        a, b = u*tau, v*tau
        lo, hi = -28.8, 158.4
        p, q = _point(a,240,lo), _point(b,240,lo)
        s, t = _point(a,240,hi), _point(b,240,hi)
        m.face([p,q,t,s], 'ffffff', '31 Clouds',
               [(u,.997),(v,.997),(v,.003),(u,.003)])
        m.face([s,t,(0,30,240)],['3a78b6','3a78b6','356ab4'])
        m.face([q,p,(0,30,-150)],'82bdda')
    return ridge
